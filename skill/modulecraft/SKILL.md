---
name: modulecraft
description: Find, use and make small electronic modules (sensor breakouts, radios, drivers, controllers) with ModuleCraft - search the registry for a module that does a job, take it into a project (jumper wiring or a KiCad board as a hierarchical sheet), and make a new module from the maker's documents with its pins in order, circuit, KiCad sheet and sources, checked against the module in the user's hand. It also holds ready circuit blocks to put on a board of one's own as sheets: the CAN FD port (plain and isolated) and node of a chain of instrument cards, an isolated supply from that chain, RF stages. Use when the user wants a sensor or a breakout for a project, asks which module to use or how to wire one, wants a module's KiCad sheet on their board, has a board that ModuleCraft does not describe yet, or draws a board that is to join a CAN chain of instruments, take its power from the chain or float beside it, or carry an RF stage.
---

# ModuleCraft

A module is a folder `modules/<id>/`: `module.toml` (pins in the order printed on the board, supply, logic level,
I²C addresses, size, the circuit as parts and nets, sources), and when drawn, `<id>.kicad_sch` with `sheet.toml`;
`NOTES.md` for you, and for many a driver `NAME.c` that loads into a running craftcore device on any of its chips.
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

Read the module's `NOTES.md` first, and the controller chip's in craftcore (`fw-*/NOTES.md`): how to use it, what goes
wrong and how that looks. When you learn something new with a module in hand, add it there, and say under **Tested**
what ran.

- **Jumper wires**: `modulecraft wire ID CONTROLLER` (`--connector NAME` for a board with two ways in, a header
  and a Qwiic socket) proposes which controller pin each module pin goes to (supply at
  a level both take, ground, a free I²C or UART unit, free GPIOs); give the user that table, moved where their build
  needs. `modulecraft get ID PROJECT/` puts the folder in `PROJECT/modules/ID/`; `get @OWNER/ID[@VERSION]` takes it
  from the package registry (git.hardcraft.ai) instead. With a Hardcraft wiring file
  (`wiring.toml`, craftcore/wiring), name it as a part (`[part.x] module = "ID"`) and run `wiring.py`: drawing, checks,
  pin header; the controller is a module too (`raspberrypi-pico-w`), found in the registry without a copy.
- **A board**: `pcbcraft schematic sheet BOARD.kicad_sch --add PROJECT/modules/ID/ID.kicad_sch --nets PORT=NET,…`.
  Ask which rail each supply port goes to; never pick one silently. Read `sheet.toml`'s `missing` to the user (a
  footprint not there yet), and its `status` (drawn / built / tested).
- **A new revision of a board**: a sheet on a board is a copy, and stays as it was taken while its module moves on.
  Before the first change of every new revision run `modulecraft outdated BOARD` (the project's folder or its top
  schematic; `git pull` in the clone first). It reads the source, version and checksum on each sheet box and tells
  which sheets are as the registry has them, which have moved on (with the commits since and the module's
  `NOTES.md` to read) and which have only new notes. Read what changed to the user and ask, sheet by sheet,
  whether the revision takes the new one: nothing is replaced by itself, and a board that is made and works need
  not follow. Taking it is `pcbcraft schematic sheet --add` again in place of the old sheet, then the board
  updated from the schematic. A sheet the board changed after taking it is a circuit of the board's own from
  then on: carry the change over by hand, or leave it. Exit code 1 means that a sheet has moved on, so the
  command also serves as a check in a board's own CI.
- **Before anything is plugged in**: ask the user to read the pin names printed on the module in their hand and compare
  them with `module.toml`. A clone may differ; the module in hand wins, and the difference is a new module.

## Circuit blocks for a board

The modules whose maker is `own` (`modulecraft list | grep hardcraft-`) are not things to buy: they are circuits of ours,
drawn as sheets for a board of one's own. Before drawing any of these anew, take the sheet:

| the board | sheet |
| --- | --- |
| is one card of a chain of instrument cards and has no controller yet | `hardcraft-can-node` |
| joins the chain with a CAN FD controller of its own | `hardcraft-can-port` |
| joins the chain with a controller of its own while its ground stays apart from the chain's (an instrument that floats, a board a computer also feeds by USB) | `hardcraft-can-port-iso` |
| takes its 5 V from the chain's cable across that gap | `hardcraft-chain-supply`, beside `hardcraft-can-port-iso` |
| carries an RF stage: attenuator, amplifier, filter, power meter, guard | `hardcraft-rf-…` |

They go on as any sheet does (`pcbcraft schematic sheet … --add`, above). Read the block's `NOTES.md` first: which net each
port takes, what the block gives and within what limits, and how its parts are to stand on the board. Say its `status` to the
user: most are drawn and reckoned, not yet built or measured. A block that almost fits is not redrawn in the project: say what
is missing, and change the block or make one beside it.

## Making one

1. Ask for the maker's product page and the board in hand (if they have it), and which version they have when the
   maker sells several (an LED colour, a revision). Read the maker's documents and the main chip's datasheet.
   - Pin order and board size are often not on the product page: look for the maker's pinout page or guide, and the
     board's own design files where the maker publishes them (many do, as open hardware). Read numbers from them
     (size, holes, the order of the pads, part values); copy none of the files into the module.
   - When the page and the design files disagree (a socket on one and not the other), they are two revisions: ask
     the user which they have, describe that one, and say the other in `notes`.
   - Finding the documents: search the web for the maker's guide or pinout page by product number and chip; many
     makers' guides have a plain-text or "view all" form that reads better than the product page. Read the main
     chip's datasheet too (its application circuit, its pin table).
   - Pin order: the order of the printed labels along the edge, from the maker's pinout page, board files or their
     product photos of that revision (reading the order is a fact; copy no picture). Found there: `verified =
     "maker"`. Only the labels known, not their order: write the order you believe with `# est`, `verified = "no"`,
     and tell the user to read it off their module.
   - A number found nowhere is left out (or estimated and marked `# est`), and the gap said in `[sources]`
     `confidence`; a product size, when the board outline is not published, is the board's size `# est`.
   - The circuit: from the maker's schematic when published. When it is not but the chip is named, write the usual
     circuit around it (the chip's application circuit, plus what the guide says the board carries: a regulator, a
     level shifter, pull-ups of a value) marked as an estimate, so that a sheet can be drawn. When the chip is not
     named, write no circuit: the module has no sheet then (`sheet` says so), which is fine.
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

## Publishing one

A module the user wants to share or keep for their organisation goes to the package registry as `@OWNER/ID`:
`modulecraft publish ID --owner OWNER` (their user or organisation on git.hardcraft.ai; `--dry-run --pack DIR` shows
the package without sending it). It needs `version` in module.toml, raised every time, and for a module of their own
registry a `license` the user chooses: ask, never pick one. The token is the user's: `MODULECRAFT_TOKEN` or npm's
login to that registry; never ask them to paste it into the chat. Whether a package is public is their setting there.
