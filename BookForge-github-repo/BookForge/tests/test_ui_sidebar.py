"""UI Phase 11: the sidebar lists the open step's sections.

Checked:
- On Home and on each of the seven steps the sidebar shows: Home, the open step (marked), then that step's sections -
  every main-column card of the step (the side column's previews and summaries excepted), in the page's order; Page
  Design and Print & Export use the same sections as their row of section buttons; Book Editor: Front pages,
  Chapters, Back pages and Find & replace (a book kept as a PDF: Chapters only).
- A section row brings its card to the top of the page (or as far as the page goes) and opens it if it was closed (an
  Advanced card in Guided mode); the section is marked in the sidebar (and, on Page Design and Print & Export, in the
  page's row of section buttons - and the other way round). Scrolling the page moves the mark.
- Book Editor: Front pages / Chapters / Back pages scroll the editor's list to that part; opening a page marks its part;
  Find & replace opens the find window.
- The sidebar changes no setting and holds no setting (navigation only): using every row on every step leaves
  collect(), the book and the unsaved state as they were.
- It follows a step change, Home, a theme switch and a language switch (the names are translated).
- Collapsible (a rail of icons, names as tips), resizable (drag the edge; double-click puts it back; 190-380 px),
  both kept in ui.json; a short window (1366 x 768 at 125 %): the list scrolls, Guided / Advanced stay whole.
Run: python tests/test_ui_sidebar.py   (needs a display; skips without one)"""
import json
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
TMP = tempfile.mkdtemp(prefix="bf_sidebar_")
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
import bf_i18n                         # noqa: E402
import bf_theme as th                  # noqa: E402
import bf_ui_shell as shell            # noqa: E402

BF.messagebox.showinfo = BF.messagebox.showwarning = BF.messagebox.showerror = lambda *a, **k: None
BF.messagebox.askyesno = lambda *a, **k: True
src = os.path.join(TMP, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    for i in range(1, 9):
        f.write(f"Chapter {i}\n\n" + "The lantern burned all night by the harbour wall. " * 80 + "\n\n")

app = BF.App()
app.geometry("1500x950+0+0")
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-500:])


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
    pump(0.4)


def walk(w):
    yield w
    for c in w.winfo_children():
        yield from walk(c)


app.var("source_path").set(src)
app.scan(force=True)
idle()
nav = app.nav
s = shell.scaling(app)


def rows():
    return [(k, n, lvl) for (k, n, _i), lvl in zip(nav.items, nav.levels)]


def page_cards(step):
    """The step's main-column cards, from the page itself: shown, not a copy of a side-column card, in page order."""
    page = app.pages[th.tab_index(step)]

    def title(c):
        lab = getattr(c, "title_lab", None)
        return str(lab.cget("text")) if lab is not None else ""
    side = {title(c) for c in walk(page.side) if isinstance(c, shell.Card)} if page.side is not None else set()
    out = []
    for c in page.inner.winfo_children():
        if isinstance(c, shell.Card) and c.winfo_manager() == "grid" and title(c) and title(c) not in side:
            out.append((int(c.grid_info()["row"]), title(c)))
    return [t for _r, t in sorted(out)]


def state():
    b = app.book
    return (json.dumps(app.collect(), sort_keys=True, default=str),
            [(c.title, c.include) for c in b.chapters] if b else None, app.unsaved)


# ---------------------------------------------------------------- 1. what the sidebar lists
print("== the rows ==")
app.show_home()
pump(0.4)
r = rows()
# (2.4.0) with a book open, Home is the book's overview first: its three sections come before the others
overview = ["Continue where you left off", "Your book", "The seven steps"] if app.book is not None else []
check(r[0][:3:2] == ("home", 0) and nav.active == 0 and [x[1] for x in r[1:]] ==
      overview + ["Start a new book", "Your first book", "Recent projects", "Supported formats"] and
      all(x[2] == 1 for x in r[1:]), f"Home: Home, then its sections ({[x[1] for x in r]})")
for i, (key, label, _c) in enumerate(th.TABS):
    app.shelf.select(i)
    idle()
    r = rows()
    head_ok = [x[:3:2] for x in r[:2]] == [("home", 0), (key, 0)] and nav.active == 1 and r[1][1] == label
    names = [x[1] for x in r[2:]]
    if key in ("lay", "out"):
        want = [t for k, t, _ic in getattr(app, key.upper() + "_SECTIONS")]
    elif key == "edit":
        want = ["Front pages", "Chapters", "Back pages", "Find & replace"]
    else:
        want = page_cards(key)
    check(head_ok and names == want and all(x[2] == 1 for x in r[2:]) and len(names) >= 2,
          f"{label}: Home, the step, then its {len(names)} sections {names}")
    if key not in ("lay", "out", "edit"):
        check(names == page_cards(key), f"{label}: the sections are the page's own cards, in its order")
    check(all(ic for _k, _n, ic in nav.items), f"{label}: every row has an icon")
check(not errors, f"no window errors {errors[:1]}")

# every card of every step is reachable from the sidebar (the brief: every feature stays reachable)
missing = []
for key, label, _c in th.TABS:
    if key == "edit":
        continue
    app.shelf.select(th.tab_index(key))
    idle()
    listed = {x[1] for x in rows()[2:]}
    missing += [(key, t) for t in page_cards(key) if t not in listed]
check(not missing, f"every main-column card on every step has a sidebar row {missing[:3]}")

# ---------------------------------------------------------------- 2. a section row brings it into view
print("== going to a section ==")
before = state()
app.experience.set("guided")
app._experience_changed()
pump(0.3)
for key, label, _c in th.TABS:
    if key == "edit":
        continue
    app.shelf.select(th.tab_index(key))
    idle()
    page = app.pages[th.tab_index(key)]
    for n, (k, name, lvl) in enumerate(rows()):
        if lvl != 1:
            continue
        item = next(x for x in app._side_items if x[0] == k)
        card = item[3]
        nav.on_pick(n)
        pump(0.6)
        top = card.winfo_rooty() - page.canvas.winfo_rooty()
        at_end = page.canvas.yview()[1] >= 0.999
        opened = getattr(card, "opened", True)
        ok = (abs(top) <= int(6 * s) or (at_end and 0 <= top < page.canvas.winfo_height())) and opened
        check(ok and nav.sub == n, f"{label} › {name}: in view at the top{' (end of the page)' if at_end else ''}, "
                                   f"open, marked ({top} px, sub {nav.sub})")
        if key in ("lay", "out"):
            tags = getattr(app, key + "_nav")
            teal = [kk for kk, t in tags.items() if t.teal]
            check(teal == [k[2:]], f"{label} › {name}: the page's section button is marked too ({teal})")
check(state() == before, "using every section row on every step changes no setting, chapter or unsaved state")

# the page's own section buttons mark the sidebar too, and scrolling moves the mark
for key in ("lay", "out"):
    app.shelf.select(th.tab_index(key))
    idle()
    secs = getattr(app, key.upper() + "_SECTIONS")
    k = secs[2][0]
    getattr(app, key + "_nav")[k].command()
    pump(0.8)
    check(nav.items[nav.sub][0] == "s:" + k, f"{key}: the page's section button marks the sidebar ({nav.sub})")
for key in ("chap", "lay", "out", "src"):
    app.shelf.select(th.tab_index(key))
    idle()
    page = app.pages[th.tab_index(key)]
    page.canvas.yview_moveto(0.0)
    pump(0.6)
    first = nav.sub
    app.__dict__.get("_side_chosen", {}).pop(key, None)
    app.__dict__.get("_sec_chosen", {}).pop(key, None)
    page.canvas.yview_moveto(1.0)
    pump(0.6)
    check(first == 2 and nav.sub is not None and nav.sub > 2,
          f"{key}: scrolled to the top the first section is marked, to the end a later one ({first} → {nav.sub})")
    page.canvas.yview_moveto(0.0)
    pump(0.5)

# an Advanced card closed in Guided mode opens from the sidebar
app.shelf.select(th.tab_index("out"))
idle()
adv = app.out_cards["advanced"]
adv.set_open(False)
pump(0.2)
i = [k for k, _n, _l in rows()].index("s:advanced")
nav.on_pick(i)
pump(0.6)
check(adv.opened, "Guided: a closed Advanced card opens from its sidebar row")

# the step's own row: back to the top; Home: Home
page = app.pages[th.tab_index("out")]
nav.on_pick(1)
pump(0.5)
check(page.canvas.yview()[0] == 0.0 and app.cur_page == th.tab_index("out"),
      "the step's own row: back to the top of its page")
nav.on_pick(0)
pump(0.4)
check(app._home_shown and nav.active == 0, "the Home row opens Home")
i = [k for k, _n, _l in rows()].index("s:h_recent")
nav.on_pick(i)
pump(0.5)
check(nav.sub == i, "Home: a section row marks it")

# ---------------------------------------------------------------- 3. Book Editor
print("== Book Editor ==")
app.shelf.select(th.tab_index("edit"))
idle()
ed = app.editor
keys = [k for k, _n, _l in rows()]
for k, head in (("s:ed_back", "BACK PAGES"), ("s:ed_ch", "CHAPTERS"), ("s:ed_front", "FRONT PAGES")):
    nav.on_pick(keys.index(k))
    pump(0.4)
    n = ed.rows.index(("head", head))
    y = ed.lst.ys[n] - ed.lst.canvasy(0)
    end = ed.lst.yview()[1] >= 0.999
    check(nav.sub == keys.index(k) and (abs(y) <= int(6 * s) or end),
          f"Book Editor › {k[5:]}: the list shows that part at its top ({y:.0f} px), marked")
ch_rows = [n for n, it in enumerate(ed.rows) if it[0] == "ch"]
ed.lst.selection_set(ch_rows[2])
ed.lst.event_generate("<<ListboxSelect>>")
pump(0.6)
check(nav.sub == keys.index("s:ed_ch"), f"opening a chapter marks Chapters ({nav.sub})")
fr = [n for n, it in enumerate(ed.rows) if it[0] == "sec"][0]
ed.lst.selection_set(fr)
ed.lst.event_generate("<<ListboxSelect>>")
pump(0.6)
check(nav.sub == keys.index("s:ed_front"), f"opening a front page marks Front pages ({nav.sub})")
tops = set(app.winfo_children())
nav.on_pick(keys.index("s:ed_find"))
pump(0.5)
new = [w for w in app.winfo_children() if w not in tops and isinstance(w, tk.Toplevel)]
fw = getattr(ed, "find_win", None)
check(bool(new) or (fw is not None and fw.winfo_exists()), "Find & replace opens the find window")
for w in new:
    w.destroy()
pump(0.2)
check(not errors, f"no window errors {errors[:1]}")

# ---------------------------------------------------------------- 3b. a dropdown list open (review, Phase 11)
# Tk's focus_get raises KeyError('popdown') while a dropdown's list has the focus: BookForge's own controls (the
# sidebar, buttons, tiles...) were left half drawn if they were redrawn then ("Other layouts" opens such a list)
app.shelf.select(th.tab_index("out"))
idle()
n0 = len(errors)
other = [t for t in app.layout_tiles if not getattr(t, "art", None)][-1]
other.command()
pump(0.4)
try:
    focus_in_list = "popdown" in str(app.tk.call("focus"))
except tk.TclError:
    focus_in_list = False
try:
    nav._paint()
    for w in walk(app.pages[th.tab_index("out")]):
        if isinstance(w, (shell.Tag, shell.ChoiceTile, shell.Switch)):
            w.draw()
except Exception as e:                       # (before the fix: KeyError('popdown'))
    errors.append(repr(e))
pump(0.2)
check(len(errors) == n0, f"a dropdown's list open (focus in it: {focus_in_list}): the sidebar and the page's own "
                         f"buttons still draw {errors[n0:n0 + 1]}")
app.tk.call("ttk::combobox::Unpost", app.layout_combo) if focus_in_list else None
app.focus_force()
app.shelf.select(th.tab_index("edit"))
idle()

# ---------------------------------------------------------------- 4. navigation only
side_inputs = [w for w in walk(app.side) if isinstance(w, (tk.Entry, tk.Text, tk.Listbox, tk.Spinbox)) or
               w.winfo_class() in ("TEntry", "TCombobox", "TSpinbox", "TCheckbutton", "TRadiobutton", "Text")]
check(not side_inputs, f"the sidebar holds no setting of a book (navigation only) {side_inputs[:2]}")

# ---------------------------------------------------------------- 5. collapse, resize, kept
print("== collapse and resize ==")
app._no_save = False
ui_json = os.path.join(BF.app_dir(), "ui.json")
app._side_rail(True)
pump(0.6)
check(app.side.winfo_width() <= int(70 * s) and not app.side_bottom.winfo_manager() and nav.rail(),
      f"collapsed: a rail of icons ({app.side.winfo_width()} px), Guided / Advanced hidden")
nav.hover = 1
check(nav._tip_words() == BF.T("Book Editor"), "the rail: a row's name shows as a tip")
nav.hover = None
check(json.load(open(ui_json)).get("sidebar_rail") is True, "the rail is kept in ui.json")
app._side_rail(False)
pump(0.6)
check(app.side.winfo_width() == int(220 * s) and app.side_bottom.winfo_manager() and not nav.rail(),
      f"expanded again: as wide as before ({app.side.winfo_width()} px)")
for want, got in ((300, 300), (100, 190), (1000, 380)):
    app._side_set_width(want)
    pump(0.3)
    check(app.side.winfo_width() == int(got * s), f"width {want} → {got} px ({app.side.winfo_width()})")
app._side_set_width(260)
grip = app.side_grip
pump(0.3)
x0 = app.side.winfo_rootx()
grip.event_generate("<B1-Motion>", x=2, y=50, rootx=x0 + int(300 * s), rooty=300, when="now")
grip.event_generate("<ButtonRelease-1>", x=2, y=50, rootx=x0 + int(300 * s), rooty=300, when="now")
pump(0.3)
kept = json.load(open(ui_json)).get("sidebar_w")
check(abs(app.side.winfo_width() - int(300 * s)) <= 2 and abs(kept - 300) <= 1,
      f"dragging the edge resizes it and the width is kept ({app.side.winfo_width()} px, {kept})")
before = state()
app._rebuild(not app.dark)
idle()
check(abs(app.side.winfo_width() - int(300 * s)) <= 2 and app.nav.active == 1 and
      app.nav.items[1][0] == "edit", "a theme switch keeps the width and the open step's rows")
nav = app.nav

def no_theme(st):
    d = json.loads(st[0])
    d.pop("dark_mode", None)
    return d, st[1]


check(no_theme(state()) == no_theme(before), "a theme switch keeps the settings and the book")
grip = app.side_grip
for t in (1000, 1100):                  # (a double-click: two presses close together)
    grip.event_generate("<ButtonPress-1>", x=2, y=50, time=t, when="now")
    grip.event_generate("<ButtonRelease-1>", x=2, y=50, time=t + 20, when="now")
pump(0.3)
check(app.side.winfo_width() == int(220 * s) and "sidebar_w" not in json.load(open(ui_json)),
      "double-clicking the edge puts the width back")
app._no_save = True

# ---------------------------------------------------------------- 6. language, short window
print("== language and a short window ==")
bf_i18n.set_language("es")
app._rebuild(app.dark, keep_status=False)
idle()
app.shelf.select(th.tab_index("lay"))
idle()
nav = app.nav
shown = [BF.T(n) for _k, n, _l in nav.items]
check(all(a != b for a, b in zip(shown, [n for _k, n, _l in nav.items])), f"Spanish: every row translated {shown[:4]}")
bf_i18n.set_language("en")
app._rebuild(app.dark, keep_status=False)
idle()
app.tk.call("tk", "scaling", 96 * 1.25 / 72)
app._rebuild(app.dark)
app.geometry("1366x768+0+0")
idle()
app.shelf.select(th.tab_index("lay"))
idle()
nav = app.nav
s2 = shell.scaling(app)
seg = [w for w in walk(app.side_bottom) if isinstance(w, shell.Segmented)][0]
inside = seg.winfo_rooty() + seg.winfo_height() <= app.side.winfo_rooty() + app.side.winfo_height()
below = nav.winfo_rooty() + nav.winfo_height() <= seg.winfo_rooty()
check(inside and below, f"1366 x 768 at 125 %: the list and Guided / Advanced both fit ({nav.winfo_height()} px)")
spare = nav.total_h() - nav.winfo_height()
if spare > 0:
    nav.bf_wheel(-120)
    pump(0.2)
    check(nav.top > 0, "... the list scrolls with the mouse wheel")
    nav.focus_force()
    pump(0.1)
    for _i in range(len(nav.items)):
        nav.event_generate("<Down>", when="now")
    pump(0.2)
    check(nav.cursor == len(nav.items) - 1 and nav.top == spare, "... and the keyboard's place stays in view")
else:
    check(nav.row_h <= int(44 * s2), "... the rows fit as they are")
check(not errors, f"no window errors {errors[:1]}")
app.destroy()
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
