# SPDX-License-Identifier: Apache-2.0
"""modulecraft outdated: a board's sheets held against the modules they came from."""
import hashlib
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import modulecraft  # noqa: E402

REMOTE = "https://github.com/hardcraft-ai/modulecraft.git"


def box(name, file, source=None, sha=None, version=None):
    """A sheet box as KiCad writes it, with the fields pcbcraft schematic sheet --add leaves on it."""
    props = [("Sheetname", name), ("Sheetfile", file)] + [(k, v) for k, v in
             (("Source", source), ("Source_sha256", sha), ("Source_version", version)) if v is not None]
    return ("\t(sheet\n\t\t(at 100 50)\n\t\t(size 30 20)\n" +
            "".join(f'\t\t(property "{k}" "{v}"\n\t\t\t(at 100 49 0)\n\t\t\t(effects (font (size 1.27 1.27)) (hide yes))\n\t\t)\n'
                    for k, v in props) +
            '\t\t(pin "A (odd) name" input\n\t\t\t(at 100 55 180)\n\t\t)\n\t)\n')


def schematic(*boxes):
    return '(kicad_sch\n\t(version 20250114)\n\t(generator "eeschema")\n' + "".join(boxes) + "\t(sheet_instances\n\t\t(path \"/\" (page \"1\"))\n\t)\n)\n"


def put(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def sha(mid):
    with open(os.path.join(ROOT, "modules", mid, mid + ".kicad_sch"), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class OutdatedTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        d = self.dir.name
        put(os.path.join(d, "board.kicad_pro"), "{}\n")
        src = lambda mid, at="0000000": f"{REMOTE} modules/{mid}/{mid}.kicad_sch@{at}"  # noqa: E731
        put(os.path.join(d, "board.kicad_sch"), schematic(
            box("supply", "supply.kicad_sch", src("hardcraft-chain-supply"), sha("hardcraft-chain-supply"),
                modulecraft.load("hardcraft-chain-supply")["version"]),
            box("can", "can.kicad_sch", src("hardcraft-can-port") + " (modified)", "0" * 64, "0.0.1"),
            box("own", "own.kicad_sch")))
        # a sheet of the board's own, with a sheet inside
        put(os.path.join(d, "own.kicad_sch"), schematic(box("inner", "inner.kicad_sch", src("somebody-else-part"), "1" * 64, "1.0.0")))
        for name in ("supply", "can", "inner"):
            put(os.path.join(d, name + ".kicad_sch"), schematic())

    def test_rows(self):
        rows = {r["sheet"]: r for r in modulecraft.outdated(self.dir.name)}
        self.assertEqual(set(rows), {"supply", "can", "inner"})         # the box without a source is not a module's
        self.assertEqual(rows["supply"]["state"], "same")
        self.assertEqual(rows["can"]["state"], "moved on")
        self.assertEqual((rows["can"]["module"], rows["can"]["taken"], rows["can"]["changed_when_taken"]),
                         ("hardcraft-can-port", "0.0.1", True))
        self.assertEqual(rows["can"]["now"], modulecraft.load("hardcraft-can-port")["version"])
        self.assertEqual((rows["inner"]["state"], rows["inner"]["in"]), ("unknown", "own.kicad_sch"))

    def test_command(self):
        tool = [sys.executable, os.path.join(ROOT, "tools", "modulecraft.py"), "outdated"]
        p = subprocess.run(tool + [self.dir.name], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)          # one has moved on
        self.assertIn("moved on", p.stdout)
        self.assertIn("0.0.1 -> ", p.stdout)
        put(os.path.join(self.dir.name, "board.kicad_sch"), schematic(
            box("supply", "supply.kicad_sch", f"{REMOTE} modules/hardcraft-chain-supply/hardcraft-chain-supply.kicad_sch@0000000",
                sha("hardcraft-chain-supply"), "0.1.0")))
        p = subprocess.run(tool + [os.path.join(self.dir.name, "board.kicad_sch")], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)          # by the file's name too, and all the same

    def test_source(self):
        self.assertEqual(modulecraft.source_of(f"{REMOTE} modules/a-b/a-b.kicad_sch@89ff549"), ("modules/a-b/a-b.kicad_sch", "89ff549", False))
        self.assertEqual(modulecraft.source_of("/home/me/my modules/a-b/a-b.kicad_sch"), ("/home/me/my modules/a-b/a-b.kicad_sch", None, False))
        self.assertEqual(modulecraft.source_of("git@host:o/r.git m/a-b/a-b.kicad_sch@0123abc (modified)"), ("m/a-b/a-b.kicad_sch", "0123abc", True))


if __name__ == "__main__":
    unittest.main()
