"""Debug (checks branch only): how long Tk's update() takes while BookForge makes a preview."""
import os
import sys
import tempfile
import time
import _tkinter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
TMP = tempfile.mkdtemp(prefix="bf_dbg_")
os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
import BookForge as BF  # noqa: E402
big = os.path.join(TMP, "big.txt")
with open(big, "w", encoding="utf-8") as f:
    for i in range(1, 41):
        f.write(f"Chapter {i}\n\n" + ("The lantern burned all night by the harbour wall. " * 40 + "\n\n") * 6)
app = BF.App()
app._no_save = True
app.geometry("1400x900+0+0")
app.var("source_path").set(big)
app.scan(force=True)
t0 = time.time()
while app.busy and time.time() - t0 < 60:
    app.update()
    time.sleep(0.02)
print("DEBUG read", app.book and len(app.book.chapters), flush=True)
for way in ("update", "dooneevent"):
    t0 = time.time()
    app.preview_book()
    print(f"DEBUG {way}: preview_book returned after {time.time() - t0:.2f} s, busy={app.busy}", flush=True)
    longest, calls = 0.0, 0
    while app.busy and time.time() - t0 < 120:
        a = time.time()
        if way == "update":
            app.update()
        else:
            n = 0
            while n < 500 and app.tk.dooneevent(_tkinter.ALL_EVENTS | _tkinter.DONT_WAIT):
                n += 1
        longest = max(longest, time.time() - a)
        calls += 1
        time.sleep(0.01)
    print(f"DEBUG {way}: the preview took {time.time() - t0:.2f} s; {calls} calls, the longest {longest:.2f} s; "
          f"status {app.status.cget('text')!r}", flush=True)
    if getattr(app, "preview_win", None) is not None and app.preview_win.alive():
        app.preview_win.close()
    app.update()
print("0 failure(s)")
app.destroy()
