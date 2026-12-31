# Notes for an AI: isolated CAN FD chain port

**Use it for** a board with a CAN FD controller of its own that joins a chain of instrument cards while its own ground stays
apart from the chain's: an instrument that floats (a multimeter, a current meter in a live circuit), or a board that a
computer also feeds by USB and that must not tie the computer's ground to the chain's. A board whose ground may be the
chain's takes `hardcraft-can-port`, which is the same port without the barrier and costs less. A new small card with no
controller takes `hardcraft-can-node`.

The chain's side is that of `hardcraft-can-port`, part for part and name for name: the same two connectors, choke,
termination and guards, so the board is one more card to the others. The difference is U2: an isolated transceiver that
lies across the gap between the two grounds.

## Joining it

| port | to |
| --- | --- |
| CAN_TX | the controller's CAN FD transmit pin |
| CAN_RX | the controller's CAN FD receive pin |
| 3V3 | the supply of the controller's pins: it feeds U2's board side and sets the level of CAN_TX and CAN_RX |
| GND | the board's ground (the global net) |
| 5V_CHAIN | out: the 5 V of the chain connectors, after their clamp diode and capacitor. Open, or to `hardcraft-chain-supply` |
| GND_CHAIN | the ground of the chain connectors: a net of its own, with its own copper. Never the board's ground |

```
pcbcraft schematic sheet BOARD.kicad_sch --add hardcraft-can-port-iso.kicad_sch --name can \
    --nets 3V3=+3V3,CAN_TX=CAN_TX,CAN_RX=CAN_RX,5V_CHAIN=5V_CHAIN,GND_CHAIN=GND_CHAIN
```

- **One place is not fitted**: C8. The sheet cannot say so, so mark it on the board once the sheet is added, by the name it
  got there: `pcbcraft schematic set BOARD.kicad_sch REF --dnp yes`. D6 is fitted always.
- **Two grounds.** GND_CHAIN is a port, not the global ground: give it a net of its own on the board. Only U2 joins the two
  sides, and the place C8 when something is fitted there.
- **The chain feeds the port's own chain side**, through FB1: U2's bus half, about 45 mA while it drives the bus (75 mA
  at the most) and 3 mA while it listens. The board gives only U2's logic half from 3V3, under 4 mA. So the port needs a
  chain that carries 5 V; nothing of the board's supply reaches the cable.
- **The board gets no power from this sheet.** A board that is to live off the chain adds `hardcraft-chain-supply` beside
  it: the supply's 5V_CHAIN and GND_CHAIN to the same two nets as here, its 5V_OUT to the board's 5 V rail, and its
  5V_FILT left out of `--nets`, open (this port has a filter of its own). Both sheets then carry a 100 µF electrolytic
  capacitor, each behind its own filter; both stay.
- **3V3** may be any logic supply from 2.25 to 5.5 V; the levels of CAN_TX and CAN_RX follow it.
- **A crystal is needed** for the controller's CAN clock: a chip's own oscillator is too coarse for CAN FD.
- **The bit rates of the cards**: 1 Mbit/s and 2 Mbit/s for the data. The controller's CAN clock must divide into both
  evenly: 40 or 80 MHz does.

## What is different from the plain port

- **Without a chain the port is silent.** With no 5 V on the cable U2's bus half is off: it lets go of the bus, loads it
  with nothing, and holds CAN_RX high. A controller that sends then sees none of its own bits, counts errors and goes
  bus-off. That is how a board on USB alone with no cable looks; it is not a fault. Firmware waits for the chain and
  starts the controller again. The same below about 4 V on the cable (U2 lets go between 3.8 and 4.25 V, and comes back
  by 4.45 V).
- **The loop through U2 is slower** than through a plain transceiver: 152 ns typical, 215 ns at the most, from CAN_TX out
  to the bus and back to CAN_RX. At 2 Mbit/s data turn on the controller's transmitter delay compensation.
- **R3 holds CAN_TX high** while the controller's pin floats (in reset, while it is programmed), as U2's maker asks; the
  bus then stays free. A transmit line stuck low is cut off by U2 itself after 1.2 to 3.8 ms.
- **The bus lines** read the bus with up to 30 V between the cable's signal and the chain's ground, either way, and
  stand 70 V: the same as on the plain port. What the barrier adds is between the chain's ground and the board's.
- **The isolation is functional**: it keeps grounds apart and noise out. U2 itself is tested far higher (5000 V rms for
  a minute, 1060 V rms working), but the port as a whole is no safety barrier against mains: the connectors, the board's
  own gap and whatever feeds the board decide that, and `hardcraft-chain-supply` beside it is functional too.
- **U2 comes in two insulation grades** in this package, with the same pins and figures: ISO1042BDWVR (basic, marked
  ISO1042B) and ISO1042DWVR (reinforced, marked ISO1042). Here the isolation is functional, so either will do. The sheet
  names ISO1042BDWVR, which was the easier to have when it was drawn; the other fits in its place with nothing changed.
- **C8 is a place, not fitted**: a capacitor from the board's ground to the chain's (1 nF, 2 kV, size 1812). Left open, the
  board floats as far as U2 and the supply's transformer let it. Fitted, it gives radio-frequency current and a static
  discharge a short way home, and ties the two grounds together for fast edges. Try both when a floating board picks up
  noise or resets at a touch. Its voltage rating is then the weakest point of the gap.

## The chain

- **Two connectors, IN (J3) and OUT (J4)**, Molex Micro-Lock Plus 2.0, 5055780471. IN: 1 GND, 2 5V, 3 CAN−, 4 CAN+. OUT: 1 CAN+, 2 CAN−,
  3 5V, 4 GND. The ready-made cable (Molex 2181011041 to -1044, 100 to 600 mm) crosses its wires, 1 to 4 and 2 to 3, so **a cable always
  goes from an OUT to an IN**. IN to IN or OUT to OUT stops the bus but does not short the supply. Boards up to 0.2.0 had Micro-Fit 3.0, which does not mate.
- **1.5 A at the most for the whole chain**, and its source limits the current to 2 A; how that is reckoned is in the notes of `hardcraft-can-node`.
- **END** (SW1) on at the two ends of the chain, off between. A controller with one cable in use is an end.
- **The chain's current passes through**: 5 V and ground go from J3 to J4 on the board, whatever the board itself takes.
- More about cables, supplies and floating sets is in the notes of `hardcraft-can-node`.

## On the board

- **A gap between two grounds.** Everything from the connectors to U2's pins 5 to 8 stands over the chain's ground, on
  every layer; U2's pins 1 to 4, C7 and R3 over the board's. No copper of either side crosses the gap but U2's pads and
  C8's. Under U2's middle nothing on any layer: no plane, track, pad or via. Its maker asks for four layers or more.
- **How wide the gap must be** is set by its narrowest part. U2's two rows of pads stand 9.1 mm apart; the pads of C8's
  place 2.7 mm; with `hardcraft-chain-supply` beside it the transformer's pins less than U2's. Keep the copper of the two
  sides as far apart everywhere else as at the narrowest of these; wider buys nothing.
- **U2's footprint** is in the module's own `.pretty`, drawn from the land pattern U2's maker gives: pads 1.8 x 0.6 mm,
  the rows 10.9 mm from middle to middle, 9.1 mm of bare board between them. It comes from the Hardcraft parts library
  (parts.hardcraft.ai, ISO1042BDWVR; free, CC0). KiCad's `SOIC-8_7.5x5.85mm_P1.27mm` has the rows a quarter of a
  millimetre nearer each other (8.85 mm between the pads): the part fits it too, with that much less distance.
- **C3 at U2's pins 8 and 5**, on U2's layer, with no via between the capacitor and the pins; C4 beside it. **C7 at pins
  1 and 4** the same way.
- **The same places between the connectors as on the cards** where there is room: side by side at an edge, 31 mm from
  middle to middle, their mating faces at the board's edge (the footprint's origin 6.2 mm in). No tracks or vias on their layer under the housings.
- CAN− and CAN+ side by side from connector to connector over the chain's ground, with short branches to the choke and to SW1.
- L1, FB1, D1, D6 at the connectors; U2 behind L1.
- 5V_CHAIN and GND_CHAIN between the connectors as wide copper, for 2 A: the whole chain's current may pass through.
- **C12 (100 µF, electrolytic) stays**: its own resistance damps the jump when a cable is plugged in live. No ceramic one
  in its place.
- **D6, the guard diode on CAN− and CAN+ (ESD2CANFD24, 24 V, 2.5 pF), is always fitted**, on the bench too. The chain's cables are plugged in
  by hand, and a hand carries a static charge: the transceiver is not to take it alone. Close to the connectors, its ground pin
  on a short way to the chain's ground.
- **The connector's and the choke's footprints** are in this folder (`hardcraft-can-port-iso.pretty`); name the folder in the project's
  `fp-lib-table` as `hardcraft-can-port-iso`. They are the same as the plain port's.
- On a board with a radio: the connectors on another edge than the antennas, and the bus silent while something is measured.

**Tested**: nothing yet. The chain's side is the plain port's; the transceiver's circuit is from its maker's datasheet.
No board has been made or measured.
