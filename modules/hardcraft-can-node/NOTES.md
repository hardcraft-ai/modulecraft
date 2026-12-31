# Notes for an AI: CAN FD card node

**Use it for** any instrument card that is to join a chain: this sheet and an RF sheet make a card, and cards are joined with
one 4-wire cable from each to the next. Nothing else is needed: power, commands and timing all come along it.
A board that has a controller of its own takes `hardcraft-can-port`: the same connectors, transceiver and termination without this controller.

## Wiring a chain

- **Two connectors, IN (J3, left) and OUT (J4, right)**, Molex Micro-Lock Plus 2.0, 5055780471, four in a row, 5.9 mm high.
  IN: 1 GND, 2 5V, 3 CAN−, 4 CAN+. OUT: 1 CAN+, 2 CAN−, 3 5V, 4 GND. Any card, any order, but **a cable always goes from an
  OUT to an IN**. Both are keyed and lock. Two nails hold each to the board; they are joined to ground.
- **The cable is bought ready**: Molex 2181011041 (100 mm), 2181011042 (150 mm), 2181011043 (300 mm), 2181011044 (600 mm),
  socket to socket, 22 AWG, 3 A. For one of your own: housing 5055700401 with terminals 5055721000.
- **The connector is tested for 30 matings by its maker**: enough to build sets, not for daily plugging. Leave the chain joined where you can.
- **The cable crosses its wires**: its maker's drawing (2181011040, revision A) joins 1 to 4, 2 to 3, 3 to 2 and 4 to 1. That is
  why OUT is numbered the other way round. IN to IN or OUT to OUT puts 5 V on CAN− and ground on CAN+: 5 V and ground never
  meet, the bus is dead until the cable is moved, and by the transceiver's figures (±70 V on its bus lines) nothing breaks.
- **Boards up to 0.5.1 of this module had Molex Micro-Fit 3.0** (43045-0400). The two do not mate; no adapter is planned.
- **A cable made by hand** follows the names too, not the numbers: GND to GND, 5V to 5V. What feeds the chain (a CAN adapter, a supply) is wired as an OUT.
- **END** is switched on at the two cards at the ends of the chain, off at all between. Every card has the termination; the
  switch takes both halves of it off the lines (on: the lever towards IN), so a card between the ends loads them with nothing.
- **Nothing on a card decides how the set is powered: the cable does.** Three ways, no jumper to set:
  - *The computer's CAN adapter gives the 5 V*: all four wires to it. Simplest; the set shares the computer's ground.
  - *The set has a supply of its own and shares the ground*: 5 V from the supply into the chain; GND, CAN− and CAN+ to the adapter.
  - *The set floats*: a supply of its own, and an adapter whose CAN side is isolated. Then the computer's noise stays out of
    the measurement. An instrument on the RF line that is earthed ties the set to earth again by its coaxial cable.
  - CAN− and CAN+ alone to an adapter that is not isolated is not a floating set but a gamble: the grounds may stand further
    apart than the ±30 V the receivers work with.
  - *One board floats, the set does not*: a meter whose ground belongs to what it measures, or a board that a computer also
    feeds by USB. That board has a controller of its own, joins the chain through `hardcraft-can-port-iso` and takes its 5 V
    from the chain through `hardcraft-chain-supply`; the cards beside it are joined as ever.
- **One 5 V supply for the whole chain**, set to 5.1 to 5.2 V. Every card needs 4.5 V
  or more; a power amplifier card needs 4.8 V, so it goes near the supply. Never above 5.5 V: the chips are destroyed above
  6 V, and D1 clamps spikes, not a wrong supply.
- **The chain carries 1.5 A at the most, all its boards together, and what feeds it limits the current to 2 A.** The connector
  is good for 3.4 A a contact and the ready cable for 3 A, so a chain in overload stays inside both. The limit belongs to
  the source, once: a resettable fuse on every card would add its resistance to each link. A source without a
  limiter of its own gets one, such as TPS259474 with 1.65 kΩ at ILM (1.8 to 2.2 A), which also stops current flowing back.
- **Add up the set before it is joined**: a card of this kind takes 80 mA and its RF half; a board that lives off
  `hardcraft-chain-supply` 250 mA at 175 mA out and 600 mA at 450 mA. Two such boards at full load and three cards fill the 1.5 A.
- **The cable sets the length sooner than the fuse does.** Reckoned for a 300 mm link, there and back: 22 AWG 32 mΩ and four contacts
  40 mΩ when new (80 mΩ is what the maker allows after wear), so 0.07 to 0.11 V at 1 A and 0.11 to 0.17 V at 1.5 A, each link that carries it.
  With many links or much current, feed the chain in the middle, or put the hungry boards next to the supply.
- **The transceiver is chosen for wiring nobody foresaw** (maker's figures): the bus lines stand ±70 V, work with ±30 V between
  the grounds, take 15 kV of static by contact without power and 8 kV with it, and a card without power leaves the bus alone.

## The controller

- **Why this one**: the STM32C092 is the least expensive STM32 with CAN FD.
- **Pins**: PB0 and PB1 CAN RX and TX; IO0 to IO7 are PB2 to PB9, one port, so one write sets them together (IO4 and IO5 can also be
  I2C1 SCL and SDA); STEP is PA6 (TIM3 channel 1); AIN is PA0 (ADC channel 0); PA1, PA2 and PA3 the lights BUS, RF and ERR;
  ID0 to ID4 are PA8, PA9, PC6, PA10 and PA11, REV0 and REV1 PA12 and PA15; PA13 and PA14 SWD, on J5 (the usual 10-pin,
  1.27 mm debug connector); PC14 and PC15 the 40 MHz crystal. Free: PA4, PA5 and PA7, all three with the converter behind them.
- **The board's identity is in copper: ID0 to ID4 and REV0, REV1.** A pin is joined to ground (0) or left open (1); there is no
  resistor. At start the program switches the chip's own pull-ups on, reads them, and switches them off again. One program
  serves every card. ID0 to ID3 are the kind, lowest bit first; ID4 makes the number of ones even, so one bad joint reads as an
  unknown card and not as another kind.

  | kind | to ground | open |
  | --- | --- | --- |
  | 1 step attenuator | ID1, ID2, ID3 | ID0, ID4 |
  | 2 low-noise amplifier | ID0, ID2, ID3 | ID1, ID4 |
  | 3 power amplifier | ID2, ID3, ID4 | ID0, ID1 |
  | 4 power meter | ID0, ID1, ID3 | ID2, ID4 |
  | none (unknown) | nothing | all |

  REV0 and REV1 count the board's revisions: both open is the first, REV0 to ground the second, REV1 the third, both the fourth.
  A new kind takes the next number, up to 14; a kind of your own is best counted down from 14.
- **Updates**: the first program goes in through SWD. After it the card's own bootloader takes new ones over the chain, a
  part at a time. The bootloader in the chip's ROM is not used.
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
  not run evenly. On this chip the timer is TIM3 (RM0490, FDCAN_TSCC), so STEP leaves from the very timer that stamps.
- **How well**: the aim is a few microseconds between cards; calculated, not measured. The transceiver adds about the same
  delay on every card (110 ns round trip, typical). The power meter's settling sets the pace of a sweep, not the bus.
- **A sweep**: load the next values, STEP at T, sample AIN at T + settling with the bus silent, then send the readings.
- **It is not time-triggered CAN** (TTCAN): nothing about that was found for this chip. The scheme above does not need it.

## The lights

Same places and colours on every card, the name printed under each: **PWR** green, 3.3 V is there; **BUS** blue, the chain is heard; **RF** yellow, the card acts on the
signal (amplifier on or in the path, attenuation changing); **ERR** red, something is wrong. They are on or off, never
dimmed by pulses: pulses would be seen beside a carrier.

## The standard card

| | |
| --- | --- |
| Board | 60 × 50 mm, 1.6 mm, six layers |
| Screws | M3 at 4 mm from both edges in every corner |
| Chain connectors | lower edge, middles at 14.5 and 45.5 mm from the left, mating faces at the edge (the footprint's origin 6.2 mm up) |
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
  snaps on. The frame's walls have openings 3 mm wide and 0.5 mm high, 3 mm from the middle; the RF line goes in and out through the middle of one. The RF sheet's parts stand
  inside it, the controller's outside. It is not fitted until a measurement asks for it.
- **The crystal** on the controller's far side from the RF line; the choke, FB1 and D1 right at the connectors.
- **C12 (100 µF, electrolytic) stands after FB1, on the card's own 5 V.** A cable plugged in live makes the ceramic capacitors ring: calculated, up to 9 V
  without C12, where the regulator stands 6 V; with it 5.5 V at most, its resistance being 0.36 Ω. Before FB1, on the chain, it would not do: FB1 and C4 ring by themselves.
  Do not replace it with a ceramic one: its own resistance is what damps.
- **D6, the guard diode on CAN− and CAN+ (ESD2CANFD24, 24 V, 2.5 pF), is always fitted**, on the bench too. The chain's cables are plugged in
  by hand, and a hand carries a static charge: the transceiver is not to take it alone. Close to the connectors, its ground pin
  on a short way to the chain's ground.
- **5 V and GND between the two connectors** as wide copper, for 2 A: the whole chain's current passes through every card.
- **The mounting holes are not joined to ground**, and no copper lies under the screw heads: a metal box would otherwise earth a floating set.
- **CAN− and CAN+ side by side** from connector to connector, between two grounds, with short branches up to the choke and the END switch.
- **No switching regulator on a card.** That is why the cable carries 5 V. `hardcraft-chain-supply` is a switching converter
  (about 424 kHz): it is for a board that must float, and on a board with an RF line it stands at the chain connectors, outside the shield.

## A card from two sheets

```
A="pcbcraft schematic sheet CARD.kicad_sch --add"
$A hardcraft-can-node.kicad_sch      --name node --at 40,40  --nets 5V=+5V,3V3=+3V3,STEP=STEP,AIN=AIN,IO0=IO0,IO1=IO1,IO2=IO2,IO3=IO3,IO4=IO4,IO5=IO5,IO6=IO6,IO7=IO7,ID0=ID0,ID1=GND,ID2=GND,ID3=GND,ID4=ID4,REV0=REV0,REV1=REV1
$A hardcraft-rf-step-atten.kicad_sch --name rf   --at 140,40 --nets 3V3=+3V3,D0=IO0,D1=IO1,D2=IO2,D3=IO3,D4=IO4,D5=IO5,D6=IO6,STEP=STEP,RF_IN=RF_IN,RF_OUT=RF_OUT
```

The ID ports put on GND say that this card is a step attenuator. Then the two SMA connectors, and the card is whole: chain connectors, SWD and lights are on the node's sheet.

- **Two footprints** are in this folder (`hardcraft-can-node.pretty`): the chain connector's, from the lands Molex recommends, and the choke's, from those TDK recommends for the ACT1210; name the folder in the
  project's `fp-lib-table` as `hardcraft-can-node`. KiCad's nearest one has its rows wider apart than the part's feet.

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured. A first program is written; it has run on a simulated chain only.
