# Notes for an AI: nRF52 DK

**Use it for** Bluetooth LE and other 2.4 GHz radio, with a debugger on the board.

- What each pin can do and the chip's pitfalls: craftcore's
  [fw-nrf52/NOTES.md](https://github.com/hardcraft-ai/craftcore/blob/main/fw-nrf52/NOTES.md).
- **The supply is 3.0 V, not 3.3 V.** A module that asks for 3.3 V may still work from its VDD, but 5 V modules with a
  regulator want the board's 5V pin.
- **Its one UART goes to the J-Link's serial port** (P0.06, P0.08): a module with a serial port, like a radar, has none left.
- P0.13 to P0.16 are the buttons and P0.17 to P0.20 the LEDs, both low when on; P0.21 is reset.
- SDA and SCL are by custom P0.26 and P0.27, but any pin will do.
- Programs go in through the J-Link on the board, also from craftcore's console in the browser.

**Tested**: craftcore's pins, timers, ADC, PWM and SPI, and loading a module, on one.
