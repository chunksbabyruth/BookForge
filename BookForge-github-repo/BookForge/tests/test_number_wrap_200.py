"""Text flowing around a page number inside the text area (BF-004; plain Python - run: python tests/test_number_wrap_200.py).

With "Text flows around the number" (off as standard) a custom page number inside the text area gets a zone (the
number's box plus a clearance, reaching to the nearer side of the text area, on the line grid); the text runs
beside it at the width that is left and at full width above and below it. Checked: defaults and old projects; the
zone geometry; for many positions (top / middle / bottom, left / centre / right, mirrored or not) and options
(hyphenation, drop capitals, dashes, Roman numerals, 1- to 3-digit numbers, chapter openings without numbers,
a very long paragraph): every word of the book in the same order as without the zone, no letter inside a zone,
narrower lines beside the zones and full lines above / below, the zone around the printed number on left and
right pages; "too narrow" (no text beside it); a tall picture (that page keeps its whole text area and has no
number); the imposed sheets; the preview = the print PDF; the setting refused / allowed; projects.
Nothing needs the internet.
"""
import copy
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, APP)
TMP = tempfile.mkdtemp(prefix="bf_wrap_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"

import pdfplumber                                                     # noqa: E402
from PIL import Image as PILImage                                     # noqa: E402

import bf_edit                                                        # noqa: E402
import bf_folio                                                       # noqa: E402
from bf_build import build_preview, run_build                         # noqa: E402
from bf_core import DEFAULTS, PAGE_NUMBER_KEYS, apply_info, load_book  # noqa: E402

FAILS = []


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


WORDS = ("the quick brown fox jumps over the lazy dog while seven extraordinary bookbinders carefully measure "
         "their margins beside a lamp").split()


def write_book(path, chapters=3, paras=12, long_para=False):
    k = 0
    with open(path, "w", encoding="utf-8") as f:
        f.write("Sample Book\n\n")
        for c in range(1, chapters + 1):
            f.write(f"Chapter {c}\n\n")
            for p in range(paras):
                n = 5000 if (long_para and c == 2 and p == 3) else 30 + (p * 23) % 110
                f.write(" ".join(f"{WORDS[(k + i) % len(WORDS)]}{'' if (k + i) % 7 else 'x' + str(k + i)}"
                                 for i in range(n)) + ".\n\n")
                k += n
    return path


SRC = write_book(os.path.join(TMP, "book.txt"))
LONG = write_book(os.path.join(TMP, "long.txt"), chapters=4, paras=12, long_para=True)


def settings(src=SRC, **kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="file", source_path=src,
             fmt_pdf=True, fmt_impose=False, fmt_cover=False, fmt_epub=False, fmt_docx=False, fmt_html=False,
             fmt_txt=False, page_size="Custom", custom_w=5.5, custom_h=8.5, pn_position=bf_folio.CUSTOM,
             pn_custom_x=80.0, pn_custom_y=50.0, pn_custom_wrap=True, pn_style="Plain")
    s.update(kw)
    return s


def build(s):
    logs = []
    book = apply_info(load_book(s), s)
    folder, made, notes = run_build(book, s, logs.append)
    pp = next(m for m in made if m.endswith("Print.pdf"))
    return book, made, pp, logs


NUM_RE = re.compile(r"^(—)?[0-9]+$|^[ivxlcdmIVXLCDM]+$|^—$")


def body_words(pp):
    """Every word of the book's text in reading order, page numbers left out, words broken at a line end by
    hyphenation put back together."""
    out = []
    with pdfplumber.open(pp) as pdf:
        for pg in pdf.pages:
            for line in (pg.extract_text() or "").split("\n"):
                for w in line.split():
                    out.append(w)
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
    """(letters inside a zone, pages with narrower lines beside the zone, pages whose number box is inside its
    zone)"""
    bad, beside, around = 0, 0, 0
    with pdfplumber.open(pp) as pdf:
        for i, pg in enumerate(pdf.pages):
            z = zones.get(i + 1)
            if not z:
                continue
            (zx0, zy0, zx1, zy1), side = z
            H = float(pg.height)
            num = [w for w in pg.extract_words() if NUM_RE.match(w["text"])]
            nboxes = [(w["x0"], H - w["bottom"], w["x1"], H - w["top"]) for w in num]
            inside_num = any(zx0 - 0.5 <= b[0] and b[2] <= zx1 + 0.5 and zy0 - 0.5 <= b[1] and b[3] <= zy1 + 0.5
                             for b in nboxes)
            around += inside_num
            for ch in pg.chars:
                if not ch["text"].strip():
                    continue
                x0, x1, y0, y1 = ch["x0"], ch["x1"], H - ch["bottom"], H - ch["top"]
                if any(b[0] - 0.5 <= x0 and x1 <= b[2] + 0.5 and b[1] - 0.5 <= y0 and y1 <= b[3] + 0.5
                       for b in nboxes):
                    continue                              # the page number itself
                if x1 > zx0 + 0.3 and x0 < zx1 - 0.3 and y1 > zy0 + 0.3 and y0 < zy1 - 0.3:
                    bad += 1
            if side:
                band = [ch for ch in pg.chars if ch["text"].strip() and
                        zy0 < H - (ch["top"] + ch["bottom"]) / 2 < zy1 and
                        not any(b[0] - 0.5 <= ch["x0"] <= b[2] + 0.5 for b in nboxes)]
                if band and max(c["x1"] for c in band) <= side[1] + 0.5 and min(c["x0"] for c in band) >= side[0] - 0.5:
                    beside += 1
    return bad, beside, around


# ---------------------------------------------------------------- defaults, geometry
print("== defaults and geometry ==")
check(DEFAULTS["pn_custom_wrap"] is False and DEFAULTS["pn_wrap_clear"] == 6.0 and DEFAULTS["pn_wrap_min"] == 1.5
      and {"pn_custom_wrap", "pn_wrap_clear", "pn_wrap_min"} <= set(PAGE_NUMBER_KEYS),
      "off as standard (clearance 6 pt, narrowest text 1.5 in); projects made before open with it off")
area = (54.0, 54.0, 342.0, 558.0)
z = bf_folio.wrap_zone(300.0, 306.0, 12.0, 10.0, area, 6.0, 14.0, 108.0)
check(z["right"] and z["zone"][0] == 288.0 and z["zone"][2] == 342.0 and z["side"] == (54.0, 288.0) and
      (558 - z["zone"][3]) % 14 == 0 and (558 - z["zone"][1]) % 14 == 0 and z["zone"][3] >= 317 and
      z["zone"][1] <= 295, "zone: the box + clearance, reaching to the nearer side (right), top and bottom on the "
      "line grid, the text beside it on the wider side")
z = bf_folio.wrap_zone(90.0, 306.0, 12.0, 10.0, area, 6.0, 14.0, 108.0)
check(not z["right"] and z["zone"][0] == 54.0 and z["side"][0] == z["zone"][2],
      "a number near the left edge: the zone reaches the left edge, the text runs on the right")
z = bf_folio.wrap_zone(198.0, 306.0, 12.0, 10.0, area, 6.0, 14.0, 200.0)
check(z["side"] is None, "less room beside it than the narrowest text allowed: no text beside it")
check(bf_folio.wrap_zone(198.0, 20.0, 12.0, 10.0, area, 6.0, 14.0, 108.0) is None,
      "a number in the margin: no zone")

# ---------------------------------------------------------------- reference: the same book without a zone
ref_s = settings(pn_custom_x=50.0, pn_custom_y=96.0, pn_custom_wrap=False)
_b, _m, ref_pp, _l = build(ref_s)
REF = body_words(ref_pp)
check(len(REF) > 1500, f"reference: {len(REF)} words of the book read back from its print PDF")

# ---------------------------------------------------------------- many positions and options
print("== text around the number ==")
CASES = [
    ("middle, right side (80 / 50)", {}),
    ("upper part, mirrored (75 / 22)", dict(pn_custom_x=75.0, pn_custom_y=22.0)),
    ("near the bottom (80 / 86)", dict(pn_custom_x=80.0, pn_custom_y=86.0)),
    ("spine side (20 / 40)", dict(pn_custom_x=20.0, pn_custom_y=40.0)),
    ("not mirrored (80 / 60)", dict(pn_custom_mirror=False, pn_custom_y=60.0)),
    ("centre of the page (50 / 50)", dict(pn_custom_x=50.0)),
    ("clearance 18 pt, dashes, Roman numerals", dict(pn_wrap_clear=18.0, pn_style="Dashes",
                                                      pn_numerals=bf_folio.ROMAN_LOWER)),
    ("drop capitals, no hyphenation", dict(drop_cap=True, hyph_lang="None")),
    ("chapter openings without numbers", dict(pn_hide_openers=True, pn_custom_y=35.0)),
    ("left-aligned text", dict(align="Left")),
]
for name, kw in CASES:
    s = settings(**kw)
    book, made, pp, logs = build(s)
    zones = book._number_zones
    words = body_words(pp)
    if kw:              # the same settings with the number in the bottom margin (no zone) as the reference
        REF = body_words(build(settings(**dict(kw, pn_custom_x=50.0, pn_custom_y=96.0, pn_custom_wrap=False)))[2])
    bad, beside, around = zone_report(pp, zones)
    union = any("kept changing" in x for x in logs)
    ok = words == REF and bad == 0 and around == len(zones) and len(zones) > 5 and not union
    check(ok, f"{name}: {len(zones)} pages with a zone, all words in order ({len(words)}), {bad} letters in a "
          f"zone, the number inside its zone on every such page, lines beside the zone on {beside} page(s)")
    if name.startswith("middle"):
        check(beside >= len(zones) // 2, "  and the text runs beside the number (narrower lines) on most pages")
    if name.startswith("chapter openings"):
        openers = [p for p, _l in book._chapter_pages if _l]
        check(not any(p in zones for p in openers),
              "  chapter-opening pages (no number there) have no zone")

# ---------------------------------------------------------------- numbering from the first chapter (issue #9)
print("== numbering starts at 1 on the first chapter (issue #9) ==")


def numbered_pages(pp, s):
    """The pages with a number printed at the custom point (its words near that point)."""
    out = set()
    with pdfplumber.open(pp) as pdf:
        for i, pg in enumerate(pdf.pages):
            W_, H_ = float(pg.width), float(pg.height)
            odd = (i + 1) % 2 == 1
            px, py = bf_folio.custom_point(bf_folio.custom_values(s), odd, W_, H_)
            if any(NUM_RE.match(w["text"]) and abs((w["x0"] + w["x1"]) / 2 - px) < 40 and
                   abs(H_ - (w["top"] + w["bottom"]) / 2 - py) < 20 for w in pg.extract_words()):
                out.add(i + 1)
    return out


for name, kw in (("title page and contents before the first chapter",
                  dict(pn_mode="Start at 1 on first chapter", title_page=True, toc=True)),
                 ("the reporter's settings: Letter, 88 / 45, dashes, clearance 19 pt, narrowest 0.6 in",
                  dict(pn_mode="Start at 1 on first chapter", title_page=True, toc=True,
                       page_size="Letter (8.5 x 11 in)", margin_outer=0.5, pn_custom_x=88.0, pn_custom_y=45.0,
                       pn_style="Dashes", pn_wrap_clear=19.0, pn_wrap_min=0.6)),
                 ("chapter openings without numbers",
                  dict(pn_mode="Start at 1 on first chapter", title_page=True, toc=True, pn_hide_openers=True))):
    s = settings(**kw)
    book, made, pp, logs = build(s)
    zones = book._number_zones
    nums = numbered_pages(pp, s)
    REF = body_words(build(settings(**dict(kw, pn_custom_x=50.0, pn_custom_y=96.0, pn_custom_wrap=False)))[2])
    bad, beside, around = zone_report(pp, zones)
    first = min(nums) if nums else None
    check(nums and nums <= set(zones) and body_words(pp) == REF and bad == 0 and around == len(zones),
          f"{name}: every page with a number has its zone - the first numbered page ({first}) too - "
          f"{len(zones)} zones, all words in order, {bad} letters in a zone")
    if "openings" in name:
        openers = [p for p, _l in book._chapter_pages if _l]
        check(not any(p in zones for p in openers), "  chapter-opening pages (no number there) have no zone")

# ---------------------------------------------------------------- numbers of different widths, long paragraph
print("== widths and long paragraphs ==")
s = settings(LONG, custom_w=4.0, custom_h=5.0, margin_top=0.5, margin_bottom=0.5, margin_inner=0.5,
             margin_outer=0.4, pn_custom_x=78.0)
book, made, pp, logs = build(s)
ref = settings(LONG, custom_w=4.0, custom_h=5.0, margin_top=0.5, margin_bottom=0.5, margin_inner=0.5,
               margin_outer=0.4, pn_custom_x=50.0, pn_custom_y=96.0, pn_custom_wrap=False)
_b, _m, rpp, _l = build(ref)
zones = book._number_zones
widths = {}
for p, ((zx0, _y0, zx1, _y1), _side) in zones.items():
    widths.setdefault(len(str(p)), set()).add(round(zx1 - zx0, 1))
bad, beside, around = zone_report(pp, zones)
check(body_words(pp) == body_words(rpp) and bad == 0 and max(zones) >= 100 and
      len({min(v) for v in widths.values()}) == len(widths) >= 3,
      f"{max(zones)} pages: 1-, 2- and 3-digit numbers get zones of their own widths "
      f"({', '.join(f'{k} digit(s): {min(v):.1f} pt' for k, v in sorted(widths.items()))}); a 5,000-word paragraph "
      f"flows around them page after page, every word in order, no letter in a zone")

# ---------------------------------------------------------------- too narrow
print("== too narrow ==")
s = settings(pn_wrap_min=6.0)
book, made, pp, logs = build(s)
zones = book._number_zones
bad, beside, around = zone_report(pp, zones)
check(all(side is None for _z, side in zones.values()) and body_words(pp) == REF and bad == 0 and beside == 0 and
      any("less than 6 in of room" in x for x in logs),
      "narrowest text 6 in: no text beside any number, the text continues below it, nothing lost; the notes say so")

# ---------------------------------------------------------------- a tall picture
print("== pictures ==")
pic = os.path.join(TMP, "tall.png")
PILImage.new("RGB", (300, 900), (40, 90, 160)).save(pic)
small = os.path.join(TMP, "small.png")
PILImage.new("RGB", (400, 120), (160, 60, 40)).save(small)
md = os.path.join(TMP, "pics.md")
with open(md, "w", encoding="utf-8") as f:
    f.write("# Pictures\n\n" + " ".join(WORDS * 12) + "\n\n![tall](tall.png)\n\n" + " ".join(WORDS * 30) +
            "\n\n![small](small.png)\n\n" + " ".join(WORDS * 40) + "\n")
s = settings(md, include_images=True)
book, made, pp, logs = build(s)
zones = book._number_zones
bad, _b2, _a = zone_report(pp, zones)
with pdfplumber.open(pp) as pdf:
    imgs = [(i + 1, im["x0"], float(pg.height) - im["bottom"], im["x1"], float(pg.height) - im["top"])
            for i, pg in enumerate(pdf.pages) for im in pg.images]
s_off = settings(md, include_images=True, pn_custom_wrap=False, pn_custom_x=50.0, pn_custom_y=96.0)
_b, _m, off_pp, _l = build(s_off)
with pdfplumber.open(off_pp) as pdf:
    sizes_off = sorted(round(im["width"], 1) for pg in pdf.pages for im in pg.images)
sizes_on = sorted(round(b[3] - b[1], 1) for b in imgs)
in_zone = sum(1 for (p, x0, y0, x1, y1) in imgs if p in zones and x1 > zones[p][0][0] and x0 < zones[p][0][2]
              and y1 > zones[p][0][1] and y0 < zones[p][0][3])
dropped = any("these pages have no number" in x for x in logs)
check(sizes_on == sizes_off and in_zone == 0 and bad == 0 and body_words(pp) == body_words(off_pp),
      f"pictures keep their size ({sizes_on} pt wide), never go beside or into a zone; the text stays whole")
check(dropped, "a picture taller than the room above and below the number: that page keeps its whole text area "
      "and has no number, and the notes name the page")

# ---------------------------------------------------------------- imposed sheets, preview
print("== sheets, preview, settings ==")
s = settings(fmt_impose=True, imp_layout="Quarto - 4 pages per side", sheet_size="Letter", custom_w=4.25,
             custom_h=5.5, margin_top=0.5, margin_bottom=0.5, margin_inner=0.5, margin_outer=0.4, body_size=9.0)
book, made, pp, logs = build(s)
imp = next(m for m in made if "Imposed" in m)


def bag(path):
    with pdfplumber.open(path) as pdf:
        return sorted(c["text"] for pg in pdf.pages for c in pg.chars if c["text"].strip())


check(bag(imp) == bag(pp), "the imposed sheets carry exactly the letters of the print PDF (pages placed whole)")
r = build_preview(apply_info(load_book(dict(s)), dict(s)), dict(s), log=lambda m: None)
with pdfplumber.open(r["pdf"]) as a, pdfplumber.open(pp) as b:
    same = [[(round(c["x0"], 2), round(c["top"], 2), c["text"]) for c in pg.chars] for pg in a.pages] == \
        [[(round(c["x0"], 2), round(c["top"], 2), c["text"]) for c in pg.chars] for pg in b.pages]
check(same, "the preview's pages are exactly the print PDF's")
try:
    build(settings(pn_custom_wrap=False, pn_custom_over_text=False))
    refused = False
except ValueError as e:
    refused = "inside the text area" in str(e)
check(refused, "with neither option the position inside the text area is still refused (Phase 5)")
proj = os.path.join(TMP, "p.bookforge")
s = settings(pn_wrap_clear=9.5, pn_wrap_min=2.0)
bf_edit.save_project(proj, apply_info(load_book(s), s), s, "2.0.0")
_b, back = bf_edit.load_project(proj)
check(back["pn_custom_wrap"] is True and back["pn_wrap_clear"] == 9.5 and back["pn_wrap_min"] == 2.0,
      "a project keeps the setting, the clearance and the narrowest width")

import bf_pdf                                                         # noqa: E402
band = bf_pdf.number_band(settings())
check(band > 0 and bf_pdf.number_band(settings(pn_custom_wrap=False)) == 0 and
      bf_pdf.number_band(settings(pn_custom_y=97.0)) == 0,
      f"\u201cFit contents on one page\u201d counts the number's band as taken ({band:.1f} pt), only when the text "
      "flows around a number inside the text area")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
