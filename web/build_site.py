"""Puts BookForge Web together: the page (web/src), BookForge's own engine (the bf_*.py files and fonts of the app, unchanged) and the parts
listed in parts.json (Python for the browser and the libraries the app uses too), each checked against its sha256.

    python web/build_site.py OUT [--have DIR]        OUT: the finished site. --have: a folder with parts already loaded (used when they match)

Needs Pillow (for the icon) and fontTools (for the emoji font), and nothing else. GitHub runs it in .github/workflows/web.yml."""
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
        for n in ("bf_ui_design.py", "bf_ui_forge.py"):          # (the page designer's and Make it fit's own logic: web_design.py runs it without a window)
            add(os.path.join(APP, n), n)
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


def emoji(data):
    """The emoji font with a plain box as the shape under each of its coloured pictures (it has none there, and Pillow, which draws the emoji for
    the PDF, takes a picture's size from it: nothing was drawn). The box itself is never seen."""
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.ttLib import TTFont
    ft = TTFont(io.BytesIO(data), recalcTimestamp=False)
    g = ft["glyf"]
    for base, layers in ft["COLR"].ColorLayers.items():
        l = [g[x.name] for x in layers if x.name in g.glyphs and g[x.name].numberOfContours]
        if g[base].numberOfContours == 0 and l:
            a, b, c, d = min(x.xMin for x in l), min(x.yMin for x in l), max(x.xMax for x in l), max(x.yMax for x in l)
            p = TTGlyphPen(None)
            p.moveTo((a, b))
            for at in ((a, d), (c, d), (c, b)):
                p.lineTo(at)
            p.closePath()
            g[base] = p.glyph()
    out = io.BytesIO()
    ft.save(out)
    return out.getvalue()


def languages():
    """more/lang-CODE.json for every interface language but English: the app's own translations, and the page's own words (lang/CODE.txt, line by
    line as lang/en.txt; {=English} there stands for the app's translation of a button or a step)."""
    from locales import en
    ids = {v: k for k, v in en.STRINGS.items()}

    def lines(code):
        with open(os.path.join(HERE, "lang", code + ".txt"), encoding="utf-8") as f:
            return [json.loads('"' + x + '"') if "\\n" in x else x for x in f.read().rstrip("\n").split("\n")]
    import bf_i18n
    english, out = lines("en"), {}
    for code, _name, m in bf_i18n.UI_LANGUAGES[1:]:
        own = lines(code)
        if len(own) != len(english):
            sys.exit(f"lang/{code}.txt: {len(own)} lines, {len(english)} expected")
        own = [re.sub(r"\{=(.+?)\}", lambda x: m.STRINGS[ids[x.group(1)]], x) for x in own]
        for a, b in zip(english, own):
            if sorted(re.findall(r"\{\d\}", a)) != sorted(re.findall(r"\{\d\}", b)):
                sys.exit(f"lang/{code}.txt: {b!r} hasn't the same {{0}} as {a!r}")
        out[f"lang-{code}.json"] = json.dumps({"strings": m.STRINGS, "templates": m.TEMPLATES, "own": dict(zip(english, own))}, ensure_ascii=False, separators=(",", ":")).encode()
    return out


def main():
    from PIL import Image
    out = os.path.abspath(sys.argv[1])
    have = sys.argv[sys.argv.index("--have") + 1] if "--have" in sys.argv else None
    if os.path.exists(out):
        sys.exit(f"{out} is there already")
    os.makedirs(os.path.join(out, "parts"))
    with open(os.path.join(HERE, "parts.json"), encoding="utf-8") as f:
        spec = json.load(f)
        spec, fonts = spec["parts"], spec["fonts"]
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
    os.makedirs(os.path.join(out, "more"))
    more = languages()
    for group in fonts.values():
        for x in group:
            more[x["name"]] = load(x["url"], x["sha256"], have)
    more["twemoji.mozilla.ttf"] = emoji(more["twemoji.mozilla.ttf"])
    more["fonts.json"] = json.dumps({k: [x["name"] for x in v] for k, v in fonts.items()}).encode()
    for n, data in more.items():
        with open(os.path.join(out, "more", n), "wb") as f:
            f.write(data)
    im = Image.open(os.path.join(APP, "bookforge.ico")).convert("RGBA")
    im.thumbnail((128, 128))
    im.save(os.path.join(out, "icon.png"))
    with open(os.path.join(APP, "bf_core.py"), encoding="utf-8") as f:
        version = re.search(r'^APP_VERSION = "([\d.]+)"', f.read(), re.M).group(1)
    print(f"BookForge Web {version}: {len(parts)} parts, {sum(map(len, parts.values())) / 1e6:.1f} MB; {len(more)} more for other languages, {sum(map(len, more.values())) / 1e6:.1f} MB; in {out}")


if __name__ == "__main__":
    main()
