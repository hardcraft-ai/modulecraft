# Notes for an AI: low-pass filter for 2.4 GHz

**Use it for** taking the harmonics off a transmitter or a signal source before a power sensor (which reads all the
power there is, harmonics too), and before two signals are joined for an intermodulation measurement.

- **Loss**: at most 1.0 dB to 2500 MHz; 3 dB down at 3075 MHz. The loss in the band belongs in the sum: measure it.
- **Stops**: 20 dB at least at 3675 MHz, 30 dB at least from 3800 to 6100 MHz, 20 dB at 8 GHz. For 2.4 GHz: the second harmonic (4.8 to 4.97 GHz) gets at least 30 dB, the third (7.2 to 7.45 GHz) between 20 and 30 dB.
- **It reflects what it stops.** The harmonics go back into the source; put an attenuator of 3 to 10 dB before the filter
  when the source minds, or when a level must be right.
- The part passes DC or has a path to ground depending on its version: do not send a supply through it.
- **Most power**: 10 W at 25 °C, by the maker, for the part; the board has not been tried with that.
- The numbers are the maker's for the part alone (from a search engine's reading of the maker's datasheet; read the datasheet before relying on them).

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured.
