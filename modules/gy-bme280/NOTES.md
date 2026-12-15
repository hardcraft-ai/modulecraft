# Notes for an AI: GY-BME280

**Use it for** air pressure; also temperature and humidity, less exact than an SHT40's, as it warms itself.

- **Look at the print before the supply goes on.** Lots differ in the order of the pins. Wrong way round kills it.
- **It may be a BMP280.** Many sold as BME280 are: no humidity. Register 0xD0 tells: 0x60 is a BME280, 0x58 a BMP280.
  The driver takes both and says which.
- **Address** 0x76 on most, 0x77 if the pad on the back is bridged. The driver tries both.
- This is the 4-pin board with a regulator (3.3 to 5 V). The 6-pin one has none: 3.3 V only, and its CSB must be high
  for I2C.
- Pressure is of the place, not of the weather report: that is corrected to sea level, some 12 Pa for each metre up.
- The formulas need the 24 calibration numbers of the very chip, and pressure more digits than a `float` has: hence
  `double` in the driver, some 10 kB loaded on a Cortex-M0, 5 kB on an M4.

**Driver**: [bme280.c](bme280.c), `insmod.py PORT bme280.cmod sda=PIN scl=PIN [pwr=PIN] [addr=77]`, then `++bme280`.
For other modules: `bme280_read(&pa, &t, &h)`.
**Tested**: on a computer with the worked example of the BMP280's datasheet. Not yet on a module.
