# Notes for an AI: infrared transmitter

**Use it for** sending a remote control's signals: lamps, televisions, heat pumps.

- **Wiring**: 5 V (on a Pico VSYS or VBUS), ground, and SIG from a pin **with PWM**: which pins have it is in the
  `NOTES.md` of the chip in craftcore.
- **Never leave SIG high.** 100 mA through the LEDs is meant for bursts, a third of the time at most; held on, they
  overheat. The driver starts low and ends low.
- The eye does not see it; most phone cameras do (the front one, if the back one has a filter).
- The carrier is 38 kHz for most remotes; Sony's is 40, some are 36.
- A heat pump's remote sends its whole state in every press: to set one, send a state that was recorded.

**Driver**: [irtx.c](irtx.c), `insmod.py PORT irtx.cmod pin=PIN [hz=38000]`, then `++irtx nec 04 08` or `++irtx raw
9000 4500 560 …`, as `++irrx raw` of a [TSOP38238](../vishay-tsop38238) gives it. For other modules:
`irtx_nec(address, cmd)`. The program waits while it sends (70 ms for NEC).
**Tested**: on a computer against the driver irrx; loaded and run on a Raspberry Pi Pico without the LEDs.
