# Notes for an AI: short, open and load

**Use it for** calibrating a return loss bridge or a network analyzer, and for closing an unused port with 50 Ω (the load).

- **The load's value comes from DC**: read it with four wires; it should be 50.00 Ω ± 0.05 Ω. Use the number read, not 50.
- **The three lines are the same length**, so the reference plane is at the end of the line and the same for all. The
  open has a stray capacitance and the short an inductance that a scalar measurement forgives and a vector one does not:
  their values are not known before they are measured.
- **Average the open and the short** (in dB) for the 0 dB line of a scalar bridge: their errors go opposite ways.
- **Most power into the load**: 200 mW (+23 dBm), 100 mW in each resistor.
- The sheet holds the load alone: a short and an open are copper.

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured.
