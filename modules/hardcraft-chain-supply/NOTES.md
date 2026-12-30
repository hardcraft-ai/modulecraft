# Notes for an AI: isolated supply from the chain

**Use it for** a board that takes its power from the chain's cable while its own ground stays apart from the chain's: an
instrument that floats, or a board that a computer also feeds by USB. It goes beside `hardcraft-can-port-iso`, the chain
port with an isolated transceiver; the two together keep every wire of the cable off the board's ground. A board whose ground may be the chain's needs none of this:
`hardcraft-can-port` joins the two 5 V through a ferrite.

## Joining it

| port | to |
| --- | --- |
| 5V_CHAIN | the 5 V of the chain connectors, after their clamp diode and capacitor: the port 5V_CHAIN of `hardcraft-can-port-iso` |
| GND_CHAIN | the ground of the chain connectors: a ground of its own, with its own copper. The port GND_CHAIN of `hardcraft-can-port-iso` |
| 5V_FILT | out: the chain's 5 V behind the filter. Open beside `hardcraft-can-port-iso`; for a transceiver drawn on the board itself |
| 5V_OUT | out: the isolated 5 V, to the board's 5 V rail |
| GND | the board's ground |

```
pcbcraft schematic sheet BOARD.kicad_sch --add hardcraft-chain-supply.kicad_sch --name chain-supply \
    --nets 5V_CHAIN=5V_CHAIN,GND_CHAIN=GND_CHAIN,5V_FILT=5V_CHAIN_FILT,5V_OUT=+5V
```

- **Two grounds.** GND_CHAIN is a port, not the global ground: give it the net of the chain connectors' ground. Only T1 joins
  the two sides, and only by its field.
- **Beside `hardcraft-can-port-iso` 5V_FILT stays open**: that port feeds its transceiver through a ferrite and a 100 µF
  capacitor of its own. Both electrolytic capacitors stay, each behind its own filter.
- **A transceiver drawn on the board itself** feeds its chain side from 5V_FILT through a ferrite, not from 5V_CHAIN: C1
  holds that node down when a cable is plugged in live.
- **Another source on the same rail** (USB through its own diode) is fine: D3 keeps this supply from being fed backwards, and
  the higher source carries the load.

## What it gives

- **Not regulated.** The output follows the chain's voltage and falls with the load. Reckoned from the driver maker's curve
  for this transformer, less D3: about 5.15 V at 25 mA, 4.95 V at 225 mA and 4.85 V at 425 mA with 5.0 V in; with 4.75 to
  5.25 V in, about 4.6 to 5.45 V. Not measured yet. What hangs on the rail must take that range, or have a regulator of its own.
- **Load**: laid out for 0.45 A. The driver, the transformer and the diodes are rated for 1 A; the voltage falls further and
  the parts warm up on the way there.
- **From the chain it takes** about 1.3 times the output current: 250 mA for 175 mA, 600 mA for 450 mA (reckoned).
- **Efficiency**: about 70 to 75 % between 175 and 450 mA, D3 included. That is 0.4 W of heat at 175 mA and 0.8 W at
  450 mA, spread over the driver, the transformer and the three diodes. Reckoned from the currents above, not measured. A
  rectifier diode and D3 in series take about 0.6 V between them, a tenth of the power.
- **The tight corner is a high input with a light load**: 5.25 V in and 25 mA out give about 5.45 V, 50 mV under the 5.5 V
  that many 5 V parts take at the most. Measure that corner on the first board before such a part hangs on the rail
  without a regulator.
- **What makes it fall with the load**: the driver's switches are 0.16 ohm each (0.25 at the most), each whole winding of T1
  0.09 ohm at the most, and the diodes drop more as the current grows: together about 0.3 V less at 425 mA than at 25 mA.
- **Overload**: the driver clamps its switch current at 1.75 A (1.42 to 2.15) and shuts down when it reaches about 168 °C
  inside, to start again at about 150 °C. Until it does, the chain's 5 V carries that current: its source must stand it. The chain as a whole
  is laid out for 1.5 A, with 2 A as its source's limit (`hardcraft-can-node`): two of these at full load leave 0.3 A for the rest.
- **Starts softly**: after a delay of 3.5 to 18 ms the output rises in 1 to 8 ms (the driver's figures, into 40 µF and
  5 ohm), so the cable sees no inrush peak from the board's capacitors.
- **Switches at about 424 kHz** (363 to 517), spread by the driver itself. L1 with C2 keeps the ripple off the cable. Beside
  another converter the two frequencies beat: look for a slow wobble in a sensitive measurement, with this supply and without.
- **The isolation is functional**: the transformer is tested at 2500 V AC and rated for 265 V rms of working voltage as
  functional insulation. It keeps grounds apart and noise out. It is not a safety barrier against mains.
- **Not known until a board is measured**: the ripple at the output and on the chain's 5 V, the common-mode current that the
  capacitance between T1's windings drives into the cable, and how warm the parts get at 0.45 A. The transformer's maker
  gives neither its leakage inductance nor the capacitance between its windings.

## The parts

- **Nothing above 5.5 V on the chain**: the driver is destroyed above 6 V, and the clamp diode at the connectors does not
  hold a wrong supply down. **C1 (100 µF, aluminium) stays**: its own resistance damps the jump of a live plug and the
  filter of L1 and C2. No ceramic one in its place.
- **C2 and C4**: 16 V or more, X5R or X7R, as the driver's maker asks.
- **EN is tied to the supply, CLK to ground**: the driver has pull-downs on both, so an open EN would leave it off.
- **Each part can be changed for another without the rest**: the diodes for any 20 to 30 V, 1 A Schottky of that package;
  the transformer for another push-pull type of 1:1.1 with 7.6 Vµs or more (its footprint will differ); the slower driver
  of the family (160 kHz) needs a larger transformer, 20 Vµs or more.
- A regulator after the output is the driver maker's own advice where a steady 5 V is needed. Then D3 goes, and the
  transformer's ratio must leave room for the regulator.
- **Look the transformer up first.** In December 2026 the assembly house we asked for a quote had none on its shelf; bought
  in from a distributor it adds two to four weeks to the first boards. The other parts were shelf parts there.

## On the board

- **T1 lies across the gap between the two grounds**: pins 1 to 3 over the chain's copper, 4 to 6 over the board's. No copper
  of either side under its middle, on any layer. Keep the gap as wide everywhere else as it is under T1 or under the
  transceiver, whichever is narrower.
- **U1 faces T1's pins 1 to 3**, a couple of millimetres away, turned so that its pins 1 to 3 look at them: D2 to pin 1, the
  supply to pin 2, D1 to pin 3, three short tracks that do not cross. The supply runs on under U1 to its pin 5.
- **C3 at U1's pins 4 and 5**, C2 within a few millimetres, both with vias of their own to the chain's ground plane, two each.
- **D1 and D2 at T1's pins 6 and 4**, C4 at their cathodes, and vias to the board's ground at pin 5 and at C4.
- L1 and C1 may stand further off, near the connectors.
- T1 is 4.1 mm high; its footprint is its maker's land pattern.
- **On a board with an RF line** this is a switching converter where the instrument cards have none by rule. It stands at the
  chain connectors, away from the RF line and outside its shield. What it puts beside a carrier has not been measured: look
  with this supply running, and with the board fed another way.

**Laid out once**, on a six-layer instrument board that has not been made yet (December 2026). With the rules above the two
tracks from U1 to T1 came out 2.8 mm long and the centre tap's 2.1 mm, none with a via; C2 stands right beside the driver
and C3's ground is 1.4 mm from pin 4; the secondary's tracks stay on the parts' side, with ground vias at T1's pin 5 and
at C4; the reference plane is whole under every net of the block. One thing did not come out as wished: C3 has 6 mm of
track to the supply pin 2, because the two driver tracks pass on either side of that pin.

**Tested**: nothing yet. The circuit is the driver maker's application circuit with the transformer it names for 5 V to 5 V;
the figures above are reckoned from the datasheets. No board has been made or measured.
