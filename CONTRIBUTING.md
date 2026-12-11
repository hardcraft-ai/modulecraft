# Contributing

A module here is used by projects that will plug a real board into it, so a wrong pin is the costliest mistake.

- **Facts, in your own words.** Pin names and order, voltages, sizes, a circuit's parts and nets are facts. Copy no
  maker's photos, drawings, schematics, board files or text, also not traced or reworded line by line. Name every
  source under `[sources]`, with how sure each kind of number is.
- **Mark what you estimated.** A number not read from a source carries `# est`. A module whose maker publishes no
  schematic gets the usual circuit, marked as an estimate.
- **Say how the pin order is known.** `verified = "maker"` from the maker's documents, `"module"` checked on one in
  hand (with a dated `verified_note`), `"no"` otherwise. Never `"module"` without a module.
- **Photos are your own**, taken on your bench: `photo-*.jpg` in the module's folder.
- **`modulecraft check` is clean** before a pull request; a sheet is drawn with `modulecraft sheet`, not by hand.
- One module per pull request, its folder only. Written by you or by your AI assistant; say which assistant if one did
  the work.
