"""The text flows around a designed page number, or goes through it (2.5.0, GitHub issue #11; plain Python - run:
python tests/test_designed_number_wrap_250.py).

A page design's number (odd pages, even pages, chapter title pages) whose box reaches into the text area: with "The
text flows around it" (the standard) the text runs beside it on its wider side and full width above and below it,
with the item's own clearance and narrowest text (BF-004's zones, around the number as the design draws it on that
page); "goes through it" leaves the text where it is (the number on top, or behind the text). Checked: every word of
the book once and in order (as with the number in the margin); no letter inside a zone; the number inside its zone;
lines beside it; odd and even pages each around their own number; chapter title pages around theirs (in the same
pass, under "Text starts here"); clearance, words before / after, Roman numerals, digit pictures; pages where the
number doesn't show have no zone; "goes through" moves nothing; the BF-004 option with Custom position unchanged
(tests/test_number_wrap_200.py). Nothing needs the internet.
"""
import copy
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, APP)
TMP = tempfile.mkdtemp(prefix="bf_dwrap_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"

import pdfplumber                                                     # noqa: E402
from PIL import Image, ImageDraw                                       # noqa: E402

import bf_core                                                        # noqa: E402
import bf_design as bd                                                # noqa: E402
import bf_folio                                                       # noqa: E402
import bf_pdf                                                         # noqa: E402
from bf_build import run_build                                        # noqa: E402
from bf_core import DEFAULTS, apply_info, load_book                   # noqa: E402

FAILS = []


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


WORDS = ("the quick brown fox jumps over the lazy dog while seven extraordinary bookbinders carefully measure "
         "their margins beside a lamp").split()


def write_book(path, chapters=3, paras=12):
    k = 0
    with open(path, "w", encoding="utf-8") as f:
        f.write("Sample Book\n\n")
        for c in range(1, chapters + 1):
            f.write(f"Chapter {c}\n\n")
            for p in range(paras):
                n = 30 + (p * 23) % 110
                f.write(" ".join(f"{WORDS[(k + i) % len(WORDS)]}{'' if (k + i) % 7 else 'x' + str(k + i)}"
                                 for i in range(n)) + ".\n\n")
                k += n
    return path


SRC = write_book(os.path.join(TMP, "book.txt"))


def settings(**kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="file", source_path=SRC,
             fmt_pdf=True, fmt_impose=False, fmt_cover=False, fmt_epub=False, fmt_docx=False, fmt_html=False,
             fmt_txt=False, page_size="Custom", custom_w=5.5, custom_h=8.5, pn_style="Plain")
    s.update(kw)
    return s


W, H = 5.5 * 72, 8.5 * 72


def build(s, book):
    logs = []
    folder, made, notes = run_build(book, s, logs.append)
    pp = next(m for m in made if m.endswith("Print.pdf"))
    return pp, notes, logs


NUM_RE = re.compile(r"^(—)?[0-9]+$|^[ivxlcdmIVXLCDM]+$|^—$")


def body_words(pp):
    out = []
    with pdfplumber.open(pp) as pdf:
        for pg in pdf.pages:
            for line in (pg.extract_text() or "").split("\n"):
                out.extend(line.split())
    joined = []
    for w in out:
        if NUM_RE.match(w):
            continue
        if joined and joined[-1].endswith("-") and not joined[-1].endswith("--"):
            joined[-1] = joined[-1][:-1] + w
        else:
            joined.append(w)
    return [w for w in joined if w]


def zone_report(pp, zones):
    """(letters inside a zone, pages with lines beside the zone, pages whose number is inside its zone)"""
    bad, beside, around = 0, 0, 0
    with pdfplumber.open(pp) as pdf:
        for i, pg in enumerate(pdf.pages):
            z = zones.get(i + 1)
            if not z:
                continue
            (zx0, zy0, zx1, zy1), side = z
            Hp = float(pg.height)
            num = [w for w in pg.extract_words() if NUM_RE.match(w["text"])]
            nboxes = [(w["x0"], Hp - w["bottom"], w["x1"], Hp - w["top"]) for w in num]
            around += any(zx0 - 0.5 <= b[0] and b[2] <= zx1 + 0.5 and zy0 - 0.5 <= b[1] and b[3] <= zy1 + 0.5
                          for b in nboxes)
            for ch in pg.chars:
                if not ch["text"].strip():
                    continue
                x0, x1, y0, y1 = ch["x0"], ch["x1"], Hp - ch["bottom"], Hp - ch["top"]
                if any(b[0] - 0.5 <= x0 and x1 <= b[2] + 0.5 and b[1] - 0.5 <= y0 and y1 <= b[3] + 0.5
                       for b in nboxes):
                    continue
                if x1 > zx0 + 0.3 and x0 < zx1 - 0.3 and y1 > zy0 + 0.3 and y0 < zy1 - 0.3:
                    bad += 1
            if side:
                band = [ch for ch in pg.chars if ch["text"].strip() and
                        zy0 < Hp - (ch["top"] + ch["bottom"]) / 2 < zy1 and
                        not any(b[0] - 0.5 <= ch["x0"] <= b[2] + 0.5 for b in nboxes)]
                if band and max(c["x1"] for c in band) <= side[1] + 0.5 and min(c["x0"] for c in band) >= side[0] - 0.5:
                    beside += 1
    return bad, beside, around


def number(cx, cy, **kw):
    """A number item centred on (cx, cy) (fractions of the page)."""
    return bd.new_item("number", **dict({"size": 10.0, "x": cx - 0.1, "y": cy - 0.025, "w": 0.2, "h": 0.05}, **kw))


def designed(book, odd=None, even=None, chapter=None):
    b = copy.deepcopy(book)
    b.designs = {}
    if odd is not None:
        b.designs["page_odd"] = {"use": True, "bg": "", "items": odd}
        b.designs["page_even"] = {"bg": "", "items": even or []}
    if chapter is not None:
        b.designs["chapter"] = dict({"use": True, "bg": "", "text_top": 0.3, "mirror_even": True}, **chapter)
    return b


s0 = settings(pn_position="Bottom center")
BOOK = apply_info(load_book(s0), s0)
REF = body_words(build(s0, BOOK)[0])
check(len(REF) > 1500, f"reference: {len(REF)} words of the book with the number in the bottom margin")

# ---------------------------------------------------------------- odd and even pages
print("== odd and even pages ==")
CASES = [
    ("odd 80 / 50, even 20 / 50 (each page's own number)", {}, number(0.8, 0.5), number(0.2, 0.5)),
    ("odd 75 / 25, even 30 / 70 (different places)", {}, number(0.75, 0.25), number(0.3, 0.7)),
    ("clearance 18 pt, narrowest 0.6 in, dashes, Roman numerals", {"pn_numerals": bf_folio.ROMAN_LOWER},
     number(0.8, 0.5, clear=18.0, min_w=0.6, before="— ", after=" —"),
     number(0.2, 0.5, clear=18.0, min_w=0.6, before="— ", after=" —")),
    ("in the middle of the page (50 / 50), big bold number", {}, number(0.5, 0.5, size=24.0, bold=True),
     number(0.5, 0.5, size=24.0, bold=True)),
    ("drop capitals, left-aligned text", {"drop_cap": True, "align": "Left"}, number(0.8, 0.4), number(0.2, 0.4)),
]
for name, kw, o, e in CASES:
    s = settings(**kw)
    ref = REF if not kw else body_words(build(s, apply_info(load_book(s), s))[0])
    book = apply_info(load_book(s), s)
    b2 = designed(book, [o], [e])
    pp, notes, logs = build(s, b2)
    zones = getattr(b2, "_number_zones", {}) or {}
    words = body_words(pp)
    bad, beside, around = zone_report(pp, zones)
    odd_z = [p for p in zones if p % 2]
    even_z = [p for p in zones if not p % 2]
    ok = words == ref and bad == 0 and around == len(zones) and len(odd_z) > 3 and len(even_z) > 3
    check(ok, f"{name}: zones on {len(odd_z)} odd and {len(even_z)} even pages, all words in order, {bad} letters in "
              f"a zone, the number inside its zone on {around} of {len(zones)}, lines beside it on {beside}")
    if name.startswith("odd 80"):
        sides = {p: z[0][0] > W / 2 for p, z in zones.items()}
        check(all(sides[p] == bool(p % 2) for p in sides), "  odd pages' zones on the right, even pages' on the left "
                                                           "(each around its own number)")
        check(any("flows around the numbers" in str(n) for n in notes), "  the printing notes say so")

# a picture's digits
dig = os.path.join(TMP, "digits")
os.makedirs(dig)
for d in range(10):
    im = Image.new("RGBA", (40, 60), (255, 255, 255, 0))
    ImageDraw.Draw(im).rectangle((4, 4, 35, 55), fill=(20 * d, 60, 200, 255))
    im.save(os.path.join(dig, f"{d}.png"))
s = settings(pn_numerals=bf_folio.DIGIT_IMAGES, pn_digits_dir=dig)
book = apply_info(load_book(s), s)
b2 = designed(book, [number(0.8, 0.5, size=14.0)], [number(0.2, 0.5, size=14.0)])
pp, _n, _l = build(s, b2)
zones = getattr(b2, "_number_zones", {}) or {}
with pdfplumber.open(pp) as pdf:
    inside = 0
    for p, ((zx0, zy0, zx1, zy1), _side) in zones.items():
        pg = pdf.pages[p - 1]
        Hp = float(pg.height)
        inside += any(zx0 - 0.5 <= im_["x0"] and im_["x1"] <= zx1 + 0.5 and zy0 - 0.5 <= Hp - im_["bottom"] and
                      Hp - im_["top"] <= zy1 + 0.5 for im_ in pg.images)
check(len(zones) > 6 and inside == len(zones) and body_words(pp) == body_words(build(s, book)[0]),
      f"digit pictures: the zone around the pictures on {inside} of {len(zones)} pages, all words in order")

# ---------------------------------------------------------------- pages where the number doesn't show
print("== pages without the number ==")
s = settings(pn_mode="Start at 1 on first chapter", title_page=True, toc=True)
book = apply_info(load_book(s), s)
o = number(0.8, 0.4, on={"title": False, "front": False, "blank": False, "pictures": True, "openers": False})
e = number(0.2, 0.4, on={"title": False, "front": False, "blank": False, "pictures": True, "openers": False})
b2 = designed(book, [o], [e])
pp, _n, logs = build(s, b2)
zones = getattr(b2, "_number_zones", {}) or {}
openers = [p for _i, p in getattr(b2, "_chapter_pages", []) if p]
with pdfplumber.open(pp) as pdf:
    first_ch = min(openers) if openers else 0
ref = body_words(build(s, book)[0])
check(zones and not any(p in zones for p in openers) and not any(p < first_ch for p in zones)
      and body_words(pp) == ref and not any("kept changing" in x for x in logs),
      f"no zone on the chapter openings ({openers}) or the pages before the first chapter (not ticked in Shows on); "
      f"{len(zones)} zones, all words in order")

# ---------------------------------------------------------------- chapter title pages
print("== chapter title pages ==")
s = settings()
book = apply_info(load_book(s), s)
ch = {"items": [bd.new_item("text", text="{chapter_title}", size=20, x=0.1, y=0.12, w=0.8, h=0.06),
                number(0.75, 0.55, size=16.0)]}
b2 = designed(book, chapter=ch)
pp, notes, logs = build(s, b2)
zones = getattr(b2, "_number_zones", {}) or {}
chapter_pages = [p for _i, p in getattr(b2, "_chapter_pages", []) if p]
bad, beside, around = zone_report(pp, zones)
check(sorted(zones) == sorted(chapter_pages) and bad == 0 and around == len(zones) and body_words(pp) == REF,
      f"chapter pages ({chapter_pages}): the text flows around their number (zones: {sorted(zones)}), every word in "
      f"order, {bad} letters in a zone; the other pages (automatic numbers in the margin) have none")
with pdfplumber.open(pp) as pdf:
    tops = []
    for p in chapter_pages:
        pg = pdf.pages[p - 1]
        body = [c for c in pg.chars if abs(c["size"] - s["body_size"]) < 0.01]
        tops.append(min(c["top"] for c in body) if body else 0)
check(all(0.3 * H - 1 <= t_ <= 0.3 * H + s["body_size"] * s["line_spacing"] for t_ in tops),
      f"  their text starts at Text starts here ({[round(t_, 1) for t_ in tops]})")
both = designed(book, [number(0.8, 0.5)], [number(0.2, 0.5)], ch)
pp, _n, _l = build(s, both)
zones = getattr(both, "_number_zones", {}) or {}
bad, beside, around = zone_report(pp, zones)
check(set(chapter_pages) < set(zones) and bad == 0 and around == len(zones) and body_words(pp) == REF,
      f"chapter, odd and even designs together: {len(zones)} zones, the chapter pages' around their own number")

# ---------------------------------------------------------------- goes through it
print("== goes through it ==")


def positions(pp):
    with pdfplumber.open(pp) as pdf:
        return [[(c["text"], round(c["x0"], 2), round(c["top"], 2)) for c in pg.chars
                 if abs(c["size"] - s["body_size"]) < 0.01] for pg in pdf.pages]


margin = positions(build(s, designed(book, [number(0.5, 0.96)], [number(0.5, 0.96)]))[0])
for mode in ("through_top", "through_behind"):
    b2 = designed(book, [number(0.8, 0.5, text_mode=mode)], [number(0.2, 0.5, text_mode=mode)])
    pp, _n, _l = build(s, b2)
    check(positions(pp) == margin and not (getattr(b2, "_number_zones", {}) or {}),
          f"{mode.replace('_', ' ')}: no zone, every letter of the text exactly where it is with the number in "
          f"the margin")

# ---------------------------------------------------------------- the designer's page of text
print("== the designer ==")
body, head, _d = bf_pdf.font_roles(s, lambda m: None)
fl = bf_folio.Folio(s, book)
area = (s["margin_inner"] * 72, s["margin_bottom"] * 72, W - (s["margin_inner"] + s["margin_outer"]) * 72,
        H - (s["margin_top"] + s["margin_bottom"]) * 72)
lead = s["body_size"] * s["line_spacing"]
ctx = {"fonts": bd.Fonts(s, body, head), "fields": {}, "log": lambda m: None, "number": ("13", (13, False)),
       "folio": fl, "sample": {"area": area, "paras": [" ".join(WORDS * 30)] * 4, "font": body[0],
                                "size": s["body_size"], "leading": lead, "align": "justify", "indent": 18, "space": 0}}
des = {"use": True, "bg": "", "items": [number(0.8, 0.5, size=16.0)]}
fr = bd.sample_frames(des, ctx, W, H)
r = bd.number_rect(des["items"][0], ctx, W, H)
z = bf_folio.wrap_zone(r[0], r[1], r[2], r[3], (area[0], area[1], area[0] + area[2], area[1] + area[3]), 6.0, lead,
                       1.5 * 72)
check(fr is not None and len(fr) == 3 and abs(fr[1][0] + fr[1][2] - z["zone"][0]) < 0.01 and abs(fr[0][1] - z["zone"][3])
      < 0.01, "the designer's page of text flows around the number in the same zone as the book (above, beside, below)")
check(bd.sample_frames(dict(des, items=[number(0.8, 0.5, text_mode="through_top")]), ctx, W, H) is None and
      bd.sample_frames(dict(des, items=[number(0.5, 0.96)]), ctx, W, H) is None,
      "... and not when the text goes through it, or the number is in the margin")
img = bd.page_image(des, W, H, ctx, 600)
check(img.size[1] == 600, "the designer's picture of the page is drawn with it")

if FAILS:
    print(f"\n{len(FAILS)} FAILED")
    for f_ in FAILS:
        print("  -", f_)
    sys.exit(1)
print("\nall passed")
