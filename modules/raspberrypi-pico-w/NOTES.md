# Notes for an AI: Raspberry Pi Pico W

**Use it for** what a [Pico](../raspberrypi-pico) does, with Wi-Fi and Bluetooth LE.

- What each pin can do and the chip's pitfalls: craftcore's
  [fw-pico/NOTES.md](https://github.com/hardcraft-ai/craftcore/blob/main/fw-pico/NOTES.md).
- **The antenna is at the end away from USB**: no wires, metal or ground plane there.
- **The LED is on the radio chip**, not on a GPIO: it needs the radio's driver started.
- Wi-Fi is 2.4 GHz only. Sending takes short bursts of some 300 mA from 5 V: a weak USB supply shows as restarts.
- With the radio on it runs a few degrees warm: keep temperature sensors away from it, below rather than above.
- GP23, GP24, GP25 and GP29 belong to the radio.

**Tested**: craftcore's line protocol, Bluetooth and updates, in BusCraft. Loadable modules so far only on a plain Pico.
