# Notes for an AI: BH1750 STEMMA QT

**Use it for** how light it is, in lux, about as an eye sees it. Not for colour.

- **Wiring**: the Qwiic socket with a cable to loose ends (black GND, red V+, blue SDA, yellow SCL), or the header. A pin
  can be its supply.
- **Address** 0x23, or 0x5C with ADDR high. The driver tries both.
- **Talking to it**: no registers: one command byte at a time. 0x01 on, 0x10 measure on and on; then read two bytes, high
  first, and divide by 1.2. The first result takes 180 ms; before it you read 0, which is not darkness.
- It must see the light: a box needs a window, and the glass is worth a correction factor.
- Full sun (100 000 lux) is past its range: it stops at 54 612.

**Driver**: [bh1750.c](bh1750.c), `insmod.py PORT bh1750.cmod sda=PIN scl=PIN [pwr=PIN] [addr=5c]`, then `++bh1750`.
For other modules: `bh1750_read(&lux)`.
**Tested**: on a computer. Not yet on a module.
