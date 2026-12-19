# LoRa-E5 mini

- Programmed through SWD on pins 3 (SWDIO), 4 (SWCLK), 5 (RST) and 6 (GND), with the board powered from its own USB-C.
  The four are side by side, so one strip of jumpers does it.
- The factory AT firmware is read protected (RDP level 1). Setting RDP back to level 0 (0xAA) erases the whole flash
  and the AT firmware is gone for good. A debugger that only connects sees the core but cannot read the flash.
- The USB-C serial port is USART1 (PB6/PB7): the AT firmware talks there at 9600 baud.
- Holding BOOT (PB13) low while reset is let go starts the factory firmware's own bootloader (at 115200 baud), not
  the chip's ROM bootloader: BOOT0 is not brought out.
- The antenna switch is PA4 (receive) and PA5 (send), on the module, not on the header.
