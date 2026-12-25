# Notes for an AI: low-pass filter for 868/915 MHz

**Use it for** taking the harmonics off a transmitter or a signal source before a power sensor (which reads all the
power there is, harmonics too), and before two signals are joined for an intermodulation measurement.

- **Loss**: at most 1.0 dB to 1000 MHz; 3 dB down at 1300 MHz. The loss in the band belongs in the sum: measure it.
- **Stops**: 20 dB at least at 1550 MHz, 30 dB at least from 1900 to 5000 MHz, 20 dB at 5500 MHz. For 868 MHz: the second harmonic (1736 MHz) gets at least 20 dB, the third (2604 MHz) at least 30 dB. The same filter serves 915 MHz.
- **It reflects what it stops.** The harmonics go back into the source; put an attenuator of 3 to 10 dB before the filter
  when the source minds, or when a level must be right.
- The part passes DC or has a path to ground depending on its version: do not send a supply through it.
- The numbers are the maker's for the part alone (from a search engine's reading of the maker's datasheet; read the datasheet before relying on them).

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured.
