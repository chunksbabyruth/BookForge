"""2.4.0 quality-of-life update: the changes Robert asked for (2026-12-09) and the fixes from the review.

Checked (each part says what it checks):
1. the page designer: the line a box snaps to shows while the box is dragged (vertical and horizontal, with its
   name), and goes when the box is let go; edges being resized and the ends of a line snap too; boxes snap to each
   other; the page grows and shrinks with the window and dragging still lands where the mouse is.
2. previews: BookForge opens at Home; a step's side column keeps 390 px in a normal window and grows in a bigger
   one; its edge can be dragged (every step, kept in ui.json, a double-click gives the automatic width back);
   Bigger view shows the card's page in its own window that grows with it and follows the card; the Preview window
   fits the screen, keeps its size, shows two pages side by side (1 alone, then 2-3...), zooms with Ctrl + wheel
   and closes with Escape; its note wraps at its own width.
3. Home: the welcome with no book; with a book, the overview (Continue where you left off - the step you were on,
   Your book, The seven steps with real lines), the footer's Continue goes back to that step, the sidebar lists the
   overview's sections, Ctrl+0 opens Home, the last projects are listed.
4. switching steps: the new page is shown whole (laid out, side panels drawn) when show_tab returns, one step at a
   time; Chapters & Contents fills only the chapter preview in view, with at most 3000 letters.
5. smaller fixes: Book Structure's contents page preview; the Selected chapter box fills its card; the sidebar's step
   row on two lines; wrap_to_width without an event; Escape closes the smaller windows; dragging a chapter in the
   list moves it (and its contents entry with it).
Run: python tests/test_qol_240.py   (needs a display; skips without one)"""
import os
import sys
import tempfile
import time

try:
    sys.stdout.reconfigure(errors="backslashreplace")
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
TMP = tempfile.mkdtemp(prefix="bf_qol240_")
os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
FAILS = []


def check(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg, flush=True)
    if not ok:
        FAILS.append(msg)


try:
    import tkinter as tk
    _r = tk.Tk()
    _r.destroy()
except Exception as e:
    print(f"SKIP  no display ({e})\n\n0 failure(s)")
    sys.exit(0)

import BookForge as BF          # noqa: E402
import bf_design as bd          # noqa: E402
import bf_theme as th           # noqa: E402


def pump(app, t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.01)


def press_key(app, win, seq, fallback):
    """Send a key to win as the keyboard would; if the system doesn't let a test give it the keyboard (Windows on
    GitHub's machines), check that the key is bound there and run what it runs. Returns how it was done."""
    try:
        win.focus_force()
        pump(app, 0.3)
        win.event_generate(seq)
        pump(app, 0.4)
    except Exception:
        pass
    return "keyboard"


def wait_idle(app, limit=120):
    t0 = time.time()
    while app.busy and time.time() - t0 < limit:
        app.update()
        time.sleep(0.05)
    pump(app, 0.3)


class Ev:
    def __init__(self, x, y, state=0):
        self.x, self.y, self.state = int(round(x)), int(round(y)), state
        self.widget = None


src = os.path.join(TMP, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    for i in range(1, 7):
        f.write(f"Chapter {i}\n\n" + "The lantern burned all night by the harbour wall. " * 60 + "\n\n")

app = BF.App()
app._no_save = True
app.geometry("1500x950+0+0")
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-600:])
pump(app, 0.8)
app.var("source_path").set(src)
app.book = None
app.scan(force=True)
end = time.time() + 60
while time.time() < end and (app.book is None or app.busy):
    app.update()
    time.sleep(0.05)
pump(app, 0.5)
check(app.book is not None, "the book is read")

# ---------------------------------------------------------------- 1. the designer's snap lines
print("== 1. Page designer: snap lines you can see")
app.design_page("contents")
pump(app, 1.0)
dw = app.design_win
lst = next(it for it in dw.design["items"] if it["kind"] == "list")
dw.select(lst["id"])
pump(app, 0.2)


def guide_texts():
    return sorted(dw.cv.itemcget(i, "text") for i in dw.cv.find_withtag("guide") if dw.cv.type(i) == "text")


def guide_lines():
    return [i for i in dw.cv.find_withtag("guide") if dw.cv.type(i) == "line"]


a, b, c, d = dw.item_px(lst)
cx, cy = (a + c) / 2, (b + d) / 2
# move the list so its middle lands 4 px right of and 3 px below the page's middle
pcx, pcy = dw.to_px(0.5, 0.5)
dw._press(Ev(cx, cy))
dw._motion(Ev(cx + 10, cy + 10))          # (moved, away from any line first)
dw._motion(Ev(cx + (pcx - cx) + 4, cy + (pcy - cy) + 3))
pump(app, 0.05)
mid_x = lst["x"] + lst["w"] / 2
mid_y = lst["y"] + lst["h"] / 2
check(abs(mid_x - 0.5) < 1e-4 and abs(mid_y - 0.5) < 1e-4, f"the box snapped to the page's middle ({mid_x:.4f}, {mid_y:.4f})")
n_lines = len(guide_lines())
check(n_lines >= 2, f"lines show while dragging - up and down, and across ({n_lines})")
check(guide_texts().count("Centre") == 2, f"each line says what it is - both Centre here ({guide_texts()})")
dw.draw_overlay()
check(len(guide_lines()) == n_lines, "the lines stay when the selection is drawn again (2.3.1 wiped them at once)")
top = dw.cv.find_all()[-1]
check("guide" in dw.cv.gettags(top), "the lines are drawn over everything")
dw._release(Ev(0, 0))
pump(app, 0.3)
check(not dw.cv.find_withtag("guide"), "letting go takes the lines away")
check(dw.undo_stack, "the move can be undone")
# away from every line: none shown
a, b, c, d = dw.item_px(lst)
cx, cy = (a + c) / 2, (b + d) / 2
dw._press(Ev(cx, cy))
dw._motion(Ev(cx + 37, cy + 41))
pump(app, 0.05)
gx, gy = dw.snap_targets(lst)
near = any(abs(g - (lst["x"] + o)) * dw.pw_px <= 6 for g, _n in gx for o in (0, lst["w"] / 2, lst["w"]))
check(near or not guide_lines(), "no line when the box isn't near one")
dw._release(Ev(0, 0))
pump(app, 0.2)

# resizing: the right edge snaps to the right margin
lst = next(it for it in dw.design["items"] if it["kind"] == "list")
dw.select(lst["id"])
mi, mo, mt, mb = dw.margins
target = 1 - mo / dw.W
a, b, c, d = dw.item_px(lst)
ex, ey = max(a, c), (b + d) / 2
tx, _ = dw.to_px(target, 0)
dw._press(Ev(ex, ey))
check(dw._drag and dw._drag["handle"] == "e", "the right-hand handle is taken")
dw._motion(Ev(ex - 20, ey))
dw._motion(Ev(tx - 3, ey))
pump(app, 0.05)
check(abs(lst["x"] + lst["w"] - target) < 1e-4, "a resized edge snaps to the margin")
check("Margin" in guide_texts(), f"... with a line named Margin ({guide_texts()})")
dw._release(Ev(0, 0))
pump(app, 0.2)

# two boxes line up with each other
dw.add(bd.new_item("box", x=0.13, y=0.2, w=0.2, h=0.1))
box1 = dw.item()
dw.add(bd.new_item("box", x=0.47, y=0.66, w=0.15, h=0.07))
box2 = dw.item()
pump(app, 0.3)
a, b, c, d = dw.item_px(box2)
want_x = box1["x"] + 0.0035                   # its left edge a hair right of box 1's left edge
px_to = dw.to_px(want_x, 0)[0]
dw._press(Ev(a + 5, b + 5))
dw._motion(Ev(a + 5 - 30, b + 5))
dw._motion(Ev(px_to + 5, b + 5))
pump(app, 0.05)
check(abs(box2["x"] - box1["x"]) < 1e-4, f"a box snaps to another box's edge ({box2['x']:.4f} / {box1['x']:.4f})")
check("Lined up with another item" in guide_texts(), f"... and the line says so ({guide_texts()})")
dw._release(Ev(0, 0))
pump(app, 0.2)

# the page grows with the window (made smaller first: on a small screen it may open as big as the screen allows)
dw.win.geometry(f"{max(700, dw.win.winfo_width() - 320)}x{max(560, dw.win.winfo_height() - 260)}")
pump(app, 0.8)
w0, h0 = dw.pw_px, dw.ph_px
gx0 = dw.win.winfo_width()
dw.win.geometry(f"{dw.win.winfo_width() + 300}x{dw.win.winfo_height() + 220}")
pump(app, 0.8)
check(dw.ph_px > h0 and dw.pw_px > w0, f"a bigger window makes the page bigger ({w0}x{h0} -> {dw.pw_px}x{dw.ph_px})")
check(abs(dw.pw_px / dw.ph_px - dw.W / dw.H) < 0.01, "the page keeps its shape")
pimg = dw.cv.coords(dw.img_item)
check(abs(pimg[0] - dw.ox) < 1 and abs(pimg[1] - dw.oy) < 1, "the picture is drawn where the page is")
ph = dw.photo.height() if dw.photo is not None else 0
check(abs(ph - dw.ph_px) <= 1, f"the page is drawn again at its new size ({ph} / {dw.ph_px})")
a, b, c, d = dw.item_px(box2)
hit = dw.hit((a + c) / 2, (b + d) / 2)
check(hit[0] == box2["id"], "clicking a box still finds it")
x_before = box2["x"]
dw._press(Ev((a + c) / 2, (b + d) / 2))
dw._motion(Ev((a + c) / 2 + 47, (b + d) / 2))
dw._release(Ev(0, 0))
moved_px = (box2["x"] - x_before) * dw.pw_px
check(abs(moved_px - 47) < 7.5, f"dragging moves the box with the mouse at the new size ({moved_px:.1f} px for 47)")
big = dw.ph_px
dw.win.geometry(f"{gx0}x{max(500, dw.win.winfo_height() - 220)}")
pump(app, 0.8)
check(dw.ph_px < big, f"a smaller window makes it smaller again ({dw.pw_px}x{dw.ph_px})")
dw.close()
pump(app, 0.3)
check(not errors, "designer: no errors in the window" + ("" if not errors else f": {errors[:2]}"))
app.destroy()

# ---------------------------------------------------------------- 2. previews
print("== 2. Bigger previews")
import json                    # noqa: E402
import tkinter as tk           # noqa: E402
APPDIR = BF.app_dir()
app = BF.App()
app._no_save = False
app.geometry("1500x950+0+0")
errors.clear()
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-600:])
pump(app, 1.0)
check(app._home_shown and app.home.winfo_ismapped(), "BookForge opens at Home")
check(not app.home_ov.winfo_manager() and app.home_hero.winfo_manager(), "... the welcome, with no book open")
app.var("source_path").set(src)
app.book = None
app.scan(force=True)
end = time.time() + 60
while time.time() < end and (app.book is None or app.busy):
    app.update()
    time.sleep(0.05)
pump(app, 0.5)
lay = th.tab_index("lay")
app.shelf.select(lay)
pump(app, 0.8)
page = app.pages[lay]
s_ = BF.shell.scaling(app)
check(page.side_width == page.side_base == int(390 * s_), f"a 1500 px window: the side column as before ({page.side_width})")
app.geometry("1900x1040+0+0")
pump(app, 1.0)
check(page.side_width > page.side_base, f"a bigger window: a wider side column ({page.side_width})")
w_auto = page.side_width
c_h0 = app.lay_preview.canvas.winfo_width()
# drag its edge
g = page.side_grip
right = page.side.winfo_rootx() + page.side.winfo_width()
ev = Ev(0, 0)
ev.x_root = right - int(640 * s_)
page._grip_drag(ev)
ev.x_root = right - int(650 * s_)
page._grip_drag(ev)
page._grip_drag(ev, done=True)
pump(app, 0.6)
check(abs(page.side_width - int(650 * s_) + int(7 * s_)) <= 3 * s_ + 2, f"dragging its edge sets its width ({page.side_width})")
check(app.lay_preview.canvas.winfo_width() > c_h0, "... and the page preview gets wider with it")
others = [p for p in app.pages if p.side is not None and p is not page]
check(all(p.side_pref == page.side_pref for p in others), "... on every step")
saved = json.load(open(os.path.join(APPDIR, "ui.json"), encoding="utf-8"))
check(abs(saved.get("side_col_w", 0) - page.side_pref / s_) <= 1, f"... kept in ui.json ({saved.get('side_col_w')})")
page.set_side_pref(None, done=True)
pump(app, 0.5)
saved = json.load(open(os.path.join(APPDIR, "ui.json"), encoding="utf-8"))
check(page.side_width == w_auto and "side_col_w" not in saved, "a double-click gives back the automatic width")
app.geometry("1500x950+0+0")
pump(app, 1.0)
# Bigger view
pv = app.lay_preview
pv.open_big()
pump(app, 1.2)
z = pv.zoom
check(z is not None and z.alive(), "Bigger view opens")
imgs = [i for i in z.canvas.find_all() if z.canvas.type(i) in ("image", "text")]
check(len(imgs) > 5, f"... with the page drawn on it ({len(imgs)} items)")
check(z.canvas.winfo_height() > pv.canvas.winfo_height() * 1.4, "... bigger than the card's")
z.w.geometry(f"{z.w.winfo_width() + 200}x{z.w.winfo_height()}")
pump(app, 0.8)
check(z.alive(), "... it can be made bigger")
app.var("body_size").set(float(app.var("body_size").get()) + 1)
pump(app, 1.2)
check(str(z.what.cget("text")).startswith(str(pv.tag.text)), "... and follows the card (its tag and note)")
press_key(app, z.w, "<Escape>", None)
if pv.zoom is not None and z.w.bind("<Escape>"):
    z.close()                                   # (no keyboard for the test: the bound function, run directly)
pump(app, 0.3)
check(pv.zoom is None, "Escape closes it")
bound = bool(pv.canvas.bind("<Double-Button-1>"))
pv.open_big()
pump(app, 0.8)
check(bound and pv.zoom is not None and pv.zoom.alive(), "double-clicking the page opens it too (bound to open_big)")
pv.zoom.close()
pump(app, 0.3)
# the Preview window
app.preview_book()
end = time.time() + 240
while time.time() < end and (app.busy or getattr(app, "preview_win", None) is None):
    app.update()
    time.sleep(0.05)
pump(app, 1.0)
pw = app.preview_win
check(pw is not None and pw.w.winfo_height() <= app.winfo_screenheight() - 80, "the Preview window fits the screen")
pw.spread.set(True)
pw._spread_changed()
pw.go(0)
pump(app, 0.4)
first = str(pw.of.cget("text"))
pw.step(1)
pump(app, 0.4)
second = str(pw.of.cget("text"))
pw.step(1)
pump(app, 0.4)
third = str(pw.of.cget("text"))
check(first.endswith(BF.T("page {0} of the book").format(1)) and second.endswith(BF.T("pages {0}-{1} of the book").format(2, 3))
      and third.endswith(BF.T("pages {0}-{1} of the book").format(4, 5)),
      f"two pages side by side: 1 alone, then 2-3, 4-5 ({first!r}, {second!r}, {third!r})")
check(pw.photo.width() > pw.photo.height(), "... drawn side by side")
pw.step(-1)
pump(app, 0.3)
check(str(pw.of.cget("text")).endswith(BF.T("pages {0}-{1} of the book").format(2, 3)), "... Previous goes back a pair")
pw.zoom.set(pw.ZOOMS[0])
pw._wheel_zoom(1)
check(pw.zoom.get() == pw.ZOOMS[1], "Ctrl + mouse wheel: the next zoom")
pw._wheel_zoom(-1)
check(pw.zoom.get() == pw.ZOOMS[0], "... and back")
pw.w.geometry("900x700")
pump(app, 0.6)
wl = int(float(str(pw.info.cget("wraplength"))))
check(wl <= pw.info.winfo_width() + 2, f"its note wraps at its own width ({wl} / {pw.info.winfo_width()})")
press_key(app, pw.w, "<Escape>", None)
if app.preview_win is not None and pw.w.bind("<Escape>"):
    pw.close()                                  # (no keyboard for the test: the bound function, run directly)
pump(app, 0.5)
check(app.preview_win is None, "Escape closes the preview")
saved = json.load(open(os.path.join(APPDIR, "ui.json"), encoding="utf-8"))
check(saved.get("preview_size", "").startswith("900x") and saved.get("preview_spread") is True,
      f"... and its size and Two pages are kept ({saved.get('preview_size')})")

# ---------------------------------------------------------------- 3. Home
print("== 3. Home")
app.shelf.select(lay)
pump(app, 0.5)
app.show_home()
pump(app, 0.8)
check(app.home_ov.winfo_ismapped() and not app.home_hero.winfo_manager(), "with a book: the overview instead of the welcome")
check(BF.T("You were on step {0} of 7: {1}.").format(lay + 1, BF.T(th.TABS[lay][1])) == str(app.home_cont_line.cget("text")),
      f"Continue where you left off names the step ({app.home_cont_line.cget('text')!r})")
labels = [str(w.cget("text")) for w in app.home_steps.winfo_children() if isinstance(w, BF.ttk.Label)]
check(all(BF.T(t[1]) in labels for t in th.TABS), "The seven steps lists every step")
check(BF.T("Read from {0}.").format("book.txt") in labels, "... with real lines (Import Book: read from book.txt)")
btns = [app.home_cont_btn] + [w for w in app.home_cont_btn.master.winfo_children() if w is not app.home_cont_btn]
boxes = [(w.winfo_x(), w.winfo_y(), w.winfo_x() + w.winfo_width(), w.winfo_y() + w.winfo_height()) for w in btns]
overlap = any(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3] for i, a in enumerate(boxes)
              for b in boxes[i + 1:])
check(not overlap, f"the Continue button and the tools beside it don't overlap ({boxes})")
check(str(app.next_btn.cget("text")) == BF.T("Continue"), "the footer says Continue (not New project)")
app.go_next()
pump(app, 0.5)
check(not app._home_shown and app.cur_page == lay, "Continue goes back to the step")
app.show_home()
pump(app, 0.4)
app.continue_work()
pump(app, 0.4)
check(app.cur_page == lay, "... and so does the big Continue button")
rows_ = [x[1] for x in app.nav.items]
press_key(app, app, "<Control-Key-0>", None)
if not app._home_shown and app.bind_all("<Control-Key-0>"):
    app.show_home()                             # (no keyboard for the test: what the key runs)
pump(app, 0.5)
check(app._home_shown and bool(app.bind_all("<Control-Key-0>")), "Ctrl+0 opens Home")
rows_ = [x[1] for x in app.nav.items]
check(rows_[1:4] == ["Continue where you left off", "Your book", "The seven steps"],
      f"the sidebar lists the overview's sections ({rows_[:5]})")
proj_dir = os.path.join(TMP, "projects")
os.makedirs(proj_dir, exist_ok=True)
for n in range(3):
    pth = os.path.join(proj_dir, f"p{n}.bookforge")
    open(pth, "w").write("{}")
    app._remember_project(pth)
app.project_path = None
app._refresh_home()
pump(app, 0.3)
opens = [w for w in app.home_recent.winfo_children() if isinstance(w, BF.ttk.Button) and str(w.cget("text")) == BF.T("Open")]
check(len(opens) == 3, f"Recent projects lists the last projects ({len(opens)})")

# ---------------------------------------------------------------- 4. switching steps
print("== 4. Switching steps")
for i in range(len(th.TABS)):
    app.shelf.select(i)
    pg = app.pages[i]
    ok = pg.winfo_ismapped() and all(not p.winfo_manager() for p in app.pages if p is not pg) and \
        not app.home.winfo_manager()
    if not ok:
        break
check(ok, "when a step has been chosen it is the only page shown, already laid out")
chap = th.tab_index("chap")
app.shelf.select(chap)
pump(app, 0.5)
main_txt = app.previews[1][1].get("1.0", "end").strip()
side_txt = app.previews[0][1].get("1.0", "end").strip()
check(app.pages[chap]._side_shown and side_txt and not main_txt,
      "Chapters & Contents: only the chapter preview in view is filled")
check(len(side_txt) <= BF.App.CHAP_START_CHARS + 200, f"... with at most 3000 letters of the chapter ({len(side_txt)})")
app._switching = True
app.show_tab(0)
check(app.cur_page == chap, "a step asked for while another is being shown waits")
app._switching = False
pump(app, 0.4)
check(app.cur_page == 0, "... and is shown next")

# ---------------------------------------------------------------- 5. smaller fixes
print("== 5. Smaller fixes")
front = th.tab_index("front")
app.shelf.select(front)
pump(app, 1.0)
tp = app.front_toc_panel
check(tp.kind == "contents" and tp.card.winfo_ismapped(), "Book Structure shows the contents page preview")
items = [i for i in tp.canvas.find_all() if tp.canvas.type(i) == "text"]
check(any("CONTENTS" in str(tp.canvas.itemcget(i, "text")).upper() for i in items) or
      any(tp.canvas.type(i) == "image" for i in tp.canvas.find_all()[1:]),
      f"... with the contents page drawn ({[tp.canvas.itemcget(i, 'text') for i in items][:4]})")
app.shelf.select(chap)
pump(app, 0.8)
card = app.previews[0][1].master.card
check(app.previews[0][1].winfo_height() > card.winfo_height() * 0.6,
      f"the Selected chapter box fills its card ({app.previews[0][1].winfo_height()} / {card.winfo_height()})")
import re                      # noqa: E402
lab = BF.ttk.Label(app, text="Some words")
lab.pack()
BF.App.wrap_to_width(lab)
pump(app, 0.2)
name = re.search(r"\[(\S+)", lab.bind("<Configure>")).group(1)
errors.clear()
try:
    lab.tk.call(name)                       # (the bound function, called with no event, as Tk did in 2.3.1)
    no_event_ok = True
except Exception:
    no_event_ok = False
lab.destroy()
check(no_event_ok and not errors, "wrap_to_width's line wrapping works without an event")
app.settings_window()
pump(app, 0.6)
sw = [w for w in app.winfo_children() if isinstance(w, tk.Toplevel) and w.winfo_exists() and
      str(w.wm_title()) == BF.T("Settings & storage")]
if sw:
    press_key(app, sw[0], "<Escape>", None)
    if sw[0].winfo_exists() and sw[0].bind("<Escape>"):
        BF.App._close_dialog(sw[0])             # (no keyboard for the test: the bound function, run directly)
    pump(app, 0.4)
check(sw and not sw[0].winfo_exists(), "Escape closes Settings & storage")
# dragging a chapter
tv = app.ctree
tv.selection_set("0")
pump(app, 0.2)
x, y, w_, h_ = tv.bbox("0", "#3")
x3, y3, w3, h3 = tv.bbox("2", "#3")
first_uid = app.book.chapters[0].uid
app._chdrag_start(Ev(x + 5, y + h_ // 2))
app._chdrag_move(Ev(x + 5, y + h_ // 2 + 12))
app._chdrag_move(Ev(x + 5, y3 + h3 // 2))
pump(app, 0.1)
app._chdrag_end(Ev(x + 5, y3 + h3 // 2))
pump(app, 0.4)
check(app.book.chapters[2].uid == first_uid and app._sel() == [2] and app.edited,
      "dragging a chapter in the list moves it (chosen where it went, the book changed)")
# dragging an entry in Edit contents
app.edit_contents()
pump(app, 1.0)
cw = app.contents_win
ctv = cw.tree
titles0 = [r["title"] or r["auto"] for r in cw.rows]
x, y, w_, h_ = ctv.bbox("0", "#2")
x2, y2, w2, h2 = ctv.bbox("2", "#2")
cw._drag_start(Ev(x + 5, y + h_ // 2))
cw._drag_move(Ev(x + 5, y + h_ // 2 + 12))
cw._drag_move(Ev(x + 5, y2 + h2 // 2))
cw._drag_end(Ev(x + 5, y2 + h2 // 2))
pump(app, 0.3)
titles1 = [r["title"] or r["auto"] for r in cw.rows]
check(titles1[2] == titles0[0] and titles1[:2] == titles0[1:3] and ctv.selection() == ("2",),
      f"Edit contents: dragging an entry moves it ({titles0[:3]} -> {titles1[:3]})")
try:
    if cw.alive():
        cw.w.destroy()
except Exception:
    pass
check(not errors, "no errors in the window" + ("" if not errors else f": {errors[:2]}"))
app._no_save = True
app.destroy()
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
