# Notes for an AI: RF attenuator, 30 dB

**Use it for** setting a level, protecting an input, and making a bad match better: an attenuator of A dB improves the
return loss seen through it by 2 × A dB.

- **Its value comes from DC.** Measure it with a multimeter that has four wires, and calculate: calculated 29.88 dB
  with 97.6 Ω and 71.5 Ω (30 dB with resistors that are sold). Tolerances of 0.1 % move it by less than 0.03 dB.
- **Quick check**: the far connector loaded with 50.0 Ω, the resistance looking in is 50.5 Ω.
- **At RF the DC value is only the start.** The error grows with frequency; how much at 868 MHz and 2.4 GHz has to be
  measured, and until it is, say so in a report.
- **Most power in**: about 190 mW (+22.8 dBm), when the hottest resistor of the first cell reaches its 100 mW.
- **3 cells of 10 dB in a row, not one of 30 dB**: across a single large series resistor the stray capacitance would
  let the signal round it at 2.4 GHz. The cells stand in line with ground vias between them.
- Either end may be the input.

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured.
