"""Chapter title page designs (2.5.0, GitHub issue #11; plain Python - run: python tests/test_chapter_designs_250.py).

The page each chapter starts on (New page / Right-hand page, a chapter with a number line or a title) can have a
design of its own (book.designs["chapter"]): boxes with {chapter_label} {chapter_title} {chapter_subtitle}
{chapter_number}, the number, decorations; the chapter's text starts at its "Text starts here" line. Checked here:
  - "Start from my current settings" (bf_design.auto_chapter) prints what Automatic prints: every word of the book
    (headings, text, contents, numbers) in the same place, font and size within 1 pt, the ornament's lines too -
    for number line styles, ornament, Drop chapter start down, alignments, sizes, bold off, sub-headings, drop caps,
    Right-hand page starts, a contents page;
  - every chapter's words in its boxes; the text starts at the line (moved: the first line follows it);
  - the contents page numbers and the PDF bookmarks point at the chapter's pages;
  - mirrored on even pages (New page), or not; behind the text (a background colour on chapter pages only);
  - long titles made smaller to fit, and the notes say which; Continuous mode: automatic headings and a note;
  - chapters without a title (a picture first) and parts as with Automatic; odd / even designs together with it;
    with the automatic "text flows around the number", no number zone on a designed chapter page.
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
TMP = tempfile.mkdtemp(prefix="bf_cdes_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"

import io                                                             # noqa: E402

import pdfplumber                                                     # noqa: E402
from PIL import Image                                                 # noqa: E402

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


def write_book(path, chapters=4, paras=8, subtitles=False, titles=True):
    k = 0
    with open(path, "w", encoding="utf-8") as f:
        f.write("Sample Book\n\n")
        for c in range(1, chapters + 1):
            f.write(f"# Chapter {c}\n\n" if not titles else f"# The {['First', 'Second', 'Third', 'Fourth', 'Fifth'][c - 1]} Lamp\n\n")
            if subtitles:
                f.write(f"## Where the {c} roads meet\n\n")
            for p in range(paras):
                n = 30 + (p * 23) % 110
                f.write(" ".join(WORDS[(k + i) % len(WORDS)] for i in range(n)) + ".\n\n")
                k += n
    return path


SRC = write_book(os.path.join(TMP, "book.md"))
SUB = write_book(os.path.join(TMP, "sub.md"), subtitles=True)


def settings(src=SRC, **kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="file", source_path=src,
             fmt_pdf=True, fmt_impose=False, fmt_cover=False, fmt_epub=False, fmt_docx=False, fmt_html=False,
             fmt_txt=False, page_size="Custom", custom_w=5.5, custom_h=8.5)
    s.update(kw)
    return s


def load(s):
    return apply_info(load_book(s), s)


def build(s, book):
    folder, made, notes = run_build(book, s, lambda m: None)
    return next(m for m in made if m.endswith("Print.pdf")), notes


def first_words(book, s):
    """The first chapter's words as its page prints them (as the designer finds them)."""
    n = 0
    for ch in book.active():
        if ch.level == 0:
            continue
        n += 1
        title = bf_pdf.apply_case(ch.title, s["title_case"])
        lbl = ch.label
        if not lbl and s["chapter_label"] not in ("None", "") and not bf_pdf.LABELISH.match(ch.title + " "):
            lbl = bf_pdf.auto_label(s["chapter_label"], n, bf_core.label_language(s))
        subs = [bf_core.plain(b.text) for b in ch.blocks[:3] if b.kind == "subtitle"]
        return {"chapter_label": lbl or "", "chapter_title": title or "", "chapter_subtitle": "\n".join(subs)}


def with_chapter_design(book, s, design=None, odd=None):
    b = copy.deepcopy(book)
    W, H = bf_core.page_size_inches(s)
    body, head, _d = bf_pdf.font_roles(s, lambda m: None)
    des = design if design is not None else bd.auto_chapter(b, s, W * 72, H * 72, bd.Fonts(s, body, head),
                                                            first_words(b, s))
    b.designs = dict(getattr(b, "designs", None) or {}, chapter=des)
    if odd is not None:
        b.designs["page_odd"], b.designs["page_even"] = odd
    return b


def page_words(path):
    out = []
    with pdfplumber.open(path) as pdf:
        for pg in pdf.pages:
            ws = pg.extract_words(extra_attrs=["fontname", "size"])
            out.append([(w["text"], w["x0"], w["top"], w["fontname"].split("+")[-1], w["size"]) for w in ws])
    return out


def lines_of(path):
    with pdfplumber.open(path) as pdf:
        return [[(ln["x0"], ln["top"], ln["x1"]) for ln in pg.lines] for pg in pdf.pages]


def same(a, b, tol=1.0):
    worst = 0.0
    if len(a) != len(b):
        return False, worst, f"{len(a)} pages != {len(b)}"
    for i, (pa, pb) in enumerate(zip(a, b)):
        ka, kb = sorted(pa, key=lambda w: (round(w[2]), w[1])), sorted(pb, key=lambda w: (round(w[2]), w[1]))
        if len(ka) != len(kb):
            return False, worst, f"page {i + 1}: {len(ka)} != {len(kb)} words"
        for wa, wb in zip(ka, kb):
            d = max(abs(wa[1] - wb[1]), abs(wa[2] - wb[2]))
            worst = max(worst, d)
            if wa[0] != wb[0] or wa[3] != wb[3] or abs(wa[4] - wb[4]) > 0.05 or d > tol:
                return False, worst, f"page {i + 1}: {wa} != {wb}"
    return True, worst, ""


# ---------------------------------------------------------------- Start from my current settings = Automatic
print("== Start from my current settings = Automatic ==")
for label, src, kw in (
        ("standard", SRC, {}),
        ("number line Chapter One", SRC, {"chapter_label": "Chapter One"}),
        ("CHAPTER I, ornament", SRC, {"chapter_label": "CHAPTER I", "ornament": True}),
        ("Drop chapter start down 1 in, left, ornament", SRC, {"chapter_sink": 1.0, "ch_align": "Left",
                                                               "ornament": True, "chapter_label": "Chapter 1"}),
        ("right-aligned, 30 pt titles, 16 pt number line, not bold", SRC,
         {"title_size": 30, "sub_size": 16, "chapter_label": "Chapter 1", "heading_bold": False, "ch_align": "Right"}),
        ("sub-headings", SUB, {"chapter_label": "Chapter 1"}),
        ("Right-hand page starts, drop caps, contents, running headers", SRC,
         {"chapter_start": "Right-hand page", "drop_cap": True, "toc": True, "running_heads": True}),
        ("drop cap with a quote hung in the margin, UPPERCASE titles", SRC,
         {"drop_cap": True, "title_case": "UPPERCASE"}),
        ("Roman front matter, a dedication, number at the top outside", SRC,
         {"pn_mode": "Roman front matter, 1 on first chapter", "dedication": "For the binders", "toc": True,
          "pn_position": "Top outside"})):
    s = settings(src, **kw)
    book = load(s)
    pa, _n = build(s, book)
    pb, _n = build(s, with_chapter_design(book, s))
    ok, worst, why = same(page_words(pa), page_words(pb))
    la, lb = lines_of(pa), lines_of(pb)
    lok = len(la) == len(lb) and all(len(x) == len(y) and all(max(abs(u - v) for u, v in zip(p, q)) <= 1.0
                                                               for p, q in zip(sorted(x), sorted(y)))
                                     for x, y in zip(la, lb))
    check(ok and lok, f"{label}: every word of the book in the same place, font and size (within {worst:.2f} pt), "
                      f"lines too {why}".rstrip())

# ---------------------------------------------------------------- the chapter's words, the text's line
print("== each chapter's page ==")
s = settings(SUB, chapter_label="Chapter One", toc=True)
B, C, K = bf_core.Book, bf_core.Chapter, bf_core.Block
names = ["First", "Second", "Third", "Fourth"]
book = B(title="Lamps", author="Ann", chapters=[
    C(f"The {names[c]} Lamp", blocks=[K("subtitle", f"Where the {c + 1} roads meet")] +
      [K("para", " ".join(WORDS[(c + i) % len(WORDS):] + WORDS) + ".") for i in range(n)])
    for c, n in enumerate((14, 30, 14, 20))])
W, H = bf_core.page_size_inches(s)
W, H = W * 72, H * 72
des = {"use": True, "bg": "", "text_top": 0.5, "mirror_even": True, "items": [
    bd.new_item("text", text="[{chapter_number}] {chapter_label}", size=10, x=0.1, y=0.12, w=0.8, h=0.04),
    bd.new_item("text", text="{chapter_title}", size=20, x=0.1, y=0.2, w=0.8, h=0.06),
    bd.new_item("text", text="{chapter_subtitle}", size=11, italic=True, x=0.1, y=0.3, w=0.8, h=0.04),
    bd.new_item("number", size=12, bold=True, align="right", x=0.6, y=0.92, w=0.3, h=0.05)]}
pp, notes = build(s, with_chapter_design(book, s, copy.deepcopy(des)))
with pdfplumber.open(pp) as pdf:
    pages = [(pg.extract_text() or "", pg.extract_words(extra_attrs=["size"]), float(pg.height)) for pg in pdf.pages]
    outline = []
    for o in pdf.doc.catalog.get("Outlines") and [] or []:
        outline.append(o)
heads = [(i + 1, t) for i, (t, _w, _h) in enumerate(pages) if re.match(r"\[\d\] Chapter ", t)]
print("    chapter pages:", [p for p, _t in heads])
check(len(heads) == 4 and all(f"[{n + 1}] Chapter {['One', 'Two', 'Three', 'Four'][n]}\nThe {names[n]} Lamp\nWhere the "
                              f"{n + 1} roads meet" in t for n, (_p, t) in enumerate(heads)),
      f"each chapter's page: its number, number line, title and sub-heading in the design's boxes ({len(heads)} pages)")
tops = []
for p, _t in heads:
    ws = [w for w in pages[p - 1][1] if abs(w["size"] - s["body_size"]) < 0.01 and w["top"] > 0.45 * H]
    tops.append(min(w["top"] for w in ws) if ws else None)
lead = s["body_size"] * s["line_spacing"]
check(all(t_ is not None and 0.5 * H - 1 <= t_ <= 0.5 * H + lead for t_ in tops),
      f"the text starts at the line, halfway down ({[round(x or 0, 1) for x in tops]}, line at {0.5 * H:.1f})")
check(sum(t.count("roads meet") for t, _w, _h in pages if "CONTENTS" not in t.upper()) == 4,
      "each sub-heading printed once: in the design's {chapter_subtitle} box, not again in the text")
toc = next(t for t, _w, _h in pages if "CONTENTS" in t.upper() and "Lamp" in t)
listed = [int(m) for m in re.findall(r"Lamp[ .·]*?(\d+)\s*$", toc, re.M)]
check(listed == [p for p, _t in heads], f"the contents gives each chapter's page ({listed})")
from pypdf import PdfReader                                           # noqa: E402
r = PdfReader(pp)
marks = [(o.title, r.get_destination_page_number(o) + 1) for o in r.outline if not isinstance(o, list)]
check([p for t, p in marks if "Lamp" in t] == [p for p, _t in heads], f"the PDF bookmarks open each chapter's page")
num_right = []
for p, _t in heads:
    ws = [w for w in pages[p - 1][1] if re.fullmatch(r"\d+", w["text"]) and w["top"] > 0.9 * H]
    num_right.append(ws[0]["x1"] > 0.85 * W if p % 2 else ws[0]["x0"] < 0.15 * W)
check(all(num_right), "the number in the outer corner (mirrored on even pages, chapters starting on a new page)")
des2 = copy.deepcopy(des)
des2["mirror_even"] = False
pp2, _n = build(s, with_chapter_design(book, s, des2))
with pdfplumber.open(pp2) as pdf:
    evens = [pdf.pages[p - 1] for p, _t in heads if p % 2 == 0]
    right = [any(re.fullmatch(r"\d+", w["text"]) and w["x1"] > 0.85 * W for w in pg.extract_words()) for pg in evens]
check(evens and all(right), "not mirrored: the even chapter pages have it on the right too")

# ---------------------------------------------------------------- behind the text, long titles
print("== behind, long titles ==")
bg = copy.deepcopy(des)
bg["bg"] = "#E8F0FF"
pp, _n = build(s, with_chapter_design(book, s, bg))
import pypdfium2 as pdfium                                             # noqa: E402
d = pdfium.PdfDocument(pp)
corner = [d[i].render(scale=0.4).to_pil().convert("RGB").getpixel((3, 3)) for i in range(len(d))]
d.close()
tinted = [i + 1 for i, c in enumerate(corner) if c[2] > 250 and c[0] < 240]
check(tinted == [p for p, _t in heads], f"a background colour on the chapter pages only ({tinted})")
s_long = settings(SRC)
lb = load(s_long)
lb.chapters[1].title = "The Extraordinarily Long and Winding Account of the Lamp That Would Not Stop Burning All Night"
small = copy.deepcopy(des)
small["items"][1]["h"] = 0.05
pp, notes = build(s_long, with_chapter_design(lb, s_long, small))
check(any("printed smaller to fit their boxes" in str(n) and "Extraordinarily" in str(n) for n in notes),
      "a title longer than its box is made smaller, and the printing notes say which")

# ---------------------------------------------------------------- Continuous, parts, picture-first chapters
print("== other cases ==")
s = settings(SRC, chapter_start="Continuous")
book = load(s)
pa, _n = build(s, book)
pb, notes = build(s, with_chapter_design(book, s, copy.deepcopy(des)))
check(same(page_words(pa), page_words(pb))[0] and any("Continuous mode" in str(n) for n in notes),
      "Continuous: automatic headings (the book as without the design), and the notes say why")
pic = io.BytesIO()
Image.new("RGB", (300, 400), (40, 90, 160)).save(pic, "PNG")
B, C, K = bf_core.Book, bf_core.Chapter, bf_core.Block
chs = [C("Part One", level=0, blocks=[K("para", "A part's own words.")])]
for c_ in range(1, 4):
    blocks = [K("para", " ".join(WORDS * (2 + c_)) + ".") for _i in range(4)]
    chs.append(C(f"Lamp {c_}", label=f"Chapter {c_}", blocks=blocks))
chs.append(C("", blocks=[K("image", image=pic.getvalue(), image_name="p.png", img_place="page"),
                         K("para", " ".join(WORDS * 3) + ".")]))
chs.append(C("Part Two", level=0))
chs.append(C("Lamp 5", label="Chapter 5", blocks=[K("para", " ".join(WORDS * 4) + ".")]))
mbook = B(title="Parts Book", author="Ann", chapters=chs)
s = settings(SRC, chapter_label="Chapter 1", ornament=True)
pa, _n = build(s, mbook)
pb, _n = build(s, with_chapter_design(mbook, s))
ok, worst, why = same(page_words(pa), page_words(pb))
check(ok, f"parts, their own words, and a chapter without a title that opens with a picture: as with Automatic "
          f"(Start from my current settings) {why}".rstrip())
# odd / even designs together with the chapter design
odd, even = bd.auto_sides(mbook, s, W, H)
odd["items"].append(bd.new_item("text", text="ODD-{page}", size=8, x=0.1, y=0.95, w=0.5, h=0.03))
pb, _n = build(s, with_chapter_design(mbook, s, copy.deepcopy(des), (odd, even)))
with pdfplumber.open(pb) as pdf:
    tx = [pg.extract_text() or "" for pg in pdf.pages]
ch_pages = [i for i, t in enumerate(tx) if re.match(r"\[\d\] Chapter", t)]
check(ch_pages and not any("ODD-" in tx[i] for i in ch_pages) and any("ODD-" in t for t in tx),
      "with odd / even designs too: chapter pages get the chapter design, the other odd pages theirs")
# the automatic "text flows around the number" with a designed chapter page
s = settings(SRC, pn_position=bf_folio.CUSTOM, pn_custom_x=80.0, pn_custom_y=60.0, pn_custom_wrap=True)
book = load(s)
pb, notes = build(s, with_chapter_design(book, s, copy.deepcopy(des)))
with pdfplumber.open(pb) as pdf:
    tx = [pg.extract_text() or "" for pg in pdf.pages]
    hp = [i for i, t in enumerate(tx) if re.match(r"\[\d\]", t)]
    wide = []
    for i in hp:
        pg = pdf.pages[i]
        ws = [w for w in pg.extract_words() if 0.55 * float(pg.height) < w["top"] < 0.65 * float(pg.height)]
        wide.append(max(w["x1"] for w in ws) > 0.8 * float(pg.width) if ws else False)
check(hp and all(wide), "automatic number zones: none on a designed chapter page (its lines run full width where "
                        "the zone would be)")

if FAILS:
    print(f"\n{len(FAILS)} FAILED")
    for f_ in FAILS:
        print("  -", f_)
    sys.exit(1)
print("\nall passed")
