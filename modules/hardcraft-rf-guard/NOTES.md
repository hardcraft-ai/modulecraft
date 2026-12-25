# Notes for an AI: RF input guard

**Use it for** the first cable between a transmitter and a receiver that is worth more than this board: many radio
chips' inputs are damaged above +10 dBm, and a node transmits +14 dBm or more.

- **What it does**: costs 10 dB and a few tenths always; above about +12 dBm in, the limiter holds, and about +2 dBm
  comes out.
- **RF_IN is the side of the transmitter.** Backwards the pad comes first, and the limiter then guards nothing until
  +22 dBm.
- **It is no attenuator for power.** Sellers' listings give the limiter 1 W at most, the maker's datasheet was not read:
  above +20 dBm put an attenuator that takes the power before it.
- **Near and above +5 dBm the limiter makes harmonics of its own.** Take it off for a harmonics or an intermodulation
  measurement, once the level is known to be safe.
- **From 30 MHz to 3 GHz.** Below, the limiter is outside its range.
- **Before a board is made**: check the limiter's pins (1 in, 4 out, the rest ground, from a seller's listing) and its
  land pattern against the maker's datasheet.

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured.
