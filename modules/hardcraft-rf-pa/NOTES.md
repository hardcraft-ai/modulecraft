# Notes for an AI: switched power amplifier card

**Use it for** more level than a signal source gives: a receiver's overload test, a mixer's drive, losses of a long chain.

- **Line**: ON = 1 turns it on. Off at power-up (R1).
- **Compression at the output** (maker's typical, 1 dB): +21.5 dBm at 400 MHz, +22.5 dBm at 1 and 2 GHz.
- **Gain** (maker's typical): 22 dB at 400 MHz, 16 dB at 1 GHz, 11 dB at 2 GHz; about 10 dB at 2.4 GHz, read between the
  maker's points. Full power at 2.4 GHz so takes about +13 dBm in; two of them in a row when the source gives less.
- **The level is set before it**, with `hardcraft-rf-step-atten`, and seen after it with `hardcraft-rf-power` behind a pad.
- **Off is not an attenuator**: how much goes through an amplifier without supply is not in its datasheet. Set the
  attenuator before it to full as well.
- **Load it before it is turned on**: an attenuator or a 50 Ω load. It is an instrument's part for cables and loads: a low-pass
  filter comes after it (it makes harmonics), and an antenna only where the band's rules allow the power.
- **It can harm what follows**: +22 dBm is more than most receiver inputs and the step attenuator's margin allow. A pad first.
- **It wants 4.8 to 5.2 V, the only card that does**: near the supply's end of the chain, and the supply set to 5.1 or 5.2 V. The
  node's controller can refuse to turn it on when the voltage is too low, if the board gives it a divider on AIN.
- **It is a card of its own**: this sheet and `hardcraft-can-node` make one, on the standard board of 60 × 50 mm (its size,
  connector places and layers are in that module's notes). The parts listed here are the RF half; the controller, the bus,
  the supply and the lights are the node's.
- **As a sheet**: `pcbcraft schematic sheet BOARD.kicad_sch --add hardcraft-rf-pa.kicad_sch --name NAME --nets 5V=+5V,ON=IO0,KIND=KIND,RF_IN=…,RF_OUT=…`,
  beside the node with the same names on its ports. Several RF sheets may share one node on a board: leave their KIND
  ports open then.

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured.
