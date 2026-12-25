# Notes for an AI: RF power meter

**Use it for** the level at any point of a chain, and for levelling a source: read, change the step attenuator, read again.

- **It ends the line**: 50 Ω, nothing goes on from it. To look at a level on its way, take a part of it with a splitter.
- **What it gives**: about 36 mV for each dB at 2.6 GHz (maker's typical), between about 0.2 and 1.7 V. The converter's
  range of 2.048 V covers it all.
- **Two ways to read it.** Over I2C (MCP3421, address 0x68, one on a bus): 18 bits at 3.75 readings a second, 12 bits at 240.
  In a sweep: a controller's own converter samples AIN at the step; 12 bits over 3.3 V make about 0.02 dB a count.
- **Range** (maker's typical, within 1 dB): −30 to +15 dBm at 100 MHz, −28 to +17 dBm at 900 MHz, −27.5 to +16 dBm at 2.6 GHz.
- **Damaged above +25 dBm**: a pad first behind any transmitter.
- **It must be told what the voltage means**: a two- or three-point table against a known level, at each frequency used. The
  maker's typical slope without one is an estimate: say so in a report. Its drift with temperature is some tenths of a dB.
- **It sees everything at once**, from 10 MHz to 6 GHz: a harmonic or a Wi-Fi network near by is in the reading. A filter before it.
- **C3 sets averaging**: 10 nF is quick and right for a plain carrier; modulated signals need more (see the maker's table).
- **No DC on RF_IN**: 82.5 Ω stands from it to ground.
- **The controller's share of a chain**: Every controlled RF block has the same ports (RF_IN, RF_OUT, 3V3, SDA, SCL), so sheets
  go one after another on a board. I2C stays on the board; between boards goes CAN FD, through `hardcraft-can-node`.
- **As a sheet**: `pcbcraft schematic sheet BOARD.kicad_sch --add hardcraft-rf-power.kicad_sch --name NAME --nets 3V3=+3V3,SDA=SDA,SCL=SCL,AIN=AIN,RF_IN=…`.
  Add it again under another name for a second one.

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured.
