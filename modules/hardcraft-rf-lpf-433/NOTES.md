# Notes for an AI: low-pass filter for 433 MHz

**Use it for** taking the harmonics off a transmitter or a signal source before a power sensor (which reads all the
power there is, harmonics too), and before two signals are joined for an intermodulation measurement.

- **Loss**: at most 1.2 dB to 490 MHz; 3 dB down at 650 MHz. The loss in the band belongs in the sum: measure it.
- **Stops**: 20 dB at least at 800 MHz, typically 40 dB from 880 to 2500 MHz, 20 dB at 6 GHz. For 433 MHz: the second harmonic (868 MHz) falls where 41 to 48 dB is typical.
- **It reflects what it stops.** The harmonics go back into the source; put an attenuator of 3 to 10 dB before the filter
  when the source minds, or when a level must be right.
- The part passes DC or has a path to ground depending on its version: do not send a supply through it.
- **Most power**: 8.5 W at 25 °C, by the maker, for the part; the board has not been tried with that.
- The numbers are the maker's for the part alone (read from the maker's datasheet, rev. H).

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured.
