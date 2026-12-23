"""3.0 (GitHub issue #12): the Picture window and the right-click menu, in the real app.

Checked: double-click opens it; every type shows its settings and a sample of the real page with the picture on it;
what is set goes to the picture, Cancel changes nothing, Undo takes it back; a type's own look comes and goes with it;
dragging a picture in front of the text on the sample; words, fades and the other looks; the right-click menu (type,
replace, remove); front and back pages offer the simple types only; the menu isn't shown on ordinary text; the window
fits a 1366 x 768 screen and no word is cut off, in every interface language; the preview prints what was set.
Run: python tests/test_ui_pictures_300.py   (BOOKFORGE_I18N_TEST_LANGS=ru,vi: only those languages)"""
import io
import os
import sys
import tempfile
import time

try:
    sys.stdout.reconfigure(errors="backslashreplace")
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
TMP = tempfile.mkdtemp(prefix="bf_uipics300_")
os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
FAILS, ERRORS = [], []


def check(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg, flush=True)
    if not ok:
        FAILS.append(msg)


try:
    import tkinter as tk
    from tkinter import filedialog, messagebox
    _r = tk.Tk()
    _r.destroy()
except Exception as e:                                   # noqa: BLE001
    print(f"SKIP: no display ({e})")
    sys.exit(0)
from PIL import Image, ImageDraw                         # noqa: E402

import BookForge as BF                                   # noqa: E402
import bf_i18n                                           # noqa: E402
import bf_pictures                                       # noqa: E402
import bf_theme as th                                    # noqa: E402
from bf_core import Block                                # noqa: E402

messagebox.showinfo = lambda *a, **k: None
messagebox.showwarning = lambda *a, **k: None
messagebox.askyesno = lambda *a, **k: True


def png(w, h, color):
    im = Image.new("RGB", (w, h), color)
    ImageDraw.Draw(im).ellipse([w // 4, h // 4, w // 2, h // 2], fill="white")
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


BLUE, RED = png(900, 600, (40, 90, 200)), png(500, 500, (200, 40, 40))
with open(os.path.join(TMP, "red.png"), "wb") as f:
    f.write(RED)
filedialog.askopenfilename = lambda *a, **k: os.path.join(TMP, "red.png")
src = os.path.join(TMP, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    for n in range(1, 4):
        f.write(f"Chapter {n}: Part {n}\n\n" + "".join(
            f"Paragraph {n}-{k} says a few words about the fog and the tower. " * 5 + "\n\n" for k in range(14)))
app = BF.App()
app.report_callback_exception = lambda *a: ERRORS.append(repr(a[1]))
app.geometry("1360x700+0+0")


def pump(t=0.3, cond=None, limit=30):
    end = time.time() + (t if cond is None else limit)
    while time.time() < end:
        app.update()
        if cond is not None and cond():
            app.update()
            return True
        time.sleep(0.01)
    return cond is None


pump(1)
app.var("source_mode").set("file")
app.var("source_path").set(src)
app.scan(force=True)
pump(cond=lambda: app.book is not None and not app.busy)
pump(0.5)
app.book.chapters[0].blocks.insert(3, Block("image", image=BLUE, image_name="blue.png"))
STEP = {k: i for i, (k, _l, _c) in enumerate(th.TABS)}


def editor():
    app.shelf.select(STEP["edit"])
    pump(0.6)
    return app.editor


ed = editor()
ed.select(1)
ed.select(0)
pump(0.4)


def line():
    return next(i for i in range(1, 300) if ed._is_pic_line(i))


def block():
    return ed._picture_line(line())[1]


def box():
    ed.txt.see(f"{line()}.0")
    pump(0.1)
    return ed.txt.bbox(f"{line()}.0")


def open_window():
    ed.picture_settings(line())
    u = ed.picture_ui
    pump(cond=lambda: u.shots and not u.making and u.job is None)
    return u


def choose(u, kind):
    u.shots = []
    u.type_var.set(bf_pictures.TYPE_NAMES[kind])
    u._type_changed() if kind != u.kind else u.changed()
    return pump(cond=lambda: u.shots and not u.making and u.job is None and u.shot_kind == kind)


def blue(im):
    """How much of the page the picture's blue covers."""
    im = im.convert("RGB").resize((90, 130))
    px = im.load()
    return sum(1 for x in range(90) for y in range(130) if px[x, y][2] > px[x, y][0] + 30) / (90 * 130)


# ---------------------------------------------------------------- opening it, the types, the sample
print("== the window ==")
b = box()
for _ in range(2):
    ed.txt.event_generate("<Button-1>", x=b[0] + 5, y=b[1] + 5)
    ed.txt.event_generate("<ButtonRelease-1>", x=b[0] + 5, y=b[1] + 5)
pump(0.3)
check(ed.__dict__.get("picture_ui") is not None and ed.picture_win.winfo_exists(), "a double-click on the picture opens it")
u = ed.picture_ui
check(pump(cond=lambda: u.shots), "a sample of the page is made")
check(0.03 < blue(u.shots[0][0]) < 0.6, "the picture is on the sample's page")
for kind, name in bf_pictures.TYPES:
    ok = choose(u, kind)
    n = len(u.shots)
    check(ok and n == (2 if kind in ("spread", "facing") else 1) and max(blue(im) for im, _p in u.shots) > 0.002,
          f"{name}: its settings and a sample ({n} page{'s' if n > 1 else ''})")
u.close()
pump(0.2)
check(block().img_place == "" and block().look is None, "Cancel changes nothing")

print("== what it sets ==")
u = open_window()
choose(u, "opening")
check(u.look["fade"] == "bottom", "a picture at the top of the chapter starts with a fade")
choose(u, "beside")
check(u.look["fade"] == "", "... which goes when another type is chosen")
u.vars["side"].set("Outside edge")
u.vars["gap"].set("14")
u.auto.set(False)
u.width.set("35")
pump(0.2)
u.ok()
pump(0.2)
got = block()
check((got.img_place, got.img_width, got.look) == ("beside", 35, {"side": "outside", "gap": 14.0}),
      f"OK: type, size, side and room are the picture's ({got.img_place}, {got.img_width}, {got.look})")
check("Text beside it" in ed.txt.get(f"{line()}.0", f"{line()}.end"), "the text says which type it is")
ed.undo()
pump(0.2)
check(block().img_place == "", "Undo takes it back")
ed.redo()
pump(0.2)
check(block().img_place == "beside", "Redo brings it again")

u = open_window()
choose(u, "front")
x, y, w, h = u._pic_rect()
u.cv.event_generate("<Button-1>", x=int(x + w / 2), y=int(y + h / 2))
u.cv.event_generate("<B1-Motion>", x=int(x + w / 2 - 40), y=int(y + h / 2 + 60))
u.cv.event_generate("<ButtonRelease-1>", x=int(x + w / 2 - 40), y=int(y + h / 2 + 60))
pump(0.3)
check(u.look["x"] < 25 and u.look["y"] > 25, f"dragging it on the sample moves it ({u.look['x']}, {u.look['y']})")
choose(u, "full")
secs = [c for c in u.mid.inner.winfo_children() if hasattr(c, "toggle")]
check(len(secs) == 2 and not secs[0].is_open, "Edges and looks, and Words on the picture, are folded until they are used")
secs[1].toggle()
pump(0.2)
u.words_box.focus_force()
pump(0.1)
u.words_box.insert("1.0", "The Lamp Room")
u.words_box.event_generate("<KeyRelease>", keysym="m")
u.vars["words_at"].set("Top")
secs[0].toggle()
pump(0.2)
u.vars["pale"].set("30")
pump(0.4)
u.ok()
pump(0.2)
check(block().look == {"words": "The Lamp Room", "words_at": "top", "pale": 30.0} and block().img_place == "full",
      f"words and looks are kept, what isn't used isn't ({block().look})")
u = open_window()
secs = [c for c in u.mid.inner.winfo_children() if hasattr(c, "toggle")]
check(all(c.is_open for c in secs) and u.words_box.get("1.0", "end-1c") == "The Lamp Room", "opened again: both show what is set")
u.close()

print("== the right-click menu ==")
SHOWN = []
popup = tk.Menu.tk_popup
tk.Menu.tk_popup = lambda self, x, y, entry="": SHOWN.append(self)
b = box()
ed.txt.event_generate("<Button-3>", x=b[0] + 5, y=b[1] + 5)
pump(0.2)
check(len(SHOWN) == 1, "a right click on a picture shows its menu")
m = SHOWN[-1]
sub = m.nametowidget(m.entrycget(2, "menu"))
check(sub.index("end") == len(bf_pictures.TYPES) - 1, "... with every type")
sub.invoke(6)
pump(0.2)
check(block().img_place == bf_pictures.TYPES[6][0] and block().look == {"words": "The Lamp Room", "words_at": "top", "pale": 30.0},
      f"choosing a type there sets it, with the looks it has ({block().look})")
m.invoke(3)
pump(0.2)
check(block().image == RED and block().img_place == bf_pictures.TYPES[6][0], "Replace picture keeps the settings")
n = len(SHOWN)
ln = line()
b2 = ed.txt.bbox(f"{ln + 1}.4")
if b2:
    ed.txt.event_generate("<Button-3>", x=b2[0] + 2, y=b2[1] + 4)
    pump(0.2)
check(len(SHOWN) == n, "no picture menu on ordinary text")
m.invoke(5)
pump(0.2)
check(not ed._pics(), "Remove picture removes it")
ed.undo()
pump(0.2)
check(len(ed._pics()) == 1, "... and Undo brings it back")
tk.Menu.tk_popup = popup

print("== the preview ==")
ed._snap(force=True)
ed.change_picture(ed._picture_line(line())[0], bf_pictures and __import__("dataclasses").replace(block(), image=BLUE, img_place="spread", look=None))
app.preview_book()
check(pump(cond=lambda: getattr(app, "preview_win", None) is not None and not app.busy, limit=90), "a preview is made")
import bf_pdfin                                          # noqa: E402
d = bf_pdfin.open_pdf(app.preview_win.result["pdf"]) if hasattr(bf_pdfin, "open_pdf") else None
if d is not None:
    share = [blue(d[i].render(scale=0.4).to_pil()) for i in range(len(d))]
    two = [i + 1 for i, v in enumerate(share) if v > 0.6]
    check(len(two) == 2 and two[0] % 2 == 0 and two[1] == two[0] + 1, f"the picture is across two facing pages {two}")
app.preview_win.close()

print("== front and back pages ==")
ed.select_section("note")
pump(0.3)
import bf_ui_pictures                                    # noqa: E402
check([k for k, _n in bf_ui_pictures.types_for(ed)] == list(bf_pictures.SECTION_TYPES), "they offer the simple types")
ed.select(0)
pump(0.3)

# ---------------------------------------------------------------- every language
print("== every language, on a 1366 x 768 screen ==")
app.winfo_screenwidth = lambda: 1366
app.winfo_screenheight = lambda: 768


def widgets(w):
    out = [w]
    for c in w.winfo_children():
        out += widgets(c)
    return out


only = [x for x in os.environ.get("BOOKFORGE_I18N_TEST_LANGS", "").split(",") if x]
for code in only or bf_i18n.CODES:
    app.set_ui_language(code)
    pump(0.6)
    ed = editor()
    u = open_window()
    w = u.w
    cut = []
    for kind in ("beside", "half", "opening", "spread", "frame", "ornament", "full"):
        u.type_var.set(bf_pictures.TYPE_NAMES[kind])
        u._type_changed()
        pump(0.25)
        for c in list(u.mid.inner.winfo_children()):
            if hasattr(c, "toggle") and not c.is_open:
                c.toggle()
        pump(0.35)
        for c in widgets(u.mid.inner) + widgets(u.type_col.inner):
            if c.winfo_ismapped() and c.winfo_class() in ("TLabel", "TCheckbutton", "TRadiobutton", "TButton"):
                right = c.winfo_rootx() + c.winfo_width()
                lim = u.mid.canvas if str(c).startswith(str(u.mid)) else u.type_col.canvas
                if c.winfo_width() < c.winfo_reqwidth() - 2 or right > lim.winfo_rootx() + lim.winfo_width() + 2:
                    cut.append((kind, str(c.cget("text"))[:30]))
    check(not cut, f"{code}: no word cut off {cut[:3]}")
    check(w.winfo_width() <= 1366 and w.winfo_rooty() + w.winfo_height() <= 768 and
          all(c.winfo_rooty() + c.winfo_height() <= w.winfo_rooty() + w.winfo_height() for c in widgets(w)
              if c.winfo_class() == "TButton" and str(c.cget("text")) == "OK"),
          f"{code}: the window and its buttons fit the screen ({w.winfo_width()} x {w.winfo_height()})")
    miss = bf_i18n.missing() if code != "en" else []
    check(not miss, f"{code}: every text has a translation {miss[:3]}")
    u.close()
    pump(0.1)
check(not ERRORS, f"no errors along the way {ERRORS[:3]}")
app.destroy()
print("\n%d failure(s)" % len(FAILS))
for f in FAILS:
    print("  -", f)
sys.exit(1 if FAILS else 0)
