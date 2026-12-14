"""Book flow (2.6.0, GitHub issue #11; plain Python - run: python tests/test_book_flow_260.py).

While a book is typeset BookForge notes, page by page, where its text starts and ends, the pictures, tables and drop
caps placed, hyphen ladders and what a page design found; bf_flow turns that into "the book in numbers" and the
flow checks. Checked: the records match the printed pages; the numbers equal the printing sheets made (Folio, Quarto,
Octavo); every check on books built to set it off on known pages (chapter starts' blank pages, a number over a
picture, a design item on the text, an empty {part}, a header cut at 70 characters, titles made smaller, pages
without a number), and on records for the measured ones (short last page, uneven spread, nearly empty page, hyphen
ladder); the thresholds and turning checks off; the printing notes' Book flow lines; "since the last preview".
(The records never change the book: the comparison books stay identical to 2.4.0 - work/compare_sets.py.)
Nothing needs the internet.
"""
import copy
import io
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, APP)
TMP = tempfile.mkdtemp(prefix="bf_flow_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"

import pdfplumber                                                     # noqa: E402
from PIL import Image                                                 # noqa: E402
from pypdf import PdfReader                                           # noqa: E402

import bf_core                                                        # noqa: E402
import bf_design as bd                                                # noqa: E402
import bf_flow                                                        # noqa: E402
from bf_build import run_build                                        # noqa: E402
from bf_core import DEFAULTS, apply_info, load_book                   # noqa: E402

FAILS = []


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


WORDS = ("the quick brown fox jumps over the lazy dog while seven extraordinary bookbinders carefully measure "
         "their margins beside a lamp").split()
B, C, K = bf_core.Book, bf_core.Chapter, bf_core.Block


def para(n, k=[0]):
    t = " ".join(WORDS[(k[0] + i) % len(WORDS)] for i in range(n))
    k[0] += n
    return K("para", t + ".")


def settings(**kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="file", source_path="",
             fmt_pdf=True, fmt_impose=False, fmt_cover=False, fmt_epub=False, fmt_docx=False, fmt_html=False,
             fmt_txt=False, page_size="Custom", custom_w=5.5, custom_h=8.5)
    s.update(kw)
    return s


def build(s, book):
    folder, made, notes = run_build(book, s, lambda m: None)
    return next(m for m in made if m.endswith("Print.pdf")), made, notes


def book_of(n_ch=5, sizes=(9, 14, 6, 11, 8), parts=False, title="Flow Book"):
    chs = [C("Part One", level=0)] if parts else []
    for c in range(n_ch):
        chs.append(C(f"Lamp {c + 1}", label=f"Chapter {c + 1}",
                     blocks=[para(40 + 13 * i % 70) for i in range(sizes[c % len(sizes)])]))
    return B(title=title, author="Ann", chapters=chs)


# ---------------------------------------------------------------- the records match the pages
print("== the records ==")
s = settings(chapter_start="Right-hand page")
book = book_of()
pp, made, notes = build(s, book)
rec = book._flow_rec
with pdfplumber.open(pp) as pdf:
    n = len(pdf.pages)
    worst = 0.0
    checked = 0
    for p in rec["content"]:
        pg = pdf.pages[p - 1]
        body = [c for c in pg.chars if abs(c["size"] - s["body_size"]) < 0.01]
        if not body or p not in rec["pg"]:
            continue
        H = float(pg.height)
        top, end = rec["pg"][p][0], rec["pg"][p][1]
        low = H - max(c["bottom"] for c in body)
        worst = max(worst, abs(low - end) if low >= end else 99)
        checked += 1
check(rec["pages"] == n and checked > 10 and worst < rec["lead"],
      f"{checked} pages: where the text ends is recorded within a line of the last letters printed ({worst:.1f} pt)")
check(rec["chapters"] == sorted(p for _i, p in book._chapter_pages if p) and set(rec["openers"]) >= set(rec["chapters"]),
      "the chapters' first pages")
verso = sorted(p for p, why in rec["planned"].items() if why == "verso")
checks = {c["key"]: c for c in bf_flow.report(rec, s)}
check(verso and checks["chapter_blanks"]["pages"] == verso and str(len(verso)) in checks["chapter_blanks"]["text"],
      f"Blank pages from chapter starts: the {len(verso)} left-hand pages before right-hand starts ({verso})")
ends = bf_flow.chapter_ends(rec)
check(len(ends) == 5 and all(e < c2 for e, c2 in zip(ends, rec["chapters"][1:])),
      f"each chapter's last page with text ({ends})")

# ---------------------------------------------------------------- the book in numbers = the printing sheets
print("== the book in numbers ==")
for lay in ("Folio - 2 pages per side", "Quarto - 4 pages per side", "Octavo - 8 pages per side"):
    s = settings(fmt_impose=True, imp_layout=lay)
    b = book_of(6)
    pp, made, notes = build(s, b)
    imp = next(m for m in made if "Imposed" in m)
    nums = bf_flow.numbers(b._flow_rec, s)
    sides = len(PdfReader(imp).pages)
    said = next((x for x in notes if x.startswith("Imposed for binding")), "")
    m = re.search(r"(\d+) sheet\(s\)", said)
    check(nums["pages"] == b._flow_rec["pages"] and m and int(m.group(1)) == nums["sheets"] and sides == 2 * nums["sheets"]
          and (nums["pages"] + nums["blanks"]) % nums["unit"] == 0,
          f"{lay.split(' -')[0]}: {nums['pages']} pages, {nums['sheets']} sheets ({sides} sides in the imposed file, "
          f"“{said[:60]}”), {nums['blanks']} blank page(s) to finish the last sheet")
    line = bf_flow.numbers_line(nums)
    check(f"{nums['pages']} pages" in line and (f"{nums['blanks']} blank page(s)" in line or not nums["blanks"]) and
          "spine about" in line, f"  the line: {line}")
    fill = [c for c in bf_flow.report(b._flow_rec, s) if c["key"] == "sheet_fill"]
    check((not nums["blanks"] and not fill) or (fill and f"{nums['pages'] % nums['unit']} page(s) fewer" in fill[0]["text"]),
          "  Sheet fill: how many pages fewer or more would need no blank pages")
flow_notes = [x for x in notes if x.startswith("Book flow:")]
check(flow_notes and "pages" in flow_notes[0], f"the printing notes have the Book flow lines ({len(flow_notes)})")

# ---------------------------------------------------------------- checks set off on purpose
print("== the checks a page design finds ==")
pic = io.BytesIO()
Image.new("RGB", (400, 300), (40, 90, 160)).save(pic, "PNG")
b = book_of(3, (8,), parts=True)
b.chapters[2].blocks.insert(2, K("image", image=pic.getvalue(), image_name="p.png"))
b.chapters[3].title = ("An Extraordinarily Long Title for a Chapter That Simply Will Not Fit in a Running Header at "
                       "All")
s = settings(running_heads=True)
W, H = 5.5 * 72, 8.5 * 72
odd = {"use": True, "bg": "", "items": [
    bd.new_item("number", size=60.0, text_mode="through_top", x=0.2, y=0.2, w=0.6, h=0.1),
    bd.new_item("text", text="{part}", size=9, x=0.1, y=0.02, w=0.8, h=0.03, on={k: True for k in bd.SHOW_ON}),
    bd.new_item("text", text="{chapter}", size=9, x=0.1, y=0.95, w=0.8, h=0.03),
    bd.new_item("box", x=0.3, y=0.3, w=0.3, h=0.2, color="#FF0000")]}
b.designs = {"page_odd": odd, "page_even": copy.deepcopy(odd)}
pp, made, notes = build(s, b)
rec = b._flow_rec
found = {c["key"]: c for c in bf_flow.report(rec, s)}
with pdfplumber.open(pp) as pdf:
    pic_pages = [i + 1 for i, pg in enumerate(pdf.pages) if pg.images]
check("over_pic" in found and set(found["over_pic"]["pages"]) & set(pic_pages),
      f"Number on a picture: the big number goes through the picture's page ({found.get('over_pic', {}).get('pages')}, "
      f"picture on {pic_pages})")
check("over_text" in found and len(found["over_text"]["pages"]) > 5, "Design item on the text: the box over the text")
first_part = min(rec["openers"])
check("field_empty" in found and any(p < first_part for p in found["field_empty"]["pages"]),
      "Field empty: {part} before the first part")
long_pages = [p for p in found.get("head_cut", {}).get("pages", [])]
check(long_pages and all(p >= rec["chapters"][-1] for p in long_pages),
      f"Header cut: the long chapter's pages ({long_pages})")
chap = {"use": True, "bg": "", "text_top": 0.35, "items": [bd.new_item("text", text="{chapter_title}", size=40,
                                                                          x=0.1, y=0.1, w=0.8, h=0.05)]}
b2 = book_of(3, (8,))
b2.chapters[1].title = "A Title Much Too Long for Its Box"
b2.designs = {"chapter": chap}
pp, made, notes = build(settings(), b2)
found = {c["key"]: c for c in bf_flow.report(b2._flow_rec, settings())}
check("title_shrunk" in found and rec and len(found["title_shrunk"]["pages"]) >= 1,
      f"Title made smaller: the chapter pages whose title was shrunk ({found.get('title_shrunk', {}).get('pages')})")

# ---------------------------------------------------------------- the measured checks, on records
print("== the measured checks ==")
lead = 14.0
pg = {}
for p in range(1, 21):
    pg[p] = (550.0, 61.0, 54.0, 288.0)          # (full pages: text from 550 down to 61)
pg[7] = (550.0, 550.0 - 2 * lead, 54.0, 288.0)  # a chapter's last page with 2 lines
pg[10] = (550.0, 61.0 + 3 * lead, 54.0, 288.0)  # a spread whose left page ends 3 lines higher
pg[14] = (550.0, 500.0, 54.0, 288.0)            # nearly empty (not a chapter end)
rec = {"pages": 20, "size": (396.0, 612.0), "lead": lead, "pg": pg, "pics": {}, "ladders": {5: 4, 6: 2},
       "items": {}, "openers": [3, 8, 16], "content": list(range(1, 21)), "planned": {}, "fullpage": [],
       "userblank": [], "body_start": 3, "chapters": [3, 8, 16], "dropped": [12], "area_bottom": 61.0}
found = {c["key"]: c for c in bf_flow.report(rec, settings())}
check(found.get("short_last", {}).get("pages") == [7], f"Short last page: page 7 (2 lines) "
                                                       f"({found.get('short_last', {}).get('pages')})")
check(found.get("uneven", {}).get("pages") == [10],
      f"Uneven spread: pages 10-11 (14-15 isn't one: 15 ends a chapter) ({found.get('uneven', {}).get('pages')})")
check(found.get("nearly_empty", {}).get("pages") == [14], "Nearly empty page: page 14")
check(found.get("ladder", {}).get("pages") == [5], "Hyphen ladder: 4 lines on page 5 (2 on page 6 aren't one)")
check(found.get("no_number", {}).get("pages") == [12], "Number left out: page 12")
prefs = {"on": {"uneven": False}, "th": {"short_last": 1, "ladder": 2, "nearly_empty": 5}}
found = {c["key"]: c for c in bf_flow.report(rec, settings(), prefs)}
check("uneven" not in found and "short_last" not in found and found["ladder"]["pages"] == [5, 6]
      and "nearly_empty" not in found, "the thresholds and turning a check off (the window's preferences)")
rec2 = dict(rec, pages=22)
txt = bf_flow.changes_text(rec, rec2, {"body_size": 11.0}, {"body_size": 11.5}, {"body_size": "Body size"})
check(txt.startswith("+2 page(s) since the last preview") and "Body size" in txt,
      f"since the last preview: the change in pages and the setting changed ({txt})")

if FAILS:
    print(f"\n{len(FAILS)} FAILED")
    for f_ in FAILS:
        print("  -", f_)
    sys.exit(1)
print("\nall passed")
