# SPDX-License-Identifier: Apache-2.0
"""What the package registry holds: every public ModuleCraft package, its latest version and summary.

The registry is a Forgejo (git.hardcraft.ai): the owners are its public organisations and users, each owner's npm
packages are listed by its API, and a package is a module when its package.json has a "modulecraft" key. Forgejo's
npm metadata leaves that key out, so the summary is read from the latest tarball itself.
"""
import io
import json
import re
import tarfile
import urllib.parse
import urllib.request

UA = {"User-Agent": "modulecraft-site", "Accept": "application/json"}


def get(url, raw=False):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        b = r.read()
    return b if raw else json.loads(b)


def pages(url, key=None, limit=50, most=40):
    for p in range(1, most + 1):
        sep = "&" if "?" in url else "?"
        d = get(f"{url}{sep}page={p}&limit={limit}")
        d = d.get(key, []) if key else d
        if not d:
            return
        yield from d
        if len(d) < limit:
            return


def semver(v):
    m = re.match(r"^(\d+)\.(\d+)\.(\d+)(-.+)?$", v or "")
    return (int(m[1]), int(m[2]), int(m[3]), m[4] is None, m[4] or "") if m else (-1, 0, 0, False, v or "")


def owners(base):
    seen = []
    for o in pages(f"{base}/api/v1/orgs"):
        seen.append(o["username"] if "username" in o else o["name"])
    for u in pages(f"{base}/api/v1/users/search", key="data"):
        seen.append(u["login"])
    return list(dict.fromkeys(seen))


def modules(base):
    """[{owner, id, name, version, versions, published, url, tarball, package}] for every module package."""
    base = base.rstrip("/")
    out = []
    for owner in owners(base):
        byname = {}
        for p in pages(f"{base}/api/v1/packages/{urllib.parse.quote(owner)}?type=npm"):
            byname.setdefault(p["name"], []).append(p)
        for name, vs in byname.items():
            vs.sort(key=lambda p: semver(p["version"]))
            last = vs[-1]
            npm = f"{base}/api/packages/{urllib.parse.quote(owner)}/npm/"
            doc = get(npm + urllib.parse.quote(name, safe="@").replace("/", "%2F"))
            dist = doc.get("versions", {}).get(last["version"], {}).get("dist", {})
            if not dist.get("tarball"):
                continue
            pj = None
            with tarfile.open(fileobj=io.BytesIO(get(dist["tarball"], raw=True)), mode="r:gz") as t:
                try:
                    pj = json.load(t.extractfile("package/package.json"))
                except (KeyError, ValueError):
                    pj = None
            if not pj or not isinstance(pj.get("modulecraft"), dict):
                continue
            out.append({"owner": owner, "id": pj["modulecraft"].get("id") or name.split("/")[-1], "name": name,
                        "version": last["version"], "versions": [p["version"] for p in vs],
                        "published": last.get("created_at", "")[:10], "url": last.get("html_url", ""),
                        "license": pj.get("license", ""), "package": pj})
    return out
