# Notes for an AI: LD2410C presence radar

**Use it for** whether somebody is in the room, also one who sits still: it sees breathing. A PIR sensor does not.

- **Wiring**: 5 V, not 3.3 V, and a supply that gives 200 mA; its pins are at 3.3 V. Its TX goes to the controller's
  RX. Look at the print once.
- **The controller needs a free UART**, and 256000 baud. Where the pins of a UART are: `NOTES.md` of the chip in
  craftcore. A MAX32657 or nRF52832 has none to spare: use the OUT pin there (high: somebody).
- **It reports unasked**, ten times a second. Silence means wiring (TX and RX swapped), not an empty room.
- Its distances come in steps of 75 cm. A fan, a curtain in a draught and a pet are somebody, too. It sees through thin
  walls and plasterboard.
- Nothing of metal in front of the antennas; plastic is fine.
- The energy (0 to 100) of what is still grows over some seconds: do not decide on the first report.
- It is told "nobody" only after its own hold time, 5 s as it comes.

**Driver**: [ld2410.c](ld2410.c), `insmod.py PORT ld2410.cmod tx=PIN rx=PIN` (the controller's names), then `++radar`.
For other modules: `radar_read(&move_cm, &still_cm)`.
**Tested**: on a computer with made-up frames. Not yet on a module.
