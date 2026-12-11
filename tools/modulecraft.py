#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""ModuleCraft: small boards (sensor breakouts, radios, drivers, controllers) described once, used by every project.

    modulecraft list [--json]                 the modules there are, one line each
    modulecraft show ID                       one module: what it is, its pins, its sheet
    modulecraft check [ID ...]                check modules against the format (all when none named)
    modulecraft new ID                        a module.toml to fill in, in modules/ID/
    modulecraft get ID [DIR]                  copy a module into a project: DIR/modules/ID (DIR: .)
    modulecraft sheet ID ... [--force]        draw a module's circuit as its KiCad sheet (pcbcraft)
    modulecraft site OUT [--head FILE]        the web site, into the folder OUT

Modules are read from modules/ beside this tool, and from each folder named in MODULECRAFT_PATH
(colon separated) before it: an organisation keeps its own modules there, apart from the public ones.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLIC = os.path.join(ROOT, "modules")

CATEGORIES = {"sensor": "Sensors", "controller": "Controllers", "output": "Outputs and drivers",
              "radio": "Radios", "power": "Power", "display": "Displays", "input": "Inputs", "other": "Other"}
KINDS = {"supply", "supply-out", "ground", "clock", "data", "tx", "rx", "in", "out", "io", "select", "special", "nc"}
WIRES = {"red", "orange", "black", "yellow", "blue", "green", "white", "purple", "grey", "brown"}
VERIFIED = {"maker", "module", "no"}
ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)+$")


def dirs():
    extra = [d for d in os.environ.get("MODULECRAFT_PATH", "").split(":") if d]
    return extra + [PUBLIC]


def find(mid):
    for d in dirs():
        p = os.path.join(d, mid, "module.toml")
        if os.path.exists(p):
            return p
    return None


def load(mid):
    p = find(mid)
    if not p:
        raise SystemExit(f"no module {mid} in " + ", ".join(dirs()))
    with open(p, "rb") as f:
        m = tomllib.load(f)
    m["_file"] = p
    m["_dir"] = os.path.dirname(p)
    m["_public"] = os.path.dirname(os.path.dirname(p)) == PUBLIC
    return m


def all_ids():
    seen = []
    for d in dirs():
        if not os.path.isdir(d):
            continue
        for x in sorted(os.listdir(d)):
            if os.path.exists(os.path.join(d, x, "module.toml")) and x not in seen:
                seen.append(x)
    return seen


def pins(m):
    """Every pin of the module, with its connector: (connector, pin dict)."""
    out = []
    for c in m.get("connector", []) + m.get("other_connector", []):
        for i, q in enumerate(c.get("pins", [])):
            out.append((c, q if isinstance(q, dict) else {"n": i + 1, "name": q}))
    return out


def buses(m):
    """What the module speaks, read from its data: I2C, I2S, UART, SPI, analog, GPIO."""
    names = {q["name"].upper() for _, q in pins(m)}
    b = []
    if m.get("i2c") or {"SDA", "SCL"} <= names:
        b.append("I2C")
    if names & {"BCLK", "LRCL", "WS", "LRCLK"}:
        b.append("I2S")
    if names & {"TX", "RX", "TXD", "RXD"}:
        b.append("UART")
    if names & {"MOSI", "MISO", "SCK", "SDI", "SDO"} and "I2C" not in b:
        b.append("SPI")
    if not b and not m.get("controller"):
        b.append("GPIO")
    return b


def plugs(m):
    """The cable systems a module plugs into without soldering: Grove, STEMMA QT / Qwiic."""
    t = {c.get("type", "header") for c in m.get("connector", []) + m.get("other_connector", [])}
    return sorted(x for x in t if x in ("grove", "stemma-qt", "qwiic", "jst-sh"))


def sheet(m):
    p = os.path.join(m["_dir"], "sheet.toml")
    if not os.path.exists(p):
        return None
    with open(p, "rb") as f:
        return tomllib.load(f)


def summary(m):
    st = sheet(m)
    return {"id": m["id"], "name": m["name"], "what": m.get("what", ""), "category": m.get("category", "other"),
            "maker": m.get("maker", ""), "part": m.get("part", ""), "supply": m.get("supply"),
            "io": m.get("io"), "i2c": m.get("i2c", []), "buses": buses(m), "plugs": plugs(m),
            "size": (m.get("board") or {}).get("size") or m.get("size"), "verified": m.get("verified", "no"),
            "controller": bool(m.get("controller")), "own": m.get("maker") == "own",
            "sheet": {"version": st.get("version"), "status": st.get("status"),
                      "ports": [x["name"] for x in st.get("ports", [])]} if st else None,
            "parts": [{"ref": x.get("ref"), "part": x.get("part") or x.get("value"), "lcsc": x.get("lcsc")}
                      for x in m.get("circuit", {}).get("parts", [])],
            "public": m["_public"]}


# ---------------------------------------------------------------------------------------------------- check
def check(m, folder_id):
    """What is wrong with a module (errors) and what should still be looked at (notes)."""
    err, note = [], []
    for k in ("id", "name", "what", "category", "maker", "supply", "verified", "sources"):
        if k not in m:
            err.append(f"no {k}")
    if m.get("id") != folder_id:
        err.append(f"id {m.get('id')!r} is not its folder's name {folder_id!r}")
    if not ID_RE.match(folder_id):
        err.append("id: maker-part in lower case, words joined by '-' (adafruit-bh1750)")
    if m.get("category") and m["category"] not in CATEGORIES:
        err.append(f"category {m['category']!r}: one of " + ", ".join(CATEGORIES))
    if m.get("verified") and m["verified"] not in VERIFIED:
        err.append(f"verified {m['verified']!r}: maker, module or no")
    if m.get("verified") == "no":
        note.append("pin order not checked against the maker or a module in hand")
    s = m.get("supply")
    if s is not None and not (isinstance(s, list) and len(s) == 2 and s[0] <= s[1]):
        err.append("supply: [lowest, highest] in volts")
    if not (m.get("board") or {}).get("size") and not m.get("size"):
        err.append("no size: [width, height] in mm")
    if not m.get("connector"):
        err.append("no [[connector]]")
    for c in m.get("connector", []) + m.get("other_connector", []):
        ns = []
        for i, q in enumerate(c.get("pins", [])):
            if not isinstance(q, dict):
                continue
            ns.append(q.get("n"))
            if q.get("kind") and q["kind"] not in KINDS:
                err.append(f"{c.get('name')} pin {q.get('name')}: kind {q['kind']!r} (one of {', '.join(sorted(KINDS))})")
            if q.get("wire") and q["wire"] not in WIRES:
                err.append(f"{c.get('name')} pin {q.get('name')}: wire {q['wire']!r}")
        if len(ns) != len(set(ns)):
            err.append(f"{c.get('name')}: a pin number twice")
        if c in m.get("connector", []) and "pos" not in c:
            note.append(f"{c.get('name')}: no pos, the 3D view guesses where it is")
    circ = m.get("circuit", {})
    refs = {x.get("ref") for x in circ.get("parts", [])}
    for n in circ.get("nets", []):
        if not isinstance(n, dict):
            continue
        for p in n.get("pins", []):
            r = p.split(".", 1)[0]
            if r not in refs:
                err.append(f"net {n.get('net')}: {p} is on no part of the circuit")
    if circ and not any("symbol" in x for x in circ.get("parts", [])):
        note.append("circuit without symbols: no KiCad sheet can be drawn from it")
    for x in circ.get("parts", []):
        if "symbol" in x and x.get("part") and not x.get("lcsc") and x.get("ref", "").startswith(("U", "IC", "Q")):
            note.append(f"{x['ref']} {x['part']}: no lcsc number")
    src = m.get("sources", {})
    if not src.get("urls"):
        err.append("sources: no urls; every number comes from somewhere")
    if "confidence" not in src:
        note.append("sources: no confidence (how sure each kind of number is)")
    st_path = os.path.join(os.path.dirname(m["_file"]), "sheet.toml")
    if os.path.exists(st_path):
        with open(st_path, "rb") as f:
            st = tomllib.load(f)
        if not os.path.exists(os.path.join(os.path.dirname(m["_file"]), f"{folder_id}.kicad_sch")):
            err.append("sheet.toml without its .kicad_sch")
        for x in st.get("missing", []):
            note.append(f"sheet: {x}")
    return err, note


def cmd_check(ids):
    bad = 0
    for mid in ids or all_ids():
        m = load(mid)
        err, note = check(m, os.path.basename(m["_dir"]))
        print(f"{mid:22s} {'ok' if not err else f'{len(err)} error(s)'}" + (f", {len(note)} to look at" if note else ""))
        for e in err:
            print(f"    error  {e}")
        for n in note:
            print(f"    note   {n}")
        bad += bool(err)
    return 1 if bad else 0


# ---------------------------------------------------------------------------------------------------- the rest
def cmd_list(as_json):
    rows = [summary(load(i)) for i in all_ids()]
    if as_json:
        print(json.dumps(rows, indent=1))
        return 0
    for r in rows:
        v = "" if r["verified"] != "no" else "  (pins not checked)"
        print(f"{r['id']:22s} {r['category']:10s} {'/'.join(r['buses']) or '-':9s} {r['name']}: {r['what']}{v}")
    return 0


def cmd_show(mid):
    m = load(mid)
    s = summary(m)
    print(f"{m['name']}  ({mid}{'' if s['public'] else ', your own registry'})")
    print(f"  {m.get('what', '')}; {m.get('maker', '')} {m.get('part', '')}".rstrip())
    if s["supply"]:
        print(f"  supply {s['supply'][0]}-{s['supply'][1]} V, logic {s['io'] if s['io'] != 'supply' else 'at the supply'}")
    print(f"  speaks {', '.join(s['buses']) or '-'}" + (f", I2C at {', '.join(s['i2c'])}" if s["i2c"] else ""))
    for c, q in pins(m):
        print(f"  {c.get('name', ''):6s} {q.get('n', ''):>3}  {q['name']:10s} {q.get('kind', '')}")
    if s["sheet"]:
        print(f"  sheet {mid}.kicad_sch v{s['sheet']['version']} ({s['sheet']['status']}), ports {', '.join(s['sheet']['ports'])}")
    print(f"  file  {m['_file']}")
    return 0


TEMPLATE = '''# {name}: one line on what the board is and what it carries.
# Every number comes from the maker's documentation or a module in hand: say which under [sources].
# A number estimated (from a photo, a seller's drawing) carries "# est" at its end.
id = "{id}"
name = "{name}"
what = ""                       # what it senses or does, in a few words: "temperature, humidity"
category = "sensor"             # {cats}
maker = ""                      # "own" for a board of ours
part = ""                       # the maker's product number
size = [0.0, 0.0]               # width x height, mm, the connector edge at the bottom
supply = [3.3, 5.0]             # lowest and highest supply, V
io = "supply"                   # logic level, V, or "supply" when it follows the supply
# i2c = ["0x44"]                # addresses it can take, the default first
verified = "no"                 # maker: pin order from the maker; module: checked on a module in hand; no

[board]
size = [0.0, 0.0]
thickness = 1.6

[[connector]]
name = "J1"
type = "header"                 # header, grove, stemma-qt
pos = [0.0, 0.0]                # pin 1, mm from the board's bottom left corner
dir = "x"                       # the way the pins run
pitch = 2.54
pins = [
  {{ n = 1, name = "VIN", kind = "supply" }},
  {{ n = 2, name = "GND", kind = "ground" }},
]

# [circuit]                     # the circuit on the board, as facts: parts and nets; a KiCad sheet is drawn from it
# parts = [ {{ ref = "U1", part = "", what = "", symbol = "LIB:NAME", lcsc = "" }} ]
# nets = [ {{ net = "VIN", pins = ["J1.1", "U1.VDD"] }} ]

[sources]
urls = []
confidence = {{ pinout = "", dimensions = "" }}
'''


def cmd_new(mid):
    if not ID_RE.match(mid):
        raise SystemExit("an id is maker-part in lower case, words joined by '-': adafruit-bh1750")
    if find(mid):
        raise SystemExit(f"{mid} is there already: {find(mid)}")
    base = (os.environ.get("MODULECRAFT_PATH", "").split(":")[0] or PUBLIC)
    d = os.path.join(base, mid)
    os.makedirs(d)
    name = mid.split("-", 1)[-1].upper()
    with open(os.path.join(d, "module.toml"), "w") as f:
        f.write(TEMPLATE.format(id=mid, name=name, cats=", ".join(CATEGORIES)))
    print(f"new        {d}/module.toml: fill it in from the maker's documentation, then modulecraft check {mid}")
    return 0


def cmd_get(mid, dest):
    m = load(mid)
    out = os.path.join(dest, "modules", mid)
    if os.path.exists(out):
        raise SystemExit(f"{out} is there already: the project's copy is its own, change it there")
    shutil.copytree(m["_dir"], out)
    s = summary(m)
    print(f"copied     {mid} into {out}")
    print(f"wiring     [part.x] module = \"{mid}\" in a wiring.toml beside {os.path.join(dest, 'modules')}")
    if s["sheet"]:
        nets = ",".join(f"{p}=NET" for p in s["sheet"]["ports"])
        print(f"board      pcbcraft schematic sheet BOARD.kicad_sch --add {out}/{mid}.kicad_sch --nets {nets}")
    return 0


def main(a):
    if not a or a[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    c, rest = a[0], a[1:]
    if c == "list":
        return cmd_list("--json" in rest)
    if c == "show" and rest:
        return cmd_show(rest[0])
    if c == "check":
        return cmd_check(rest)
    if c == "new" and rest:
        return cmd_new(rest[0])
    if c == "get" and rest:
        return cmd_get(rest[0], rest[1] if len(rest) > 1 else ".")
    if c == "sheet" and rest:
        return subprocess.call([sys.executable, os.path.join(ROOT, "tools", "sheets.py"), "module", *rest])
    if c == "site" and rest:
        return subprocess.call([sys.executable, os.path.join(ROOT, "site", "build.py"), *rest])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
