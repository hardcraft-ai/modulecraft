#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""ModuleCraft: small boards (sensor breakouts, radios, drivers, controllers) described once, used by every project.

    modulecraft list [--json]                 the modules there are, one line each
    modulecraft show ID                       one module: what it is, its pins, its sheet
    modulecraft check [ID ...]                check modules against the format (all when none named)
    modulecraft new ID                        a module.toml to fill in: in the first MODULECRAFT_PATH folder, else modules/
    modulecraft get ID [DIR]                  copy a module into a project: DIR/modules/ID (DIR: .)
    modulecraft get @OWNER/ID[@VER] [DIR]     the same from the package registry, checked against its checksum
    modulecraft publish ID [--owner O] [--pack DIR] [--dry-run]
                                              publish a module to the package registry as @O/ID (O: hardcraft)
    modulecraft wire ID CONTROLLER [--connector NAME]   which controller pin each module pin goes to (a first proposal)
    modulecraft sheet ID|FOLDER ... [--force] draw a module's circuit as its KiCad sheet (pcbcraft), beside its module.toml
    modulecraft outdated BOARD [--json]       the sheets of a KiCad board that came from here, and which have moved on since
                                              (BOARD: its folder or top .kicad_sch; exit 1 when one has)
    modulecraft site OUT [--head FILE]        the web site, into the folder OUT

Modules are read from each folder named in MODULECRAFT_PATH (colon separated), then from modules/ beside this tool.
A registry is laid out as modules/ is: one folder per module, REGISTRY/<id>/module.toml. An organisation keeps its own
modules in a registry of its own, apart from the public ones; a module there with a public id wins.

The package registry: MODULECRAFT_REGISTRY (default https://git.hardcraft.ai, a Forgejo; or any npm registry's
address ending in /npm/), token from MODULECRAFT_TOKEN or ~/.npmrc. A module is the npm package @OWNER/ID, so
`npm install` fetches it too, and node_modules/@OWNER is a registry folder for MODULECRAFT_PATH.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import package  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLIC = os.path.join(ROOT, "modules")

CATEGORIES = {"sensor": "Sensors", "controller": "Controllers", "output": "Outputs and drivers",
              "radio": "Radios", "power": "Power", "display": "Displays", "input": "Inputs", "rf": "RF bench", "other": "Other"}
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
        raise SystemExit(f"no module {mid}: looked for <folder>/{mid}/module.toml in " + ", ".join(dirs()))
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
    if coaxial(m):
        b.append("RF")
    if not b and not m.get("controller"):
        b.append("GPIO")
    return b


def plugs(m):
    """The cable systems a module plugs into without soldering: Grove, STEMMA QT / Qwiic."""
    t = {c.get("type", "header") for c in m.get("connector", []) + m.get("other_connector", [])}
    return sorted(x for x in t if x in ("grove", "stemma-qt", "qwiic", "jst-sh"))


def coaxial(m):
    """A module whose signals come by coaxial connectors (SMA): cables, not jumper wires."""
    return (m.get("connector") or [{}])[0].get("type") == "sma"


def passive(m):
    """A module that takes no supply (an attenuator, a filter): supply = [0, 0]."""
    s = m.get("supply")
    return bool(s) and not any(s)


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
            "built": m.get("built", True),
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
    for k in ("name", "what", "maker"):
        if k in m and not str(m[k]).strip():
            err.append(f"{k} is empty")
    if "i2c" in m and not (isinstance(m["i2c"], list) and all(re.match(r"^0x[0-9A-Fa-f]{2}$", str(x)) for x in m["i2c"])):
        err.append('i2c: a list of addresses, ["0x44"]')
    if m.get("id") != folder_id:
        err.append(f"id {m.get('id')!r} is not its folder's name {folder_id!r}")
    if not ID_RE.match(folder_id):
        err.append("id: maker-part in lower case, words joined by '-' (adafruit-bh1750)")
    if "version" in m and not package.SEMVER.match(str(m["version"])):
        err.append(f"version {m['version']!r}: major.minor.patch, raised at every publish")
    if "license" in m and not (isinstance(m["license"], str) and m["license"].strip()):
        err.append('license: an SPDX expression ("CC-BY-4.0") or "UNLICENSED"')
    if m.get("category") and m["category"] not in CATEGORIES:
        err.append(f"category {m['category']!r}: one of " + ", ".join(CATEGORIES))
    if "built" in m and not isinstance(m["built"], bool):
        err.append("built: false for a design of which no board has been made, else true or left out")
    if m.get("verified") and m["verified"] not in VERIFIED:
        err.append(f"verified {m['verified']!r}: maker, module or no")
    if m.get("verified") == "no":
        note.append("pin order not checked against the maker or a module in hand")
    s = m.get("supply")
    if s is not None and not (isinstance(s, list) and len(s) == 2 and s[0] <= s[1]):
        err.append("supply: [lowest, highest] in volts")
    size = (m.get("board") or {}).get("size") or m.get("size")
    if not size:
        err.append("no size: [width, height] in mm")
    elif not all(isinstance(v, (int, float)) and v > 0 for v in size):
        err.append(f"size {size}: width and height in mm, both above 0 (an estimate marked # est is better than none)")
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
            note.append(f"{x['ref']} {x['part']}: no lcsc number (find it with sourcecraft lookup, or on lcsc.com)")
        if str(x.get("symbol", "")).startswith("Connector_Generic:") and x.get("ref", "")[:1] not in ("J", "P"):
            err.append(f"{x['ref']}: a generic connector stands in for a part; give it a symbol (a .kicad_sym in the module's folder)")
    d = m.get("driver")
    if d:
        if not os.path.exists(os.path.join(m["_dir"], str(d.get("name")) + ".c")):
            err.append(f"driver: no {d.get('name')}.c in the module's folder")
        names = {q.get("name") for c in m.get("connector", []) for q in c.get("pins", []) if isinstance(q, dict)}
        err += [f"driver: {k} = {v!r} is no pin of the module" for k, v in d.get("pins", {}).items() if v not in names]
    h = m.get("host")
    if h:
        for k in ("widget", "enrich"):
            f = h.get(k)
            if f and not (str(f).endswith(".js") and os.path.exists(os.path.join(m["_dir"], str(f)))):
                err.append(f"host: {k} = {f!r} is no .js file in the module's folder")
        if h.get("enrich") and not h.get("command"):
            err.append("host: an enricher needs the command whose reply it reads (command = \"++name json\")")
        if not d:
            err.append("host: a widget or an enricher reads a driver's replies, and the module has no [driver]")
    if not os.path.exists(os.path.join(m["_dir"], "NOTES.md")):
        note.append("no NOTES.md: how to use it and what goes wrong, for an AI and a person")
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
        with open(st_path) as f:          # the check pcbcraft ran when the sheet was drawn, kept as comments
            erc = [ln.strip("# ").strip() for ln in f if ln.lstrip("# ").startswith("error")]
        for x in erc:
            if "not driven" not in x:      # a supply comes in through a port: KiCad cannot see it driven, as expected
                note.append(f"sheet erc: {x}")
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
    if not s["built"]:
        print("  a design: no board of it has been made yet")
    if passive(m):
        print("  passive, no supply")
    elif s["supply"]:
        print(f"  supply {s['supply'][0]}-{s['supply'][1]} V, logic {s['io'] if s['io'] != 'supply' else 'at the supply'}")
    print(f"  speaks {', '.join(s['buses']) or '-'}" + (f", I2C at {', '.join(s['i2c'])}" if s["i2c"] else ""))
    print("  connector pin  name       kind        can be")
    for c, q in pins(m):
        extra = f"{q['volts']:g} V" if q.get("volts") else ", ".join(q.get("fn", []))
        print(f"  {c.get('name', ''):9s} {q.get('n', ''):>3}  {q['name']:10s} {q.get('kind', ''):11s} {extra}")
    if s["sheet"]:
        print(f"  sheet {s['sheet']['status']} v{s['sheet']['version']}, ports {', '.join(s['sheet']['ports'])}")
        print(f"        {os.path.join(m['_dir'], mid + '.kicad_sch')}")
        print(f"        {os.path.join(m['_dir'], mid + '.svg')} (how it looks)")
    d = m.get("driver")
    if d:
        print(f"  driver {os.path.join(m['_dir'], d['name'] + '.c')} (a craftcore module; arguments " + " ".join(f"{k}=" for k in d.get("pins", {})) + ")")
    notes = os.path.join(m["_dir"], "NOTES.md")
    if os.path.exists(notes):
        print(f"  notes {notes} (how to use it, what goes wrong: read them first)")
    print(f"  file  {m['_file']}")
    return 0


TEMPLATE = '''# {name}: one line on what the board is and what it carries.
# Every number comes from the maker's documentation or a module in hand: say which under [sources].
# A number estimated (from a photo, a seller's drawing) carries "# est" at its end. A number nowhere to be found is
# left out, and the gap said under [sources] confidence. FORMAT.md has every field.
id = "{id}"
name = "{name}"
what = ""                       # what it senses or does, in a few words: "temperature, humidity"
category = "sensor"             # {cats}
maker = ""                      # "own" for a board of ours
version = "0.1.0"               # of this description: raised at every publish
# license = "UNLICENSED"        # needed to publish a module of your own registry: an SPDX expression
part = ""                       # the maker's product number
size = [0.0, 0.0]               # width x height, mm, the connector edge at the bottom
supply = [3.3, 5.0]             # lowest and highest supply, V
io = "supply"                   # logic level, V, or "supply" when it follows the supply
# i2c = ["0x44"]                # addresses it can take, the default first
verified = "no"                 # maker: pin order from the maker; module: checked on a module in hand; no
# verified_note = "checked on a module wired to a Pico W, 11 Dec 2026"
part3d = [                      # what stands on the board, enough to recognise it (x, y: centre, mm)
  # {{ ref = "U1", what = "", x = 0.0, y = 0.0, w = 2.0, h = 2.0, z = 0.8, colour = "#222222" }},
]

[board]
size = [0.0, 0.0]
thickness = 1.6
# colour = "#1d4f8a"
# holes = [ {{ x = 2.5, y = 2.5, d = 2.5 }} ]

[[connector]]
name = "J1"
type = "header"                 # header, grove, qwiic (also STEMMA QT), jst-ph, ...
pos = [0.0, 0.0]                # centre of pin 1, mm from the board's lower left corner, component side up
dir = "x"                       # from pin 1 to pin 2: x, -x, y, -y
pitch = 2.54
pins = [                        # kinds: supply, supply-out, ground, clock, data, tx, rx, in, out, io, select, special, nc
  {{ n = 1, name = "VIN", kind = "supply" }},
  {{ n = 2, name = "3V3", kind = "supply-out" }},   # a regulator's output brought out
  {{ n = 3, name = "GND", kind = "ground" }},
]

# [[other_connector]]           # drawn, never wired: a second Qwiic socket, an unfitted header

# [circuit]                     # the circuit on the board, as facts: parts and nets; a KiCad sheet is drawn from it
# parts = [ {{ ref = "U1", part = "", what = "", symbol = "LIB:NAME", footprint = "LIB:NAME", lcsc = "" }} ]
# nets = [ {{ net = "VIN", pins = ["J1.1", "U1.VDD"] }} ]
# A part KiCad has no symbol for: a .kicad_sym file in this folder, symbol = "FILE:NAME" (never a generic connector)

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


def registry():
    return os.environ.get("MODULECRAFT_REGISTRY", package.REGISTRY)


def cmd_get(mid, dest):
    if mid.startswith("@"):
        mid = package.fetch(mid, dest, registry())
        out = os.path.join(dest, "modules", mid)
        with open(os.path.join(out, "module.toml"), "rb") as f:
            m = tomllib.load(f)
        m["_dir"], m["_public"] = out, False
    else:
        m = load(mid)
        out = os.path.join(dest, "modules", mid)
        if os.path.exists(out):
            raise SystemExit(f"{out} is there already: the project's copy is its own, change it there")
        shutil.copytree(m["_dir"], out)
        print(f"copied     {mid} into {out}")
    s = summary(m)
    print(f"wiring     [part.x] module = \"{mid}\" in a wiring.toml beside {os.path.join(dest, 'modules')}")
    if s["sheet"]:
        nets = ",".join(f"{p}=NET" for p in s["sheet"]["ports"])
        print(f"board      pcbcraft schematic sheet BOARD.kicad_sch --add {out}/{mid}.kicad_sch --nets {nets}")
        print("           NET: the board's net for each port; which rail a supply port takes is the user's choice")
    return 0


def cmd_publish(mid, owner, out, dry):
    m = load(mid)
    err, _ = check(m, os.path.basename(m["_dir"]))
    if err:
        raise SystemExit(f"{mid} does not pass its check, nothing published:\n" + "\n".join(f"    error  {e}" for e in err))
    return package.publish(m, summary(m), registry(), owner, out, dry)


def cmd_wire(mid, cid, conn=None):
    """A first proposal of which controller pin each module pin goes to: supply at a level both take, ground, a bus
    the controller has on free pins, plain signals on free GPIOs. The person checks it against the module in hand."""
    m, c = load(mid), load(cid)
    cp = [q for _, q in pins(c)]
    used, rows, warn = set(), [], []
    def take(q):
        used.add(q["n"])
        return q
    def free(test):
        return next((q for q in sorted(cp, key=lambda q: q["n"]) if q["n"] not in used and test(q)), None)
    lo, hi = m.get("supply") or [0, 99]
    cio = c.get("io") if isinstance(c.get("io"), (int, float)) else 3.3
    mio = m.get("io")
    names = {q["name"].upper(): q for _, q in pins(m)}
    bus = {}                                   # i2c / uart: one unit of the controller for both lines
    def unit_pin(kind, role, want):
        for u in range(4):
            if kind in bus and bus[kind] != u:
                continue
            q = free(lambda q: f"{kind}{u}.{role}" in q.get("fn", []))
            if q and (want is None or free(lambda q: f"{kind}{u}.{want}" in q.get("fn", []))):
                bus[kind] = u
                return take(q), f"{kind}{u}.{role}"
        return None, ""
    conns = m.get("connector", [])
    use = next((x for x in conns if x.get("name") == conn), None) if conn else (conns[0] if conns else None)
    if conn and not use:
        raise SystemExit(f"{mid} has no connector {conn}: " + ", ".join(x.get("name", "") for x in conns))
    if (use or {}).get("type") == "sma":
        raise SystemExit(f"{mid}: {use.get('name')} is coaxial (SMA), for a cable and not for jumper wires" +
                         "".join(f"; try --connector {x['name']}" for x in conns if x.get("type") != "sma"))
    for q in (use or {}).get("pins", []):
        k, n = q.get("kind", ""), q["name"].upper()
        to, fn, note = None, "", ""
        if k == "ground":
            to = next((x for x in cp if x.get("kind") == "ground" and x["name"].upper() == "GND"), None)
        elif k == "supply":
            outs = [x for x in cp if x.get("kind") == "supply-out" and lo <= x.get("volts", 0) <= hi]
            want = cio if mio == "supply" else (mio if isinstance(mio, (int, float)) else cio)
            outs.sort(key=lambda x: (abs(x.get("volts", 0) - want), x["n"]))
            to = outs[0] if outs else None
            if not to:
                warn.append(f"{q['name']}: the controller gives no supply in {lo:g}-{hi:g} V")
        elif k in ("supply-out", "nc"):
            note = "leave open"
        elif k == "select":
            note = "tie to GND or the supply: it chooses an address or a channel"
        elif m.get("i2c") and n in ("SDA", "SCL"):
            to, fn = unit_pin("i2c", n.lower(), "scl" if n == "SDA" else "sda")
        elif n in ("TX", "TXD", "RX", "RXD"):
            role = "rx" if n.startswith("TX") else "tx"         # the module's TX goes to the controller's RX
            to, fn = unit_pin("uart", role, "tx" if role == "rx" else "rx")
        else:
            to = free(lambda x: "gpio" in x.get("fn", []))
            if to:
                take(to)
                fn = "gpio" if not ({"BCLK", "LRCL", "WS", "DOUT", "DATA"} & {n}) else "gpio (I2S by PIO)"
        rows.append((q, to, fn, note))
    if isinstance(mio, (int, float)) and abs(mio - cio) > 0.4:
        warn.append(f"logic levels differ: module {mio:g} V, controller {cio:g} V")
    print(f"{m['name']} → {c['name']}, by its connector {use.get('name')} ({use.get('type', 'header')})")
    others = [x for x in conns if x is not use]
    print(f"  {'module pin':16s} {'controller pin':18s} as")
    for q, to, fn, note in rows:
        right = f"{to['n']:>3} {to['name']}" if to else ("    -" if note else "    ?  nothing free")
        print(f"  {q.get('n', ''):>3} {q['name']:12s} {right:18s} {fn or note}")
    for w in warn:
        print(f"  warning {w}")
    for x in others:
        print(f"  or     by {x.get('name')} ({x.get('type', 'header')}) instead: --connector \"{x.get('name')}\"; one or the other, not both")
    if m.get("verified") == "no":
        print("  warning pin order not checked against the maker or a module in hand: read the names printed on it first")
    print("  a first proposal: move a line to another free pin that can do the same, as the build needs")
    return 0


# ---------------------------------------------------------------------------------------------------- outdated
def _list_at(text, i):
    """The list that opens at text[i], to its closing parenthesis; strings may hold parentheses."""
    depth, j, n = 0, i, len(text)
    while j < n:
        c = text[j]
        if c == '"':
            j += 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return text[i:j + 1]
        j += 1
    return text[i:]


def sheet_boxes(top):
    """Every sheet box under the schematic TOP, through its sheets: (file, the box's properties)."""
    out, seen, todo = [], set(), [os.path.abspath(top)]
    while todo:
        f = todo.pop(0)
        if f in seen or not os.path.exists(f):
            continue
        seen.add(f)
        with open(f, encoding="utf-8") as fh:
            text = fh.read()
        for m in re.finditer(r"\(sheet\s", text):
            props = dict(re.findall(r'\(property\s+"((?:[^"\\]|\\.)*)"\s+"((?:[^"\\]|\\.)*)"', _list_at(text, m.start())))
            out.append((f, props))
            if props.get("Sheetfile"):
                todo.append(os.path.normpath(os.path.join(os.path.dirname(f), props["Sheetfile"])))
    return out


def top_schematic(board):
    """The top schematic of a KiCad project: the file itself, or in a folder the one named as its .kicad_pro."""
    if os.path.isfile(board):
        return board
    pros = sorted(x for x in os.listdir(board) if x.endswith(".kicad_pro")) if os.path.isdir(board) else []
    tops = [os.path.join(board, x[:-len(".kicad_pro")] + ".kicad_sch") for x in pros]
    tops = [t for t in tops if os.path.exists(t)]
    if len(tops) != 1:
        raise SystemExit(f"{board}: " + ("no KiCad project with a schematic here" if not tops else
                                         "several KiCad projects here: name the top .kicad_sch of one"))
    return tops[0]


def source_of(text):
    """What a box's Source says: (path of the sheet in its repository, commit or None, changed beside the commit)."""
    changed = text.endswith(" (modified)")
    text = text[:-len(" (modified)")] if changed else text
    m = re.search(r"@([0-9a-f]{7,40})$", text)
    commit, text = (m.group(1), text[:m.start()]) if m else (None, text)
    first, _, rest = text.partition(" ")
    path = rest if rest and ("://" in first or first.startswith("git@")) else text
    return path.strip(), commit, changed


def outdated(board):
    """The board's sheets that name a source, each held against the module it came from as the registries have it now."""
    top = top_schematic(board)
    rows = []
    for f, props in sheet_boxes(top):
        if not props.get("Source"):
            continue
        path, commit, changed = source_of(props["Source"])
        mid, sid = os.path.basename(os.path.dirname(path)), os.path.basename(path)[:-len(".kicad_sch")]
        row = {"module": mid, "sheet": props.get("Sheetname", ""), "in": os.path.relpath(f, os.path.dirname(top)),
               "file": props.get("Sheetfile", ""), "taken": props.get("Source_version", ""), "commit": commit,
               "changed_when_taken": changed, "now": None, "state": "unknown", "log": []}
        rows.append(row)
        if not path.endswith(".kicad_sch") or not find(mid):
            continue
        m = load(mid)
        sch = os.path.join(m["_dir"], sid + ".kicad_sch")
        if not os.path.exists(sch):
            continue
        st = sheet(m) or {}
        row["now"] = st.get("version") or m.get("version", "")
        with open(sch, "rb") as fh:
            same = hashlib.sha256(fh.read()).hexdigest() == props.get("Source_sha256", "")
        row["state"] = "same" if same or (not props.get("Source_sha256") and row["now"] == row["taken"]) else "moved on"
        row["notes"] = os.path.join(m["_dir"], "NOTES.md") if os.path.exists(os.path.join(m["_dir"], "NOTES.md")) else None
        if commit and m["_public"]:      # also for a sheet that is the same: its notes may say something new
            g = subprocess.run(["git", "-C", ROOT, "log", "--date=short", "--format=%h %ad %s", f"{commit}..HEAD", "--",
                                os.path.relpath(m["_dir"], ROOT)], capture_output=True, text=True)
            row["log"] = g.stdout.splitlines() if g.returncode == 0 else []
    return rows


def cmd_outdated(board, as_json):
    rows = outdated(board)
    if as_json:
        print(json.dumps(rows, indent=1))
        return 1 if any(r["state"] == "moved on" for r in rows) else 0
    if not rows:
        print("no sheet of this board names where it came from (pcbcraft schematic sheet --add writes that on the box)")
        return 0
    for r in rows:
        where = f"{r['in']}: {r['sheet']}"
        if r["state"] == "unknown":
            print(f"{r['module']:24s} unknown   taken at {r['taken'] or '?'}; no such module in " + ", ".join(dirs()) + f"   {where}")
            continue
        ver = r["taken"] if r["now"] == r["taken"] else f"{r['taken'] or '?'} -> {r['now']}"
        print(f"{r['module']:24s} {r['state']:9s} {ver:16s} {where}")
        if r["state"] != "moved on" and not r["log"]:
            continue
        if r["state"] != "moved on":
            print(f"    the sheet is as it was; its notes or data have changed since {r['commit']}:")
        elif r["now"] == r["taken"]:
            print("    the sheet was drawn again under the same version")
        for line in r["log"][:8]:
            print(f"    {line}")
        if len(r["log"]) > 8:
            print(f"    ... and {len(r['log']) - 8} more")
        if r["state"] == "moved on" and r["commit"] and not r["log"]:
            print(f"    what changed since {r['commit']} is not in this clone's history")
        if r["state"] != "moved on":
            if r.get("notes"):
                print(f"    read      {r['notes']}")
            continue
        if r.get("notes"):
            print(f"    read      {r['notes']}")
        print(f"    take it   in the board's next revision: the new sheet with pcbcraft schematic sheet --add, in place of {r['file']}")
    g = subprocess.run(["git", "-C", ROOT, "log", "-1", "--date=short", "--format=%h of %ad"], capture_output=True, text=True)
    if g.returncode == 0 and g.stdout.strip():
        print(f"registry   {PUBLIC} at {g.stdout.strip()} (git pull brings the latest)")
    moved = sum(r["state"] == "moved on" for r in rows)
    print(f"{len(rows)} sheet(s) from modules, {moved} moved on" if moved else f"{len(rows)} sheet(s) from modules, all as the registry has them")
    return 1 if moved else 0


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
    if c == "publish" and rest:
        opt = lambda k, d=None: rest[rest.index(k) + 1] if k in rest[:-1] else d  # noqa: E731
        return cmd_publish(rest[0], opt("--owner", os.environ.get("MODULECRAFT_OWNER", package.OWNER)),
                           opt("--pack"), "--dry-run" in rest)
    if c == "wire" and len(rest) >= 2:
        conn = rest[rest.index("--connector") + 1] if "--connector" in rest[:-1] else None
        return cmd_wire(rest[0], rest[1], conn)
    if c == "sheet" and rest:
        return subprocess.call([sys.executable, os.path.join(ROOT, "tools", "sheets.py"), "module", *rest])
    if c == "outdated" and rest:
        return cmd_outdated(rest[0], "--json" in rest)
    if c == "site" and rest:
        return subprocess.call([sys.executable, os.path.join(ROOT, "site", "build.py"), *rest])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
