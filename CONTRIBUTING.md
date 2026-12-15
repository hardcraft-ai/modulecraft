# Contributing

A module here is used by projects that will plug a real board into it, so a wrong pin is the costliest mistake.

- **Facts, in your own words.** Pin names and order, voltages, sizes, a circuit's parts and nets are facts. Copy no
  maker's photos, drawings, schematics, board files or text, also not traced or reworded line by line. Name every
  source under `[sources]`, with how sure each kind of number is.
- **Mark what you estimated.** A number not read from a source carries `# est`. A module whose maker publishes no
  schematic gets the usual circuit, marked as an estimate.
- **Say how the pin order is known.** `verified = "maker"` from the maker's documents, `"module"` checked on one in
  hand (with a dated `verified_note`), `"no"` otherwise. Never `"module"` without a module.
- **Photos are your own**, taken on your bench: `photo-*.jpg` in the module's folder
  (`photo-top.jpg`, seen from above and cut at the board's edges, shows in wiring maps).
- **What you learned goes into `NOTES.md`**: what went wrong, how it looked, what it was. `**Tested**` says what ran on
  a real module, and nothing more.
- **A driver** (`NAME.c`) uses craftcore's `common/hal.h` only, names no board and no pin, and has a test in `tests/`.
- **`modulecraft check` is clean** before a pull request; a sheet is drawn with `modulecraft sheet`, not by hand.
- **The checks of a pull request** (`.github/workflows/check.yml`) run the same on every module: `check`, the site
  built from them, and every sheet drawn again with KiCad and the latest pcbcraft. A sheet that draws otherwise than
  the one committed fails; the run keeps the sheets as drawn, to look at. The site is published from main once a
  commit's checks have passed.
- One module per pull request, its folder only. Written by you or by your AI assistant; say which assistant if one did
  the work.
