"""2.2.0: designed title page and contents page (bf_design, the page designer bf_ui_design).

Checked:
- nothing changes for a book without a design, or with a design that isn't chosen (same pages, same text, same
  drawing as with no design at all);
- a designed title page prints as designed: text boxes with {title} / {author} filled in from Book Details, a
  picture filling the whole page, a background colour; no page number on it; the rest of the book as before; the
  e-book, Word document and web page get it as a picture, the text file its words;
- a designed contents page: its list's page numbers are the pages the chapters really start on (the multi-pass
  typesetting), with leader dots and links to the chapters; Edit contents' changes (renamed, hidden, typed number)
  are used; a single entry box (number only); a long list continues on pages with the same design (every entry once,
  in order), or is made smaller to fit one page; text marked "only on the first page"; an entry's own look (no number,
  space above);
- projects keep the designs (pictures too), as format 2 only when a design is used; a book read again keeps them;
- with text flowing around the page numbers (BF-004) a designed page has no number and nothing is lost;
- the window: Book Structure's Automatic / Designed and the designer (adding text, a picture, a line, a box, a list
  and an entry; dragging and resizing on the page; undo / redo; duplicate, delete, order; the page's colour; Done
  and Cancel; it stays open, with its design, when the window is drawn again; a preview gives it the contents' page
  numbers; it fits a 1366 x 768 screen).
Run: python tests/test_designs_220.py"""
import copy
import io
import json
import os
import re
import sys
import tempfile
import time
import zipfile

try:
    sys.stdout.reconfigure(errors="backslashreplace")
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
TMP = tempfile.mkdtemp(prefix="bf_designs220_")
os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
FAILS = []


def check(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg, flush=True)
    if not ok:
        FAILS.append(msg)


import pdfplumber                                        # noqa: E402
from PIL import Image                                    # noqa: E402
import bf_core                                           # noqa: E402
import bf_design as bd                                   # noqa: E402
import bf_edit                                           # noqa: E402
import bf_matter                                         # noqa: E402
from bf_core import DEFAULTS, Block, Book, Chapter, apply_info  # noqa: E402
from bf_pdf import build_pdf                             # noqa: E402
from bf_build import run_build                           # noqa: E402

DIGEST = next(p for p in bf_core.PAGE_SIZES if "5.5" in p and "8.5" in p) if hasattr(bf_core, "PAGE_SIZES") else None


def settings(**kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="paste", toc=True, title_page=True,
             fmt_pdf=True, fmt_impose=False, fmt_cover=False, fmt_epub=False, fmt_docx=False, fmt_html=False,
             fmt_txt=False, title="The Lighthouse", author="A. Writer")
    if DIGEST:
        s["page_size"] = DIGEST
    s.update(kw)
    return s


def book(n, words=40):
    chs = [Chapter(f"Zt{i:03d} Chapter", blocks=[Block("para", text=f"Text of chapter {i}. " * words)])
           for i in range(1, n + 1)]
    return Book(title="Source title", author="", chapters=chs)


def picture(colour=(30, 60, 90), size=(300, 450)):
    b = io.BytesIO()
    Image.new("RGB", size, colour).save(b, "PNG")
    return b.getvalue()


def make(b, s, name):
    b = apply_info(copy.deepcopy(b), dict(s))
    path = os.path.join(TMP, name + ".pdf")
    logs = []
    build_pdf(b, dict(s), path, log=logs.append)
    return path, b, logs


def texts(path):
    with pdfplumber.open(path) as pdf:
        return [(p.extract_text() or "") for p in pdf.pages]


def drawing(path):
    import hashlib
    with pdfplumber.open(path) as pdf:
        return [hashlib.md5(json.dumps([(round(c["x0"], 1), round(c["top"], 1), c["text"]) for c in p.chars] +
                                       [(round(r["x0"], 1), round(r["top"], 1)) for r in p.rects]).encode()).hexdigest()
                for p in pdf.pages]


def starts(path):
    """chapter number -> the page number printed at the foot of the page it starts on."""
    out = {}
    with pdfplumber.open(path) as pdf:
        for i, pg in enumerate(pdf.pages):
            t = pg.extract_text() or ""
            m = re.search(r"^Zt(\d{3}) Chapter", t, re.M)
            if m and "Text of chapter" in t:
                foot = t.strip().split("\n")[-1].strip()
                out.setdefault(int(m.group(1)), foot)
    return out


# ============================================================================ 1. no design: as before
print("== no design ==")
S = settings()
B10 = book(10)
p0, _b, _l = make(B10, S, "plain")
b_off = copy.deepcopy(B10)
b_off.designs = {"title": dict(bd.empty(), items=[bd.new_item("text", text="UNUSED {title}")], use=False),
                 "contents": dict(bd.empty(), items=[bd.new_item("list")], use=False)}
p1, _b, _l = make(b_off, S, "kept_not_used")
check(texts(p0) == texts(p1) and drawing(p0) == drawing(p1),
      f"a design that isn't chosen changes nothing ({len(texts(p0))} pages, the same text and drawing)")
check("UNUSED" not in "".join(texts(p1)), "... and nothing of it is printed")
check(bd.in_use(B10, "title") is None and not bd.used_any(B10), "a book without designs has none in use")

# ============================================================================ 2. a designed title page
print("== designed title page ==")
bt = copy.deepcopy(B10)
bt.designs = {"title": {"use": True, "bg": "#F5EFE0", "items": [
    bd.new_item("picture", data=picture(), name="bg.png", fit="fill", x=0, y=0, w=1, h=1),
    bd.new_item("text", text="{title}", size=30, bold=True, color="#FFFFFF", y=0.3, h=0.12),
    bd.new_item("text", text="written by {author}", size=14, color="#FFEEAA", y=0.6, h=0.06)]}}
p2, b2, logs = make(bt, S, "title_designed")
t2, t0 = texts(p2), texts(p0)
check("The Lighthouse" in t2[0] and "written by A. Writer" in t2[0],
      f"the title page has the design's words with Book Details filled in ({t2[0][:60]!r})")
check(len(t2) == len(t0) and t2[1:] == t0[1:], "every other page is exactly as with the automatic title page")
with pdfplumber.open(p2) as pdf:
    pg = pdf.pages[0]
    imgs = pg.images
    check(bool(imgs) and imgs[0]["x0"] <= 0.5 and imgs[0]["x1"] >= pg.width - 0.5 and imgs[0]["top"] <= 0.5 and
          imgs[0]["bottom"] >= pg.height - 0.5, "its picture fills the whole page, edge to edge")
    check(not re.search(r"(?m)^\s*\d+\s*$", pg.extract_text() or ""), "no page number on it")
bt2 = copy.deepcopy(bt)
bt2.designs["title"]["items"] = []
p3, _b, _l = make(bt2, S, "title_empty")
check(len(texts(p3)) == len(t0) and texts(p3)[0].strip() == "", "a designed page with nothing on it is an empty title "
                                                                  "page (the rest as before)")
s_off = settings(title_page=False)
p4, _b, _l = make(bt, s_off, "title_off")
check("The Lighthouse" not in texts(p4)[0], "with the title page off, the design isn't printed either")
s_plate = settings(bookplate="On title page")
_p, _b, logs = make(bt, s_plate, "title_plate")
check(any("bookplate" in m and "designed" in m for m in logs), "the bookplate on a designed title page: the log says")

# (2.2.0) words longer than their box are printed smaller to fit it: nothing runs past the box's edge
long_words = "A very long subtitle that will not fit on one line of this narrow box at its size " * 2
bl = copy.deepcopy(B10)
bl.designs = {"title": {"use": True, "bg": "", "items": [
    bd.new_item("text", text=long_words.strip(), size=24, x=0.2, y=0.3, w=0.6, h=0.1)]}}
pl, _b, _l = make(bl, S, "title_small_box")
with pdfplumber.open(pl) as pdf:
    pg = pdf.pages[0]
    chars = [c for c in pg.chars if c["text"].strip()]
    top, bottom = 0.3 * pg.height, 0.4 * pg.height
    words_back = re.sub(r"\s+", "", "".join(c["text"] for c in chars))
check(chars and all(c["top"] >= top - 1 and c["bottom"] <= bottom + 1 for c in chars) and
      max(c["size"] for c in chars) < 24 and words_back == re.sub(r"\s+", "", long_words),
      f"words longer than their box print smaller, all of them inside the box ({max(c['size'] for c in chars):.1f} "
      "pt instead of 24)")
ok_fit = bd.fitted_text(bd.new_item("text", text="Short", size=20), 200, 100, bd.Fonts(S, ("Times-Roman",) * 4,
                        ("Times-Bold",) * 4, lambda m: None), {})
check(ok_fit[2] == 1.0, "words that fit keep their size")

# exports
s_all = settings(fmt_epub=True, fmt_docx=True, fmt_html=True, fmt_txt=True)
bx = apply_info(copy.deepcopy(bt), dict(s_all))
_f, made, _n = run_build(bx, dict(s_all), lambda *a: None)
epub = next(m for m in made if m.endswith(".epub"))
with zipfile.ZipFile(epub) as z:
    names = z.namelist()
    title_x = z.read("OEBPS/title.xhtml").decode("utf-8")
check("OEBPS/images/titlepage.png" in names and "titlepage.png" in title_x, "the e-book's title page is the design "
                                                                              "as a picture")
docx = next(m for m in made if m.endswith(".docx"))
with zipfile.ZipFile(docx) as z:
    media = [n for n in z.namelist() if n.startswith("word/media/")]
check(bool(media), f"the Word document has it as a picture ({media[:2]})")
html = open(next(m for m in made if m.endswith(".html")), encoding="utf-8").read()
check("data:image/png;base64," in html[:200000], "the web page has it as a picture")
txt = open(next(m for m in made if m.endswith(".txt")), encoding="utf-8").read()
check(txt.startswith("The Lighthouse\nwritten by A. Writer"), f"the text file starts with its words ({txt[:40]!r})")

# ============================================================================ 3. a designed contents page
print("== designed contents page ==")
bc = copy.deepcopy(B10)
bc.designs = {"contents": {"use": True, "bg": "", "items": [
    bd.new_item("text", text="What is inside", size=20, y=0.08, h=0.06, first_only=True),
    bd.new_item("list", x=0.15, y=0.2, w=0.7, h=0.7, size=11, leader="dots"),
    bd.new_item("entry", uid=bc.chapters[2].uid, show="number", x=0.8, y=0.92, w=0.1, h=0.04, size=10)]}}
p5, b5, logs5 = make(bc, S, "contents_designed")
t5 = texts(p5)
real = starts(p5)
cp = t5[1]
listed = {int(m.group(1)): m.group(2) for m in re.finditer(r"Zt(\d{3}) Chapter[ .]*?(\d+)\s*$", cp, re.M)}
check("What is inside" in cp and len(listed) == 10, f"the contents page is the design, with all 10 entries ({cp[:50]!r})")
check(listed == real, f"every page number is the page the chapter starts on ({sorted(listed.items())[:4]} / "
                      f"{sorted(real.items())[:4]})")
check(". . ." in cp, "leader dots between the words and the numbers")
check(re.search(r"(?m)^\s*" + re.escape(real[3]) + r"\s*$", cp) is not None,
      f"the single entry box shows chapter 3's page number ({real[3]})")
with pdfplumber.open(p5) as pdf:
    annots = pdf.pages[1].annots or []
check(len(annots) >= 10, f"each entry links to its chapter ({len(annots)} links)")
pa, _b, _l = make(B10, S, "contents_auto")
check(starts(pa) == real, "the chapters start on the same pages as with the automatic contents")
# Edit contents' changes
be = copy.deepcopy(bc)
be.toc = [{"uid": be.chapters[0].uid, "title": "Renamed first", "page": "", "show": True, "level": 1, "custom": False},
          {"uid": be.chapters[1].uid, "title": "", "page": "", "show": False, "level": 1, "custom": False},
          {"uid": be.chapters[4].uid, "title": "", "page": "99", "show": True, "level": 1, "custom": False}]
p6, _b, _l = make(be, S, "contents_edits")
cp6 = texts(p6)[1]
check("Renamed first" in cp6 and "Zt002" not in cp6 and re.search(r"Zt005 Chapter[ .]*99", cp6),
      "Edit contents' renamed, hidden and typed-number entries are used")
# continue / shrink
b40 = book(40, words=12)
lst = bd.new_item("list", x=0.15, y=0.2, w=0.7, h=0.3, size=11)
b40.designs = {"contents": {"use": True, "bg": "", "items": [
    bd.new_item("text", text="Inside", size=18, y=0.08, h=0.06, first_only=True), lst]}}
p7, _b, logs7 = make(b40, S, "contents_continue")
t7 = texts(p7)
cont = [t for t in t7 if re.search(r"Zt\d{3} Chapter[ .]+\d+\s*$", t, re.M) and "Text of chapter" not in t]
seen = [int(m.group(1)) for t in cont for m in re.finditer(r"Zt(\d{3}) Chapter", t)]
check(len(cont) > 1 and seen == list(range(1, 41)),
      f"a long list continues on {len(cont)} pages with the same design, every entry once and in order")
check("Inside" in cont[0] and all("Inside" not in t for t in cont[1:]), "'only on the first page' text is on the first")
check(any("continues on" in m for m in logs7), "the log says the list continues")
check(starts(p7) == {k: v for k, v in [(int(m.group(1)), m.group(2)) for t in cont
                                       for m in re.finditer(r"Zt(\d{3}) Chapter[ .]*?(\d+)\s*$", t, re.M)]},
      "... and its numbers are right on every page")
b40s = copy.deepcopy(b40)
b40s.designs["contents"]["items"][1].update(overflow="shrink", h=0.62)
p8, _b, logs8 = make(b40s, S, "contents_shrink")
t8 = texts(p8)
one = [t for t in t8 if "Zt040 Chapter" in t and "Text of chapter" not in t]
check(len(one) == 1 and len(re.findall(r"Zt\d{3} Chapter", one[0])) == 40 and "Zt001 Chapter" in one[0],
      "'smaller to fit': all 40 on one page")
check(any("smaller" in m for m in logs8), "the log says the type was made smaller")
b40t = copy.deepcopy(b40)
b40t.designs["contents"]["items"][1].update(overflow="shrink", h=0.08)
p8b, _b, _l = make(b40t, S, "contents_shrink_tiny")
seen8 = [int(m.group(1)) for t in texts(p8b) if "Text of chapter" not in t for m in re.finditer(r"Zt(\d{3}) Chapter", t)]
check(seen8 == list(range(1, 41)), "a box too small even at the smallest type: the entries continue, none is lost")
# an entry's own look
bo = copy.deepcopy(bc)
lst = bo.designs["contents"]["items"][1]
lst["over"] = {bo.chapters[0].uid: {"nonum": True}, bo.chapters[5].uid: {"space": 30}}
p9, _b, _l = make(bo, S, "contents_own")
cp9 = texts(p9)[1]
check(re.search(r"Zt001 Chapter\s*$", cp9, re.M) is not None, "an entry with 'no page number' has none")
with pdfplumber.open(p9) as pdf:
    w = pdf.pages[1].extract_words()
tops = {wd["text"]: wd["top"] for wd in w if wd["text"].startswith("Zt")}
with pdfplumber.open(p5) as pdf:
    w5 = pdf.pages[1].extract_words()
tops5 = {wd["text"]: wd["top"] for wd in w5 if wd["text"].startswith("Zt")}
gap9 = tops["Zt006"] - tops["Zt005"]
gap5 = tops5["Zt006"] - tops5["Zt005"]
check(abs(gap9 - gap5 - 30) < 1.5, f"'space above it' moves an entry down by its points ({gap9 - gap5:.1f} pt)")

# ============================================================================ 4. projects, reading again, BF-004
print("== projects ==")
pp = os.path.join(TMP, "p.bookforge")
bf_edit.save_project(pp, bt, S, "2.2.0")
d = json.load(open(pp, encoding="utf-8"))
b_back, _s = bf_edit.load_project(pp)
check(d["bookforge_project"] == 2 and b_back.designs == bt.designs,
      "a project keeps the design (its picture too), saved as format 2")
pq = os.path.join(TMP, "q.bookforge")
bf_edit.save_project(pq, B10, S, "2.2.0")
check(json.load(open(pq, encoding="utf-8"))["bookforge_project"] == 1, "a project without a design is still format 1")
b_q, _s = bf_edit.load_project(pq)
check(b_q.designs == {} and bd.in_use(b_q, "title") is None, "... and opens with no design")
keep = bf_matter.user_pages(bt)
fresh = book(10)
bf_matter.restore_user_pages(fresh, keep)
check(fresh.designs == bt.designs, "the source read again: the designs are kept")
print("== text flowing around the page number ==")
s_wrap = settings(pn_position=getattr(__import__("bf_folio"), "CUSTOM", "Custom position"), pn_custom_wrap=True)
both = copy.deepcopy(bt)
both.designs["contents"] = bc.designs["contents"]
try:
    p10, _b, logs10 = make(both, s_wrap, "wrap")
    t10 = texts(p10)
    check("The Lighthouse" in t10[0] and "What is inside" in t10[1], "designed pages with numbers in the text area")
    words_in = sum(t.count("Text of chapter") for t in t10)
    check(words_in == sum(t.count("Text of chapter") for t in texts(p0)), "... every sentence of the book is there")
except Exception as e:
    check(False, f"designed pages with numbers in the text area ({type(e).__name__}: {e})")

# ============================================================================ 5. the window
print("== the window ==")
import tkinter as tk                                     # noqa: E402
from tkinter import filedialog, messagebox               # noqa: E402
import BookForge as BF                                   # noqa: E402

ASK = {"yes": True}
messagebox.askyesno = lambda *a, **k: ASK["yes"]
messagebox.showinfo = lambda *a, **k: None
PIC = os.path.join(TMP, "pic.png")
open(PIC, "wb").write(picture((200, 30, 30)))
filedialog.askopenfilename = lambda *a, **k: PIC


def pump(app, t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.02)


def walk(w):
    for c in w.winfo_children():
        yield c
        yield from walk(c)


app = BF.App()
app.geometry("1440x900+0+0")
pump(app)
src = os.path.join(TMP, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    for n in range(1, 6):
        f.write(f"Chapter {n}: Part {n}\n\n" + ("The keeper climbed the stair while the sea rose. " * 40) + "\n\n")
app.var("source_path").set(src)
app.book = None
app.scan(force=True)
end = time.time() + 60
while time.time() < end and (app.book is None or app.busy):
    app.update()
    time.sleep(0.05)
front = next(i for i, t in enumerate(BF.th.TABS) if t[0] == "front")
app.shelf.select(front)
pump(app, 0.6)
dv = app.design_vars
check(dv["title"].get() == "auto" and dv["contents"].get() == "auto", "Book Structure: both pages Automatic at first")
app.var("title").set("The Remarkably Long and Winding Story of the Lighthouse Clockmaker and Her Steps")
app.var("author").set("A. Writer")
pump(app, 0.2)
dv["title"].set("designed")
app._design_chosen("title")
pump(app, 1.0)
dw = app.design_win
check(dw is not None and dw.alive() and dw.key == "title", "choosing Designed opens the designer")
check(len(dw.design["items"]) >= 1 and any("{title}" in (it.get("text") or "") for it in dw.design["items"]),
      "it starts from the automatic page (its lines as boxes with {title}...)")
check(all(bd.text_height(it, dw.W, dw.H, dw.fonts, dw.fields())[0] <=
          bd.text_height(it, dw.W, dw.H, dw.fonts, dw.fields())[1] + 0.6
          for it in dw.design["items"] if it["kind"] == "text"), "... each of its boxes big enough for its words")
tx = sorted((it for it in dw.design["items"] if it["kind"] == "text"), key=lambda it: it["y"])
check(all(a["y"] + a["h"] <= b["y"] + 1e-6 for a, b in zip(tx, tx[1:])), "... and none lands on another")
n0 = len(dw.design["items"])
dw.add_text()
dw.add_line()
dw.add_box()
dw.add_picture()
pump(app, 0.5)
check(len(dw.design["items"]) == n0 + 4 and dw.item()["kind"] == "picture" and dw.item()["data"],
      "adding text, a line, a box and a picture")
pic = dw.item()
x0, y0 = pic["x"], pic["y"]
a, b, c, d_ = dw.item_px(pic)
cx, cy = int((a + c) / 2), int((b + d_) / 2)
dw.cv.event_generate("<Button-1>", x=cx, y=cy)
for k in range(1, 6):
    dw.cv.event_generate("<B1-Motion>", x=cx + 8 * k, y=cy + 6 * k)
dw.cv.event_generate("<ButtonRelease-1>", x=cx + 40, y=cy + 30)
pump(app, 0.4)
check(dw.item()["x"] > x0 and dw.item()["y"] > y0, f"dragging moves it ({x0:.3f} -> {dw.item()['x']:.3f})")
w0 = dw.item()["w"]
a, b, c, d_ = dw.item_px(dw.item())
dw.cv.event_generate("<Button-1>", x=int(c), y=int((b + d_) / 2))
for k in range(1, 4):
    dw.cv.event_generate("<B1-Motion>", x=int(c) + 10 * k, y=int((b + d_) / 2))
dw.cv.event_generate("<ButtonRelease-1>", x=int(c) + 30, y=int((b + d_) / 2))
pump(app, 0.4)
check(dw.item()["w"] > w0, "dragging the right handle makes it wider")
dw.undo()
pump(app, 0.2)
check(abs(dw.item()["w"] - w0) < 1e-6, "Undo takes the resize back")
dw.redo()
pump(app, 0.2)
check(dw.item()["w"] > w0, "Redo puts it back")
dw.fill_page()
pump(app, 0.3)
check(dw.item()["x"] == 0 and dw.item()["w"] == 1 and dw.item()["fit"] == "fill", "Fill the whole page")
dw.restack("back")
check(dw.design["items"][0] is dw.item(), "To back puts it under everything")
dw.duplicate()
n1 = len(dw.design["items"])
dw.delete_item()
check(len(dw.design["items"]) == n1 - 1, "Duplicate and Delete")
dw.cv.focus_set()
dw.select(dw.design["items"][-1]["id"])
xx = dw.item()["x"]
dw.nudge((1, 0), 10)
check(abs(dw.item()["x"] - xx - 10 / dw.W) < 1e-6, "the arrow keys move it (10 pt with Shift)")
# (2.2.0) a text box grows to fit its words
dw.add_text()
tb = dw.item()
h0, u0 = tb["h"], len(dw.undo_stack)
dw._set(tb, "text", "A title long enough to need several lines in this box once it is written out in full, " * 3)
pump(app, 0.3)
need, have = bd.text_height(tb, dw.W, dw.H, dw.fonts, dw.fields())
check(tb["h"] > h0 and need <= have + 0.6, f"typing more words makes the box taller to fit them ({h0:.3f} -> "
                                           f"{tb['h']:.3f} of the page)")
h1 = tb["h"]
dw._set(tb, "size", 40.0)
pump(app, 0.3)
need, have = bd.text_height(tb, dw.W, dw.H, dw.fonts, dw.fields())
check(tb["h"] > h1 and need <= have + 0.6 and tb["y"] + tb["h"] <= 1.0 + 1e-6,
      "a bigger size too, and the box stays on the page")
dw.undo()
check(abs(dw.item(tb["id"])["h"] - h1) < 1e-9 and dw.item(tb["id"])["size"] != 40.0,
      "Undo takes back the size and the box's growth together")
tb = dw.item(tb["id"])
dw._set(tb, "h", 0.03)
pump(app, 0.3)
check(tb["h"] == 0.03 and "print smaller" in str(dw.msg.cget("text")),
      "a box made smaller than its words by you keeps its size; the words print smaller (the designer says so)")
low = bd.new_item("text", text="Words at the foot of the page that need a second line here", size=22, x=0.1,
                  y=0.93, w=0.5, h=0.05)
dw.add(low)
dw._set(low, "size", 26.0)
check(low["y"] + low["h"] <= 1.0 + 1e-6 and low["y"] < 0.93, "at the foot of the page the box grows upwards")
dw.delete_item()
dw.select(tb["id"])
dw.delete_item()
dw.select(None)
dw._set(None, "bg", "#112233")
pump(app, 0.4)
check(dw.design["bg"] == "#112233", "the page's background colour")
app.toggle_dark()
pump(app, 1.5)
check(app.design_win is dw and dw.alive() and dw.design["bg"] == "#112233",
      "the designer stays open with its design when the window is drawn again (light / dark)")
dw.done()
pump(app, 0.5)
check(app.design_win is None and bd.in_use(app.book, "title") is not None and app.book.designs["title"]["bg"] == "#112233",
      "Done: the book has the design, chosen")
check(app.design_vars["title"].get() == "designed" and app.unsaved, "Book Structure says Designed; the book is unsaved")
app.design_vars["title"].set("auto")
app._design_chosen("title")
check(bd.in_use(app.book, "title") is None and app.book.designs["title"]["items"],
      "Automatic again: the design is kept, not used")
app.design_page("title")
pump(app, 0.8)
dw = app.design_win
dw.clear_page()
check(dw.design["items"] == [], "Clear the page")
ASK["yes"] = True
dw.cancel()
pump(app, 0.3)
check(app.design_win is None and app.book.designs["title"]["items"], "Cancel leaves the book's design as it was")
# the contents designer
app.design_page("contents")
pump(app, 1.0)
dw = app.design_win
check(any(it["kind"] == "list" for it in dw.design["items"]), "the contents designer starts with a list")
lst = next(it for it in dw.design["items"] if it["kind"] == "list")
dw.add_list()
check(dw.sel == lst["id"] and sum(it["kind"] == "list" for it in dw.design["items"]) == 1,
      "Add contents list when there is one: it is chosen")
uid = dw.entries[1]["uid"]
dw.add_entry(uid)
check(dw.item()["kind"] == "entry" and dw.item()["uid"] == uid, "Add one entry")
dw.select(lst["id"])
pump(app, 0.3)
own = [w for w in walk(dw.props.inner) if isinstance(w, tk.Label) and "own look" in str(w.cget("text"))]
check(bool(own), "the list has 'One entry's own look'")
dw.done()
pump(app, 0.5)
check(bd.in_use(app.book, "contents") is not None, "the contents page is designed")
# a preview gives the designer its page numbers (the preview typesets a copy of the book: the window keeps them)
app.design_page("contents")
pump(app, 0.6)
dw = app.design_win
had = dict(dw.labels)
app.preview_book()
end = time.time() + 240
while time.time() < end and (app.busy or getattr(app, "preview_win", None) is None):
    app.update()
    time.sleep(0.05)
pump(app, 0.8)
uids = [e["uid"] for e in dw.entries]
check(dw.alive() and uids and all(str(dw.labels.get(u) or "").strip() for u in uids) and
      "first preview" not in str(dw.msg.cget("text")),
      f"after a preview the open designer shows the page numbers ({len(had)} before, "
      f"{sum(1 for u in uids if dw.labels.get(u))}/{len(uids)} after)")
dw.close()
pump(app, 0.3)
app.design_page("contents")
pump(app, 0.6)
check(all(app.design_win.labels.get(u) for u in uids), "... and when it is opened again")
app.design_win.close()
try:
    app.preview_win.w.destroy()
except Exception:
    pass
pump(app, 0.3)
app.destroy()

# ---------------------------------------------------------------- a small screen
real_w, real_h = tk.Misc.winfo_screenwidth, tk.Misc.winfo_screenheight
BF.App.winfo_screenwidth = lambda self: 1366
BF.App.winfo_screenheight = lambda self: 768
app = BF.App()
pump(app)
app.var("source_path").set(src)
app.book = None
app.scan(force=True)
end = time.time() + 60
while time.time() < end and (app.book is None or app.busy):
    app.update()
    time.sleep(0.05)
app.design_page("contents")
pump(app, 1.0)
dw = app.design_win
dw.win.update_idletasks()
check(dw.win.winfo_width() <= 1366 - 16 and dw.win.winfo_height() <= 768 - 60,
      f"the designer fits a 1366 x 768 screen ({dw.win.winfo_width()} x {dw.win.winfo_height()})")
dw.close()
app.destroy()
BF.App.winfo_screenwidth, BF.App.winfo_screenheight = real_w, real_h

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
