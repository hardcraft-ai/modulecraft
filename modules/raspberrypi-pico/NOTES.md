# Notes for an AI: Raspberry Pi Pico

**Use it for** nearly anything that has no radio: three ADC pins, PWM on all pins, two UARTs, USB.

- What each pin can do (UART, SPI, ADC, PWM) and the chip's pitfalls: craftcore's
  [fw-pico/NOTES.md](https://github.com/hardcraft-ai/craftcore/blob/main/fw-pico/NOTES.md).
- **Pins at the edge**: 40 (VBUS) is USB's 5 V, 39 (VSYS) the input for another supply, 36 (3V3) gives 300 mA. Eight
  pins are ground; 33 is the analog one and fine as a ground for anything quiet.
- A pin gives a few milliamps: enough to feed a small sensor, which the program can then turn off and on. Not a display,
  a radar or a relay.
- Hold BOOTSEL while plugging it in to get the drive that takes a `.uf2`. With craftcore on it, updates go over USB and
  the button is not needed.
- The Pico W differs by its radio: the LED is behind it, and its antenna end wants to be free of wires and metal.

**Tested**: craftcore's pins, timers, ADC, PWM, UART and SPI, and loading modules, on one.
