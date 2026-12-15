// SPDX-License-Identifier: Apache-2.0
// irrx: what an infrared receiver (TSOP38238 and its like) hears. A module for craftcore (common/mod.h), on any chip.
// Arguments: pin=PIN, the receiver's OUT; pwr=PIN when a pin is its supply.
//
//   ++irrx          the latest signal: "nec 04 08" if it is one, and how many marks and spaces it had
//   ++irrx raw      its marks and spaces in microseconds, starting with a mark: what ++irtx raw sends
#include <stdio.h>
#include <string.h>

#include "mod.h"

#define MAX 200                                         // marks and spaces; an air conditioner's may be longer
#define QUIET 15000u                                    // microseconds of silence that end a signal

static int pin;
static uint16_t part[MAX];                              // the latest signal
static volatile uint16_t n;
static volatile uint32_t last;
static volatile bool over = true;                       // more came than there was room for, or nothing yet

static void edge(void *arg) {                           // OUT is low during a burst
    (void)arg;
    const uint32_t t = craft_us(), d = t - last;
    last = t;
    if (d > QUIET) { n = 0; over = craft_pin_read(pin); return; }       // a new one starts with a falling edge
    if (over) return;
    if (n < MAX) part[n++] = (uint16_t)d; else over = true;
}

static bool near(unsigned v, unsigned want) { return v > want * 3 / 4 && v < want * 5 / 4; }

// The address and command of the latest signal, if it is of the NEC kind; false if not, or while one is coming in
bool irrx_nec(int *address, int *cmd) {
    if (n < 67 || craft_us() - last < QUIET || !near(part[0], 9000) || !near(part[1], 4500)) return false;
    uint32_t v = 0;
    for (int i = 0; i < 32; i++) {                      // the lowest bit first; a long space is a one
        if (!near(part[2 + 2 * i], 560) && part[2 + 2 * i] > 800) return false;
        if (part[3 + 2 * i] > 1120) v |= 1u << i;
    }
    if (((v >> 16 ^ v >> 24) & 0xff) != 0xff) return false;             // the command comes again inverted
    *cmd = v >> 16 & 0xff;
    *address = (v ^ v >> 8) % 256 == 0xff ? (int)(v & 0xff) : (int)(v & 0xffff);
    return true;
}

static int init(const char *args) {
    pin = craft_arg_pin(args, "pin");
    if (!craft_arg_power(args) || !craft_pin_take(pin)) return -4;
    craft_pin_mode(pin, CRAFT_PIN_UP);
    last = craft_us();
    return craft_pin_watch(pin, CRAFT_RISING | CRAFT_FALLING, edge, NULL) ? 0 : -3;
}

static bool command(const char *line) {
    const char *a;
    char b[48];
    int address, cmd;
    if (!craft_is_cmd(line, "irrx", &a)) return false;
    const unsigned k = n;
    if (!k || craft_us() - last < QUIET) { craft_reply("nothing yet\n"); return true; }
    if (a && !strcmp(a, "raw")) {
        for (unsigned i = 0; i < k; i++) {
            snprintf(b, sizeof b, i ? " %u" : "%u", part[i]);
            craft_reply(b);
        }
        craft_reply("\n");
        return true;
    }
    if (irrx_nec(&address, &cmd)) snprintf(b, sizeof b, "nec %02x %02x, %u parts\n", address, cmd, k);
    else snprintf(b, sizeof b, "another kind, %u parts%s\n", k, over ? " and more" : "");
    craft_reply(b);
    return true;
}

static const craft_sym_t exports[] = { CRAFT_SYM(irrx_nec), {0} };
CRAFT_MODULE(irrx, "0.1.0", .init = init, .command = command, .exports = exports, .help = "++irrx [raw] (the latest infrared signal)\n")
