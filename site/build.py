#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""ModuleCraft's web site, made from the module registry: a catalogue to search, a page for each module with
everything needed to use it, and a page for making one's own with an AI. Plain static files; every module is also
Markdown and JSON for the reader's own AI.

    python3 site/build.py OUT [--ref BRANCH] [--head FILE] [--host HOST] [--registry URL | --no-registry]

--ref   the git ref links to the repository point at (default: the current branch)
--head  a file whose text goes into every page's <head> (a site's own statistics script)
--registry  the package registry the modules are published to (default https://git.hardcraft.ai): each module page
        says its package and version, and the showcase lists the modules others have published there

The 3D views come from craftcore (CRAFTCORE_PATH, default ../craftcore): its viewer, wiring3d.py and three.js
fetched by its viewer/vendor.sh.
"""
import argparse, datetime, html, io, json, os, re, shutil, subprocess, sys, tomllib, zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))
import modulecraft as mc  # noqa: E402

GITHUB = "https://github.com/hardcraft-ai/modulecraft"
OWNER = "hardcraft"                     # the registry's owner of the modules of this repository
RIBBON = ["#d33a2c", "#ef8a17", "#22262b", "#e8c21a", "#2f6fd0", "#2f9e57", "#f4f1ea", "#8a4fc0", "#8e9196", "#8a5a33"]
WIRE = {"red": 0, "orange": 1, "black": 2, "yellow": 3, "blue": 4, "green": 5, "white": 6, "purple": 7, "grey": 8, "brown": 9}
KIND_WIRE = {"supply": "red", "supply-out": "orange", "ground": "black", "clock": "yellow", "data": "blue", "out": "green",
             "in": "white", "io": "purple", "special": "grey", "select": "brown",
             "tx": "purple", "rx": "grey"}
KINDS = {"supply": "supply in", "ground": "ground", "clock": "clock", "data": "data", "in": "input", "out": "output",
         "select": "select", "io": "in/out", "special": "special", "supply-out": "supply out",
         "tx": "transmits", "rx": "receives", "nc": "not connected"}
CHECKED = {"maker": "from the maker's documentation", "module": "checked on a module in hand",
           "no": "not checked against a module yet"}
STATUS = {"drawn": "drawn from the module's circuit, not yet built on a board of ours",
          "built": "built on a board of ours", "tested": "on a board of ours that passed its tests"}
e = html.escape


def slug(x):
    return re.sub(r"[^a-z0-9]+", "-", x.lower()).strip("-")


def volts(s):
    return ("passive" if not any(s) else f"{s[0]:g}–{s[1]:g} V") if s else ""


def prose(md):
    """A module's NOTES.md as HTML: paragraphs, lists, bold, code and links are all it uses."""
    def line(x):
        x = e(x)
        x = re.sub(r"`([^`]+)`", r"<code>\1</code>", x)
        x = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", x)
        return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', x)
    out, kind, buf = [], None, []
    def flush():
        if buf:
            out.append(f"<{'li' if kind == 'li' else 'p'}>{line(' '.join(buf))}</{'li' if kind == 'li' else 'p'}>")
            buf.clear()
    for l in md.splitlines():
        if l.startswith("# "):
            continue
        new = "li" if l.startswith("- ") else None if not l.strip() else kind or "p"
        if l.startswith("- ") or not l.strip():
            flush()
        if new == "li" and kind != "li":
            out.append("<ul>")
        if kind == "li" and new != "li":
            out.append("</ul>")
        kind = new
        if l.strip():
            buf.append(l[2:] if l.startswith("- ") else l.strip())
    flush()
    return "".join(out) + ("</ul>" if kind == "li" else "")


class Site:
    def __init__(self, out, ref, head, host, registry=None):
        self.out, self.ref, self.head, self.host = out.resolve(), ref, head, host
        self.today = datetime.date.today().isoformat()
        self.cc = Path(os.environ.get("CRAFTCORE_PATH", REPO.parent / "craftcore"))
        self.viewer = self.cc / "wiring/viewer"
        self.has3d = (self.viewer / "wiring3d.js").exists()
        if self.has3d:
            sys.path.insert(0, str(self.cc / "wiring"))
        os.environ["MODULECRAFT_PATH"] = ""          # the public site shows the public registry only
        self.mods = [mc.load(i) for i in mc.all_ids()]
        self.by_id = {m["id"]: m for m in self.mods}
        self.sums = {m["id"]: mc.summary(m) for m in self.mods}
        self.pages, self.mdfiles = [], []
        with open(Path(__file__).parent / "showcase.toml", "rb") as f:
            self.projects = tomllib.load(f).get("project", [])
        # The package registry: our modules' published versions, and the modules others publish there.
        self.registry, self.reg = registry, []
        if registry:
            try:
                import registry as rg
                self.reg = rg.modules(registry)
            except Exception as x:          # the site is still made from the repository; the registry parts wait
                print(f"registry {registry}: {x}; built without it", file=sys.stderr)
        self.pkg = {r["id"]: r for r in self.reg if r["owner"] == OWNER}
        self.community = sorted((r for r in self.reg if r["owner"] != OWNER), key=lambda r: r["published"], reverse=True)
        self.used = {}
        for p in self.projects:
            for i in p.get("modules", []):
                self.used.setdefault(i, []).append(p["name"])

    # ----- the frame of every page -----
    def frame(self, url, title, body, desc=None):
        nav = [("/", "Modules"), ("/showcase/", "Showcase"), ("/use/", "Use one"), ("/make/", "Make one"), ("/ai/", "For your AI")]
        navh = "".join(f'<a href="{u}"{" aria-current=page" if u == url else ""}>{t}</a>' for u, t in nav)
        navh += f'<a href="{GITHUB}">GitHub</a>'
        ribbon = "".join(f'<i style="background:{x}"></i>' for x in RIBBON)
        d = e(desc or "Small boards described once, for every project: pins, circuit, KiCad sheet and 3D shape, "
                      "ready for your AI to use or to make new ones.")
        full = "ModuleCraft · Hardcraft" if url == "/" else f"{title} · ModuleCraft"
        page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full)}</title>
<meta name="description" content="{d}">
<meta name="color-scheme" content="light dark">
<meta property="og:title" content="{e(full)}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="https://{self.host}{url}">
<link rel="canonical" href="https://{self.host}{url}">
<link rel="alternate" type="text/plain" title="For AI assistants" href="/llms.txt">
<link rel="alternate" type="application/json" title="Every module" href="/modules.json">
<link rel="icon" href="/favicon.svg">
<link rel="stylesheet" href="/site.css">
{self.head3d() if "data-scene=" in body else ""}{self.head}</head>
<body>
<div class="nauha" aria-hidden="true">{ribbon}</div>
<header class="yla"><span class="ylavasen"><a class="emo" href="https://hardcraft.ai" title="Hardcraft: all the Crafts" aria-label="Hardcraft home" data-umami-event="nav-hardcraft"><svg viewBox="0 0 32 32" width="30" height="30" aria-hidden="true"><rect width="32" height="32" rx="7" fill="#111"/><circle cx="16" cy="16" r="5" fill="#37c47a"/></svg><span>Hardcraft</span></a><span class="erotin" aria-hidden="true">/</span><a class="merkki" href="/">ModuleCraft</a></span>
<nav>{navh}</nav></header>
<main>
{body}
</main>
<footer>
<p>Part of <a href="https://hardcraft.ai">Hardcraft</a>: open hardware, designed with AI. Source:
<a href="{GITHUB}">github.com/hardcraft-ai/modulecraft</a>. Tools Apache-2.0, module descriptions and drawings CC BY 4.0,
circuits CERN-OHL-S-2.0. Facts are from the makers' documents, in our own words, each with its source. Product names
belong to their makers. Made from the repository on {self.today}.</p>
</footer>
<script src="/site.js" defer></script>
</body>
</html>
"""
        dst = self.out / url.lstrip("/") / "index.html"
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(page)
        self.pages.append((url, title))

    def head3d(self):
        return ('<link rel="stylesheet" href="/3d/wiring3d.css">\n<script type="importmap">{"imports": {'
                '"three": "/3d/vendor/three.module.min.js", '
                '"three/addons/controls/OrbitControls.js": "/3d/vendor/OrbitControls.js"}}</script>\n'
                '<script type="module">import { mount } from "/3d/wiring3d.js";\n'
                'for (const el of document.querySelectorAll("[data-scene]")) mount(el, el.dataset.scene, { labels: false, legend: false });\n'
                '</script>\n')

    # ----- a module seen from above, drawn from its numbers: the card picture -----
    def top_view(self, m):
        import wiring3d
        b = wiring3d._board(m)
        w, h = b["size"]
        pad = 3
        W, H = w + 2 * pad, h + 2 * pad
        y = lambda v: H - pad - v                     # board y runs up, SVG y runs down
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.2f} {H:.2f}" role="img" aria-label="{e(m["name"])} seen from above">',
               f'<rect x="{pad}" y="{pad}" width="{w:.2f}" height="{h:.2f}" rx="{min(w, h) * .06:.2f}" fill="{b["colour"]}"/>']
        for hole in b["holes"]:
            out.append(f'<circle cx="{hole["x"] + pad:.2f}" cy="{y(hole["y"]):.2f}" r="{hole.get("d", 2.2) / 2:.2f}" fill="#15100c" stroke="#d8b463" stroke-width=".5"/>')
        for p in m.get("part3d", []):
            pw, ph = p.get("w", 2), p.get("h", 2)
            out.append(f'<rect x="{p["x"] - pw / 2 + pad:.2f}" y="{y(p["y"] + ph / 2):.2f}" width="{pw:.2f}" height="{ph:.2f}" rx=".3" fill="{p.get("colour", "#222")}"/>')
        kinds = {}
        for c in m.get("connector", []) + m.get("other_connector", []):
            for i, q in enumerate(c["pins"]):
                if isinstance(q, dict):
                    kinds[(c.get("name"), q.get("n", i + 1))] = q.get("wire") or KIND_WIRE.get(q.get("kind", ""), "grey")
        for c in wiring3d._connectors(m, b):
            r = min(c["pitch"] * .36, .9)
            for q in c["pins"]:
                col = RIBBON[WIRE[kinds.get((c["name"], q["n"]), "grey")]]
                op = ' opacity=".45"' if c["unused"] else ""
                out.append(f'<rect x="{q["x"] + pad - r:.2f}" y="{y(q["y"]) - r:.2f}" width="{2 * r:.2f}" height="{2 * r:.2f}" rx=".25" fill="{col}" stroke="#d8b463" stroke-width=".35"{op}/>')
        out.append("</svg>")
        return "".join(out)

    def zip_of(self, m):
        """The module's folder as it is, with the folders in it: its own footprints (ID.pretty) go with the sheet that names them."""
        buf, d = io.BytesIO(), Path(m["_dir"])
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(d.rglob("*")):
                rel = f.relative_to(d)
                if f.is_file() and not f.is_symlink() and not any(x.startswith(".") or x == "__pycache__" for x in rel.parts):
                    z.write(f, f"{m['id']}/{rel.as_posix()}")
        (self.out / "get").mkdir(exist_ok=True)
        (self.out / "get" / f"{m['id']}.zip").write_bytes(buf.getvalue())

    def use_prompt(self, mid):
        if mc.coaxial(self.by_id[mid]):
            return (f"Read https://{self.host}/md/{mid}.md and https://{self.host}/use/. I want to use this module in <my project: "
                    f"what I measure, or which board>. Tell me what to connect to which connector and what the levels are at "
                    f"each, or put its sheet on my board. Say which of its numbers are calculated and which are measured.")
        return (f"Read https://{self.host}/md/{mid}.md and https://{self.host}/use/. I want to use this module in "
                f"<my project: what it is, which controller or board>. Wire it with me (or put its sheet on my board), "
                f"say which pins of my controller to use, and write the code that reads it. Before I plug it in, ask me "
                f"to read the pin names printed on the module in my hand and compare them with the page.")

    # ----- one module -----
    def search_texts(self, m, sheet):
        """(title, description) of a module's page for search engines: the maker, the name and what it is."""
        maker, name, what = m.get("maker", ""), m["name"], m.get("what", "")
        full = name if maker in ("", "own", "unbranded") or maker.lower() in name.lower() else f"{maker} {name}"
        title = name
        if full != name:
            title = next((t for t in ([f"{full} pinout and KiCad sheet"] if sheet else []) + [f"{full} pinout"]
                          if len(t) <= 51), full)      # " · ModuleCraft" follows: 65 in all
        kind = m.get("category", "")
        if kind not in ("sensor", "controller") or kind in f"{name} {what}".lower():
            kind = ""
        has = "Pins, circuit, KiCad sheet and 3D shape." if sheet else "Pins in order, supply, size and 3D shape."
        return title, f"{full} {kind}".rstrip() + f": {what}. {has}"

    def module_page(self, m):
        import wiring3d
        mid, s = m["id"], self.sums[m["id"]]
        out = self.out / "modules" / mid
        out.mkdir(parents=True, exist_ok=True)
        (out / "module.scene.json").write_text(json.dumps(wiring3d.module_scene(m), indent=1))
        (out / "top.svg").write_text(self.top_view(m))
        shutil.copy(m["_file"], out / "module.toml")
        # the same data as JSON, for pages that wire modules in the browser (the craftcore IDE)
        (out / "module.json").write_text(json.dumps({k: v for k, v in m.items() if not k.startswith("_")}, indent=1))
        self.zip_of(m)
        md = [f"# {m['name']}", "", f"{m.get('what', '')}. Maker: {m.get('maker', '')} {m.get('part', '')}".rstrip(), "",
              f"Module id: `{mid}`. Folder: {GITHUB}/tree/{self.ref}/modules/{mid} (module.toml"
              + (f", {mid}.kicad_sch, sheet.toml" if s["sheet"] else "") + f"). Zip: https://{self.host}/get/{mid}.zip", ""]
        rows = [("Maker", f"{m.get('maker', '')} {m.get('part', '')}".strip()), ("What", m.get("what", "")),
                ("Kind", mc.CATEGORIES.get(s["category"], s["category"]).rstrip("s") if s["category"] != "other" else ""),
                ("Speaks", ", ".join(s["buses"])), ("Supply", volts(m.get("supply"))),
                ("Logic", f"{m['io']} V" if isinstance(m.get("io"), (int, float)) else "same as the supply" if m.get("io") else ""),
                ("Current", f"{m['supply_ma']} mA" if m.get("supply_ma") else ""), ("I²C", ", ".join(m.get("i2c", []))),
                ("Plugs", ", ".join(x.replace("-", " ").upper() if x != "grove" else "Grove" for x in s["plugs"])),
                ("Size", " × ".join(f"{v:g}" for v in s["size"]) + " mm" if s["size"] else ""),
                ("State", "" if s["built"] else "a design: no board of it has been made yet"),
                ("Pin order", "" if not s["built"] else CHECKED.get(m.get("verified", "no"), m.get("verified", "")) + (f": {m['verified_note']}" if m.get("verified_note") else ""))]
        facts = "".join(f"<tr><th>{k}</th><td>{e(str(v))}</td></tr>" for k, v in rows if v)
        md += [f"- {k}: {v}" for k, v in rows if v] + [""]
        pins = ""
        for c in m.get("connector", []) + m.get("other_connector", []):
            trs = ""
            md += [f"## Connector {c.get('name', '')} ({c.get('type', 'header')})", "", "| Pin | Name | Kind |", "|---|---|---|"]
            for i, q in enumerate(c["pins"]):
                q = q if isinstance(q, dict) else {"n": i + 1, "name": q}
                wcol = q.get("wire") or KIND_WIRE.get(q.get("kind", ""))
                wire = f'<span class="lanka" style="--c:{RIBBON[WIRE[wcol]]}"></span>' if wcol in WIRE else ""
                fn = ", ".join(q.get("fn", [])[:4])
                trs += (f'<tr><td class="mono">{q["n"]}</td><td class="mono">{wire}<b>{e(q["name"])}</b></td>'
                        f'<td>{KINDS.get(q.get("kind", ""), q.get("kind", ""))}</td><td class="mono pieni">{e(fn)}</td></tr>')
                md.append(f"| {q['n']} | {q['name']} | {q.get('kind', '')} |")
            md.append("")
            other = c in m.get("other_connector", [])
            pins += (f'<h3>{e(c.get("name", ""))} · {e(c.get("type", "header"))}{" · a second way in" if other else ""}</h3>'
                     f'<div class="taulu"><table><thead><tr><th>Pin</th><th>Name</th><th>Kind</th><th></th></tr></thead>'
                     f'<tbody>{trs}</tbody></table></div>')
        circ = m.get("circuit", {})
        circuit = ""
        if circ:
            def lcsc(x):
                return f'<a href="https://www.lcsc.com/search?q={e(x["lcsc"])}">{e(x["lcsc"])}</a>' if x.get("lcsc") else ""
            parts = "".join(f'<tr><td class="mono">{e(x.get("ref", ""))}</td><td>{e(x.get("part", "") or x.get("value", ""))}</td>'
                            f'<td>{e(x.get("what", ""))}</td><td class="mono">{lcsc(x)}</td></tr>' for x in circ.get("parts", []))
            nets = "".join(f'<tr><td class="mono"><b>{e(n["net"])}</b></td><td class="mono">{e(" ".join(n.get("pins", [])))}</td></tr>'
                           for n in circ.get("nets", []) if isinstance(n, dict))
            notes = "".join(f"<li>{e(x)}</li>" for x in circ.get("notes", []))
            conf = m.get("sources", {}).get("confidence", {})
            circuit = (f'<h2 id="circuit">Circuit</h2><p class="huom">As facts, in our own words: '
                       f'{e(conf.get("circuit", "") or conf.get("pinout", ""))}.</p>'
                       f'<div class="taulu"><table><thead><tr><th>Ref</th><th>Part / value</th><th>What</th><th>LCSC</th></tr></thead><tbody>{parts}</tbody></table></div>'
                       + (f'<div class="taulu"><table><thead><tr><th>Net</th><th>Pins</th></tr></thead><tbody>{nets}</tbody></table></div>' if nets else "")
                       + (f"<ul>{notes}</ul>" if notes else ""))
            md += ["## Circuit", "", "| Ref | Part / value | What | LCSC |", "|---|---|---|---|"]
            md += [f"| {x.get('ref', '')} | {x.get('part', '') or x.get('value', '')} | {x.get('what', '')} | {x.get('lcsc', '')} |" for x in circ.get("parts", [])]
            md += ["", "| Net | Pins |", "|---|---|"]
            md += [f"| {n['net']} | {' '.join(n.get('pins', []))} |" for n in circ.get("nets", []) if isinstance(n, dict)]
            md += [""] + [f"- {x}" for x in circ.get("notes", [])] + [""]
        notes_html, nf = "", Path(m["_dir"]) / "NOTES.md"
        if nf.exists():
            text = nf.read_text()
            for name in re.findall(r"\]\(([a-z0-9_]+\.c)\)", text):
                shutil.copy(Path(m["_dir"]) / name, out / name)
            text = text.replace("](../", "](/modules/")
            notes_html = f'<h2 id="notes">Notes: how to use it, what goes wrong</h2>{prose(text)}'
            web = re.sub(r"\]\(([a-z0-9_]+\.c)\)", rf"](https://{self.host}/modules/{mid}/\1)", text)
            md += ["## Notes: how to use it, what goes wrong", ""] + web.splitlines()[1:] + [""]
        sheet, st = "", mc.sheet(m)
        board_use = ""
        if st:
            shutil.copy(Path(m["_dir"]) / f"{mid}.svg", out / f"{mid}.svg")
            shutil.copy(Path(m["_dir"]) / f"{mid}.kicad_sch", out / f"{mid}.kicad_sch")
            ports = ", ".join(f'<code>{e(x["name"])}</code>' for x in st.get("ports", []))
            miss = "".join(f"<li>{e(x)}</li>" for x in st.get("missing", []))
            sheet = (f'<h2 id="sheet">KiCad sheet</h2>'
                     f'<p>The circuit as a KiCad 10 sheet, to drop into a board as a hierarchical sheet. Ports: {ports}; ground is '
                     f'<code>GND</code>. Version {e(st.get("version", ""))}, {e(STATUS.get(st.get("status"), st.get("status", "")))}.'
                     + (f' {e(st["note"])}' if st.get("note") else "") + '</p>'
                     f'<figure class="arkki"><a href="/modules/{mid}/{mid}.svg"><img src="/modules/{mid}/{mid}.svg" alt="KiCad sheet of {e(m["name"])}" loading="lazy"></a></figure>'
                     + (f'<p class="huom">Still missing:</p><ul>{miss}</ul>' if miss else ""))
            nets = ",".join(f'{x["name"]}=NET' for x in st.get("ports", []))
            board_use = (f'<div class="tapa"><h3>On a board of your own</h3><p>Download the sheet and take it in with PCBCraft: it '
                         f'is copied beside your schematic, gets a box with a pin for each port, and remembers where it came from.</p>'
                         f'<p class="pienet"><a href="/modules/{mid}/{mid}.kicad_sch" download data-umami-event="sheet-download">{mid}.kicad_sch</a></p>'
                         f'<pre class="koodi"><button class="kopioi" type="button">Copy</button><code>pcbcraft schematic sheet BOARD.kicad_sch --add {mid}.kicad_sch \\\n    --nets {nets}</code></pre></div>')
            md += ["## KiCad sheet", "", f"https://{self.host}/modules/{mid}/{mid}.kicad_sch (version {st.get('version', '')}, "
                   f"{st.get('status', '')}). Ports: " + ", ".join(x["name"] for x in st.get("ports", [])) + ". Ground: GND.", "",
                   f"Take it into a board: `pcbcraft schematic sheet BOARD.kicad_sch --add {mid}.kicad_sch --nets PORT=NET,...`", ""]
            md += [f"- missing: {x}" for x in st.get("missing", [])] + [""]
        srcs = m.get("sources", {})
        links = "".join(f'<li><a href="{e(u)}">{e(u.split("://", 1)[-1])}</a></li>' for u in srcs.get("urls", []))
        conf = "".join(f"<li>{e(k)}: {e(v)}</li>" for k, v in srcs.get("confidence", {}).items())
        md += ["## Sources", ""] + [f"- {u}" for u in srcs.get("urls", [])] + [""]
        prompt = self.use_prompt(mid)
        wiring_use = (f'<div class="tapa"><h3>On jumper wires</h3><p>Copy the module into your project; a '
                      f'<a href="https://github.com/hardcraft-ai/craftcore/tree/main/wiring">Hardcraft wiring</a> file names it, '
                      f'and the drawing, the checks and the firmware\'s pin list come from it.</p>'
                      f'<pre class="koodi"><button class="kopioi" type="button">Copy</button><code>modulecraft get {mid}\n\n'
                      f'# wiring.toml\n[part.{mid.split("-", 1)[-1].replace("-", "_")}]\nmodule = "{mid}"</code></pre>'
                      f'<p class="pienet"><a href="/get/{mid}.zip" download data-umami-event="zip-download">{mid}.zip</a> · '
                      f'<a href="/modules/{mid}/module.toml">module.toml</a></p></div>')
        if mc.coaxial(m):
            wiring_use = (f'<div class="tapa"><h3>On the bench</h3><p>Coaxial cables go to its SMA connectors. The numbers, the '
                          f'circuit and the notes, to keep with your measurements:</p>'
                          f'<pre class="koodi"><button class="kopioi" type="button">Copy</button><code>modulecraft get {mid}\n</code></pre>'
                          f'<p class="pienet"><a href="/get/{mid}.zip" download data-umami-event="zip-download">{mid}.zip</a> · '
                          f'<a href="/modules/{mid}/module.toml">module.toml</a></p></div>')
        pk = self.pkg.get(mid)
        if pk:
            npmrc = f"@{OWNER}:registry={self.registry.rstrip('/')}/api/packages/{OWNER}/npm/"
            wiring_use = wiring_use.replace(f"modulecraft get {mid}\n", f"modulecraft get @{OWNER}/{mid}\n", 1)
            wiring_use += (f'<div class="tapa"><h3>As a package</h3><p>Version <b>{e(pk["version"])}</b>, published '
                           f'{e(pk["published"])} to the <a href="{e(pk["url"])}">package registry</a>. With npm, or any tool that '
                           f'speaks it:</p><pre class="koodi"><button class="kopioi" type="button">Copy</button><code>'
                           f'echo "{e(npmrc)}" &gt;&gt; .npmrc\nnpm install @{OWNER}/{mid}</code></pre>'
                           f'<p class="pienet">{e(pk["license"])} · versions {e(", ".join(pk["versions"]))}</p></div>')
            md[4:4] = [f"Package: `@{OWNER}/{mid}` {pk['version']} ({pk['published']}), {pk['url']}. "
                       f"`modulecraft get @{OWNER}/{mid}`, or npm with `{npmrc}` in .npmrc.", ""]
        if mid in self.used:
            md += ["Used in: " + ", ".join(self.used[mid]), ""]
        used = (f'<p class="lahde">Used in {", ".join(f"<a href=/showcase/#{slug(n)}>{e(n)}</a>" for n in self.used[mid])}</p>'
                if mid in self.used else "")
        mark = ('<span class="merkinta varo">design, not built yet</span>' if not s["built"] else
                '<span class="merkinta varo">pin order not checked yet</span>' if m.get("verified") == "no" else "")
        body = f"""<div class="dokotsikko"><div class="nro">MODULE · {e(mc.CATEGORIES.get(s['category'], '').upper())}</div><h1>{e(m['name'])}</h1>
<p class="lahde">{e(m.get('what', ''))} · <span class="mono">{mid}</span> · <a href="{GITHUB}/tree/{self.ref}/modules/{mid}">its folder</a> ·
<a href="/md/{mid}.md">Markdown, for your AI</a></p>{used}{mark}</div>
<div class="moduuli">
{self.view3d(f"/modules/{mid}/module.scene.json", f'<img class="ylakuva" src="/modules/{mid}/top.svg" alt="">')}
<div><div class="taulu"><table><tbody>{facts}</tbody></table></div>
<p class="huom">The 3D shape is drawn from the module's numbers ({e(srcs.get("confidence", {}).get("dimensions", "an outline and a header row"))}).
Photos here are our own, taken when the module is on the bench.</p></div>
</div>
<section id="use"><div class="nro">USE IT</div><h2>{["Two", "Three", "Four"][bool(pk) + bool(board_use)]} ways in.</h2>
<div class="tavat">
<div class="tapa"><h3>With your AI</h3><p>Paste this to your assistant. It reads this module, wires it with you and writes the code.</p>
<pre class="koodi kehote"><button class="kopioi" type="button" data-umami-event="use-prompt-copy">Copy</button><code>{e(prompt)}</code></pre></div>
{wiring_use}
{board_use}
</div></section>
<article class="proosa">
{notes_html}
<h2 id="pins">Pins</h2>{pins}
{circuit}
{sheet}
<h2 id="sources">Sources</h2><ul>{links}</ul>{f"<p class='huom'>How sure:</p><ul>{conf}</ul>" if conf else ""}
</article>"""
        title, desc = self.search_texts(m, s["sheet"])
        self.frame(f"/modules/{mid}/", title, body, desc=desc)
        (self.out / "md").mkdir(exist_ok=True)
        (self.out / "md" / f"{mid}.md").write_text("\n".join(md) + "\n")
        self.mdfiles.append((f"/md/{mid}.md", f"{m['name']} ({mid})"))

    def view3d(self, scene, fallback):
        if not self.has3d:
            return fallback
        return (f'<div class="w3d-paikka" style="height:420px" data-scene="{scene}" role="img" '
                f'aria-label="3D view: drag to turn, scroll or pinch to zoom"></div><noscript>{fallback}</noscript>')

    # ----- the catalogue -----
    def home(self):
        cards = ""
        for m in sorted(self.mods, key=lambda m: (m.get("category") != "sensor", m.get("category", ""), m["name"].lower())):
            s = self.sums[m["id"]]
            tags = s["buses"] + [x.replace("-", " ").upper() if x != "grove" else "Grove" for x in s["plugs"]]
            if s["sheet"]:
                tags.append("KiCad sheet")
            if s["own"]:
                tags.append("ours")
            data = {"cat": s["category"], "bus": " ".join(s["buses"]), "plug": " ".join(s["plugs"]),
                    "lo": s["supply"][0] if any(s["supply"] or []) else "", "hi": s["supply"][1] if any(s["supply"] or []) else "",
                    "sheet": "1" if s["sheet"] else "", "own": "1" if s["own"] else "",
                    "q": " ".join([m["id"], m["name"], m.get("what", ""), m.get("maker", ""), m.get("part", "")]
                                  + [x["part"] or "" for x in s["parts"]] + s["i2c"]).lower()}
            attrs = " ".join(f'data-{k}="{e(str(v))}"' for k, v in data.items())
            mark = ('<span class="merkinta varo">design, not built yet</span>' if not s["built"] else
                    '<span class="merkinta varo">pins not checked</span>' if s["verified"] == "no" else "")
            cards += (f'<a class="mkortti" href="/modules/{m["id"]}/" {attrs}><span class="kuva">{self.top_view(m)}</span>'
                      f'<span class="teksti"><span class="kentta">{e(m.get("maker", ""))} {e(m.get("part", ""))}</span>'
                      f'<b>{e(m["name"])}</b><span class="mita">{e(m.get("what", ""))}</span>'
                      f'<span class="tagit">{"".join(f"<i>{e(t)}</i>" for t in tags)}<i>{e(volts(s["supply"]))}</i></span>{mark}</span></a>')
        cats = sorted({s["category"] for s in self.sums.values()}, key=list(mc.CATEGORIES).index)
        bus = sorted({b for s in self.sums.values() for b in s["buses"]})
        chip = lambda group, val, label: f'<button type="button" class="siru" data-f="{group}" data-v="{val}" aria-pressed="false">{e(label)}</button>'
        filters = ("".join(chip("cat", c, mc.CATEGORIES[c]) for c in cats) + '<span class="vali"></span>'
                   + "".join(chip("bus", b, b) for b in bus) + '<span class="vali"></span>'
                   + chip("v", "3.3", "runs on 3.3 V") + chip("v", "5", "runs on 5 V")
                   + chip("sheet", "1", "has a KiCad sheet") + chip("plug", "any", "plugs in, no soldering"))
        n = len(self.mods)
        byid = {m["id"]: m for m in self.mods}         # the table's boards in true scale: 1 mm = 1.1 % of its width
        pick = [byid[i] for i in ("raspberrypi-pico-w", "seeed-grove-sht40", "adafruit-bh1750", "hilink-ld2410c", "adafruit-ics43434") if i in byid]
        collage = "".join(f'<a href="/modules/{m["id"]}/" class="k{i}" style="width:{(self.sums[m["id"]]["size"][0] + 6) * 1.1:.1f}%" tabindex="-1">'
                          f'{self.top_view(m)}</a>' for i, m in enumerate(pick))
        body = f"""<section class="sankari"><div>
<p class="tila">{n} modules · open registry · grows with every project</p>
<h1>Small boards, described once. Used everywhere.</h1>
<p class="ingressi">Sensor breakouts, radios, drivers and controllers, each with its pins in order, its circuit as facts,
a KiCad sheet to drop into your own board and a 3D shape: where every number came from, and how sure it is. Take one
into your project in a minute, or have your AI make the one that is missing.</p>
<p class="linkit"><a class="nappi" href="#luettelo" data-umami-event="hero-browse">Browse</a>
<a class="nappi toinen" href="/make/" data-umami-event="hero-make">Make one with your AI</a>
<a class="toissijainen" href="{GITHUB}" data-umami-event="hero-github">GitHub →</a></p>
</div><div class="kollaasi" aria-hidden="true">{collage}</div></section>
<section id="luettelo" class="luettelo"><div class="haku">
<input type="search" id="hae" placeholder="Search: BME280, light, 0x44, Adafruit…" aria-label="Search modules" autocomplete="off">
<div class="sirut" role="group" aria-label="Filters">{filters}</div>
<p class="maara" aria-live="polite"><span id="nakyy">{n}</span> of {n}</p></div>
<div class="mkortit" id="kortit">{cards}</div>
<p class="tyhja" id="tyhja" hidden>No module like that yet. <a href="/make/">Make it with your AI →</a></p>
</section>
<section><div class="nro">01 / USE</div><h2>From the page to your bench.</h2>
<ol class="polku">
<li><h3>Ask your AI</h3><p>Each module page has a prompt: your assistant reads the module and wires it with you, pin by pin.</p></li>
<li><h3>On jumper wires</h3><p><code>modulecraft get ID</code> copies the module into your project; a wiring file draws and checks it.</p></li>
<li><h3>On a board</h3><p>The KiCad sheet goes into your schematic as a hierarchical sheet with one PCBCraft command.</p></li>
<li><h3>Buy the parts</h3><p>Every chip carries its LCSC number, for a board assembled at JLCPCB or your own catalogue.</p></li>
</ol><p class="huom"><a href="/use/">How to use a module →</a></p></section>
<section><div class="nro">02 / MAKE</div><h2>The one you need is not here? Your AI makes it.</h2>
<p class="ingressi">Give your assistant the maker's page. It reads the documents, writes the module in our format in its
own words with every source named, checks it, draws the sheet and the 3D shape, and asks you to compare the pin order
with the board in your hand. Keep it for yourself, or send it here for everyone.</p>
<p class="linkit"><a class="nappi" href="/make/" data-umami-event="home-make">Make a module</a></p></section>
<section><div class="nro">03 / SHOWCASE</div><h2>What we build with them.</h2>
<ol class="polku">{"".join(f'<li><h3><a href="/showcase/#{slug(p["name"])}">{e(p["name"])}</a></h3><p>{e(p["what"].split(". ")[0].rstrip("."))}.</p></li>' for p in self.projects[:4])}</ol>
<p class="huom"><a href="/showcase/" data-umami-event="home-showcase">The projects, the boards we support and the modules others share →</a></p></section>"""
        self.frame("/", "Modules", body)

    # ----- how to use -----
    def use_page(self):
        body = f"""<div class="dokotsikko"><div class="nro">USE ONE</div><h1>Take a module into your project.</h1>
<p class="ingressi">A module is a folder: <code>module.toml</code> with its pins, circuit and sources, and when it has
one, its KiCad sheet. What you take is a copy, yours to change.</p></div>
<article class="proosa">
<h2>Get the tool</h2>
<pre class="koodi"><button class="kopioi" type="button">Copy</button><code>git clone {GITHUB}
python3 modulecraft/tools/modulecraft.py list</code></pre>
<p>Python 3.11 or newer and nothing else. Your AI can do this for you; the commands are below so you know what it ran.</p>
<h2>Find one</h2>
<pre class="koodi"><button class="kopioi" type="button">Copy</button><code>modulecraft list
modulecraft show seeed-grove-sht40</code></pre>
<p>Or search <a href="/">the catalogue</a>. <code>/modules.json</code> lists them all for a program or an AI.</p>
<h2>On jumper wires</h2>
<pre class="koodi"><button class="kopioi" type="button">Copy</button><code>modulecraft wire seeed-grove-sht40 raspberrypi-pico-w
modulecraft get seeed-grove-sht40 my-build/</code></pre>
<p><code>wire</code> proposes which controller pin each module pin goes to: the supply at a level both take, ground, a
free I²C or UART unit, free GPIOs for the rest. Move a line where your build needs it, to a pin that can do the same.</p>
<p>The module lands in <code>my-build/modules/</code>, where <a href="https://github.com/hardcraft-ai/craftcore/tree/main/wiring">Hardcraft
wiring</a> finds it: name it in <code>wiring.toml</code> and the wiring drawing, its 3D view, the voltage and address checks and
the firmware's pin header are made from it.</p>
<h2>On a board</h2>
<pre class="koodi"><button class="kopioi" type="button">Copy</button><code>pcbcraft schematic sheet board.kicad_sch --add modules/seeed-grove-sht40/seeed-grove-sht40.kicad_sch \\
    --nets VIN=+3V3,SCL_HOST=I2C_SCL,SDA_HOST=I2C_SDA</code></pre>
<p>The sheet is copied beside your schematic, its references numbered on from yours, and the box remembers the source,
version and checksum so you can tell later whether the module moved on. Supplies are ports, ground is <code>GND</code>:
a sheet's <code>VCC</code> never joins your board's behind your back.</p>
<p>A sheet on a board is a copy: it stays as you took it while the module moves on. When you start a new revision
of the board, ask what has changed since:</p>
<pre class="koodi"><button class="kopioi" type="button">Copy</button><code>modulecraft outdated my-board/</code></pre>
<p>It lists the board's sheets that came from here, each as the registry has it now, moved on (with the changes
since) or with new notes only. Nothing is replaced by itself: you choose, sheet by sheet, what the new revision takes.</p>
<h2>Your own registry</h2>
<p>Modules of your own, or your company's, stay out of the public one: keep them in a registry of your own, laid out
as the public one is (<code>REGISTRY/&lt;id&gt;/module.toml</code>), and name it in <code>MODULECRAFT_PATH</code>. Every
command reads it before the public modules, so a module of yours with the same id wins; <code>new</code> writes into it
and <code>sheet</code> draws a module's sheet into its own folder there.</p>
<pre class="koodi"><button class="kopioi" type="button">Copy</button><code>export MODULECRAFT_PATH=~/work/modules
modulecraft new acme-thermo-probe</code></pre>
<h2>How far to trust a module</h2>
<ul>
<li><b>Pin order</b>: <i>maker</i> from the maker's documents, <i>module</i> checked on one in hand, <i>no</i> not checked: read the print on yours first.</li>
<li><b>Numbers</b> marked <code># est</code> in module.toml are estimates (a part's place on the board, an unnamed chip).</li>
<li><b>Sheets</b>: <i>drawn</i> from the circuit, <i>built</i> on a board of ours, <i>tested</i> on a board that passed its tests.</li>
</ul>
</article>"""
        self.frame("/use/", "Use one", body, desc="Take a module into your project: find it, wire it to your "
                   "controller on jumper wires, or put its KiCad sheet on your own board.")

    # ----- make one with an AI -----
    def make_page(self):
        cats = "".join(f'<option value="{k}">{v}</option>' for k, v in mc.CATEGORIES.items())
        body = f"""<div class="dokotsikko"><div class="nro">MAKE ONE</div><h1>Your AI makes the module that is missing.</h1>
<p class="ingressi">Fill in what you know; the prompt below writes itself. Paste it to your assistant (in a terminal,
an editor or a browser) and it does the rest with you.</p></div>
<div class="tee">
<form id="tee" class="lomake" autocomplete="off">
<label>The module's page <input name="url" type="url" placeholder="https://www.maker.com/product/1234" required></label>
<label>Maker and part <input name="part" placeholder="Adafruit 4681, or the chip on it: BH1750"></label>
<label>What kind <select name="cat">{cats}</select></label>
<label>Do you have one in hand?
<select name="hand"><option value="yes">Yes, on my bench</option><option value="no">Not yet</option></select></label>
<label>Where it goes
<select name="where"><option value="public">Public: a pull request to ModuleCraft</option><option value="own">My own registry only</option></select></label>
<label>Anything else <textarea name="more" rows="3" placeholder="It is the blue clone with a 3.3 V regulator; I use it with a Pico W."></textarea></label>
</form>
<div><pre class="koodi kehote" id="kehote"><button class="kopioi" type="button" data-umami-event="make-prompt-copy">Copy</button><code></code></pre>
<p class="huom">Nothing is sent anywhere from this page: the prompt is made in your browser.</p></div>
</div>
<section><div class="nro">WHAT YOUR AI DOES</div><h2>Seven steps, each one checked.</h2>
<ol class="polku">
<li><h3>Reads the maker's documents</h3><p>The product page, the datasheet of the chip, the board's own drawing when the maker publishes one.</p></li>
<li><h3>Writes module.toml</h3><p><code>modulecraft new ID</code>, then pins in order, supply, addresses, size, the circuit as parts and nets: facts in its own words.</p></li>
<li><h3>Names every source</h3><p>Each kind of number says where it came from and how sure it is; guesses are marked <code># est</code>.</p></li>
<li><h3>Checks it</h3><p><code>modulecraft check ID</code>: pin numbers, kinds, nets that reach real parts, sources there.</p></li>
<li><h3>Draws it</h3><p><code>modulecraft sheet ID</code> draws the KiCad sheet with PCBCraft; the site draws the 3D shape from the same numbers.</p></li>
<li><h3>Asks you</h3><p>Read the pin names printed on your module aloud: the order must match before it is marked checked.</p></li>
<li><h3>Keeps or shares it</h3><p>In your own registry, or as a pull request here, where it is checked again and joins the catalogue.</p></li>
</ol></section>
<section><div class="nro">THE RULES</div><h2>What makes a module trustworthy.</h2>
<ul class="saannot">
<li><b>Facts, not copies.</b> No maker's pictures, drawings, schematics or text are copied: numbers and pin names are facts, written in our words, with the source named.</li>
<li><b>One pin order.</b> The order on the board, as its maker prints it. A clone that differs is a module of its own.</li>
<li><b>Honest about doubt.</b> <code>verified = "no"</code> until someone has a module in hand or the maker says so.</li>
<li><b>Photos are our own.</b> Taken on the bench, or none.</li>
</ul>
<p class="huom">The format, field by field: <a href="{GITHUB}/blob/{self.ref}/FORMAT.md">FORMAT.md</a>. The skill your AI
can load for this work: <a href="{GITHUB}/blob/{self.ref}/skill/modulecraft/SKILL.md">skill/modulecraft</a>.</p>
</section>"""
        self.frame("/make/", "Make one", body, desc="Describe a module that is missing: fill in what you know "
                   "and give the prompt to your AI, which writes its pins, circuit and KiCad sheet with you.")

    # ----- what we build with them, what we support, what others publish -----
    def showcase_page(self):
        byid = {m["id"]: m for m in self.mods}
        projs = ""
        for p in self.projects:
            chips = "".join(f'<a class="siru" href="/modules/{i}/">{e(byid[i]["name"])}</a>' for i in p.get("modules", []) if i in byid)
            if p.get("sheets"):
                n = sum(1 for x in self.sums.values() if x["sheet"])
                chips += f'<span class="pienet">every module with a KiCad sheet ({n})</span>'
            links = "".join(f'<a href="{e(u)}" data-umami-event="showcase-{slug(p["name"])}-{k}">{t}</a> '
                            for k, u, t in (("open", p.get("url"), "Open it →"), ("source", p.get("repo"), "Source →")) if u)
            projs += (f'<div class="tapa" id="{slug(p["name"])}"><h3>{e(p["name"])}</h3><p>{e(p["what"])}</p>'
                      f'<div class="sirut">{chips}</div><p class="linkit">{links}</p></div>')
        def row(m):
            s, mid = self.sums[m["id"]], m["id"]
            pk = self.pkg.get(mid)
            badge = [f"@{OWNER}/{mid} {pk['version']}" if pk else "not published yet",
                     "pins checked on one in hand" if m.get("verified") == "module" else
                     "pins from the maker" if m.get("verified") == "maker" else "pins not checked"]
            if m.get("driver"):
                badge.append("driver")
            if s["sheet"]:
                badge.append(f"KiCad sheet, {s['sheet']['status']}")
            if mid in self.used:
                badge.append("in " + ", ".join(self.used[mid]))
            return (f'<tr><td><a href="/modules/{mid}/"><b>{e(m["name"])}</b></a><br><span class="pieni">{e(m.get("maker", ""))} '
                    f'{e(m.get("part", ""))}</span></td><td>{e(m.get("what", ""))}</td>'
                    f'<td><span class="tagit">{"".join(f"<i>{e(b)}</i>" for b in badge)}</span></td></tr>')
        kits = [m for m in self.mods if m.get("category") == "controller"]
        others = [m for m in self.mods if m.get("category") != "controller"]
        table = lambda ms: ('<div class="taulu"><table><thead><tr><th>Board</th><th>What</th><th>How far</th></tr></thead><tbody>'
                            + "".join(row(m) for m in sorted(ms, key=lambda m: m["name"].lower())) + "</tbody></table></div>")
        base = (self.registry or "").rstrip("/")
        comm = ""
        for r in self.community:
            mc_ = r["package"].get("modulecraft", {})
            url = r["url"] if base and r["url"].startswith(base + "/") else base
            tags = [*mc_.get("buses", []), r["license"]]
            comm += (f'<a class="mkortti" href="{e(url)}" rel="nofollow"><span class="teksti">'
                     f'<span class="kentta">@{e(r["owner"])} · {e(r["version"])} · {e(r["published"])}</span>'
                     f'<b>{e(str(mc_.get("name", r["id"])))}</b><span class="mita">{e(str(mc_.get("what", "")))}</span>'
                     f'<span class="tagit">{"".join(f"<i>{e(str(t))}</i>" for t in tags if t)}</span>'
                     f'<span class="pienet mono">modulecraft get @{e(r["owner"])}/{e(r["id"])}</span></span></a>')
        if comm:
            community = (f'<p class="ingressi">Published by their owners to the package registry, as they wrote them: not checked by us. '
                         f'Read a module\'s sources before you trust its pin order.</p><div class="mkortit">{comm}</div>')
        else:
            community = '<p class="ingressi">Nobody else has published a module yet. Be the first.</p>'
        reg = base or "https://git.hardcraft.ai"
        body = f"""<div class="dokotsikko"><div class="nro">SHOWCASE</div><h1>What we build with them.</h1>
<p class="ingressi">Our projects, the boards we support and the modules others share. Every project here is open:
take the parts it is made of from this registry.</p></div>
<section id="projects"><div class="nro">01 / PROJECTS</div><h2>Built from modules.</h2><div class="tavat">{projs}</div></section>
<section id="supported"><div class="nro">02 / SUPPORTED</div><h2>Boards we support.</h2>
<p class="ingressi">These are kept in this repository and published under <b>@{OWNER}</b>: each passes the format's check
and names where every number came from. What it says beside each one is how far it goes: whether the pin order was
checked on a board in hand, whether there is a driver and a KiCad sheet, and which of our projects use it.</p>
<h3>Development kits and controllers</h3>{table(kits)}
<h3>Modules</h3>{table(others)}</section>
<section id="community"><div class="nro">03 / COMMUNITY</div><h2>Shared by others.</h2>{community}
<p>Publish yours: make an account on <a href="{e(reg)}">{e(reg.split("://", 1)[-1])}</a> and run</p>
<pre class="koodi"><button class="kopioi" type="button">Copy</button><code>modulecraft publish YOUR-MODULE --owner YOU</code></pre>
<p class="huom">Public or for your organisation only: that is your setting on the registry. <a href="{GITHUB}/blob/{self.ref}/FORMAT.md#publishing-a-module-as-a-package">How publishing works →</a></p></section>"""
        self.frame("/showcase/", "Showcase", body, desc="Projects built from ModuleCraft modules, the boards Hardcraft supports, and modules others share.")

    def ai_page(self):
        ex = f"Read https://{self.host}/llms.txt. Find me a module that measures <what> and runs on <3.3 V / 5 V>, and tell me how to wire it to <my controller>."
        body = f"""<div class="dokotsikko"><div class="nro">FOR YOUR AI</div><h1>Every module, readable by your assistant.</h1>
<p class="ingressi">ModuleCraft has no chatbot of its own. Your AI reads the same data you see, in forms made for it.</p></div>
<article class="proosa">
<h2>Start here</h2>
<pre class="koodi kehote"><button class="kopioi" type="button" data-umami-event="ai-prompt-copy">Copy</button><code>{e(ex)}</code></pre>
<h2>What it reads</h2>
<ul>
<li><a href="/llms.txt">llms.txt</a>: the map of this site; <a href="/llms-full.txt">llms-full.txt</a>: every module in one file.</li>
<li><a href="/modules.json">modules.json</a>: every module's summary (category, buses, supply, sheet ports, parts with LCSC numbers).</li>
<li><code>/md/ID.md</code>: one module as Markdown; <code>/modules/ID/module.toml</code>: its data (<code>module.json</code> beside it: the same as JSON); <code>/get/ID.zip</code>: its folder.</li>
<li>The skill: <a href="{GITHUB}/blob/{self.ref}/skill/modulecraft/SKILL.md">skill/modulecraft/SKILL.md</a>, for an assistant that loads skills.</li>
</ul>
<h2>What it should not do</h2>
<ul>
<li>Guess a pin order. When the module in hand differs from the page, the module in hand wins, and the page gets fixed.</li>
<li>Copy a maker's drawing or text into a module. Facts in its own words, with the source named.</li>
<li>Join a sheet's supply port to a rail without asking: supplies are ports so that the person chooses.</li>
</ul>
</article>"""
        self.frame("/ai/", "For your AI", body, desc="Every ModuleCraft module in forms an AI assistant can read: "
                   "llms.txt, JSON, Markdown and a skill, with a prompt to start from.")

    def machine(self):
        rows = [dict(s, url=f"https://{self.host}/modules/{i}/", md=f"https://{self.host}/md/{i}.md",
                     json=f"https://{self.host}/modules/{i}/module.json",
                     zip=f"https://{self.host}/get/{i}.zip") for i, s in self.sums.items()]
        for r in rows:
            r.pop("public", None)
            pk = self.pkg.get(r["id"])
            if pk:
                r["package"] = {"name": f"@{OWNER}/{r['id']}", "version": pk["version"], "published": pk["published"], "url": pk["url"]}
        (self.out / "modules.json").write_text(json.dumps({"format": "modulecraft-index 1", "made": self.today,
                                                           "ref": self.ref, "modules": rows,
                                                           "registry": self.registry,
                                                           "community": [{"package": r["name"], "version": r["version"],
                                                                          "published": r["published"], "url": r["url"],
                                                                          "license": r["license"],
                                                                          "summary": r["package"].get("modulecraft", {})}
                                                                         for r in self.community]}, indent=1))
        lines = ["# ModuleCraft", "", "> Small boards described once for every project: pins in order, circuit as facts, "
                 "a KiCad sheet and a 3D shape, each number with its source.", "",
                 f"Made from {GITHUB} (ref {self.ref}). /modules.json summarises every module; /get/ID.zip is a module's "
                 "folder; /modules/ID/module.toml its data. Each module is also the npm package @hardcraft/ID on "
                 f"{self.registry or 'https://git.hardcraft.ai'} (modulecraft get @hardcraft/ID). Projects built from them, the boards "
                 f"supported and modules others publish: https://{self.host}/showcase/ . How to use one: "
                 f"https://{self.host}/use/ . How to make one: https://{self.host}/make/ and {GITHUB}/blob/{self.ref}/FORMAT.md", "",
                 "## Modules", ""]
        lines += [f"- [{t}](https://{self.host}{u})" for u, t in self.mdfiles]
        (self.out / "llms.txt").write_text("\n".join(lines) + "\n")
        full = ["# ModuleCraft: every module\n"]
        for u, _ in self.mdfiles:
            full.append(f"\n\n---\n<!-- https://{self.host}{u} -->\n\n" + (self.out / u.lstrip("/")).read_text())
        (self.out / "llms-full.txt").write_text("".join(full))

    def statics(self):
        here = Path(__file__).parent
        for f in ("site.css", "site.js", "favicon.svg"):
            shutil.copyfile(here / f, self.out / f)
        if self.has3d:
            d = self.out / "3d"
            d.mkdir(exist_ok=True)
            for f in ("wiring3d.js", "wiring3d.css"):
                shutil.copyfile(self.viewer / f, d / f)
            subprocess.run(["sh", str(self.viewer / "vendor.sh"), str(d / "vendor")], check=True)
        (self.out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /u/\n\nSitemap: https://{self.host}/sitemap.xml\n")
        urls = "".join(f"  <url><loc>https://{self.host}{u}</loc><lastmod>{self.today}</lastmod></url>\n" for u, _ in self.pages)
        (self.out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                              '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n")

    def make(self):
        if self.out.exists():
            shutil.rmtree(self.out)
        self.out.mkdir(parents=True)
        for m in self.mods:
            self.module_page(m)
        self.home()
        self.use_page()
        self.make_page()
        self.showcase_page()
        self.ai_page()
        self.machine()
        self.statics()
        print(f"{self.out}: {len(self.pages)} pages, {len(self.mods)} modules, ref {self.ref}")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("out")
    a.add_argument("--ref"); a.add_argument("--head"); a.add_argument("--host", default="modulecraft.hardcraft.ai")
    a.add_argument("--registry", default="https://git.hardcraft.ai"); a.add_argument("--no-registry", action="store_true")
    o = a.parse_args()
    ref = o.ref or subprocess.run(["git", "-C", str(REPO), "rev-parse", "--abbrev-ref", "HEAD"],
                                  capture_output=True, text=True).stdout.strip() or "main"
    head = Path(o.head).read_text() if o.head else ""
    Site(Path(o.out), ref, head, o.host, None if o.no_registry else o.registry).make()


if __name__ == "__main__":
    sys.exit(main())
