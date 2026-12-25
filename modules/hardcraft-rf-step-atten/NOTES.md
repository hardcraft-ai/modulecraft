# Notes for an AI: RF step attenuator card

**Use it for** setting a level from a program: a receiver's sensitivity, a transmitter's power behind a fixed pad, the level
of a sweep. Either end may be the input.

- **Lines**: D0 to D6 are 0.25, 0.5, 1, 2, 4, 8 and 16 dB; the seven bits together are the attenuation in dB × 4. A high on
  STEP (30 ns or longer) takes them into use; low holds.
- **Load early, step on time**: write D0 to D6 at leisure, let the timer give STEP. The lines sit on one port of the node's
  controller, so one write sets them all.
- **At power-up it stands at 31.75 dB** and stays there until the first STEP: the attenuator does this by itself when its
  latch is held low, which R1 does.
- **Loss at 0 dB** (maker's typical): 1.3 dB to 1 GHz, 1.6 dB to 2.2 GHz, 1.9 dB (at most 2.4 dB) at 2.4 GHz.
- **Error of a setting** (maker's limit): ±(0.15 dB + 1.5 %) to 2.2 GHz, ±(0.15 dB + 2.5 %) from 2.2 to 3 GHz; at 30 dB and
  2.4 GHz that is ±0.9 dB. A table measured at the frequencies used takes most of it away.
- **Most power in**: +23 dBm of carrier from 48 MHz up. Settled to 0.05 dB in 1.6 µs.
- **It is a card of its own**: this sheet and `hardcraft-can-node` make one, on the standard board of 60 × 40 mm (its size,
  connector places and layers are in that module's notes). The parts listed here are the RF half; the controller, the bus,
  the supply and the lights are the node's.
- **As a sheet**: `pcbcraft schematic sheet BOARD.kicad_sch --add hardcraft-rf-step-atten.kicad_sch --name NAME --nets 3V3=+3V3,D0=IO0,D1=IO1,D2=IO2,D3=IO3,D4=IO4,D5=IO5,D6=IO6,STEP=STEP,KIND=KIND,RF_IN=…,RF_OUT=…`,
  beside the node with the same names on its ports. Several RF sheets may share one node on a board: leave their KIND
  ports open then.

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured.
