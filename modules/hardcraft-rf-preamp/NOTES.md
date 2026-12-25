# Notes for an AI: RF preamplifier

**Use it for** a near-field probe, and for signals below a receiver's own noise: its noise figure (2.4 dB typical, by the
maker) takes the place of the receiver's.

- **5 V at about 16 mA, from a quiet supply**: a switching regulator's noise shows in the spectrum. The current is set by
  91 Ω and moves with the supply: at 5.25 V about 19 mA, at 4.75 V about 14 mA. Not for 3.3 V: the amplifier itself takes 3.5 V.
- **RF_IN first, then the supply.** The output also carries nothing of the supply: a capacitor is in between.
- **It is easily overdriven.** Keep the input under −20 dBm or so; an amplifier that compresses shows signals that are not
  there. Test: 3 dB of attenuator before it must take every line down by 3 dB; one that falls by more is its own making.
- **It is not for transmit power**, on either connector: an input guard before it when a transmitter is near.
- **Gain**: sellers give 16 to 18 dB (at different frequencies). Measure it at yours before using it in a sum.

**Tested**: nothing yet. The circuit is calculated; no board has been made or measured.
