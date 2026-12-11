---
name: modulecraft
description: Find, use and make small electronic modules (sensor breakouts, radios, drivers, controllers) with ModuleCraft - search the registry for a module that does a job, take it into a project (jumper wiring or a KiCad board as a hierarchical sheet), and make a new module from the maker's documents with its pins in order, circuit, KiCad sheet and sources, checked against the module in the user's hand. Use when the user wants a sensor or a breakout for a project, asks which module to use or how to wire one, wants a module's KiCad sheet on their board, or has a board that ModuleCraft does not describe yet.
---

# ModuleCraft

A module is a folder `modules/<id>/`: `module.toml` (pins in the order printed on the board, supply, logic level,
I²C addresses, size, the circuit as parts and nets, sources), and when drawn, `<id>.kicad_sch` with `sheet.toml`.
The public registry is https://github.com/hardcraft-ai/modulecraft, browsable at https://modulecraft.hardcraft.ai;
`/modules.json` there summarises every module, `/md/<id>.md` is one module as text.

The tool is `python3 tools/modulecraft.py` in a clone of the repository (call it `modulecraft` below). Clone it when
the user has none; say where. Python 3.11+.

The user's own modules (or their company's) live in a registry of their own, laid out as `modules/` is: one folder
per module, `REGISTRY/<id>/module.toml`. Name it in `MODULECRAFT_PATH` (colon separated) for every command: they all
read it first, `new` writes into it, and `sheet` writes a module's sheet beside its module.toml wherever it is.

## Finding one

`modulecraft list`, `modulecraft show ID`, or read `/modules.json`. Choose by what it measures, the bus the user's
controller has free, the supply they have (3.3 or 5 V), and whether it plugs in without soldering (Grove,
STEMMA QT/Qwiic). Say how far each candidate is trusted (`verified`, and `# est` numbers), and when none fits, offer to
make one.

## Using one

- **Jumper wires**: `modulecraft wire ID CONTROLLER` proposes which controller pin each module pin goes to (supply at
  a level both take, ground, a free I²C or UART unit, free GPIOs); give the user that table, moved where their build
  needs. `modulecraft get ID PROJECT/` puts the folder in `PROJECT/modules/ID/`. With a Hardcraft wiring file
  (`wiring.toml`, craftcore/wiring), name it as a part (`[part.x] module = "ID"`) and run `wiring.py`: drawing, checks,
  pin header; the controller is a module too (`raspberrypi-pico-w`), found in the registry without a copy.
- **A board**: `pcbcraft schematic sheet BOARD.kicad_sch --add PROJECT/modules/ID/ID.kicad_sch --nets PORT=NET,…`.
  Ask which rail each supply port goes to; never pick one silently. Read `sheet.toml`'s `missing` to the user (a
  footprint not there yet), and its `status` (drawn / built / tested).
- **Before anything is plugged in**: ask the user to read the pin names printed on the module in their hand and compare
  them with `module.toml`. A clone may differ; the module in hand wins, and the difference is a new module.

## Making one

1. Ask for the maker's product page and the board in hand (if they have it), and which version they have when the
   maker sells several (an LED colour, a revision). Read the maker's documents and the main chip's datasheet.
   - Pin order and board size are often not on the product page: look for the maker's pinout page or guide, and the
     board's own design files where the maker publishes them (many do, as open hardware). Read numbers from them
     (size, holes, the order of the pads, part values); copy none of the files into the module.
   - When the page and the design files disagree (a socket on one and not the other), they are two revisions: ask
     the user which they have, describe that one, and say the other in `notes`.
   - A number found nowhere is left out (or estimated and marked `# est`), and the gap said in `[sources]`
     `confidence`. When the main chip is not named, say so; draw no circuit for it rather than guess one.
2. `modulecraft new ID` (maker-part, lower case: `adafruit-bh1750`; an unbranded clone by its print: `gy-bme280`). With
   `MODULECRAFT_PATH` set it goes into the user's own registry; otherwise into the clone of the public one.
3. Fill in `module.toml` as FORMAT.md in the repository says: pins in printed order with their kinds, supply range,
   logic level, addresses, size and connector place, `part3d` for the main parts, `[circuit]` with a KiCad symbol and
   an LCSC number for each part where you can find them (`sourcecraft lookup PART` when the user has SourceCraft),
   `[sources]` with urls and confidence.
   - Symbols: KiCad's own first (`pcbcraft schematic symbols WORDS`). When KiCad has none, draw one from the
     datasheet's pin table into a `.kicad_sym` file in the module's folder and use it as `FILE:NAME`; never a generic
     connector standing in for a chip. A footprint KiCad does not have is listed by the sheet as missing.
   - Facts only, in your own words. Copy no maker's picture, drawing, schematic, board file or text.
   - A number you estimated carries `# est`. A circuit the maker does not publish is the usual one, said so.
   - `verified = "maker"` only when the maker publishes the pin order; `"module"` only after the user read their
     module's pins to you (add a dated `verified_note`); else `"no"`.
4. `modulecraft check ID` until it has no errors; tell the user the notes it leaves.
5. `modulecraft sheet ID` draws the KiCad sheet beside module.toml (needs pcbcraft and KiCad 10). Look at `<id>.svg`
   (`modulecraft show ID` prints its path). The first drawing puts the parts in a row: lay it out with the `sheet` key
   (`place`, `headings`, `omit`, `rename`: FORMAT.md) as the schematic skill says (supply group, level shifter host
   side left, the sensor right), `--force` to draw again. The sheet's ERC reports a supply port as "not driven": that
   is expected, the board drives it; `check` shows any other ERC error.
6. Show the user the module: `modulecraft show ID`, the sheet's picture, or the site made locally into a folder of
   theirs (`modulecraft site DIR && python3 -m http.server -d DIR`). The site is made from the public registry
   only: a module of the user's own shows there once it is in the public one.
7. Keep it in their registry, or, when they want it public, open a pull request to hardcraft-ai/modulecraft with the
   folder alone (CONTRIBUTING.md); say which assistant did the work.
