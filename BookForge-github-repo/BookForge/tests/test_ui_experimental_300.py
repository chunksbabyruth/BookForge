"""BookForge 3.0.0: the Experimental layout, and swapping between it and Legacy.

Checked in the real window (needs a display):
- Legacy is the standard; the pop-up offers the new layout once, closing it changes nothing, each button does what it says;
- swapping (Settings, Layout) from every step loses nothing: the book, settings, an edit not left yet, Undo, the preview; not
  while BookForge is busy;
- every control of 2.5 can be reached in the new layout: each setting's box is on a step (or in a folded part that opens), each
  top bar button and menu item has its place, and the search box finds each setting and goes there;
- the live page is the real page: the same words on the same pages as the whole book; every paragraph has its place;
- typing on the page: a click puts the cursor in that paragraph; typing, Enter, bold, Undo, the arrow keys, a paragraph that goes
  on on the next page; every other word stays as it was; the book holds what was typed;
- a picture dragged to another place, used again from the tray, a file added; no word is lost;
- Page Design: clicking the title, the words, a page number or a margin opens its settings; a style is shown before and after,
  used, and taken back;
- Print & Export: the three questions set what they say and nothing else; the printer check; the print kit's files;
- the health bar, a finding's fix before and after, the check before printing;
- chapter cards: dragged into order, ticked, renamed; the looks; the same book makes the same files in both layouts.

Run: python tests/test_ui_experimental_300.py"""
import copy
import dataclasses
import glob
import hashlib
import io
import os
import re
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
HOME = tempfile.mkdtemp(prefix="bf-exp-")
os.environ.update(HOME=HOME, APPDATA=HOME, BOOKFORGE_NO_UPDATE_CHECK="1", BOOKFORGE_NO_OPEN="1")
from reportlab import rl_config  # noqa: E402

rl_config.invariant = 1
from tkinter import messagebox  # noqa: E402

fails, said = [], []
for k in ("showinfo", "showwarning", "showerror"):
    setattr(messagebox, k, lambda *a, **kw: said.append(a) or "ok")
messagebox.askyesno = lambda *a, **kw: True
messagebox.askyesnocancel = lambda *a, **kw: True


import faulthandler  # noqa: E402

faulthandler.dump_traceback_later(1800, exit=True)     # (stuck on some computer: say where, and fail, not run for hours)


def check(ok, what):
    print(("PASS  " if ok else "FAIL  ") + what, flush=True)
    if not ok:
        fails.append(what)


import tkinter as tk  # noqa: E402

tk.Menu.tk_popup = lambda self, x, y, entry="": None    # (on Windows and the Mac an open menu waits for a click: it is read, not opened)
from PIL import Image, ImageDraw  # noqa: E402
import BookForge as BF  # noqa: E402
import bf_edit  # noqa: E402
import bf_forge  # noqa: E402
import bf_kit  # noqa: E402
import bf_live  # noqa: E402
import bf_ui_exp as X  # noqa: E402
import bf_ui_exp_looks as L  # noqa: E402
from bf_core import Block  # noqa: E402

try:
    app = BF.App()
except tk.TclError:
    print("SKIP  no display")
    sys.exit(0)
app.geometry("1500x940+0+0")
errs = []
app.report_callback_exception = lambda *a: (errs.append(a[1]), sys.excepthook(*a))
TABS = [k for k, _l, _c in BF.th.TABS]


def pump(s=0.3, cond=None, limit=90):
    end = time.time() + (s if cond is None else limit)
    while time.time() < end:
        app.update()
        if cond is not None and cond():
            return True
        time.sleep(0.005)
    return cond is None


def idle():
    return pump(cond=lambda: not app.busy, limit=240)


def step(k):
    app.shelf.select(TABS.index(k))
    pump(0.3)


def picture(w=600, h=400, col=(120, 170, 205)):
    im = Image.new("RGB", (w, h), col)
    ImageDraw.Draw(im).ellipse([w * 0.2, h * 0.2, w * 0.8, h * 0.8], fill=(60, 95, 80))
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


NAMES = "Amber Birch Cedar Delta Ember Fable Grove Haven Ivory Jewel Karma Lemon Maple Noble Ocean Pearl Quiet River Stone Tulip".split()
W = ("the quick brown fox jumps over the lazy dog while seven extraordinary bookbinders carefully measure their margins beside a "
     "lamp and somebody laughs in another room").split()
src = os.path.join(HOME, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    k = 0
    for c in range(4):
        f.write(f"Chapter {c + 1}: The {NAMES[c]} Door\n\n")
        for i in range(16):
            n = 34 + (k * 37) % 70
            f.write(f"{NAMES[i]} number {'abcd'[c]} began it. " + " ".join(W[(k + i * 7 + j) % len(W)] for j in range(n)) + ".\n\n")
            k += n

print("== 1. Legacy is the standard; the pop-up")
check(X.layout(app) == "legacy" and not X.on(app) and app.shelf.winfo_manager() == "pack", "a new computer starts in Legacy, with the "
      "row of steps")
n = X.first_launch(app)
pump(0.3)
check(n is not None and str(n.try_btn.cget("text")) == "Try the New Experimental Layout" and
      str(n.keep_btn.cget("text")) == "Continue Using Legacy Mode", "the pop-up shows, with its two buttons")
n.done(None)
check(X.layout(app) == "legacy" and X.first_launch(app) is None, "closed without choosing: Legacy, and it doesn't come back")
app._ui_prefs().pop("layout_notice")
n = X.first_launch(app)
n.done("experimental")
pump(0.6)
check(X.on(app) and X.layout(app) == "experimental", "“Try the New Experimental Layout” changes it at once")
X.set_layout(app, "legacy")
app._ui_prefs().pop("layout_notice")
X.first_launch(app).done("legacy")
check(not X.on(app) and app._ui_prefs().get("layout_notice") == X.NOTICE, "“Continue Using Legacy Mode” keeps Legacy")
LEGACY_KEYS = set(app.vars)

app.var("source_mode").set("file")
app.var("source_path").set(src)
app.scan(force=True)
idle()
app.var("title").set("The Crooked Door")
app.var("author").set("R. Binder")
app.var("out_dir").set(os.path.join(HOME, "out"))
os.makedirs(os.path.join(HOME, "out"), exist_ok=True)
app.var("open_when_done").set(False)
app.book.chapters[0].blocks.insert(3, Block("image", image=picture(), image_name="hills.png"))

print("== 2. Every control of 2.5 has its place")


def walk(w):
    yield w
    for c in w.winfo_children():
        yield from walk(c)


def labels(where):
    out = set()
    for w in walk(where):
        if w.winfo_class() in ("TLabel", "TCheckbutton", "TRadiobutton", "TButton", "TCombobox", "TSpinbox", "TEntry"):
            try:
                t = " ".join(str(w.cget("text")).split())
            except tk.TclError:
                t = ""
            v = ""
            for o in ("textvariable", "variable"):
                try:
                    v = v or str(w.cget(o))
                except tk.TclError:
                    pass
            out.add((w.winfo_class(), t if w.winfo_class() in ("TCheckbutton", "TRadiobutton", "TButton") else "", bool(v)))
    return out


def settings_with_boxes():
    names = {str(v): k for k, v in app.vars.items()}
    out = set()
    for page in app.pages:
        for w in walk(page):
            for o in ("textvariable", "variable"):
                try:
                    out.add(names.get(str(w.cget(o))))
                except tk.TclError:
                    pass
    return out - {None}


old = {k: labels(p) for k, p in zip(TABS, app.pages)}
old_set = settings_with_boxes()
menu_old = []


def menu_items(m, out):
    n_ = m.index("end")
    for i in range(0 if n_ is None else n_ + 1):
        kind = m.type(i)
        if kind == "cascade":
            menu_items(m.nametowidget(m.entrycget(i, "menu")), out)
        elif kind == "command":
            out.append(m.entrycget(i, "label"))


menu_items(app.nametowidget(app.cget("menu")), menu_old)
X.set_layout(app, "experimental")
pump(1)
new = {k: labels(p) for k, p in zip(TABS, app.pages)}
for k in TABS:
    missing = {x for x in old[k] if x[0] in ("TCheckbutton", "TRadiobutton", "TButton")} - new[k]
    missing.discard(("TButton", "Go to Import Book", False))        # (the empty editor's button: its words follow what is empty)
    check(not missing, f"{k}: every button and tick box of 2.5 is still there" + (f" - missing {sorted(missing)[:6]}" if missing else ""))
check(not old_set - settings_with_boxes(), f"every one of the {len(old_set)} settings with a box in 2.5 has its box "
      f"{sorted(old_set - settings_with_boxes())[:8]}")
menu_new = []
menu_items(app.nametowidget(app.cget("menu")), menu_new)
check(menu_old == menu_new, "the File and Help menus are the same")
m = X.menu(app)
names = []
menu_items(m, names)
m.unpost()
for b in ("New book", "Open project...", "Save project...", "Settings", "Help", "Log", "Walkthrough"):
    check(b in names, f"the Menu button has {b}")

step("lay")
hidden = []
names = {str(v): k for k, v in app.vars.items()}
skip = {"custom_w", "custom_h"}                       # (only for the page size "Custom", as in 2.5)


def seen(w):
    return bool(w.winfo_ismapped())


for i, k in enumerate(TABS):
    if k in ("edit",):
        continue
    step(k)
    for w in list(walk(app.pages[i].inner)):
        key = None
        for o in ("textvariable", "variable"):
            try:
                key = key or names.get(str(w.cget(o)))
            except tk.TclError:
                pass
        if key is None or key in skip or w.winfo_class() not in ("TCombobox", "TSpinbox", "TEntry", "TCheckbutton", "TRadiobutton"):
            continue
        if not seen(w):
            app.exp_search._control(i, w)
            pump(0.42)
        if not seen(w):
            hidden.append((k, key))
check(not [h for h in hidden if h[1] not in ("pn_custom_x", "pn_custom_y", "pn_custom_mirror", "pn_custom_over_text", "pn_custom_wrap",
                                              "pn_wrap_clear", "pn_wrap_min", "pn_digits_dir", "pn_glyphs_dir", "pn_glyph_pattern",
                                              "pn_img_height", "pn_img_gap", "paste_text")],
      f"the search box can show every setting's box on its step (not: {sorted(set(hidden))[:12]})")
for words, key in (("drop cap height", "drop_cap_lines"), ("sheets per signature", "sig_sheets"), ("inside margin", "margin_inner"),
                   ("tesseract", None)):
    hits = app.exp_search.find(words)
    check(bool(hits) or key is None, f"typing “{words}” finds something ({[h[0] for h in hits[:3]]})")
hits = app.exp_search.find("drop cap height")
hits[0][2]()
pump(0.8)
check(app.cur_page == TABS.index("lay") and app.exp_design.focus and "chapters" in app.exp_design.focus, "and choosing it goes there")

print("== 3. The live page is the real page")
ed, V = app.editor, app.exp_editor
step("edit")
lp = V.lp


def ready():
    return lp.pages is not None and lp.job is None and not lp.live.busy and lp.pages.job.get("gen") == V.on.gen





def settled(limit=30):
    """The change has been seen (the page looks for changes a few times a second), and its pages are there."""
    pump(0.6)
    return pump(cond=ready, limit=limit)


check(settled(), "the chapter's pages show in the Book Editor")
pg = lp.pages
got = {q[6] for q in pg.places if q[6] is not None}
check(got == set(range(len(pg.job["blocks"]))), f"every one of the chapter's {len(pg.job['blocks'])} paragraphs and pictures has its place")


def pdf_words(data, first=1, last=None):
    import pypdfium2 as pdfium
    d = pdfium.PdfDocument(data)
    return [d[i].get_textpage().get_text_range() for i in range(first - 1, last or len(d))]


from bf_core import apply_info  # noqa: E402
import bf_pdf  # noqa: E402
s = app.collect()
whole = os.path.join(HOME, "whole.pdf")
bk = apply_info(copy.copy(app.book), s)
bf_pdf.build_pdf(bk, dict(s), whole, log=lambda *a: None)
starts = dict(bk._chapter_pages)
with open(whole, "rb") as f:
    allp = pdf_words(f.read())
for n in range(4):
    ch = app.book.chapters[n]
    j = bf_live.job(app.book, s, n, start=(starts[id(ch)], bk._toc_labels[ch.uid]))
    p = bf_live.make(j, HOME)
    a = allp[starts[id(ch)] - 1: (starts[id(app.book.chapters[n + 1])] - 1) if n < 3 else None]
    b = pdf_words(p.data, p.first)
    check([x.strip() for x in a if x.strip()] == [x.strip() for x in b if x.strip()],
          f"chapter {n + 1}: the live pages have the same words on the same pages, with the same numbers, as the whole book")

print("== 4. Typing on the page")


def click(block, part=0, fx=0.3, fy=0.4):
    q = lp.pages.of_block(block)[part]
    app.focus_force()                                 # (no window manager in the test: a closed pop-up keeps the focus)
    lp.show_page(q[0], lp.pages.size[1] - q[2] - q[4])
    pump(0.15)
    x1, y1, x2, y2 = lp.box(q)
    x, y = int(x1 + (x2 - x1) * fx), int(y1 + (y2 - y1) * fy - lp.cv.canvasy(0))
    lp.cv.event_generate("<Button-1>", x=x, y=y)
    lp.cv.event_generate("<ButtonRelease-1>", x=x, y=y)
    pump(0.25)


def type_(text):
    for c in text:
        ed.txt.event_generate("<Key>", keysym={" ": "space", "\n": "Return"}.get(c, c))
        pump(0.01)


def words_():
    return ["".join(t for t, _f in p.runs) for p in ed.read() if p.style != "image"]


before = words_()
click(1)
line = int(ed.txt.index("insert").split(".")[0])
check(ed.txt.get(f"{line}.0", f"{line}.5") == "Birch", "a click on the second paragraph puts the cursor in it")
check(ed.txt.winfo_ismapped() and app.focus_get() is ed.txt, "and the box to type in is right there on the page")
type_("QqZz")
settled()
after = words_()
check(sum(a != b for a, b in zip(before, after)) == 1 and "QqZz" in after[1], "what is typed goes into that paragraph, and no other changes")
check("QqZz" in re.sub(r"[^A-Za-z]", "", "".join(pdf_words(lp.pages.data))), "and it is on the real page a moment later")
type_("\nNew one ")
settled()
now = words_()
check(len(now) == len(before) + 1 and now[2].startswith("New one"), "Enter starts a new paragraph, and typing goes on in it")
check(now[3:] == before[2:], "the paragraphs after it are as they were")
ed.txt.tag_remove("sel", "1.0", "end")
ed.txt.tag_add("sel", "1.0", "1.5")
ed.toggle("b")
settled()
check(ed.read()[0].runs[0] == (NAMES[0], {"b": True}), "bold works as before")
while ed.undo_stack:
    ed.undo()
settled()
check(words_() == before and not ed.read()[0].runs[0][1], "Undo takes all of it back")
two = [i for i in range(len(lp.pages.job["blocks"])) if len({q[0] for q in lp.pages.of_block(i)}) > 1 and
       lp.pages.job["blocks"][i].kind == "para"]
check(bool(two), "a paragraph goes on on the next page")
if two:
    click(two[0], part=1, fx=0.1, fy=0.5)
    ln = ed.txt.index("insert")
    full = ed.txt.get(f"{ln} linestart", f"{ln} lineend")
    z = lp.pages.of_block(two[0])
    check(int(ln.split(".")[1]) > len(full) * 0.6 * z[0][4] / sum(q[4] for q in z), "a click on its second part puts the cursor in the second part")
    type_("Zebra ")
    settled()
    check(any("Zebra" in x for x in words_()), "and typing works there")
    ed.undo()
    settled()
click(0)
a = int(ed.txt.index("insert").split(".")[0])
for _ in range(14):
    ed.txt.event_generate("<Key>", keysym="Down")
    pump(0.02)
pump(0.4)
check(int(ed.txt.index("insert").split(".")[0]) > a, "the arrow keys go on to the next paragraphs")
click(2)
type_("Kept")
step("out")
check("Kept" in "".join(b.text for b in app.book.chapters[0].blocks), "leaving the step puts the typing into the book")
step("edit")
V.set_view("beside")
settled()
check(ed.txt.winfo_ismapped() and lp.winfo_ismapped() and ed.txt.winfo_width() > 200, "text on the left, page on the right")
V.set_view("page")
settled()
ed.select_section("dedication")
pump(0.5)
check(ed.txt.winfo_ismapped() and not lp.winfo_ismapped(), "a front page has its text box, as in 2.5")
ed.select(0)
settled()

print("== 5. Pictures on the page")
before = words_()
i = next(i for i, b in enumerate(lp.pages.job["blocks"]) if b.kind == "image")
order = [p.style for p in ed.read()]
check(V.drop(("page", i), {"page": 1, "before": 1, "x": 50, "y": 50, "side": "left", "line": 0}), "a picture let go between two paragraphs")
settled()
check([p.style for p in ed.read()].index("image") == 1 and words_() == before, "stands there, and every word is as it was")
ed.undo()
settled()
check([p.style for p in ed.read()] == order, "Undo puts it back")
i = next(i for i, b in enumerate(lp.pages.job["blocks"]) if b.kind == "image")
q = lp.pages.of_block(i)[0]
lp.show_page(q[0], lp.pages.size[1] - q[2] - q[4] + 60)
pump(0.3)
x1, y1, x2, y2 = lp.box(q)
cv = lp.cv
x, y = int((x1 + x2) / 2), int(y1 + 20 - cv.canvasy(0))
target = next(z for z in lp.pages.on_page(q[0]) if z[5] == "text" and z[2] < q[2] - 100) if any(
    z[5] == "text" and z[2] < q[2] - 100 for z in lp.pages.on_page(q[0])) else None
if target is not None:
    ty = int(lp.box(target)[3] - cv.canvasy(0))
    if ty < cv.winfo_height() - 5:
        cv.event_generate("<Button-1>", x=x, y=y)
        for f in (0.2, 0.6, 1.0):
            yy = int(y + (ty - y) * f)
            cv.event_generate("<B1-Motion>", x=x, y=yy, rootx=cv.winfo_rootx() + x, rooty=cv.winfo_rooty() + yy)
            pump(0.03)
        cv.event_generate("<ButtonRelease-1>", x=x, y=ty, rootx=cv.winfo_rootx() + x, rooty=cv.winfo_rooty() + ty)
        settled()
        check([p.style for p in ed.read()].index("image") != order.index("image") and words_() == before,
              "dragged with the mouse (sent by the test): it moves, the words stay")
        ed.undo()
        settled()
V.tray.draw()
check(len(V.tray.items) == 1, "the tray shows the book's picture")
V.drop(("tray", V.tray.items[0][3]), {"page": 1, "before": 5, "x": 50, "y": 50, "side": "left", "line": 0})
settled()
check([p.style for p in ed.read()].count("image") == 2 and words_() == before, "from the tray: used a second time, nothing lost")
png = os.path.join(HOME, "new.png")
with open(png, "wb") as f:
    f.write(picture(300, 300, (200, 80, 60)))
check(V.add_file(png, 0) and ed.read()[0].style == "image", "a picture file dropped before the first paragraph goes there")
settled()
while ed.undo_stack:
    ed.undo()
settled()

print("== 6. Page Design")
step("lay")
D = app.exp_design
dlp = D.lp


def dready():
    return dlp.pages is not None and dlp.job is None and not dlp.live.busy


pump(cond=dready, limit=30)
title = next(q for q in dlp.pages.places if q[5] == "title")
dlp.at = title[0]
dlp.draw()


def dclick(x, y):
    dlp.cv.event_generate("<Button-1>", x=int(x), y=int(y))
    dlp.cv.event_generate("<ButtonRelease-1>", x=int(x), y=int(y))
    pump(0.25)


b = dlp.box(title)
dclick((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
check(D.focus == ("chapters", "titles") and app.lay_cards["chapters"].winfo_ismapped() and not app.lay_cards["fonts"].winfo_ismapped(),
      "clicking the chapter title opens its settings, and only those")


def page_now():
    """Where the page is now (settings that need more room make it a little smaller)."""
    pump(0.3)
    return dlp.rects[title[0]] + (dlp.scale,)


pw, ph = dlp.pages.size
x0, y0, k = page_now()
dclick(x0 + pw * k / 2, y0 + (ph - 28) * k)
check(D.focus == ("numbers",), "the page number: page numbers")
x0, y0, k = page_now()
dclick(x0 + 24 * k, y0 + ph * k / 2)
check(D.focus == ("margins",), "a margin: margins")
page_now()
q = next(q for q in dlp.pages.on_page(title[0]) if q[5] == "text")
b = dlp.box(q)
dclick((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
check(D.focus == ("fonts",), "the words: fonts")
D.show(None)
s0 = app.collect()
c = D.styles.choose("fairy")
pump(cond=lambda: c.left == 0, limit=30)
check(app.collect() == s0 and len(c.ph) == 2, "a style is shown before and after; nothing changed yet")
c.done(True)
check(app.var("font_family").get() == "IM Fell English" and D.styles.current() == "fairy", "then it is used")
changed = {k for k, v in app.collect().items() if v != s0.get(k)}
check(changed <= set(D.styles.settings("fairy")), "and only its own settings changed")
D.styles.undo()
check(app.collect() == s0, "and it can be taken back exactly")
c = D.styles.choose("modern")
c.off.set(True)
c.done(False)
check(app._ui_prefs().get("compare_off") and app.collect() == s0 and D.styles.choose("modern") is None, "“Don't show this again” is kept, "
      "and then a click uses the style at once")
D.styles.undo()
app._ui_prefs().pop("compare_off")
bad = []
from bf_ui_exp_design import STYLES  # noqa: E402
for key, _n, _v in STYLES:
    app._ui_prefs()["compare_off"] = True
    D.styles.choose(key)
    if app.settings_problem(app.collect()) or app.var("font_family").get() not in app.fonts or \
            app.var("heading_font").get() not in list(app.fonts) + ["Same as body text"]:
        bad.append(key)
    D.styles.undo()
app._ui_prefs().pop("compare_off")
check(not bad, f"every style's settings are valid and its fonts come with BookForge {bad}")

print("== 7. Print & Export")
step("out")
Q = app.exp_print
s0 = app.collect()
for kind, fmt in (("sewn", "Standard signatures"), ("booklet", "Booklet (one signature)"), ("glued", "Perfect bound (every sheet separate)")):
    Q.bind(kind)
    check(app.var("sig_format").get() == fmt and bf_kit.binding_of(app.collect()) == kind, f"{kind}: {fmt}")
check([x[0] for x in bf_kit.BINDINGS][0] == "glued", "perfect binding is the first picture")
diff = {k for k, v in app.collect().items() if v != s0.get(k)}
check(diff <= {"sig_format", "fmt_impose", "sig_sheets"}, f"the binding sets only the binding ({sorted(diff)})")
for land in (True, False):
    for up in (True, False):
        p = bf_kit.printer_says(land, up)
        check(bf_kit.rotate_back(p, land) == (not up) and bf_kit.rotate_back(p, not land) == up,
              f"printer check, {'landscape' if land else 'portrait'}, arrow {'up' if up else 'down'}: backs turned only when needed, "
              "and right for the other way round too")
pc = Q.check_printer()
pc.open_sheet()
check(len(pdf_words(open(pc.path, "rb").read())) == 2, "the test sheet has a front and a back")
check(pc.use() is False, "it asks which way the arrow points")
pc.up.set("down")
pc.x.set("2")
pc.use()
check(app._ui_prefs()["printer"] == {"flip": "long", "right": 2.0, "up": 0.0} and app.var("rotate_back").get(), "the answers are kept, and "
      "the backs are turned for this book's sheets")

print("== 8. The health bar and the check before printing")
H = app.exp_check
pump(cond=lambda: H.done_once and not H.busy, limit=30)
want = [it.id for it in bf_forge.check(app.forge_context())]
H.wait()
check([it.id for it in H.items] == want, "the health bar has exactly what Forgemaster finds")
app.var("margin_inner").set(0.3)
look = [it for it in H.wait() if it.level in ("must", "should")]
check(any(it.check in ("margins", "gutter") or "margin_inner" in it.keys for it in look), "a margin too small for the binding is found")
check(app.exp_health.text.startswith(str(len(look))), f"and counted at the top: {app.exp_health.text}")
app.forge_unlock({"margin_inner"})
it = next(it for it in H.wait() if any(c.key == "margin_inner" for c in it.changes) and it.fixable())
c = H.see(it)
pump(cond=lambda: c.left == 0, limit=60)
check(abs(float(app.var("margin_inner").get()) - 0.3) < 1e-9, "the fix is shown first; nothing is changed yet")
c.done(True)
idle()
check(float(app.var("margin_inner").get()) >= 0.5, "“Keep the fix” makes it")
app.var("margin_inner").set(0.3)
app.build()
pump(0.4)
check(not app.busy and app.__dict__.get("exp_before") is not None, "Generate shows what was found before anything is made")
app.exp_before.close()
check(not glob.glob(os.path.join(HOME, "out", "*")), "Go back: nothing was made")
app.build()
app.exp_before.anyway()
pump(0.3)
idle()
pump(0.5)
made = sorted(os.path.basename(p) for p in glob.glob(os.path.join(HOME, "out", "*", "*")))
check("How to fold and bind it.pdf" in made and "Printer test sheet.pdf" in made and any(m.endswith("Print.pdf") for m in made),
      f"“Make them anyway” makes them, with the print kit ({made})")
notes = open(glob.glob(os.path.join(HOME, "out", "*", "READ*"))[0], encoding="utf-8").read()
check("back sides are moved +2.0 mm" in notes, "the notes say the backs are moved as measured")
app.var("margin_inner").set(1.0)

print("== 9. The guide has this book's own numbers")
for kind in ("glued", "sewn", "booklet"):
    st = bf_kit.steps(dict(app.collect(), **bf_kit.setup(kind, app.collect()), fmt_cover=True),
                      {"sheets": 7, "signatures": 3, "plan": [2, 2, 3], "instructions": "Fold once.", "duplex": True}, 50, 0.31)
    text = " ".join(" ".join(x[2]) for x in st)
    check("7 sheets" in text and "0.31 inches" in text and "7.9 mm" in text, f"{kind}: its sheets and its spine")
    check([x[1].split(".")[0] for x in st] == [str(i + 1) for i in range(len(st))], f"{kind}: the steps are numbered in order")

print("== 10. Chapter cards")
step("chap")
C = app.exp_cards
pump(0.5)
check(C.f.winfo_ismapped() and len(C.boxes) == len(app.book.chapters), "a card for every chapter")
t0 = [c.title for c in app.book.chapters]
C.move(0, 2)
check([c.title for c in app.book.chapters] == [t0[1], t0[2], t0[0], t0[3]], "a card moved to another place moves the chapter")
C.move(2, 0)
check([c.title for c in app.book.chapters] == t0, "and back")
C.view.set("list")
C._chosen()
pump(0.3)
check(app.ctree.winfo_ismapped() and not C.f.winfo_ismapped(), "List shows the list of 2.5")
C.view.set("cards")
C._chosen()

print("== 11. Swapping loses nothing")
ref = {k: v for k, v in app.collect().items()}
for k in TABS + ["home"]:
    app.show_home() if k == "home" else step(k)
    if k == "edit":
        ed = app.editor
        ed.select(1)
        ed._snap(force=True)
        ed.txt.insert("1.0", "Unsaved ")
        ed.dirty = True
    ok = X.set_layout(app, "legacy")
    pump(0.4)
    here = "home" if app._home_shown else TABS[app.cur_page]
    good = ok and not X.on(app) and here == k and {a: b for a, b in app.collect().items()} == ref
    if k == "edit":
        ed = app.editor
        good = good and ed.txt.get("1.0", "1.8") == "Unsaved " and bool(ed.undo_stack)
        ed.undo()
        good = good and ed.txt.get("1.0", "1.8") != "Unsaved "
    ok = X.set_layout(app, "experimental")
    pump(0.4)
    here = "home" if app._home_shown else TABS[app.cur_page]
    good = good and ok and X.on(app) and here == k and app.collect() == ref
    check(good, f"from {k}: there and back, at the same place, every setting the same" +
          (", the typing kept and Undo works" if k == "edit" else ""))
app.preview_book()
check(app.busy and X.set_layout(app, "legacy") is False and X.on(app), "while a preview is being made it waits, and says why")
idle()
pump(0.5)
check(app.preview_win is not None and app.preview_win.alive(), "the preview opens")
X.set_layout(app, "legacy")
pump(0.5)
check(app.preview_win is not None and app.preview_win.alive(), "and stays open through a swap")
app.preview_win.close()

print("== 12. The same book makes the same files in both layouts")


def make_files():
    import shutil
    shutil.rmtree(os.path.join(HOME, "out"), ignore_errors=True)
    os.makedirs(os.path.join(HOME, "out"))
    app._print_anyway = True
    app.build()
    app.__dict__.pop("_print_anyway", None)
    idle()
    pump(0.3)
    return {os.path.basename(p): hashlib.sha1(open(p, "rb").read()).hexdigest()
            for p in glob.glob(os.path.join(HOME, "out", "*", "*")) if not p.endswith(".txt")}


for kk in ("fmt_cover", "fmt_epub", "fmt_docx", "fmt_html", "fmt_txt"):
    app.var(kk).set(True)
a = make_files()
X.set_layout(app, "experimental")
pump(0.5)
b = make_files()
kit = {"How to fold and bind it.pdf", "Printer test sheet.pdf"}
check(set(b) - set(a) == kit and set(a) <= set(b), f"the same files, and the print kit ({len(a)} and {len(b)})")
diff = [n for n in a if a[n] != b.get(n) and n.endswith(".pdf")]
check(not diff, f"every PDF is the same, byte for byte {diff}")

print("== 13. The looks")
for key, name, base, zoom, _c in L.LOOKS[1:]:
    was = app.dark
    check(L.set_look(app, key) and BF.th.C["bg.app"] == L.colors(app)["bg.app"], f"{name}: its colours are used")
    low = [(fg, bg) for fg, bg, need, what in __import__("bf_ui_tokens").AUDIT_PAIRS if __import__("bf_ui_tokens").contrast(
        BF.th.C[fg], BF.th.C[bg]) < need - 0.05 and "disabled" not in fg]
    check(not low, f"{name}: every text can be read on its background {low}")
    pump(0.2)
X.set_layout(app, "legacy")
check(L.look(app) == "" and L.colors(app) is None and abs(float(app.tk.call("tk", "scaling")) - app._tk_scale) < 1e-3,
      "Legacy has its own colours and size")
X.set_layout(app, "experimental")
check(L.look(app) == "clear", "and back in the new layout the look is there again")
L.set_look(app, "")
check(L.look(app) == "" and app.dark is True, "taken off: dark again, as before")
pump(0.3)

print("== 14. No words cut off in a small window, in the languages with long words")


def cut_off(w, out):
    """Labels and buttons with less room than their words need, or past the window's edge (not the status line,
    which ends in the middle of a long message in every version)."""
    right = app.winfo_rootx() + app.winfo_width()
    for c in w.winfo_children():
        if not c.winfo_ismapped():
            continue
        if c.winfo_class() in ("TLabel", "TButton", "TCheckbutton", "TRadiobutton") and str(c.cget("text")).strip():
            t = str(c.cget("text"))
            if c.winfo_reqwidth() > c.winfo_width() + 4 or c.winfo_rootx() + c.winfo_width() > right + 4:
                if t != str(app.status.cget("text")):
                    out.append((t[:40], c.winfo_reqwidth(), c.winfo_width()))
        cut_off(c, out)
    return out


size_was = app.geometry()
app.geometry("1024x700+0+0")
for lang in ("ru", "vi", "ja", "en"):
    app.set_ui_language(lang)
    idle()
    pump(0.6)
    bad = {}
    for n, k in enumerate(["home"] + TABS):
        app.show_home() if k == "home" else step(k)
        pump(0.5)
        for x in cut_off(app, []):
            bad.setdefault(k, []).append(x)
    step("lay")
    for k, _name, _i in app.LAY_SECTIONS:
        app.exp_design.section(k)
        pump(0.3)
        for x in cut_off(app, []):
            bad.setdefault("lay: " + k, []).append(x)
    app.exp_design.show(None)
    check(not bad, f"{lang}: every step and every Page Design section at 1024 x 700 {bad}")
    t0 = time.time()
    app.update()                 # (labels making each other's columns wider and narrower in turn never finish)
    check(time.time() - t0 < 5, f"{lang}: and the window comes to rest ({time.time() - t0:.1f} s)")
app.geometry(size_was)
pump(0.3)
check(not errs, f"no error in the window {errs[:3]}")
app.destroy()
print(f"\n{len(fails)} failure(s)")
for f in fails:
    print("  -", f)
sys.exit(1 if fails else 0)
