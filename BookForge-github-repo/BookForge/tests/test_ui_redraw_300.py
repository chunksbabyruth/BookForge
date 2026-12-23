"""3.0: making the window again (dark / light, interface language - and later the layout) loses nothing.

Two things were lost in 2.5.0:
- B-01: the Book Editor's Undo and Redo steps (an edit could not be undone after switching dark / light);
- B-02: the Preview window closed and did not come back.
And B-05: what was left of the old window was let go of while the next preview was being made, which held it up.
Checked, for dark / light and for the language, twice in a row, with the Book Editor shown and with another step
shown: the edit is kept, Undo and Redo work as before, another chapter's Undo isn't mixed up with it; the preview
is open again on the same page, view and zoom, says when it was made, and its files are still there; previews after
many redraws are as quick as the first.
Run: python tests/test_ui_redraw_300.py"""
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
TMP = tempfile.mkdtemp(prefix="bf_redraw300_")
os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
FAILS = []


def check(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg, flush=True)
    if not ok:
        FAILS.append(msg)


try:
    import tkinter as tk
    from tkinter import messagebox
    _r = tk.Tk()
    _r.destroy()
except Exception as e:                                   # noqa: BLE001
    print(f"SKIP: no display ({e})")
    sys.exit(0)
import BookForge as BF                                   # noqa: E402
import bf_theme as th                                    # noqa: E402

messagebox.showinfo = lambda *a, **k: None
messagebox.showwarning = lambda *a, **k: None
messagebox.askyesno = lambda *a, **k: True
ERRORS = []

src = os.path.join(TMP, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    for n in range(1, 7):
        f.write(f"Chapter {n}: Part {n}\n\n" + "".join(
            f"Paragraph {n}-{k} says a few words about the fog and the tower. " * 5 + "\n\n" for k in range(20)))


def pump(app, t=0.3, cond=None, limit=60):
    end = time.time() + (t if cond is None else limit)
    while time.time() < end:
        app.update()
        if cond is not None and cond():
            app.update()
            return True
        time.sleep(0.01)
    return cond is None


app = BF.App()
app.report_callback_exception = lambda *a: ERRORS.append(repr(a[1]))
app.geometry("1400x900+0+0")
pump(app, 1)
app.var("source_mode").set("file")
app.var("source_path").set(src)
app.scan(force=True)
pump(app, cond=lambda: app.book is not None and not app.busy)
pump(app, 0.6)
STEP = {k: i for i, (k, _l, _c) in enumerate(th.TABS)}


def show(step):
    app.shelf.select(STEP[step])
    pump(app, 0.5)


def text():
    return app.editor.txt.get("1.0", "end")


def edit(words):
    app.editor._snap(force=True)
    app.editor.txt.insert("2.0", words)
    app.editor.dirty = True
    pump(app, 0.2)


def redraw(how):
    if how == "theme":
        app.toggle_dark()
    else:
        app.set_ui_language("es" if redraw.lang == "en" else "en")
        redraw.lang = "es" if redraw.lang == "en" else "en"
    pump(app, 0.8)


redraw.lang = "en"


def preview():
    t = time.time()
    app.preview_book()
    ok = pump(app, cond=lambda: getattr(app, "preview_win", None) is not None and not app.busy, limit=120)
    pump(app, 0.2)
    return ok, time.time() - t


# ---- Undo and Redo
show("edit")
for how in ("theme", "language"):
    app.editor.select(0)
    pump(app, 0.2)
    before = text()
    edit("FIRST ")
    edit("SECOND ")
    redraw(how)
    redraw(how)
    check("FIRST" in text() and "SECOND" in text(), f"{how}: the edits are kept after two redraws")
    check(len(app.editor.undo_stack) == 2, f"{how}: both Undo steps are kept ({len(app.editor.undo_stack)})")
    app.editor.undo()
    check("SECOND" not in text() and "FIRST" in text(), f"{how}: Undo takes the last edit back")
    redraw(how)
    app.editor.redo()
    check("SECOND" in text(), f"{how}: Redo works after another redraw")
    app.editor.undo()
    app.editor.undo()
    check(text() == before, f"{how}: Undo goes all the way back to the text as it was")

app.editor.select(1)
pump(app, 0.2)
edit("THIRD ")
show("lay")
redraw("theme")                      # (another step is shown: the editor isn't loaded again yet)
redraw("theme")
show("edit")
check(app.editor.cur == 1 and len(app.editor.undo_stack) == 1, "with another step shown: Undo is kept too")
app.editor.undo()
check("THIRD" not in text(), "... and works when the Book Editor is shown again")
edit("FOURTH ")
show("lay")
redraw("theme")
show("edit")
app.editor.select(2)
pump(app, 0.2)
check(not app.editor.undo_stack, "another chapter doesn't get the first one's Undo")

# ---- the Preview window
ok, first = preview()
check(ok, f"a preview is made ({first:.1f} s)")
pw = app.preview_win
pw.zoom.set(pw.ZOOMS[1])
pw.go(6)
pump(app, 0.3)
made, folder, pages = pw.result["made_at"], pw.result["dir"], len(pw.items)
for how in ("theme", "language"):
    old = app.preview_win
    redraw(how)
    pw = app.preview_win
    check(pw is not None and pw is not old and pw.alive(), f"{how}: the preview is open again")
    if pw is None:
        continue
    check(pw.i == 6 and len(pw.items) == pages, f"{how}: ... on the page it showed ({pw.i + 1} of {len(pw.items)})")
    check(pw.zoom.get() == pw.ZOOMS[1], f"{how}: ... at the same zoom")
    check(os.path.isdir(folder) and pw.result["dir"] == folder and pw.result["made_at"] == made,
          f"{how}: ... with the same files, made when they were made")
pw.close()
pump(app, 0.2)
check(app.preview_win is None and not os.path.isdir(folder), "closing it removes its files, as before")
redraw("theme")
check(app.preview_win is None, "a closed preview stays closed")

# ---- previews after many redraws
for _ in range(8):
    app.toggle_dark()
    pump(app, 0.2)
ok, later = preview()
check(ok and later < max(6.0, first * 4), f"after 8 more redraws a preview is as quick ({first:.1f} s, now {later:.1f} s)")
check(not ERRORS, f"no errors along the way ({ERRORS[:2]})")
app.destroy()
print("\n%d failure(s)" % len(FAILS))
for f in FAILS:
    print("  -", f)
sys.exit(1 if FAILS else 0)
