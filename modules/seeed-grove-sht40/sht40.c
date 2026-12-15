// SPDX-License-Identifier: Apache-2.0
// sht40: temperature and humidity of an SHT40, SHT41 or SHT45. A module for craftcore (common/mod.h), on any chip.
// Arguments: sda=PIN scl=PIN, addr=44 (hex; the default), pwr=PIN when a pin is its supply.
//
//   ++sht40     23.41 C 45.2 %
#include <stdio.h>
#include <stdlib.h>

#include "mod.h"

static int bus;
static uint8_t addr = 0x44;

// Two words of 16 bits come back, each followed by a CRC of 8 (polynomial 0x31, start 0xFF)
static bool good(const uint8_t *d) {
    uint8_t c = 0xff;
    for (int i = 0; i < 2; i++) {
        c ^= d[i];
        for (int k = 0; k < 8; k++) c = c & 0x80 ? (uint8_t)(c << 1 ^ 0x31) : (uint8_t)(c << 1);
    }
    return c == d[2];
}

static bool ask(uint8_t command, uint32_t us, uint8_t d[6]) {
    if (!craft_i2c(bus, addr, &command, 1, NULL, 0)) return false;
    craft_wait_us(us);                                  // it does not answer while it measures
    return craft_i2c(bus, addr, NULL, 0, d, 6) && good(d) && good(d + 3);
}

// In hundredths: of a degree, of a percent. False: no answer, or a broken one
bool sht40_read(int *temperature, int *humidity) {
    uint8_t d[6];
    if (!ask(0xfd, 10000, d)) return false;             // the most exact of its measurements
    int h = -600 + (int)((12500u * (uint32_t)(d[3] << 8 | d[4]) + 32767) / 65535);
    *temperature = -4500 + (int)((17500u * (uint32_t)(d[0] << 8 | d[1]) + 32767) / 65535);
    *humidity = h < 0 ? 0 : h > 10000 ? 10000 : h;
    return true;
}

static int init(const char *args) {
    char a[8];
    uint8_t d[6];
    if ((bus = craft_arg_i2c(args, 100000)) < 0) return -4;
    if (craft_arg(args, "addr", a, sizeof a)) addr = (uint8_t)strtoul(a, NULL, 16);
    return ask(0x89, 1000, d) ? 0 : -1;                 // its serial number
}

static bool command(const char *line) {
    const char *a;
    char b[40];
    int t, h;
    if (!craft_is_cmd(line, "sht40", &a)) return false;
    if (sht40_read(&t, &h))
        snprintf(b, sizeof b, "%s%d.%02d C %d.%d %%\n", t < 0 ? "-" : "", abs(t) / 100, abs(t) % 100, h / 100, h % 100 / 10);
    else snprintf(b, sizeof b, "error: the sensor does not answer\n");
    craft_reply(b);
    return true;
}

static const craft_sym_t exports[] = { CRAFT_SYM(sht40_read), {0} };
CRAFT_MODULE(sht40, "0.1.0", .init = init, .command = command, .exports = exports, .help = "++sht40 (temperature, humidity)\n")
