"""BookForge 3.1.0: every picture on the live page can be taken hold of, and letting one go always does something or says why not.

3.0.0 lost track of some pictures on the page ("Top of the chapter" in chapters that run on, "Text beside it" with no text after
it, a picture across two pages, a frame round the pages): they couldn't be clicked, dragged or opened.

Checked without a window:
- every type, before the first, a middle and after the last paragraph, in chapters that start on a new page and chapters that run
  on, in a wide and a narrow column: the live page knows where the picture is, and which one it is;
- "Top of the chapter" in the first chapter of a book whose chapters run on is at the top of its first page; in a later one it is
  in the text, on the live page as in the book.
In the real window (needs a display), with the mouse's own events:
- each type: clicking picks it, a double-click opens its settings, dragging does what the page says;
- left, middle and right; the side of the text; top or bottom half; exactly there for one behind or in front of the text;
- the same place, beside the pages, Escape: nothing changes, and why is said; Undo after each move; no word is ever lost;
- the pictures at the side: a double-click opens the settings, one dragged from there is added where it is let go;
- a picture behind the text: the first click takes the picture, the second goes to the words;
- the picture's window says at the top when a type can't have its own place.

Run: python tests/test_pictures_310.py"""
import dataclasses
import io
import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
HOME = tempfile.mkdtemp(prefix="bf-pic310-")
os.environ.update(HOME=HOME, APPDATA=HOME, BOOKFORGE_NO_UPDATE_CHECK="1", BOOKFORGE_NO_OPEN="1")
import faulthandler  # noqa: E402

faulthandler.dump_traceback_later(1800, exit=True)     # (stuck on some computer: say where, and fail, not run for hours)
fails = []


def check(ok, what):
    print(("PASS  " if ok else "FAIL  ") + what, flush=True)
    if not ok:
        fails.append(what)


from PIL import Image, ImageDraw  # noqa: E402
import bf_core  # noqa: E402
import bf_live  # noqa: E402
import bf_pdf  # noqa: E402
import bf_pictures  # noqa: E402
from bf_core import Block, Book, Chapter  # noqa: E402

im = Image.new("RGB", (720, 1000), (40, 120, 150))
ImageDraw.Draw(im).ellipse((160, 200, 560, 800), fill=(230, 180, 60))
f = io.BytesIO()
im.save(f, "JPEG")
PIC = f.getvalue()
LETTER = next(k for k in bf_core.PAGE_SIZES if "8.5 x 11" in k)


def words(n):
    return [Block("para", f"Paragraph number {i} begins here, and " + "goes on for a while with ordinary words, so there is "
                  "something to read on this page. " * 3) for i in range(n)]


# ---------------------------------------------------------------- the live page knows every picture
lost, wrong = [], []
for column, (inner, outer) in {"narrow": (3.4, 1.86), "wide": (1.0, 0.75)}.items():
    for start in ("New page", "Continuous"):
        s = dict(bf_core.DEFAULTS, page_size=LETTER, margin_inner=inner, margin_outer=outer, chapter_start=start)
        for at in (0, 4, 12):
            for code, name in bf_pictures.TYPES:
                b = Block("image", image=PIC, image_name="p.jpg")
                b.img_place = code
                bl = words(12)
                bl.insert(at, b)
                j = bf_live.job(Book(chapters=[Chapter(title="One", blocks=bl)]), s, 0, bl, [None] * len(bl), "One")
                pg = bf_live.make(j, HOME)
                got = [q for q in pg.places if q[5] == "pic"]
                if not got:
                    lost.append((column, start, at, name))
                elif any(q[6] != at or q[7] != code or q[3] < 5 or q[4] < 5 or q[1] < -1 or q[2] < -1 or
                         q[1] + q[3] > pg.size[0] + 1 or q[2] + q[4] > pg.size[1] + 1 for q in got):
                    wrong.append((column, start, at, name, got[:2]))
                pg.close()
check(not lost, f"every type of picture has its place on the live page {lost[:4]}")
check(not wrong, f"on the paper, and it is known which picture it is {wrong[:3]}")


def opening(chapter):
    """(where the live page has the picture, where the whole book has it): (page of the chapter, points from the top)."""
    b = Block("image", image=PIC, image_name="p.jpg")
    b.img_place = "opening"
    chapters = [Chapter(title=t, blocks=words(9)) for t in ("One", "Two")]
    chapters[chapter].blocks.insert(3, b)
    s = dict(bf_core.DEFAULTS, page_size=LETTER, chapter_start="Continuous", title_page=False, toc=False)
    bk = Book(chapters=chapters)
    pg = bf_live.make(bf_live.job(bk, s, chapter), HOME)
    q = next(q for q in pg.places if q[5] == "pic")
    places = []
    bf_pdf.build_pdf(bk, dict(s, _places=places), os.path.join(HOME, "b.pdf"), log=lambda *a: None)
    w = [p for p in places if p[5][0] == "pic"][-1]
    H = pg.size[1]
    return (q[1], H - q[2] - q[4], q[3]), (w[1], H - w[2] - w[4], w[3])


for n, top in ((0, True), (1, False)):
    live, book = opening(n)
    check((live[1] < 1) == top and (book[1] < 1) == top and (book[2] > 600) == top,
          f"chapters that run on: \"Top of the chapter\" in chapter {n + 1} is {'at the top of its page' if top else 'in the text'}, "
          "on the live page and in the book")

# ---------------------------------------------------------------- in the window
import tkinter as tk  # noqa: E402
from tkinter import messagebox  # noqa: E402

for k in ("showinfo", "showwarning", "showerror"):
    setattr(messagebox, k, lambda *a, **kw: "ok")
messagebox.askyesno = messagebox.askyesnocancel = lambda *a, **kw: True
popped = []
tk.Menu.tk_popup = lambda self, x, y, entry="": popped.append(self)      # (an open menu waits for a click on Windows and the Mac)
import BookForge as BF  # noqa: E402
import bf_ui_exp as X  # noqa: E402
import bf_ui_pictures as UP  # noqa: E402

try:
    app = BF.App()
except tk.TclError:
    print("SKIP  the window: no display")
    print(f"\n{len(fails)} failure(s)")
    sys.exit(1 if fails else 0)
errs = []
app.report_callback_exception = lambda *a: (errs.append(a[1]), __import__("traceback").print_exception(*a))


def pump(s=0.3, cond=None, limit=90):
    e = time.time() + (s if cond is None else limit)
    while time.time() < e:
        app.update()
        if cond is not None and cond():
            return True
        time.sleep(0.01)
    return cond is None


src = os.path.join(HOME, "book.txt")
with open(src, "w", encoding="utf-8") as fh:
    fh.write("\n\n".join(f"Chapter {n}\n\n" + "\n\n".join(b.text.replace("number", f"{n} number") for b in words(16)) for n in (1, 2)))
app.geometry("1500x1000+0+0")
app.var("source_mode").set("file")
app.var("source_path").set(src)
app.scan(force=True)
pump(cond=lambda: app.book is not None and not app.busy)
app.var("page_size").set(LETTER)
app.var("chapter_start").set("Continuous")
app.var("margin_inner").set("3.4")
app.var("margin_outer").set("1.86")
app.book.chapters[0].blocks.insert(4, Block("image", image=PIC, image_name="tower.jpg"))
X.set_layout(app, "experimental")
pump(0.5)
app.shelf.select([k for k, _l, _c in BF.th.TABS].index("edit"))
ed, V = app.editor, app.exp_editor
lp = V.lp
pump(0.5)


def ready():
    pump(0.6)
    ok = pump(cond=lambda: lp.pages is not None and lp.job is None and not lp.live.busy)
    pump(0.25)
    return ok


ready()


def blocks():
    app._commit_editor()
    return app.book.chapters[0].blocks


def text():
    return [b.text for b in blocks() if b.kind != "image"]


def pic():
    return next((q for q in lp.pages.places if q[5] == "pic"), None)


def block():
    return next(b for b in blocks() if b.kind == "image")


def become(code, **kw):
    k = ed._pics()[0][1]
    ed.change_picture(k, UP.with_type(dataclasses.replace(ed.images[k], align="", look=None, img_width=kw.pop("width", 0)), code))
    ready()


def win(x, y):
    """A canvas point as the mouse has it."""
    return int(x - lp.cv.canvasx(0)), int(y - lp.cv.canvasy(0))


def show(q):
    """The picture in the lower half of what is in view (there is room to drag it up)."""
    lp.show_page(q[0])
    top = lp.box(q)[1] - lp.cv.winfo_height() * 0.62
    lp.cv.yview_moveto(max(0.0, top / float(str(lp.cv.cget("scrollregion")).split()[3])))
    pump(0.15)


clock = [1000]


def ev(name, x, y, **kw):
    """The mouse on the page. (Each press a second after the last: two at the same time and place are a double-click.)"""
    clock[0] += 1000 if name.startswith("<Button-") else 20
    if not name.startswith("<Escape"):
        kw["time"] = clock[0]
    lp.cv.event_generate(name, x=x, y=y, rootx=lp.cv.winfo_rootx() + x, rooty=lp.cv.winfo_rooty() + y, **kw)
    app.update()


def double(cv, x, y):
    clock[0] += 1000
    t = clock[0]
    for d in (0, 60):
        for name, state in (("<Button-1>", 0), ("<ButtonRelease-1>", 0x100)):
            cv.event_generate(name, x=x, y=y, rootx=cv.winfo_rootx() + x, rooty=cv.winfo_rooty() + y, time=t + d, state=state)
    app.update()


def grip(q=None):
    """Where the mouse takes hold of the picture: a point of it that is in view (window coordinates of the canvas)."""
    q = q or pic()
    show(q)
    x1, y1, x2, y2 = lp.box(q)
    (x1, y1), (x2, y2) = win(x1, y1), win(x2, y2)
    y1, y2 = max(y1, 4), min(y2, lp.cv.winfo_height() - 4)
    return ((x1 + x2) // 2 if q[7] != "frame" else x1 + 12), (y1 + y2) // 2


def drag(to, let_go=True):
    """to(): the point (canvas coordinates of the window) it is let go at, asked for once it is held."""
    x, y = grip()
    ev("<Motion>", x, y)
    ev("<Button-1>", x, y)
    tx, ty = to()
    for i in range(1, 7):
        ev("<B1-Motion>", int(x + (tx - x) * i / 6), int(y + (ty - y) * i / 6), state=0x100)
    if let_go:
        ev("<ButtonRelease-1>", tx, ty, state=0x100)
        ready()


def below(n, across=0.5):
    """Just under the chapter's paragraph n (pictures not counted), this far across the column."""
    def at():
        i = [i for i, b in enumerate(blocks()) if b.kind != "image"][n]
        q = [q for q in lp.pages.places if q[5] == "text" and q[6] == i][-1]
        x1, _y1, x2, y2 = lp.box(q)
        s, p = lp.pages.job["s"], q[0]
        a, b = float(s["margin_inner"]) * 72, float(s["margin_outer"]) * 72
        left = lp.rects[p][0] + (a if p % 2 else b) * lp.scale
        return win(left + (lp.pages.size[0] - a - b) * lp.scale * across, y2)
    return at


WORDS = text()


def undo():
    ed.undo()
    ready()


# his own case (23 December 2026): "Top of the chapter", chapters that run on; dead on the page in 3.0.0
become("opening")
q = pic()
check(q is not None and lp.pages.size[1] - q[2] - q[4] < 1, "the first chapter's \"Top of the chapter\" is at the top of the page though chapters run on")
ed.select(1)
ready()
ed.txt.mark_set("insert", "1.0")
later = Block("image", image=PIC, image_name="later.jpg")
later.img_place = "opening"
V.put(later, 3)
ready()
q = pic()
check(q is not None and lp.pages.size[1] - q[2] - q[4] > 50, "a later chapter's is in the text there, and the page knows where")
x, y = grip(q)
ev("<Motion>", x, y)
check(bool(lp.cv.find_withtag("hover")) and lp.cv.cget("cursor") == "fleur", "the mouse over it: its outline, and the hand that moves it")
double(lp.cv, x, y)
pump(1.0)
w = ed.picture_ui
check(w.w.winfo_exists() and w.kind == "opening", "a double-click opens its settings")
warn = [c for c in w.mid.inner.winfo_children() if "Continuous" in str(getattr(c, "cget", lambda *_a: "")("text") if c.winfo_class() == "TLabel" else "")]
check(len(warn) == 1, "where the type is chosen, it says that this one prints in the text")
w.close()
ed.remove_picture(ed._pics()[0][1])
ed.select(0)
ready()
become("opening")
ed.picture_settings(int(ed._pics()[0][0].split(".")[0]))
pump(0.6)
w = ed.picture_ui
check(not [c for c in w.mid.inner.winfo_children() if c.winfo_class() == "TLabel" and "Continuous" in str(c.cget("text"))],
      "in the first chapter it doesn't say so: it has its own place")
w.close()
pump(0.2)

# every type: picked with a click, opened with a double-click
bad = []
for code, name in bf_pictures.TYPES:
    become(code)
    q = pic()
    if q is None:
        bad.append((name, "not on the page"))
        continue
    lp.pick(None)
    x, y = grip(q)
    ev("<Button-1>", x, y)
    ev("<ButtonRelease-1>", x, y, state=0x100)
    if lp.picked is None or lp.picked[0] != "pic":
        bad.append((name, "a click doesn't pick it"))
    old = ed.__dict__.get("picture_ui")
    double(lp.cv, x, y)
    pump(0.3)
    w = ed.picture_ui
    if w is old or not w.w.winfo_exists() or w.kind != code:
        bad.append((name, "a double-click doesn't open it"))
    w.close()
    popped.clear()
    ev("<Button-3>", x, y)
    if not popped:
        bad.append((name, "no menu"))
check(not bad, f"each of the {len(bf_pictures.TYPES)} types: a click picks it, a double-click opens its settings, a right click its menu {bad}")

# dragged
app.var("margin_inner").set("1.0")
app.var("margin_outer").set("0.75")
become("", width=20)
for across, side in ((0.1, "left"), (0.9, "right"), (0.5, "")):
    drag(below(1, across))
    b = blocks()
    ok = b[2].kind == "image" and block().align == side and text() == WORDS
    check(ok, f"in the text, let go {across:.0%} across: between those two paragraphs, on the {side or 'middle'} "
              f"({[i for i, x in enumerate(b) if x.kind == 'image']}, {block().align!r})")
    check("Undo" in lp.say.cget("text"), "and the page says so")
undo()
check(block().align == "right" and text() == WORDS, "Undo takes the last move back")
was = [b.kind for b in blocks()], block().align


def beside_itself():
    x, y = grip()
    return x + 9, y + 9


drag(beside_itself)
check(([b.kind for b in blocks()], block().align) == was and "already" in lp.say.cget("text"), "let go where it is: nothing changes, and it says why")
drag(lambda: (3, 60))
check(([b.kind for b in blocks()], block().align) == was and "page" in lp.say.cget("text"), "let go beside the pages: the same")
drag(below(3, 0.1), let_go=False)
check(bool(lp.cv.find_withtag("drag")) and lp.held is not None and lp.held["img"] is not None, "while it is dragged the picture itself is under the mouse")
ev("<Escape>", 5, 5)
ev("<ButtonRelease-1>", *below(3, 0.1)(), state=0x100)
ready()
check(([b.kind for b in blocks()], block().align) == was and not lp.cv.find_withtag("drag"), "Escape: it stays where it was")

become("beside")
drag(below(1, 0.95))
check(bf_pictures.look(block(), "side") == "right" and block().img_place == "beside" and blocks()[2].kind == "image", "text beside it: the side it was let go on")
drag(below(1, 0.05))
check(bf_pictures.look(block(), "side") == "left", "and the other side, without another place in the text")

become("half")
page = pic()[0]



def let_go(part):
    """The held picture let go on its page, this far down (the page is turned there first)."""
    x0, y0 = lp.rects[page]
    y = y0 + lp.pages.size[1] * lp.scale * part
    lp.cv.yview_moveto(max(0.0, (y - lp.cv.winfo_height() / 2) / float(str(lp.cv.cget("scrollregion")).split()[3])))
    pump(0.2)
    lp.hold("half", 100, 100)
    x, y = win(x0 + lp.pages.size[0] * lp.scale / 2, y)
    V.drop(("page", pic()[6]), lp.drag_end(lp.cv.winfo_rootx() + x, lp.cv.winfo_rooty() + y))
    ready()


let_go(0.8)
check(bf_pictures.look(block(), "at") == "bottom" and pic()[0] == page, f"half a page, let go in the lower half: at the bottom of that page ({page} -> {pic()[0]})")
let_go(0.2)
check(bf_pictures.look(block(), "at") == "top" and pic()[0] == page and text() == WORDS, f"and in the upper half: at its top ({page} -> {pic()[0]})")

for code in ("front", "behind"):
    become(code)
    q = pic()

    def there():
        x, y = grip()
        return x + 60, y + 45
    x0, y0 = q[1], q[2]
    drag(there)
    q2 = pic()
    k = lp.scale
    check(abs(q2[1] - x0 - 60 / k) < 5 and abs(y0 - q2[2] - 45 / k) < 9 and text() == WORDS,
          f"{code}: exactly as far as the mouse went ({q2[1] - x0:.0f}, {y0 - q2[2]:.0f} points, wanted {60 / k:.0f}, {45 / k:.0f})")

# behind the text: the words can be reached
q = pic()
t = next((t for t in lp.pages.places if t[5] == "text" and t[0] == q[0] and t[1] < q[1] + q[3] / 2 < t[1] + t[3] and
          q[2] < t[2] + t[4] / 2 < q[2] + q[4]), None)
check(t is not None, "(there are words printed on the picture)")
if t is not None:
    show(t)
    x1, y1, x2, y2 = lp.box(t)
    px = lp.box(q)
    x, y = win((max(x1, px[0]) + min(x2, px[2])) / 2, (y1 + y2) / 2)
    lp.pick(None)
    V.on.hide()
    ev("<Button-1>", x, y)
    ev("<ButtonRelease-1>", x, y, state=0x100)
    first = lp.picked is not None and lp.picked[0] == "pic"
    pump(0.6)
    ev("<Button-1>", x, y)
    ev("<ButtonRelease-1>", x, y, state=0x100)
    check(first and V.on.active and V.on.block_at(int(ed.txt.index("insert").split(".")[0])) == t[6],
          "behind the text: the first click takes the picture, the second the words on it")
    V.on.hide()

# the ones with a place of their own go into the text; a frame stays
for code in ("tail", "facing", "opening"):
    become(code)
    q = pic()
    spot = {"page": next(t[0] for t in lp.pages.places if t[5] == "text" and t[6] == 6), "before": 6, "x": 1.0, "y": 99.0,
            "side": "left", "line": 0, "align": "left"}
    V.drop(("page", q[6]), spot)
    ready()
    check(block().img_place == "" and "in the text now" in lp.say.cget("text") and text() == WORDS, f"{code}, dragged into the text: it prints there, and the page says so")
    undo()
    check(block().img_place == code, "Undo: it has its own place again")
become("frame")
n = [b.kind for b in blocks()]
drag(below(2))
check([b.kind for b in blocks()] == n and block().img_place == "frame" and "frame" in lp.say.cget("text"), "a frame round the pages isn't moved, and it says why")

# the pictures at the side
become("", width=20)
T_ = V.tray
pump(0.8)
it = T_.items[0]
old = ed.picture_ui
double(T_.cv, 30, (it[0] + it[1]) // 2)
pump(0.5)
check(ed.picture_ui is not old and ed.picture_ui.w.winfo_exists(), "the pictures at the side: a double-click opens the settings")
ed.picture_ui.close()
popped.clear()
T_.cv.event_generate("<Button-3>", x=30, y=(T_.items[0][0] + T_.items[0][1]) // 2)
pump(0.2)
check(len(popped) == 1, "a right click its menu")
show(next(t for t in lp.pages.places if t[5] == "text" and t[6] == 1))
x, y = below(1, 0.9)()
rx, ry = lp.cv.winfo_rootx() + x, lp.cv.winfo_rooty() + y
E = lambda rx, ry: type("E", (), {"x": 30, "y": (it[0] + it[1]) // 2, "x_root": rx, "y_root": ry})()      # noqa: E731
T_._down(E(T_.cv.winfo_rootx() + 30, T_.cv.winfo_rooty() + 20))
for d in (60, 20, 0):
    T_._drag(E(rx + d, ry))
size = lp.held["w"]
T_._up(E(rx, ry))
ready()
pics = [b for b in blocks() if b.kind == "image"]
check(len(pics) == 2 and pics[0].align == "right" and text() == WORDS and size > 40, "one dragged from there onto the page is there too, on the side it was let go on")
undo()
pump(0.6)
check([i[4] for i in T_.items if i[4]] == [k for _i, k in ed._pics()], "after Undo the strip shows the pictures there are now")
check(sum(b.kind == "image" for b in blocks()) == 1, "Undo takes it out again")

# a long way: held at the lower edge the pages go on turning
lp.cv.yview_moveto(0)
pump(0.2)
x, y = grip()
ev("<Button-1>", x, y)
ev("<B1-Motion>", x, y + 20, state=0x100)
at = lp.cv.canvasy(0)
ev("<B1-Motion>", x, lp.cv.winfo_height() - 6, state=0x100)
pump(0.8)
gone = lp.cv.canvasy(0) - at
ev("<Escape>", x, y)
ev("<ButtonRelease-1>", x, y, state=0x100)
check(gone > 60 and lp.edge_job is None, f"held at the lower edge, the pages go on by themselves ({gone:.0f})")
check(text() == WORDS, "no word was lost")

# the variables of a closed window, found unused by the thread that makes the pages (3.0.0 could stand still for good then)
import gc  # noqa: E402
import threading  # noqa: E402
import bf_ui_shell as shell  # noqa: E402
pump(1.0)
gc.collect()
ring = [tk.StringVar(app, name="bf_test_310")]
ring.append(ring)
del ring
t0 = time.time()
th_ = threading.Thread(target=gc.collect)
th_.start()
th_.join(20)
kept = len(shell._LATER)
check(not th_.is_alive() and time.time() - t0 < 15 and kept >= 1, "another thread lets a closed window's variables be: it never waits for the window")
pump(1.2)
check(not shell._LATER and not app.tk.getboolean(app.tk.call("info", "exists", "bf_test_310")), "the window lets them go itself")
check(not errs, f"no error in the window {errs[:3]}")
app.destroy()
print(f"\n{len(fails)} failure(s)")
for f in fails:
    print("  -", f)
sys.exit(1 if fails else 0)
