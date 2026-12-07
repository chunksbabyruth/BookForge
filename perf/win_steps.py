"""Time switching BookForge's seven steps: for each step, the first visit and a later one.
    python win_steps.py APP_FOLDER LABEL
Prints, per step: 'sync' = choosing the step until Tk has laid the page out and drawn it once (what you wait for
before the page is there), and 'cpu' = all the work in the 0.8 s after choosing it (the panels drawn a moment later
included)."""
import os
import sys
import tempfile
import time

ROOT, LABEL = os.path.abspath(sys.argv[1]), sys.argv[2]
sys.path.insert(0, ROOT)
os.chdir(ROOT)
TMP = tempfile.mkdtemp()
os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
import BookForge as BF  # noqa: E402

src = os.path.join(TMP, "book.md")
with open(src, "w", encoding="utf-8") as f:
    f.write("# The Lighthouse Clockmaker\n\n")
    for n in range(1, 13):
        f.write(f"## Chapter {n}: The Keeper's Bargain {n}\n\n")
        for p in range(14):
            f.write(("The keeper climbed the two hundred and twelve steps while the sea rose and the fog came in "
                     "over the harbour wall, and the clock in the lamp room said nothing at all. ") * 3 + "\n\n")
app = BF.App()
app.geometry("1440x900+0+0")


def pump(t):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.005)


pump(1.5)
app.var("source_path").set(src)
app.book = None
app.scan(force=True)
end = time.time() + 180
while time.time() < end and (app.book is None or app.busy):
    app.update()
    time.sleep(0.03)
pump(float(os.environ.get("BF_WAIT", "2.0")))
names = [t[0] for t in BF.th.TABS]
rows = {n: [] for n in names}
for visit in (1, 2, 3):
    for i, n in enumerate(names):
        c0, t0 = time.process_time(), time.perf_counter()
        app.shelf.select(i)
        app.update_idletasks()
        app.update()
        sync = time.perf_counter() - t0
        end = time.time() + 0.8
        while time.time() < end:
            app.update()
            time.sleep(0.005)
        cpu = time.process_time() - c0
        rows[n].append((sync, cpu))
print(f"== {LABEL}: screen {app.winfo_screenwidth()} x {app.winfo_screenheight()}, scaling {app.tk.call('tk', 'scaling')}")
tot = [[0, 0] for _ in range(3)]
for n in names:
    cells = []
    for v, (sync, cpu) in enumerate(rows[n]):
        cells.append(f"visit {v + 1}: sync {sync * 1000:5.0f} ms, cpu {cpu * 1000:5.0f} ms")
        tot[v][0] += sync
        tot[v][1] += cpu
    print(f"{LABEL:5s} {n:6s} " + " | ".join(cells))
print(f"{LABEL:5s} TOTAL  " + " | ".join(f"visit {v + 1}: sync {a * 1000:5.0f} ms, cpu {b * 1000:5.0f} ms"
                                         for v, (a, b) in enumerate(tot)), flush=True)
app.destroy()
