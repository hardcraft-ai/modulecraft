// SPDX-License-Identifier: Apache-2.0
// irtx: sends infrared signals with an LED driver. A module for craftcore (common/mod.h), on a chip with PWM.
// Arguments: pin=PIN, the driver's SIG, a pin with PWM; hz=38000, the carrier (the default).
//
//   ++irtx nec 04 08            an NEC signal: address (two or four digits) and command, in hex
//   ++irtx raw 9000 4500 560 …  marks and spaces in microseconds, starting with a mark, as ++irrx raw gives them
#include <stdlib.h>
#include <string.h>

#include "mod.h"

static int pin;
static uint32_t hz = 38000, next;

static void part(bool mark, uint32_t us) {              // timed from the signal's start, so that errors do not add up
    craft_pwm(pin, hz, mark ? 65535 / 3 : 0);
    next += us;
    while ((int32_t)(next - craft_us()) > 0) {}
}

void irtx_nec(int address, int cmd) {
    uint32_t v = (uint32_t)(address > 0xff ? address : address | (address ^ 0xff) << 8);
    v |= (uint32_t)(cmd | (cmd ^ 0xff) << 8) << 16;
    next = craft_us();
    part(true, 9000);
    part(false, 4500);
    for (int i = 0; i < 32; i++) { part(true, 560); part(false, v >> i & 1 ? 1690 : 560); }
    part(true, 560);
    part(false, 1000);
}

static int init(const char *args) {
    char a[8];
    pin = craft_arg_pin(args, "pin");
    if (!craft_pin_take(pin)) return -4;
    if (craft_arg(args, "hz", a, sizeof a)) hz = (uint32_t)atoi(a);
    return craft_pwm(pin, hz, 0) ? 0 : -3;              // no PWM on this pin
}

static bool command(const char *line) {
    const char *a;
    char *end;
    if (!craft_is_cmd(line, "irtx", &a)) return false;
    if (a && !strncmp(a, "nec ", 4)) {
        const long address = strtol(a + 4, &end, 16), cmd = strtol(end, NULL, 16);
        irtx_nec((int)(address & 0xffff), (int)(cmd & 0xff));
    } else if (a && !strncmp(a, "raw ", 4)) {
        const char *p = a + 4;
        bool mark = true;
        next = craft_us();
        for (; *p; mark = !mark) {
            const long us = strtol(p, &end, 10);
            if (end == p || us <= 0 || us > 100000) break;
            part(mark, (uint32_t)us);
            p = end;
        }
        part(false, 1000);
    } else { craft_reply("++irtx nec ADDRESS COMMAND | raw MARK SPACE MARK ...\n"); return true; }
    craft_reply("OK\n");
    return true;
}

static const craft_sym_t exports[] = { CRAFT_SYM(irtx_nec), {0} };
CRAFT_MODULE(irtx, "0.1.0", .init = init, .command = command, .exports = exports, .help = "++irtx nec ADDRESS COMMAND | raw MARK SPACE ...\n")
