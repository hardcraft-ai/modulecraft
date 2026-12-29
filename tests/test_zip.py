#!/usr/bin/env python3
"""The zip of a module on the site holds its whole folder: python3 tests/test_zip.py SITE

A module's own footprints live in a folder inside it (ID.pretty). A zip without them gives a sheet whose parts name
footprints nobody has. Every file below modules/ID, hidden ones and caches aside, must be in SITE/get/ID.zip."""
import os, sys, zipfile

here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
site, bad, n = sys.argv[1], [], 0
for mid in sorted(os.listdir(os.path.join(here, "modules"))):
    d = os.path.join(here, "modules", mid)
    if not os.path.isfile(os.path.join(d, "module.toml")):
        continue
    with zipfile.ZipFile(os.path.join(site, "get", mid + ".zip")) as z:
        have = set(z.namelist())
    for root, dirs, names in os.walk(d):
        dirs[:] = [x for x in dirs if not x.startswith(".") and x != "__pycache__"]
        for name in names:
            rel = os.path.relpath(os.path.join(root, name), d).replace(os.sep, "/")
            if not name.startswith("."):
                n += 1
                if f"{mid}/{rel}" not in have:
                    bad.append(f"get/{mid}.zip has no {rel}")
print("\n".join(bad) or f"ok: {n} files of the modules are in their zips")
sys.exit(bool(bad))
