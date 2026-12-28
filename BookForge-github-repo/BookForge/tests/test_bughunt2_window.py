"""The second bug hunt (2026-12-25), the window. Every part failed in 3.1.0.

- a number typed with a comma ("1,25") or as a word was the standard value, without a word about it;
- Reset emptied the title and author and forgot the book's file: the next preview stopped;
- opening an older project left settings of the book that was open before in it;
- any change to a chapter took the empty lines out of its poems, and gave the second paragraph of a list item a mark;
- (Experimental layout) choosing a style did nothing while a number was half typed;
- settings saved halfway (the computer stopped) were lost.

Run: python tests/test_bughunt2_window.py   (needs a display; skips without one)"""
import gc
import os
import sys
import tempfile
import time
import traceback

try:
    sys.stdout.reconfigure(errors="backslashreplace")
except Exception:                                           # noqa: BLE001
    pass
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
HOME = tempfile.mkdtemp(prefix="bf-hunt2c-")
os.environ.update(HOME=HOME, APPDATA=HOME, BOOKFORGE_NO_UPDATE_CHECK="1", BOOKFORGE_NO_OPEN="1", BOOKFORGE_NO_DND="1")
import faulthandler  # noqa: E402

faulthandler.dump_traceback_later(900, exit=True)
import tkinter as tk  # noqa: E402

try:
    tk.Tk().destroy()
except tk.TclError as e:
    print(f"SKIP  no display ({e})\n\n0 failure(s)")
    sys.exit(0)
import BookForge as BF  # noqa: E402
import bf_core  # noqa: E402
import bf_edit  # noqa: E402
import bf_ui_exp  # noqa: E402
import bf_ui_exp_design  # noqa: E402
from bf_core import Block, Book, Chapter  # noqa: E402

fails, asked, errors = [], [], []


def check(ok, what, got=None):
    print(("PASS  " if ok else "FAIL  ") + what + ("" if ok or got is None else f"   got {got!r}"), flush=True)
    if not ok:
        fails.append(what)


for name, answer in (("askyesno", True), ("askyesnocancel", False), ("askokcancel", True), ("showinfo", "ok"), ("showwarning", "ok"),
                     ("showerror", "ok")):
    setattr(BF.messagebox, name, lambda title=None, message=None, _n=name, _a=answer, **_k: (asked.append((_n, str(message))), _a)[1])


def pump(t=0.2):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.01)


def idle():
    end = time.time() + 120
    pump()
    while app.busy and time.time() < end:
        pump(0.05)
    pump()


app = BF.App()
app._no_save = True
app.report_callback_exception = lambda *a: errors.append("".join(traceback.format_exception(*a))[-400:])
app.geometry("1300x850")
pump(1)
src = os.path.join(HOME, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    f.write("".join(f"Chapter {i}\n\n" + "It was a long day and nobody wanted to go home. They sat there.\n\n" * 5 for i in range(1, 4)))


def load():
    app.var("source_mode").set("file")
    app.var("source_path").set(src)
    app._mode_changed()
    app.scan(force=True)
    idle()


def typed(key, text):
    app.tk.globalsetvar(str(app.var(key)), text)
    pump(0.05)


load()
check(app.book is not None and len(app.book.chapters) == 3, "the book is open")

# ---------------------------------------------------------------- numbers as people type them
bad = []
for k, d in BF.DEFAULTS.items():
    if isinstance(d, float):
        typed(k, "2,5")
        if app.collect()[k] != 2.5:
            bad.append(k)
        app.var(k).set(d)
check(not bad, 'a number with a comma ("2,5") in every number box', bad)
typed("margin_inner", "abc")
said = app.settings_problem(app.collect())
check(said and "abc" in said, "something that isn't a number is said, not replaced", said)
typed("margin_inner", "")
check(app.collect()["margin_inner"] == BF.DEFAULTS["margin_inner"] and not app.settings_problem(app.collect()), "an empty box is the standard value")
app.var("margin_inner").set(1.0)
typed("body_size", "1,")
bf_ui_exp.set_layout(app, "experimental")
pump(0.5)
app.shelf.select([k for k, *_x in BF.th.TABS].index("lay"))
pump(1.5)
styles = [o for o in gc.get_objects() if type(o) is bf_ui_exp_design.Styles]
check(len(styles) >= 1, "(the page styles of the Experimental layout)")
if styles:
    st = styles[-1]
    try:
        st.current()
        st.use(dict(st.values(bf_ui_exp_design.STYLES[1][0]), body_size=12.0), "x")
        st.current()
        pump(0.5)
        err = "" if app.var("body_size").get() == 12.0 else "not used"
        st.undo()
    except Exception as e:                                      # noqa: BLE001
        err = f"{type(e).__name__}: {e}"
    check(not err, "a style can be chosen while a number is half typed", err)
bf_ui_exp.set_layout(app, "legacy")
pump(0.5)
app.var("body_size").set(BF.DEFAULTS["body_size"])

# ---------------------------------------------------------------- Reset
app.var("title").set("My Title")
app.var("author").set("Me")
app.var("body_size").set(20.0)
app.reset()
pump(0.4)
check((app.var("title").get(), app.var("author").get(), app.var("source_path").get(), app.var("body_size").get()) ==
      ("My Title", "Me", src, BF.DEFAULTS["body_size"]), "Reset puts the settings back and leaves the book alone",
      (app.var("title").get(), app.var("author").get(), app.var("source_path").get(), app.var("body_size").get()))
asked.clear()
app.preview_book()
idle()
check(not [a for a in asked if a[0] == "showerror"], "... and the next preview works", asked[-1:])

# ---------------------------------------------------------------- an older project after another book
p = os.path.join(HOME, "old.bookforge")
s = app.collect()
for k in list(s):
    if k.startswith("toc_") or k in ("fn_place", "book_language", "chapter_words"):
        s.pop(k)
bf_edit.save_project(p, app.book, s, "1.5.0")
app.var("toc_font").set("Cinzel")
app.var("toc_entry_gap").set(9.0)
app.var("fn_place").set("After their paragraph")
app.var("chapter_words").set("Foo")
app.unsaved = False
app.open_project(p, ask=False)
idle()
now = app.collect()
left = {k: now[k] for k in now if k not in s and k not in ("out_dir",) and now[k] != BF.DEFAULTS[k]}
check(not left, "an older project doesn't take settings of the book that was open before", left)

# ---------------------------------------------------------------- changes in a chapter
blocks = [Block("verse", lines=["one", "two", "", "three"]), Block("item", "point", bullet="1."), Block("item", "its second paragraph", bullet=""),
          Block("para", "Last.")]
blocks.append(Block("para", "Tea\u2003Cup"))
app.book = Book(title="T", author="A", chapters=[Chapter("C", blocks=blocks)])
app.edited = app.unsaved = False
app.fill_list()
app.shelf.select(app.edit_tab())
app.editor.reset()
pump(0.3)
app.editor.select(0)
app.editor.dirty = True
app.editor.commit()
got = [(b.kind, b.text or b.lines, b.bullet) for b in app.book.chapters[0].blocks]
check(got == [("verse", ["one", "two", "", "three"], ""), ("item", "point", "1."), ("item", "its second paragraph", ""), ("para", "Last.", ""),
              ("para", "Tea\u2003Cup", "")],
      "a changed chapter keeps the space between stanzas and between a table's cells, and a list item's second paragraph has no mark", got)

# ---------------------------------------------------------------- settings are written whole or not at all
real, kept = BF.json.dump, os.path.join(HOME, "my settings.json")
app.save_settings(kept)
with open(kept, encoding="utf-8") as f:
    before = f.read()


def half(obj, f, **kw):
    f.write("{")
    raise OSError("disk full")


BF.json.dump = half
try:
    app.save_settings(kept)
except OSError:
    pass
finally:
    BF.json.dump = real
with open(kept, encoding="utf-8") as f:
    check(f.read() == before and len(before) > 100, "a save that stops halfway keeps the settings of before")

# ---------------------------------------------------------------- a damaged settings file
for key, bad in (("spine_width", [1, 2]), ("flyleafs", float("inf")), ("body_size", None), ("align", {"a": 1})):
    was = app.collect()[key]
    with open(kept, "w", encoding="utf-8") as f:
        BF.json.dump({key: bad, "title": "Kept"}, f)
    try:
        app.load_settings(kept, quiet=True)
        got = app.collect()
        got = got[key], got["title"]
    except Exception as e:                                      # noqa: BLE001
        got = repr(e)[:80]
    check(got == (was, "Kept"), f"a settings file with {key} = {bad}: that one keeps what it had", got)

# ---------------------------------------------------------------- the window made again (dark / light, language, layout) with pages formatted in Book Editor
load()
for key in app.MATTER_BOXES:                       # (the back-cover text: the new window stopped half made, with two of its seven steps)
    app.set_section(key, [Block("para", f"Some <b>bold</b> words: {key}")])
    idle()
    for dark in (True, False):
        try:
            app._rebuild(dark=dark)
            idle()
            got = len(app.pages)
        except tk.TclError as e:
            got = str(e)[:80]
    check(got == len(BF.th.TABS), f"dark and light with the {key} formatted in Book Editor: the window has all its steps", got)

check(not errors, "no error in the window", errors[:1])
app.destroy()

print(f"\n{len(fails)} failure(s)")
sys.stdout.flush()
os._exit(1 if fails else 0)
