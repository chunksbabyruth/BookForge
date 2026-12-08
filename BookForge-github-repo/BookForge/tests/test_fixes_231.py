"""2.3.1: texts cut off or left in English in the 2.2 / 2.3 windows, found by going through them in all 11 languages.

Checked, in every interface language, on a 1366 x 768 and a 1440 x 900 screen:
- the page designer (title page and contents page): every button of the top row is shown whole (a second row when
  the window is narrower than the buttons - Undo and Redo were cut off or hidden, in English too for the contents
  page); the {title} ... {credit} buttons, Duplicate / Delete and the Order buttons are shown whole; the names of
  the place and size fields are not cut ("По горизонтали" was cut to 7 letters); the notes about the page show all
  their lines (they were cut to one or two); the window fits the screen; "Delete", "Down" and the built-in font
  names are in the interface language;
- Book Structure: the line under Automatic / Designed wraps inside the card and the Design... button is inside it (in
  Spanish, Portuguese, Russian, Vietnamese and Punjabi the line ran off the card and the button was cut off); the
  overview's rows wrap instead of running under the column on the right ("Title page · designed");
- Customize colours: the colour names are not cut ("Приподнятая поверхность");
- the window's title is in the language chosen while BookForge is open (it stayed in the language it started in);
- every step (and Settings, Help, About, My fonts, Edit contents): no label, button or tick box cut off or running
  past its card - the older ones fixed too: the sidebar's heading and "New to bookbinding?" card, Import Book's tick
  boxes, choices and hint, Chapters & Contents' buttons and "use its chapter words", the sample page's "Page 3 of
  13", hints beside a number box, Book Structure's row names, the preview cards' headings, Book Editor's chapter
  buttons; Import Book's "What happens next?" shown after a language change (it stayed hidden after a preview);
  the Book Editor's "(default)" size in the language;
- English looks as before: the title page designer's buttons on one row on a 1440 x 900 screen (the contents page's
  eight take two rows there - Redo was hidden), the colour names 16 letters wide, the Book Editor's chapter buttons
  on one row.
Run: python tests/test_fixes_231.py"""
import os
import sys
import tempfile
import time
import tkinter.font as tkfont

try:
    sys.stdout.reconfigure(errors="backslashreplace")
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
TMP = tempfile.mkdtemp(prefix="bf_fixes231_")
os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
FAILS = []


def check(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg, flush=True)
    if not ok:
        FAILS.append(msg)


import tkinter as tk                                     # noqa: E402
from tkinter import messagebox                           # noqa: E402
import BookForge as BF                                   # noqa: E402
import bf_colors as bc                                   # noqa: E402
import bf_i18n                                           # noqa: E402
import bf_theme as th                                    # noqa: E402
from bf_i18n import T                                    # noqa: E402

messagebox.showinfo = lambda *a, **k: None
messagebox.showwarning = lambda *a, **k: None
messagebox.askyesno = lambda *a, **k: True
ERRORS = []

src = os.path.join(TMP, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    for n, name in enumerate(("The Keeper's Bargain", "Two Hundred and Twelve Steps", "The Light Comes Home",
                              "The Fourth Wheel", "A Letter in the Lamp Room"), 1):
        f.write(f"Chapter {n}: {name}\n\n" + "The fog pressed against the windows of the tower. " * 40 + "\n\n")


def pump(app, t=0.3, cond=None, limit=30):
    end = time.time() + (t if cond is None else limit)
    while time.time() < end:
        app.update()
        if cond is not None and cond():
            app.update()
            return True
        time.sleep(0.02)
    return cond is None


def widgets(w):
    out = [w]
    for c in w.winfo_children():
        out += widgets(c)
    return out


def whole(w):
    """A button or label shown with all of its words: as wide and tall as it asks for, and inside its parent."""
    try:
        if not w.winfo_ismapped():
            return True
        p = w.nametowidget(w.winfo_parent())
        inside = w.winfo_x() + w.winfo_width() <= p.winfo_width() + 1
        wrap = 0
        try:
            wrap = int(float(str(w.cget("wraplength") or 0)))
        except (tk.TclError, ValueError):
            pass
        return inside and (wrap or w.winfo_width() >= w.winfo_reqwidth() - 1) and \
            w.winfo_height() >= w.winfo_reqheight() - 1
    except tk.TclError:
        return True


def cut_in(win, classes=("TButton", "TLabel", "Label", "TCheckbutton")):
    bad = []
    for w in widgets(win):
        if w.winfo_class() in classes and w.winfo_ismapped() and str(w.cget("text")).strip() and not whole(w):
            bad.append(str(w.cget("text"))[:40])
    return bad


def designer(app, key, screen, code):
    app.design_page(key)
    ok = pump(app, cond=lambda: app.__dict__.get("design_win") is not None and app.design_win.alive(), limit=20)
    if not ok:
        check(False, f"{code} {screen}: the {key} designer opens")
        return
    dw = app.design_win
    pump(app, 0.6)
    sw, sh = screen
    W, H = dw.win.winfo_width(), dw.win.winfo_height()
    tag = f"{code} {sw}x{sh} {key}"
    check(W <= sw - 16 and H <= sh - 60, f"{tag}: the designer fits the screen ({W} x {H})")
    bar = dw.undo_btn.master
    bar_buttons = [w for w in bar.winfo_children() if w.winfo_class() == "TButton"]
    bw = bar.winfo_width()
    out = [str(b.cget("text")) for b in bar_buttons if b.winfo_x() + b.winfo_reqwidth() > bw + 1 or
           b.winfo_width() < b.winfo_reqwidth() - 1]
    rows = len({b.winfo_y() for b in bar_buttons})
    check(not out and dw.undo_btn in bar_buttons and dw.redo_btn.winfo_ismapped(),
          f"{tag}: every button of the top row shown whole, Undo and Redo too ({rows} row(s)) {out}")
    if code == "en" and screen == (1440, 900) and key == "title":
        check(rows == 1, f"{tag}: English: the buttons on one row, as before ({rows})")
    kinds = ["text", "picture", "line", "box"] if key == "title" else ["list", "entry", "text"]
    bad = []
    for kind in [None] + kinds:
        ident = None if kind is None else next((x["id"] for x in dw.design["items"] if x["kind"] == kind), None)
        if kind is not None and ident is None:
            continue
        dw.select(ident)
        pump(app, 0.25)
        bad += [f"{kind}: {t}" for t in cut_in(dw.props.inner)]
        for w in widgets(dw.props.inner):          # (labels of a fixed width: the place and size fields' names)
            if w.winfo_class() == "Label" and w.winfo_ismapped() and int(str(w.cget("width")) or 0) > 0:
                if tkfont.Font(font=w.cget("font")).measure(w.cget("text")) > w.winfo_width():
                    bad.append(f"{kind}: {w.cget('text')} (fixed width)")
        if kind == "text":
            shown = [str(w.cget("text")) for w in widgets(dw.props.inner) if "text" in w.keys()]
            if code != "en":
                check(T("Delete") != "Delete" and T("Delete") in shown and T("Down") in shown and "Down" not in shown,
                      f"{tag}: Delete and Down in the language ({T('Delete')}, {T('Down')})")
            vals = [v for w in widgets(dw.props.inner) if w.winfo_class() == "TCombobox"
                    for v in w.tk.splitlist(w.cget("values"))]
            check(T("Times (built-in)") in vals and (code == "en" or "Times (built-in)" not in vals),
                  f"{tag}: the font list's built-in fonts in the language ({T('Times (built-in)')})")
    check(not bad, f"{tag}: the panel's buttons and labels shown whole {bad[:4]}")
    # the notes about the page: one too small text box (title page) or a list in a small box (contents page)
    if key == "title":
        dw.add_text()
        it = dw.item()
        dw.text_box.delete("1.0", "end")
        dw.text_box.insert("1.0", "{title} - {author} - a story of the sea and the fog and the clock that would "
                                  "not keep time")
        pump(app, 0.3)
        dw._set(it, "h", 0.03)
    else:
        lst = next(x for x in dw.design["items"] if x["kind"] == "list")
        dw.select(lst["id"])
        dw._set(lst, "h", 0.1)
    dw.use_var.set(False)
    dw._use_changed()
    dw.render()
    pump(app, 0.6)
    m = dw.msg
    lines = round((m.winfo_reqheight() - 2) / max(1, tkfont.Font(font=m.cget("font")).metrics("linespace")))
    check(m.cget("text") and m.winfo_height() >= m.winfo_reqheight() - 1 and
          m.winfo_y() + m.winfo_height() <= dw.win.winfo_height() and lines >= 2,
          f"{tag}: the notes about the page show all their lines ({lines} lines, {m.winfo_height()} of "
          f"{m.winfo_reqheight()} px)")
    W, H = dw.win.winfo_width(), dw.win.winfo_height()
    check(W <= sw - 16 and H <= sh - 60, f"{tag}: and the window still fits the screen ({W} x {H})")
    dw.close()
    pump(app, 0.2)


def structure(app, code):
    app.shelf.select(th.tab_index("front"))
    pump(app, 0.8, cond=lambda: not app.__dict__.get("_panels_job"), limit=10)
    pump(app, 0.4)
    def inside(w):
        """w and each frame around it inside the one around that, up to the page's scrolling area."""
        while True:
            p = w.nametowidget(w.winfo_parent())
            if p.winfo_class() in ("Canvas", "Tk", "Toplevel"):
                return True
            if w.winfo_x() + w.winfo_width() > p.winfo_width() + 1:
                return False
            w = p

    for key, note in app.design_notes.items():
        f = note.master
        btn = next(w for w in widgets(f) if w.winfo_class() == "TButton")
        check(note.winfo_height() >= note.winfo_reqheight() - 1 and inside(btn) and inside(note) and
              btn.winfo_width() >= btn.winfo_reqwidth() - 1,
              f"{code}: Book Structure, {key}: the line and the Design... button inside the card")
    labels = [w for b in app.order_boxes if b.winfo_viewable() for w in widgets(b)
              if w.winfo_class() == "TLabel" and w.winfo_viewable()]
    over = []
    for w in labels:
        p = w.nametowidget(w.winfo_parent())
        if w.winfo_x() + w.winfo_width() > p.winfo_width() + 1 or w.winfo_height() < w.winfo_reqheight() - 1 or \
                w.winfo_width() < w.winfo_reqwidth() - 1:
            over.append(str(w.cget("text"))[:40])
    rows = [w for w in labels if "·" in str(w.cget("text"))]
    overlap = []
    for w in rows:          # (the name and the section on the right don't overlap)
        sib = [s for s in w.master.winfo_children() if s is not w and s.winfo_class() == "TLabel"]
        for s in sib:
            if w.winfo_x() + w.winfo_width() > s.winfo_x() + 1:
                overlap.append(str(w.cget("text"))[:40])
    check(not over and not overlap and rows, f"{code}: the overview's rows inside their row ({len(labels)} labels; "
                                            f"{(over + overlap)[:3]})")


def overflow(w):
    """w, or a frame around it, runs past the one around that (up to the page's scrolling area)."""
    try:
        while True:
            p = w.nametowidget(w.winfo_parent())
            if p.winfo_class() in ("Canvas", "Tk", "Toplevel"):
                return False
            if w.winfo_ismapped() and w.winfo_x() + w.winfo_width() > p.winfo_width() + 2:
                return True
            w = p
    except (tk.TclError, KeyError):
        return False


def survey(win):
    """The words of every label, button and tick box shown whole and inside its card."""
    bad = []
    for w in widgets(win):
        try:
            if w.winfo_class() not in ("TLabel", "TButton", "TCheckbutton", "TRadiobutton", "Label", "Button",
                                       "Checkbutton", "Radiobutton") or not w.winfo_viewable() or w.winfo_width() <= 1:
                continue
            txt = str(w.cget("text"))
            if not txt.strip():
                continue
            wrap = 0
            try:
                wrap = int(float(str(w.cget("wraplength") or 0)))
            except (tk.TclError, ValueError):
                pass
            if txt.endswith(("\u2026", "...")) and w.winfo_reqheight() <= w.winfo_height() + 2:
                continue                                # (shortened on purpose, with "...")
            if (not wrap and w.winfo_reqwidth() > w.winfo_width() + 2) or w.winfo_reqheight() > w.winfo_height() + 2 \
                    or overflow(w):
                bad.append(txt[:40])
        except tk.TclError:
            pass
    return bad


def steps(app, code, screen):
    bad = []
    for i, (key, _n, _c) in enumerate(th.TABS):
        app.shelf.select(i)
        pump(app, 0.5, cond=lambda: not app.__dict__.get("_panels_job"), limit=10)
        pump(app, 0.4)
        bad += [f"{key}: {t}" for t in survey(app)]
        if key == "src" and app.imp_side.card.master.master.master._side_shown:
            check(app.imp_next.winfo_viewable() or app.imp_side.card.winfo_viewable(),
                  f"{code} {screen[0]}x{screen[1]}: Import Book's side column shows a card")
        if key == "edit":
            ed = app.editor
            vals = list(ed.size_cb.tk.splitlist(ed.size_cb.cget("values")))
            check(T("(default)") in vals and (code == "en" or "(default)" not in vals),
                  f"{code}: the Book Editor's size box in the language ({T('(default)')})")
            if code == "en":
                ys = {b.winfo_y() for b in ed.ch_buttons}
                check(len(ys) == 1, f"English: the Book Editor's chapter buttons on one row ({len(ys)})")
    for name in ("settings_window", "show_help", "about_window", "font_manager", "edit_contents"):
        before = set(w for w in app.winfo_children() if w.winfo_class() == "Toplevel")
        getattr(app, name)()
        pump(app, 0.6)
        for w in [w for w in app.winfo_children() if w.winfo_class() == "Toplevel" and w not in before]:
            bad += [f"{name}: {t}" for t in survey(w)]
            w.destroy()
        pump(app, 0.1)
    check(not bad, f"{code} {screen[0]}x{screen[1]}: every step's labels, buttons and tick boxes shown whole "
                   f"({len(bad)}) {bad[:4]}")


def colours(app, code):
    cw = app.customize_colors()
    pump(app, 0.6)
    bad = []
    for role, (row, chip, name, codel) in cw.rows.items():
        need = tkfont.Font(font=name.cget("font")).measure(name.cget("text"))
        if need > name.winfo_width() or name.winfo_x() + name.winfo_width() > codel.winfo_x():
            bad.append(name.cget("text"))
    check(not bad, f"{code}: Customize colours: every colour's name shown whole {bad[:3]}")
    if code == "en":
        check(all(int(str(r[2].cget("width"))) == 16 for r in cw.rows.values()),
              "English: the colour names 16 letters wide, as before")
    sw, sh = app.winfo_screenwidth(), app.winfo_screenheight()
    check(cw.win.winfo_width() <= sw - 16 and cw.win.winfo_height() <= sh - 60,
          f"{code}: Customize colours still fits the screen ({cw.win.winfo_width()} x {cw.win.winfo_height()})")
    cw.win.destroy()
    pump(app, 0.2)


real_w, real_h = tk.Misc.winfo_screenwidth, tk.Misc.winfo_screenheight
LANGS = [c for c in os.environ.get("BOOKFORGE_I18N_TEST_LANGS", "").split(",") if c] or list(bf_i18n.CODES)
for screen in ((1366, 768), (1440, 900)):
    print(f"== a {screen[0]} x {screen[1]} screen ==")
    BF.App.winfo_screenwidth = lambda self, w=screen[0]: w
    BF.App.winfo_screenheight = lambda self, h=screen[1]: h
    bf_i18n.save_pref(BF.app_dir(), "en")
    app = BF.App()
    app.report_callback_exception = lambda *a: ERRORS.append(a[1])
    app.geometry(f"{screen[0]}x{screen[1] - 80}+0+0")
    pump(app, 0.8)
    app.var("source_mode").set("file")
    app.var("source_path").set(src)
    app.scan(force=True)
    pump(app, cond=lambda: app.book is not None and not app.busy, limit=120)
    app.var("title").set("The Lighthouse Clockmaker")
    app.var("author").set("A. N. Example")
    app.preview_book()                  # (Import Book's side card stayed hidden after a preview and a language change)
    pump(app, cond=lambda: not app.busy and getattr(app, "preview_win", None) is not None, limit=240)
    pump(app, 0.5)
    try:
        app.preview_win.close()
    except Exception:
        pass
    pump(app, 0.3)
    # a designed title page (a picture, a line and a box too) and a contents page with a single entry
    app.shelf.select(th.tab_index("front"))
    pump(app, 0.4)
    app.design_vars["title"].set("designed")
    app._design_chosen("title")
    pump(app, cond=lambda: app.__dict__.get("design_win") is not None, limit=20)
    dw = app.design_win
    import bf_design as bd                                # noqa: E402
    import io                                             # noqa: E402
    from PIL import Image                                 # noqa: E402
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), "#88AACC").save(buf, "PNG")
    dw.add(bd.new_item("picture", data=buf.getvalue(), name="pic.png", x=0.1, y=0.05, w=0.8, h=0.15, fit="fit"))
    dw.add_line()
    dw.add_box()
    dw.done()
    pump(app, 0.3)
    app.design_vars["contents"].set("designed")
    app._design_chosen("contents")
    pump(app, cond=lambda: app.__dict__.get("design_win") is not None, limit=20)
    dw = app.design_win
    dw.add_entry(dw.entries[-1]["uid"])
    dw.done()
    pump(app, 0.3)
    for code in LANGS:
        if code != bf_i18n.CODES[0] or screen != (1366, 768):
            app.set_ui_language(code)
            pump(app, 0.8)
        if screen == (1440, 900):
            want = T("{0} {1} (build {2}) — one-click book maker by {3}").format(
                BF.APP_NAME, BF.APP_VERSION, BF.BUILD_DATE, BF.APP_AUTHOR)
            check(app.title() == want, f"{code}: the window's title in the language chosen ({app.title()[:60]})")
        designer(app, "title", screen, code)
        designer(app, "contents", screen, code)
        steps(app, code, screen)
        if screen == (1440, 900):
            structure(app, code)
            colours(app, code)
    app.set_ui_language("en")
    pump(app, 0.3)
    app._closing = True
    app.destroy()
BF.App.winfo_screenwidth, BF.App.winfo_screenheight = real_w, real_h
check(not ERRORS, f"no window errors {ERRORS[:2]}")
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
