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

## Finding one

`modulecraft list`, `modulecraft show ID`, or read `/modules.json`. Choose by what it measures, the bus the user's
controller has free, the supply they have (3.3 or 5 V), and whether it plugs in without soldering (Grove,
STEMMA QT/Qwiic). Say how far each candidate is trusted (`verified`, and `# est` numbers), and when none fits, offer to
make one.

## Using one

- **Jumper wires**: `modulecraft get ID PROJECT/` puts the folder in `PROJECT/modules/ID/`. With a Hardcraft wiring file
  (`wiring.toml`, craftcore/wiring), name it as a part (`[part.x] module = "ID"`) and run `wiring.py`: drawing, checks,
  pin header. Without one, give the user a pin-to-pin table from the module's pins and their controller's.
- **A board**: `pcbcraft schematic sheet BOARD.kicad_sch --add PROJECT/modules/ID/ID.kicad_sch --nets PORT=NET,…`.
  Ask which rail each supply port goes to; never pick one silently. Read `sheet.toml`'s `missing` to the user (a
  footprint not there yet), and its `status` (drawn / built / tested).
- **Before anything is plugged in**: ask the user to read the pin names printed on the module in their hand and compare
  them with `module.toml`. A clone may differ; the module in hand wins, and the difference is a new module.

## Making one

1. Ask for the maker's product page and the board in hand (if they have it). Read the maker's documents and the main
   chip's datasheet.
2. `modulecraft new ID` (maker-part, lower case: `adafruit-bh1750`; an unbranded clone by its print: `gy-bme280`). With
   `MODULECRAFT_PATH` set it goes into the user's own registry; otherwise into the clone of the public one.
3. Fill in `module.toml` as FORMAT.md in the repository says: pins in printed order with their kinds, supply range,
   logic level, addresses, size and connector place, `part3d` for the main parts, `[circuit]` with a KiCad symbol and
   an LCSC number for each part where you can find them, `[sources]` with urls and confidence.
   - Facts only, in your own words. Copy no maker's picture, drawing, schematic, board file or text.
   - A number you estimated carries `# est`. A circuit the maker does not publish is the usual one, said so.
   - `verified = "maker"` only when the maker publishes the pin order; `"module"` only after the user read their
     module's pins to you (add a dated `verified_note`); else `"no"`.
4. `modulecraft check ID` until it has no errors; tell the user the notes it leaves.
5. `modulecraft sheet ID` draws the KiCad sheet (needs pcbcraft and KiCad 10). Lay it out with the `sheet` key
   (`place`, `headings`, `omit`, `rename`: FORMAT.md) and look at `<id>.svg` before keeping it.
6. Show the user the module: `modulecraft show ID`, the sheet's picture, or a local site
   (`modulecraft site /tmp/mc && python3 -m http.server -d /tmp/mc`).
7. Keep it in their registry, or, when they want it public, open a pull request to hardcraft-ai/modulecraft with the
   folder alone (CONTRIBUTING.md); say which assistant did the work.
