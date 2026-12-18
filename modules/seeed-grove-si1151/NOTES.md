# Notes for an AI: Grove Sunlight Sensor (Si1151)

**Use it for** how much light there is: an illuminance (lux) reading for a room or a window, day and night, and
visible against infrared. It does **not** measure UV, whatever older pages say (that was the Si1145 of version 1.0).

- **Wiring**: 4 wires, a Grove plug (2.0 mm): a Grove cable with loose ends. Order SCL, SDA, VCC, GND (yellow, white,
  red, black). 3.0 to 5.5 V; the bus follows VCC, so feed it 3.3 V for a 3.3 V controller. It draws 3.5 mA: a pin can
  feed it.
- **Address 0x53.** Seeed's wiki says 0x60: that is the old Si1145. 0x52 if the board's LED pad is pulled to ground.
- **Give it 25 ms** after power before talking to it.
- **Lux is an estimate.** The part counts two photodiodes (white, which sees infrared too, and infrared); the driver
  takes off the white one's infrared and scales by the datasheet's typical response. Under daylight and LEDs expect
  it within some tens of percent; under a filament bulb (much infrared) the correction matters most. Hold a light
  meter beside it and set `cal` (`++si1151 cal 1.07`) for better.
- **Where it sits**: facing the light, nothing over it; a window or a lamp in its view decides the reading. Glass or a
  case over it takes light and changes the infrared share: calibrate behind it.
- **Range**: the driver picks one of six ranges itself (each about four times the one before), from dim rooms to
  sunlight. `over` means brighter than its least sensitive range.

**Driver**: [si1151.c](si1151.c), `insmod.py PORT si1151.cmod sda=PIN scl=PIN [pwr=PIN] [addr=52] [cal=1.07]`, then
`++si1151`: `312.4 lx (white 4711, ir 1234, range 2)`. For other modules: `si1151_read(&lux10, &white, &ir)`, lux in
tenths.
**Tested**: on a computer against a simulated part (tests/): ranges, saturation, calibration, a wrong part at its
address. Not yet on a module.
