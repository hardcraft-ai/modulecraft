# Notes for an AI: OLED 0.96", SSD1306

**Use it for** a few lines of text or a small drawing: 128 x 64 pixels, each lit or not.

- **Look at the print before the supply goes on.** GND VCC SCL SDA is usual, VCC GND SCL SDA is sold too.
- **Supply** from a supply pin, not from a GPIO: 20 mA and more with many pixels lit.
- **Address** 0x3C. The print on the back may say 0x78: the same, written for 8 bits.
- **Its 1.3 inch sisters carry an SH1106**, which looks the same and answers the same, but its picture is two columns
  to the side and it knows only the page mode. The driver uses that mode, so text shows, two columns off.
- A dark display that answers: the charge pump (0x8D, 0x14) was not turned on before 0xAF.
- A picture left standing for months burns in: turn it off when nobody looks, or move it.
- Each write goes out at once here, with no picture kept in memory: 1 kB saved, and no drawing over what is there.

**Driver**: [ssd1306.c](ssd1306.c), `insmod.py PORT ssd1306.cmod sda=PIN scl=PIN [addr=3d] [turn=1]`, then
`++oled 0 text`, `++big 2 23.4^C`. Capitals only; `^` is the degree sign. For other modules:
`oled_text(x, row, size, text)`.
**Tested**: on a 128 x 64 OLED at 0x3C from an STM32L432 (data on PB7, clock on PB6, the chip's own pull-ups on): both
sizes of letters right on the glass, 2083 rows in 30 s (14 ms each), none refused; a wrong address and crossed wires give
an error at loading. Not tried: `turn`, `pwr`, a second address.
