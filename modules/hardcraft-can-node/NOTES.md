# Notes for an AI: CAN FD card node

**Use it for** any instrument card that is to join a chain: this sheet and an RF sheet make a card, and cards are joined with
one 4-wire cable from each to the next. Nothing else is needed: power, commands and timing all come along it.

## Wiring a chain

- **Two connectors, the same on every card** (J3 and J4, Molex Micro-Fit 3.0 43045-0400, two rows of two, joined pin to pin): 1 GND, 2 5V, 3 CAN−, 4 CAN+.
  Any card, any order, either connector. It is keyed and locks.
- **The cable is bought ready**: Molex 214755-1041 (150 mm), 214755-1042 (300 mm), 214755-1043 (600 mm), socket to socket, 18 AWG.
  It is the **dual-row** kind; single-row cables of the same family are sold beside it and do not fit.
- **The connector is tested for 30 matings by its maker**: enough to build sets, not for daily plugging. Leave the chain joined where you can.
- **Read the first cable with a meter before power**: whether its pin 1 goes to pin 1 was not found in any document. Crossed, it would
  put the supply on the wrong pins.
- **END** is switched on at the two cards at the ends of the chain, off at all between. Every card has the termination; the
  switch takes both halves of it off the lines, so a card between the ends loads them with nothing.
- **Nothing on a card decides how the set is powered: the cable does.** Three ways, no jumper to set:
  - *The computer's CAN adapter gives the 5 V*: all four wires to it. Simplest; the set shares the computer's ground.
  - *The set has a supply of its own and shares the ground*: 5 V from the supply into the chain; GND, CAN− and CAN+ to the adapter.
  - *The set floats*: a supply of its own, and an adapter whose CAN side is isolated. Then the computer's noise stays out of
    the measurement. An instrument on the RF line that is earthed ties the set to earth again by its coaxial cable.
  - CAN− and CAN+ alone to an adapter that is not isolated is not a floating set but a gamble: the grounds may stand further
    apart than the ±30 V the receivers work with.
- **One 5 V supply for the whole chain**, set to 5.1 to 5.2 V. Every card needs 4.5 V
  or more; a power amplifier card needs 4.8 V, so it goes near the supply. Never above 5.5 V: the chips are destroyed above
  6 V, and D1 clamps spikes, not a wrong supply. In 18 AWG 1 A loses about 6 mV over 150 mm there and back,
  the contacts not counted.
- **The transceiver is chosen for wiring nobody foresaw** (maker's figures): the bus lines stand ±70 V, work with ±30 V between
  the grounds, take 15 kV of static by contact without power and 8 kV with it, and a card without power leaves the bus alone.

## The controller

- **Why this one**: the STM32C092 is the least expensive STM32 with CAN FD. The LQFP-32 is chosen over the TSSOP-20
  because the chip's own bootloader speaks CAN in it (on PB0 and PB1, the pins used here): a card can be updated over the chain.
- **Pins**: PB0 and PB1 CAN RX and TX; IO0 to IO7 are PB2 to PB9, one port, so one write sets them together (IO4 and IO5 can also be
  I2C1 SCL and SDA); STEP is PA6 (TIM3 channel 1); AIN is PA0 (ADC channel 0); PA1, PA2 and PA3 the lights BUS, RF and ERR;
  PA4 KIND; PA13 and PA14 SWD, on J5 (the usual 10-pin, 1.27 mm debug connector); PC14 and PC15 the 40 MHz crystal.
- **KIND: one program for every card.** R4 (10 kΩ to 3.3 V) and a resistor on the RF sheet make a voltage that says what the
  card is: 1 kΩ step attenuator, 2.2 kΩ low-noise amplifier, 4.7 kΩ power amplifier, 10 kΩ power meter, open for a card not on this list.
- **It says who it is**: a card sends its identity (the chip's own number and its kind) at start and regularly after, so
  that a chain is found and drawn without anyone setting an address.
- **40 MHz, not 24**: the crystal's harmonics keep out of 863 to 870 MHz (24 MHz has one at 864) and of 433 MHz, and 40 MHz
  divides into 1, 2, 4 and 5 Mbit/s without a remainder. In the 2.4 GHz band they fall on 2400, 2440 and 2480 MHz: keep a wanted carrier off those.
  The chip has no PLL, so everything runs at 40 MHz. Switch its own 48 MHz oscillator off once the crystal runs: its 18th harmonic is 864 MHz.
  Its own oscillator (1 %) is too coarse for CAN FD.

## Time in step

- **The CAN peripheral stamps the start of every frame**, sent and received, with a 16-bit counter. One card sends a sync frame;
  each notes its own stamp of that same frame, so all know the difference of their clocks. A second frame says "step at time
  T", and each card's timer gives the STEP edge at T by hardware, whatever its program is doing.
- **Use an outside timer as the stamp's source** (TSCC.TSS = 2): with a switched bit rate the CAN peripheral's own counter does
  not run evenly. That the timer is TIM3 on this chip, as on its relatives, is to be read from the reference manual
  (RM0490) before the program is written. If it is, STEP leaves from the very timer that stamps.
- **How well**: the aim is a few microseconds between cards; calculated, not measured. The transceiver adds about the same
  delay on every card (110 ns round trip, typical). The power meter's settling sets the pace of a sweep, not the bus.
- **A sweep**: load the next values, STEP at T, sample AIN at T + settling with the bus silent, then send the readings.
- **It is not time-triggered CAN** (TTCAN): nothing about that was found for this chip. The scheme above does not need it.

## The lights

Same places and colours on every card: **PWR** green, 3.3 V is there; **BUS** blue, the chain is heard; **RF** yellow, the card acts on the
signal (amplifier on or in the path, attenuation changing); **ERR** red, something is wrong. They are on or off, never
dimmed by pulses: pulses would be seen beside a carrier.

## The standard card

| | |
| --- | --- |
| Board | 60 × 50 mm, 1.6 mm, six layers |
| Screws | M3 at 4 mm from both edges in every corner |
| Chain connectors | lower edge, middles at 14.5 and 45.5 mm from the left |
| END switch, SWD | between them, at 30 mm: the switch 4 mm up, the SWD header 12 mm up |
| SMA | left (RF_IN) and right (RF_OUT) edge, 34 mm up: cards in a row join with a plain SMA male-to-male adapter |
| Lights | a row 18 mm up, at 40, 44, 48 and 52 mm |
| RF half | from 26 mm up |

Measures are to the lower left corner, connectors down. They hold for every card, so one box, one rack and one cable length fit all.

- **Layers**: RF and parts on top, ground, ground, supplies and slow lines, ground, the rest at the bottom. Three whole grounds, cut by
  nothing: the slow lines run between two of them, under the shield and not through it. With 0.21 mm to the first ground a 50 Ω line is
  0.37 mm wide, close to the width of the small parts' lands.
- **RF line** 50 Ω over the ground, straight from SMA to SMA, vias to ground close along it, nothing digital crossing it.
- **A place for a shield on every card**: the frame Laird BMI-S-209-F (29.4 × 18.5 mm), its middle at 30, 37 mm, and the lid BMI-S-209-C that
  snaps on. The frame's lands are left open 3 mm from its middle, which is where the RF line goes in and out. The RF sheet's parts stand
  inside it, the controller's outside. It is not fitted until a measurement asks for it.
- **The crystal** on the controller's far side from the RF line; the choke, FB1 and D1 right at the connectors.
- **5 V and GND between the two connectors** as wide copper: the whole chain's current passes through every card.
- **The mounting holes are not joined to ground**, and no copper lies under the screw heads: a metal box would otherwise earth a floating set.
- **CAN− and CAN+ side by side** from connector to connector, between two grounds, with short branches up to the choke and the END switch.
- **No switching regulator on a card.** That is why the cable carries 5 V.

## A card from two sheets

```
A="pcbcraft schematic sheet CARD.kicad_sch --add"
$A hardcraft-can-node.kicad_sch      --name node --at 40,40  --nets 5V=+5V,3V3=+3V3,STEP=STEP,AIN=AIN,KIND=KIND,IO0=IO0,IO1=IO1,IO2=IO2,IO3=IO3,IO4=IO4,IO5=IO5,IO6=IO6,IO7=IO7
$A hardcraft-rf-step-atten.kicad_sch --name rf   --at 140,40 --nets 3V3=+3V3,D0=IO0,D1=IO1,D2=IO2,D3=IO3,D4=IO4,D5=IO5,D6=IO6,STEP=STEP,KIND=KIND,RF_IN=RF_IN,RF_OUT=RF_OUT
```

Then the two SMA connectors, and the card is whole: chain connectors, SWD and lights are on the node's sheet.

- **Of the bill**: the choke's own drawing could not be read; compare its lands with the footprint before a board is ordered. Any 51 or
  100 µH CAN choke of that size does.

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured. No program has been written for it either.
