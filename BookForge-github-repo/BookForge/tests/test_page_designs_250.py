"""Odd and even page designs (2.5.0, GitHub issue #11; plain Python - run: python tests/test_page_designs_250.py).

Every odd page and every even page of the book can have its own design (book.designs["page_odd"] /
["page_even"]): the page number as an item of its own anywhere on the page, text boxes with {chapter} {part} {page}
and the Book Details words, pictures, lines, boxes, a background colour, each over the page's text or behind it, and
"Shows on" ticks for the title page, the pages before the first chapter, blank pages, pages with a placed picture
and chapter opening pages. Checked here:
  - the model: standards of the new items and keys, mirrored(), the fields, the project format;
  - Automatic is unchanged: a book whose designs are kept but not used prints exactly as one without designs;
  - "Start from my current settings" (bf_design.auto_sides) prints what Automatic prints: every number and running
    header on the same pages, same words, font and size, within 0.7 pt, the number pictures and Rule above's line
    too, for the positions x styles x numerals and the hide ticks;
  - odd and even pages are their own designs; every page gets the right items (title page, front pages, blank
    pages, pictures, chapter openings, pages with nothing: full-page pictures, designed title page, added blanks);
  - the fields on each page; the behind layer (under the text, defined on every page); the preview = the print
    PDF; the imposed sheets carry the print PDF's letters; projects (round trip, format 3); Word's odd / even
    headers and footers; the printing notes.
Nothing needs the internet.
"""
import copy
import io
import os
import re
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, APP)
TMP = tempfile.mkdtemp(prefix="bf_pdes_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"

import pdfplumber                                                     # noqa: E402
from PIL import Image, ImageDraw                                       # noqa: E402

import bf_core                                                        # noqa: E402
import bf_design as bd                                                # noqa: E402
import bf_edit                                                        # noqa: E402
import bf_folio                                                       # noqa: E402
from bf_build import build_preview, run_build                         # noqa: E402
from bf_core import DEFAULTS, apply_info, load_book                   # noqa: E402

FAILS = []


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


WORDS = ("the quick brown fox jumps over the lazy dog while seven extraordinary bookbinders carefully measure "
         "their margins beside a lamp").split()


def write_book(path, chapters=3, paras=7, parts=False):
    k = 0
    with open(path, "w", encoding="utf-8") as f:
        f.write("Sample Book\n\n")
        for c in range(1, chapters + 1):
            f.write(f"Chapter {c}\n\n")
            for p in range(paras):
                n = 30 + (p * 23) % 110
                f.write(" ".join(WORDS[(k + i) % len(WORDS)] for i in range(n)) + ".\n\n")
                k += n
    return path


SRC = write_book(os.path.join(TMP, "book.txt"))


def settings(**kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="file", source_path=SRC,
             fmt_pdf=True, fmt_impose=False, fmt_cover=False, fmt_epub=False, fmt_docx=False, fmt_html=False,
             fmt_txt=False, page_size="Custom", custom_w=5.5, custom_h=8.5)
    s.update(kw)
    return s


def load(s):
    return apply_info(load_book(s), s)


def build(s, book=None):
    logs = []
    book = book if book is not None else load(s)
    folder, made, notes = run_build(book, s, logs.append)
    pp = next(m for m in made if m.endswith("Print.pdf"))
    return pp, made, notes, logs


def designed(book, s, odd=None, even=None):
    """The book with its odd / even pages designed (standard: Start from my current settings)."""
    b = copy.deepcopy(book)
    W, H = bf_core.page_size_inches(s)
    a_odd, a_even = bd.auto_sides(b, s, W * 72, H * 72)
    b.designs = getattr(b, "designs", None) or {}
    b.designs["page_odd"] = odd if odd is not None else a_odd
    b.designs["page_odd"]["use"] = True
    b.designs["page_even"] = even if even is not None else a_even
    return b


def page_words(path):
    out = []
    with pdfplumber.open(path) as pdf:
        for pg in pdf.pages:
            ws = pg.extract_words(extra_attrs=["fontname", "size"], keep_blank_chars=False, use_text_flow=False)
            out.append([(w["text"], w["x0"], w["top"], w["fontname"].split("+")[-1], w["size"]) for w in ws])
    return out


def page_things(path):
    """Per page: (images [(x0, top, x1, bottom)], lines [(x0, top, x1, bottom)])."""
    out = []
    with pdfplumber.open(path) as pdf:
        for pg in pdf.pages:
            out.append(([(i["x0"], i["top"], i["x1"], i["bottom"]) for i in pg.images],
                        [(ln["x0"], ln["top"], ln["x1"], ln["bottom"]) for ln in pg.lines]))
    return out


def same_words(a, b, tol=0.7):
    """(equal, worst distance, first difference) for two page_words results."""
    worst = 0.0
    if len(a) != len(b):
        return False, worst, f"{len(a)} pages != {len(b)}"
    for i, (pa, pb) in enumerate(zip(a, b)):
        ka = sorted(pa, key=lambda w: (round(w[2]), w[1]))
        kb = sorted(pb, key=lambda w: (round(w[2]), w[1]))
        if len(ka) != len(kb):
            return False, worst, f"page {i + 1}: {len(ka)} words != {len(kb)}: " \
                                 f"{sorted(set(w[0] for w in ka) ^ set(w[0] for w in kb))[:6]}"
        for wa, wb in zip(ka, kb):
            d = max(abs(wa[1] - wb[1]), abs(wa[2] - wb[2]))
            worst = max(worst, d)
            if wa[0] != wb[0] or wa[3] != wb[3] or abs(wa[4] - wb[4]) > 0.05 or d > tol:
                return False, worst, f"page {i + 1}: {wa} != {wb}"
    return True, worst, ""


def same_things(a, b, tol):
    worst = 0.0
    for i, ((ia, la), (ib, lb)) in enumerate(zip(a, b)):
        for xa, xb in ((sorted(ia), sorted(ib)), (sorted(la), sorted(lb))):
            if len(xa) != len(xb):
                return False, worst, f"page {i + 1}: {len(xa)} != {len(xb)}"
            for p, q in zip(xa, xb):
                d = max(abs(u - v) for u, v in zip(p, q))
                worst = max(worst, d)
                if d > tol:
                    return False, worst, f"page {i + 1}: {p} != {q}"
    return len(a) == len(b), worst, ""


# ---------------------------------------------------------------- the model
print("== the model ==")
it = bd.new_item("number")
check(it["kind"] == "number" and it["text_mode"] == "around" and it["clear"] == 6.0 and it["min_w"] == 1.5
      and it["before"] == "" and it["after"] == "" and it["rule"] == 0.0 and it["align"] == "center",
      "a new page number item: text flows around it, 6 pt clear, 1.5 in narrowest, no words, no line, centred")
check(bd.shows_on({}) == bd.SHOW_ON_STANDARD and bd.SHOW_ON_STANDARD == {
    "title": False, "front": True, "blank": False, "pictures": True, "openers": True},
    "Shows on, standard: not the title page or blank pages; pages before the first chapter, pictures, openings yes")
check(bd.shows_here({"on": {"blank": True}}, {"blank", "front"}) and not bd.shows_here({}, {"blank", "front"})
      and bd.shows_here({}, set()) and not bd.shows_here({"on": {"front": False}}, {"front", "title"}),
      "an item shows on a page only when it is ticked for every kind the page is (none = an ordinary page)")
check(bd.layer_of({}) == "front" and bd.layer_of({"layer": "behind"}) == "behind"
      and bd.layer_of({"kind": "number", "text_mode": "through_behind"}) == "behind"
      and bd.layer_of({"kind": "number", "text_mode": "through_top", "layer": "front"}) == "front",
      "layers: front as standard, behind when chosen, a number whose text goes through it behind is behind")
src_d = {"use": True, "bg": "", "items": [bd.new_item("text", x=0.1, w=0.3, align="left", text="L"),
                                           bd.new_item("line", x=0.2, w=0.5, h=0.1),
                                           bd.new_item("number", x=0.7, w=0.2, align="right")]}
m = bd.mirrored(src_d)
check(abs(m["items"][0]["x"] - 0.6) < 1e-9 and m["items"][0]["align"] == "right" and m["items"][2]["align"] == "left"
      and abs(m["items"][2]["x"] - 0.1) < 1e-9 and abs(m["items"][1]["x"] - 0.8) < 1e-9
      and abs(m["items"][1]["w"] + 0.5) < 1e-9 and m["items"][0]["twin"] == src_d["items"][0]["id"]
      and m["items"][0]["id"] != src_d["items"][0]["id"] and src_d["items"][0]["x"] == 0.1,
      "mirrored: boxes flipped across the page, a line's ends swapped, left / right swapped, new ids with their twin, "
      "the original untouched")
f = {"title": "T", "subtitle": "", "author": "A", "credit": ""}
check(bd.fill_fields("{title} {page} {chapter} {x}", f) == "T {page} {chapter} {x}"
      and bd.fill_fields("{title}|{chapter}|{part}|{page}", dict(f, chapter="Ch", part="", page="xii"))
      == "T|Ch||xii",
      "fields: a title page keeps {page} as typed (it has no page fields); a designed page fills them, empty = nothing")
b0 = bf_core.Book(title="X")
check(bd.project_format(b0) == 1, "project format 1 with no designs")
b0.designs = {"title": {"use": True, "bg": "", "items": []}}
check(bd.project_format(b0) == 2, "project format 2 with only a title / contents design (as 2.2 to 2.4)")
b0.designs["page_odd"] = {"use": False, "bg": "", "items": [bd.new_item("number")]}
check(bd.project_format(b0) == 3, "project format 3 with an odd / even page design (even one kept but not used)")
check(bd.page_designs(b0) is None, "a design that isn't used: the pages are automatic")
b0.designs["page_odd"]["use"] = True
pd_ = bd.page_designs(b0)
check(pd_ is not None and pd_[1]["items"] == [] and "page_even" not in b0.designs,
      "used without an even design: the even pages are empty, and the book isn't changed")

# ---------------------------------------------------------------- Automatic is unchanged
print("== Automatic ==")
s = settings(running_heads=True)
book = load(s)
pa = build(s)[0]
kept = copy.deepcopy(book)
kept.designs = {"page_odd": dict(bd.auto_sides(kept, s, 396, 612)[0], use=False),
                "page_even": bd.auto_sides(kept, s, 396, 612)[1]}
pk = build(s, kept)[0]
check(open(pa, "rb").read().split(b"/CreationDate")[0] == open(pk, "rb").read().split(b"/CreationDate")[0]
      or page_words(pa) == page_words(pk),
      "designs kept but not used (Automatic): the print PDF is the same as without any design")

# ---------------------------------------------------------------- Start from my current settings = Automatic
print("== Start from my current settings = Automatic ==")
dig = os.path.join(TMP, "digits")
whole = os.path.join(TMP, "whole")
os.makedirs(dig)
os.makedirs(whole)
for d in range(10):
    im = Image.new("RGBA", (40, 60), (255, 255, 255, 0))
    ImageDraw.Draw(im).rectangle((4, 4, 35, 55), fill=(20 * d, 60, 200, 255))
    im.save(os.path.join(dig, f"{d}.png"))
for n in range(1, 60):
    im = Image.new("RGBA", (50, 50), (255, 255, 255, 0))
    ImageDraw.Draw(im).ellipse((2, 2, 47, 47), outline=(n * 4 % 255, 0, 120, 255), width=3)
    im.save(os.path.join(whole, f"{n}.png"))


def compare(label, **kw):
    s = settings(**kw)
    book = load(s)
    pa = build(s, book)[0]
    pb = build(s, designed(book, s))[0]
    ok, worst, why = same_words(page_words(pa), page_words(pb))
    ok2, worst2, why2 = same_things(page_things(pa), page_things(pb), 0.5)
    check(ok and ok2, f"{label}: the same words, fonts and sizes on every page (within {worst:.2f} pt), pictures and "
                      f"lines within {worst2:.2f} pt {why} {why2}".rstrip())


places = [(p, {}) for p in bf_folio.POSITIONS if p not in (bf_folio.CUSTOM,)] + [
    (bf_folio.CUSTOM, {}), (bf_folio.CUSTOM, {"pn_custom_x": 80.0, "pn_custom_y": 50.0, "pn_custom_over_text": True}),
    (bf_folio.CUSTOM, {"pn_custom_x": 12.0, "pn_custom_y": 3.0, "pn_custom_mirror": False})]
for pos, extra in places:
    for style in ("Rule above", "Plain", "Dashes"):
        compare(f"{pos} {extra or ''} {style}, running headers", pn_position=pos, pn_style=style,
                running_heads=True, **extra)
for num_, nx in ((bf_folio.ROMAN_LOWER, {}), (bf_folio.DIGIT_IMAGES, {"pn_digits_dir": dig}),
                 (bf_folio.WHOLE_IMAGES, {"pn_glyphs_dir": whole})):
    for pos in ("Bottom center", "Top outside", bf_folio.MIDDLE, bf_folio.CUSTOM):
        for style in ("Rule above", "Dashes"):
            compare(f"{num_.split(' (')[0]}, {pos}, {style}", pn_position=pos, pn_style=style, pn_numerals=num_,
                    **nx)
compare("hide ticks: number on blank pages, not on the title page or chapter openings; Right-hand page starts; "
        "Roman front matter; contents", pn_hide_blank=False, pn_hide_title=True, pn_hide_openers=True,
        chapter_start="Right-hand page", pn_mode="Roman front matter, 1 on first chapter", toc=True, running_heads=True)
compare("Start at 1 on the first chapter, Continuous, dedication", pn_mode="Start at 1 on first chapter",
        chapter_start="Continuous", dedication="For the binders", running_heads=True, pn_position="Top center")
compare("no number (None), running headers only", pn_position="None", running_heads=True)

# ---------------------------------------------------------------- odd and even are their own designs
print("== odd and even pages ==")
s = settings(running_heads=False, pn_position="Bottom center")
book = load(s)
odd = {"use": True, "bg": "", "items": [
    bd.new_item("number", font=bd.SAME_BODY, size=14.0, bold=True, align="right", x=0.70, y=0.02, w=0.25, h=0.05),
    bd.new_item("text", text="ODD {chapter}", size=9.0, align="left", x=0.1, y=0.93, w=0.6, h=0.04)]}
even = {"bg": "", "items": [
    bd.new_item("number", size=8.0, italic=True, align="left", before="Page ", x=0.05, y=0.93, w=0.25, h=0.05),
    bd.new_item("text", text="EVEN {title}", size=11.0, align="right", x=0.3, y=0.02, w=0.6, h=0.04)]}
pp = build(s, designed(book, s, copy.deepcopy(odd), copy.deepcopy(even)))[0]
pw_ = page_words(pp)
good_odd = good_even = 0
checked_odd = checked_even = 0
with pdfplumber.open(pp) as pdf:
    H = float(pdf.pages[0].height)
    W = float(pdf.pages[0].width)
for i, ws in enumerate(pw_):
    p = i + 1
    marks = [w for w in ws if w[0] in ("ODD", "EVEN")]
    if p % 2:
        if any(w[0] == "ODD" for w in ws):
            checked_odd += 1
            nums = [w for w in ws if re.fullmatch(r"\d+", w[0]) and w[2] < 0.1 * H]
            good_odd += bool(nums) and nums[0][4] > 13.5 and "Bold" in nums[0][3] and nums[0][0] == str(p) \
                and not any(w[0] == "EVEN" for w in ws)
    else:
        if any(w[0] == "EVEN" for w in ws):
            checked_even += 1
            nums = [w for w in ws if re.fullmatch(r"\d+", w[0]) and w[2] > 0.9 * H]
            page = [w for w in ws if w[0] == "Page" and w[2] > 0.9 * H]
            good_even += bool(nums) and bool(page) and abs(nums[0][4] - 8.0) < 0.1 and "Italic" in nums[0][3] \
                and nums[0][0] == str(p) and page[0][1] < 0.3 * W and not any(w[0] == "ODD" for w in ws)
check(checked_odd >= 4 and checked_even >= 4 and good_odd == checked_odd and good_even == checked_even,
      f"{checked_odd} odd and {checked_even} even pages, each with its own design: the odd pages' bold 14 pt number "
      f"at the top right and ODD words, the even pages' italic 8 pt 'Page n' at the bottom left and EVEN words")
with pdfplumber.open(pp) as pdf:
    txt = "\n".join(pg.extract_text() or "" for pg in pdf.pages)
check("ODD Chapter 2" in txt and f"EVEN {book.title}" in txt,
      "the fields: {chapter} on odd pages (the chapter's title), {title} on even ones")

# ---------------------------------------------------------------- every page gets the right items
print("== which page gets which items ==")
pic = io.BytesIO()
Image.new("RGB", (300, 400), (40, 90, 160)).save(pic, "PNG")
B, C, K = bf_core.Book, bf_core.Chapter, bf_core.Block
k = [0]


def para(n):
    t = " ".join(WORDS[(k[0] + i) % len(WORDS)] for i in range(n))
    k[0] += n
    return K("para", t + ".")


chs = [C("Part One", level=0)]
for c in range(1, 5):
    blocks = [para(40 + 17 * i % 90) for i in range(6)]
    if c == 2:
        blocks.insert(2, K("image", image=pic.getvalue(), image_name="p.png", img_place="page"))
    if c == 3:
        blocks.insert(2, K("image", image=pic.getvalue(), image_name="f.png", img_place="full"))
    chs.append(C(f"Title {c}", label=f"Chapter {c}", blocks=blocks))
mbook = B(title="Kinds Book", author="Ann Author", chapters=chs)
mk = {kk: bd.new_item("text", text=f"K{kk.upper()}", size=7.0, x=0.0, y=0.0 + 0.03 * j, w=0.3, h=0.03,
                      on={x: x == kk for x in bd.SHOW_ON})
      for j, kk in enumerate(bd.SHOW_ON)}
plain_item = bd.new_item("text", text="KPLAIN", size=7.0, x=0.5, y=0.0, w=0.3, h=0.03, on={x: False for x in bd.SHOW_ON})
every = bd.new_item("text", text="KEVERY {page}", size=7.0, x=0.5, y=0.04, w=0.4, h=0.03, on={x: True for x in bd.SHOW_ON})
items = list(mk.values()) + [plain_item, every]
s = settings(chapter_start="New page", blank_pages_start=1, blank_pages_end=1, toc=True, dedication="For you",
             pn_mode="Roman front matter, 1 on first chapter")
db = designed(mbook, s, {"use": True, "bg": "", "items": copy.deepcopy(items)}, {"bg": "", "items": copy.deepcopy(items)})
pp = build(s, db)[0]
pw_ = page_words(pp)
auto_pp = build(s, mbook)[0]
with pdfplumber.open(auto_pp) as pdf:
    ntext = [len(pg.extract_words()) for pg in pdf.pages]
MARKS = {"K" + kk.upper() for kk in bd.SHOW_ON} | {"KPLAIN", "KEVERY"}
got = [set(w[0] for w in ws if w[0] in MARKS) for ws in pw_]
n = len(got)
check(got[0] == set() and got[-1] == set(), "the blank pages added at the start and end: nothing on them")
title_p = next(i for i, ws in enumerate(pw_) if any(w[0] == "Kinds" for w in ws))
check(got[title_p] == {"KEVERY"}, f"the title page (page {title_p + 1}): only the items ticked for the title page and "
                                  f"the pages before the first chapter (KTITLE needs both) - got {sorted(got[title_p])}")
front = [i for i in range(title_p + 1, n) if "KFRONT" in got[i] and got[i] != MARKS]
check(front and all(got[i] == {"KFRONT", "KEVERY"} or got[i] == {"KEVERY"} for i in front),
      "pages before the first chapter: the front items (and the items ticked for every kind)")
plain_pages = [i for i in range(n) if got[i] == MARKS]
check(len(plain_pages) >= 8 and all(not got[i] or got[i] == MARKS or "KEVERY" in got[i] for i in range(n)),
      f"{len(plain_pages)} ordinary text pages: every item (the Shows on ticks are for the other kinds of page)")
pic_pages = [i for i in range(n) if "KPICTURES" in got[i] and got[i] != MARKS]
check(len(pic_pages) == 1 and got[pic_pages[0]] == {"KPICTURES", "KEVERY"},
      f"the page with a picture of its own: only the items ticked for pictures (page {pic_pages[0] + 1 if pic_pages else '?'})")
full_pages = [i for i in range(1, n - 1) if not got[i] and ntext[i] == 0]
check(len(full_pages) == 1, "the full-page picture: nothing on it")
open_pages = [i for i in range(n) if "KOPENERS" in got[i] and got[i] != MARKS]
check(len(open_pages) == 5 and all(got[i] == {"KOPENERS", "KEVERY"} for i in open_pages),
      f"the part page and the 4 chapter openings: only the items ticked for openings ({len(open_pages)} pages)")
ev = [next((ws[j + 1][0] for j, w in enumerate(ws[:-1]) if w[0] == "KEVERY"), None) for ws in pw_]
check(ev[title_p + 1] is not None and re.fullmatch(r"[ivx]+", ev[title_p + 1]) and
      ev[open_pages[1]] is not None and ev[open_pages[1]].isdigit(),
      f"{{page}}: Roman numerals before the first chapter ({ev[title_p + 1]}), Arabic from it ({ev[open_pages[1]]})")

# ---------------------------------------------------------------- {part}, {chapter}
print("== fields ==")
pdes = {"use": True, "bg": "", "items": [bd.new_item("text", text="P[{part}] C[{chapter}]", size=7, x=0.05, y=0.95,
                                                     w=0.9, h=0.03, on={x: True for x in bd.SHOW_ON})]}
pp = build(s, designed(mbook, s, copy.deepcopy(pdes), copy.deepcopy(pdes)))[0]
with pdfplumber.open(pp) as pdf:
    tx = [pg.extract_text() or "" for pg in pdf.pages]
fl = [re.search(r"P\[(.*?)\] C\[(.*?)\]", t) for t in tx]
fl = [(m_.group(1), m_.group(2)) for m_ in fl if m_]
check(fl and fl[0][0] == "" and any(a == "Part One" for a, _b in fl) and any(b == "Title 3" and a == "Part One"
                                                                            for a, b in fl),
      "{part}: nothing before the first part, then the part's title on its pages and its chapters' pages; "
      "{chapter}: the chapter's title")

# ---------------------------------------------------------------- the behind layer
print("== behind the text ==")
s = settings(pn_position="Bottom center")
book = load(s)
big = {"use": True, "bg": "#F2E8D5", "items": [
    bd.new_item("number", size=150.0, color="#CC0000", text_mode="through_behind", x=0.1, y=0.3, w=0.8, h=0.3)]}
pp = build(s, designed(book, s, copy.deepcopy(big), copy.deepcopy(big)))[0]
import pypdfium2 as pdfium                                             # noqa: E402
doc = pdfium.PdfDocument(pp)
im = doc[3].render(scale=1.5).to_pil().convert("RGB")
w_, h_ = im.size
px = im.load()
red = sum(1 for x in range(0, w_, 2) for y in range(0, h_, 2) if px[x, y][0] > 180 and px[x, y][1] < 90)
cream = px[3, 3]
check(abs(cream[0] - 0xF2) < 6 and abs(cream[1] - 0xE8) < 6 and abs(cream[2] - 0xD5) < 6,
      f"the background colour fills the page under everything (corner {cream})")
words_on = page_words(pp)[3]
check(red > 500 and len(words_on) > 100, f"a big red number behind the text ({red} red pixels) with the page's "
                                         f"{len(words_on)} words over it")
doc.close()


def render4(design):
    """Page 4 of the book with this design on its pages: (pixels, the letters in the number's part of the page)."""
    pp_ = build(s, designed(book, s, copy.deepcopy(design), copy.deepcopy(design)))[0]
    d_ = pdfium.PdfDocument(pp_)
    img = d_[3].render(scale=1.5).to_pil().convert("RGB")
    d_.close()
    with pdfplumber.open(pp_) as pdf:
        pg = pdf.pages[3]
        chs = [c for c in pg.chars if 0.3 * pg.height < c["top"] < 0.6 * pg.height and c["text"].strip()]
    return img.load(), chs


def window(c):
    cx, cy = int((c["x0"] + c["x1"]) / 2 * 1.5), int((c["top"] + c["bottom"]) / 2 * 1.5)
    return [(x, y) for x in range(cx - 2, cx + 3) for y in range(cy - 3, cy + 4)]


top_d = copy.deepcopy(big)
top_d["items"][0]["text_mode"] = "through_top"
px_b, chs_b = render4(big)
px_t, chs_t = render4(top_d)
under = [c for c in chs_t if all(px_t[x, y][0] > 170 and max(px_t[x, y][1:]) < 70 for x, y in window(c))]
seen = [c for c in under if any(max(px_b[x, y]) < 110 for x, y in window(c))]
check(len(chs_b) == len(chs_t) and len(under) >= 3 and len(seen) == len(under),
      f"on top, the number hides the {len(under)} letters under its strokes; behind, all of them print over it "
      f"({len(seen)} seen)")
# every page defines its form: full-page pictures, added blank pages, a designed title page
s = settings(blank_pages_start=2, blank_pages_end=1)
tb = designed(mbook, s, copy.deepcopy(big), copy.deepcopy(big))
tb.designs["title"] = {"use": True, "bg": "", "items": [bd.new_item("text", text="{title}", y=0.3)]}
try:
    pp = build(s, tb)[0]
    ok = os.path.getsize(pp) > 1000
except Exception as e:
    ok = False
    print("   ", type(e).__name__, e)
check(ok, "a book with a full-page picture, added blank pages and a designed title page saves without an error "
          "(the behind form is defined on every page)")
pdf_ = pdfium.PdfDocument(pp)
first = pdf_[0].render(scale=0.5).to_pil().convert("RGB").getpixel((5, 5))
check(first[0] > 250 and first[1] > 250, "the added blank page has no background colour (it gets nothing)")
pdf_.close()

# ---------------------------------------------------------------- same output everywhere
print("== preview and printing sheets ==")
s = settings(fmt_impose=True, imp_layout="Quarto - 4 pages per side", pn_position="Top outside", running_heads=True)
book = load(s)
dbk = designed(book, s)
dbk.designs["page_odd"]["items"].append(bd.new_item("text", text="DESIGN-ODD", size=8, x=0.1, y=0.95, w=0.5,
                                                     h=0.03))
pp, made, notes, logs = build(s, dbk)
imp = next(m for m in made if "Imposed" in m)


def letters(path):
    with pdfplumber.open(path) as pdf:
        return sorted(c["text"] for pg in pdf.pages for c in pg.chars)


check(letters(pp) == letters(imp), "the imposed sheets (Quarto) carry exactly the print PDF's letters")
prev = build_preview(dbk, s, lambda m: None) if callable(build_preview) else None
pv = None
if isinstance(prev, tuple):
    pv = next((x for x in prev if isinstance(x, str) and x.endswith(".pdf")), None)
elif isinstance(prev, str):
    pv = prev
elif isinstance(prev, dict):
    pv = prev.get("pdf")
check(pv is not None and page_words(pv) == page_words(pp), "the preview is the print PDF")

# ---------------------------------------------------------------- projects
print("== projects ==")
proj = os.path.join(TMP, "p.bookforge")
bf_edit.save_project(proj, dbk, s, "2.5.0")
import json                                                            # noqa: E402
data = json.load(open(proj, encoding="utf-8"))
b2, s2 = bf_edit.load_project(proj)
check(data["bookforge_project"] == 3 and bd.page_designs(b2) is not None
      and b2.designs["page_odd"]["items"][-1]["text"] == "DESIGN-ODD",
      "a project with page designs is saved as format 3 and opens with its designs")
check(page_words(build(s2, b2)[0]) == page_words(pp), "the opened project prints the same pages")
plain_b = load(s)
bf_edit.save_project(proj, plain_b, s, "2.5.0")
check(json.load(open(proj, encoding="utf-8"))["bookforge_project"] == 1, "a project without designs: format 1, as before")
data["bookforge_project"] = bf_edit.PROJECT_FORMAT + 1        # (3.0: it was 4, which 3.0 itself writes now)
json.dump(data, open(proj, "w", encoding="utf-8"))
try:
    bf_edit.load_project(proj)
    refused = False
except ValueError as e:
    refused = "newer BookForge" in str(e)
check(refused, "a project from a newer BookForge is refused with a plain message")

# ---------------------------------------------------------------- Word
print("== Word ==")
s = settings(fmt_docx=True, fmt_pdf=True, running_heads=True, pn_position="Bottom outside", pn_style="Dashes",
             pn_numerals=bf_folio.ROMAN_LOWER, toc=True)
book = load(s)
wb = designed(book, s)
wb.designs["page_odd"]["items"].append(bd.new_item("picture", data=pic.getvalue(), x=0.4, y=0.4, w=0.2, h=0.2))
pp, made, notes, logs = build(s, wb)
docx_path = next(m for m in made if m.endswith(".docx"))
z = zipfile.ZipFile(docx_path)
names = z.namelist()
settings_xml = z.read("word/settings.xml").decode("utf-8")
doc_xml = z.read("word/document.xml").decode("utf-8")
heads = {n: z.read(n).decode("utf-8") for n in names if re.match(r"word/(header|footer)\d*\.xml", n)}
check("evenAndOddHeaders" in settings_xml, "Word: odd and even headers and footers are turned on")
check('w:type="even"' in doc_xml and doc_xml.count("footerReference") >= 2 and doc_xml.count("headerReference") >= 2,
      "Word: the section has its own even-page header and footer")
foot_pages = [x for x in heads.values() if "PAGE" in x and "—" in x]
check(len(foot_pages) == 2, "Word: the odd and even footers each have the page number field with its dashes")
styleref = [x for x in heads.values() if "STYLEREF" in x]
title_h = [x for x in heads.values() if book.title in x]
check(len(styleref) == 1 and len(title_h) >= 1,
      "Word: {chapter} on odd pages is Word's STYLEREF field, {title} on even pages the book's title")
check('w:fmt="lowerRoman"' in doc_xml or "lowerRoman" in doc_xml, "Word: Roman numerals as Word's page number format")
check(any("odd and even page designs are in Word's odd and even headers" in str(n) for n in notes),
      "the printing notes say what the Word document has of the designs")

if FAILS:
    print(f"\n{len(FAILS)} FAILED")
    for f_ in FAILS:
        print("  -", f_)
    sys.exit(1)
print("\nall passed")
