"""2.2.0 fixes and small improvements found in the 2.1 review (2026-12-07).

Checked:
- Customize colours fits the screen: on a 1366-wide screen (and a small one) the picture of the window gets smaller and
  Reset / Close stay on the screen; the window is placed where all of it shows (before: 1,395 px wide at 100 %).
- Settings & storage scrolls when the screen is too low for it (before: 961 px tall, its bottom off a 768 screen).
- The main window's first size fits a 1366 x 768 screen (before: 760 px tall, the bottom bar under the taskbar), and
  BookForge reopens at the size and place it was closed at (a record that doesn't fit this screen is ignored).
- Chapters & Contents: the first chapter is chosen on arrival, so "Selected chapter" shows how it starts.
- Light / dark and the Appearance choices while a preview or the printing files are being made say "wait until..."
  (before: nothing happened, and Settings closed).
- Steps open faster (Robert, 2026-12-07: "the pages take a second or so"): a few seconds after BookForge starts (and
  after a theme or language change, but not while it is busy) every step's page has been laid out behind the page
  in view and taken away again - nothing shown, changed or focused; fonts made once measure exactly as new ones.
Run: python tests/test_fixes_220.py"""
import json
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
TMP = tempfile.mkdtemp(prefix="bf_fixes220_")
os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
FAILS = []


def check(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg, flush=True)
    if not ok:
        FAILS.append(msg)


import tkinter as tk                                     # noqa: E402
from tkinter import messagebox                           # noqa: E402
import BookForge as BF                                   # noqa: E402

SAID = []
messagebox.showinfo = lambda title, msg, **k: SAID.append((title, msg))


def pump(app, t=0.4):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.02)


def tops(app):
    return [w for w in app.winfo_children() if isinstance(w, tk.Toplevel)]


# ---------------------------------------------------------------- 1. a small screen
print("== a 1366 x 768 screen ==")
real_w, real_h = tk.Misc.winfo_screenwidth, tk.Misc.winfo_screenheight
BF.App.winfo_screenwidth = lambda self: 1366
BF.App.winfo_screenheight = lambda self: 768
app = BF.App()
pump(app)
g = app.geometry()
w, h = (int(v) for v in g.split("+")[0].split("x"))
check(h <= 768 - 110 and w <= 1366 - 40, f"the first window size leaves room for the title bar and taskbar ({g})")
app.customize_colors()
pump(app, 0.8)
cw = app.colors_win
cw.win.update_idletasks()
check(cw.win.winfo_width() <= 1366 - 16 and cw.win.winfo_height() <= 768 - 60,
      f"Customize colours fits the screen ({cw.win.winfo_width()} x {cw.win.winfo_height()})")
x, y = cw.win.winfo_x(), cw.win.winfo_y()
check(x >= 0 and y >= 0 and x + cw.win.winfo_width() <= 1366 and y + cw.win.winfo_height() <= 768,
      f"... and all of it is on the screen (at {x}, {y})")
rb = cw.close_btn
check(rb.winfo_ismapped() and rb.winfo_rooty() + rb.winfo_height() <= cw.win.winfo_rooty() + cw.win.winfo_height(),
      "... Close is shown")
check(cw.diagram.winfo_ismapped(), "... and so is the picture of the window")
cw.close()
pump(app)
before = set(tops(app))
app.settings_window()
pump(app, 0.6)
sw_ = [t for t in tops(app) if t not in before][0]
sw_.update_idletasks()
check(sw_.winfo_reqheight() <= 768 - 80, f"Settings & storage is never taller than the screen ({sw_.winfo_reqheight()})")
sc = [c for c in sw_.winfo_children() if isinstance(c, BF.shell.ScrollColumn)]
check(bool(sc) and not sc[0].fits(), "... its body scrolls (it holds more than the screen shows)")
sw_.destroy()
app.destroy()
BF.App.winfo_screenwidth, BF.App.winfo_screenheight = real_w, real_h

# ---------------------------------------------------------------- 2. the window is remembered
print("== the window size is remembered ==")
app = BF.App()
pump(app)
app.geometry("1200x700+50+40")
pump(app)
app.on_close()
rec = json.load(open(os.path.join(BF.app_dir(), "ui.json"), encoding="utf-8")).get("window")
check(rec == {"geometry": "1200x700+50+40", "zoomed": False}, f"closing keeps the size and place in ui.json ({rec})")
app = BF.App()
pump(app, 1.2)                          # (the size is checked again once the window is on the screen)
check(app.geometry() == "1200x700+50+40", f"BookForge reopens there ({app.geometry()})")
app.on_close()
# Windows takes the menu's height from a window whose size was set before it was first shown (GitHub's Windows test
# reopened at 1200x680): here the same is done by hand when the window is first shown, and the size comes back
real_restore = BF.App._restore_window


def shrinks_when_shown(self):
    real_restore(self)
    once = []

    def mapped(e):
        if e.widget is self and not once:
            once.append(1)
            self.geometry("1200x680")
    self.bind("<Map>", mapped, add="+")


BF.App._restore_window = shrinks_when_shown
app = BF.App()
pump(app, 1.2)
BF.App._restore_window = real_restore
check(app.geometry() == "1200x700+50+40",
      f"... also when the system makes the window smaller as it is first shown ({app.geometry()})")
app.destroy()
p = os.path.join(BF.app_dir(), "ui.json")
d = json.load(open(p, encoding="utf-8"))
d["window"] = {"geometry": "5000x3000+4000+10", "zoomed": False}
json.dump(d, open(p, "w", encoding="utf-8"))
app = BF.App()
pump(app)
gw = int(app.geometry().split("x")[0])
check(gw <= app.winfo_screenwidth(), f"a size that doesn't fit this screen is not used ({app.geometry()})")
d["window"] = "nonsense"
json.dump(d, open(p, "w", encoding="utf-8"))
app.destroy()
app = BF.App()
pump(app)
check(app.winfo_exists(), "a damaged record is ignored")

# ---------------------------------------------------------------- 3. the first chapter is chosen
print("== Chapters & Contents ==")
src = os.path.join(TMP, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    for n, t in enumerate(("The Lamp", "The Sea", "The Stair"), 1):
        f.write(f"Chapter {n}: {t}\n\n" + ("The keeper climbed the stair while the sea rose. " * 40) + "\n\n")
app.var("source_path").set(src)
app.book = None
app.scan(force=True)
end = time.time() + 60
while time.time() < end and (app.book is None or app.busy):
    app.update()
    time.sleep(0.05)
chap = next(i for i, t in enumerate(BF.th.TABS) if t[0] == "chap")
app.shelf.select(chap)
pump(app, 1.0)
sel = app._sel()
first = next(i for i, c in enumerate(app.book.chapters) if c.level == 1 and c.include)
check(sel == [first], f"the first chapter is chosen on arrival ({sel})")
shown = app.preview.get("1.0", "end")
check("The Lamp" in shown and "Choose a chapter" not in shown, "... and Selected chapter shows how it starts")
app.ctree.selection_set(str(first + 2))
pump(app, 0.3)
app.fill_list()
pump(app, 0.3)
check(app._sel() == [first + 2], "a chapter chosen by you stays chosen when the list is filled again")

# ---------------------------------------------------------------- 4. busy
print("== while busy ==")
app.busy = True
dark = app.dark
SAID.clear()
app.toggle_dark()
pump(app, 0.3)
check(app.dark == dark and SAID and "Wait until" in SAID[-1][1], f"light / dark says to wait ({SAID[-1:]})")
before = set(tops(app))
app.settings_window()
pump(app, 0.5)
sw_ = [t for t in tops(app) if t not in before][0]
SAID.clear()


def walk(w):
    for c in w.winfo_children():
        yield c
        yield from walk(c)


radios = [r for r in walk(sw_) if r.winfo_class() == "TRadiobutton"]
light = next(r for r in radios if str(r.cget("value")) == ("light" if dark else "dark"))
light.invoke()
pump(app, 0.4)
check(sw_.winfo_exists() and SAID and "Wait until" in SAID[-1][1] and app.dark == dark,
      "Settings > Appearance says to wait and Settings stays open")
check(app.appearance()["mode"] == ("dark" if dark else "light"), "... nothing changed")
sw_.destroy()
app.busy = False
app.destroy()

# ---------------------------------------------------------------- faster steps
print("== steps open faster ==")
app = BF.App()
app.geometry("1300x860+0+0")
pump(app, 0.5)
before = app.collect()
focus0 = app.focus_get()
shown0 = [p for p in app.pages + [app.home] if p.winfo_manager()]
check(not all(getattr(p, "_bf_warm", False) for p in app.pages), "at first the steps' pages aren't made ready yet")
pump(app, 6.0)
check(all(getattr(p, "_bf_warm", False) for p in app.pages),
      "a few seconds after starting, every step's page has been made ready in the background")
check(len(shown0) == 1 and [p for p in app.pages + [app.home] if p.winfo_manager()] == shown0,
      f"... and taken away again: the page in view is still the only one shown ({shown0[0].key})")
check(app.collect() == before and not app.unsaved and app.focus_get() == focus0,
      "... nothing changed: the same settings, nothing unsaved, the same focus")
t0 = time.perf_counter()
app.shelf.select(BF.th.tab_index("out"))
app.update_idletasks()
app.update()
took = time.perf_counter() - t0
page = app.pages[BF.th.tab_index("out")]
check(page.winfo_ismapped() and not app.home.winfo_manager(), f"Print & Export opens ({took * 1000:.0f} ms)")
f1 = BF.shell.measured_font(app, font=("TkDefaultFont", 11))
f2 = BF.shell.measured_font(app, font=("TkDefaultFont", 11))
import tkinter.font as tkfont                            # noqa: E402
plain = tkfont.Font(root=app, font=("TkDefaultFont", 11))
words = ["Chapter", "The Keeper's Bargain", "…", "Ünïcödé", ""]
check(f1 is f2 and [f1.measure(w) for w in words] == [plain.measure(w) for w in words] ==
      [f1.measure(w) for w in words], "a font made once measures exactly as a new one, every time")
app._rebuild(not app.dark)
later = [p for p in app.pages if p.key in ("info", "front", "chap", "lay", "edit")]
check(not any(getattr(p, "_bf_warm", False) for p in later),
      "after a theme change the new pages are to be made ready again")
app.busy = True
pump(app, 3.0)
check(not any(getattr(p, "_bf_warm", False) for p in later),
      "... not while BookForge is busy (reading a book, making a preview)")
app.busy = False
pump(app, 6.0)
check(all(getattr(p, "_bf_warm", False) for p in app.pages) and page is not app.pages[BF.th.tab_index("out")] and
      app.pages[BF.th.tab_index("out")].winfo_ismapped(), "... and the step in view stays in view")
app.destroy()

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
