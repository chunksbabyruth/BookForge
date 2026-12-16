"""The page designs in the window (2.5.0, GitHub issue #11; run: python tests/test_ui_page_designs_250.py - needs a
display, skips without one).

Checked: Page Design's "Page designs" section (Automatic / Designed, the designer's button, the line about the
choice, the two small pictures); choosing Designed opens the page designer, which starts from the current settings
(the number where Position puts it) on its Odd pages tab, over a page of the book's own text; the tabs keep their own
designs; the page number item (one per tab), its panel, "Shows on" and Layer; the fields; the text area's edges are
the margins (mirrored on even pages), with undo; Copy the odd page (mirrored); Start from my current settings; Done
gives the book both designs and the changed margins, Cancel nothing; the number settings the designs replace are
greyed (and usable again with Automatic); the side preview sketches the design; the print PDF has the design.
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
TMP = tempfile.mkdtemp(prefix="bf_uipdes260_")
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

from tkinter import messagebox  # noqa: E402

import BookForge as BF          # noqa: E402
import bf_design as bd          # noqa: E402
import bf_folio                 # noqa: E402


def pump(app, t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.01)


class Ev:
    def __init__(self, x, y):
        self.x, self.y = int(x), int(y)


ASKED = []
messagebox.askyesno = lambda *a, **k: (ASKED.append(a), True)[1]
messagebox.showinfo = lambda *a, **k: ASKED.append(a)

app = BF.App()
app._no_save = True
app.geometry("1500x950+0+0")
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-900:])
pump(app, 0.8)
src = os.path.join(TMP, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    for n in range(1, 6):
        f.write(f"Chapter {n}: The Lamp {n}\n\n" + ("The keeper climbed the stair while the sea rose. " * 70) +
                "\n\n" + ("Below him the harbour lights went out one by one. " * 60) + "\n\n")
app.var("source_path").set(src)
app.book = None
app.scan(force=True)
end = time.time() + 60
while time.time() < end and (app.book is None or app.busy):
    app.update()
    time.sleep(0.05)
app.show_tab(4)                 # Page Design
pump(app, 1.0)

# ---------------------------------------------------------------- the section
print("== Page Design → Page designs ==")
check(BF.App.LAY_SECTIONS[0][0] == "designs" and "designs" in app.lay_cards and "designs" in app.lay_nav,
      "Page Design starts with the Page designs section (and its button in the row of sections)")
check(app.lay_cards["designs"].opened, "it is open (in Guided mode too: not an advanced card)")
check(app.pdes_var.get() == "auto" and "Automatic" in app.pdes_note.cget("text"),
      "a new book: Automatic, and the line says what Automatic and Designed do")
check(all(str(w.cget("state")) != "disabled" for w in app.pn_designed_widgets if isinstance(w, BF.ttk.Combobox))
      and not app.pn_designed_note.winfo_ismapped(), "Automatic: the number settings are usable, no note")
check(set(app.pdes_thumbs) == {"chapter", "odd", "even"} and set(app.pdes_vars) == {"chapter", "pages"},
      "two choices (chapter title pages, odd and even pages) and three small pictures")

# ---------------------------------------------------------------- the designer
print("== the page designer ==")
app.pdes_var.set("designed")
app._page_design_chosen()
pump(app, 1.5)
dw = app.design_win
check(dw is not None and dw.alive() and dw.key == "pages" and dw.tab == "odd",
      "choosing Designed opens the page designer on its Odd pages tab")
check(app.pdes_var.get() == "auto" and bd.page_designs(app.book) is None,
      "nothing changes in the book until Done (still Automatic)")
kinds = [it["kind"] for it in dw.design["items"]]
s = app.collect()
num = next(it for it in dw.design["items"] if it["kind"] == "number")
check(kinds == ["number"] and num["align"] == "center" and num["rule"] == 80.0 and num["italic"],
      f"it starts from the current settings: the number (Bottom center, Rule above: italic with its line) {kinds}")
x, y, w, h = bd.box(num, dw.W, dw.H)
check(abs((y + h / 2) - (s["margin_bottom"] * 72 * 0.5 + max(9, s["body_size"] * 0.8) * 0.35)) < 0.5,
      "the number's point is where the automatic number prints")
c = dw.ctx()
check(c["number"][0] == "13" and c["fields"]["page"] == "13" and "Lamp" in c["fields"]["chapter"]
      and c["sample"]["paras"] and "keeper" in c["sample"]["paras"][0],
      "the page shown is page 13 of the book, its chapter's title and the book's own text")
check(len(dw.sides) == 3 and dw.sides["even"]["items"][0]["kind"] == "number"
      and dw.sides["even"]["items"][0]["id"] != num["id"], "the even pages have a design of their own")
check(len(dw.tab_tags) == 4 and dw.tab_tags["odd"].teal and not dw.tab_tags["even"].teal and "single" in dw.tab_tags,
      "four tabs (Chapter title page, Odd pages, Even pages, and Phase 6's Single pages), Odd pages chosen")
check(dw.sides["odd"]["use"] and not dw.sides["chapter"]["use"],
      "opened for the odd and even pages: they are chosen, the chapter page isn't")

# the number's panel
dw.select(num["id"])
pump(app, 0.4)


def labels(w, out):
    for ch in w.winfo_children():
        try:
            t = ch.cget("text")
            if t:
                out.append(str(t))
        except Exception:
            pass
        labels(ch, out)
    return out


shown = labels(dw.props.inner, [])
want = ["Page number", "Words before it", "Words after it", "Line above it (pt long, 0 = none)",
        "When the number is inside the text area", "Shows on these pages too", "Chapter opening pages"]
check(all(BF.T(x) in shown for x in want), f"the number's panel: font, words before / after, the line, how the text "
                                            f"meets it, Shows on ({[x for x in want if BF.T(x) not in shown]})")
check(BF.T("The number is in the margin: the text isn't near it.") in shown,
      "a number in the margin: the panel says the text isn't near it")
check(BF.T("Layer") not in shown, "a number has no Layer (its text choice decides: behind = through, behind)")
dw.add_number()
check(sum(1 for it in dw.design["items"] if it["kind"] == "number") == 1, "Add page number: one per page (the "
                                                                          "page's own is chosen instead)")
# a text box: the page's fields and Layer
dw.add_text()
pump(app, 0.4)
tb = dw.item()
shown = labels(dw.props.inner, [])
check(tb["kind"] == "text" and all("{" + f + "}" in shown for f in ("title", "chapter", "part", "page"))
      and BF.T("Layer") in shown, "a text box: {chapter} {part} {page} besides the Book Details fields, and Layer")
dw.text_box.delete("1.0", "end")
dw.text_box.insert("1.0", "{chapter} · {page}")
dw.text_box.event_generate("<<Modified>>")
pump(app, 0.3)
check(tb["text"] == "{chapter} · {page}", "typing in the box changes its words")
dw._set(tb, "on", dict(bd.shows_on(tb), openers=False))
dw._set(tb, "layer", "behind")
check(bd.shows_on(tb)["openers"] is False and bd.layer_of(tb) == "behind", "Shows on and Layer change the item")

# tabs and the text area
print("== tabs and the text area ==")
odd_n = len(dw.design["items"])
dw.set_tab("even")
pump(app, 0.5)
check(dw.tab == "even" and dw.design is dw.sides["even"] and len(dw.design["items"]) == 1 and dw.tab_tags["even"].teal,
      "the Even pages tab shows the even design")
left, top, right, bottom = dw.text_area()
mi, mo = s["margin_inner"] * 72, s["margin_outer"] * 72
check(abs(left - mo) < 0.01 and abs(dw.W - right - mi) < 0.01, "on even pages the text area's inside margin is on the "
                                                                "right (the spine side)")
hx, hy = dw.area_handles()["right"]
dw._press(Ev(hx, hy))
dw._motion(Ev(hx - 30, hy))
dw._release(Ev(hx - 30, hy))
pump(app, 0.4)
check(dw.margins[0] > mi + 10 and abs(dw.margins[1] - mo) < 0.01,
      "dragging the even page's right edge changes the inside margin")
dw.set_tab("odd")
pump(app, 0.4)
check(abs(dw.text_area()[0] - dw.margins[0]) < 0.01, "... which is on the left of the odd pages (the same margins)")
dw.undo()
check(abs(dw.margins[0] - mi) < 0.01 and dw.tab == "even", "Undo puts the margin back (and shows the tab it was on)")
dw.redo()
check(dw.margins[0] > mi + 10, "Redo")
dw.set_tab("even")
dw.copy_odd(True)
pump(app, 0.4)
ev = dw.sides["even"]["items"]
check(len(ev) == odd_n and all(e.get("twin") for e in ev) and
      any(e["kind"] == "text" and e["layer"] == "behind" for e in ev), "Copy the odd page (mirrored): its items, "
                                                                      "each with its twin")
dw.start_auto()
check([it["kind"] for it in dw.sides["even"]["items"]] == ["number"], "Start from my current settings: the even "
                                                                      "page's automatic number again")
dw.undo()
check(len(dw.sides["even"]["items"]) == odd_n, "Undo brings the copied page back")

# Cancel, then Done
print("== Cancel and Done ==")
dw.cancel()
pump(app, 0.5)
check(app.design_win is None and bd.page_designs(app.book) is None and abs(app.var("margin_inner").get() - s[
    "margin_inner"]) < 1e-9, "Cancel: the book and its margins as they were")
app.design_page("pages", "even")
pump(app, 1.2)
dw = app.design_win
check(dw.tab == "even", "the designer opens on the tab asked for (a click on the even pages' picture)")
n = next(it for it in dw.sides["odd"]["items"] if it["kind"] == "number")
dw.set_tab("odd")
dw.select(n["id"])
dw._set(n, "before", "Page ")
dw._set(n, "rule", 0.0)
dw.add(bd.new_item("text", text="{chapter} · {page}", size=9.0, x=0.2, y=0.03, w=0.6, h=0.04))
hx, hy = dw.area_handles()["top"]
dw.select(None)
dw._press(Ev(hx, hy))
dw._motion(Ev(hx, hy + 20))
dw._release(Ev(hx, hy + 20))
pump(app, 0.3)
new_top = dw.margins[2]
dw.done()
pump(app, 1.0)
pd = bd.page_designs(app.book)
check(app.design_win is None and pd is not None and pd[0]["items"][0]["before"] == "Page ",
      "Done: the book's odd and even pages are designed")
check(bd.chapter_design(app.book) is None and "chapter" not in app.book.designs or
      not app.book.designs["chapter"].get("items"),
      "... and the chapter page, never opened or chosen, is left out (nothing designed there)")
check(abs(app.var("margin_top").get() - round(new_top / 72, 3)) < 1e-6 and app.var("margin_top").get() > s["margin_top"],
      "... and the top margin is the text area's new edge (Margins & spacing)")
pump(app, 0.5)
check(app.pdes_var.get() == "designed" and "Designed" in app.pdes_note.cget("text"),
      "Page designs says Designed")
combos = [w for w in app.pn_designed_widgets if isinstance(w, BF.ttk.Combobox)]
checks = [w for w in app.pn_designed_widgets if isinstance(w, BF.ttk.Checkbutton)]
check(len(combos) == 2 and all(str(w.cget("state")) == "disabled" for w in combos) and len(checks) == 4
      and all(w.instate(["disabled"]) for w in checks),
      "Position, Style, the three hide ticks and Running headers are greyed")
app.lay_cards["numbers"].set_open(True) if hasattr(app.lay_cards["numbers"], "set_open") else None
pump(app, 0.4)
check(app.pn_designed_note.winfo_manager() == "grid", "... and the card says they are set in the page designer")
cv = app.pdes_thumbs["odd"]
check(any(cv.type(i) == "image" for i in cv.find_all()), "the odd pages' picture shows the design")
app.lay_preview.show("body")
pump(app, 0.8)
words = [app.lay_preview.canvas.itemcget(i, "text") for i in app.lay_preview.canvas.find_all()
         if app.lay_preview.canvas.type(i) == "text"]
check(any(w_.startswith("Page ") for w_ in words), f"the side preview's text page sketches the design ('Page 3')")

# Automatic again
app.pdes_var.set("auto")
app._page_design_chosen()
pump(app, 0.6)
check(bd.page_designs(app.book) is None and app.book.designs["page_odd"]["items"] and
      "kept" in app.pdes_note.cget("text"), "Automatic again: the designs are kept for later")
check(all(str(w.cget("state")) == "readonly" for w in combos) and all(not w.instate(["disabled"]) for w in checks),
      "... and the number settings are usable again")
app.pdes_var.set("designed")
app._page_design_chosen()
pump(app, 0.4)
check(bd.page_designs(app.book) is not None and app.design_win is None,
      "Designed with designs kept: used at once (the designer isn't opened)")

# ---------------------------------------------------------------- chapter title pages
print("== chapter title pages ==")
app.var("ornament").set(True)
pump(app, 0.3)
app.pdes_vars["chapter"].set("designed")
app._page_design_chosen("chapter")
pump(app, 1.5)
dw = app.design_win
kinds = [it["kind"] for it in dw.design["items"]]
check(dw is not None and dw.tab == "chapter" and dw.sides["chapter"]["use"] and kinds == ["text", "line", "number"],
      f"choosing Designed for chapter title pages opens the designer on its tab, from the current settings: the "
      f"title, the ornament, the number ({kinds})")
texts = [it["text"] for it in dw.design["items"] if it["kind"] == "text"]
check(texts == ["{chapter_title}"] and dw.design["items"][1].get("diamond"),
      "the heading box holds {chapter_title} (these titles have their number in them); the ornament has its diamond")
c = dw.ctx()
check(c["fields"]["chapter_title"] == "Chapter 1: The Lamp 1" and c["fields"]["chapter_label"] == "",
      "the page shows the first chapter's words")
check(list(dw.area_handles()) == ["top"] and dw.area_edge(*dw.area_handles()["top"]) == "top",
      "on the chapter page only the text's top moves (Text starts here)")
t0 = dw.design["text_top"]
hx, hy = dw.area_handles()["top"]
dw._press(Ev(hx, hy))
dw._motion(Ev(hx, hy + 40))
dw._release(Ev(hx, hy + 40))
check(dw.design["text_top"] > t0 + 0.02 and dw.margins == dw.orig_margins, "dragging it moves where the chapter's text "
                                                                           "starts (the margins don't change)")
dw.add_text()
pump(app, 0.3)
shown = labels(dw.props.inner, [])
check("{chapter_title}" in shown and BF.T("Shows on these pages too") not in shown,
      "a text box on the chapter page: the chapter's fields; no Shows on (every item shows on chapter pages)")
dw.delete_item()
dw.select(None)
pump(app, 0.3)
shown = labels(dw.props.inner, [])
check(BF.T("Mirror it on even pages") in shown and BF.T("Text starts here (in, from the top of the page)") in shown,
      "the chapter page's panel: where its text starts, mirrored on even pages")
dw.done()
pump(app, 1.0)
check(bd.chapter_design(app.book) is not None and bd.page_designs(app.book) is not None,
      "Done: chapter title pages designed (the odd and even pages still are)")
sink = [w for f_ in app.ch_designed_widgets for w in [f_] + list(f_.winfo_children()) if isinstance(w, BF.ttk.Spinbox)]
check(app.pn_hide_openers_check.instate(["disabled"]) and app.ch_designed_note.winfo_manager() == "grid" and
      len(sink) == 1 and sink[0].instate(["disabled"]),
      "Hide number on chapter opening pages and Drop chapter start down are greyed; Chapter styling says why")
app.var("chapter_start").set("Continuous")
pump(app, 0.6)
check("Continuous" in app.pdes_notes["chapter"].cget("text"), "Continuous mode: the line says chapters have no "
                                                             "title page of their own there")
app.var("chapter_start").set("New page")
pump(app, 0.4)

# the book prints the design
print("== the printed book ==")
import pdfplumber               # noqa: E402
from bf_build import run_build  # noqa: E402
from bf_core import apply_info  # noqa: E402
st = app.collect()
st.update(out_dir=os.path.join(TMP, "out"), fmt_impose=False, fmt_cover=False, fmt_epub=False, fmt_docx=False,
          fmt_html=False, fmt_txt=False, open_when_done=False)
os.makedirs(st["out_dir"], exist_ok=True)
_f, made, _n = run_build(apply_info(app.book, st), st, lambda m: None)
pp = next(m for m in made if m.endswith("Print.pdf"))
with pdfplumber.open(pp) as pdf:
    tx = [pg.extract_text() or "" for pg in pdf.pages]
import re                       # noqa: E402
odd_plain = [(i + 1, t_) for i, t_ in enumerate(tx) if (i + 1) % 2 == 1 and re.match(r"Chapter \d: The Lamp \d · ", t_)]
check(odd_plain and all(t_.rstrip().endswith(f"Page {p}") and t_.startswith(f"Chapter ") and f"· {p}\n" in t_
                        for p, t_ in odd_plain) and any(t_.rstrip().endswith("\n4") for t_ in tx),
      f"the print PDF: the odd pages' 'Page n' and their {{chapter}} · {{page}} line ({len(odd_plain)} pages), the even "
      f"pages' own number")
openers = [(i + 1, t_) for i, t_ in enumerate(tx) if re.match(r"Chapter \d: The Lamp \d\n", t_)]
check(len(openers) == 5 and all(t_.rstrip().endswith(f"\n{p}") for p, t_ in openers),
      f"the 5 chapter pages: the chapter design's title and number, not the odd page's ({[p for p, _t in openers]})")
check(not errors, f"no errors in the window ({errors[:1]})")
app.destroy()
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
