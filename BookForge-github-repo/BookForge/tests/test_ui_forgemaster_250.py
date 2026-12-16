"""Forgemaster's window (2.5.0; run: python tests/test_ui_forgemaster_250.py - needs a display, skips without one).

Checked: a setting you change is locked (yours) and one loaded or filled in by BookForge isn't; the disclaimer says
what it does and goes on with Continue ("Don't show this again" is kept with the book); the window lists what the
checks find, grouped by step; Fix changes only that setting (not locked) and Undo puts it back; a locked item offers
Unlock and fix and is never changed by a run; Go there opens the step and focuses the box; Leave as it is hides an
item (and Show what you left brings it back); Run Forgemaster fixes, previews and checks again, and its report lists
the changes and what was left; the flow fix on a designed book is a single page's change; Finish my book sets the
recommended settings for the answers (not the locked ones) and runs; Make it fit finds settings with real builds of
a copy (the book isn't changed until Use these settings); the print checklist; Your settings unlocks; a project keeps
the locks; the words of the book are never changed; the buttons on Home, Page Design and the Preview window.
(2.5.0, Robert's report) Leave as it is keeps the preview up to date (the page checks stay listed); after a change
the page checks are shown from the last preview (Update preview, no Fix) instead of disappearing; Fix with an
up-to-date preview makes the preview again; in a run, two fixes setting one setting differently: the more important
one is made and the other doesn't pull it back.
"""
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
TMP = tempfile.mkdtemp(prefix="bf_uiforge260_")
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

from tkinter import ttk         # noqa: E402

import BookForge as BF          # noqa: E402
import bf_core                  # noqa: E402
import bf_design                # noqa: E402
import bf_edit                  # noqa: E402
import bf_forge                 # noqa: E402
import bf_ui_forge              # noqa: E402

ASKED = []
bf_ui_forge.messagebox.askyesno = lambda *a, **k: ASKED.append(a[:2]) or True     # (no blocking dialogs)


def pump(app, t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.01)


def wait_idle(app, limit=180):
    end = time.time() + limit
    pump(app, 0.4)
    while time.time() < end and app.busy:
        app.update()
        time.sleep(0.05)
    pump(app, 0.6)


def buttons(w):
    out, todo = [], [w]
    while todo:
        x = todo.pop()
        if isinstance(x, ttk.Button):
            out.append(x)
        todo.extend(x.winfo_children())
    return out


def button(w, text):
    return next((b for b in buttons(w) if b.cget("text") == text), None)


def labels_text(w):
    out, todo = [], [w]
    while todo:
        x = todo.pop()
        if isinstance(x, tk.Label):
            out.append(str(x.cget("text")))
        todo.extend(x.winfo_children())
    return "\n".join(out)


def words(book):
    return [bf_core.plain(b.text or "") for c in book.chapters for b in c.blocks]


app = BF.App()
app.geometry("1500x950+0+0")
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-900:])
pump(app, 0.8)
src = os.path.join(TMP, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    for n in range(1, 8):
        f.write(f"Chapter {n}\n\n" + ("The keeper climbed the stair while the sea rose. " * (30 + 25 * n)) + "\n\n")
app.var("source_path").set(src)
app.book = None
app.scan(force=True)
wait_idle(app, 60)
check(app.book is not None and len(app.book.chapters) >= 7, "the book is read")
check("title" not in app.forge_yours and "author" not in app.forge_yours,
      "the title and author BookForge filled in from the source aren't locked")

# ---------------------------------------------------------------- locks
print("== locks ==")
app.forge_yours.clear()
app.var("margin_inner").set(0.3)               # (you make the inside margin small)
app.var("chapter_start").set("Right-hand page")
app.var("toc").set(False)
check({"margin_inner", "chapter_start", "toc"} <= app.forge_yours, "settings you change are locked (yours)")
app.apply({"line_spacing": 1.4})
check("line_spacing" not in app.forge_yours, "a setting loaded (settings file, project, preset) isn't locked")
app.forge_yours -= {"chapter_start", "toc"}      # (only the margin stays yours)

# ---------------------------------------------------------------- the disclaimer
print("== the disclaimer ==")
seen = {}


def answer_disclaimer():
    for w in app.winfo_children():
        if isinstance(w, tk.Toplevel) and w.title() == "Before you use Forgemaster":
            seen["text"] = labels_text(w)
            for cb in [x for x in w.winfo_children()]:
                pass
            b = button(w, "Continue")
            if b is not None:
                b.invoke()
                return
    app.after(200, answer_disclaimer)


app.after(400, answer_disclaimer)
app.forgemaster()
pump(app, 1.0)
fw = app.__dict__.get("forge_win")
txt = seen.get("text", "")
check(fw is not None and fw.alive(), "Continue opens the Forgemaster window")
check("never changes the words" in txt and "locked" in txt and "new book" in txt and "Undo" in txt,
      "the disclaimer says what it changes, what it never changes, the locks, to try it on a new book, and Undo")
check(not bf_ui_forge.forge_state(app).get("no_disclaimer"), "without the tick, it is shown again next time")

# ---------------------------------------------------------------- what it finds
print("== what it finds ==")
fw.refresh()
pump(app, 0.5)
ids = {it.id for it in fw.items}
check("gutter" in ids and "toc_none" in ids, f"the window lists the checks' items ({sorted(ids)[:8]}...)")
gut = next(it for it in fw.items if it.id == "gutter")
check(gut.locked == ("margin_inner",), "the inside margin you set is locked: the item says so")
shown = labels_text(fw.list.inner)
check("Page Design" in shown and "Book Structure" in shown, "grouped by step")
check("Locked: you set" in shown, "a locked item says it is locked")
toc = next(it for it in fw.items if it.id == "toc_none")
before = words(app.book)
fw.fix([toc])
pump(app, 0.5)
check(app.var("toc").get() is True and "toc" not in app.forge_yours, "Fix changes the setting, and doesn't lock it")
check("toc_none" not in {it.id for it in fw.items}, "the fixed item is gone from the list")
fw.undo()
pump(app, 0.5)
check(app.var("toc").get() is False, "Undo the last run puts the setting back")

# ---------------------------------------------------------------- leave as it is / go there
it = next(i for i in fw.items if i.id == "toc_none")
fw.ignore(it)
pump(app, 0.3)
check("toc_none" not in {i.id for i in fw.items} and "toc_none" in bf_ui_forge.forge_state(app)["ignored"],
      "Leave as it is takes the item out of the list (kept with the book)")
fw.show_left.set(True)
fw.refresh()
pump(app, 0.3)
check("Left as it is" in labels_text(fw.list.inner), "Show what you left as it is lists it again")
fw.unignore(it)
fw.show_left.set(False)
fw.refresh()
check(app.forge_go("margin_inner"), "Go there finds the box")
pump(app, 0.8)
check(app.cur_page == 4 and str(app.focus_get()) == str(app._widget_of("margin_inner")),
      "Go there shows Page Design and focuses the inside margin's box")

# ---------------------------------------------------------------- Run Forgemaster
print("== Run Forgemaster ==")
app.var("pn_hide_title").set(False)
app.forge_yours.discard("pn_hide_title")
fw.refresh()
fw.run_all()
end = time.time() + 400
while time.time() < end and fw.running:
    app.update()
    time.sleep(0.05)
pump(app, 1.0)
rep = bf_ui_forge.forge_state(app).get("last_report") or {}
made = {c["key"] for c in rep.get("made") or [] if c.get("kind") == "setting"}
check(not fw.running and rep, f"the run finished ({rep.get('rounds')} round(s))")
check("toc" in made and "pn_hide_title" in made, f"it fixed what it could ({sorted(made)})")
check("page_size" not in made, "a note's fix (another page size) isn't made by a run: only offered")
check("margin_inner" not in made and abs(app.var("margin_inner").get() - 0.3) < 1e-9,
      "the locked inside margin is left as you set it")
check(any(r["id"] == "gutter" and r["why"] == "locked" for r in rep.get("left") or []),
      "the report lists it as left: locked")
check(words(app.book) == before, "the words of the book are the same")
rp = next((w for w in fw.win.winfo_children() if isinstance(w, tk.Toplevel) and w.title() == "Forgemaster's report"),
          None)
check(rp is not None, "the report is shown")
if rp is not None:
    rp.destroy()

def wait_window(limit=180):
    """Until the window's preview is made (a Fix with an up-to-date preview makes it again: 2.5.0)."""
    end = time.time() + limit
    pump(app, 0.4)
    while time.time() < end and (app.busy or "Making the preview" in fw.status.cget("text")):
        app.update()
        time.sleep(0.05)
    pump(app, 0.8)


# ---------------------------------------------------------------- Unlock and fix
gut = next((i for i in fw.items if i.id == "gutter"), None)
check(gut is not None and gut.locked, "the gutter item is still there, locked")
if gut is not None:
    fw.unlock_fix(gut)
    pump(app, 0.5)
    wait_window()          # (the preview was up to date: the Fix makes it again - a slower computer is still at it)
    check(app.var("margin_inner").get() >= 0.5 and "margin_inner" not in app.forge_yours,
          "Unlock and fix changes it (after asking)")

# ---------------------------------------------------------------- the flow fix on a designed book
print("== a flow fix on a designed book ==")
num = bf_design.new_item("number", size=10.0, x=0.4, y=0.925, w=0.2, h=0.05, text_mode="through_top")
app.set_page_designs({"use": True, "bg": "", "items": [dict(num, id="numodd")]},
                     {"bg": "", "items": [dict(num, id="numeven")]})
wait_window()
fw.update_preview(then=lambda ok: None)
wait_window(240)
ctx = app.forge_context()
fix = None
if ctx.fresh():
    rec = ctx.last.get("flow") or {}
    p = next((q for q in sorted((rec.get("pg") or {})) if q > 3 and q in (ctx.last.get("anchors") or {})), None)
    fix = bf_forge._page_change(ctx, p, lines=1) if p else None
check(fix is not None and fix.kind == "page" and fix.data["lines"] == 1, "a flow fix is a page's change with lines")
if fix is not None:
    had = len(bf_design.changes_of(app.book))
    made, _r = app.forge_apply([fix])
    check(len(bf_design.changes_of(app.book)) == had + 1 and made and made[0]["kind"] == "page",
          "applied as a single page's change (the page designer's own record)")
    fw.undo()
    pump(app, 0.3)
    check(len(bf_design.changes_of(app.book)) == had, "Undo takes it away again")

# ---------------------------------------------------------------- (Robert, 2026-12-15) fixing one made everything go
print("== the page checks after a fix ==")


def page_ids():
    """The items only an up-to-date preview finds (the page checks)."""
    c = app.forge_context()
    with_p = {i.id for i in bf_forge.check(c, look_ahead=False)}
    c2 = bf_forge.Context(c.s, c.book, dict(c.last, fresh=False), c.locked, c.binding, c.flow_prefs, c.spell_ok)
    return with_p - {i.id for i in bf_forge.check(c2, look_ahead=False)}


app.var("chapter_start").set("Right-hand page")
app.var("pn_hide_title").set(True)
app.forge_yours -= {"chapter_start", "pn_hide_title"}
fw.update_preview(then=lambda ok: None)
wait_window()
fw.refresh()
pids = page_ids()
check(app.forge_context().fresh() and pids and pids <= {i.id for i in fw.items},
      f"with an up-to-date preview the window lists the page checks ({sorted(pids)})")
some = next(i for i in fw.items if i.id not in pids)
fw.ignore(some)
pump(app, 0.3)
check(app.forge_context().fresh() and pids <= {i.id for i in fw.items},
      "Leave as it is keeps the preview up to date: the page checks stay listed")
fw.unignore(some)
check(app.forge_context().fresh(), "...and so does Check it again")
app.var("pn_hide_title").set(False)            # (a change of yours: the preview is out of date now)
app.forge_yours.discard("pn_hide_title")
fw.refresh()
pump(app, 0.3)
stale = {i.id for i in fw.__dict__.get("stale") or []}
check(not app.forge_context().fresh() and pids <= stale and "From the last preview" in labels_text(fw.list.inner),
      f"after a change, the page checks are shown from the last preview, not gone as if fixed ({sorted(stale)})")
rows = [w for w in fw.list.inner.winfo_children() if isinstance(w, tk.Frame)]
check(any("Update preview" in [b.cget("text") for b in buttons(r)] and "Fix" not in [b.cget("text") for b in buttons(r)]
          for r in rows), "...with Update preview, and no Fix (they may be fixed already)")
fw.update_preview(then=lambda ok: None)
wait_window()
fw.refresh()
tn = next((i for i in fw.items if i.fixable() and i.id not in pids and i.changes and
           all(c.kind == "setting" for c in i.changes)), None)
check(tn is not None and tn.fixable() and app.forge_context().fresh(),
      f"the preview is up to date again; an item to fix ({tn.id if tn else None})")
if tn is not None:
    n0 = app.__dict__.get("_exact_n", 0)
    fw.fix([tn])
    pump(app, 0.5)
    wait_window()
    now = {i.id for i in fw.items}
    check(app.__dict__.get("_exact_n", 0) != n0 and app.forge_context().fresh(),
          "Fix with an up-to-date preview makes the preview again")
    check(tn.id not in now and page_ids() <= now and not fw.__dict__.get("stale"),
          "...and the page checks are listed again, checked with the new preview")

# ---------------------------------------------------------------- two fixes setting one setting differently
print("== two fixes setting one setting ==")
real_check = bf_forge.check


def two_fixes(ctx, ignored=(), look_ahead=True):
    """Two items whose fixes set the line spacing to different values (a more important one, and one that would
    pull it back the other way)."""
    sp = ctx.num("line_spacing")
    out = []
    if sp < 1.25:
        out.append(bf_forge.Item("t_should", "body_small", "lay", "should", "x", "x", "", ("line_spacing",),
                                 [bf_forge.setting("line_spacing", sp, 1.3)]))
    if sp != 1.6:
        out.append(bf_forge.Item("t_could", "body_small", "lay", "could", "y", "y", "", ("line_spacing",),
                                 [bf_forge.setting("line_spacing", sp, 1.6), bf_forge.setting("indent", 0.25, 0.3)]))
    return [i for i in out if i.id not in ignored]


app.forge_yours.discard("line_spacing")
app.forge_yours.discard("indent")
app.var("line_spacing").set(1.0)
app.forge_yours.discard("line_spacing")
bf_forge.check = two_fixes
try:
    fw.run_all()
    end = time.time() + 400
    while time.time() < end and fw.running:
        app.update()
        time.sleep(0.05)
    pump(app, 0.8)
finally:
    bf_forge.check = real_check
rep = bf_ui_forge.forge_state(app).get("last_report") or {}
mk = [(c.get("key"), c.get("after")) for c in rep.get("made") or [] if c.get("kind") == "setting"]
check(("line_spacing", 1.3) in mk and ("line_spacing", 1.6) not in mk and abs(app.var("line_spacing").get() - 1.3) < 1e-9,
      f"the more important fix is made, the other doesn't pull it back ({mk})")
check(any(r["id"] == "t_could" for r in rep.get("left") or []), "...and the other one is left, in the report")
for w in fw.win.winfo_children():
    if isinstance(w, tk.Toplevel) and w.title() == "Forgemaster's report":
        w.destroy()
fw.refresh()

# ---------------------------------------------------------------- Finish my book
print("== Finish my book ==")
app.forge_yours = {"body_size"}
fw.finish_dialog()
pump(app, 0.5)
fd = next(w for w in fw.win.winfo_children() if isinstance(w, tk.Toplevel) and w.title() == "Finish my book")
txt = "\n".join(t.get("1.0", "end") for t in fd.winfo_children() if isinstance(t, tk.Text))
check("Forgemaster will change" in txt, "it says what it will change")
combos = [c for c in fd.winfo_children()[1].winfo_children() if isinstance(c, ttk.Combobox)] if len(
    fd.winfo_children()) > 1 else []
for c in [x for w in fd.winfo_children() for x in w.winfo_children() if isinstance(x, ttk.Combobox)]:
    if "Glued (perfect bound)" in c.cget("values"):
        c.set("Sewn signatures (case bound)")
        c.event_generate("<<ComboboxSelected>>")
pump(app, 0.3)
button(fd, "Finish my book").invoke()
end = time.time() + 400
pump(app, 0.5)
while time.time() < end and fw.running:
    app.update()
    time.sleep(0.05)
pump(app, 1.0)
for w in fw.win.winfo_children():
    if isinstance(w, tk.Toplevel):
        w.destroy()
check(app.var("sewing_marks").get() is True and app.var("fmt_impose").get() is True,
      "Finish my book (sewn): sewing marks and the printing sheets")
check(abs(app.var("body_size").get() - bf_core.DEFAULTS["body_size"]) < 1e-9 or "body_size" in app.forge_yours,
      "the locked body size is left as it is")

# ---------------------------------------------------------------- Make it fit
print("== Make it fit ==")
was = app.collect()
fw.fit_dialog()
pump(app, 0.5)
fd = next(w for w in fw.win.winfo_children() if isinstance(w, tk.Toplevel) and w.title() == "Make it fit")
for sp in [x for w in fd.winfo_children() for x in w.winfo_children() if isinstance(x, ttk.Spinbox)]:
    sp.delete(0, "end")
    sp.insert(0, str(max(4, app._last_pages - 6)))
button(fd, "Find the settings").invoke()
end = time.time() + 600
while time.time() < end and str(button(fd, "Find the settings").cget("state")) == "disabled":
    app.update()
    time.sleep(0.1)
pump(app, 0.5)
out = next(t for t in fd.winfo_children() if isinstance(t, tk.Text)).get("1.0", "end")
check("Now:" in out and ("Reached with" in out or "closest" in out), f"it says what it found ({out.strip()[:400]}) last={app._last_pages}")
check(app.collect() == was, "the book's settings weren't changed by the tries")
fd.destroy()

# ---------------------------------------------------------------- the print checklist, your settings
fw.checklist_dialog()
pump(app, 0.3)
cd = next(w for w in fw.win.winfo_children() if isinstance(w, tk.Toplevel) and w.title() == "Print checklist")
txt = next(t for t in cd.winfo_children() if isinstance(t, tk.Text)).get("1.0", "end")
check("Actual size" in txt and "Folding" in txt and "Sewing" in txt, "the print checklist (actual size, folding, sewing)")
cd.destroy()
app.forge_yours = {"body_size", "line_spacing"}
fw.yours_dialog()
pump(app, 0.3)
yd = next(w for w in fw.win.winfo_children() if isinstance(w, tk.Toplevel) and w.title() == "Your settings")
button(yd, "Unlock all").invoke()
pump(app, 0.3)
check(not app.forge_yours, "Your settings: Unlock all")

# ---------------------------------------------------------------- spelling (listed, never changed)
print("== spelling ==")
blk = app.book.chapters[2].blocks[0]
blk.text = blk.text + " The keeper saw teh lamp."
was_text = blk.text
fw.spelling_dialog()
pump(app, 0.5)
sd = next(w for w in fw.win.winfo_children() if isinstance(w, tk.Toplevel) and w.title() == "Spelling")
tree = next(x for w in sd.winfo_children() for x in w.winfo_children() if isinstance(x, ttk.Treeview))
check("teh" in tree.get_children(), "Spelling lists the typo")
tree.selection_set("teh")
button(sd, "Go there").invoke()
pump(app, 0.8)
sel = app.editor.txt.get("sel.first", "sel.last") if app.editor.txt.tag_ranges("sel") else ""
check(app.cur_page == app.edit_tab() and sel == "teh", "Go there opens the Book Editor on the word")
tree.selection_set("teh")
button(sd, "Right in this book").invoke()
pump(app, 0.3)
check("teh" not in tree.get_children() and "teh" in bf_ui_forge.forge_state(app).get("words", []),
      "Right in this book: kept with the book, and not listed again")
check(app.book.chapters[2].blocks[0].text == was_text, "the text isn't changed")
sd.destroy()

# ---------------------------------------------------------------- a project keeps the locks
app.var("line_spacing").set(1.3)
proj = os.path.join(TMP, "book.bookforge")
app._forge_keep()
bf_edit.save_project(proj, app.book, app.collect(), "2.5.0")
book2, _s2 = bf_edit.load_project(proj)
check("line_spacing" in (book2.forge or {}).get("yours", []) and "undo" not in (book2.forge or {}),
      "a project keeps the locks (and not the undo record)")

# ---------------------------------------------------------------- the buttons
app.show_tab(0)
pump(app, 0.3)
check(any(b.cget("text") == "Forgemaster..." for b in buttons(app.pages[4])), "Page Design: Forgemaster... button")
check(any(b.cget("text") == "Forgemaster" for b in buttons(app)), "Home: the Forgemaster tool")

fw.close()
check(not errors, "no errors in the window" + ("" if not errors else ": " + errors[0][-400:]))
app.destroy()
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
