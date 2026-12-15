# Notes for an AI: Grove SHT40

**Use it for** room temperature and humidity: the first choice of the sensors here, exact and quick (10 ms).

- **Wiring**: 4 wires, a Grove plug (2.0 mm, not a jumper's 2.54): a Grove cable with loose ends. Order SCL, SDA, VCC,
  GND, checked on a module in hand. It draws next to nothing, so a pin can be its supply.
- **Where it sits decides what it measures.** A controller on Wi-Fi or a radar near it warms it by a degree or more. Below or
  beside them, never above.
- **Talking to it**: address 0x44, no registers. Write one command byte, wait, read 6 bytes: two words, each with a CRC-8.
  0xFD measures (wait 10 ms), 0x89 gives the serial number. It does not answer at all while it measures, which looks
  like a missing sensor: wait, do not retry at once.
- The SHT3x family shares the address but has two-byte commands: an SHT31 does not work with this driver.
- The bus is at the level of VCC: feed it 3.3 V for a 3.3 V controller.

**Driver**: [sht40.c](sht40.c), `insmod.py PORT sht40.cmod sda=PIN scl=PIN [pwr=PIN] [addr=45]`, then `++sht40`. For
other modules: `sht40_read(&t, &h)`, hundredths.
**Tested**: the conversion on a computer (tests/). Not yet on a module.
