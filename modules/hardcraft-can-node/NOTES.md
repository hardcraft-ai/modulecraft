# Notes for an AI: CAN FD bench node

**Use it for** a chain of instruments made of blocks: each board carries this sheet once, its RF blocks hang on the node's
I2C bus, and the boards are joined by one cable from board to board.

- **Why this controller**: the STM32C092 is the least expensive STM32 with CAN FD. The LQFP-32 is chosen over the TSSOP-20
  because the chip's own bootloader speaks CAN in it (on PB0 and PB1, the pins used here) and not in the TSSOP-20: a node can be
  updated over the chain.
- **Pins**: PB0 and PB1 CAN RX and TX; PB6 and PB7 I2C1 SCL and SDA; PA6 (TIM3 channel 1) STEP; PA0 (ADC channel 0) AIN;
  PA5 the LED; PA13 and PA14 SWD; PC14 and PC15 the 24 MHz crystal.
- **Time in step across the chain.** The CAN peripheral stamps the start of every frame, sent and received, with a 16-bit
  counter. One node sends a sync frame; each notes its own stamp of that same frame, so all know the difference of their
  clocks. A second frame says "step at time T", and each node's timer gives the STEP edge at T by hardware, whatever its
  program is doing.
- **Use an outside timer as the stamp's source** (TSCC.TSS = 2): with a switched bit rate the CAN peripheral's own
  counter does not run evenly. That the timer is TIM3 on this chip, as on its relatives, is to be read from the reference
  manual (RM0490) before the program is written. If it is, STEP leaves from the very timer that stamps.
- **How well**: the aim is a few microseconds between nodes; calculated, not measured. A step attenuator settles in 1.6 µs and
  the power meter's filter is slower, so the meter's settling sets the pace of a sweep, not the bus.
- **A sweep**: load the next values over I2C, STEP at T, sample AIN at T + settling, send the reading with its number. The
  signal source belongs to the same chain, or takes STEP on its own trigger input.
- **It is not time-triggered CAN** (TTCAN): nothing about that was found for this chip. The scheme above does not need it.
- **The crystal is needed**: the chip's own oscillator is within 1 % from 0 to 85 °C, too coarse for CAN FD. The chip has no
  PLL, so it all runs at 24 MHz: 1 Mbit/s, and 2 or 4 Mbit/s in the data part.
- **Termination** (JP4) is closed at the two ends of the chain and open everywhere between.
- **The bus lines stand ±14 V**: 24 V from the cable's VCHAIN on CANH or CANL destroys the transceiver, D1 clamps too high to
  save it. The TCAN3414 stands ±58 V; compare its pins 5 and 8 before changing to it.
- **It says who it is**: a node sends its identity (the chip's own number, its blocks and their addresses) at start and
  regularly after, so that a bench finds its members by itself.
- **VCHAIN only passes through**; `hardcraft-bench-supply` makes 5 V and 3.3 V of it.
- **As a sheet**: `pcbcraft schematic sheet BOARD.kicad_sch --add hardcraft-can-node.kicad_sch --name node --nets 3V3=+3V3,SDA=SDA,SCL=SCL,STEP=STEP,AIN=AIN,CANH=CANH,CANL=CANL`.
  SWDIO, SWCLK and NRST go to a debug connector or test pads. One node on a board; the I2C pull-ups are on it.

## A chain on one board

Seven sheets: supply, node, step atten, PA, step atten, LNA, power meter. Every RF_OUT and the next RF_IN share a net name;
SDA, SCL, STEP and AIN are the same net everywhere; the four blocks behind an expander get different addresses.

```
A="pcbcraft schematic sheet BOARD.kicad_sch --add"; P=3V3=+3V3,SDA=SDA,SCL=SCL
$A hardcraft-bench-supply.kicad_sch  --name supply --nets VCHAIN=VCHAIN,5V=+5V,3V3=+3V3
$A hardcraft-can-node.kicad_sch      --name node   --nets $P,STEP=STEP,AIN=AIN,CANH=CANH,CANL=CANL,SWDIO=SWDIO,SWCLK=SWCLK,NRST=NRST
$A hardcraft-rf-step-atten.kicad_sch --name level  --nets $P,STEP=STEP,A0=GND,A1=GND,A2=GND,RF_IN=RF_SRC,RF_OUT=RF_A
$A hardcraft-rf-pa.kicad_sch         --name pa     --nets $P,5V=+5V,A0=+3V3,A1=GND,A2=GND,RF_IN=RF_A,RF_OUT=RF_B
$A hardcraft-rf-step-atten.kicad_sch --name range  --nets $P,STEP=STEP,A0=GND,A1=+3V3,A2=GND,RF_IN=RF_B,RF_OUT=RF_C
$A hardcraft-rf-lna.kicad_sch        --name lna    --nets $P,5V=+5V,A0=+3V3,A1=+3V3,A2=GND,RF_IN=RF_C,RF_OUT=RF_D
$A hardcraft-rf-power.kicad_sch      --name meter  --nets $P,AIN=AIN,RF_IN=RF_D
```

This very chain was put together so and its netlist read back: every net joins the pins it should. Give each `--at X,Y`, about
65 mm apart, and add the connectors: the chain's (VCHAIN, GND, CANH, CANL, twice), SMA, and debug.

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured. No program has been written for it either.
