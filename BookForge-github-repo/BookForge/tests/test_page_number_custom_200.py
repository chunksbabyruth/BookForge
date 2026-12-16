"""Custom page-number position and mirroring (BF-003; plain Python - run: python tests/test_page_number_custom_200.py).

The Custom position puts the middle of the page number at a point given in % of the whole finished book page:
across from the spine (fold) edge, down from the top - mirrored on facing pages, or measured from the left edge of
every page. Checked: the nine positions of earlier versions are worked out exactly as before; typed percentages
(decimal comma, %, not a number, outside 0-100); the printed place of the numbers in the print PDF against the
percentages on right-hand (odd) and left-hand (even) pages, mirrored and not, for Arabic and Roman numerals and for
digit and whole-number pictures; blank, title and chapter-opening pages without numbers; a position inside the
text area is refused unless allowed (and then noted); the numbers travel with their pages on the printing sheets of several layouts,
also with the backs rotated; the Word file; projects. Nothing needs the internet.
"""
import copy
import math
import os
import sys
import tempfile

try:
    sys.stdout.reconfigure(errors="backslashreplace")
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
TMP = tempfile.mkdtemp(prefix="bf_pncustom_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["HOME"] = os.path.join(TMP, "home")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"
os.makedirs(os.environ["APPDATA"], exist_ok=True)

import pdfplumber                                                     # noqa: E402
import pypdfium2 as pdfium                                            # noqa: E402
from PIL import Image, ImageDraw                                      # noqa: E402

import bf_edit                                                        # noqa: E402
import bf_folio                                                       # noqa: E402
from bf_build import run_build                                        # noqa: E402
from bf_core import DEFAULTS, apply_info, load_book                   # noqa: E402

FAILS = []
LETTERS = "abcdefghijklmnopqrstuvwxyz"


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


def settings(path, **kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="file", source_path=path,
             toc=False, title_page=False, fmt_pdf=True, fmt_impose=False, fmt_cover=False, fmt_epub=False,
             fmt_docx=False, fmt_html=False, fmt_txt=False, page_size="Custom", custom_w=5.5, custom_h=8.5,
             margin_top=0.8, margin_bottom=0.8, margin_inner=0.9, margin_outer=0.6, pn_style="Plain")
    s.update(kw)
    return s


def build(s):
    logs = []
    b = load_book(s)
    folder, made, notes = run_build(apply_info(b, s), s, logs.append)
    return made, logs, notes


def print_pdf(made):
    return next(m for m in made if m.endswith(".pdf") and "mposed" not in os.path.basename(m)
                and "over" not in os.path.basename(m).lower())


def numbers(pdf_path):
    """{page index: (text, centre x, centre y from the bottom)} of the digit-only / Roman-only words."""
    out = {}
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            for w in page.extract_words():
                t = w["text"]
                if t.isdigit() or (t and set(t.lower()) <= set("ivxlcdm") and len(t) <= 8):
                    out[i] = (t, (w["x0"] + w["x1"]) / 2, float(page.height) - (w["top"] + w["bottom"]) / 2)
    return out


# a book whose pages each start a chapter with one marker word (letters only), so every page is known
src = os.path.join(TMP, "pages.txt")
with open(src, "w", encoding="utf-8") as f:
    for i in range(16):
        f.write(f"Chapter {'I' * 0}{['One','Two','Three','Four','Five','Six','Seven','Eight','Nine','Ten','Eleven','Twelve','Thirteen','Fourteen','Fifteen','Sixteen'][i]}\n\n"
                f"Mark{LETTERS[i]}x body text of this page.\n\n")
W, H = 5.5 * 72, 8.5 * 72

# ---------------------------------------------------------------- the old positions, exactly as before
print("== the positions of earlier versions ==")
mi, mo, mt, mb = 64.8, 43.2, 57.6, 57.6
fw, fh, ns = W - mi - mo, H - mt - mb, 10.4


def old_anchor(pos, odd):
    if pos == "Middle outside edge":
        return (W - mo / 2 if odd else mo / 2), mb + fh / 2 - ns * 0.35, "center"
    y = H - mt * 0.55 if pos.startswith("Top") else mb * 0.5
    if pos.endswith("center"):
        return (mi if odd else mo) + fw / 2, y, "center"
    if pos.endswith("left"):
        return (mi if odd else mo), y, "left"
    if pos.endswith("right"):
        return (mi if odd else mo) + fw, y, "right"
    return (W - mo, y, "right") if odd else (mo, y, "left")


same = all(bf_folio.anchor(p, odd, W, H, mi, mo, mt, mb, fw, fh, ns) == old_anchor(p, odd)
           for p in bf_folio.POSITIONS if p not in ("None", bf_folio.CUSTOM) for odd in (True, False))
check(same and bf_folio.POSITIONS[-1] == "None" and bf_folio.CUSTOM in bf_folio.POSITIONS and
      len(bf_folio.POSITIONS) == 11, "the nine positions are worked out exactly as before; Custom position added")
check(DEFAULTS["pn_position"] == "Bottom center" and DEFAULTS["pn_custom_mirror"] is True and
      DEFAULTS["pn_custom_over_text"] is False, "defaults unchanged (Bottom center); custom values have defaults")
made, logs, _n = build(settings(src))
got = numbers(print_pdf(made))
exp_y = mb * 0.5 + 10.4 * 0.0
check(len(got) == 16 and all(abs(x - ((mi if (i + 1) % 2 else mo) + fw / 2)) < 1.0 for i, (_t, x, _y) in got.items()),
      "Bottom center in the PDF: centred under the text area on every page, as before")

# ---------------------------------------------------------------- typed values
print("== typed percentages ==")
ok = [("12", 12.0), ("12,5", 12.5), (" 7.25 % ", 7.25), ("0", 0.0), ("100", 100.0)]
check(all(bf_folio.parse_percent(t, "x") == v for t, v in ok), "12 / 12,5 / 7.25 % / 0 / 100 are read as typed")
bad = 0
for t in ("", "abc", "-1", "100.5", "nan", "1e9"):
    try:
        bf_folio.parse_percent(t, "Page number, across")
    except ValueError as e:
        bad += "0 to 100" in str(e)
check(bad == 6, "empty, not a number, below 0, above 100: a plain message each")

# ---------------------------------------------------------------- printed coordinates vs percentages
print("== printed place vs percentages ==")
for xp, yp, mirror, numerals in ((90.0, 5.0, True, bf_folio.ARABIC), (12.5, 95.0, True, bf_folio.ARABIC),
                                 (90.0, 5.0, False, bf_folio.ARABIC), (50.0, 97.0, True, bf_folio.ROMAN_LOWER),
                                 (80.0, 96.0, False, bf_folio.ROMAN_UPPER)):
    s = settings(src, pn_position=bf_folio.CUSTOM, pn_custom_x=xp, pn_custom_y=yp, pn_custom_mirror=mirror,
                 pn_numerals=numerals)
    made, logs, _n = build(s)
    got = numbers(print_pdf(made))
    worst, parity_ok = 0.0, True
    for i, (_t, x, y) in got.items():
        odd = (i + 1) % 2 == 1                                   # right-hand page: its spine is its left edge
        ex = W * xp / 100 if (odd or not mirror) else W - W * xp / 100
        ey = H - H * yp / 100
        worst = max(worst, abs(x - ex), abs(y - ey))
    check(len(got) == 16 and worst < 2.0,
          f"{xp:g} % across, {yp:g} % down, {'mirrored' if mirror else 'not mirrored'}, {numerals.split(' (')[0]}: "
          f"every number within {worst:.2f} pt of the point (16 pages, left and right)")
s = settings(src, pn_position=bf_folio.CUSTOM, pn_custom_x=90.0, pn_custom_y=5.0)
got = numbers(print_pdf(build(s)[0]))
check(abs(got[0][1] - 0.9 * W) < 2 and abs(got[1][1] - 0.1 * W) < 2 and abs(got[0][2] - got[1][2]) < 0.5,
      "mirrored: page 1 (right-hand) has it 90 % from its left edge, page 2 (left-hand) 10 % - both by the outside edge")
s["pn_custom_mirror"] = False
got = numbers(print_pdf(build(s)[0]))
check(abs(got[0][1] - 0.9 * W) < 2 and abs(got[1][1] - 0.9 * W) < 2, "not mirrored: the same place on every page")

# ---------------------------------------------------------------- pictures as numbers
print("== digit pictures ==")
dig = os.path.join(TMP, "digits")
os.makedirs(dig)
for d in range(10):
    im = Image.new("RGBA", (40, 60), (255, 255, 255, 0))
    ImageDraw.Draw(im).rectangle((4, 4, 35, 55), fill=(20 * d, 60, 200, 255))
    im.save(os.path.join(dig, f"{d}.png"))
s = settings(src, pn_position=bf_folio.CUSTOM, pn_custom_x=85.0, pn_custom_y=6.0, pn_numerals=bf_folio.DIGIT_IMAGES,
             pn_digits_dir=dig)
made, logs, _n = build(s)
doc = pdfium.PdfDocument(print_pdf(made))
worst = 0.0
for i in range(len(doc)):
    boxes = [(o.get_bounds() if hasattr(o, "get_bounds") else o.get_pos())      # (pypdfium2 5 / 4)
             for o in doc[i].get_objects() if o.type == pdfium.raw.FPDF_PAGEOBJ_IMAGE]
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
    odd = (i + 1) % 2 == 1
    ex = W * 0.85 if odd else W - W * 0.85
    worst = max(worst, abs((x0 + x1) / 2 - ex), abs((y0 + y1) / 2 - (H - H * 0.06)))
check(worst < 2.0, f"digit pictures: centred on the point on every page (within {worst:.2f} pt)")
whole = os.path.join(TMP, "whole")
os.makedirs(whole)
for n in range(1, 40):
    im = Image.new("RGBA", (50 + 10 * (n % 3), 50), (255, 255, 255, 0))
    ImageDraw.Draw(im).ellipse((2, 2, 47, 47), fill=(200, 6 * n, 40, 255))
    im.save(os.path.join(whole, f"{n}.png"))
s = settings(src, pn_position=bf_folio.CUSTOM, pn_custom_x=20.0, pn_custom_y=94.0, pn_custom_mirror=False,
             pn_numerals=bf_folio.WHOLE_IMAGES, pn_glyphs_dir=whole)
made, logs, _n = build(s)
doc = pdfium.PdfDocument(print_pdf(made))
worst, seen = 0.0, 0
for i in range(len(doc)):
    boxes = [(o.get_bounds() if hasattr(o, "get_bounds") else o.get_pos())
             for o in doc[i].get_objects() if o.type == pdfium.raw.FPDF_PAGEOBJ_IMAGE]
    if not boxes:
        continue
    seen += 1
    x0, y0, x1, y1 = boxes[0]
    worst = max(worst, abs((x0 + x1) / 2 - W * 0.20), abs((y0 + y1) / 2 - (H - H * 0.94)))
check(seen == 16 and worst < 2.0, f"whole-number pictures, not mirrored: centred on the point on all {seen} pages "
      f"(within {worst:.2f} pt)")

# ---------------------------------------------------------------- pages without numbers
print("== pages without numbers ==")
s = settings(src, pn_position=bf_folio.CUSTOM, pn_custom_x=90.0, pn_custom_y=5.0, title_page=True, title="T",
             pn_hide_title=True, blank_pages_start=1, chapter_start="Right-hand page", pn_hide_openers=False)
made, logs, _n = build(s)
got = numbers(print_pdf(made))
with pdfplumber.open(print_pdf(made)) as pdf:
    empty = [i for i, p in enumerate(pdf.pages) if not (p.extract_text() or "").strip()]
check(empty and all(i not in got for i in empty), f"blank pages (added, and before right-hand chapter starts) have "
                                                  f"no number: {len(empty)} blank pages")
s2 = settings(src, pn_position=bf_folio.CUSTOM, pn_custom_x=90.0, pn_custom_y=5.0, pn_hide_openers=True)
check(not numbers(print_pdf(build(s2)[0])), "chapter-opening pages without numbers when that is chosen")

# ---------------------------------------------------------------- inside the text area
print("== inside the text area ==")
s = settings(src, pn_position=bf_folio.CUSTOM, pn_custom_x=50.0, pn_custom_y=50.0)
try:
    build(s)
    check(False, "a position inside the text area is refused unless allowed")
except ValueError as e:
    # (2.5.0: the message names the choice that replaced the "Allow it inside the text area" tick)
    check("inside the text area" in str(e) and "When the number is inside the text area" in str(e),
          "a position inside the text area is refused unless allowed (plain message)")
s["pn_custom_over_text"] = True
made, logs, notes = build(s)
got = numbers(print_pdf(made))
check(len(got) == 16 and any("print over the text" in m for m in logs + list(notes)),
      "allowed: the numbers are printed there and the log / printing notes say they print over the text")
check(not bf_folio.custom_in_text((50, 96, True), W, H, mi, mo, mt, mb) and
      bf_folio.custom_in_text((86, 50, False), W, H, mi, mo, mt, mb) and
      not bf_folio.custom_in_text((86, 50, True), W, H, mi, mo, mt, mb) is False,
      "margins are fine; not mirrored, a point in the inside margin of left pages is in the text of right pages")

# ---------------------------------------------------------------- printing sheets: several layouts, rotated backs
print("== the numbers travel with their pages on the printing sheets ==")


def marks(pdf_path):
    """Per page / sheet side: {marker: (x, y)}, {number: (x, y)}."""
    out = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            m, n = {}, {}
            for w in page.extract_words():
                c = ((w["x0"] + w["x1"]) / 2, (w["top"] + w["bottom"]) / 2)
                t, back = w["text"], w["text"][::-1]         # (a page printed upside down reads backwards)
                if t.startswith("Mark") and t.endswith("x"):
                    m[t] = c
                elif back.startswith("Mark") and back.endswith("x"):
                    m[back] = c
                elif t.isdigit():
                    n[t] = c
                    n.setdefault(back, c)
            out.append((m, n))
    return out


for layout, (pw, ph), rot in (("Folio - 2 pages per side", (5.5, 8.5), False),
                              ("Quarto - 4 pages per side", (4.25, 5.5), False),
                              ("Octavo - 8 pages per side", (2.75, 4.25), False),
                              ("Quarto - 4 pages per side", (4.25, 5.5), True)):
    s = settings(src, pn_position=bf_folio.CUSTOM, pn_custom_x=88.0, pn_custom_y=3.0, fmt_impose=True,
                 imp_layout=layout, custom_w=pw, custom_h=ph, sheet_size="Letter", rotate_back=rot,
                 margin_top=0.45, margin_bottom=0.45, margin_inner=0.4, margin_outer=0.3, body_size=7.0,
                 title_size=9.0, fold_marks=False, sig_marks=False)
    made, logs, _n = build(s)
    pp = print_pdf(made)
    imp = next(m for m in made if m.endswith(".pdf") and m != pp)
    book = {}
    for m, n in marks(pp):                    # in the book: each page's marker and its number
        if m and n:
            (mk, mc), (nk, nc) = next(iter(m.items())), next(iter(n.items()))
            book[mk] = (nk, math.dist(mc, nc))
    found, worst = 0, 0.0
    for m, n in marks(imp):
        for mk, mc in m.items():
            if mk in book and book[mk][0] in n:
                found += 1
                worst = max(worst, abs(math.dist(mc, n[book[mk][0]]) - book[mk][1]))
    check(len(book) == 16 and found == 16 and worst < 1.5,
          f"{layout.split(' - ')[0]}{', backs rotated' if rot else ''}: all 16 numbers sit with their own pages "
          f"on the sheets, the same distance from the page's text as in the book (within {worst:.2f} pt)")

# ---------------------------------------------------------------- Word and projects
print("== Word file and projects ==")
check(bf_folio.word_in_header({"pn_position": bf_folio.CUSTOM, "pn_custom_y": 6.0}) and
      not bf_folio.word_in_header({"pn_position": bf_folio.CUSTOM, "pn_custom_y": 94.0}) and
      bf_folio.word_alignment({"pn_position": bf_folio.CUSTOM}) == "center" and
      "custom position" in (bf_folio.word_note({"pn_position": bf_folio.CUSTOM}) or ""),
      "Word: centred in the header (top half) or footer, and the printing notes say so")
check(bf_folio.word_in_header({"pn_position": "Top left"}) and not bf_folio.word_in_header({"pn_position": "Bottom outside"}),
      "Word: the other positions as before")
s = settings(src, pn_position=bf_folio.CUSTOM, pn_custom_x=33.5, pn_custom_y=4.0, pn_custom_mirror=False)
proj = os.path.join(TMP, "p.bookforge")
bf_edit.save_project(proj, load_book(s), s, "test")
_b, s2 = bf_edit.load_project(proj)
check((s2["pn_position"], s2["pn_custom_x"], s2["pn_custom_y"], s2["pn_custom_mirror"]) ==
      (bf_folio.CUSTOM, 33.5, 4.0, False), "a project keeps the custom position")
old = {k: v for k, v in s2.items() if not k.startswith("pn_custom")}
old["pn_position"] = "Bottom outside"
for k in ("pn_custom_x", "pn_custom_y", "pn_custom_mirror", "pn_custom_over_text"):
    old.setdefault(k, DEFAULTS[k])
check(bf_folio.custom_values(old) == (50.0, 96.0, True) and old["pn_position"] == "Bottom outside",
      "an older project (without these settings) opens with its own position and the standard custom values")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
