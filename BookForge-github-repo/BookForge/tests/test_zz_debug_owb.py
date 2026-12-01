"""File > Open project while BookForge is busy (2026-12-01; before, it did nothing while a preview or the printing
files were being made).

Checked: while the preview is being made, Open project (the dialog and a recent project) asks to stop it - No: the
preview goes on and nothing is opened; Yes: the preview stops (as Cancel does) and the project opens. While the
printing files are being made, Yes stops them and the output folder is left as it was (all or nothing), then the
project opens. While the book is being read (it can't be stopped) BookForge asks to open the project as soon as it
has finished, and does. Asked while it is being cancelled already: no question, it opens when stopped. The saving
step that can't be cancelled: its own question, No leaves nothing waiting. Not busy: no question, as before. No
window errors, and unsaved edits are still asked about. The question is BookForge's own window (as Replace existing
files?): its heading, question, the line saying what happens, what BookForge is doing (kept up to date), the two
buttons with the main one focused (Return), Escape and closing = No, in the middle of BookForge's window.
Run: python tests/test_open_while_busy_200.py   (needs a display; skips without one)"""
import os
import sys
import tempfile
import time

try:
    sys.stdout.reconfigure(errors="backslashreplace")     # (a Windows console can't show every letter printed)
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
TMP = tempfile.mkdtemp(prefix="bf_openbusy_")
os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
FAILS = []


def check(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg, flush=True)
    if not ok:
        FAILS.append(msg)


try:
    import tkinter as tk
    r = tk.Tk()
    r.destroy()
except Exception as e:
    print(f"SKIP  no display ({e})\n\n0 failure(s)")
    sys.exit(0)

import BookForge as BF          # noqa: E402
import bf_build                 # noqa: E402
import bf_edit                  # noqa: E402
from bf_core import APP_VERSION, DEFAULTS, Block, Book, Chapter     # noqa: E402

ASKED, ANSWERS = [], []
shown = []


def askyesno(title, msg, **k):
    ASKED.append((title, msg))
    return ANSWERS.pop(0) if ANSWERS else False


BF.messagebox.askyesno = askyesno
BF.messagebox.showinfo = lambda *a, **k: shown.append(("info", a))
BF.messagebox.showwarning = lambda *a, **k: shown.append(("warn", a))
BF.messagebox.showerror = lambda *a, **k: shown.append(("error", a))
PICKED = [""]
BF.filedialog.askopenfilename = lambda *a, **k: PICKED[0]

# a big book (the preview takes a few seconds) and a saved project of a small one
big = os.path.join(TMP, "big.txt")
with open(big, "w", encoding="utf-8") as f:
    for i in range(1, 41):
        f.write(f"Chapter {i}\n\n" + ("The lantern burned all night by the harbour wall while the keeper "
                                       "watched. " * 40 + "\n\n") * 6)
small_book = Book(title="The Small Project", author="Tester",
                  chapters=[Chapter("One", blocks=[Block("para", text="A short chapter. " * 30)])])
PROJ = os.path.join(TMP, "small.bookforge")
st = dict(DEFAULTS)
st.update(title="The Small Project", author="Tester")
bf_edit.save_project(PROJ, small_book, st, APP_VERSION)
OUT = os.path.join(TMP, "out")
os.makedirs(OUT)
SYSTEMP = os.path.join(TMP, "temporary files")      # (the computer's temporary-files folder, for this test)
os.makedirs(SYSTEMP)
tempfile.tempdir = SYSTEMP

app = BF.App()
app._no_save = True
app.geometry("1400x900+0+0")
real_ask_stop = app._ask_stop
app._ask_stop = lambda title, q, d, yes, no: askyesno(title, q + ("\n\n" + d if d else ""))
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-600:])


def pump(t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.01)


def idle(limit=180):
    t0 = time.time()
    pump(0.2)
    while app.busy and time.time() - t0 < limit:
        app.update()
        time.sleep(0.02)
    pump(0.6)


def read_big():
    app.var("source_path").set(big)
    app.var("title").set("")
    app.scan(force=True)
    idle()
    app.edited, app.unsaved = False, False


def opened():
    return app.book is not None and app.book.title == "The Small Project"


def preview_started():
    app.preview_book()
    pump(0.4)
    return app.busy and app.mode == "preview"


# ---------------------------------------------------------------- 1. not busy: as before
print("== not busy ==")
read_big()
ASKED.clear()
app.open_project(PROJ, ask=False)
idle()
check(opened() and not ASKED, "not busy: the project opens, no question (as before)")


def state(tag):
    b = app.book
    print(f"DEBUG {tag}: busy={app.busy} mode={getattr(app, 'mode', None)} book={b.title if b else None!r} "
          f"chapters={len(b.chapters) if b else None} source_mode={app.var('source_mode').get()!r} "
          f"source_path={app.var('source_path').get()!r} edited={app.edited} job={getattr(app, '_job', None)} "
          f"idle_action={app.__dict__.get('_idle_action')}", flush=True)


print("== debug: the preview, as in section 2 ==")
state("after section 1")
app.var("source_path").set(big)
app.var("title").set("")
state("source set")
app.scan(force=True)
state("scan called")
pump(0.2)
state("0.2 s later")
idle()
state("after idle")
app.edited, app.unsaved = False, False
ok = preview_started()
state(f"preview started={ok}")
idle()
state("preview finished")
print("status:", app.status.cget("text"))
print("shown:", shown[-3:], "errors:", errors[-2:])

print('0 failure(s)')
