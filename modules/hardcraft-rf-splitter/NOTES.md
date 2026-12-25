# Notes for an AI: resistive splitter

**Use it for** sending one signal to two instruments, or two signal sources into one receiver (IIP3).

- **6 dB from any port to any other**, from DC up, all three ports alike. Every port must see 50 Ω: close an unused one
  with a load, or the other two are wrong.
- **No isolation**: only 6 dB between the two sources when it combines. They pull each other and make intermodulation
  of their own. Put at least 10 dB of attenuator between each source and the splitter.
- **Its value comes from DC**: with two ports loaded with 50.0 Ω the third reads 49.9 Ω.
- **Most power into one port**: about 0.6 W, when each of its two resistors reaches 100 mW.

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured.
