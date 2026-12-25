# Notes for an AI: bench supply

**Use it for** every board of a chain: 12 or 24 V goes along the cable, and each board makes its own 5 V and 3.3 V.

- **In**: 8 to 28 V. The regulator takes 32 V at most and nothing here clamps a spike above it: no long cable plugged in live at 28 V.
- **Out**: 5 V at up to 2 A by the regulator's maker, 3.3 V at up to 600 mA by its own; the heat decides on a small board.
  The 3.3 V regulator loses 1.7 V × its current.
- **It switches at about 1.1 MHz**: the RF blocks have a ferrite bead and a coil at the amplifier's supply, and how much is
  still seen beside a carrier has to be measured. Keep its coil at the far end from the RF line.
- **As a sheet**: `pcbcraft schematic sheet BOARD.kicad_sch --add hardcraft-bench-supply.kicad_sch --name supply --nets VCHAIN=VCHAIN,5V=+5V,3V3=+3V3`.

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured.
