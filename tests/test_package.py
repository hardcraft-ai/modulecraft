# SPDX-License-Identifier: Apache-2.0
"""Packages without a network: the tarball, the manifest, and get against a registry served from this process."""
import base64
import hashlib
import http.server
import io
import json
import os
import shutil
import sys
import tarfile
import tempfile
import threading
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import modulecraft  # noqa: E402
import package  # noqa: E402

MID = "adafruit-bh1750"


class Registry(http.server.BaseHTTPRequestHandler):
    routes = {}

    def do_GET(self):
        body = self.routes.get(self.path)
        self.send_response(200 if body is not None else 404)
        self.end_headers()
        self.wfile.write(body or b"")

    def log_message(self, *a):
        pass


class PackageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Registry)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.srv.server_address[1]}/npm/"
        os.environ.pop("MODULECRAFT_TOKEN", None)

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def pack(self, owner="hardcraft"):
        m = modulecraft.load(MID)
        pj = package.manifest(m, modulecraft.summary(m), owner)
        return m, pj, package.tarball(m, pj)

    def serve(self, tgz, pj, tamper=False):
        name, ver = pj["name"], pj["version"]
        tb = f"/npm/{name}/-/{ver}/{MID}-{ver}.tgz"
        doc = {"name": name, "dist-tags": {"latest": ver}, "versions": {ver: {**pj, "dist": {
            "integrity": "sha512-" + base64.b64encode(hashlib.sha512(tgz).digest()).decode(),
            "tarball": self.url.removesuffix("/npm/") + tb}}}}
        Registry.routes = {"/npm/" + name.replace("/", "%2F"): json.dumps(doc).encode(),
                           tb: tgz + (b"x" if tamper else b"")}

    def test_same_folder_same_bytes(self):
        self.assertEqual(self.pack()[2], self.pack()[2])

    def test_manifest(self):
        m, pj, tgz = self.pack("acme")
        self.assertEqual(pj["name"], f"@acme/{MID}")
        self.assertEqual(pj["license"], "CC-BY-4.0 AND Apache-2.0")
        self.assertEqual(pj["modulecraft"]["format"], package.FORMAT)
        self.assertIn("I2C", pj["modulecraft"]["buses"])
        with tarfile.open(fileobj=io.BytesIO(tgz)) as t:
            names = t.getnames()
        self.assertIn("package/package.json", names)
        self.assertIn("package/module.toml", names)
        self.assertTrue(all(n.startswith("package/") for n in names))

    def test_own_module_must_name_its_licence(self):
        m = modulecraft.load(MID)
        m["_public"] = False
        with self.assertRaises(SystemExit):
            package.licence(m)
        m["license"] = "UNLICENSED"
        self.assertEqual(package.licence(m), "UNLICENSED")

    def test_get_back(self):
        m, pj, tgz = self.pack()
        self.serve(tgz, pj)
        self.assertEqual(package.fetch(f"@hardcraft/{MID}", self.tmp, self.url), MID)
        with open(os.path.join(self.tmp, "modules", MID, "module.toml"), "rb") as a, open(m["_file"], "rb") as b:
            self.assertEqual(a.read(), b.read())

    def test_get_refuses_a_changed_tarball(self):
        m, pj, tgz = self.pack()
        self.serve(tgz, pj, tamper=True)
        with self.assertRaisesRegex(SystemExit, "integrity"):
            package.fetch(f"@hardcraft/{MID}", self.tmp, self.url)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "modules", MID)))

    def test_get_refuses_paths_outside(self):
        m, pj, _ = self.pack()
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as t:
            for n in ("package/module.toml", "package/../../evil"):
                ti = tarfile.TarInfo(n)
                ti.size = 1
                t.addfile(ti, io.BytesIO(b"x"))
        self.serve(buf.getvalue(), pj)
        with self.assertRaisesRegex(SystemExit, "not a plain file"):
            package.fetch(f"@hardcraft/{MID}", self.tmp, self.url)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "evil")))


if __name__ == "__main__":
    unittest.main()
