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

import _tkinter                 # noqa: E402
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

_fast_typeset = bf_build.typeset


def steady_typeset(book, s, pdf_path, log, progress=None):
    """The typesetting at a steady pace (every page / paragraph event waits 5 ms), so the big book's preview takes
    a few seconds however fast the computer - GitHub's Macs typeset it in under half a second, before any question
    could be asked."""
    if progress is not None:
        stop = progress.stop

        def steady_stop():
            time.sleep(0.005)
            return stop() if stop else False
        progress.stop = steady_stop
    return _fast_typeset(book, s, pdf_path, log, progress)


bf_build.typeset = steady_typeset
app = BF.App()
app._no_save = True
app.geometry("1400x900+0+0")
real_ask_stop = app._ask_stop
app._ask_stop = lambda title, q, d, yes, no: askyesno(title, q + ("\n\n" + d if d else ""))
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-600:])


def tick():
    """The window's waiting events, one at a time, for a moment at most. (Tk's update() handles events until none
    is left - on a Mac, while a job animates the progress bar, that can last until the job has finished, so the
    test couldn't look at the window while BookForge works.)"""
    n = 0
    while n < 500 and app.tk.dooneevent(_tkinter.ALL_EVENTS | _tkinter.DONT_WAIT):
        n += 1


def pump(t=0.3):
    end = time.time() + t
    while time.time() < end:
        tick()
        time.sleep(0.01)


def idle(limit=180):
    t0 = time.time()
    pump(0.2)
    while app.busy and time.time() - t0 < limit:
        tick()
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

# ---------------------------------------------------------------- 2. the preview: No
print("== the preview: No ==")
read_big()
ok = preview_started()
ASKED.clear()
ANSWERS[:] = [False]
app.open_project(PROJ, ask=False)
pump(0.3)
still = app.busy
idle()
check(ok and len(ASKED) == 1 and ASKED[0][0] == "Open project" and "making the preview" in ASKED[0][1],
      f"while the preview is made, Open project asks to stop it ({ASKED[:1]})")
check(still and not opened() and "Preview ready" in app.status.cget("text"),
      f"No: the preview goes on to the end and nothing is opened ({app.status.cget('text')})")
if getattr(app, "preview_win", None) is not None:
    app.preview_win.close()
pump(0.2)

# ---------------------------------------------------------------- 3. the preview: Yes (a recent project)
print("== the preview: Yes ==")
read_big()
ok = preview_started()
ASKED.clear()
ANSWERS[:] = [True]
t0 = time.time()
app.open_project(PROJ, ask=False)
idle()
check(ok and len(ASKED) == 1 and opened(), "Yes: the preview stops and the project opens")
check(time.time() - t0 < 8, f"... without waiting for the whole preview ({time.time() - t0:.1f} s)")
check(any("Preview cancelled" in str(x) or "cancelled" in str(x).lower() for x in
          [app.logbox.get("1.0", "end")]), "... the log says the preview was cancelled")

# ---------------------------------------------------------------- 4. File > Open project... during the preview
print("== File > Open project... ==")
read_big()
ok = preview_started()
ASKED.clear()
ANSWERS[:] = [True]
PICKED[0] = PROJ
app.open_project_dialog()
idle()
check(ok and len(ASKED) == 1 and opened(), "File > Open project...: Yes stops the preview, then the file is chosen "
                                           "and the project opens")
PICKED[0] = ""

# ---------------------------------------------------------------- 5. unsaved edits are still asked about
print("== unsaved edits ==")
read_big()
app.unsaved = True
ok = preview_started()
ASKED.clear()
ANSWERS[:] = [True, False]                  # stop the preview: yes; lose the unsaved edits: no
app.open_project(PROJ)                      # (ask=True, as a recent project on the Home page)
idle()
check(ok and len(ASKED) == 2 and "Unsaved edits" in ASKED[1][1] and not opened(),
      f"with unsaved edits: after the preview stops, losing them is still asked about - No keeps the book "
      f"({[a[1][:40] for a in ASKED]})")
app.unsaved = False

# ---------------------------------------------------------------- 6. the printing files: Yes
print("== the printing files ==")
read_big()
for k, v in {"out_dir": OUT, "fmt_pdf": True, "fmt_impose": True, "open_when_done": False}.items():
    app.var(k).set(v)
before = sorted(os.listdir(OUT))
real_typeset = bf_build.typeset


def unhurried(book, s, pdf_path, log, progress=None):
    """The typesetting, slowed down a little (so the question certainly comes before the pages are finished, however
    fast the computer): every page / paragraph event waits 10 ms."""
    if progress is not None:
        stop = progress.stop

        def slow_stop():
            time.sleep(0.01)
            return stop() if stop else False
        progress.stop = slow_stop
    return real_typeset(book, s, pdf_path, log, progress)


bf_build.typeset = unhurried
app.build()
pump(0.4)
building = app.busy and app.mode == "build"
ASKED.clear()
ANSWERS[:] = [True]
app.open_project(PROJ, ask=False)
idle()
bf_build.typeset = real_typeset
check(building and len(ASKED) == 1 and "making the printing files" in ASKED[0][1] and
      "output folder isn't changed" in ASKED[0][1], f"while the printing files are made: asks to stop them "
                                                    f"({ASKED[0][1][:60] if ASKED else None})")
check(sorted(os.listdir(OUT)) == before, f"Yes: they stop and the output folder is as it was - nothing made "
                                        f"({sorted(os.listdir(OUT))})")
check(opened(), "... and the project opens")
check(not [x for x in os.listdir(SYSTEMP) if x.startswith("BookForge-making-")], "no temporary folder left behind")

# ---------------------------------------------------------------- 7. reading the book (can't be stopped)
print("== reading the book ==")
read_big()
_fast_load_book = BF.load_book


def unhurried_load_book(*a, **k):
    """Reading the book, taking a moment (GitHub's Macs read the big book in a fifth of a second, before the
    question could be asked)."""
    time.sleep(1.5)
    return _fast_load_book(*a, **k)


BF.load_book = unhurried_load_book
app.var("source_path").set(big)
app.scan(force=True)
pump(0.05)
reading = app.busy and app.mode == "scan"
ASKED.clear()
ANSWERS[:] = [True]
app.open_project(PROJ, ask=False)
waiting = app.busy
idle()
BF.load_book = _fast_load_book
check(reading and len(ASKED) == 1 and "reading the book" in ASKED[0][1] and "can't be stopped" in ASKED[0][1],
      f"while the book is read: asks to open the project when it has finished ({ASKED[0][1][:50] if ASKED else None})")
check(waiting and opened(), "Yes: BookForge finishes reading, then the project opens")

# ---------------------------------------------------------------- 8. already being cancelled: no question
print("== already cancelling ==")
read_big()
ok = preview_started()
app.cancel_job()
ASKED.clear()
app.open_project(PROJ, ask=False)
idle()
check(ok and not ASKED and opened(), "Cancel pressed first: no question, the project opens when the preview stops")

# ---------------------------------------------------------------- 9. the saving step (can't be cancelled)
print("== saving the finished files ==")
read_big()
app._start("Building your book...")          # (as the build is when its files are being saved: Cancel greyed out)
app.cancel_btn.configure(state="disabled", text="Saving...")
ASKED.clear()
ANSWERS[:] = [False]
app.open_project(PROJ, ask=False)
check(len(ASKED) == 1 and "saving the finished printing files" in ASKED[0][1] and
      app.__dict__.get("_idle_action") is None, "the saving step that can't be cancelled: its own question; No "
                                                "leaves nothing waiting")
ANSWERS[:] = [True]
app.open_project(PROJ, ask=False)
waiting = app.__dict__.get("_idle_action") is not None and not app._cancel.is_set()
app._stop("Finished (test)")
idle()
check(waiting and opened(), "Yes: nothing is cancelled; the project opens once the files are saved")

# ---------------------------------------------------------------- 10. the question window itself
print("== the question window ==")
app._ask_stop = real_ask_stop
seen = []


def walk(w):
    yield w
    for c in w.winfo_children():
        yield from walk(c)


def look(action):
    def go():
        w = getattr(app, "_stop_dialog", None)
        if w is None:
            app.after(50, go)
            return
        try:
            tick()
            t0 = time.time()
            while not (app._job or {}).get("text") and time.time() - t0 < 15:
                pump(0.1)                              # (a job that has just started may not have said anything)
            pump(0.5)                                  # (the line saying what BookForge does follows it)
            labels = [c.cget("text") for c in walk(w) if c.winfo_class() == "TLabel" and str(c.cget("text"))]
            btns = [c for c in walk(w) if c.winfo_class() == "TButton"]
            mx, my = app.winfo_rootx() + app.winfo_width() // 2, app.winfo_rooty() + app.winfo_height() // 2
            inside = (w.winfo_rootx() < mx < w.winfo_rootx() + w.winfo_width() and
                      w.winfo_rooty() < my + app.winfo_height() // 6 and w.winfo_rooty() < my)
            job = dict(app._job or {})
            status = BF.T(job["text"]) if job.get("text") else ""   # (its page count changes as it goes)
            seen.append((labels, [b.cget("text") for b in btns], app.focus_get() is getattr(w, "default_btn", None),
                         inside, w.title(), status))
            if action in ("return", "escape"):          # (a key goes to the focused control)
                w.default_btn.focus_force()
                tick()
                w.default_btn.event_generate("<Return>" if action == "return" else "<Escape>")
            elif action == "close":                      # (the window's close button)
                w.tk.call(w.protocol("WM_DELETE_WINDOW"))
            else:
                btns[0].invoke()                       # (the first button: the "no" one)
        except Exception as e:
            errors.append(f"the question window: {e!r}")
            w.destroy()
    app.after(100, go)


read_big()
ok = preview_started()
answers = []
for act in ("return", "escape", "close", "no"):
    look(act)
    answers.append(app._ask_stop("Open project", "BookForge is making the preview. Stop it and open a project?",
                                 "Nothing has been saved yet, so nothing is lost: click Preview book again any time.",
                                 "Stop and open", "Keep going"))
app.cancel_job()
idle()
first = seen[0] if seen else ([], [], False, False, "", "")
check(ok and "Open project" in first[0] and "BookForge is making the preview. Stop it and open a project?" in first[0]
      and any("Nothing has been saved yet" in t for t in first[0]) and first[4] == "Open project",
      f"the heading, the question and the line saying what happens ({first[0][:3]})")
check(bool(first[5]) and any(t.startswith(first[5]) for t in first[0]),
      f"... and what BookForge is doing now, as the status line says it ({first[5][:60]!r})")
check(first[1] == ["Keep going", "Stop and open"] and first[2], f"two buttons, the main one (Stop and open) has the "
                                                                f"focus ({first[1]}, focused: {first[2]})")
check(answers == [True, False, False, False], f"Return = Stop and open; Escape, closing the window and Keep going = "
                                              f"No ({answers})")
check(first[3], "the window is in the middle of BookForge's window")
check(app.__dict__.get("_stop_dialog") is None and not app.busy, "the window is gone afterwards")
check(not errors, f"no window errors {errors[:1]}")
app.destroy()
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
