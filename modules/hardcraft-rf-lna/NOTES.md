# Notes for an AI: switched low-noise amplifier

**Use it for** a signal too weak for the meter or receiver after it, taken in only when it is needed: a sweep can go over a
wide range of levels without anyone turning a cable.

- **Expander (TCA9534)**: P1 = 1 turns the amplifier's supply on, P0 = 1 sends the signal through it. P0 = 0 passes it by.
- **The order**: supply on (P1), wait 10 ms, then into the path (P0). Back: out of the path first, then the supply off.
- **At power-up the signal goes past** and the amplifier is off: R1 and R2 see to it before the first I2C message. Write the
  output register (0x01) before the direction register (0x03): the output register is 0xFF at power-up.
- **Gain of the amplifier** (maker's typical): 22 dB at 400 MHz, 16 dB at 1 GHz, 11 dB at 2 GHz and 8 dB at 3 GHz; about 10 dB
  at 2.4 GHz, read between those. The switches take about 0.2 dB each. Measure the gain at the frequencies used.
- **Noise figure** (maker's typical): 0.6 dB at 1 GHz, 0.9 dB at 2 GHz; the input switch adds its own loss.
- **5 V, 4.8 V at least, at about 100 mA**, from a quiet supply. 3V3 feeds the switches and the expander.
- **Most power in**: +21 dBm below 2 GHz is the amplifier's limit for damage; for a true reading stay 10 dB or more under
  its compression, +22 dBm at the output. Past the amplifier, the switches take +26 dBm.
- **Its address is chosen by A0, A1 and A2**: 0x20 with all three at GND, up to 0x27. On the module they are solder
  jumpers, on the sheet they are ports: tie each to GND or 3V3 on the board that takes the sheet in. Step attenuators,
  switched LNAs and PAs share the range, so eight of them fit on one I2C bus.
- **It is one link of a chain.** Every controlled RF block has the same ports (RF_IN, RF_OUT, 3V3, SDA, SCL), so sheets
  go one after another on a board. I2C stays on the board; between boards goes CAN FD, through `hardcraft-can-node`.
- **As a sheet**: `pcbcraft schematic sheet BOARD.kicad_sch --add hardcraft-rf-lna.kicad_sch --name NAME --nets 5V=+5V,3V3=+3V3,A0=+3V3,A1=GND,A2=GND,SDA=SDA,SCL=SCL,RF_IN=…,RF_OUT=…`.
  Add it again under another name for a second one.

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured.
