"""UI Phase 11: making the printing files never replaces files without asking, and never destroys earlier ones.

Checked:
- No files of the same names in the folder: no question, the files are made.
- Files of the same names there (every format: print PDF, imposed PDF, signature files, cover, EPUB, Word, web page,
  text, the printing notes): the question lists exactly them, before anything is made.
  Cancel (the default: Return on the focused Cancel, Escape, closing the window): nothing is made, nothing changes.
  Replace existing files: they are replaced; a file of another name in the folder (and a folder of the user's) is
  untouched. Choose another folder: the files go there; the first folder is untouched.
- All or nothing (Robert, 2026-11-30): the files are made in a temporary folder outside the output folder, every
  requested file is checked, and they go in only when all succeeded. A build that fails half way, makes a broken
  file, or is cancelled leaves the folder exactly as it was (same bytes, no new folder) and no temporary folder
  behind; the error says which step failed.
- Checked again just before the files go in: a file of the same name that appeared during the build is asked about.
- A file that can't be replaced (in use): every file is put back as it was, the error says so, nothing is half done.
- The names, the folder (a folder named after the book, Signatures inside) and the files are as before.
- Earlier extra signature files (2026-12-01): when a new build makes fewer signature files than an earlier build in
  the same folder (or prints them another way), the earlier ones it doesn't make are listed in the question (marked
  "removed" once the page count is known) and removed with Replace existing files, so the Signatures folder holds
  only this build's signatures; Cancel keeps them; a failure puts them back; a file of the user's and another book's
  signature file in the Signatures folder are never touched; a build without signature files leaves the folder alone;
  scripts (run_build) do the same.
Run: python tests/test_output_overwrite.py   (needs a display; skips without one)"""
import hashlib
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
TMP = tempfile.mkdtemp(prefix="bf_overwrite_")
os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
FAILS = []


def check(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg)
    if not ok:
        FAILS.append(msg)


try:
    import tkinter as tk
    r = tk.Tk()
    r.destroy()
except Exception as e:
    print(f"SKIP  no display ({e})\n\n0 failure(s)")
    sys.exit(0)

import BookForge as BF                 # noqa: E402
import bf_build                        # noqa: E402
import bf_theme as th                  # noqa: E402

shown = []
BF.messagebox.showinfo = lambda *a, **k: shown.append(("info", a))
BF.messagebox.showwarning = lambda *a, **k: shown.append(("warn", a))
BF.messagebox.showerror = lambda *a, **k: shown.append(("error", a))
BF.messagebox.askyesno = lambda *a, **k: True
PICK = [""]
BF.filedialog.askdirectory = lambda *a, **k: PICK[0]

SYSTEMP = os.path.join(TMP, "temporary files")      # (the computer's temporary-files folder, for this test)
os.makedirs(SYSTEMP)
tempfile.tempdir = SYSTEMP
src = os.path.join(TMP, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    for i in range(1, 7):
        f.write(f"Chapter {i}\n\n" + "The lantern burned all night by the harbour wall. " * 90 + "\n\n")
OUT = os.path.join(TMP, "out")
os.makedirs(OUT)

app = BF.App()
app._no_save = True
app.geometry("1400x900+0+0")
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-600:])


def pump(t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.01)


def idle():
    pump(0.2)
    while app.busy:
        app.update()
        time.sleep(0.03)
    pump(0.5)


app.var("source_path").set(src)
app.scan(force=True)
idle()
for k, v in {"out_dir": OUT, "fmt_pdf": True, "fmt_impose": True, "fmt_cover": True, "fmt_epub": True,
             "fmt_docx": True, "fmt_html": True, "fmt_txt": True, "open_when_done": False,
             "imp_layout": "Folio - 2 pages per side", "sig_format": "Standard signatures", "sig_sheets": 2,
             "imp_files": "Both aggregated & per-signature files"}.items():
    app.var(k).set(v)
app.shelf.select(th.tab_index("out"))
idle()
asked = []
ANSWERS = []


def answer(paths, folder, removed=()):
    asked.append((sorted(os.path.relpath(p, folder) for p in paths), folder,
                  sorted(os.path.relpath(p, folder) for p in removed)))
    return ANSWERS.pop(0) if ANSWERS else "cancel"


real_ask = app._ask_replace
app._ask_replace = answer
BOOKDIR = os.path.join(OUT, "book")


def files(d):
    out = {}
    for root, dirs, fs in os.walk(d):
        for f in fs:
            p = os.path.join(root, f)
            out[os.path.relpath(p, d)] = hashlib.sha1(open(p, "rb").read()).hexdigest()
    return out


def temp_left(d):
    """BookForge's temporary folders left behind: in the output folder (files moved aside while they are replaced)
    or in the temporary-files folder (the files being made)."""
    here = [x for root, dirs, _f in os.walk(d) for x in dirs if x.startswith(".BookForge-")]
    return here + [x for x in os.listdir(SYSTEMP) if x.startswith("BookForge-making-")]


def build():
    shown.clear()
    app.build()
    idle()


# ---------------------------------------------------------------- 1. a first build: no question
print("== first build ==")
build()
first = files(BOOKDIR)
want = {"book - Print.pdf", "book - Imposed for binding.pdf", "book - Cover.pdf", "book.epub", "book.docx",
        "book.html", "book.txt", "READ ME - printing notes.txt"}
sigs = sorted(k for k in first if k.startswith("Signatures" + os.sep))
check(not asked and want <= set(first) and sigs, f"no files there: no question; every format made, the names as "
                                                 f"before ({len(first)} files, {len(sigs)} signature files)")
check(not temp_left(OUT), "no temporary folder left behind")
check(any(k == "info" and "Saved to" in str(a) for k, a in shown), "the Book finished message as before")

# ---------------------------------------------------------------- 2. again: the question, Cancel
print("== Cancel ==")
mine = os.path.join(BOOKDIR, "my notes.txt")
open(mine, "w").write("keep me")
os.makedirs(os.path.join(BOOKDIR, "My pictures"))
open(os.path.join(BOOKDIR, "My pictures", "a.txt"), "w").write("mine")
before = files(BOOKDIR)
ANSWERS[:] = ["cancel"]
build()
check(len(asked) == 1 and set(asked[0][0]) == set(first), f"the question lists exactly the files that would be "
                                                          f"replaced ({len(asked[0][0]) if asked else 0} of "
                                                          f"{len(first)})")
check(files(BOOKDIR) == before and not temp_left(OUT) and not app.busy, "Cancel: nothing is made, nothing changes")
check("my notes.txt" not in asked[0][0], "a file of another name isn't in the list")

# ---------------------------------------------------------------- 3. Replace existing files
print("== Replace ==")
asked.clear()
app.var("fmt_txt").set(True)
app.var("blurb").set("A new blurb for the back cover.")
time.sleep(1.1)
ANSWERS[:] = ["replace"]
build()
after = files(BOOKDIR)
check(len(asked) == 1, f"asked once ({len(asked)})")
check(set(after) == set(before) and after["my notes.txt"] == before["my notes.txt"] and
      after[os.path.join("My pictures", "a.txt")] == before[os.path.join("My pictures", "a.txt")],
      "Replace: the same files, the user's own file and folder untouched")
check(after["book - Cover.pdf"] != before["book - Cover.pdf"], "the files were replaced by the new ones (the cover "
                                                               "has the new blurb)")
check(not temp_left(OUT), "no temporary folder left behind")

# ---------------------------------------------------------------- 4. Choose another folder
print("== Choose another folder ==")
asked.clear()
OTHER = os.path.join(TMP, "other")
os.makedirs(OTHER)
PICK[0] = OTHER
ANSWERS[:] = ["folder"]
kept = files(BOOKDIR)
build()
check(len(asked) == 1 and app.var("out_dir").get() == OTHER, "Choose another folder: the output folder is the one "
                                                             "chosen")
check(files(BOOKDIR) == kept, "the first folder is untouched")
check(set(files(os.path.join(OTHER, "book"))) == set(first), "the files are in the other folder, the same names")
app.var("out_dir").set(OUT)

# ---------------------------------------------------------------- 5. a build that fails half way
print("== a failure half way ==")
asked.clear()
real_docx = bf_build.build_docx


SEEN = []


def broken(*a, **k):
    SEEN.append(files(BOOKDIR))             # (what the output folder holds while the files are being made)
    raise RuntimeError("the Word file failed (test)")


bf_build.build_docx = broken
ANSWERS[:] = ["replace"]
kept = files(BOOKDIR)
build()
bf_build.build_docx = real_docx
check(files(BOOKDIR) == kept and not temp_left(OUT), "a build that fails half way (after the PDFs were made) "
                                                     "leaves every earlier file as it was, no temporary folder")
check(SEEN == [kept], "while the files are being made the output folder is untouched (they are made elsewhere)")
msg = " ".join(str(a) for k, a in shown if k == "error")
check("Generating the printing files stopped at this step: Writing the Word document." in msg and
      "the Word file failed (test)" in msg and "Nothing was made: the files in the folder weren't changed." in msg,
      "the error says which step failed, why, and that the folder wasn't changed")
errs = [e for e in errors if "the Word file failed" in e]
errors[:] = [e for e in errors if "the Word file failed" not in e]

# ---------------------------------------------------------------- 5b. a requested file not made whole
print("== a file not made whole ==")
real_epub = bf_build.build_epub


def half_epub(book, s, out):
    open(out, "wb").write(b"PK\x03\x04 not a whole EPUB")


bf_build.build_epub = half_epub
ANSWERS[:] = ["replace"]
kept = files(BOOKDIR)
build()
bf_build.build_epub = real_epub
msg = " ".join(str(a) for k, a in shown if k == "error")
check(files(BOOKDIR) == kept and not temp_left(OUT) and "Checking the finished files" in msg and
      "book.epub" in msg, "a requested file that isn't whole (a broken EPUB) is caught before anything goes in: "
                          "the folder unchanged, the error names the step and the file")

# ---------------------------------------------------------------- 5c. a failure when the book's folder is new
print("== a failure in a new folder ==")
FRESH = os.path.join(TMP, "fresh output")
os.makedirs(FRESH)
app.var("out_dir").set(FRESH)
bf_build.build_docx = broken
build()
bf_build.build_docx = real_docx
check(os.listdir(FRESH) == [] and not temp_left(FRESH), "a build that fails into an empty output folder leaves it "
                                                        "empty (not even the book's folder is made)")
app.var("out_dir").set(OUT)
errors[:] = [e for e in errors if "the Word file failed" not in e]

# ---------------------------------------------------------------- 6. Cancel during the build
print("== Cancel during the build ==")
asked.clear()
ANSWERS[:] = ["replace"]
kept = files(BOOKDIR)
real_typeset = bf_build.typeset


def slow(*a, **k):
    app._cancel.set()
    return real_typeset(*a, **k)


bf_build.typeset = slow
build()
bf_build.typeset = real_typeset
check(files(BOOKDIR) == kept and not temp_left(OUT), "Cancel during the build: the folder as it was, no temporary "
                                                     "folder")

# ---------------------------------------------------------------- 7. checked again just before they go in
print("== checked again ==")
import shutil  # noqa: E402
NEW = os.path.join(TMP, "fresh")
os.makedirs(NEW)
app.var("out_dir").set(NEW)
asked.clear()
real_stage = BF.stage_build


def stage_then_file(book, s, log, prog):
    res = real_stage(book, s, log, prog)
    os.makedirs(res[0], exist_ok=True)
    open(os.path.join(res[0], "book.epub"), "w").write("made by another program meanwhile")
    return res


BF.stage_build = stage_then_file
ANSWERS[:] = ["cancel"]
build()
BF.stage_build = real_stage
check(len(asked) == 1 and asked[0][0] == ["book.epub"], f"a file of the same name that appeared during the build is "
                                                        f"asked about before anything goes in ({asked})")
check(set(files(os.path.join(NEW, "book"))) == {"book.epub"} and not temp_left(NEW),
      "... Cancel: only that file is there, as it was; nothing made")
shutil.rmtree(os.path.join(NEW, "book"))
app.var("out_dir").set(OUT)

# ---------------------------------------------------------------- 8. a file that can't be replaced
print("== a file in use ==")
asked.clear()
ANSWERS[:] = ["replace"]
kept = files(BOOKDIR)
real_move = bf_build._move
n = [0]
LOCKED = os.path.join(BOOKDIR, "book.html")


def in_use(a, b):
    if a == LOCKED:                          # (Windows: a file open in another program can't be moved or replaced)
        n[0] += 1
        raise PermissionError(13, "in use by another program (test)", a)
    return real_move(a, b)


bf_build._move = in_use
build()
bf_build._move = real_move
check(n[0] >= 1 and files(BOOKDIR) == kept and not temp_left(OUT),
      "a file in use that can't be replaced: the files already moved aside are put back, nothing half done, no "
      "temporary folder")
check(any(k == "error" and "couldn't be replaced" in str(a) for k, a in shown), "... and the message says so")
asked.clear()
ANSWERS[:] = ["replace"]
n[0] = 0


def disk_full(a, b):
    if b == os.path.join(BOOKDIR, "book.txt") and "BookForge-making-" in a and not n[0]:
        n[0] += 1                            # (a new file can't go in - the disk is full, say: once)
        raise OSError(28, "No space left on device (test)", b)
    return real_move(a, b)


bf_build._move = disk_full
build()
bf_build._move = real_move
check(n[0] == 1 and files(BOOKDIR) == kept and not temp_left(OUT),
      "a new file that can't go in half way: the new ones are taken out again and every old one put back")
msg = " ".join(str(a) for k, a in shown if k == "error")
check("Putting the finished files in the folder" in msg and "No space left on device (test)" in msg and
      "Nothing in the folder was changed" in msg, "... and the error names that step and why")

# ---------------------------------------------------------------- 8b. earlier extra signature files (2026-12-01)
print("== earlier extra signature files ==")
SIGDIR = os.path.join(BOOKDIR, "Signatures")


def sig_names():
    return sorted(f for f in os.listdir(SIGDIR) if f.startswith("book - signature "))


def logged():
    return app.logbox.get("1.0", "end")


ANSWERS[:] = ["replace"]
app.var("sig_sheets").set(1)                 # more signatures first
build()
many = sig_names()
open(os.path.join(SIGDIR, "my list.txt"), "w").write("the user's own file")
open(os.path.join(SIGDIR, "other - signature 09.pdf"), "w").write("another book's signature file")
theirs = {k: v for k, v in files(SIGDIR).items() if not k.startswith("book - ")}
app.var("sig_sheets").set(4)                 # fewer signatures
asked.clear()
ANSWERS[:] = ["cancel"]
kept = files(BOOKDIR)
build()
check(len(asked) == 1 and set("Signatures" + os.sep + f for f in many) <= set(asked[0][0]),
      f"no page count yet: the question lists every earlier signature file of the book ({len(many)})")
check(files(BOOKDIR) == kept, "Cancel: every earlier signature file is still there, nothing changed")
asked.clear()
ANSWERS[:] = ["replace"]
app.logbox.configure(state="normal")
app.logbox.delete("1.0", "end")
app.logbox.configure(state="disabled")
build()
few = sig_names()
made = sorted(os.path.basename(p) for p in bf_build.signature_files(BOOKDIR, "book"))
check(len(asked) == 1 and 0 < len(few) < len(many) and few == made,
      f"Replace: the Signatures folder has only this build's {len(few)} signature files (there were {len(many)}); "
      f"asked once ({len(asked)})")
check({k: v for k, v in files(SIGDIR).items() if not k.startswith("book - ")} == theirs,
      "the user's own file and another book's signature file in the Signatures folder are untouched")
check(f"Removed {len(many) - len(few)} signature file(s) of an earlier build that this build doesn't make." in
      logged(), "the log says how many earlier signature files were removed")
check(not temp_left(OUT), "no temporary folder left behind")

# with a page count (a preview): the question says exactly which are replaced and which removed
app.var("sig_sheets").set(1)
ANSWERS[:] = ["replace"]
build()
many = sig_names()
app.var("sig_sheets").set(4)
app.preview_book()
idle()
if getattr(app, "preview_win", None) is not None:
    app.preview_win.close()
pump(0.3)
asked.clear()
ANSWERS[:] = ["cancel"]
kept = files(BOOKDIR)
build()
gone = sorted("Signatures" + os.sep + f for f in many[len(few):])
same = sorted("Signatures" + os.sep + f for f in many[:len(few)])
check(len(asked) == 1 and asked[0][2] == gone and set(same) <= set(asked[0][0]) and not set(gone) & set(asked[0][0]),
      f"with a page count: the {len(same)} signature files made again are listed as replaced, the {len(gone)} "
      f"others as removed ({asked[0][2] if asked else None})")
check(files(BOOKDIR) == kept, "... Cancel: nothing changed")

# a failure while they go in: the earlier signature files are put back too
real_move = bf_build._move
n = [0]
STALE = os.path.join(SIGDIR, many[-1])


def stuck(a, b):
    if a == os.path.join(BOOKDIR, "book.html"):
        n[0] += 1
        raise PermissionError(13, "in use by another program (test)", a)
    return real_move(a, b)


bf_build._move = stuck
ANSWERS[:] = ["replace"]
build()
bf_build._move = real_move
check(n[0] >= 1 and files(BOOKDIR) == kept and os.path.isfile(STALE) and not temp_left(OUT),
      "a file that can't be replaced: the earlier signature files moved aside are put back with the rest")
asked.clear()
ANSWERS[:] = ["replace"]
build()
check(len(asked) == 1 and sig_names() == few, "Replace (after the preview): only this build's signature files")

# printed another way: single-sided printer (fronts / backs files) - the earlier duplex files go
app.var("printer_type").set("Single-sided (fronts and backs files)")
ANSWERS[:] = ["replace", "replace"]
build()
names = sig_names()
check(names and all(" - fronts (print first).pdf" in f or " - backs (print second).pdf" in f for f in names),
      f"printed another way (fronts and backs): the earlier signature files of the other kind are gone ({names[:3]})")
app.var("printer_type").set(BF.DEFAULTS["printer_type"])
ANSWERS[:] = ["replace", "replace"]
build()
check(sig_names() == few, "and back to two-sided: the fronts / backs files are gone, the two-sided ones are back")

# a build without signature files leaves the Signatures folder alone
app.var("imp_files").set("Aggregated file only")
keep_sigs = files(SIGDIR)
ANSWERS[:] = ["replace"]
build()
check(files(SIGDIR) == keep_sigs, "a build that makes no signature files leaves the Signatures folder as it was")
app.var("imp_files").set("Both aggregated & per-signature files")

# scripts: run_build does the same; nothing to remove when there are no signature files
import copy  # noqa: E402
st = copy.deepcopy(app.collect())
st.update(sig_sheets=1)
bf_build.run_build(app.book, st, log=lambda *a: None)
many2 = sig_names()
st.update(sig_sheets=4)
said = []
bf_build.run_build(app.book, st, log=said.append)
check(len(sig_names()) < len(many2) and sig_names() == few and any("Removed" in str(x) for x in said),
      "run_build (scripts): the earlier extra signature files are removed too, and it says so")
check({k: v for k, v in files(SIGDIR).items() if not k.startswith("book - ")} == theirs,
      "... the user's own file and another book's file still untouched")

# ---------------------------------------------------------------- 9. the question itself
print("== the question ==")
app._ask_replace = real_ask
res = []


def look(action):
    def go():
        try:
            see(action)
        except Exception as e:                   # (the dialog is answered whatever happens: the test can't hang)
            errors.append(f"the question: {e!r}")
            w = getattr(app, "_replace_dialog", None)
            if w is not None:
                w.destroy()

    def see(action):
        w = getattr(app, "_replace_dialog", None)
        if w is None:
            app.after(50, go)
            return
        w.update()
        lb = [c for c in walk(w) if isinstance(c, tk.Listbox)][0]
        btns = [c for c in walk(w) if c.winfo_class() == "TButton"]
        res.append(([lb.get(i) for i in range(lb.size())], [b.cget("text") for b in btns],
                    getattr(w, "default_btn", None) is btns[-1]))
        if action == "return":                 # (Return on the focused button: Cancel, the default)
            w.default_btn.focus_force()
            w.update()
            w.default_btn.event_generate("<Return>")
        elif action == "escape":               # (a key goes to the focused control; the window's Escape binding)
            w.default_btn.focus_force()
            w.update()
            w.default_btn.event_generate("<Escape>")
        else:
            btns[0].invoke()
    app.after(100, go)


def walk(w):
    yield w
    for c in w.winfo_children():
        yield from walk(c)


paths = [os.path.join(BOOKDIR, "book - Print.pdf"), os.path.join(BOOKDIR, "Signatures", "book - signature 01.pdf")]
look("return")
a1 = app._ask_replace(paths, BOOKDIR)
look("escape")
a2 = app._ask_replace(paths, BOOKDIR)
look("replace")
a3 = app._ask_replace(paths, BOOKDIR)
check(res and res[0][0] == ["Signatures" + os.sep + "book - signature 01.pdf", "book - Print.pdf"] and
      res[0][1] == ["Replace existing files", "Choose another folder", "Cancel"],
      f"the question lists the files and offers the three choices {res[0][:2] if res else None}")
check(res and res[0][2] and a1 == "cancel" and a2 == "cancel" and a3 == "replace",
      f"Cancel has the focus (the default): Return and Escape cancel; Replace replaces ({a1}, {a2}, {a3})")
res.clear()
look("return")
a4 = app._ask_replace(paths, BOOKDIR, [os.path.join(BOOKDIR, "Signatures", "book - signature 07.pdf")])
check(res and res[0][0] == ["Signatures" + os.sep + "book - signature 01.pdf",
                            "Signatures" + os.sep + "book - signature 07.pdf   (removed)", "book - Print.pdf"]
      and a4 == "cancel", f"an earlier signature file this build doesn't make is listed, marked removed "
                          f"{res[0][0] if res else None}")
check(not errors, f"no window errors {errors[:1]}")
app.destroy()
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
