# Notes for an AI: switched power amplifier

**Use it for** more level than a signal source gives: a receiver's overload test, a mixer's drive, losses of a long chain.

- **Expander (TCA9534)**: P0 = 1 turns it on. Off at power-up (R1). Write the output register (0x01) before the direction
  register (0x03): the output register is 0xFF at power-up, which would turn it on.
- **Compression at the output** (maker's typical, 1 dB): +21.5 dBm at 400 MHz, +22.5 dBm at 1 and 2 GHz.
- **Gain** (maker's typical): 22 dB at 400 MHz, 16 dB at 1 GHz, 11 dB at 2 GHz; about 10 dB at 2.4 GHz, read between the
  maker's points. Full power at 2.4 GHz so takes about +13 dBm in; two of them in a row when the source gives less.
- **The level is set before it**, with `hardcraft-rf-step-atten`, and seen after it with `hardcraft-rf-power` behind a pad.
- **Off is not an attenuator**: how much goes through an amplifier without supply is not in its datasheet. Set the
  attenuator before it to full as well.
- **Load it before it is turned on**: an attenuator or a 50 Ω load. It is an instrument's part for cables and loads: a low-pass
  filter comes after it (it makes harmonics), and an antenna only where the band's rules allow the power.
- **It can harm what follows**: +22 dBm is more than most receiver inputs and the step attenuator's margin allow. A pad first.
- **5 V, 4.8 V at least, at about 100 mA**, more near compression. 3V3 feeds the expander.
- **Its address is chosen by A0, A1 and A2**: 0x20 with all three at GND, up to 0x27. On the module they are solder
  jumpers, on the sheet they are ports: tie each to GND or 3V3 on the board that takes the sheet in. Step attenuators,
  switched LNAs and PAs share the range, so eight of them fit on one I2C bus.
- **It is one link of a chain.** Every controlled RF block has the same ports (RF_IN, RF_OUT, 3V3, SDA, SCL), so sheets
  go one after another on a board. I2C stays on the board; between boards goes CAN FD, through `hardcraft-can-node`.
- **As a sheet**: `pcbcraft schematic sheet BOARD.kicad_sch --add hardcraft-rf-pa.kicad_sch --name NAME --nets 5V=+5V,3V3=+3V3,A0=GND,A1=+3V3,A2=GND,SDA=SDA,SCL=SCL,RF_IN=…,RF_OUT=…`.
  Add it again under another name for a second one.

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured.
