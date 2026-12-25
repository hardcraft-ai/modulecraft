# Notes for an AI: switched low-noise amplifier card

**Use it for** a signal too weak for the meter or receiver after it, taken in only when it is needed: a sweep can go over a
wide range of levels without anyone turning a cable.

- **Lines**: ON = 1 turns the amplifier's regulator on, PATH = 1 sends the signal through it. PATH = 0 passes it by.
- **The order**: ON, wait 10 ms, then PATH. Back: PATH low first, then ON low.
- **At power-up the signal goes past** and the amplifier is off: R1 and R2 hold both lines low.
- **Its own regulator** (LP5907, 6.5 µV rms of noise by its maker) keeps the controller's and the cable's noise out of the
  amplifier, and makes the gain independent of how far along the cable the card is.
- **Gain of the amplifier** (maker's typical at 3 V; it runs at 3.3 V): 21.6 dB at 400 MHz, 15.8 dB at 1 GHz, 10.6 dB at 2 GHz,
  7.7 dB at 3 GHz; about 9.5 dB at 2.4 GHz, read between those. Each switch takes about 0.2 dB. Measure it at the frequencies used.
- **Noise figure** (maker's typical): 0.6 dB at 1 GHz, 0.9 dB at 2 GHz; the input switch adds its own loss.
- **Compression at the output** (maker's typical at 3 V, 1 dB): +18 to +19 dBm from 400 MHz to 2 GHz. Stay 10 dB or more under it for
  a true reading.
- **Most power in**: +21 dBm below 2 GHz is the amplifier's limit for damage. Past the amplifier, the switches take +26 dBm.
- **It is a card of its own**: this sheet and `hardcraft-can-node` make one, on the standard board of 60 × 40 mm (its size,
  connector places and layers are in that module's notes). The parts listed here are the RF half; the controller, the bus,
  the supply and the lights are the node's.
- **As a sheet**: `pcbcraft schematic sheet BOARD.kicad_sch --add hardcraft-rf-lna.kicad_sch --name NAME --nets 5V=+5V,3V3=+3V3,ON=IO0,PATH=IO1,KIND=KIND,RF_IN=…,RF_OUT=…`,
  beside the node with the same names on its ports. Several RF sheets may share one node on a board: leave their KIND
  ports open then.

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured.
