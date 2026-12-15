# Notes for an AI: ICS-43434 microphone

**Use it for** how loud it is, or recording: a digital microphone on I2S.

- **3.3 V only.** No regulator, no level shifting: 5 V kills it.
- **It is always listening to the clock**: the controller gives BCLK and LRCL, 64 clocks for each sample; with another
  number it gives nothing sensible. Below some 0.5 MHz of BCLK it sleeps.
- 24 bits, high bit first, one clock after LRCL turns, left in SEL low. Take the value as signed 24 bits.
- The first 100 ms after the clock starts are noise: throw them away.
- The sound comes in through a hole in the board's bottom: do not tape or glue over it.
- The value has an offset: subtract the mean before working out a level.

**Driver**: none yet for craftcore's modules: common/hal.h has no I2S. On a Pico its PIO does it: IoTCraft's room
multitool has code for it, not yet tried on the microphone.
