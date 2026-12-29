# The module format

A module is a folder `modules/<id>/`. The id is the maker and the part in lower case, joined by `-`
(`adafruit-bh1750`, `seeed-grove-sht40`); a board of ours is `hardcraft-…`; an unbranded clone is named for what is
printed on it (`gy-bme280`). A clone whose pins differ from the original is a module of its own.

```
modules/<id>/
  module.toml        what the board is: pins in order, supply, circuit, size, sources
  <id>.kicad_sch     its circuit as a KiCad sheet, when it has one (drawn by modulecraft sheet)
  <id>.svg           how the sheet looks
  sheet.toml         the sheet's ports, version, status and what is still missing
  photo-*.jpg        our own photos of it, never the maker's
```

`modulecraft check ID` checks a module against what follows.

A registry of one's own (named in `MODULECRAFT_PATH`) is laid out the same way: `REGISTRY/<id>/module.toml`.
A part KiCad has no symbol for gets one drawn from its datasheet into a `.kicad_sym` file in the module's folder,
named by the file: `symbol = "veml7700:VEML7700"` for `veml7700.kicad_sym`. A generic connector never stands in
for a chip.

## module.toml

```toml
id = "seeed-grove-sht40"
name = "Grove SHT40"
what = "temperature, humidity"
category = "sensor"             # sensor, controller, output, radio, power, display, input, rf (RF bench), other
maker = "Seeed Studio"
part = "101021032"
version = "0.1.0"               # of this description; raised at every publish
license = "CC-BY-4.0"           # optional for the public modules (see Publishing), needed for one's own
size = [20, 20]                 # mm
colour = "#2b5fae"              # the board's colour, for the card
supply = [3.3, 5.0]             # V, the range the module accepts on its supply pin; [0, 0]: passive, takes none
io = "supply"                   # logic level: "supply" (follows the supply) or volts
i2c = ["0x44"]
verified = "maker"              # pin order from: "maker" (documentation), "module" (checked on one in hand),
                                # or "no"; a dated note in verified_note
# built = false                 # a design of our own of which no board has been made yet: shown as such
[[connector]]
name = "J1"
type = "grove"                  # header, grove, qwiic (also STEMMA QT), jst-ph, sma, ...
cable = true                    # the module's own cable: its colours count
# viewed from the component side with the connector at the bottom, left to right
pins = [
  { n = 1, name = "SCL", kind = "clock", wire = "yellow" },
  { n = 2, name = "SDA", kind = "data", wire = "white" },
  { n = 3, name = "VCC", kind = "supply", wire = "red" },
  { n = 4, name = "GND", kind = "ground", wire = "black" },
]
```

The rest of the file is what the 3D view and the registry need. Numbers are millimetres, seen from the component
side, origin at the lower left corner; a number that is an estimate carries `# est`, and `[sources]` says where the
others came from:

```toml
part3d = [                      # what stands on the board, enough to recognise it
  { ref = "U1", what = "SHT40", x = 10.0, y = 30.0, w = 1.5, h = 1.5, z = 0.5, colour = "#3a3a3a" },
]                               # (before the first [table]: TOML puts a key after a table header into that table)

[board]
size = [20.0, 40.0]
thickness = 1.6
colour = "#1f5fa8"
holes = [ { x = 0.0, y = 10.0, d = 2.2 } ]

[[connector]]                   # as above, and where it is:
pos = [7.0, 3.0]                # centre of pin 1
dir = "x"                       # from pin 1 to pin 2: x, -x, y, -y
pitch = 2.0
faces = "-y"                    # cable connectors: the side the plug goes in

[[other_connector]]             # drawn, never wired (a second Qwiic socket, an unfitted header)

[circuit]                       # the module's circuit as facts: parts, values, which pins meet
parts = [ { ref = "U1", part = "SHT40-AD1B", what = "sensor" }, { ref = "C1", value = "100nF" } ]
nets = [ { net = "3V3", pins = ["U2.VOUT", "C1.1", "U1.3"] } ]
notes = ["..."]

[sources]
urls = ["https://..."]
confidence = { dimensions = "maker's board file", circuit = "maker's schematic" }
```

Facts only, in our own words and numbers: never a maker's photo, drawing or text. A circuit's topology and values are
facts; a module whose maker publishes no schematic gets the usual circuit marked as an estimate.

Pin kinds: `supply`, `supply-out` (a module that gives power, like the controller's regulator), `ground`, `clock`,
`data`, `tx`, `rx`, `out` (driven by the module), `in` (driven into the module), `select`, `nc`.

A controller module adds, per pin, what the processor can do there (`fn = ["i2c1.sda", "uart0.tx", "pwm1.a", ...]`).

## The driver and the notes

A module's folder may hold its driver beside its hardware: one `NAME.c`, a module for
[craftcore](https://github.com/hardcraft-ai/craftcore)'s loader, written to `common/hal.h` only, so that it runs on every
chip craftcore runs on. `module.toml` says which argument is which pin:

```toml
[driver]
name = "sht40"                                          # sht40.c, loaded as sht40.cmod
pins = { sda = "SDA", scl = "SCL", pwr = "VCC" }        # argument = the module's pin; pwr: fed by a controller's pin
```

`wiring.py` then writes the command that loads it with a build's own pins. The drivers are tried against simulated
parts by `tests/run.sh`.

### A widget and an enricher, for a host

A host that keeps a device's readings (a home server, a cloud service, a browser page) can show a module with its own
widget and work its readings with its own enricher. Both are in the module's folder, so they go wherever it goes:

```toml
[host]
command = "++si1151 json"       # what the host asks the driver for each reading: one line of JSON
enrich = "enrich.js"            # readings in, results out
widget = "widget.js"            # what a person sees of it, and the settings they change
```

- **`enrich.js`** is an ES module whose default export has `enrich(reading, settings)`: the reading is the driver's
  JSON, the settings this device's own (kept by the host), and the result an object to show and keep, or `null`.
  Plain functions: no I/O, no clock, no state of its own, so a host may run it in a sandbox, again on old readings,
  or in the browser. It may export more, such as the functions that change its settings (`calibrate`).
- **`widget.js`** is an ES module whose default export is `widget(el, host)`, returning a function that takes it away.
  `host` has `subscribe(cb)` (`cb({ reading, enriched })` on every reading; returns the unsubscribe), `settings`,
  `save(settings)` (a promise), `enrich` (the enricher's export), `lang` and `readonly` (a page for visitors: show, do not offer changes). Plain DOM, no framework, no requests of
  its own: everything goes through `host`.
- The settings are data the host keeps for each device (calibration points, names, limits), the same for the widget
  and the enricher. Changing them changes the results from the next reading on; the readings themselves stay as they
  came.

`NOTES.md` is for the AI (and the person) who uses the module: what it is good for, the wiring, what goes wrong and how
it looks when it does, the driver's commands, and what has been tested on a real one. Short, in our own words, the
costly mistakes first. The pins and numbers stay in `module.toml`.

A photograph of the module, `photo-top.jpg`, square to the board with the component side up and cut at its edges, takes
the place of the drawn picture in a wiring map.

## The circuit as a KiCad sheet

A module's `[circuit]` is the circuit on the little board; with a KiCad symbol for each part, and its `sheet` key
saying how it is laid out, `modulecraft sheet ID` draws it with PCBCraft as a sheet of its own:

```toml
[circuit]
sheet = { style = "labels", omit = ["J1", "D1", "R1"], rename = { VCC = "VIN" }, internal = ["3V3"],
          mirror = ["IC1"], noconnect = ["U2.4"], place = ["U2.1@60.96,60.96", "C2.1@45.72,63.5/90"] }
parts = [
  { ref = "U2", part = "AP2112K-3.3", symbol = "Regulator_Linear:AP2112K-3.3" },
  { ref = "C2", value = "10uF", symbol = "Device:C", footprint = "Capacitor_SMD:C_0805_2012Metric" },
  { ref = "Q1", part = "BSS138 x2", symbol = "Transistor_FET:Q_Dual_NMOS_S1G1D2S2G2D1",
    pins = { S1 = "1", G1 = "2", D2 = "3", S2 = "4", G2 = "5", D1 = "6" } },
]
```

- `omit`: the module's connectors and what a board of ours does not want (a power LED). The nets that
  reached an omitted part become the ports.
- `ports`: ports beyond those, `internal`: nets that stay inside although they reached a connector.
- `rename`: a net's name on the sheet.
- `pins`: the module's pin names as the symbol numbers them.
- `place`: where the parts stand, as `pcbcraft schematic move` takes them: a pin at a point (mm, y
  down), `/90` to turn. Supplies up, ground down, signals left to right.
- Finding numbers for `place`: draw once without it, look at `<id>.svg`, and read where each part stands with
  `pcbcraft schematic <id>.kicad_sch --json` (mm on the sheet, y down); a grid of 2.54 mm keeps pins on KiCad's grid.
- `headings`: a heading over each group, `"Words@x,y"` in the same frame as `place`.
- `mirror`, `noconnect`, `style` (`wires` or `labels`): as pcbcraft's commands of those names.
- `rewire_max` (20.32 mm): labels a wire this short or shorter can stand for become wires; `edges = false` leaves
  the ports by their pins instead of taking them out to the sheet's edge.
- `connector_at` (`"30,100"`): where the stand-in for the outside world is put while the sheet is drawn, a connector
  with a pin for each port. It must stand 40 mm or more from every part, or its wires are left hanging on the
  drawing; move it when parts are placed near it.

## What a sheet is made of

Only symbols and footprints of KiCad's own libraries, and where KiCad has none, ours in
[craftcore/kicad](https://github.com/hardcraft-ai/craftcore/tree/main/kicad) or the module's own `.kicad_sym`. The sheet file carries its symbols inside, so it opens anywhere. A footprint
of ours must be copied into the project with it: `sheet.toml` lists it under `missing` when there is
none yet.

Where the land pattern a part's maker gives differs from KiCad's footprint of the package in a way that matters (an isolator whose rows of
pads set the distance across a gap), the footprint is the one drawn from the maker's pattern in the Hardcraft parts
library ([parts.hardcraft.ai](https://parts.hardcraft.ai), free, CC0), copied into the module's own `.pretty` and named
`<id>:<footprint>`. The module's `NOTES.md` says which part it was drawn for and what differs.

Ports are named for what they carry (`VIN`, `SCL_HOST`, `SDA_HOST`, `SIG`). Ground is the one global
net (`GND`). A supply is a port, never a global name: a sheet's `VCC` must not join a board's `VCC`
behind its back.

`status` says how far a sheet is trusted:

| status | meaning |
| --- | --- |
| drawn | drawn from a module's circuit, not yet built on a board of ours |
| built | on a board of ours that was made and powered |
| tested | on a board that passed its tests, with the test named in `sheet.toml` |

## Publishing: a module as a package

A module is published to a package registry as an npm package, `@OWNER/ID`: the folder as it is, every file but
hidden ones, with a `package.json` made from `module.toml`. The default registry is
[git.hardcraft.ai](https://git.hardcraft.ai), a Forgejo whose package registry speaks npm; the public modules are
under the owner `hardcraft`, and anyone with an account there publishes under their own name or their organisation's.

```sh
python3 tools/modulecraft.py publish acme-thermo-probe --owner acme            # @acme/acme-thermo-probe
python3 tools/modulecraft.py publish acme-thermo-probe --pack out/ --dry-run   # the tarball and package.json only
python3 tools/modulecraft.py get @acme/acme-thermo-probe my-build/             # back, into my-build/modules/
```

- `version` (major.minor.patch) is required to publish, and a version is published once: raise it with every change.
- `license`: the public modules default to CC-BY-4.0, with CERN-OHL-S-2.0 for a circuit of our own and Apache-2.0
  for a driver. A module of one's own registry must say its licence: an SPDX expression, or `UNLICENSED` for one only
  its organisation may use. Whether a package is public or private is the owner's setting on the registry.
- The module must pass `check` first.
- `package.json` carries the module's summary under `modulecraft` (format, category, buses, supply, sheet, parts) and,
  when the folder is in git, the commit it was published from and whether it had changes then.
- The tarball is the same bytes for the same folder: npm's fixed file date, sorted names, no owners.
- `get @OWNER/ID[@VERSION]` checks the tarball against the registry's sha512 and takes only plain files inside it.
- The registry and token: `MODULECRAFT_REGISTRY` (a Forgejo's address, or any npm registry's ending in `/npm/`),
  `MODULECRAFT_TOKEN`, else the `_authToken` of that registry in `~/.npmrc`.

Plain npm works as well, and its folder is a registry for every command:

```sh
echo "@hardcraft:registry=https://git.hardcraft.ai/api/packages/hardcraft/npm/" >> .npmrc
npm install @hardcraft/adafruit-bh1750
MODULECRAFT_PATH=node_modules/@hardcraft python3 tools/modulecraft.py show adafruit-bh1750
```
