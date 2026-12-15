# Notes for an AI: TSOP38238 infrared receiver

**Use it for** hearing remote controls: it gives the signal without its 38 kHz carrier.

- **Wiring**: a part on three legs, lens towards you, legs down: OUT, GND, VS. Other makers' parts that look the same have
  another order.
- **OUT is upside down**: low while light comes. At rest it is high.
- Marks come out some 50 to 100 µs longer than they were sent and spaces as much shorter (or the other way round, by
  distance): compare with a quarter's tolerance, never exactly.
- It is made for bursts. A carrier left on, or bursts with no pauses, are taken for noise and it goes deaf: a test
  signal must look like a remote's.
- Daylight and some LED lamps shorten its reach. Single stray pulses are normal.
- Remotes with a 36 or 40 kHz carrier are heard too, from nearer.

**Driver**: [irrx.c](irrx.c), `insmod.py PORT irrx.cmod pin=PIN [pwr=PIN]`, then `++irrx` (NEC decoded) or
`++irrx raw`. For other modules: `irrx_nec(&address, &cmd)`. A signal of more than 200 parts (air conditioners) does
not fit.
**Tested**: on a computer, hearing what the driver irtx sends. Not yet on a part.
