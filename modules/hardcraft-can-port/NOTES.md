# Notes for an AI: CAN FD chain port

**Use it for** any board with a CAN FD controller of its own that is to join a chain of instrument cards, as the one that
commands them or as one more card: a radio board, a bench controller, a test fixture. This is our standard way onto the
chain; draw no other. A new small card that has no controller takes `hardcraft-can-node` instead, which has the same port and
a controller.

## Joining it

| port | to |
| --- | --- |
| CAN_TX | the controller's CAN FD transmit pin |
| CAN_RX | the controller's CAN FD receive pin |
| 3V3 | the supply of the controller's pins: it sets the level of CAN_TX and CAN_RX |
| 5V | the board's 5 V, 4.5 to 5.5 V |

```
pcbcraft schematic sheet BOARD.kicad_sch --add hardcraft-can-port.kicad_sch --name can --nets 5V=+5V,3V3=+3V3,CAN_TX=CAN_TX,CAN_RX=CAN_RX
```

- **5V goes both ways.** The board's 5 V and the chain's are one net through FB1 (600 Ω at 100 MHz, 1 A or more): the board can feed the chain, or the
  chain the board, as the cable decides. So whatever else feeds the board's 5 V must stand 5 V coming from outside. **A USB
  connector's supply must come through a diode or a power switch**, or the chain's supply is pushed into the computer.
- **What USB can give**: 0.5 A at most from a plain port, less what the board takes, and a diode takes some tenths of a volt.
  Every card wants 4.5 V, a power amplifier card 4.8 V. For more than a card or two feed the chain from a 5 V supply of its own.
- **A board whose ground must stay apart from the chain's** (an instrument that floats, a board that a computer feeds by USB
  and that must not tie the computer's ground to the chain's) does not take this sheet as it is: here the two 5 V and the two
  grounds are one. Such a board keeps the connectors, the choke, the termination and the guards, puts an isolated CAN FD
  transceiver in U2's place, leaves FB1 out, and takes its own 5 V through `hardcraft-chain-supply`, an isolated supply from
  the chain's 5 V. There is no sheet of that isolated port yet; the supply is a sheet.
- **A crystal is needed** for the controller's CAN clock: a chip's own oscillator is too coarse for CAN FD.
- **The bit rates of the cards**: 1 Mbit/s and 2 Mbit/s for the data. The controller's CAN clock must divide into both evenly: 40 or 80 MHz does.

## The chain

- **Two connectors, IN (J3) and OUT (J4)**, Molex Micro-Fit 3.0 43045-0400. IN: 1 GND, 2 5V, 3 CAN−, 4 CAN+. OUT: 1 5V, 2 GND, 3 CAN+, 4 CAN−.
  The ready-made cable (Molex 214755-1041, -1042, -1043) crosses its wires, so **a cable always goes from an OUT to an IN**. IN to IN or OUT to OUT puts 5 V on ground.
- **END** (SW1) on at the two ends of the chain, off between. A controller with one cable in use is an end.
- More about cables, supplies and floating sets is in the notes of `hardcraft-can-node`.

## On the board

- **The same places between them as on the cards** where there is room: connectors side by side at an edge, 31 mm from middle to middle, 5 mm up.
- CAN− and CAN+ side by side from connector to connector over whole ground, with short branches to the choke and to SW1.
- L1, FB1, D1, D6 at the connectors; U2 behind L1; C3 and C7 at U2's pins 3 and 5.
- 5V_CHAIN and GND between the connectors as wide copper: the whole chain's current may pass through.
- **C12 (100 µF, electrolytic) stays**, also on a board with other capacitors on its 5 V: its own resistance damps the jump when a cable
  is plugged in live. No ceramic one in its place.
- D6 is a place for a guard diode, not fitted. Fit it when cables leave the bench.
- **The choke's footprint** is in this folder (`hardcraft-can-port.pretty`); name the folder in the project's `fp-lib-table` as `hardcraft-can-port`.
- On a board with a radio: the connectors on another edge than the antennas, and the bus silent while something is measured.

**Tested**: nothing yet. The circuit is the card node's, calculated; no board has been made or measured.
