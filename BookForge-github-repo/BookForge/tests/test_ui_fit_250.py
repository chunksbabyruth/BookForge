"""2.5.0: every window and dialog new in 2.5.0, in all 11 interface languages, on a 1366 x 768 and a 1440 x 900
screen: no word cut off, nothing running past its row, its card or its window, and every window on the screen.

Checked (each in every language, on both screens):
- Forgemaster: its window (with things found, a setting locked, Left as it is shown), the disclaimer, the report,
  Finish my book, Make it fit, Print checklist, Spelling (its list's column names too) and Your settings;
- Book flow's window;
- the page designer's Chapter title page, Odd pages, Even pages and Single pages tabs (each kind of item's panel);
- the Preview window (its note and buttons) and Page Design with the page designs on.
For each: every label, button, tick box and choice is as wide and tall as its words need (or wraps), inside the
frame around it, and (outside a scrolling list) inside its window; dropdowns are wide enough for their choices; the
window fits the screen (16 px to spare across, 60 px for a taskbar) and is placed on it.
Run: python tests/test_ui_fit_250.py   (BOOKFORGE_I18N_TEST_LANGS=ru,vi: only those languages)"""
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
TMP = tempfile.mkdtemp(prefix="bf_fit260_")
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
import bf_i18n                                           # noqa: E402
import bf_theme as th                                    # noqa: E402
import bf_ui_design                                      # noqa: E402
import bf_ui_forge                                       # noqa: E402
from bf_i18n import T                                    # noqa: E402

messagebox.showinfo = lambda *a, **k: None
messagebox.showwarning = lambda *a, **k: None
messagebox.askyesno = lambda *a, **k: True
ERRORS = []

src = os.path.join(TMP, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    for n, name in enumerate(("The Keeper's Bargain", "Two Hundred and Twelve Steps", "The Light Comes Home",
                              "The Fourth Wheel", "A Letter in the Lamp Room", "The Clockmaker's Daughter"), 1):
        f.write(f"Chapter {n}: {name}\n\n" + "The fog presed against the windows of the tower. " * (30 + 12 * n) +
                "\n\n")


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


def scrolled(w):
    """w is inside a scrolling area (a canvas): it may be below the visible part."""
    try:
        while True:
            p = w.nametowidget(w.winfo_parent())
            if p.winfo_class() == "Canvas":
                return True
            if p.winfo_class() in ("Tk", "Toplevel"):
                return False
            w = p
    except (tk.TclError, KeyError):
        return False


def overflow(w):
    """w, or a frame around it, runs past the one around that (up to a scrolling area or the window)."""
    try:
        while True:
            p = w.nametowidget(w.winfo_parent())
            if p.winfo_class() in ("Canvas", "Tk", "Toplevel"):
                return False
            if w.winfo_ismapped() and (w.winfo_x() + w.winfo_width() > p.winfo_width() + 2 or w.winfo_x() < -1):
                return True
            w = p
    except (tk.TclError, KeyError):
        return False


TEXTS = ("TLabel", "TButton", "TCheckbutton", "TRadiobutton", "Label", "Button", "Checkbutton", "Radiobutton")


def survey(win):
    """What doesn't show whole in win: [description]."""
    bad = []
    top = win.winfo_toplevel()
    try:
        tx, ty, tw, th_ = top.winfo_rootx(), top.winfo_rooty(), top.winfo_width(), top.winfo_height()
    except tk.TclError:
        return bad
    for w in widgets(win):
        try:
            cls = w.winfo_class()
            if not w.winfo_viewable() or w.winfo_width() <= 1:
                continue
            if cls in TEXTS:
                txt = str(w.cget("text"))
                if not txt.strip():
                    continue
                wrap = 0
                try:
                    wrap = int(float(str(w.cget("wraplength") or 0)))
                except (tk.TclError, ValueError):
                    pass
                if txt.endswith(("…", "...")) and w.winfo_reqheight() <= w.winfo_height() + 2 and \
                        w.winfo_reqwidth() <= w.winfo_width() + 2:
                    pass
                elif (not wrap and w.winfo_reqwidth() > w.winfo_width() + 2) or \
                        w.winfo_reqheight() > w.winfo_height() + 2:
                    bad.append(f"cut: {txt[:40]!r} ({w.winfo_width()}/{w.winfo_reqwidth()} x "
                               f"{w.winfo_height()}/{w.winfo_reqheight()})")
                    continue
                elif wrap and wrap > w.winfo_width() + 4 and w.winfo_reqwidth() > w.winfo_width() + 2:
                    bad.append(f"wraps wider than it is: {txt[:40]!r} ({wrap} > {w.winfo_width()})")
                    continue
                if overflow(w):
                    bad.append(f"runs past its frame: {txt[:40]!r}")
                    continue
                if not scrolled(w) and (w.winfo_rootx() + w.winfo_width() > tx + tw + 1 or
                                        w.winfo_rooty() + w.winfo_height() > ty + th_ + 1):
                    bad.append(f"outside its window: {txt[:40]!r}")
            elif cls == "TCombobox":
                f = tkfont.nametofont("TkDefaultFont")
                try:
                    f = tkfont.Font(font=w.cget("font"))
                except tk.TclError:
                    pass
                vals = list(w.tk.splitlist(w.cget("values"))) + [w.get()]
                if len(vals) > 40:          # (a font list: the computer's own font names, as before 2.5.0)
                    continue
                need = max((f.measure(v) for v in vals if v), default=0)
                if need > w.winfo_width() - 22:
                    longest = max(vals, key=f.measure)
                    bad.append(f"dropdown too narrow: {longest[:40]!r} ({w.winfo_width()} for {need})")
                elif overflow(w):
                    bad.append("a dropdown runs past its frame")
            elif cls == "Treeview":
                f = tkfont.nametofont("TkHeadingFont")
                for col in ("#0",) + tuple(w.cget("columns")):
                    head = str(w.heading(col, "text"))
                    if head and f.measure(head) + 12 > int(w.column(col, "width")):
                        bad.append(f"list column name cut: {head!r} ({w.column(col, 'width')} for "
                                   f"{f.measure(head) + 12})")
        except tk.TclError:
            pass
    return bad


def on_screen(top, sw, sh):
    try:
        top.update_idletasks()
        x, y, w, h = top.winfo_rootx(), top.winfo_rooty(), top.winfo_width(), top.winfo_height()
    except tk.TclError:
        return True, "?"
    # (the size leaves room for a title bar and a taskbar; where it is, the window manager may move it a little -
    # below macOS's menu bar - so it must only be on the screen)
    ok = w <= sw - 16 and h <= sh - 60 and x >= 0 and y >= 0 and x + w <= sw and y + h <= sh
    return ok, f"{w}x{h}+{x}+{y}"


def look(app, name, top, sw, sh, code, extra=None):
    pump(app, 0.5)
    bad = survey(top) + (extra or [])
    ok, geo = on_screen(top, sw, sh)
    check(not bad and ok, f"{code} {sw}x{sh} {name}: shown whole, on the screen ({geo}) {bad[:4]}")


def new_tops(app, before):
    out = []
    for w in widgets(app):
        if w.winfo_class() == "Toplevel" and w not in before and w.winfo_exists():
            out.append(w)
    return out


def all_tops(app):
    return set(w for w in widgets(app) if w.winfo_class() == "Toplevel")


def forgemaster(app, sw, sh, code):
    # the disclaimer (it waits for an answer: looked at, then Cancel)
    seen = {}

    def answer():
        tops = [w for w in all_tops(app) if w.winfo_exists() and w.title() == T(bf_ui_forge.DISCLAIMER[0])]
        if not tops:
            app.after(200, answer)
            return
        d = tops[0]
        pump(app, 0.4)
        seen["bad"] = survey(d)
        seen["geo"] = on_screen(d, sw, sh)
        d.destroy()
    app.after(300, answer)
    bf_ui_forge.disclaimer(app)
    ok, geo = seen.get("geo", (False, "not shown"))
    check(not seen.get("bad") and ok, f"{code} {sw}x{sh} the disclaimer: shown whole, on the screen ({geo}) "
                                      f"{(seen.get('bad') or [])[:4]}")
    bf_ui_forge.forge_state(app)["no_disclaimer"] = True
    bf_ui_forge.forge_state(app)["ignored"] = []           # (each language leaves one thing as it is)
    app.forgemaster()
    pump(app, cond=lambda: app.__dict__.get("forge_win") is not None, limit=20)
    fw = app.forge_win
    if not fw.items:
        check(False, f"{code}: Forgemaster found things to look at")
    fw.ignore(fw.items[-1])
    fw.show_left.set(True)
    fw.refresh()
    look(app, "Forgemaster", fw.win, sw, sh, code)
    rep = {"rounds": 2, "found": [1, 2, 3], "stopped": True,
           "made": [{"kind": "setting", "key": "margin_inner", "before": 0.5, "after": 0.75},
                    {"kind": "page", "key": "12", "data": {"lines": 1}}],
           "left": [{"what": it.what, "why": "locked", "advice": it.advice} for it in fw.items[:3]]}
    for name, open_ in (("the report", lambda: fw.report_dialog(rep)), ("Finish my book", fw.finish_dialog),
                        ("Make it fit", fw.fit_dialog), ("Print checklist", fw.checklist_dialog),
                        ("Spelling", fw.spelling_dialog), ("Your settings", fw.yours_dialog)):
        before = all_tops(app)
        open_()
        pump(app, 0.6)
        tops = new_tops(app, before)
        if not tops:
            check(False, f"{code} {sw}x{sh} {name} opens")
            continue
        for d in tops:
            look(app, name, d, sw, sh, code)
            d.destroy()
        pump(app, 0.1)
    fw.close()
    pump(app, 0.2)


def designer(app, sw, sh, code):
    for tab in ("chapter", "odd", "even"):
        app.design_page("pages", tab)
        pump(app, cond=lambda: app.__dict__.get("design_win") is not None and app.design_win.alive(), limit=20)
        dw = app.design_win
        dw.set_tab(tab)
        pump(app, 0.6)
        bad, kinds = [], set()
        for it in [None] + list(dw.design["items"]):
            if it is not None and it["kind"] in kinds:
                continue
            if it is not None:
                kinds.add(it["kind"])
            dw.select(None if it is None else it["id"])
            pump(app, 0.25)
            bad += [f"{'page' if it is None else it['kind']}: {b}" for b in survey(dw.win)]
        look(app, f"page designer, {tab}", dw.win, sw, sh, code, extra=sorted(set(bad))[:6])
        dw.done()
        pump(app, 0.4)
    app.design_page("pages", bf_ui_design.SINGLE, page=9)
    pump(app, cond=lambda: app.__dict__.get("design_win") is not None and app.design_win.alive(), limit=20)
    dw = app.design_win
    pump(app, 0.8)
    look(app, "page designer, Single pages", dw.win, sw, sh, code)
    dw.cancel()
    pump(app, 0.3)


real_w, real_h = tk.Misc.winfo_screenwidth, tk.Misc.winfo_screenheight
LANGS = [c for c in os.environ.get("BOOKFORGE_I18N_TEST_LANGS", "").split(",") if c] or list(bf_i18n.CODES)
for screen in ((1366, 768), (1440, 900)):
    sw, sh = screen
    print(f"== a {sw} x {sh} screen ==")
    BF.App.winfo_screenwidth = lambda self, w=sw: w
    BF.App.winfo_screenheight = lambda self, h=sh: h
    tk.Toplevel.winfo_screenwidth = lambda self, w=sw: w
    tk.Toplevel.winfo_screenheight = lambda self, h=sh: h
    bf_i18n.save_pref(BF.app_dir(), "en")
    app = BF.App()
    app.report_callback_exception = lambda *a: ERRORS.append(a[1])
    app.geometry(f"{sw}x{sh - 80}+0+0")
    pump(app, 0.8)
    app.var("source_mode").set("file")
    app.var("source_path").set(src)
    app.scan(force=True)
    pump(app, cond=lambda: app.book is not None and not app.busy, limit=120)
    app.var("title").set("The Lighthouse Clockmaker")
    app.var("author").set("A. N. Example")
    app.var("margin_inner").set(0.4)                       # (locked: yours, with something to fix)
    app.var("toc").set(True)
    # page designs on: the designer once (Done), then a preview for Single pages and Book flow
    app.design_page("pages", "odd")
    pump(app, cond=lambda: app.__dict__.get("design_win") is not None, limit=20)
    app.design_win.done()
    pump(app, 0.5)
    app.preview_book()
    pump(app, cond=lambda: not app.busy and getattr(app, "preview_win", None) is not None, limit=240)
    pump(app, 0.5)
    app.preview_win.close()
    pump(app, 0.3)
    for code in LANGS:
        if code != "en":
            app.set_ui_language(code)
            pump(app, 0.8)
        forgemaster(app, sw, sh, code)
        fl = app.book_flow()
        pump(app, 0.8)
        look(app, "Book flow", fl.win, sw, sh, code)
        before = all_tops(app)
        fl.edit_prefs()
        pump(app, 0.6)
        for d in new_tops(app, before):
            look(app, "Book flow's Checks and their numbers", d, sw, sh, code)
            d.destroy()
        fl.close()
        pump(app, 0.2)
        designer(app, sw, sh, code)
        app.preview_book()
        pump(app, cond=lambda: not app.busy and getattr(app, "preview_win", None) is not None, limit=240)
        pw = app.preview_win
        for size in ((900, 640), (min(1100, sw - 40), min(800, sh - 80))):
            pw.w.geometry(f"{size[0]}x{size[1]}+10+10")
            pump(app, 0.6)
            look(app, f"the Preview window at {size[0]}x{size[1]}", pw.w, sw, sh, code)
        pw.close()
        pump(app, 0.2)
        app.shelf.select(th.tab_index("lay"))
        pump(app, 0.8, cond=lambda: not app.__dict__.get("_panels_job"), limit=10)
        pump(app, 0.4)
        bad = [b for b in survey(app.pages[th.tab_index("lay")]) if "outside its window" not in b]
        check(not bad, f"{code} {sw}x{sh} Page Design with page designs on: shown whole {bad[:4]}")
    app.set_ui_language("en")
    pump(app, 0.3)
    app._closing = True
    app.destroy()
BF.App.winfo_screenwidth, BF.App.winfo_screenheight = real_w, real_h
check(not ERRORS, f"no window errors {[str(e)[:120] for e in ERRORS[:3]]}")
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
