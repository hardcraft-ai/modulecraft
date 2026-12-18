// SPDX-License-Identifier: Apache-2.0
// The modules' drivers against simulated parts, on the computer: tests/run.sh builds and runs it. Time is simulated too.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "mod.h"

extern const craft_module_t craft_module_sht40, craft_module_bme280, craft_module_bh1750, craft_module_ld2410, craft_module_irrx,
    craft_module_irtx, craft_module_ssd1306, craft_module_si1151;

static int failures;
static char said[4096];
static uint32_t now_us;

static void check(const char *what, bool ok) {
    printf("%s %s%s%s\n", ok ? "ok  " : "FAIL", what, ok ? "" : ": ", ok ? "" : said);
    failures += !ok;
}

// ---- craft.h and hal.h, as far as the drivers use them

void craft_reply(const char *s) { strncat(said, s, sizeof said - strlen(said) - 1); }
bool craft_is_cmd(const char *line, const char *cmd, const char **args) {
    size_t n = strlen(cmd);
    if (strncmp(line, "++", 2) || strncmp(line + 2, cmd, n) || (line[n + 2] && line[n + 2] != ' ')) return false;
    *args = line[n + 2] ? line + n + 3 : NULL;
    return true;
}
uint32_t craft_ms(void) { return now_us / 1000; }
uint32_t craft_us(void) { return now_us += 2; }
void craft_wait_us(uint32_t us) { now_us += us; }
bool craft_arg(const char *args, const char *key, char *out, size_t n) {
    const char *p = strstr(args, key);
    if (!p || p[strlen(key)] != '=') return false;
    snprintf(out, n, "%.*s", (int)strcspn(p + strlen(key) + 1, " "), p + strlen(key) + 1);
    return true;
}
int craft_arg_pin(const char *args, const char *key) { char b[8]; return craft_arg(args, key, b, sizeof b) ? atoi(b) : -1; }
bool craft_arg_power(const char *args) { (void)args; return true; }
bool craft_pin_take(int pin) { return pin >= 0; }
void craft_pin_mode(int pin, int mode) { (void)pin; (void)mode; }

// ---- parts on the I2C bus

static const char *part;                                // which one is there
static uint8_t reg, memory[256], lit[8][128];
static int x, row, commands;
static uint8_t si_param[64];
static double si_white, si_ir;      // counts at HW_GAIN 0, HSIG 0
static int si_busy;                 // reads of RESPONSE0 before a FORCE is done
static uint8_t si_done;             // RESPONSE0 when it is
static int si_late;                 // an overrun shows in RESPONSE0 only after the results were read, as on the part

static uint8_t crc(uint8_t a, uint8_t b) {
    uint8_t c = 0xff, d[] = { a, b };
    for (int i = 0; i < 2; i++) { c ^= d[i]; for (int k = 0; k < 8; k++) c = (uint8_t)(c << 1 ^ (c & 0x80 ? 0x31 : 0)); }
    return c;
}
int craft_arg_i2c(const char *args, uint32_t hz) { (void)hz; return craft_arg_pin(args, "sda") >= 0 ? 0 : -1; }
bool craft_i2c(int bus, uint8_t addr, const void *w, size_t nw, void *r, size_t nr) {
    const uint8_t *out = w;
    uint8_t *in = r;
    (void)bus;
    if (!strcmp(part, "sht40")) {
        if (addr != 0x44) return false;
        if (nr == 6) memcpy(in, (uint8_t[]){ 0x66, 0x66, crc(0x66, 0x66), 0x72, 0xb0, crc(0x72, 0xb0) }, 6);
        return true;
    }
    if (!strcmp(part, "bme280")) {
        if (addr != 0x77) return false;
        if (nw == 2) memory[out[0]] = out[1];
        if (nw == 1) reg = out[0];
        for (size_t i = 0; i < nr; i++) in[i] = memory[reg + i];
        return true;
    }
    if (!strcmp(part, "bh1750")) {
        if (addr != 0x5c) return false;
        if (nr == 2) { in[0] = 0x83; in[1] = 0x90; }    // the datasheet's example: 28067 lux
        return true;
    }
    if (!strcmp(part, "si1151")) {                       // registers, its parameter table and a light of its own
        if (addr != 0x53) return false;
        if (nw == 1) reg = out[0];
        if (nw == 2) {
            uint8_t r = out[0], v = out[1];
            memory[r] = v;
            if (r == 0x0b) {                                // COMMAND
                uint8_t ctr = memory[0x11] & 0x0f, stuck = memory[0x11] & 0x10;   // as the part does: an error stays,
                if (v == 0x00) memory[0x11] = 0;                                    // and the counter with it
                else if (v == 0x01) { memset(si_param, 0, sizeof si_param); memory[0x11] = 0x0f; }
                else if ((v & 0xc0) == 0x80) { si_param[v & 0x3f] = memory[0x0a]; memory[0x10] = memory[0x0a]; memory[0x11] = (uint8_t)((ctr + 1) & 0x0f); }
                else if (v == 0x11) {                       // FORCE: channel 0 white, 1 small IR, 24 bits
                    double k = (double)(1u << (si_param[0x03] & 15)) / (si_param[0x03] & 0x80 ? 14.5 : 1.0);
                    double w = si_white * k, i = si_ir * k;
                    if (w > 8000000) {                      // the ADC ran over: full scale out, then CMD_ERR
                        static const uint8_t full[6] = { 0x7f, 0xff, 0xff, 0x7f, 0xff, 0xff };
                        memcpy(memory + 0x13, full, 6);
                        memory[0x12] = 0x03;
                        memory[0x11] = (uint8_t)((ctr + 1) & 0x0f);
                        si_late = 1;
                    }
                    else {
                        int32_t a = (int32_t)(w + 0.5), b = (int32_t)(i + 0.5);
                        uint8_t o[6] = { (uint8_t)(a >> 16), (uint8_t)(a >> 8), (uint8_t)a, (uint8_t)(b >> 16), (uint8_t)(b >> 8), (uint8_t)b };
                        memcpy(memory + 0x13, o, 6);
                        memory[0x12] = 0x03;
                        memory[0x11] = (uint8_t)((ctr + 1) & 0x0f);
                    }
                }
                if (stuck && v != 0x00 && v != 0x01) memory[0x11] = (uint8_t)(stuck | (ctr & 0x0f)) | 0x02;
                if (v == 0x11 && !stuck) {                  // the counter moves when it has measured, as on the part:
                    si_done = memory[0x11];                 // 48.8 us * 2^HW_GAIN a channel, polled every 200 us
                    memory[0x11] = ctr;
                    si_busy = 1 + (int)(2 * 48.8 * (1u << (si_param[0x03] & 15)) / 200);
                }
            }
        }
        if (si_busy && reg == 0x11 && --si_busy == 0) memory[0x11] = si_done;
        for (size_t i = 0; i < nr; i++) {
            in[i] = memory[(uint8_t)(reg + i)];
            if ((uint8_t)(reg + i) == 0x12) memory[0x12] = 0;     // IRQ_STATUS clears when read
        }
        if (addr == 0x53 && si_late && reg == 0x13) { si_late = 0; memory[0x11] = 0x12 | 0x10; }
        return true;
    }
    if (!strcmp(part, "ssd1306")) {
        if (addr != 0x3c) return false;
        if (out[0] == 0x00) {
            commands++;
            if ((out[1] & 0xf0) == 0xb0) { row = out[1] & 7; x = 0; }
            if ((out[1] & 0xf0) == 0x10) x = (x & 15) | (out[1] & 15) << 4;
            if (out[1] < 0x10) x = (x & 0xf0) | out[1];
        } else for (size_t i = 1; i < nw; i++) lit[row][x++ & 127] = out[i];
        return true;
    }
    return false;
}

// ---- a UART and infrared light

static const uint8_t *line_in;
static size_t line_n;
int craft_uart_open(int tx, int rx, uint32_t baud) { (void)tx; return rx >= 0 && baud == 256000 ? 0 : -1; }
size_t craft_uart_read(int u, void *to, size_t max) {
    size_t n = line_n < max ? line_n : max;
    (void)u;
    memcpy(to, line_in, n);
    line_in += n;
    line_n -= n;
    return n;
}

static void (*watcher)(void *);
static bool light;
bool craft_pin_watch(int pin, int edges, void (*fn)(void *), void *arg) { (void)pin; (void)edges; (void)arg; watcher = fn; return true; }
bool craft_pin_read(int pin) { (void)pin; return !light; }                  // the receiver's OUT: low during a burst
bool craft_pwm(int pin, uint32_t hz, uint32_t duty) {
    bool on = duty > 0;
    (void)pin;
    if (hz != 38000) return false;
    if (on != light) { light = on; if (watcher) watcher(NULL); }
    return true;
}

static bool run(const craft_module_t *m, const char *line, const char *want) {
    said[0] = 0;
    return m->command(line) && !strcmp(said, want);
}

int main(void) {
    part = "sht40";
    check("sht40 starts", craft_module_sht40.init("sda=1 scl=2") == 0);
    check("sht40 reads", run(&craft_module_sht40, "++sht40", "25.00 C 50.0 %\n"));
    part = "none";
    check("sht40 gone", run(&craft_module_sht40, "++sht40", "error: the sensor does not answer\n"));
    check("sht40 without pins", craft_module_sht40.init("") < 0);

    // The example of the BMP280's datasheet: 25.08 degrees, 100653 Pa
    static const int cal[] = { 27504, 26435, -1000, 36477, -10685, 3024, 2855, 140, -7, 15500, -14600, 6000 };
    part = "bme280";
    for (int i = 0; i < 12; i++) { memory[0x88 + 2 * i] = (uint8_t)cal[i]; memory[0x89 + 2 * i] = (uint8_t)(cal[i] >> 8); }
    memcpy(memory + 0xf7, (uint8_t[]){ 415148 >> 12, 415148 >> 4 & 255, (415148 & 15) << 4, 519888 >> 12, 519888 >> 4 & 255, (519888 & 15) << 4 }, 6);
    memory[0xd0] = 0x58;
    check("bmp280 starts", craft_module_bme280.init("sda=1 scl=2") == 0);
    check("bmp280 reads", run(&craft_module_bme280, "++bme280", "1006.53 hPa 25.08 C (a BMP280: no humidity)\n"));
    memory[0xd0] = 0x60;
    memory[0xa1] = 75;                                  // H1; then H2 = 362, H3 = 0, H4 = 324, H5 = 50, H6 = 30
    memcpy(memory + 0xe1, (uint8_t[]){ 362 & 255, 362 >> 8, 0, 324 >> 4, (324 & 15) | (50 & 15) << 4, 50 >> 4, 30 }, 7);
    memory[0xfd] = 28000 >> 8; memory[0xfe] = 28000 & 255;
    check("bme280 starts", craft_module_bme280.init("sda=1 scl=2") == 0);
    said[0] = 0;
    craft_module_bme280.command("++bme280");
    float h = 0;
    sscanf(said, "1006.53 hPa 25.08 C %f %%", &h);
    check("bme280 humidity is one", h > 20 && h < 80);

    part = "bh1750";
    check("bh1750 found at its other address", craft_module_bh1750.init("sda=1 scl=2") == 0);
    check("bh1750 reads", run(&craft_module_bh1750, "++bh1750", "28066 lx\n"));

    static const uint8_t frames[] = { 0xfd, 0x00, 0xf4, 0xf3, 0xf2, 0xf1, 0x0d, 0x00, 0x02, 0xaa, 0x03, 0x8c, 0x00, 0x3e, 0x96, 0x00, 0x64, 0x96, 0x00,
                                      0x55, 0x00, 0xf8, 0xf7, 0xf6, 0xf5, 0xf4, 0xf4, 0xf3 };       // and the start of another
    check("ld2410 starts", craft_module_ld2410.init("rx=5") == 0);
    check("ld2410 quiet", run(&craft_module_ld2410, "++radar", "error: no reports (0 so far, 0 broken)\n"));
    line_in = frames;
    line_n = sizeof frames;
    craft_module_ld2410.poll();
    check("ld2410 reads", run(&craft_module_ld2410, "++radar", "moving+still, moving at 140 cm (62), still at 150 cm (100)\n"));
    now_us += 1500000;
    check("ld2410 stopped", run(&craft_module_ld2410, "++radar", "error: no reports (1 so far, 0 broken)\n"));

    check("irrx starts", craft_module_irrx.init("pin=3") == 0);
    check("irtx starts", craft_module_irtx.init("pin=4") == 0);
    now_us += 100000;
    check("irtx sends", run(&craft_module_irtx, "++irtx nec 04 08", "OK\n"));
    now_us += 100000;
    check("irrx hears it", run(&craft_module_irrx, "++irrx", "nec 04 08, 67 parts\n"));
    run(&craft_module_irtx, "++irtx nec 7f80 a5", "");
    now_us += 100000;
    check("a long address", run(&craft_module_irrx, "++irrx", "nec 80 a5, 67 parts\n") || run(&craft_module_irrx, "++irrx", "nec 7f80 a5, 67 parts\n"));
    run(&craft_module_irtx, "++irtx raw 3000 1500 500 1000 500", "");
    now_us += 100000;
    said[0] = 0;
    craft_module_irrx.command("++irrx raw");
    int v[5] = { 0 }, want[5] = { 3000, 1500, 500, 1000, 500 };
    bool close = sscanf(said, "%d %d %d %d %d", v, v + 1, v + 2, v + 3, v + 4) == 5;
    for (int i = 0; i < 5; i++) close &= abs(v[i] - want[i]) < 20;
    check("raw there and back", close);

    part = "si1151";
    memset(memory, 0, sizeof memory);
    memory[0x00] = 0x51;
    si_white = 100; si_ir = 50;                         // indoors: (100 - 0.087 * 50) * 540 / 297.4 = 173.7 lx
    check("si1151 starts", craft_module_si1151.init("sda=1 scl=2") == 0);
    check("si1151 reads", run(&craft_module_si1151, "++si1151", "173.7 lx (white 51200, ir 25600, range 0)\n"));
    si_white = 50000; si_ir = 20000;                    // sunlight: steps down until it fits
    said[0] = 0;
    craft_module_si1151.command("++si1151");
    float lx = 0;
    sscanf(said, "%f lx", &lx);
    check("si1151 in sunlight", lx > 87000 && lx < 88200 && strstr(said, "range 2"));        // 1.6 M counts at HW_GAIN 5: under its limit
    si_white = 0; si_ir = 0;
    check("si1151 in the dark", run(&craft_module_si1151, "++si1151", "0.0 lx (white 0, ir 0, range 0)\n"));
    si_white = 100; si_ir = 50;
    check("si1151 cal", run(&craft_module_si1151, "++si1151 cal 2", "cal 2.000\n")
                        && run(&craft_module_si1151, "++si1151", "347.4 lx (white 51200, ir 25600, range 0)\n"));
    memory[0x00] = 0x60;                                // something else at its address
    check("si1151 not taken for another part", craft_module_si1151.init("sda=1 scl=2") < 0);
    part = "none";
    check("si1151 gone", run(&craft_module_si1151, "++si1151", "error: the sensor does not answer\n"));

    part = "ssd1306";
    memset(lit, 0xff, sizeof lit);
    check("ssd1306 starts", craft_module_ssd1306.init("sda=1 scl=2") == 0);
    bool dark = true;
    for (int i = 0; i < 1024; i++) dark &= !lit[i / 128][i % 128];
    check("and is dark", dark);
    check("ssd1306 writes", run(&craft_module_ssd1306, "++oled 0 Hardcraft 21.5^C", "OK\n") && run(&craft_module_ssd1306, "++big 3 23.4 C", "OK\n"));
    if (getenv("SHOW")) for (int y = 0; y < 48; y++) { for (int k = 0; k < 128; k++) putchar(lit[y / 8][k] >> y % 8 & 1 ? '#' : '.'); putchar('\n'); }
    check("H has its two posts", lit[0][0] == 0x7f && lit[0][4] == 0x7f && lit[0][5] == 0);
    check("the rest of the row is blank", !lit[0][127] && !lit[3][127] && !lit[4][127]);

    printf(failures ? "%d failed\n" : "all good\n", failures);
    return failures != 0;
}
