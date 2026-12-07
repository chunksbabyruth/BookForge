"""UI redesign (T-NAV, T-SYNC, T-NOFAKE): moving around the redesigned window, one shared state, no pretend states.

Checked: every way to change step - the steps bar, the sidebar, Back / Continue, Ctrl+1...7, Ctrl+Tab and Home -
first applies the Book Editor's edits, and stays in the Book Editor when they can't be applied (as 2.0.0 did); the
steps that show what was read (Book Details, Book Structure, Chapters & Contents, Book Editor) read the source;
the footer, the File menu and the top bar reach the very same commands (Preview book, Generate printing files,
Open / Save project, Settings, Help, Check for updates, light / dark); Guided / Advanced never changes a setting
(collect() identical) and only closes or opens the cards; the binding tiles and the Page layout dropdown are one
setting; the readiness line follows the real settings check; the window shows no invented state ("saved
automatically", "Verified", "Concept UI", "Studio"...); the custom controls work from the keyboard.
Run: python tests/test_ui_navigation.py   (needs a display; skips without one)"""
import os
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
TMP = tempfile.mkdtemp(prefix="bf_nav_")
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
import bf_theme as th       # noqa: E402

# the commands the window offers in more than one place: recorded instead of run (patched before the window is
# made, so every button and menu entry holds the recorder)
CALLS = []
for name in ("preview_book", "build", "new_book", "open_project_dialog", "save_project_dialog", "settings_window",
             "show_help", "check_updates_window", "toggle_dark"):
    setattr(BF.App, name, (lambda n: lambda self, *a, **k: CALLS.append(n))(name))

src = os.path.join(TMP, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    for i in range(1, 4):
        f.write(f"Chapter {i}\n\n" + "The lantern burned all night by the harbour wall. " * 40 + "\n\n")

app = BF.App()
app._no_save = True
app.geometry("1500x950+0+0")
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-400:])


def pump(t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.02)


def idle(limit=120):
    t0 = time.time()
    while app.busy and time.time() - t0 < limit:
        app.update()
        time.sleep(0.05)
    pump(0.3)


def texts(w, out):
    try:
        cls = w.winfo_class()
        if cls == "Menu":
            n = w.index("end")
            for i in range(0 if n is None else n + 1):
                try:
                    out.append(w.entrycget(i, "label"))
                except tk.TclError:
                    pass
        elif cls == "Canvas":
            out += [w.itemcget(i, "text") for i in w.find_all() if w.type(i) == "text"]
        elif "text" in w.keys():
            out.append(str(w.cget("text")))
    except tk.TclError:
        pass
    for c in w.winfo_children():
        texts(c, out)
    return out


def menu_entry(menu, label):
    n = menu.index("end")
    for i in range(n + 1):
        try:
            if menu.entrycget(i, "label") == label:
                return i
        except tk.TclError:
            pass
    return None


pump(0.8)
app.var("source_mode").set("file")
app.var("source_path").set(src)
app.scan(force=True)
idle()
EDIT = th.tab_index("edit")

# ---------------------------------------------------------------- 1. every way out of the Book Editor commits it
print("== leaving the Book Editor ==")
real_commit = app._commit_editor
log = []


def ways():
    return [("steps bar", lambda: app.shelf.select(EDIT + 1)),
            ("sidebar's Home", lambda: app.nav.on_pick(0)),     # (Phase 11: the sidebar lists Home, the step and
                                                                    #  its sections; the steps are the steps bar's)
            ("Back", app.go_back),
            ("Continue", app.go_next),
            ("Home", app.show_home),
            ("Ctrl+3", lambda: key("<Control-Key-3>")),
            ("Ctrl+Tab", lambda: key("<Control-Tab>"))]


def key(seq):
    if seq == "<Control-Tab>":
        # (a generated Ctrl+Tab doesn't reach Tk's bindings under a virtual display - in 2.0.0 either - so the
        #  window's own Ctrl+Tab binding is run the way Tk runs it)
        script = app.bind_all(seq)
        name = script.split("[", 1)[1].split(" ", 1)[0]
        fields = ["0", "0", "0", "0", "0", "4", "0", "0", "0", "0", "??", "0", "Tab", "0", str(app), "KeyPress",
                  "0", "0", "0"]
        app.tk.call(name, *fields)
        return
    app.focus_force()
    app.update()
    app.event_generate(seq, when="now")


for answer in (True, False):
    for label, go in ways():
        app.shelf.select(EDIT)
        pump(0.2)
        log.clear()
        app._commit_editor = (lambda a: lambda *x, **k: (log.append(1), a)[1])(answer)
        go()
        pump(0.2)
        here = app.cur_page == EDIT and not app._home_shown
        if answer:
            check(log and not here, f"{label}: the editor's edits are applied, then the step changes")
        else:
            check(log and here, f"{label}: edits that can't be applied keep you in the Book Editor")
        app._commit_editor = real_commit
app.shelf.select(0)
pump(0.2)

# auto-scan on the steps that show what was read
seen = []
real_auto = app.auto_scan
app.auto_scan = lambda *a, **k: seen.append(BF.th.TABS[app.cur_page][0])
for k in ("info", "front", "chap", "edit", "lay", "out"):
    n = len(seen)
    app.shelf.select(th.tab_index(k))
    # (wait for the read rather than a fixed time: on a slow machine - GitHub's Mac, 2026-12-01 - the read of one step
    # could come after the next step was shown and be counted for it; steps that don't read wait the 3 s)
    t_end = time.time() + 3.0
    while time.time() < t_end and len(seen) == n:
        pump(0.05)
    pump(0.1)
app.auto_scan = real_auto
check(sorted(set(seen)) == ["chap", "edit", "front", "info"], f"the source is read when Book Details, Book "
                                                              f"Structure, Chapters & Contents or Book Editor opens "
                                                              f"({sorted(set(seen))})")

# ---------------------------------------------------------------- 2. one command, every place it is offered
print("== the same command everywhere ==")
filem, helpm = app.nametowidget(app.cget("menu")).winfo_children()[:2]


def via_menu(label):
    for menu in (filem, helpm):                     # File, then Help
        i = menu_entry(menu, label)
        if i is not None:
            menu.invoke(i)
            return True
    return False


def button(label):
    """The (first) button that shows this text, anywhere in the window."""
    todo = [app]
    while todo:
        w = todo.pop(0)
        try:
            if w.winfo_class() == "TButton" and str(w.cget("text")) in (label, BF.T(label)):
                return w
        except tk.TclError:
            pass
        todo += w.winfo_children()
    return None


def via(widget):
    try:
        widget.invoke()
        return True
    except tk.TclError:
        return False


for name, places in (("preview_book", [lambda: via(app.preview_btn), lambda: via_menu("Preview book")]),
                     ("build", [lambda: via(app.build_btn), lambda: via_menu("▶  Generate printing files")]),
                     ("new_book", [lambda: via(app.head_btns[0]), lambda: via_menu("New book")]),
                     ("open_project_dialog", [lambda: via(app.head_btns[1]), lambda: via_menu("Open project..."),
                                              lambda: via(button("Open project..."))]),     # (the Book Editor's)
                     ("save_project_dialog", [lambda: via(app.head_btns[2]), lambda: via_menu("Save project..."),
                                              lambda: via(button("Save project..."))]),
                     ("settings_window", [lambda: via(app.head_btns[3]), lambda: via_menu("Settings & storage..."),
                                          lambda: via_menu("Interface language...")]),
                     ("show_help", [lambda: via(app.head_btns[4]), lambda: via_menu("How to use, print and bind")]),
                     ("check_updates_window", [lambda: via(app.update_btn), lambda: via_menu("Check for updates...")]),
                     ("toggle_dark", [lambda: via(app.dark_btn)])):
    for n, place in enumerate(places):
        CALLS.clear()
        ok = place()
        check(ok and CALLS == [name], f"{name}: place {n + 1} runs it ({CALLS})")
for seq, name in (("<Control-p>", "preview_book"), ("<Control-g>", "build"), ("<Control-s>", "save_project_dialog")):
    CALLS.clear()
    key(seq)
    pump(0.1)
    check(CALLS == [name], f"{seq} runs {name} ({CALLS})")

# ---------------------------------------------------------------- 3. Guided / Advanced: one state
print("== Guided / Advanced ==")
app.experience.set("advanced")
app._experience_changed()
pump(0.3)
before = app.collect()
opened_adv = [c.opened for c in app.adv_cards]
app.experience.set("guided")
app._experience_changed()
pump(0.3)
after = app.collect()
check(before == after, "switching to Guided changes no setting (collect() identical)")
check(all(opened_adv) and not any(c.opened for c in app.adv_cards),
      f"Advanced opens every extra card, Guided closes them ({sum(opened_adv)}/{len(opened_adv)} open before)")
app.experience.set("advanced")
app._experience_changed()
pump(0.3)
check(app.collect() == before, "and back to Advanced: still identical")

# binding tiles and the Page layout dropdown are one setting
app.shelf.select(th.tab_index("out"))
pump(0.3)
idx = next(i for i, (v, _n, _s) in enumerate(app.LAYOUT_TILES) if v.startswith("Quarto"))
quarto = app.layout_tiles[idx]
quarto._run()
pump(0.2)
check(app.var("imp_layout").get().startswith("Quarto") and quarto.is_on(),
      f"a binding tile sets Page layout ({app.var('imp_layout').get()})")
app.var("imp_layout").set(next(v for v, _n, _s in app.LAYOUT_TILES if v.startswith("Folio")))
pump(0.2)
check(not quarto.is_on() and app.layout_tiles[0].is_on(), "choosing in the dropdown moves the tile highlight")

# ---------------------------------------------------------------- 4. no pretend states
print("== no invented states ==")
for k in ("fmt_pdf", "fmt_impose", "fmt_cover", "fmt_epub", "fmt_docx", "fmt_html", "fmt_txt"):
    app.var(k).set(False)
app._refresh_output_side()
check("Check a setting" in str(app.out_pill.text) or BF.T("Check a setting") == str(app.out_pill.text),
      f"no format ticked: the step says Check a setting ({app.out_pill.text})")
app.var("fmt_pdf").set(True)
app._refresh_output_side()
check(str(app.out_pill.text) in ("Ready to generate", BF.T("Ready to generate")),
      f"one format ticked: Ready to generate ({app.out_pill.text})")
shown = []
for i in range(len(th.TABS)):
    app.shelf.select(i)
    pump(0.2)
    texts(app, shown)
app.show_home()
pump(0.3)
texts(app, shown)
banned = ("saved automatically", "Verified", "detected correctly", "Concept UI", "Studio", "Draft reference",
          "Sample project", "Lighthouse Chronicle", "Secret Garden")
hits = sorted({t for t in shown for b in banned if b.lower() in str(t).lower()})
check(not hits, f"none of the mock-up's invented states or sample names is shown {hits[:4]}")

# ---------------------------------------------------------------- 5. the custom controls from the keyboard
print("== keyboard ==")
app.shelf.select(2)
pump(0.2)
app.shelf.focus_force()
pump(0.1)
app.shelf.event_generate("<Right>", when="now")
pump(0.2)
check(app.cur_page == 3, f"steps bar: the Right arrow opens the next step ({app.cur_page})")
app.nav.focus_force()
pump(0.1)
# (Phase 11: the sidebar is Home, the open step and its sections - Up / Down move along it, Enter opens a row)
first = app.nav.cursor
app.nav.event_generate("<Down>", when="now")
pump(0.2)
check(app.nav.cursor == first + 1 and app.nav.levels[app.nav.cursor] == 1 and app.cur_page == 3,
      f"sidebar: the Down arrow moves to the step's first section and opens nothing ({app.nav.cursor}, "
      f"{app.cur_page})")
app.nav.event_generate("<Down>", when="now")
app.nav.event_generate("<Return>", when="now")
pump(0.8)
check(app.cur_page == 3 and app.nav.sub == first + 2,
      f"sidebar: Enter on a section brings it into view and marks it ({app.nav.sub})")
for _i in range(5):
    app.nav.event_generate("<Up>", when="now")
app.nav.event_generate("<space>", when="now")
pump(0.4)
check(app._home_shown and app.nav.active == 0, "sidebar: Up to Home, Space opens Home")
app.shelf.select(3)
pump(0.2)
check(all(int(w.cget("takefocus") or 0) for w in (app.shelf, app.nav)) and
      all(int(t.cget("takefocus") or 0) for t in app.layout_tiles), "steps bar, sidebar and tiles take the focus")
check(not errors, f"no window errors {errors[:2]}")
app.destroy()
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
