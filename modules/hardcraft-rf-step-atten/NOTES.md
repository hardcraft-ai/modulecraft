# Notes for an AI: RF step attenuator

**Use it for** setting a level from a program: a receiver's sensitivity, a transmitter's power behind a fixed pad, the level
of a sweep. Either end may be the input.

- **Expander (TCA9534)**: P0 to P6 are 0.25, 0.5, 1, 2, 4, 8 and 16 dB; the byte is the attenuation in dB × 4. P7 is the latch.
- **At power-up it stands at 31.75 dB** and stays there until the first latch: the attenuator does this by itself when its
  latch is held low, which R2 does.
- **Two ways to step.** With a bench: write the value, leave P7 an input, and give a pulse on STEP (30 ns or longer) when it
  is time. Alone: write the value with P7 = 0, then P7 = 1, then P7 = 0.
- **First of all** write the output register (0x01), then the direction register (0x03): in the other order the expander's
  power-up value 0xFF is put out, and P7 high opens the latch.
- **Loss at 0 dB** (maker's typical): 1.3 dB to 1 GHz, 1.6 dB to 2.2 GHz, 1.9 dB (at most 2.4 dB) at 2.4 GHz.
- **Error of a setting** (maker's limit): ±(0.15 dB + 1.5 %) to 2.2 GHz, ±(0.15 dB + 2.5 %) from 2.2 to 3 GHz; at 30 dB and
  2.4 GHz that is ±0.9 dB. A table measured at the frequencies used takes most of it away.
- **Most power in**: +23 dBm of carrier from 48 MHz up. Settled to 0.05 dB in 1.6 µs.
- **Its address is chosen by A0, A1 and A2**: 0x20 with all three at GND, up to 0x27. On the module they are solder
  jumpers, on the sheet they are ports: tie each to GND or 3V3 on the board that takes the sheet in. Step attenuators,
  switched LNAs and PAs share the range, so eight of them fit on one I2C bus.
- **It is one link of a chain.** Every controlled RF block has the same ports (RF_IN, RF_OUT, 3V3, SDA, SCL), so sheets
  go one after another on a board. I2C stays on the board; between boards goes CAN FD, through `hardcraft-can-node`.
- **As a sheet**: `pcbcraft schematic sheet BOARD.kicad_sch --add hardcraft-rf-step-atten.kicad_sch --name NAME --nets 3V3=3V3,A0=GND,A1=GND,A2=GND,SDA=SDA,SCL=SCL,STEP=STEP,RF_IN=…,RF_OUT=…`.
  Add it again under another name for a second one.

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured.
