// SPDX-License-Identifier: Apache-2.0
// bme280: pressure, temperature and humidity of a BME280; of a BMP280, which has no humidity, the first two. A module for
// craftcore (common/mod.h), on any chip. Arguments: sda=PIN scl=PIN, addr=76 or 77 (hex; tries both without it),
// pwr=PIN when a pin is its supply.
//
//   ++bme280    1013.25 hPa 23.41 C 45.2 %
#include <stdio.h>
#include <stdlib.h>

#include "mod.h"

static int bus;
static uint8_t addr, id;                                // id 0x60: a BME280, 0x58: a BMP280
static struct {                                         // the chip's own calibration, by the datasheet's names
    uint16_t t1, p1;
    int16_t t2, t3, p[10], h2, h4, h5;                  // p2 to p9 at their numbers
    uint8_t h1, h3;
    int8_t h6;
} cal;

static bool get(uint8_t reg, uint8_t *to, size_t n) { return craft_i2c(bus, addr, &reg, 1, to, n); }
static bool set(uint8_t reg, uint8_t v) { return craft_i2c(bus, addr, (uint8_t[]){ reg, v }, 2, NULL, 0); }
static int word(const uint8_t *d) { return d[0] | d[1] << 8; }

static bool there(uint8_t at) {
    uint8_t c[26], h[7];
    addr = at;
    if (!get(0xd0, &id, 1) || (id != 0x60 && id != 0x58) || !get(0x88, c, sizeof c)) return false;
    cal.t1 = (uint16_t)word(c);
    cal.t2 = (int16_t)word(c + 2);
    cal.t3 = (int16_t)word(c + 4);
    cal.p1 = (uint16_t)word(c + 6);
    for (int i = 2; i <= 9; i++) cal.p[i] = (int16_t)word(c + 4 + 2 * i);
    cal.h1 = c[25];
    if (id == 0x58) return true;
    if (!get(0xe1, h, sizeof h)) return false;
    cal.h2 = (int16_t)word(h);
    cal.h3 = h[2];
    cal.h4 = (int16_t)((int8_t)h[3] * 16 | (h[4] & 15));
    cal.h5 = (int16_t)((int8_t)h[5] * 16 | h[4] >> 4);
    cal.h6 = (int8_t)h[6];
    return true;
}

// Pascals, hundredths of a degree, hundredths of a percent (-1 of a BMP280). One measurement, then it sleeps again
bool bme280_read(int *pressure, int *temperature, int *humidity) {
    uint8_t r[8];
    if (id == 0x60 && !set(0xf2, 1)) return false;      // each once; taken with the next write
    if (!set(0xf4, 0x25)) return false;
    craft_wait_us(10000);
    if (!get(0xf7, r, id == 0x60 ? 8 : 6)) return false;
    const int32_t ap = r[0] << 12 | r[1] << 4 | r[2] >> 4, at = r[3] << 12 | r[4] << 4 | r[5] >> 4;
    if (at == 0x80000) return false;                    // it has not measured
    // The datasheet's formulas; pressure needs more digits than a float has
    const double a = at / 16384.0 - cal.t1 / 1024.0, b = at / 131072.0 - cal.t1 / 8192.0;
    const double fine = a * cal.t2 + b * b * cal.t3;
    *temperature = (int)(fine / 51.2);
    const double f = fine / 2 - 64000;
    const double v2 = (f * f * cal.p[6] / 32768 + f * cal.p[5] * 2) / 4 + cal.p[4] * 65536.0;
    const double v1 = (1 + (cal.p[3] * f * f / 524288 + cal.p[2] * f) / 524288 / 32768) * cal.p1;
    if (v1 == 0) return false;
    double pa = (1048576.0 - ap - v2 / 4096) * 6250 / v1;
    pa += (cal.p[9] * pa * pa / 2147483648.0 + pa * cal.p[8] / 32768 + cal.p[7]) / 16;
    *pressure = (int)(pa + 0.5);
    *humidity = -1;
    if (id == 0x58) return true;
    double h = fine - 76800;
    h = ((r[6] << 8 | r[7]) - (cal.h4 * 64.0 + cal.h5 / 16384.0 * h))
      * (cal.h2 / 65536.0 * (1 + cal.h6 / 67108864.0 * h * (1 + cal.h3 / 67108864.0 * h)));
    h *= 1 - cal.h1 * h / 524288;
    *humidity = h < 0 ? 0 : h > 100 ? 10000 : (int)(h * 100);
    return true;
}

static int init(const char *args) {
    char a[8];
    if ((bus = craft_arg_i2c(args, 100000)) < 0) return -4;
    if (craft_arg(args, "addr", a, sizeof a)) return there((uint8_t)strtoul(a, NULL, 16)) ? 0 : -1;
    return there(0x76) || there(0x77) ? 0 : -1;
}

static bool command(const char *line) {
    const char *a;
    char b[56];
    int p, t, h;
    if (!craft_is_cmd(line, "bme280", &a)) return false;
    if (!bme280_read(&p, &t, &h)) { craft_reply("error: the sensor does not answer\n"); return true; }
    int n = snprintf(b, sizeof b, "%d.%02d hPa %s%d.%02d C", p / 100, p % 100, t < 0 ? "-" : "", abs(t) / 100, abs(t) % 100);
    if (h < 0) snprintf(b + n, sizeof b - (size_t)n, " (a BMP280: no humidity)\n");
    else snprintf(b + n, sizeof b - (size_t)n, " %d.%d %%\n", h / 100, h % 100 / 10);
    craft_reply(b);
    return true;
}

static const craft_sym_t exports[] = { CRAFT_SYM(bme280_read), {0} };
CRAFT_MODULE(bme280, "0.1.0", .init = init, .command = command, .exports = exports, .help = "++bme280 (pressure, temperature, humidity)\n")
