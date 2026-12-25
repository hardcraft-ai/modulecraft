# Notes for an AI: RF power meter card

**Use it for** the level at any point of a chain, and for levelling a source: read, change the step attenuator, read again.

- **It ends the line**: 50 Ω, nothing goes on from it. To look at a level on its way, take a part of it with a splitter.
- **What it gives**: about 36 mV for each dB at 2.6 GHz (maker's typical), between about 0.2 and 1.7 V.
- **How it is read**: the controller's 12-bit converter samples AIN when the step has settled. One count is about 0.02 dB; the
  mean of many is steadier. Measure the controller's reference with every reading: its supply is within 3 % by itself, which
  would be over 1 dB at the top of the range.
- **Quiet while it measures**: the bus silent, the controller's core asleep, the lights not changing.
- **Range** (maker's typical, within 1 dB): −30 to +15 dBm at 100 MHz, −28 to +17 dBm at 900 MHz, −27.5 to +16 dBm at 2.6 GHz.
- **Damaged above +25 dBm**: a pad first behind any transmitter.
- **It must be told what the voltage means**: a two- or three-point table against a known level, at each frequency used. The
  maker's typical slope without one is an estimate: say so in a report. Its drift with temperature is some tenths of a dB.
- **It sees everything at once**, from 10 MHz to 6 GHz: a harmonic or a Wi-Fi network near by is in the reading. A filter before
  it, and a shield over it.
- **C3 sets averaging**: 10 nF is quick and right for a plain carrier; modulated signals need more (see the maker's table).
- **No DC on RF_IN**: 82.5 Ω stands from it to ground.
- **It is a card of its own**: this sheet and `hardcraft-can-node` make one, on the standard board of 60 × 50 mm (its size,
  connector places and layers are in that module's notes). The parts listed here are the RF half; the controller, the bus,
  the supply and the lights are the node's.
- **As a sheet**: `pcbcraft schematic sheet BOARD.kicad_sch --add hardcraft-rf-power.kicad_sch --name NAME --nets 3V3=+3V3,AIN=AIN,KIND=KIND,RF_IN=…`,
  beside the node with the same names on its ports. Several RF sheets may share one node on a board: leave their KIND
  ports open then.

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured.
