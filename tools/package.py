# SPDX-License-Identifier: Apache-2.0
"""A module as a package: the module's folder in an npm tarball, published to a package registry and fetched back.

The registry is any npm registry; the default is git.hardcraft.ai, a Forgejo whose package registry speaks npm. A module
`adafruit-bh1750` of the owner `hardcraft` is the package `@hardcraft/adafruit-bh1750`, so plain npm works too:

    npm install @hardcraft/adafruit-bh1750     (with @hardcraft:registry=https://git.hardcraft.ai/api/packages/hardcraft/npm/)

and node_modules/@hardcraft is itself a registry folder (<id>/module.toml) to name in MODULECRAFT_PATH.

What goes in: every file of the module's folder (module.toml, NOTES.md, sheet, symbols, drawings, photos, driver),
and a package.json made from module.toml. Nothing is left out but hidden files. The package.json carries the module's
summary under "modulecraft", so a registry's listing shows what a module is without opening it.
"""
import base64
import gzip
import hashlib
import io
import json
import os
import re
import subprocess
import tarfile
import urllib.error
import urllib.parse
import urllib.request

FORMAT = 1
REGISTRY = "https://git.hardcraft.ai"
OWNER = "hardcraft"
SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(-[0-9A-Za-z.-]+)?$")
OWNER_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
MTIME = 499162500          # 1985-10-26, as npm itself stamps every file: the same folder makes the same tarball


def npm_url(registry, owner):
    """The npm endpoint: given as such, or a Forgejo's base address and the owner."""
    r = registry.rstrip("/")
    return r + "/" if "/npm" in r else f"{r}/api/packages/{owner}/npm/"


def token_for(url):
    """MODULECRAFT_TOKEN, else the _authToken ~/.npmrc keeps for this registry."""
    t = os.environ.get("MODULECRAFT_TOKEN")
    if t:
        return t
    p = os.path.expanduser("~/.npmrc")
    if not os.path.exists(p):
        return None
    key = "//" + url.split("://", 1)[-1]
    with open(p) as f:
        for line in f:
            k, _, v = line.strip().partition("=")
            if k == key + ":_authToken" or k == key.rstrip("/") + "/:_authToken":
                return v.strip()
    return None


def licence(m):
    """The package's licence: module.toml's own, else what the public modules are under."""
    if m.get("license"):
        return m["license"]
    if not m.get("_public"):
        raise SystemExit(f"{m['id']}: say its licence first, license = \"...\" in module.toml (an SPDX expression, "
                         "or \"UNLICENSED\" for a module only your organisation may use)")
    parts = ["CC-BY-4.0"]
    if m.get("maker") == "own":
        parts.append("CERN-OHL-S-2.0")
    if m.get("driver"):
        parts.append("Apache-2.0")
    return " AND ".join(parts)


def provenance(d):
    """Where the module came from: the git commit of its folder, when it is in one, and whether it was changed."""
    def git(*a):
        r = subprocess.run(["git", "-C", d, *a], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else None
    commit = git("rev-parse", "HEAD")
    if not commit:
        return None
    url = git("config", "--get", "remote.origin.url") or ""
    url = re.sub(r"^git@([^:]+):", r"https://\1/", url).removesuffix(".git")
    return {"commit": commit, "changed": bool(git("status", "--porcelain", "--", ".")),
            **({"repository": url} if url.startswith("https://") else {})}


def manifest(m, summary, owner):
    v = m.get("version")
    if not v:
        raise SystemExit(f"{m['id']}: no version; put version = \"0.1.0\" in module.toml (raise it at every publish)")
    if not SEMVER.match(str(v)):
        raise SystemExit(f"{m['id']}: version {v!r} is not major.minor.patch")
    s = {k: x for k, x in summary.items() if k != "public"}
    pj = {
        "name": f"@{owner}/{m['id']}",
        "version": str(v),
        "description": f"{m['name']}: {m.get('what', '')}".strip(": "),
        "license": licence(m),
        "keywords": ["modulecraft", s["category"], *[b.lower() for b in s["buses"]], *s["plugs"]],
        "homepage": f"https://modulecraft.hardcraft.ai/modules/{m['id']}/" if m.get("_public") else None,
        "modulecraft": {"format": FORMAT, **s},
        "type": "module" if m.get("host") else None,     # widget.js and enrich.js are ES modules
    }
    src = provenance(m["_dir"])
    if src:
        pj["modulecraft"]["source"] = src
        if src.get("repository"):
            pj["repository"] = {"type": "git", "url": src["repository"]}
    return {k: x for k, x in pj.items() if x is not None}


def files(d):
    out = []
    for root, dirs, names in os.walk(d):
        dirs[:] = sorted(x for x in dirs if not x.startswith(".") and x != "__pycache__")
        for n in sorted(names):
            if n.startswith(".") or n == "package.json":
                continue
            p = os.path.join(root, n)
            if os.path.isfile(p) and not os.path.islink(p):
                out.append(os.path.relpath(p, d))
    return out


def tarball(m, pj):
    """The npm tarball (package/…), the same bytes for the same folder."""
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as gz, tarfile.open(fileobj=gz, mode="w", format=tarfile.USTAR_FORMAT) as t:
        def add(name, data):
            ti = tarfile.TarInfo("package/" + name)
            ti.size, ti.mtime, ti.mode = len(data), MTIME, 0o644
            t.addfile(ti, io.BytesIO(data))
        add("package.json", (json.dumps(pj, indent=2) + "\n").encode())
        for rel in files(m["_dir"]):
            with open(os.path.join(m["_dir"], rel), "rb") as f:
                add(rel.replace(os.sep, "/"), f.read())
    return buf.getvalue()


def request(url, token=None, method="GET", body=None):
    h = {"Accept": "application/json", "User-Agent": "modulecraft"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def publish(m, summary, registry, owner, out=None, dry=False):
    if not OWNER_RE.match(owner):
        raise SystemExit(f"owner {owner!r}: a user or organisation name on the registry")
    pj = manifest(m, summary, owner)
    tgz = tarball(m, pj)
    name, ver = pj["name"], pj["version"]
    fn = f"{m['id']}-{ver}.tgz"
    if out:
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, fn), "wb") as f:
            f.write(tgz)
        print(f"packed     {os.path.join(out, fn)} ({len(tgz)} bytes, {len(files(m['_dir'])) + 1} files)")
    if dry:
        print(json.dumps(pj, indent=2))
        return 0
    url = npm_url(registry, owner)
    tok = token_for(url)
    if not tok:
        raise SystemExit(f"no token for {url}: set MODULECRAFT_TOKEN, or log in with npm (npm login --registry {url})")
    enc = urllib.parse.quote(name, safe="@")
    integrity = "sha512-" + base64.b64encode(hashlib.sha512(tgz).digest()).decode()
    doc = {
        "_id": name, "name": name, "description": pj["description"],
        "dist-tags": {"latest": ver},
        "versions": {ver: {**pj, "_id": f"{name}@{ver}", "dist": {
            "shasum": hashlib.sha1(tgz).hexdigest(), "integrity": integrity,
            "tarball": f"{url}{name}/-/{ver}/{fn}"}}},
        "_attachments": {fn: {"content_type": "application/octet-stream",
                              "data": base64.b64encode(tgz).decode(), "length": len(tgz)}},
    }
    code, body = request(url + enc.replace("/", "%2f"), tok, "PUT", doc)
    if code == 409 or (code == 400 and b"exist" in body):
        raise SystemExit(f"{name}@{ver} is in the registry already: a version is published once; raise version in module.toml")
    if code >= 300:
        raise SystemExit(f"publish {name}@{ver}: {code} {body[:300].decode(errors='replace')}")
    print(f"published  {name}@{ver} to {url}")
    print(f"           {pj['license']}, {len(tgz)} bytes, {integrity[:24]}…")
    return 0


def parse_spec(spec):
    """@owner/id[@version]"""
    mt = re.match(r"^@([a-z0-9][a-z0-9._-]*)/([a-z0-9-]+)(?:@(.+))?$", spec)
    if not mt:
        raise SystemExit(f"{spec!r}: a package is @owner/id or @owner/id@version")
    return mt.group(1), mt.group(2), mt.group(3)


def fetch(spec, dest, registry):
    """A module from the registry into DEST/modules/<id>, checked against the registry's integrity."""
    owner, mid, want = parse_spec(spec)
    url = npm_url(registry, owner)
    tok = token_for(url)
    code, body = request(url + urllib.parse.quote(f"@{owner}/{mid}", safe="@").replace("/", "%2f"), tok)
    if code == 404:
        raise SystemExit(f"no @{owner}/{mid} in {url}" + ("" if tok else " (or it is private: set MODULECRAFT_TOKEN)"))
    if code >= 300:
        raise SystemExit(f"{url}: {code}")
    doc = json.loads(body)
    ver = want or doc.get("dist-tags", {}).get("latest")
    v = doc.get("versions", {}).get(ver)
    if not v:
        raise SystemExit(f"@{owner}/{mid} has no version {ver}; there are " + ", ".join(doc.get("versions", {})))
    out = os.path.join(dest, "modules", mid)
    if os.path.exists(out):
        raise SystemExit(f"{out} is there already: the project's copy is its own, change it there")
    code, tgz = request(v["dist"]["tarball"], tok)
    if code >= 300:
        raise SystemExit(f"{v['dist']['tarball']}: {code}")
    integ = v["dist"].get("integrity", "")
    if integ.startswith("sha512-"):
        if base64.b64decode(integ[7:]) != hashlib.sha512(tgz).digest():
            raise SystemExit("the tarball is not what the registry says it is (integrity); nothing written")
    elif v["dist"].get("shasum") != hashlib.sha1(tgz).hexdigest():
        raise SystemExit("the tarball is not what the registry says it is (shasum); nothing written")
    with tarfile.open(fileobj=io.BytesIO(tgz), mode="r:gz") as t:
        members = t.getmembers()
        for x in members:
            rel = x.name.removeprefix("package/")
            if not x.isfile() or not x.name.startswith("package/") or rel.startswith("/") or ".." in rel.split("/"):
                raise SystemExit(f"the package holds {x.name!r}: not a plain file inside it; nothing written")
        if "package/module.toml" not in {x.name for x in members}:
            raise SystemExit(f"@{owner}/{mid}@{ver} is no module: no module.toml in it; nothing written")
        for x in members:
            p = os.path.join(out, x.name.removeprefix("package/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(t.extractfile(x).read())
    print(f"fetched    @{owner}/{mid}@{ver} into {out}")
    return mid
