# ModuleCraft

Small boards (sensor breakouts, radios, drivers, controllers) described once, for every project: pins in the order
printed on the board, supply and logic level, addresses, the circuit as facts, a KiCad sheet to drop into a board of
your own, and a 3D shape. Every number names where it came from and how sure it is.

[ModuleCraft](https://hardcraft.ai/modulecraft/) is part of [Hardcraft](https://hardcraft.ai): open bench tools for embedded developers, designed with AI.

**Browse:** [modulecraft.hardcraft.ai](https://modulecraft.hardcraft.ai): search, filter, and each module with the
ways to use it.

```sh
python3 tools/modulecraft.py list                        # what there is
python3 tools/modulecraft.py show seeed-grove-sht40      # one module
python3 tools/modulecraft.py get seeed-grove-sht40 my-build/   # a copy into a project: my-build/modules/<id>/
python3 tools/modulecraft.py wire seeed-grove-sht40 raspberrypi-pico-w   # which controller pin each pin goes to
python3 tools/modulecraft.py new acme-thermo-probe       # a module.toml to fill in
python3 tools/modulecraft.py get @hardcraft/adafruit-bh1750 my-build/   # the same from the package registry
python3 tools/modulecraft.py publish acme-thermo-probe --owner acme      # a module as the npm package @acme/acme-thermo-probe
python3 tools/modulecraft.py check                       # every module against the format
python3 tools/modulecraft.py sheet adafruit-bh1750       # its circuit as a KiCad sheet (needs pcbcraft)
python3 tools/modulecraft.py outdated my-board/          # a KiCad board's sheets that came from here: which have moved on since
python3 tools/modulecraft.py site OUT                    # the web site
```

Python 3.11 or newer. Drawing sheets needs [PCBCraft](https://github.com/hardcraft-ai/pcbcraft) and KiCad 10; the
site's 3D views come from [craftcore](https://github.com/hardcraft-ai/craftcore) (`CRAFTCORE_PATH`, default beside
this repository).

## Using a module

- **On jumper wires**: `get` copies it into the project, and a
  [Hardcraft wiring](https://github.com/hardcraft-ai/craftcore/tree/main/wiring) file names it: the drawing, the 3D
  view, the checks and the firmware's pin header are made from the module's pins.
- **On a board**: its sheet goes into a KiCad schematic as a hierarchical sheet,
  `pcbcraft schematic sheet BOARD.kicad_sch --add modules/<id>/<id>.kicad_sch --nets PORT=NET,…`. The copy keeps where it
  came from (repository, commit, version, checksum), and `outdated` reads that back when the board gets a new
  revision: which sheets are as they are here now, and which have moved on. Nothing is replaced by itself.
- **With an AI**: every module is also Markdown and JSON on the site (`/llms.txt`, `/modules.json`, `/md/<id>.md`), and
  [skill/modulecraft](skill/modulecraft/SKILL.md) is the skill an assistant loads to use and make modules.

## Your own modules

Modules of your own or your company's stay out of this registry: keep them in a registry of your own, laid out as
`modules/` is (`REGISTRY/<id>/module.toml`), and name it in `MODULECRAFT_PATH` (colon separated). Every command reads
those registries first, then this one; `new` writes into the first, and `sheet` draws a module's sheet into its own
folder, wherever that is. A module there with a public id wins.

Modules are also published as packages to [git.hardcraft.ai](https://git.hardcraft.ai), an open Forgejo whose
package registry speaks npm: an account there lets you publish your own, public or for your organisation only. See
[Publishing](FORMAT.md#publishing-a-module-as-a-package).

## Making a module

[FORMAT.md](FORMAT.md) is the format, field by field. The short way is to give your AI the maker's page and the
prompt from [modulecraft.hardcraft.ai/make](https://modulecraft.hardcraft.ai/make/). To add one here, see
[CONTRIBUTING.md](CONTRIBUTING.md).

## Licences

Tools Apache-2.0 ([LICENSE](LICENSE)). Module descriptions, sheets and drawings CC BY 4.0; circuits of our own
boards CERN-OHL-S-2.0. Product names belong to their makers and are used to say which board a module describes.
