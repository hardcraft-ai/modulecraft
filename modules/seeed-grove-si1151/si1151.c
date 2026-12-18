// SPDX-License-Identifier: Apache-2.0
// si1151: illuminance of a Silicon Labs Si1151 (also Si1152, Si1153), with its visible and infrared readings. A module
// for craftcore (common/mod.h), on any chip.
// Arguments: sda=PIN scl=PIN, addr=53 (hex; 52 when the part's LED pin is pulled low), pwr=PIN when a pin is its
// supply, cal=1.0 (a factor for the lux, from a comparison with a light meter).
//
//   ++si1151            312.4 lx (white 4711, ir 1234, range 2)
//   ++si1151 json       {"si1151":{"lux":312.4,"white":4711,"ir":1234,"gain":5,"hsig":0,"over":false}}, for a host
//   ++si1151 cal 1.07   the lux from now on times 1.07
//
// The part gives counts of two photodiodes, not lux: the lux here is an estimate from the typical responses in its
// datasheet (the white photodiode's at 525 nm, less the infrared that the white one sees too). Expect it within some
// tens of percent under daylight and LEDs; for better, compare with a light meter and set cal.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "mod.h"

enum { PART_ID = 0x00, HOSTIN0 = 0x0a, COMMAND = 0x0b, IRQ_ENABLE = 0x0f, RESPONSE1 = 0x10, RESPONSE0 = 0x11,
       IRQ_STATUS = 0x12, HOSTOUT0 = 0x13 };
enum { RESET_CMD_CTR = 0x00, RESET_SW = 0x01, FORCE = 0x11, PARAM_SET = 0x80 };
enum { CHAN_LIST = 0x01, ADCCONFIG0 = 0x02, ADCSENS0 = 0x03, ADCPOST0 = 0x04, MEASCONFIG0 = 0x05,
       ADCCONFIG1 = 0x06, ADCSENS1 = 0x07, ADCPOST1 = 0x08, MEASCONFIG1 = 0x09 };
#define CMD_ERR 0x10
#define SATURATED 0x12                                  // the error code of an ADC that ran over

static int bus;
static uint8_t addr = 0x53;
static int range = 2;
static float cal = 1.0f;

// The ranges, most sensitive first: HW_GAIN n integrates for 48.8 us * 2^n; HSIG divides the sensitivity by 14.5.
// A step is about four times the light of the one before.
static const struct { uint8_t hsig, gain; } ranges[] = { {0, 9}, {0, 7}, {0, 5}, {0, 3}, {0, 1}, {1, 1} };
#define RANGES (int)(sizeof ranges / sizeof ranges[0])

static bool put(uint8_t r, uint8_t v) { uint8_t b[2] = { r, v }; return craft_i2c(bus, addr, b, 2, NULL, 0); }
static bool get(uint8_t r, uint8_t *v, size_t n) { return craft_i2c(bus, addr, &r, 1, v, n); }

// A command, done when the part's command counter moves: its RESPONSE0 (0..0x0f); ERR | the part's error code; or -1
#define ERR 0x100
static int command_(uint8_t c) {
    uint8_t before, now;
    if (!get(RESPONSE0, &before, 1)) return -1;
    if (before & CMD_ERR) {                             // an error stays until cleared, the last FORCE's included
        if (!put(COMMAND, RESET_CMD_CTR) || !get(RESPONSE0, &before, 1)) return -1;
    }
    if (!put(COMMAND, c)) return -1;
    for (int i = 0; i < 500; i++) {                     // FORCE counts only when it has measured: up to 100 ms
        if (!get(RESPONSE0, &now, 1)) return -1;
        if (now & CMD_ERR) { put(COMMAND, RESET_CMD_CTR); return ERR | (now & 0x1f); }
        if ((now & 0x0f) != (before & 0x0f)) return now & 0x0f;
        craft_wait_us(200);
    }
    return -1;
}

static bool param(uint8_t p, uint8_t v) {
    uint8_t back;
    int r;
    return put(HOSTIN0, v) && (r = command_((uint8_t)(PARAM_SET | p))) >= 0 && r < ERR
           && get(RESPONSE1, &back, 1) && back == v;
}

static bool set_range(int r) {
    uint8_t sens = (uint8_t)(ranges[r].hsig << 7 | ranges[r].gain);
    if (!param(ADCSENS0, sens) || !param(ADCSENS1, sens)) return false;
    range = r;
    return true;
}

static bool setup(void) {
    return param(CHAN_LIST, 0x03)                       // channels 0 and 1
        && param(ADCCONFIG0, 0x0d) && param(ADCPOST0, 0x40) && param(MEASCONFIG0, 0)   // large white, 24 bits
        && param(ADCCONFIG1, 0x00) && param(ADCPOST1, 0x40) && param(MEASCONFIG1, 0)   // small IR, 24 bits
        && put(IRQ_ENABLE, 0x03) && set_range(range);
}

static int32_t s24(const uint8_t *b) {
    int32_t v = (int32_t)((uint32_t)b[0] << 16 | (uint32_t)b[1] << 8 | b[2]);
    return v & 0x800000 ? v - 0x1000000 : v;
}

// One forced measurement of both channels in the present range. 1 done, 0 the ADC ran over, -1 no answer
static int measure(int32_t *white, int32_t *ir) {
    uint8_t s, got = 0, out[6];
    get(IRQ_STATUS, &s, 1);                             // read: cleared
    int r = command_(FORCE);
    if (r == (ERR | SATURATED)) return 0;
    if (r < 0 || r >= ERR) return -1;
    for (int i = 0; i < 400 && got != 0x03; i++) {      // the longest range takes about 100 ms
        if (!get(IRQ_STATUS, &s, 1)) return -1;
        got |= s & 0x03;
        if (got != 0x03) craft_wait_us(1000);
    }
    if (got != 0x03 || !get(HOSTOUT0, out, 6)) return -1;
    uint8_t resp;
    if (get(RESPONSE0, &resp, 1) && resp & CMD_ERR) { put(COMMAND, RESET_CMD_CTR); return 0; }
    *white = s24(out);
    *ir = s24(out + 3);
    return 1;
}

// Lux in tenths, and the two readings as counts of the range used. False: no answer
bool si1151_read(uint32_t *lux10, int32_t *white, int32_t *ir) {
    for (int tries = 0; tries < RANGES + 1; tries++) {
        int r = measure(white, ir);
        if (r < 0) return false;
        if ((r == 0 || *white > 4000000) && range < RANGES - 1) { if (!set_range(range + 1)) return false; continue; }
        if (r == 1 && *white < 20000 && range > 0) { if (!set_range(range - 1)) return false; continue; }
        if (r == 0) { *white = *ir = 0x7fffff; *lux10 = UINT32_MAX; return true; }   // brighter than it measures
        break;
    }
    // Typical responses at HW_GAIN 0, HSIG 0 (datasheet, Table 8.3): white (large) 320 counts per W/m2 at 525 nm,
    // where 1 W/m2 is 540 lx; small IR 260 there. At 850 nm white 60, small IR 690: 0.087 of the IR is the white's own.
    float scale = (float)(1u << ranges[range].gain) / (ranges[range].hsig ? 14.5f : 1.0f);
    float visible = ((float)*white - 0.087f * (float)*ir) / scale;
    float lux = visible * (540.0f / (320.0f - 0.087f * 260.0f)) * cal;
    *lux10 = lux <= 0 ? 0 : (uint32_t)(lux * 10.0f + 0.5f);
    return true;
}

// "1.07" to 1.07: the C library's strtof is not among the calls a module can make everywhere.
static float decimal(const char *s) {
    float v = 0, f = 0;
    for (; *s == ' '; s++) {}
    for (; *s >= '0' && *s <= '9'; s++) v = v * 10 + (float)(*s - '0');
    if (*s == '.' || *s == ',')
        for (f = 0.1f, s++; *s >= '0' && *s <= '9'; s++, f /= 10) v += f * (float)(*s - '0');
    return v;
}

static int init(const char *args) {
    char a[12];
    uint8_t id;
    if ((bus = craft_arg_i2c(args, 100000)) < 0) return -4;
    if (craft_arg(args, "addr", a, sizeof a)) addr = (uint8_t)strtoul(a, NULL, 16);
    if (craft_arg(args, "cal", a, sizeof a)) cal = decimal(a);
    craft_wait_us(25000);                               // its start-up time
    if (!get(PART_ID, &id, 1) || id < 0x51 || id > 0x53) return -1;
    put(COMMAND, RESET_SW);
    craft_wait_us(25000);
    return setup() ? 0 : -1;
}

static bool command(const char *line) {
    const char *a;
    char b[120];
    uint32_t lux;
    int32_t w, ir;
    if (!craft_is_cmd(line, "si1151", &a)) return false;
    if (a && !strncmp(a, "cal ", 4)) {
        float c = decimal(a + 4);
        if (c > 0.05f && c < 20.0f) cal = c;
        snprintf(b, sizeof b, "cal %d.%03d\n", (int)cal, (int)(cal * 1000) % 1000);
    } else if (!si1151_read(&lux, &w, &ir))
        snprintf(b, sizeof b, a && !strcmp(a, "json") ? "{\"si1151\":null}\n" : "error: the sensor does not answer\n");
    else if (a && !strcmp(a, "json"))                   // for a host: the counts, and the range that scales them
        snprintf(b, sizeof b, "{\"si1151\":{\"lux\":%lu.%lu,\"white\":%ld,\"ir\":%ld,\"gain\":%d,\"hsig\":%d,\"over\":%s}}\n",
                 lux == UINT32_MAX ? 0ul : (unsigned long)(lux / 10), lux == UINT32_MAX ? 0ul : (unsigned long)(lux % 10),
                 (long)w, (long)ir, ranges[range].gain, ranges[range].hsig, lux == UINT32_MAX ? "true" : "false");
    else if (lux == UINT32_MAX)
        snprintf(b, sizeof b, "over: brighter than it measures\n");
    else
        snprintf(b, sizeof b, "%lu.%lu lx (white %ld, ir %ld, range %d)\n", (unsigned long)(lux / 10),
                 (unsigned long)(lux % 10), (long)w, (long)ir, range);
    craft_reply(b);
    return true;
}

static const craft_sym_t exports[] = { CRAFT_SYM(si1151_read), {0} };
CRAFT_MODULE(si1151, "0.1.0", .init = init, .command = command, .exports = exports,
             .help = "++si1151 (illuminance, an estimate), ++si1151 json, ++si1151 cal F\n")
