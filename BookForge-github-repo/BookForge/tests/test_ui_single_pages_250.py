"""The page designer's Single pages tab (2.5.0, GitHub issue #11; run: python tests/test_ui_single_pages_250.py - needs
a display, skips without one).

Checked: before a preview the tab asks for one; after it, it shows the book's real pages (the page from the last
preview without its design, the design drawn over it as items to change), ‹ › and a page box, the strip of pages
(a click goes to a page); a change on a page (hide the number, add a text) is kept for that page only and printed
there; Nothing on this page and Reset this page; Copy this page's changes to the facing page; "Every page of its
kind" changes the design itself and "The pages of this chapter" makes a chapter-wide change; the changed pages list
with what the last preview did (on its page, moved, other side with Apply mirrored / as it is, lost with Attach to
page); Show only; Undo; Page designs' line and Go through the pages...; the Preview window's Edit this page...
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
TMP = tempfile.mkdtemp(prefix="bf_uisingle260_")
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

import pdfplumber               # noqa: E402

import BookForge as BF          # noqa: E402
import bf_design as bd          # noqa: E402
import bf_ui_design             # noqa: E402

SINGLE = bf_ui_design.SINGLE


def pump(app, t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.01)


def wait_preview(app, old=None, limit=150):
    end = time.time() + limit
    while time.time() < end and (app.busy or (app.__dict__.get("exact") or {}).get("pdf") in (None, old)):
        app.update()
        time.sleep(0.05)
    pump(app, 0.8)


def texts(w, out):
    for ch in w.winfo_children():
        try:
            t = ch.cget("text")
            if t:
                out.append(str(t))
        except Exception:
            pass
        texts(ch, out)
    return out


def foot_words(pdf_path, page):
    with pdfplumber.open(pdf_path) as pdf:
        pg = pdf.pages[page - 1]
        return [w["text"] for w in pg.extract_words() if w["top"] > pg.height * 0.9]


def all_words(pdf_path, page):
    with pdfplumber.open(pdf_path) as pdf:
        return [w["text"] for w in pdf.pages[page - 1].extract_words()]


app = BF.App()
app.geometry("1500x950+0+0")
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-900:])
pump(app, 0.8)
src = os.path.join(TMP, "book.txt")
words = "the keeper climbed the stair while the sea rose and the lamp burned".split()
with open(src, "w", encoding="utf-8") as f:
    k = 0
    for n in range(1, 6):
        f.write(f"Chapter {n}\n\n")
        for p in range(9):
            f.write(" ".join(f"{words[(k + i) % len(words)]}{k + i if (k + i) % 9 == 0 else ''}"
                             for i in range(60 + 13 * p)) + ".\n\n")
            k += 60 + 13 * p
app.var("source_path").set(src)
app.book = None
app.scan(force=True)
end = time.time() + 60
while time.time() < end and (app.book is None or app.busy):
    app.update()
    time.sleep(0.05)
app.show_tab(4)
pump(app, 0.8)
check("change any one of them" in app.single_line.cget("text"), "Page designs: the Single pages line and its button")

# the odd and even pages designed (as they look now), then a preview
dw = app.design_page("pages", "odd") or app.design_win
pump(app, 1.0)
dw.done()
pump(app, 0.5)
check(bd.page_designs(app.book) is not None, "the odd and even pages designed (Start from my current settings)")
app.design_page("pages", SINGLE)
pump(app, 1.0)
dw = app.design_win
check(dw.tab == SINGLE and any("Preview the book first" in t for t in texts(dw.props.inner, [])),
      "Single pages before a preview: it asks for one (Preview book)")
dw.cancel()
pump(app, 0.3)
app.preview_book()
wait_preview(app)
ex = app.exact
n = ex["pages"]
check(ex.get("anchors") and len(ex["anchors"]) == n and ex.get("page_info"), f"the preview knows every page's anchor "
                                                                             f"({len(ex['anchors'])} of {n})")

# ---------------------------------------------------------------- the tab on a page
app.design_page("pages", SINGLE, page=7)
pump(app, 1.5)
dw = app.design_win
check(dw.tab == SINGLE and dw.sp_page == 7 and dw.photo is not None and dw.sp_base is not None,
      "Edit a page: the Single pages tab on page 7, drawn from the last preview")
nums = [it for it in dw.design["items"] if it.get("kind") == "number"]
check(len(nums) == 1 and dw.sp_of.cget("text") == f"of {n}", f"its design's number over the page; Page 7 of {n}")
bare = bd.bare_page(ex["pdf"], 7)
import io                       # noqa: E402
with pdfplumber.open(io.BytesIO(bare)) as pdf:
    bw = [w["text"] for w in pdf.pages[0].extract_words()]
full = all_words(ex["pdf"], 7)
check(len(bw) == len(full) - len(foot_words(ex["pdf"], 7)) and "7" not in bw[-3:],
      "the page under the design is the page as printed without its design (its number left out)")
dw.sp_two.set(True)
dw._sp_relayout()
pump(app, 0.8)
check(dw.photo is not None and dw.photo.width() > 2 * dw.pw_px and dw.ox > dw._img_x,
      "Two facing pages: page 6 beside page 7 (page 7, a right-hand page, on the right)")
dw.sp_two.set(False)
dw._sp_relayout()
pump(app, 0.5)
check(dw.photo.width() == dw.pw_px, "... one page again")
dw.sp_hide_number()
pump(app, 0.4)
check(not [it for it in dw.design["items"] if it.get("kind") == "number"], "Hide the number on this page")
dw.sp_step(1)
pump(app, 0.6)
c7 = [c for c in dw.changes if c["was"]["page"] == 7]
check(dw.sp_page == 8 and len(c7) == 1 and any(v.get("hidden") for v in c7[0]["items"].values())
      and c7[0]["anchor"]["side"] == "odd", "› : page 8; page 7's change kept for that page (its number hidden)")
dw.add_text()
pump(app, 0.4)
dw.item().update(text="PAGE EIGHT ONLY", y=0.01, h=0.04, size=9.0)
dw.sp_go(10)
pump(app, 0.6)
c8 = [c for c in dw.changes if c["was"]["page"] == 8]
check(len(c8) == 1 and c8[0]["added"] and c8[0]["added"][0]["text"] == "PAGE EIGHT ONLY", "a text added on page 8")
cv = dw.sp_strip
marks = [i for i in cv.find_all() if cv.type(i) == "text" and cv.itemcget(i, "text") == "✎"]
check(len(marks) == 2, f"the strip marks the two changed pages ({len(marks)})")
shown = texts(dw.props.inner, [])
check(sum("new (preview the book to check it)" in t for t in shown) == 2, "the changed pages list: both new")
# Copy to the facing page (10 -> 11), Nothing on a page, Reset
dw.add_text()
dw.item().update(text="TEN AND ELEVEN", y=0.01, h=0.04, size=9.0)
dw.sp_copy_facing()
pump(app, 0.4)
c11 = [c for c in dw.changes if c["was"]["page"] == 11]
check(len(c11) == 1 and c11[0]["added"] and c11[0]["added"][0]["text"] == "TEN AND ELEVEN"
      and c11[0]["anchor"]["side"] == "odd", "Copy this page's changes to the facing page (11, mirrored)")
dw.sp_go(12)
dw.sp_set_nothing(True)
pump(app, 0.4)
c12 = [c for c in dw.changes if c["was"]["page"] == 12]
check(len(c12) == 1 and c12[0]["nothing"] and not dw.design["items"], "Nothing on this page (12)")
dw.sp_set_nothing(False)
check(not [c for c in dw.changes if c["was"]["page"] == 12], "... untick it: the page is as its design again")
dw.undo()
check([c for c in dw.changes if c["was"]["page"] == 12], "Undo brings the change back")
dw.redo()
dw.sp_go(14)
dw.add_text()
dw.sp_reset()
check(not [c for c in dw.changes if c["was"]["page"] == 14] and not [it for it in dw.design["items"]
                                                                   if it.get("kind") == "text" and it.get("text") ==
                                                                   "Your text"],
      "Reset this page: back to its design")
dw.done()
pump(app, 0.5)
got = bd.changes_of(app.book)
check(len(got) == 4, f"Done: the book keeps the page changes ({len(got)}: pages 7, 8, 10, 11)")
check("4 page change(s)" in app.single_line.cget("text"), f"Page designs' line ({app.single_line.cget('text')})")

# ---------------------------------------------------------------- printed, and after a reflow
old = app.exact["pdf"]
app.preview_book()
wait_preview(app, old)
ex = app.exact
st = ex["changes"]
check(all(v.get("state") == "on" for v in st.values()) and len(st) == 4, f"the preview: every change on its page "
                                                                         f"({sorted(v['state'] for v in st.values())})")
check(not [w for w in foot_words(ex["pdf"], 7) if w.isdigit()] and [w for w in foot_words(ex["pdf"], 9) if w.isdigit()],
      "printed: page 7 has no number, page 9 has its number")
check("PAGE EIGHT" in " ".join(all_words(ex["pdf"], 8)) and not any(
    "PAGE EIGHT" in " ".join(all_words(ex["pdf"], p)) for p in range(1, ex["pages"] + 1) if p != 8),
      "the text on page 8 only")
old = ex["pdf"]
app.var("blank_pages_start").set(1)
pump(app, 0.3)
app.preview_book()
wait_preview(app, old)
st = app.exact["changes"]
check(all(v.get("state") == "side" for v in st.values()), "one blank page before the book: every change's words now "
                                                           "start a page on the other side: not used")
check("need(s) a look" in app.single_line.cget("text"), "Page designs' line: they need a look")
pw = app.preview_win
if pw is not None and pw.alive():
    pw.go(8)
    pw.edit_page()
else:
    app.design_page("pages", SINGLE, page=9)
pump(app, 1.5)
dw = app.design_win
check(dw is not None and dw.tab == SINGLE and dw.sp_page == 9, "the Preview window's Edit this page... (page 9)")
shown = texts(dw.props.inner, [])
check(sum("on the other side" in t for t in shown) == 4 and "Apply mirrored" in shown and "Apply as it is" in shown,
      "the changed pages list: other side, with Apply mirrored / Apply as it is / Remove")
dw.sp_filter_var.set(BF.T("Pages whose change needs checking"))
dw._sp_filter_changed()
pump(app, 0.4)
pages = dw._sp_filtered()
check(pages == [8, 9, 11, 12] and dw.sp_page in pages, f"Show only: pages whose change needs checking ({pages})")
c = next(c for c in dw.changes if c["was"]["page"] == 8)
dw._sp_carry(c, 9, True)
check(c["anchor"]["side"] == "odd" and c["was"]["page"] == 9, "Apply mirrored: the change is for page 9 now")
for c in [c for c in dw.changes if c["was"]["page"] in (7, 10, 11)]:
    dw._sp_carry(c, st[c["id"]]["page"], False)
dw.done()
pump(app, 0.4)
old = app.exact["pdf"]
app.preview_book()
wait_preview(app, old)
st = app.exact["changes"]
check(all(v.get("state") == "on" for v in st.values()), f"previewed again: all used on their new pages "
                                                       f"({sorted(v['state'] for v in st.values())})")
check("PAGE EIGHT" in " ".join(all_words(app.exact["pdf"], 9)), "the text added on page 8 is on page 9 now (mirrored)")

# ---------------------------------------------------------------- every page of its kind; this chapter's pages
# (2.5.0: the pages from the book's own count - with the empty-page fix the book has fewer pages than when this was
# written, and pages 20 and 21 were past its end)
n_now = app.exact["pages"]
e2 = n_now if n_now % 2 == 0 else n_now - 1          # the last even page
e1 = e2 - 2                                          # an even page before it
other = e2 + 1 if e2 + 1 <= n_now else e2 - 1        # any other page (to leave e2)
app.design_page("pages", SINGLE, page=e1)
pump(app, 1.2)
dw = app.design_win
even_before = bd.clone(dw.sides["even"])
dw.sp_scope = "side"
num = next(it for it in dw.design["items"] if it.get("kind") == "number")
num["size"] = 15.0
dw.sp_go(e2)
pump(app, 0.5)
en = next(it for it in dw.sides["even"]["items"] if it.get("kind") == "number")
check(dw.sp_page == e2 and en["size"] == 15.0 and dw.sides["even"] != even_before and
      not [c for c in dw.changes if c["was"]["page"] == e1],
      f"Every even page: the change goes into the even page design (not a page change; pages {e1}, {e2})")
dw.sp_scope = "chapter"
dw.add_text()
dw.item().update(text="CHAPTER WIDE", y=0.01, h=0.04, size=9.0)       # (in the top margin, clear of the text)
dw.sp_go(other)
cw = [c for c in dw.changes if c.get("scope") == "chapter"]
check(len(cw) == 1 and cw[0]["anchor"]["side"] == "even" and cw[0]["anchor"]["uid"],
      "The even pages of this chapter: one chapter-wide change")
shown = texts(dw.props.inner, [])
check(any("The even pages of" in t for t in shown), "listed with the chapter's name")
dw.done()
pump(app, 0.4)
old = app.exact["pdf"]
app.preview_book()
wait_preview(app, old)
st = app.exact["changes"]
cwst = st[cw[0]["id"]]
check(cwst["state"] == "chapter" and cwst["pages"] and all(p % 2 == 0 for p in cwst["pages"]) and
      all("CHAPTER" in " ".join(all_words(app.exact["pdf"], p)) for p in cwst["pages"]) and
      not any("CHAPTER" in " ".join(all_words(app.exact["pdf"], p)) for p in range(1, app.exact["pages"] + 1)
              if p not in cwst["pages"]),
      f"printed on the even pages of that chapter ({cwst['pages']}; on pages "
      f"{[p for p in range(1, app.exact['pages'] + 1) if 'CHAPTER' in ' '.join(all_words(app.exact['pdf'], p))]})")

# ---------------------------------------------------------------- flow fixes (Phase 7)
def body_lines(pdf_path, page):
    with pdfplumber.open(pdf_path) as pdf:
        pg = pdf.pages[page - 1]
        ws = [w for w in pg.extract_words() if w["top"] > 30 and not (w["top"] > pg.height - 40 and
                                                                     w["text"].isdigit())]
        return len({round(w["top"]) for w in ws})


ex = app.exact
before = {p: body_lines(ex["pdf"], p) for p in (4, 5)}
app.design_page("pages", SINGLE, page=4)
pump(app, 1.2)
dw = app.design_win
shown = texts(dw.props.inner, [])
check("One line long" in shown and "Start a new page before a paragraph..." in shown, "Single pages: the flow fixes")
dw.sp_lines(1)
dw.sp_go(5)
dw.sp_lines(1, spread=True)
c4 = next((c for c in dw.changes if c["was"]["page"] == 4), None)
check(c4 is not None and c4.get("lines") == 1 and c4.get("spread_lines") == 1 and dw._sp_lines(5) == 1 and
      dw._sp_lines(4) == 2, "One line long on page 4, then its spread (4-5) one line long: kept on page 4")
pp6 = next(p for p in range(7, ex["pages"]) if (ex["anchors"].get(p) or {}).get("kind") == "words")
paras = dw._sp_paragraphs(pp6)
check(paras and all(ch.uid for ch, _i, _w, _on in paras), f"the paragraphs that start on page {pp6} ({len(paras)})")
ch, i, words, on = paras[-1]
check(app.set_page_before(ch, i, True) and ch.blocks[i].page_before, f"a new page before \u201c{words[:30]}\u2026\u201d")
dw.done()
pump(app, 0.4)
old = app.exact["pdf"]
app.preview_book()
wait_preview(app, old)
ex = app.exact
after = {p: body_lines(ex["pdf"], p) for p in (4, 5)}
check(ex["flow"].get("lines") == {4: 2, 5: 1} and ex["changes"][c4["id"]]["state"] == "on",
      f"printed: page 4's text area two lines longer, page 5's one ({ex['flow'].get('lines')}; lines of text "
      f"{before} -> {after}: the paragraphs' widow and orphan rules decide how many are used)")
starts = [p for p in range(pp6, pp6 + 3) if bd.norm_text(" ".join(all_words(ex["pdf"], p)))[:300].find(
    bd.norm_text(words)[:20]) in range(0, 40)]
check(starts, f"the paragraph starts a page ({starts})")
# the Book Editor: its paragraph shows it, and the button turns it off
ed = app.__dict__.get("editor")
if ed is None:
    app.show_tab(2)
    pump(app, 1.0)
    ed = app.__dict__.get("editor")
if ed is not None:
    idx = next(n for n, c in enumerate(ed.chapters()) if c is ch)
    ed.select(idx)
    pump(app, 0.4)
    lines = [ln for ln in range(1, int(ed.txt.index("end").split(".")[0])) if "pb|1" in ed.txt.tag_names(f"{ln}.0")]
    check(len(lines) == 1, "the Book Editor shows the paragraph that starts a new page")
    ed.txt.mark_set("insert", f"{lines[0]}.2")
    ed.toggle_page_before()
    ed.commit()
    check(not ch.blocks[i].page_before, "... and New page before turns it off")
    ed.txt.mark_set("insert", f"{lines[0]}.2")
    ed.toggle_page_before()
    ed.commit()
    check(ch.blocks[i].page_before, "... and on again")
else:
    check(False, "the Book Editor")

# ---------------------------------------------------------------- Save design... / Use a saved design... (Phase 8)
app.design_page("pages", "odd")
pump(app, 1.0)
dw = app.design_win
from PIL import Image                                                  # noqa: E402
pic = os.path.join(TMP, "orn.png")
Image.new("RGB", (40, 20), (200, 40, 40)).save(pic)
import bf_pictures                                                     # noqa: E402
data, name = bf_pictures.read_picture(pic)
dw.add(bd.new_item("picture", data=data, name=name, x=0.4, y=0.02, w=0.2, h=0.05))
saved = os.path.join(TMP, "my look.bfdesign")
check(dw.save_design_file(saved) and os.path.getsize(saved) > 200, "Save design...: a .bfdesign file")
designs, margins = bd.read_design_file(open(saved, "rb").read())
check(set(designs) == {"page_odd", "page_even", "chapter"} and margins and
      any(it.get("kind") == "picture" and it.get("data") == data for it in designs["page_odd"]["items"]),
      "the file holds the three designs (the picture inside) and the margins")
odd_before = bd.clone(dw.sides["odd"])
dw.sides["odd"]["items"] = []
check(dw.use_design_file(saved, margins=False) and dw.sides["odd"]["items"] == odd_before["items"],
      "Use a saved design...: the designs are back in the window")
dw.undo()
check(dw.sides["odd"]["items"] == [], "Undo takes it back")
dw.close()
try:
    bd.read_design_file(b"not a design")
    check(False, "a file that isn't a design is refused")
except ValueError:
    check(True, "a file that isn't a design is refused")
check(not errors, f"no errors in the windows ({errors[:1]})")
app.destroy()
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
