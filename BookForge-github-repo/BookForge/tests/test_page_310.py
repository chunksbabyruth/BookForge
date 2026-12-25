"""BookForge 3.1.0: a book's page starts the way it should.

Robert, 2026-12-23: "The books kinda looked different ... off center & off to the right". His remembered settings had margins of
3.4 in inside and 1.87 in outside, and 9 pt text. A sheet margin of 400 pt (Advanced output settings) shrank the printed pages to
27 %; Forgemaster then made the book's margins big enough on paper at that size, and every later book started with them. Scrolling
over a number box or a dropdown changed settings too.

- a fresh BookForge: the text is in the middle of the page, in both layouts;
- Forgemaster: never margins that leave a narrow block of text; it finds the sheets' margins that shrink the pages, and margins
  that leave little of the page, and its fixes put them right; Run Forgemaster ends with a usual page;
- remembered margins like those: asked once for a new book, Yes sets the standard page, No and a second book leave it alone;
  margins you set yourself, and a project's, are never asked about;
- the mouse wheel changes no setting on any step, and scrolls the page also over a number box.

Run: python tests/test_page_310.py"""
import json
import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
HOME = tempfile.mkdtemp(prefix="bf-page310-")
os.environ.update(HOME=HOME, APPDATA=HOME, BOOKFORGE_NO_UPDATE_CHECK="1", BOOKFORGE_NO_OPEN="1")
import faulthandler  # noqa: E402

faulthandler.dump_traceback_later(1800, exit=True)
fails = []


def check(ok, what):
    print(("PASS  " if ok else "FAIL  ") + what, flush=True)
    if not ok:
        fails.append(what)


import bf_core  # noqa: E402
import bf_forge as fm  # noqa: E402
from bf_core import Block, Book, Chapter  # noqa: E402

LETTER = "Letter (8.5 x 11 in)"
D = bf_core.DEFAULTS
STD = {k: D[k] for k in fm.MARGINS}
SHEETS = dict(fmt_impose=True, imp_layout="Folio - 2 pages per side", sig_format="Perfect bound (every sheet separate)",
              sheet_size="Legal", imp_position="Snug against binding edge", imp_top=400.0)
HIS = dict(SHEETS, margin_inner=3.4, margin_outer=1.87, margin_top=1.87, margin_bottom=1.87, body_size=9.0)
book = Book(title="A Lamp", author="A. Writer", chapters=[Chapter(title=f"Chapter {i}", blocks=[
    Block("para", "The lamp was lit every evening, and somebody always came to look at it before the night began. " * 5)
    for _ in range(60)]) for i in range(1, 30)])


def found(s):
    return {i.id: i for i in fm.check(fm.Context(s, book))}


def share(s):
    return min(fm.text_share(s, (8.5, 11)))


# ---------------------------------------------------------------- Forgemaster
s = dict(D, page_size=LETTER, **SHEETS)
got = found(s)
check(abs(fm.Context(s, book).page_scale() - 0.268) < 0.01, "a sheet margin of 400 pt prints the pages at 27 %")
check("gutter" in got and not got["gutter"].changes and bool(got["gutter"].advice) and
      all(not i.changes for k, i in got.items() if k.startswith("margin:")), "the margins aren't blown up to make up for it: advice only")
it = got.get("sheet_margins")
check(it is not None and it.level == "should" and [(c.key, c.after) for c in it.changes if c.key.startswith("imp_")] == [("imp_top", 0.0)],
      "what shrinks the pages is found, and its fix sets it to 0")
s2 = dict(s, imp_top=0.0)
check("sheet_margins" not in found(s2) and "sheet_margins" not in found(dict(s2, imp_top=9.0)), "small sheet margins, or none: nothing to say")
s3 = dict(s, **HIS)
it = found(s3).get("text_block")
check(it is not None and {c.key: c.after for c in it.changes if c.key in STD} == STD, "margins of 3.4 and 1.87 in: found, and the standard ones are the fix")
check("text_block" not in found(dict(D, page_size=LETTER)) and
      not fm.narrow_text(dict(D, margin_inner=1.5, margin_outer=1.5, margin_top=1.5, margin_bottom=1.5), (8.5, 11)),
      "the standard page, and wide margins that somebody may well want: nothing to say")
small = [(n, wh) for n, wh in bf_core.PAGE_SIZES.items() if wh]
bad = [n for n, wh in small if fm.narrow_text(D, wh) and wh[0] >= 5.5]
check(not bad, f"the standard margins are never called too wide on the ready-made page sizes {bad}")
for name, start in (("the sheets shrink the pages", s), ("and the margins blown up already", s3)):
    now, rounds = dict(start), 0
    while rounds < 4:
        ch = [c for i in fm.check(fm.Context(now, book)) if i.fixable() and i.level in ("must", "should") for c in i.changes
              if c.kind == "setting"]
        ch = [c for c in ch if now.get(c.key) != c.after]
        if not ch:
            break
        for c in ch:
            now[c.key] = c.after
        rounds += 1
    check(share(now) >= fm.RULES["text_least"] and now["imp_top"] == 0 and abs(now["margin_inner"] - now["margin_outer"]) < 0.8,
          f"every fix made, {name}: a usual page ({share(now):.0%} of it for the text, {now['margin_inner']} / {now['margin_outer']} in)")
# a book printed two pages to a sheet (65 %): the margins are still made right for paper, as before
two = dict(D, page_size=LETTER, fmt_impose=True, imp_layout="Folio - 2 pages per side", margin_inner=0.5)
it = found(two).get("gutter")
check(it is not None and any(c.key == "margin_inner" and c.after <= 1.6 for c in it.changes), "two pages to a sheet: a margin that prints too small still gets its fix")

# ---------------------------------------------------------------- in the window
import tkinter as tk  # noqa: E402
from tkinter import messagebox  # noqa: E402

asked, answer = [], [True]
for k in ("showinfo", "showwarning", "showerror"):
    setattr(messagebox, k, lambda *a, **kw: "ok")
messagebox.askyesno = lambda t="", m="", **kw: (asked.append((t, m)), answer[0])[1]
import BookForge as BF  # noqa: E402
import bf_ui_exp as X  # noqa: E402

SET = os.path.join(BF.app_dir(), "settings.json")
src = os.path.join(HOME, "book.txt")
with open(src, "w", encoding="utf-8") as fh:
    fh.write("\n\n".join(f"Chapter {n}\n\n" + "\n\n".join("The lamp was lit every evening. " * 12 for _ in range(12)) for n in (1, 2)))
errs = []


def start(settings=None):
    if os.path.exists(SET):
        os.remove(SET)
    if settings:
        with open(SET, "w", encoding="utf-8") as fh:
            json.dump(settings, fh)
    app = BF.App()
    app.report_callback_exception = lambda *a: errs.append(a[1])
    app.geometry("1400x900+0+0")
    asked.clear()
    return app


def pump(app, s=0.3, cond=None, limit=60):
    e = time.time() + (s if cond is None else limit)
    while time.time() < e:
        app.update()
        if cond is not None and cond():
            return True
        time.sleep(0.01)
    return cond is None


def read(app):
    app.var("source_mode").set("file")
    app.var("source_path").set(src)
    app.scan(force=True)
    pump(app, cond=lambda: app.book is not None and not app.busy)
    pump(app)


def mine():
    return [t for t, _m in asked if t == "Your page settings"]


try:
    app = start()
except tk.TclError:
    print("SKIP  the window: no display")
    print(f"\n{len(fails)} failure(s)")
    sys.exit(1 if fails else 0)
read(app)
for layout in ("legacy", "experimental"):
    X.set_layout(app, layout)
    pump(app)
    s = app.collect()
    check({k: s[k] for k in STD} == STD and not mine(), f"a fresh BookForge, {layout}: the standard margins, the same on both sides")
    out = os.path.join(HOME, "a.pdf")
    import bf_pdf
    places = []
    bf_pdf.build_pdf(app.book, dict(s, _places=places), out, log=lambda *a: None)
    x = [(q[1] / 72, 8.5 - (q[1] + q[3]) / 72) for q in places if q[5][0] == "text" and q[3] > 300]
    check(len(x) > 10 and all(abs(a - 1) < 0.02 and abs(b - 1) < 0.02 for a, b in x), f"{layout}: the text is in the middle of every page")

# the wheel
changed, tried = {}, 0
for layout in ("experimental", "legacy"):
    X.set_layout(app, layout)
    pump(app)
    for n in range(len(BF.th.TABS)):
        app.shelf.select(n)
        pump(app, 0.4)

        def walk(w):
            for c in w.winfo_children():
                yield c
                yield from walk(c)
        before = {k: app._raw(k) for k in app.vars}
        for w in [w for w in walk(app) if w.winfo_class() in ("TSpinbox", "TCombobox") and w.winfo_ismapped()]:
            tried += 1
            for seq, kw in (("<MouseWheel>", {"delta": -120}), ("<MouseWheel>", {"delta": 240}), ("<Button-4>", {}), ("<Button-5>", {})):
                try:
                    w.event_generate(seq, x=4, y=4, **kw)
                    app.update()
                except tk.TclError:
                    pass
        for k in app.vars:
            if app._raw(k) != before[k]:
                changed.setdefault(layout, set()).add(k)
check(tried > 60 and not changed, f"the wheel over {tried} number boxes and dropdowns changes nothing {changed}")
app.shelf.select([k for k, _l, _c in BF.th.TABS].index("lay"))
page = app.pages[app.cur_page]


def boxes():
    return [w for w in walk(page.inner) if w.winfo_class() in ("TSpinbox", "TCombobox") and w.winfo_ismapped()]


pump(app, cond=boxes)                       # (a busy computer needs longer than half a second to show the page)
pump(app, 0.5)
box = boxes()[0]
page.canvas.yview_moveto(0)
app.update()
box.event_generate("<MouseWheel>", delta=-120, x=4, y=4)
if sys.platform.startswith("linux"):
    box.event_generate("<Button-5>", x=4, y=4)
pump(app)
check(page.canvas.yview()[0] > 0, "over a number box or a dropdown the wheel scrolls the page")
app.destroy()

# what BookForge remembers from the last book
for yes in (True, False):
    answer[0] = yes
    app = start(dict(D, page_size=LETTER, **HIS))
    read(app)
    s = app.collect()
    if yes:
        check(len(mine()) == 1 and "3.4" in asked[-1][1] and "27 %" in asked[-1][1], "margins like his, remembered: asked for the new book, with the numbers")
        check({k: s[k] for k in STD} == STD and s["body_size"] == 13.0 and s["imp_top"] == 0, "Yes: the standard margins and text, and the sheets don't shrink the pages")
        check(not (set(STD) & app.forge_yours), "they don't count as set by you")
    else:
        check(len(mine()) == 1 and s["margin_inner"] == 3.4 and s["body_size"] == 9.0 and s["imp_top"] == 400, "No: everything stays")
        read(app)
        check(len(mine()) == 1, "and it isn't asked again")
    app.destroy()
answer[0] = True
app = start(dict(D, page_size=LETTER, **HIS))
app.var("margin_inner").set("3.2")
read(app)
check(not mine() and float(app.collect()["margin_inner"]) == 3.2, "a margin you set before the book was read: not asked")
app.destroy()
app = start(dict(D, page_size=LETTER, margin_inner=1.4, margin_outer=1.2))
read(app)
check(not mine() and app.collect()["margin_inner"] == 1.4, "remembered margins that are only a bit wider: used as before, not asked")
app.destroy()
check(not errs, f"no error in the window {errs[:3]}")
print(f"\n{len(fails)} failure(s)")
for f in fails:
    print("  -", f)
sys.exit(1 if fails else 0)
