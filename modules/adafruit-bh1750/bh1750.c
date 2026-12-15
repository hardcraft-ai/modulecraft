// SPDX-License-Identifier: Apache-2.0
// bh1750: the light a BH1750 sees, in lux. A module for craftcore (common/mod.h), on any chip.
// Arguments: sda=PIN scl=PIN, addr=23 or 5c (hex; tries both without it), pwr=PIN when a pin is its supply.
//
//   ++bh1750    412 lx
#include <stdio.h>
#include <stdlib.h>

#include "mod.h"

static int bus;
static uint8_t addr;

static bool start(uint8_t at) {                         // on, and measuring again and again, to 1 lux
    addr = at;
    return craft_i2c(bus, at, (uint8_t[]){ 0x01 }, 1, NULL, 0) && craft_i2c(bus, at, (uint8_t[]){ 0x10 }, 1, NULL, 0);
}

// The latest measurement; the first is there 180 ms after the start. 0 to 54612 lux
bool bh1750_read(int *lux) {
    uint8_t d[2];
    if (!craft_i2c(bus, addr, NULL, 0, d, 2)) return false;
    *lux = (d[0] << 8 | d[1]) * 5 / 6;
    return true;
}

static int init(const char *args) {
    char a[8];
    if ((bus = craft_arg_i2c(args, 100000)) < 0) return -4;
    if (craft_arg(args, "addr", a, sizeof a)) return start((uint8_t)strtoul(a, NULL, 16)) ? 0 : -1;
    return start(0x23) || start(0x5c) ? 0 : -1;
}

static void done(void) { craft_i2c(bus, addr, (uint8_t[]){ 0x00 }, 1, NULL, 0); }       // off

static bool command(const char *line) {
    const char *a;
    char b[40];
    int lux;
    if (!craft_is_cmd(line, "bh1750", &a)) return false;
    if (bh1750_read(&lux)) snprintf(b, sizeof b, "%d lx\n", lux);
    else snprintf(b, sizeof b, "error: the sensor does not answer\n");
    craft_reply(b);
    return true;
}

static const craft_sym_t exports[] = { CRAFT_SYM(bh1750_read), {0} };
CRAFT_MODULE(bh1750, "0.1.0", .init = init, .exit = done, .command = command, .exports = exports, .help = "++bh1750 (light)\n")
