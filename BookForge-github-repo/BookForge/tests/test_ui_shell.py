"""UI redesign, Phase 2 (the application shell): the top bar, the steps bar, the footer status line and the
keyboard path through the window show only what is really so.

Checked: the top bar's buttons (New, Open, Save, Settings, Help, light / dark, Check for updates) in the Phase 0
order; no step shows a tick before anything is done; Import Book is ticked only while the book read is the
source as it is now, Print & Export only after the printing files were made from the book and settings as they
are now (a changed setting, format, source or edit takes the tick away; New book and another project too); no
other step is ever ticked; the footer status mark follows what happened (busy while working, a tick only for a
finished job, a warning for a cancelled or empty one, an error mark for a failure) and every kind has its own
mark; the step labels' pills say "info" until there is something to show; Tab and Shift+Tab only reach controls
you can see, in the order header - steps bar - sidebar - page - footer, on every step and on Home.
Run: python tests/test_ui_shell.py   (needs a display; skips without one)"""
import os
import re
import sys
try:
    sys.stdout.reconfigure(errors="backslashreplace")     # (a Windows console can't show every letter printed)
except Exception:
    pass
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
TMP = tempfile.mkdtemp(prefix="bf_shell_")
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

import BookForge as BF      # noqa: E402
# (UI Phase 11: Generate asks before it replaces earlier files; these builds replace their own, as
#  before - tests/test_output_overwrite.py checks the question)
BF.App._ask_replace = lambda self, paths, folder: "replace"
import bf_theme as th       # noqa: E402
from tkinter import messagebox  # noqa: E402

ASKED = []
messagebox.askyesno = lambda *a, **k: (ASKED.append(a[:1]), True)[1]       # (New book's question: yes)
for _n in ("showwarning", "showinfo", "showerror"):                           # (recorded, never waited for)
    setattr(messagebox, _n, (lambda n: lambda *a, **k: ASKED.append((n,) + a[:2]))(_n))

src = os.path.join(TMP, "book.txt")
other = os.path.join(TMP, "other.txt")
for path, word in ((src, "lantern"), (other, "harbour")):
    with open(path, "w", encoding="utf-8") as f:
        for i in range(1, 4):
            f.write(f"Chapter {i}\n\n" + f"The {word} burned all night by the old wall. " * 40 + "\n\n")

app = BF.App()
app._no_save = True
app.geometry("1500x950+0+0")
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-400:])
SRC, OUT = th.tab_index("src"), th.tab_index("out")


def pump(t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.02)


def idle(limit=300):
    t0 = time.time()
    while app.busy and time.time() - t0 < limit:
        app.update()
        time.sleep(0.05)
    pump(0.3)


def done():
    app._refresh_header()
    return set(app.shelf.done)


pump(0.8)
# ---------------------------------------------------------------- 1. the top bar
print("== top bar ==")
labels = [str(b.cget("text")) for b in app.head_btns]
check(labels == [BF.T(t) for t in ("New", "Open", "Save", "Settings", "Help")],
      f"top bar buttons: New, Open, Save, Settings, Help ({labels})")
acts = app.head_btns[0].master
order = acts.pack_slaves()
check(order == list(app.head_btns) + [app.dark_btn, app.update_btn],
      "packed in that order, then light / dark and Check for updates")
check(str(app.head_btns[0].cget("command")) and app.head_btns[0].cget("command"),
      "New has a command (File > New book; the same command is checked in test_ui_navigation)")

# ---------------------------------------------------------------- 2. nothing done yet
print("== at start ==")
check(done() == set(), f"no step shows a tick before anything is done ({done()})")
check(app._status_kind != "ok", f"the status line shows no success mark at start ({app._status_kind})")
check((app.info_pill.icon_name, app.chap_pill.icon_name, app.edit_pill.icon_name) == ("info", "info", "info"),
      "the step pills say info while there is nothing to show "
      f"({app.info_pill.icon_name}, {app.chap_pill.icon_name}, {app.edit_pill.icon_name})")

# ---------------------------------------------------------------- 3. Import Book: read = ticked, changed = not
print("== Import Book ==")
app.var("source_mode").set("file")
app.var("source_path").set(src)
seen_kinds = []
real_say = app._say
app._say = lambda text, kind=None: (real_say(text, kind), seen_kinds.append(app._status_kind))[0]
app.scan(force=True)
idle()
check(seen_kinds[:1] == ["busy"], f"while reading: the busy mark ({seen_kinds})")
check(app._status_kind == "ok" and app.book is not None, f"chapters found: the tick mark ({app._status_kind})")
check(done() == {SRC}, f"the source was read: Import Book is ticked, nothing else ({sorted(done())})")
app._refresh_info_pill()
app._refresh_chap_pill()
check(app.info_pill.icon_name == "check" and app.chap_pill.icon_name == "check",
      f"with a book: the pills show the check ({app.info_pill.icon_name}, {app.chap_pill.icon_name})")
app.var("source_path").set(other)
check(SRC not in done(), "another source picked (not read yet): the tick goes")
app.var("source_path").set(src)
check(SRC in done(), "the same source again: the tick is back (the book read is that source)")

# ---------------------------------------------------------------- 4. Print & Export: only after a real build
print("== Print & Export ==")
outdir = os.path.join(TMP, "out")
os.makedirs(outdir, exist_ok=True)
app.var("out_dir").set(outdir)
for k in ("fmt_pdf", "fmt_impose", "fmt_cover", "fmt_epub", "fmt_docx", "fmt_html"):
    app.var(k).set(False)
app.var("fmt_txt").set(True)
app.var("open_when_done").set(False)
check(OUT not in done(), "before Generate: Print & Export has no tick")
seen_kinds.clear()
app.build()
idle()
check(seen_kinds[:1] == ["busy"], f"while building: the busy mark ({seen_kinds[:3]}; {ASKED[-1:]})")
made = [n for n in os.listdir(outdir)]
check(made and app._status_kind == "ok", f"files made: the tick mark ({app._status_kind}, {len(made)} item(s))")
check(done() == {SRC, OUT}, f"after Generate: Import Book and Print & Export are ticked ({sorted(done())})")
size = app.var("body_size").get()
app.var("body_size").set(str(float(size) + 1))
check(OUT not in done(), "a setting changed after Generate: the tick goes (the files no longer match)")
app.var("body_size").set(size)
check(OUT in done(), "the setting set back: the files match again, so the tick is back")
app.var("fmt_epub").set(True)
check(OUT not in done(), "another format ticked: no tick until it is made too")
app.var("fmt_epub").set(False)
app.var("open_when_done").set(True)
check(OUT in done(), "a setting that changes no file (open the folder when done): the tick stays")
app.var("open_when_done").set(False)
app.unsaved = True                 # an edit to the book (counts the book's revision up)
check(OUT not in done() and SRC in done(), "the book edited after Generate: Print & Export's tick goes, "
                                           "Import Book's stays (the source read is unchanged)")
# unsaved work: closing, opening a recent project and New book all ask first (as 2.0.0)
asked = []
messagebox.askyesnocancel = lambda *a, **k: (asked.append(a[0]), None)[1]       # Cancel = keep working
app.on_close()
check(asked == ["Save your edits?"] and app.winfo_exists(), f"closing with unsaved edits asks, Cancel keeps the "
                                                            f"window open ({asked})")
ASKED.clear()
real_yes = messagebox.askyesno
messagebox.askyesno = lambda *a, **k: (ASKED.append(a[0]), False)[1]            # No = stay
keep = app.book
app.open_project(os.path.join(TMP, "missing.bookforge"))
check(ASKED == ["Open project"] and app.book is keep, f"opening a (recent) project with unsaved edits asks first, "
                                                      f"No keeps the book ({ASKED})")
messagebox.askyesno = real_yes
ASKED.clear()
app._built_state = app._build_key(app.collect())
app.new_book()
pump(0.3)
check(ASKED[:1] == [("New book",)], f"New book with unsaved edits asks first ({ASKED[:1]})")
check(done() == set(), f"New book: no step is ticked ({sorted(done())})")
check(all(i in (SRC, OUT) for i in range(len(th.TABS)) for _ in [0] if i in app.shelf.done),
      "no step other than Import Book and Print & Export is ever ticked")
app._say = real_say

# ---------------------------------------------------------------- 5. the status line's marks
print("== status marks ==")
images = {}
for kind in ("info", "busy", "ok", "warn", "error"):
    app._say(f"test {kind}", kind=kind)
    images[kind] = str(app.status_ic.cget("image"))
check(len(set(images.values())) == 5 and all(images.values()), f"every kind has its own mark ({images})")
app._say("plain")
check(app._status_kind == "info", "a plain message while nothing runs: the info mark, never the tick")
code = open(os.path.join(ROOT, "BookForge.py"), encoding="utf-8").read()
oks = re.findall(r'self\._(?:say|stop)\(((?:[^()]|\([^()]*\))*?), kind="ok"\)', code, re.S)
bad = [o for o in oks if re.search(r"cancel|wrong|nothing to|scanned pages|couldn|failed|error", o, re.I)]
check(oks and not bad, f"the tick mark is only used for finished jobs ({len(oks)} places; {bad[:2]})")
for word, kind in (("cancel", "warn"), ("wrong", "error")):
    calls = re.findall(r'self\._stop\(([^\n]*' + word + r'[^\n]*)\)', code, re.I)
    check(calls and all(f'kind="{kind}"' in c for c in calls), f"_stop with '{word}' uses the {kind} mark "
                                                                f"({len(calls)} place(s))")
check(bool(app.cancel_btn), "Cancel is still in the footer")

# ---------------------------------------------------------------- 6. the keyboard path: only what you can see
print("== Tab order ==")
app.var("source_path").set(src)
app.scan(force=True)
idle()


def walk():
    seen, w = [], app.head_btns[0]
    for _ in range(600):
        seen.append(w)
        w = w.tk_focusNext()
        if w is None or w == seen[0]:
            break
    return seen


def pos(seen, widget):
    p = str(widget)
    return next((i for i, w in enumerate(seen) if str(w) == p or str(w).startswith(p + ".")), None)


pages = list(app.pages)
for i in list(range(len(th.TABS))) + ["home"]:
    if i == "home":
        app.show_home()
        page = app.home
        name = "Home"
    else:
        app.shelf.select(i)
        page = pages[i]
        name = th.TABS[i][1]
    pump(0.4)
    seen = walk()
    hidden = [str(w) for w in seen if not w.winfo_viewable()]
    others = [str(w) for w in seen for p in pages + [app.home] if p is not page and str(w).startswith(str(p) + ".")]
    marks = [pos(seen, w) for w in (app.head_btns[0], app.shelf, app.nav, page, app.preview_btn)]
    check(not hidden and not others, f"{name}: Tab reaches only controls you can see ({len(seen)} stops; "
                                     f"hidden {hidden[:2]}, other pages {others[:2]})")
    check(None not in marks and marks == sorted(marks),
          f"{name}: header, steps bar, sidebar, page, footer, in that order ({marks})")
# ---------------------------------------------------------------- 7. a narrow window: the words come back as tips
print("== narrow window tips ==")
app.shelf.select(0)


def tips(widget):
    out = []
    for t in widget.winfo_children():
        if t.winfo_class() == "Toplevel" and t.winfo_exists():
            out += [str(c.cget("text")) for c in t.winfo_children()]
    return out


btn = app.head_btns[0]
btn.focus_force()
pump(0.8)
check(app._head_level < 3 and not tips(btn), f"wide window: the buttons show their words, no tip ({tips(btn)})")
app.focus_force()
app.geometry("1000x700+0+0")
pump(1.2)
btn.focus_force()
pump(0.9)
check(app._head_level >= 3 and str(btn.cget("compound")) == "image" and tips(btn) == [BF.T("New")],
      f"narrow window: an icon-only button shows its word when it has the focus ({app._head_level}, {tips(btn)})")
app.shelf.focus_force()
pump(0.3)
check(not tips(btn), "the tip goes when the focus moves on")
app.update_idletasks()
app.shelf.draw()
cut = sorted(app.shelf.cut)
app.shelf.hover = cut[0] if cut else None
app.shelf.tip.show()
shown = tips(app.shelf)
check(cut and shown == [BF.T(th.TABS[cut[0]][1])], f"a step name the steps bar shortened is shown whole in a tip "
                                                    f"({cut}, {shown})")
app.shelf.tip.hide()
app.shelf.hover = None
app.geometry("1500x950+0+0")
pump(1.0)
check(not app.shelf.cut, f"wide again: no step name is shortened ({sorted(app.shelf.cut)})")
app.geometry("1000x700+0+0")
pump(1.2)
app._rebuild(not app.dark)              # light / dark in a narrow window, then made wide at once
app.geometry("1500x950+0+0")
pump(1.2)
check(app._head_level < 3 and str(app.update_btn.cget("text")) == BF.T(app._update_label(short=False)) and
      all(str(b.cget("compound")) == "left" for b in app.head_btns),
      f"rebuilt narrow, then wide: every top bar button shows its words ({app._head_level}, "
      f"{app.update_btn.cget('text')!r}, {[str(b.cget('compound')) for b in app.head_btns]}, {app._head_need})")
app._rebuild(not app.dark)
pump(0.5)
check(not errors, f"no window errors {errors[:2]}")
app.destroy()
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
