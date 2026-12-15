// SPDX-License-Identifier: Apache-2.0
// ld2410: the reports of an LD2410C presence radar. A module for craftcore (common/mod.h), on a chip with a free UART.
// Arguments: tx=PIN rx=PIN as the controller sees them (its rx is the radar's TX); tx may be left out, as the radar
// reports unasked.
//
//   ++radar     moving+still, moving at 140 cm (62), still at 150 cm (100)
//
// Some ten reports a second, in frames: F4 F3 F2 F1, length (2 bytes, low first), the report, F8 F7 F6 F5. The report:
// 02 AA, state, distance and energy of what moves, then of what is still. Its engineering reports (01 AA) start the same.
#include <stdio.h>
#include <string.h>

#include "mod.h"

static int uart;
static uint8_t frame[64];
static unsigned pos;
static uint32_t frames, bad, last;                      // last: when the latest report came
static struct { uint8_t state, move_energy, still_energy; uint16_t move_cm, still_cm; } now;

static const uint8_t head[4] = { 0xf4, 0xf3, 0xf2, 0xf1 }, tail[4] = { 0xf8, 0xf7, 0xf6, 0xf5 };

static void byte(uint8_t c) {
    if (pos < 4) {
        if (c != head[pos]) pos = 0;
        if (c == head[pos]) frame[pos++] = c;
        return;
    }
    frame[pos++] = c;
    if (pos < 6) return;
    const unsigned n = (unsigned)(frame[4] | frame[5] << 8);
    if (n < 9 || n + 10 > sizeof frame) { bad++; pos = 0; return; }
    if (pos < n + 10) return;
    pos = 0;
    const uint8_t *p = frame + 6;
    if (memcmp(p + n, tail, 4) || (p[0] != 1 && p[0] != 2) || p[1] != 0xaa) { bad++; return; }
    now.state = p[2] & 3;
    now.move_cm = (uint16_t)(p[3] | p[4] << 8);
    now.move_energy = p[5];
    now.still_cm = (uint16_t)(p[6] | p[7] << 8);
    now.still_energy = p[8];
    frames++;
    last = craft_ms();
}

// 0 nobody, 1 somebody moves, 2 somebody is still, 3 both; -1: no report for a second. Distances in centimetres
int radar_read(int *move_cm, int *still_cm) {
    if (!frames || craft_ms() - last > 1000) return -1;
    *move_cm = now.move_cm;
    *still_cm = now.still_cm;
    return now.state;
}

static void poll(void) {
    uint8_t b[32];
    size_t n = craft_uart_read(uart, b, sizeof b);
    for (size_t i = 0; i < n; i++) byte(b[i]);
}

static int init(const char *args) {
    uart = craft_uart_open(craft_arg_pin(args, "tx"), craft_arg_pin(args, "rx"), 256000);
    return uart < 0 ? -4 : 0;                           // the chip has no UART for these pins
}

static bool command(const char *line) {
    static const char *const names[] = { "nobody", "moving", "still", "moving+still" };
    const char *a;
    char b[96];
    int m, s, state;
    if (!craft_is_cmd(line, "radar", &a)) return false;
    if ((state = radar_read(&m, &s)) < 0)
        snprintf(b, sizeof b, "error: no reports (%lu so far, %lu broken)\n", (unsigned long)frames, (unsigned long)bad);
    else snprintf(b, sizeof b, "%s, moving at %d cm (%d), still at %d cm (%d)\n", names[state], m, now.move_energy, s, now.still_energy);
    craft_reply(b);
    return true;
}

static const craft_sym_t exports[] = { CRAFT_SYM(radar_read), {0} };
CRAFT_MODULE(ld2410, "0.1.0", .init = init, .command = command, .poll = poll, .exports = exports, .help = "++radar (who is there, how far)\n")
