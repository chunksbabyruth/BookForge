"""Puts BookForge Web together: the page (web/src), BookForge's own engine (the bf_*.py files and fonts of the app, unchanged) and the parts
listed in parts.json (Python for the browser and the libraries the app uses too), each checked against its sha256.

    python web/build_site.py OUT [--have DIR]        OUT: the finished site. --have: a folder with parts already loaded (used when they match)

Needs Pillow (for the icon) and nothing else. GitHub runs it in .github/workflows/web.yml."""
import glob
import hashlib
import importlib
import io
import json
import os
import re
import shutil
import sys
import tarfile
import time
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(os.path.dirname(HERE), "BookForge-github-repo", "BookForge")
# (in the order they need each other; the rest in any order)
FIRST = ("six", "typing_extensions", "soupsieve", "beautifulsoup4", "lxml", "pillow")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(url, want, have):
    """A part's bytes, from the folder given or from its address; stops when it isn't the part that was tested."""
    name = url.split("/")[-1]
    if have and os.path.exists(os.path.join(have, name)):
        with open(os.path.join(have, name), "rb") as f:
            data = f.read()
        if sha(data) == want:
            return data
    for wait in (2, 10, 30, 0):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "BookForge-web-build"}), timeout=120) as r:
                data = r.read()
            break
        except OSError as e:
            if not wait:
                raise
            print("  trying again:", name, e)
            time.sleep(wait)
    if sha(data) != want:
        sys.exit(f"{url}: this isn't the file that was tested (sha256 {sha(data)}, not {want})")
    return data


def engine():
    """BookForge's own code and fonts as one zip. The window (bf_ui_*, BookForge.py) stays out but for the page designer; the page is in English, so of the
    other languages only their names go in."""
    sys.path.insert(0, APP)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        def put(name, data):
            z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), data, zipfile.ZIP_DEFLATED, 9)       # (the same zip for the same files)

        def add(path, name):
            with open(path, "rb") as f:
                put(name, f.read())
        for n in ("web_engine.py", "web_design.py"):
            add(os.path.join(HERE, "src", n), n)
        add(os.path.join(APP, "bf_ui_design.py"), "bf_ui_design.py")          # (the page designer's own logic: web_design.py runs it without a window)
        for f in sorted(glob.glob(os.path.join(APP, "bf_*.py"))):
            if not os.path.basename(f).startswith("bf_ui_"):
                add(f, os.path.basename(f))
        for f in sorted(glob.glob(os.path.join(APP, "locales", "*.py"))):
            n = os.path.basename(f)[:-3]
            if n in ("__init__", "en"):
                add(f, f"locales/{n}.py")
            else:
                put(f"locales/{n}.py", f"META = {importlib.import_module('locales.' + n).META!r}\nSTRINGS, TEMPLATES = {{}}, {{}}\n")
        add(os.path.join(APP, "LICENSE"), "LICENSE")
        for r, dirs, fs in [x for d in ("fonts", "dictionaries") for x in os.walk(os.path.join(APP, d))]:
            dirs.sort()
            for f in sorted(fs):
                add(os.path.join(r, f), os.path.relpath(os.path.join(r, f), APP).replace(os.sep, "/"))
    return out.getvalue()


def main():
    from PIL import Image
    out = os.path.abspath(sys.argv[1])
    have = sys.argv[sys.argv.index("--have") + 1] if "--have" in sys.argv else None
    if os.path.exists(out):
        sys.exit(f"{out} is there already")
    os.makedirs(os.path.join(out, "parts"))
    with open(os.path.join(HERE, "parts.json"), encoding="utf-8") as f:
        spec = json.load(f)["parts"]
    parts = {"engine.zip": engine()}
    for p in spec:
        if "archive" in p:
            with tarfile.open(fileobj=io.BytesIO(load(p["archive"], p["sha256"], have))) as t:
                for n in p["take"]:
                    parts[n] = t.extractfile("package/" + n).read()
        else:
            parts[p["name"]] = load(p["url"], p["sha256"], have)
    rank = {n: next((i for i, f in enumerate(FIRST) if n.startswith(f)), 99) for n in parts}
    listed = []
    for n in sorted(parts, key=lambda n: (rank[n], n)):
        with open(os.path.join(out, "parts", n), "wb") as f:
            f.write(parts[n])
        listed.append({"name": n, "size": len(parts[n]), "id": sha(parts[n])[:12]})
    with open(os.path.join(out, "parts", "list.json"), "w") as f:
        json.dump(listed, f)
    for n in ("index.html", "style.css", "steps.js", "app.js", "editor.js", "extras.js", "designer.js", "worker.js", "licences.html", "sample.epub"):
        shutil.copy(os.path.join(HERE, "src", n), out)
    im = Image.open(os.path.join(APP, "bookforge.ico")).convert("RGBA")
    im.thumbnail((128, 128))
    im.save(os.path.join(out, "icon.png"))
    with open(os.path.join(APP, "bf_core.py"), encoding="utf-8") as f:
        version = re.search(r'^APP_VERSION = "([\d.]+)"', f.read(), re.M).group(1)
    print(f"BookForge Web {version}: {len(parts)} parts, {sum(map(len, parts.values())) / 1e6:.1f} MB in {out}")


if __name__ == "__main__":
    main()
