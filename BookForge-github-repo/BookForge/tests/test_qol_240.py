"""2.4.0 quality-of-life update: the changes Robert asked for (2026-12-09) and the fixes from the review.

Checked (each part says what it checks):
- the page designer: the line a box snaps to shows while the box is dragged (vertical and horizontal, with its
  name), and goes when the box is let go; edges being resized and the ends of a line snap too; boxes snap to each
  other; the page grows and shrinks with the window and dragging still lands where the mouse is.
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

# the page grows with the window
w0, h0 = dw.pw_px, dw.ph_px
gx0 = dw.win.winfo_width()
dw.win.geometry(f"{dw.win.winfo_width() + 300}x{dw.win.winfo_height() + 200}")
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
dw.win.geometry(f"{gx0 - 200}x{dw.win.winfo_height() - 300}")
pump(app, 0.8)
check(dw.ph_px < h0 + 200, f"a smaller window makes it smaller again ({dw.pw_px}x{dw.ph_px})")
dw.close()
pump(app, 0.3)
check(not errors, "no errors in the window" + ("" if not errors else f": {errors[:2]}"))

app.destroy()
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
