"""Diagnostics for BookForge 2.4.0 (not part of the app): what the window shows while a step is switched.

python probe_switch_frames.py <app folder> <label> <out folder> [hold=1|0]
Records, for a row of step switches: the time the switch takes, how busy the window stays afterwards, and screen
grabs of the pages' area taken as fast as possible meanwhile - each grab is compared with the page before and the
page after: a grab like neither of them is a "mixed" frame (parts of both, or a half-drawn page)."""
import json
import os
import sys
import tempfile
import threading
import time

APP, LABEL, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
HOLD = (sys.argv[4] if len(sys.argv) > 4 else "1") == "1"
FLAGS = int(sys.argv[5], 0) if len(sys.argv) > 5 else None
sys.path.insert(0, APP)
os.chdir(APP)
TMP = tempfile.mkdtemp(prefix="bf_probe_")
os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
os.makedirs(OUT, exist_ok=True)

from PIL import Image, ImageChops, ImageGrab, ImageStat   # noqa: E402
import BookForge as BF          # noqa: E402
import bf_theme as th           # noqa: E402
import bf_ui_shell as shell     # noqa: E402

if hasattr(shell, "HOLD_PAINT"):
    shell.HOLD_PAINT = HOLD
if FLAGS is not None and hasattr(shell, "HOLD_REDRAW"):
    shell.HOLD_REDRAW = FLAGS

src = os.path.join(TMP, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    for i in range(1, 25):
        f.write(f"Chapter {i}\n\n" + ("The lantern burned all night by the harbour wall. " * 40 + "\n\n") * 6)

app = BF.App()
app._no_save = True
app.geometry("1600x1000+0+0")


def pump(t):
    end = time.perf_counter() + t
    while time.perf_counter() < end:
        app.update()
        time.sleep(0.003)


pump(1.5)
app.var("source_path").set(src)
app.book = None
app.scan(force=True)
end = time.time() + 120
while time.time() < end and (app.book is None or app.busy):
    app.update()
    time.sleep(0.05)
pump(8.0)                       # (every step made ready in the background)
holder = app.__dict__.get("_pages_holder") or app.pages[0].master


def box():
    holder.update_idletasks()
    x, y = holder.winfo_rootx(), holder.winfo_rooty()
    return (x, y, x + holder.winfo_width(), y + holder.winfo_height())


def small(im):
    return im.convert("L").resize((200, 130), Image.BILINEAR)


def diff(a, b):
    return ImageStat.Stat(ImageChops.difference(a, b)).mean[0]


def grab(bb):
    return ImageGrab.grab(bbox=bb, all_screens=False)


seq = [("src", "info"), ("info", "front"), ("front", "chap"), ("chap", "lay"), ("lay", "edit"), ("edit", "out"),
       ("out", "home"), ("home", "lay"), ("lay", "chap"), ("chap", "front"), ("front", "info"), ("info", "out")]
results = []


def go(key):
    if key == "home":
        app.show_home()
    else:
        app.shelf.select(th.tab_index(key))


for a, b in seq:
    go(a)
    pump(1.5)
    bb = box()
    before = grab(bb)
    frames, stop = [], threading.Event()

    def grabber():
        while not stop.is_set():
            t = time.perf_counter()
            try:
                frames.append((t, grab(bb)))
            except Exception:
                pass

    th_ = threading.Thread(target=grabber, daemon=True)
    th_.start()
    time.sleep(0.12)
    t0 = time.perf_counter()
    go(b)
    t1 = time.perf_counter()
    passes = []
    end = time.perf_counter() + 1.6
    while time.perf_counter() < end:
        s_ = time.perf_counter()
        app.update()
        passes.append((round((s_ - t0) * 1000), round((time.perf_counter() - s_) * 1000)))
        time.sleep(0.003)
    stop.set()
    th_.join(2)
    pump(0.5)
    after = grab(bb)
    if (a, b) in (("chap", "lay"), ("out", "home")):
        after.convert("RGB").resize((after.width // 2, after.height // 2)).save(os.path.join(OUT, f"{LABEL}_{a}-{b}_after.png"))
    sb, sa = small(before), small(after)
    base = diff(sb, sa)
    kinds = []
    first_new, last_mixed, mixed_imgs = None, None, []
    for t, im in frames:
        if t < t0:
            continue
        si = small(im)
        db, da = diff(si, sb), diff(si, sa)
        k = "old" if db < 1.5 else ("new" if da < 1.5 else "mixed")
        kinds.append((round((t - t0) * 1000), k, round(db, 1), round(da, 1)))
        if k == "new" and first_new is None:
            first_new = round((t - t0) * 1000)
        if k == "mixed":
            last_mixed = round((t - t0) * 1000)
            if len(mixed_imgs) < 2:
                mixed_imgs.append(im)
    for n, im in enumerate(mixed_imgs):
        im.convert("RGB").resize((im.width // 2, im.height // 2)).save(
            os.path.join(OUT, f"{LABEL}_{a}-{b}_mixed{n}.png"))
    busy = sum(d for _t, d in passes)
    long_ = [(t, d) for t, d in passes if d > 16]
    results.append({"from": a, "to": b, "switch_ms": round((t1 - t0) * 1000), "busy_ms_1600": busy,
                    "passes_over_16ms": long_[:30], "frames": len(kinds),
                    "mixed": sum(1 for k in kinds if k[1] == "mixed"),
                    "first_new_ms": first_new, "last_mixed_ms": last_mixed, "before_after_diff": round(base, 1),
                    "kinds": kinds[:80]})
    print(f"{LABEL} {a}->{b}: switch {results[-1]['switch_ms']} ms, busy {busy} ms, frames {len(kinds)}, "
          f"mixed {results[-1]['mixed']}, first new {first_new} ms, last mixed {last_mixed}", flush=True)

with open(os.path.join(OUT, f"{LABEL}.json"), "w", encoding="utf-8") as f:
    json.dump({"label": LABEL, "hold": HOLD, "screen": [app.winfo_screenwidth(), app.winfo_screenheight()],
               "results": results}, f, indent=1)
app.destroy()
