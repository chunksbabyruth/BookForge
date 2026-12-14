"""Single pages: a page's own changes on top of its design, found again by what the page holds (2.6.0, GitHub issue
#11; plain Python - run: python tests/test_single_pages_260.py).

With page designs, every page gets an anchor while it is typeset (bf_pdf.BookDoc._page_anchor): the 8 words after its
first word in its chapter (the nth such page), a chapter's first page by its chapter, a page without words as the nth
page after one with words. A change (book.designs["changes"]) is used on the page with its anchor - never by its page
number - and only on the side (odd / even) it was made on; otherwise it isn't used and is reported (bf_pdf.
change_status, the printing notes). Checked: the anchors' words are the words each page really starts with; a change
hides, moves, restyles and adds items on its page only; after a reflow it follows its words ("moved"), is left out
on the other side ("side") or when its words start no page ("lost", with the page that holds them); chapter title
pages by their chapter; repeated lines (nth); chapter-wide changes; "nothing on this page"; the page's design is in a
form of its own (the designer shows the page without it); 200 reflows never put a change on another page; books
without page designs are unchanged. Nothing needs the internet.
"""
import copy
import os
import random
import re
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, APP)
TMP = tempfile.mkdtemp(prefix="bf_single_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"

import pdfplumber                                                     # noqa: E402

import bf_design as bd                                                # noqa: E402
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


def write_book(path, chapters=3, paras=14):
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
W, H = 5.5 * 72, 8.5 * 72


def settings(**kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="file", source_path=SRC,
             fmt_pdf=True, fmt_impose=False, fmt_cover=False, fmt_epub=False, fmt_docx=False, fmt_html=False,
             fmt_txt=False, page_size="Custom", custom_w=5.5, custom_h=8.5, pn_style="Plain")
    s.update(kw)
    return s


def build(s, book):
    logs = []
    _folder, made, notes = run_build(book, s, logs.append)
    pp = next(m for m in made if m.endswith("Print.pdf"))
    return pp, notes, logs


def number(cx, cy, **kw):
    return bd.new_item("number", **dict({"size": 10.0, "x": cx - 0.1, "y": cy - 0.025, "w": 0.2, "h": 0.05,
                                         "text_mode": "through_top"}, **kw))


ODD_NUM = number(0.5, 0.95, id="numodd")
EVEN_NUM = number(0.5, 0.95, id="numeven")


def designed(book, changes=(), chapter=None):
    b = copy.deepcopy(book)
    b.designs = {"page_odd": {"use": True, "bg": "", "items": [dict(ODD_NUM)]},
                 "page_even": {"bg": "", "items": [dict(EVEN_NUM)]},
                 "changes": copy.deepcopy(list(changes))}
    if chapter is not None:
        b.designs["chapter"] = dict({"use": True, "bg": "", "text_top": 0.4, "mirror_even": True}, **chapter)
    return b


def pages_text(pp):
    """[(page words in the text area, the words in the bottom margin, every word), ...]"""
    out = []
    with pdfplumber.open(pp) as pdf:
        for pg in pdf.pages:
            ws = pg.extract_words()
            body = [w["text"] for w in ws if 45 < w["top"] < pg.height - 48]
            foot = [w["text"] for w in ws if w["top"] >= pg.height - 48]
            out.append((body, foot, [w["text"] for w in ws]))
    return out


def starts_with(body, a):
    """Does a page whose words are body start (after its first word) with anchor a's key?"""
    return bd.norm_text(" ".join(body[1:])).startswith(a["key"])


def change(a, side, cid, items=None, added=None, **kw):
    return dict({"id": cid, "scope": "page", "anchor": dict(a, side=side), "items": items or {},
                 "added": added or [], "bg": None, "nothing": False, "lines": 0}, **kw)


def mark(text):
    return bd.new_item("text", text=text, x=0.1, y=0.02, w=0.8, h=0.04, size=9.0, on={k: True for k in bd.SHOW_ON})


def mark_pages(pages, word):
    return [i + 1 for i, (_b, _f, ws) in enumerate(pages) if word in ws]


# ---------------------------------------------------------------- 1. the anchors are the pages' own first words
print("== anchors ==")
for name, kw in (("justified, hyphenated", {"hyphenate": True}), ("left-aligned", {"align": "Left"}),
                 ("drop capitals", {"drop_cap": True}), ("bigger type, Right-hand page starts",
                                                         {"body_size": 13.0, "chapter_start": "Right-hand page"})):
    s = settings(**kw)
    book = designed(apply_info(load_book(s), s))
    pp, _n, _l = build(s, book)
    pages = pages_text(pp)
    anc = book._page_anchors
    words = [p for p, a in anc.items() if a["kind"] == "words"]
    good = [p for p in words if starts_with(pages[p - 1][0], anc[p])]
    chap = [p for p, a in anc.items() if a["kind"] == "chapter"]
    chap_ok = all(any(w.startswith("Chapter") for w in pages[p - 1][2][:3]) or anc[p]["uid"] == "#toc" for p in chap)
    check(len(words) > 15 and len(good) == len(words) and len(chap) >= 3 and chap_ok and len(anc) == len(pages),
          f"{name}: {len(good)} of {len(words)} pages start with their anchor's words; {len(chap)} pages by their "
          f"section (chapters, contents); every page has an anchor")
s0 = settings(hyphenate=True)
BOOK = apply_info(load_book(s0), s0)
b0 = designed(BOOK)
PP0, _n, _l = build(s0, b0)
P0 = pages_text(PP0)
ANC = b0._page_anchors
check(b0._change_status == {} and not any("Single pages" in str(x) for x in _n),
      "no changes: no statuses, nothing in the notes")

# ---------------------------------------------------------------- 2. a page's own change
print("== one page's changes ==")
wp = [p for p, a in ANC.items() if a["kind"] == "words" and p > 4]
p_odd = next(p for p in wp if p % 2 == 1)
p_even = next(p for p in wp if p % 2 == 0)
chs = [change(ANC[p_odd], "odd", "c1", items={"numodd": {"hidden": True}}, added=[mark("MARKONE")],
              was={"page": p_odd, "label": str(p_odd)}),
       change(ANC[p_even], "even", "c2", items={"numeven": {"x": 0.05, "size": 16.0}},
              was={"page": p_even, "label": str(p_even)})]
b1 = designed(BOOK, chs)
pp, notes, _l = build(s0, b1)
P1 = pages_text(pp)
st = b1._change_status
check(st.get("c1", {}).get("state") == "on" and st["c1"].get("page") == p_odd and
      st.get("c2", {}).get("state") == "on", f"both changes found on their pages ({p_odd}, {p_even}): {st}")
check(mark_pages(P1, "MARKONE") == [p_odd], f"the added text only on page {p_odd}: {mark_pages(P1, 'MARKONE')}")
nums = {i + 1: f for i, (_b, f, _w) in enumerate(P1)}
check(not nums[p_odd] and all(nums[p] for p in range(5, len(P1) + 1) if p != p_odd and P1[p - 1][0]),
      f"page {p_odd} has no number; the other text pages keep theirs")
with pdfplumber.open(pp) as pdf:
    pe = pdf.pages[p_even - 1]
    nw = [w for w in pe.extract_words() if w["top"] >= pe.height - 48]
    po = pdf.pages[p_even + 1 - 1]
    nw2 = [w for w in po.extract_words() if w["top"] >= po.height - 48]
check(nw and nw[0]["x0"] < W * 0.2 and abs(nw[0]["bottom"] - nw[0]["top"]) > 13 and nw2 and nw2[0]["x0"] > W * 0.35,
      f"page {p_even}'s number moved and bigger there only")
check(P1[p_odd - 1][0] == P0[p_odd - 1][0], "the page's text is the same (its number goes through the text: nothing "
                                            "moves)")

# ---------------------------------------------------------------- 3. the design apart from the text (a form)
print("== the design in a form of its own ==")
from pypdf import PdfReader                                           # noqa: E402
r = PdfReader(pp)
pg = r.pages[p_even - 1]
data = pg.get_contents().get_data().decode("latin-1")
check(f"/FormXob.bfdf{p_even} Do" in data, "the page draws its design as a form (FormXob.bfdf<page>)")

# ---------------------------------------------------------------- 4. after a reflow
print("== after the book reflows ==")
# two pages more before: the change follows its words to another page on the same side
blank2 = settings(hyphenate=True, blank_pages_start=2)
b2 = designed(apply_info(load_book(blank2), blank2), chs)
pp, notes, _l = build(blank2, b2)
P2 = pages_text(pp)
st = b2._change_status
check(st["c1"]["state"] == "moved" and st["c1"]["page"] == p_odd + 2 and mark_pages(P2, "MARKONE") == [p_odd + 2]
      and starts_with(P2[p_odd + 1][0], ANC[p_odd]),
      f"two blank pages before the book: the change moved with its words to page {p_odd + 2} ({st['c1']})")
# one page more: its words start a page on the other side - not used, reported
blank1 = settings(hyphenate=True, blank_pages_start=1)
b3 = designed(apply_info(load_book(blank1), blank1), chs)
pp, notes, logs = build(blank1, b3)
P3 = pages_text(pp)
st = b3._change_status
check(st["c1"]["state"] == "side" and st["c1"]["page"] == p_odd + 1 and not mark_pages(P3, "MARKONE"),
      f"one blank page before: its words start an even page now: not used ({st['c1']})")
check(any("other side" in str(n) for n in notes), "the printing notes say a change isn't used (other side)")
# its words don't start a page now: lost, with the page that holds them
s_big = settings(hyphenate=True, body_size=11.5)
b4 = designed(apply_info(load_book(s_big), s_big), chs)
pp, notes, _l = build(s_big, b4)
P4 = pages_text(pp)
st = b4._change_status
holds = st["c1"].get("suggest")
key = ANC[p_odd]["key"]
ok_hold = holds is not None and key in bd.norm_text(" ".join(P4[holds - 1][2]) + " " + " ".join(P4[holds][2]))
moved_ok = st["c1"]["state"] in ("moved", "on") and starts_with(P4[st["c1"]["page"] - 1][0], ANC[p_odd])
check((st["c1"]["state"] == "lost" and ok_hold and not mark_pages(P4, "MARKONE")) or moved_ok,
      f"bigger type: lost with the page that holds its words, or found by its words ({st['c1']})")
check(st["c1"]["state"] != "lost" or any("no page starts" in str(n) for n in notes),
      "the printing notes say a change isn't used (its words start no page)")

# ---------------------------------------------------------------- 5. chapter title pages, by their chapter
print("== chapter title pages ==")
chap_des = {"items": [bd.new_item("text", text="{chapter_title}", id="ctitle", x=0.1, y=0.15, w=0.8, h=0.08,
                                  size=22.0), number(0.5, 0.95, id="cnum")]}
b5 = designed(BOOK, chapter=chap_des)
pp, _n, _l = build(s0, b5)
cp = sorted(p for p, a in b5._page_anchors.items() if a["kind"] == "chapter" and a.get("designed"))
check(len(cp) == 3, f"three designed chapter title pages, by their chapter: {cp}")
second = cp[1]
a2 = b5._page_anchors[second]
side2 = "odd" if second % 2 else "even"
chc = [change(a2, side2, "cc", items={"ctitle": {"size": 30.0, "color": "#AA0000"}}, added=[mark("CHAPMARK")],
              was={"page": second, "label": str(second)})]
s_big2 = settings(hyphenate=True, body_size=12.5)
b6 = designed(apply_info(load_book(s_big2), s_big2), chc, chapter=chap_des)
pp, _n, _l = build(s_big2, b6)
P6 = pages_text(pp)
st = b6._change_status["cc"]
cp6 = sorted(p for p, a in b6._page_anchors.items() if a["kind"] == "chapter" and a.get("designed"))
same_side = (cp6[1] % 2) == (second % 2)
check((st["state"] in ("on", "moved") and mark_pages(P6, "CHAPMARK") == [cp6[1]]) if same_side else
      (st["state"] == "side" and not mark_pages(P6, "CHAPMARK")),
      f"bigger type: the second chapter's page change stays with its chapter (page {second} -> {cp6[1]}: {st})")

# ---------------------------------------------------------------- 6. nothing on this page, chapter-wide changes
print("== nothing on this page, the odd pages of one chapter ==")
nth = change(ANC[p_odd], "odd", "n1", nothing=True, was={"page": p_odd})
cw = {"id": "cw", "scope": "chapter", "anchor": {"kind": "chapter_pages", "uid": ANC[p_odd]["uid"], "side": "odd"},
      "items": {}, "added": [mark("CHAPTERWIDE")], "bg": None}
b7 = designed(BOOK, [nth, cw])
pp, _n, _l = build(s0, b7)
P7 = pages_text(pp)
st = b7._change_status
in_ch = sorted(p for p, a in b7._page_anchors.items() if a.get("uid") == ANC[p_odd]["uid"] and p % 2 == 1)
got = mark_pages(P7, "CHAPTERWIDE")
check(not P7[p_odd - 1][1] and "CHAPTERWIDE" not in P7[p_odd - 1][2],
      f"Nothing on this page: page {p_odd} has no number and nothing of its design (its chapter-wide change too)")
check(st["cw"]["state"] == "chapter" and set(got) == set(in_ch) - {p_odd} and got,
      f"the odd pages of one chapter: {got} (its odd pages {in_ch}, but the page with nothing on it)")

# ---------------------------------------------------------------- 7. pages starting with the same words (nth)
print("== repeated words ==")
import io                                                             # noqa: E402
from PIL import Image                                                 # noqa: E402
from bf_core import Block                                             # noqa: E402
buf = io.BytesIO()
Image.new("RGB", (300, 200), (40, 90, 160)).save(buf, "PNG")
PIC = buf.getvalue()
REFRAIN = "refrain " + " ".join(WORDS * 3)


def with_refrain(book):
    """Chapter 2 gets two pictures on pages of their own, each followed by the same paragraph: two pages of one
    chapter that start with the same words."""
    b = copy.deepcopy(book)
    ch = [c for c in b.chapters if c.level != 0][1]
    for at in (8, 3):
        ch.blocks[at:at] = [Block("image", image=PIC, image_name="p.png", img_place="page"), Block("para", REFRAIN)]
    return b


sr = settings(hyphenate=False)
br = designed(with_refrain(apply_info(load_book(sr), sr)))
pp, _n, _l = build(sr, br)
ar = br._page_anchors
rep = sorted(p for p, a in ar.items() if a["kind"] == "words" and a["key"] == bd.anchor_words(REFRAIN)[1])
by_key = {}
for p, a in ar.items():
    if a["kind"] == "words":
        by_key.setdefault((a["uid"], a["key"]), []).append(a["nth"])
dup = [k for k, v in by_key.items() if len(v) > 1]
check(len(rep) >= 2 and dup and all(sorted(by_key[k]) == list(range(len(by_key[k]))) for k in dup),
      f"pages starting with the same words in a chapter are told apart by nth (pages {rep})")
if len(rep) >= 2:
    p2 = rep[1]
    br2 = designed(with_refrain(apply_info(load_book(sr), sr)), [change(ar[p2], "odd" if p2 % 2 else "even", "r2",
                                                         added=[mark("SECONDREFRAIN")], was={"page": p2})])
    pp, _n, _l = build(sr, br2)
    check(mark_pages(pages_text(pp), "SECONDREFRAIN") == [p2], f"a change on the second such page is used there only "
                                                                f"(page {p2})")

# ---------------------------------------------------------------- 8. flow fixes
print("== flow fixes ==")


def text_lines(pp):
    """[(the number of text lines, the words in order)] of each page: everything but the page number."""
    out = []
    with pdfplumber.open(pp) as pdf:
        for pg in pdf.pages:
            ws = [w for w in pg.extract_words() if w["top"] > 30 and not (w["top"] > pg.height - 40 and
                                                                         w["text"].isdigit())]
            out.append((len({round(w["top"]) for w in ws}), [w["text"] for w in ws]))
    return out


L0 = text_lines(PP0)
def words_of(L):
    return [w for _n, ws in L for w in ws if not w.isdigit()]     # (the contents' page numbers follow the book)


ALL0 = words_of(L0)
pf = next(p for p in wp if p % 2 == 1 and p > 6)
for n in (1, -1, 2, -2, 3):
    b = designed(BOOK, [change(ANC[pf], "odd", "L", lines=n, was={"page": pf})])
    pp, _n, _l = build(s0, b)
    L1 = text_lines(pp)
    want = max(-2, min(2, n))
    check(L1[pf - 1][0] == L0[pf - 1][0] + want and L1[2:pf - 1] == L0[2:pf - 1] and words_of(L1) == ALL0,
          f"page {pf} {n:+d} line(s): {L0[pf - 1][0]} -> {L1[pf - 1][0]} lines (at most 2 either way); the pages "
          f"before unchanged; every word once, in order")
sp = [change(ANC[pf - 1], "even", "S1", spread_lines=1, was={"page": pf - 1})]     # (kept on the left page)
b = designed(BOOK, sp)
pp, _n, _l = build(s0, b)
L1 = text_lines(pp)
check(L1[pf - 2][0] == L0[pf - 2][0] + 1 and L1[pf - 1][0] == L0[pf - 1][0] + 1 and words_of(L1) == ALL0,
      f"the spread {pf - 1}-{pf} one line long (kept on its left page): both pages, level")
check(b._flow_rec.get("changed") == [pf - 1, pf], "Book flow knows the changed pages (the strip marks them)")
# a new page before a paragraph
bp = copy.deepcopy(BOOK)
chap = [c for c in bp.chapters if c.level != 0][1]
k = 5
chap.blocks[k].page_before = True
check(bd.project_format(bp) == 3, "a paragraph that starts a new page: project format 3 (an older BookForge says the "
                                  "project is newer)")
pp, _n, _l = build(s0, bp)
Lb = text_lines(pp)
first = bd.norm_text(bf_pdf.plain(chap.blocks[k].text))[:30]
starts = [i + 1 for i, (_n, ws) in enumerate(Lb) if bd.norm_text(" ".join(ws)).startswith(first)]
check(len(starts) == 1 and words_of(Lb) == ALL0, f"Start a new page before this paragraph: it "
                                                                     f"starts page {starts}; every word once, in order")
s_doc = settings(hyphenate=True, fmt_pdf=False, fmt_docx=True, fmt_html=True)
_f, made, _n = run_build(bp, s_doc, lambda m: None)
docx = next(m for m in made if m.endswith(".docx"))
import zipfile                                                        # noqa: E402
xml = zipfile.ZipFile(docx).read("word/document.xml").decode("utf-8")
htm = next((m for m in made if m.endswith((".html", ".htm"))), None)
check(xml.count("pageBreakBefore") >= 1 and (htm is None or "break-before:page" in open(htm, encoding="utf-8").read()),
      "the Word file breaks the page before it too (and the web page's CSS)")

# ---------------------------------------------------------------- 9. 200 reflows: never on another page
print("== 200 reflows ==")
rnd = random.Random(2600)
t0 = time.time()
targets = [p for p in wp if p > 5][:6]
chs8 = [change(ANC[p], "odd" if p % 2 else "even", f"r{p}", added=[mark(f"PG{p}MARK")], was={"page": p})
        for p in targets]
wrong, used, side_n, lost_n, n = [], 0, 0, 0, 0
REFLOWS = int(os.environ.get("BF_REFLOWS", "200"))
for i in range(REFLOWS):
    kw = {"hyphenate": True, "blank_pages_start": rnd.choice((0, 1, 2, 3))}
    if rnd.random() < 0.5:                     # (half: the whole book reflows too)
        kw.update({"hyphenate": rnd.random() < 0.7, "body_size": round(rnd.uniform(10.0, 12.0), 2),
                   "line_spacing": round(rnd.uniform(1.2, 1.45), 3), "margin_top": round(rnd.uniform(0.6, 0.9), 2),
                   "margin_bottom": round(rnd.uniform(0.6, 0.9), 2),
                   "align": rnd.choice(("Justified", "Justified", "Left"))})
    s = settings(**kw)
    b = designed(apply_info(load_book(s), s), chs8)
    pp, _n, _l = build(s, b)
    pages = pages_text(pp)
    n += 1
    for c in chs8:
        st = b._change_status[c["id"]]
        got = mark_pages(pages, c["added"][0]["text"])
        if st["state"] in ("on", "moved"):
            used += 1
            p = st["page"]
            if got != [p] or not starts_with(pages[p - 1][0], c["anchor"]) or (p % 2 == 1) != (c["anchor"]["side"]
                                                                                              == "odd"):
                wrong.append((i, c["id"], st, got))
        else:
            side_n += st["state"] == "side"
            lost_n += st["state"] == "lost"
            if got:
                wrong.append((i, c["id"], st, got))
check(n == REFLOWS and not wrong and used >= REFLOWS and (side_n and lost_n or REFLOWS < 20),
      f"{n} reflows x {len(chs8)} changes: used {used} times, each on a page starting with its words on its side; "
      f"{side_n} on the other side and {lost_n} lost were left out; never on another page "
      f"({time.time() - t0:.0f} s) {wrong[:3]}")

# ---------------------------------------------------------------- 10. books without page designs
print("== without page designs ==")
b9 = copy.deepcopy(BOOK)
b9.designs = {"changes": copy.deepcopy(chs)}
pp, _n, _l = build(s0, b9)
check(getattr(b9, "_page_anchors", None) == {} and getattr(b9, "_change_status", None) == {} and
      not mark_pages(pages_text(pp), "MARKONE"),
      "Automatic pages: no anchors, the changes aren't used (they are for designed pages)")
check(bf_pdf.BookDoc._anchors_on is False, "BookDoc works out no anchors unless build_pdf asks")

print()
print(f"{len(FAILS)} failure(s)" if FAILS else "all passed")
sys.exit(1 if FAILS else 0)
