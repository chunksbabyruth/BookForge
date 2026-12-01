"""Emoji in every part of the print PDF, Automatic mode (Phase 9; plain Python - run:
python tests/test_emoji_auto_200.py).

A work saved from AO3 with emoji in its title, chapter titles, summary, notes, end notes and text, and a
dedication with one: with a colour emoji font (a tiny test font made here, so the test is the same on every
computer), Automatic draws each emoji as a picture wherever it is printed - also in the contents and the running
heads, which used to leave them to the fonts (boxes, and a "not in any installed font" warning). Each picture is
the size of the words around it and sits between them without touching them; text symbols (© ™ ↔) stay text.
Without a colour emoji font the book is still made, the log says why the emoji are plain, and a book without emoji
is set exactly as with emoji pictures turned off. Nothing needs the internet.
"""
import copy
import os
import sys
try:
    sys.stdout.reconfigure(errors="backslashreplace")     # (a Windows console can't show every letter printed)
except Exception:
    pass
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, APP)
TMP = tempfile.mkdtemp(prefix="bf_emoji_auto_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"

import pdfplumber                                                     # noqa: E402
from fontTools.colorLib.builder import buildCOLR, buildCPAL           # noqa: E402
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString    # noqa: E402
from fontTools.fontBuilder import FontBuilder                         # noqa: E402
from fontTools.pens.ttGlyphPen import TTGlyphPen                      # noqa: E402

import bf_emoji                                                       # noqa: E402
from bf_build import run_build                                        # noqa: E402
from bf_core import DEFAULTS, apply_info, load_book                   # noqa: E402

FAILS = []


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


SMILE, FAMILY = "\U0001F600", "\U0001F468‍\U0001F469"


def square(pen, x0, y0, x1, y1):
    pen.moveTo((x0, y0))
    pen.lineTo((x0, y1))
    pen.lineTo((x1, y1))
    pen.lineTo((x1, y0))
    pen.closePath()


def make_colour_font(path):
    """A tiny COLR / CPAL font: the smile, the man, the woman and the joined pair (a ligature)."""
    order = [".notdef", "space", "uni200D", "u1F600", "u1F468", "u1F469", "fam", "ly", "lr"]
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({0x20: "space", 0x200D: "uni200D", 0x1F600: "u1F600", 0x1F468: "u1F468",
                          0x1F469: "u1F469"})
    glyphs = {}
    for name in order:
        pen = TTGlyphPen(None)
        if name in ("ly", "u1F600", "u1F468", "u1F469", "fam"):
            square(pen, 50, -100, 950, 800)
        elif name == "lr":
            square(pen, 300, 200, 700, 600)
        glyphs[name] = pen.glyph()
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({n: (0 if n == "uni200D" else 1000, 0) for n in order})
    fb.setupHorizontalHeader(ascent=900, descent=-200)
    fb.setupNameTable({"familyName": "Test Emoji", "styleName": "Regular"})
    fb.setupOS2(sTypoAscender=900, sTypoDescender=-200, usWinAscent=900, usWinDescent=200)
    fb.setupPost()
    font = fb.font
    font["CPAL"] = buildCPAL([[(1.0, 0.8, 0.1, 1.0), (0.1, 0.3, 0.9, 1.0), (0.9, 0.1, 0.1, 1.0)]])
    font["COLR"] = buildCOLR({"u1F600": [("ly", 0)], "u1F468": [("ly", 1)], "u1F469": [("ly", 2)],
                              "fam": [("ly", 1), ("lr", 2)]})
    addOpenTypeFeaturesFromString(font, "languagesystem DFLT dflt;\n"
                                        "feature ccmp { sub u1F468 uni200D u1F469 by fam; } ccmp;")
    font.save(path)


EMOJI_FONT = os.path.join(TMP, "TestEmoji.ttf")
make_colour_font(EMOJI_FONT)
MY = [{"name": "Test Emoji", "R": EMOJI_FONT}]


def note(kind, text):
    return (f'<div class="{kind}notes module"><h3 class="heading">Notes:</h3><blockquote class="userstuff">'
            f'<p>{text}</p></blockquote></div>')


def chapter(n, title, start, end, body):
    return (f'<div class="chapter" id="chapter-{n}"><div class="chapter preface group"><h3 class="title">'
            f'<a href="#">Chapter {n}</a>: {title}</h3>{note("", start)}</div><div class="userstuff module">'
            f'<h3 class="landmark heading">Chapter Text</h3>{body}</div><div class="chapter preface group">'
            f'{note("end ", end)}</div></div>')


BODY = "".join(f"<p>Paragraph {i} with a smile {SMILE} in the middle and a pair {FAMILY} too, then plain words to "
               f"fill the line. Text symbols © ™ ↔ stay text.</p>" for i in range(14))
AO3 = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Smile - Someone</title></head><body>
<div id="main" class="works-show region"><div id="workskin"><div class="preface group">
<h2 class="title heading">Smile {SMILE} Story</h2><h3 class="byline heading"><a rel="author" href="#">Someone</a></h3>
<div class="summary module"><h3 class="heading">Summary:</h3><blockquote class="userstuff"><p>A summary {SMILE}.</p>
</blockquote></div>{note("", "A work note " + FAMILY + ".")}</div><div id="chapters">
{chapter(1, "Pair " + FAMILY + " here", "Start note " + SMILE + ".", "End note " + FAMILY + ".", BODY)}
{chapter(2, "Quiet", "Plain note.", "Plain end.", "<p>No emoji at all.</p>")}</div>
<div class="afterword preface group"><div id="work_endnotes" class="end notes module"><h3 class="heading">Notes:</h3>
<blockquote class="userstuff"><p>The last note {SMILE}.</p></blockquote></div></div></div></div></body></html>"""
SRC = os.path.join(TMP, "work.html")
with open(SRC, "w", encoding="utf-8") as f:
    f.write(AO3)


def build(src=SRC, **kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="file", source_path=src,
             fmt_pdf=True, fmt_impose=False, custom_fonts=MY, fallback_fonts="Test Emoji", running_heads=True,
             toc=True, dedication=f"For you {SMILE} always", page_size="Custom", custom_w=5.5, custom_h=8.5)
    s.update(kw)
    logs = []
    _f, made, _n = run_build(apply_info(load_book(s), s), s, logs.append)
    pages = []
    with pdfplumber.open(next(m for m in made if m.endswith("Print.pdf"))) as pdf:
        for pg in pdf.pages:
            chars = [c for c in pg.chars if c["text"].strip()]
            pics = []
            for im in pg.images:
                line = sorted((c for c in chars if c["top"] < im["bottom"] - 0.5 and c["bottom"] > im["top"] + 0.5),
                              key=lambda c: c["x0"])
                pics.append(dict(im=im, line=line, text="".join(c["text"] for c in line)))
            pages.append(dict(text=pg.extract_text() or "", pics=pics, chars=chars, height=pg.height))
    return pages, logs


# ---- 1. Automatic, a colour emoji font: a picture wherever an emoji is printed
pages, logs = build()
where = {}
for pi, pg in enumerate(pages):
    for p in pg["pics"]:
        where.setdefault(pi, []).append(p)
contents = next(i for i, pg in enumerate(pages) if "CONTENTS" in pg["text"])
check(len(where.get(contents, [])) >= 1, f"the contents entry “Pair {FAMILY} here” has its emoji as a picture "
                                         f"({len(where.get(contents, []))} on the contents page)")
heads = [p for pg in pages for p in pg["pics"] if p["im"]["top"] < 40]
check(len(heads) >= 1, f"the running heads (the book's title) have their emoji as pictures ({len(heads)})")
for label, words in (("the dedication", "Foryoualways"), ("the summary", "Asummary"), ("a work note", "Aworknote"),
                     ("the chapter title", "Pair"), ("a chapter's start note", "Startnote"),
                     ("a chapter's end note", "Endnote"), ("the work's end note", "Thelastnote"),
                     ("the text", "Paragraph")):
    check(any(words in p["text"] for pg in pages for p in pg["pics"]), f"{label}: its emoji is a picture")
check(not any("aren't in any installed font" in m for m in logs), "no “not in any installed font” warning: every "
                                                                  "emoji was drawn")
check(any("drawn as colour pictures from Test Emoji" in m for m in logs), "the log names the colour font")

# ---- 2. the size of the words around it, and the spaces kept
bad_size, touching, n = [], [], 0
for pg in pages:
    for p in pg["pics"]:
        line = [c for c in p["line"] if c["size"] > 4]
        if not line:
            continue
        n += 1
        size = max(c["size"] for c in line)
        h = p["im"]["height"]
        if not 0.75 * size <= h <= 1.3 * size:
            bad_size.append((p["text"][:20], round(h, 1), size))
        im = p["im"]
        if any(c["x0"] < im["x1"] - 0.3 and c["x1"] > im["x0"] + 0.3 for c in line):
            touching.append(p["text"][:20])
check(n >= 20 and not bad_size, f"each of {n} pictures is the height of its line's type ({bad_size[:3]})")
check(not touching, f"no picture overlaps a letter of its line ({touching[:3]})")
base_ok = []
for pg in pages:
    for p in pg["pics"]:
        line = [c for c in p["line"] if c["text"].isalpha()]
        if line:
            base = max(c["bottom"] for c in line)
            base_ok.append(p["im"]["bottom"] <= base + line[0]["size"] * 0.35 and p["im"]["top"] >= min(
                c["top"] for c in line) - line[0]["size"] * 0.35)
check(base_ok and all(base_ok), f"every picture sits on its line like a letter ({sum(base_ok)} of {len(base_ok)})")
txt = "".join(pg["text"] for pg in pages)
check(txt.count("©") >= 14 and txt.count("™") >= 14, "text symbols © and ™ stay text (they are not emoji)")

# ---- 3. no colour emoji font on this computer: the book is still made, and the log says why
real = bf_emoji.find_colour_font
bf_emoji.find_colour_font = lambda *a, **k: None
try:
    pages2, logs2 = build(custom_fonts=[], fallback_fonts="")
finally:
    bf_emoji.find_colour_font = real
check(len(pages2) > 3 and not any(p["pics"] for p in pages2), "without a colour emoji font the book is made, "
                                                               "without pictures")
check(any("no colour emoji font was found" in m for m in logs2), "the log says no colour emoji font was found")

# ---- 4. One colour (from a font): no pictures
pages3, _l = build(emoji_mode="One colour (from a font)")
check(not any(p["pics"] for p in pages3), "One colour (from a font): no pictures anywhere")

# ---- 5. a book without emoji: exactly as with emoji pictures turned off
PLAIN = os.path.join(TMP, "plain.md")
with open(PLAIN, "w", encoding="utf-8") as f:
    f.write("# One\n\nCafé, naïve, © 2026 and an arrow → here.\n\n# Two\n\nThe end.\n")
a, la = build(PLAIN, dedication="For you")
b, _lb = build(PLAIN, dedication="For you", emoji_mode="One colour (from a font)")
same = [[(round(c["x0"], 2), round(c["top"], 2), c["text"]) for c in pg["chars"]] for pg in a] == \
       [[(round(c["x0"], 2), round(c["top"], 2), c["text"]) for c in pg["chars"]] for pg in b]
check(same and not any(pg["pics"] for pg in a), "a book without emoji is set letter for letter as with pictures off")
check(not any("moji" in m for m in la), "and its log says nothing about emoji")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
