# Notes for an AI: bias tee

**Use it for** feeding an amplifier at the antenna's end of a cable, and as a DC block: many instruments' inputs are
damaged by DC.

- **RF_DC carries the supply**, RF does not. The instrument goes to RF, the antenna or amplifier to RF_DC. The wrong way
  round puts the supply into the instrument.
- **Nothing limits the current.** Feed it from a supply with a limit: a shorted cable is a short of the supply.
- **Turn the supply on after the cables are on**: the capacitor's charge goes through whatever is connected last.
- **Up to 16 V and 300 mA**: an estimate from the usual parts of these values, below their ratings. The coil's and the
  bead's own ratings decide.
- **About 10 MHz to 2.5 GHz**, an estimate: the coil works from 400 MHz to its self-resonance and somewhat over it,
  the bead below. The loss has to be measured.

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured.
