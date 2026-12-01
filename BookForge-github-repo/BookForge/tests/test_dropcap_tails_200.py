"""Drop capitals with tails below the baseline (Phase 9; plain Python - run: python tests/test_dropcap_tails_200.py).

A drop capital whose letter reaches below its baseline (Q, J, g, Ç... in many fonts) used to run into the line
under it - or into the next paragraph when the paragraph was shorter than the drop capital. Checked, for drop
capitals of 2 to 5 lines, letters with and without tails, one-line and longer paragraphs, two line spacings and
the bundled fonts (whose letters are measured here from the font files themselves): no letter of the text is
inside the drop capital's outline box; a letter without a tail keeps exactly the space it had; the PDF fonts use
their Adobe measurements; the preview is the print PDF. Nothing needs the internet.
"""
import copy
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, APP)
TMP = tempfile.mkdtemp(prefix="bf_dropcap_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"

import pdfplumber                                                     # noqa: E402
from fontTools.pens.boundsPen import BoundsPen                        # noqa: E402
from fontTools.ttLib import TTFont                                    # noqa: E402

import bf_pdf                                                         # noqa: E402
from bf_build import build_preview, run_build                         # noqa: E402
from bf_core import DEFAULTS, apply_info, load_book                   # noqa: E402

FAILS = []


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


FILES = {"EBGaramond": os.path.join(APP, "fonts", "ebgaramond", "EBGaramond-Regular.ttf"),
         "Cinzel": os.path.join(APP, "fonts", "cinzel", "Cinzel-Regular.ttf")}
_FT = {}


def outline(fontname, ch):
    """(lowest, highest) point of the letter in the font file, as a fraction of the type size."""
    key = "Cinzel" if "Cinzel" in fontname else "EBGaramond"
    if key not in _FT:
        _FT[key] = TTFont(FILES[key])
    ft = _FT[key]
    gs = ft.getGlyphSet()
    pen = BoundsPen(gs)
    gs[ft.getBestCmap()[ord(ch)]].draw(pen)
    u = float(ft["head"].unitsPerEm)
    return pen.bounds[1] / u, pen.bounds[3] / u


W = "the quick brown fox jumps over the lazy dog while seven bookbinders measure margins".split()


def book(first, words):
    p = os.path.join(TMP, f"{first}{words}.md")
    with open(p, "w", encoding="utf-8") as f:
        for c in (1, 2):
            f.write(f"# Chapter {c}\n\n{first} " + " ".join((W * 20)[:words]) + ".\n\n" + " ".join(W * 5) + ".\n\n")
    return p


def settings(path, font, lines, spacing):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="file", source_path=path,
             fmt_pdf=True, fmt_impose=False, page_size="Custom", custom_w=5.5, custom_h=8.5, font_family=font,
             drop_cap=True, drop_cap_lines=lines, line_spacing=spacing, toc=False)
    return s


# ---- 1. no letter inside a drop capital's outline
builds = caps = inside = 0
for font in ("EB Garamond", "Cinzel"):
    for lines in (2, 3, 4, 5):
        for first in ("Quiet", "Just", "Yes"):
            for words in (0, 30):
                spacing = 1.15 if (lines + words) % 2 else 1.5
                s = settings(book(first, words), font, lines, spacing)
                _f, made, _n = run_build(apply_info(load_book(s), s), s, lambda m: None)
                builds += 1
                with pdfplumber.open(next(m for m in made if m.endswith("Print.pdf"))) as pdf:
                    for pg in pdf.pages:
                        body = [c for c in pg.chars if c["text"].strip()]
                        if not body:
                            continue
                        sz = sorted(c["size"] for c in body)[len(body) // 2]
                        exp = (spacing * sz * (lines - 1) + sz * 0.7) / 0.7
                        for q in [c for c in body if abs(c["size"] - exp) < exp * 0.04]:
                            caps += 1
                            lo, hi = outline(q["fontname"], q["text"])
                            base = pg.height - q["matrix"][5]
                            top, bottom = base - hi * q["size"], base - lo * q["size"]
                            inside += sum(1 for c in body if c is not q and c["size"] < sz * 1.5 and
                                          c["x0"] < q["x1"] - 0.5 and c["x1"] > q["x0"] + 0.5 and
                                          c["top"] < bottom - 0.3 and c["bottom"] > top + 0.3)
check(caps == 2 * builds, f"{builds} books, every chapter has its drop capital ({caps})")
check(inside == 0, f"no letter of the text inside a drop capital's outline (Q, J and Y, 2 to 5 lines, "
                   f"one-line and longer paragraphs): {inside} found")

# ---- 2. a letter without a tail keeps exactly the old space; a tail adds room below it only
for lines in (2, 3, 5):
    lead = 11 * 1.3
    old = lead * lines - (lead - 11) * 0.5
    y = bf_pdf.DropLetter("Y", "Times-Roman", 11, lead, lines)
    o = bf_pdf.DropLetter("O", "Times-Roman", 11, lead, lines)
    q = bf_pdf.DropLetter("Q", "Times-Roman", 11, lead, lines)
    check(abs(y.height - old) < 1e-9 and abs(o.height - old) < 1e-9,
          f"{lines} lines: Y and O (round overshoot only) keep the space they always had ({old:.2f} pt)")
    base = old - 11 * 0.95 - lead * (lines - 1)
    check(q.height > old and abs(q.height - (old + 0.178 * q.size - base + 11 * 0.2)) < 0.01,
          f"{lines} lines: Times Q (Adobe metrics: 178/1000 below the baseline) gets room for its tail "
          f"({old:.2f} -> {q.height:.2f} pt)")
check(bf_pdf._glyph_bottom("Times-Bold", "J") == 0.096 and bf_pdf._glyph_bottom("Times-Roman", "J") == 0.0,
      "PDF fonts: Times-Bold J has a tail, Times-Roman J doesn't (Adobe metrics)")
lo, _hi = outline("EBGaramond", "Q")
check(abs(bf_pdf._glyph_bottom(
    [n for n in __import__("reportlab.pdfbase.pdfmetrics", fromlist=["x"]).getRegisteredFontNames()
     if "EBGaramond" in n and n.endswith("-R")][0], "Q") + lo) < 1e-6,
      "a font from a file is measured from the file (EB Garamond Q)")

# ---- 3. the preview is the print PDF
s = settings(book("Quiet", 0), "EB Garamond", 3, 1.3)
b = apply_info(load_book(s), s)
pv = build_preview(b, s, lambda m: None)
_f, made, _n = run_build(apply_info(load_book(s), s), s, lambda m: None)


def chars(p):
    with pdfplumber.open(p) as pdf:
        return [[(round(c["x0"], 2), round(c["top"], 2), c["text"]) for c in pg.chars] for pg in pdf.pages]


check(chars(pv["pdf"]) == chars(next(m for m in made if m.endswith("Print.pdf"))),
      "the preview's pages are the print PDF, letter for letter")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
