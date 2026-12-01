"""UI redesign, Phase 4 (Book Details): the book information, dedication and extra front page give exactly the pages
BookForge 2.0.0 gave.

Each case is done through the window's own controls:
- typing in the boxes;
- choosing a placement;
- Edit with formatting... and the Book Editor's italic button;
- saving and opening a project.

Each case's printed book is then made (Print PDF) and compared with the record made by running the same cases in the
2.0.0 window (tests/fixtures_ui/info_expected_2.0.0.json). What is compared:
- every page's text, in order;
- the fonts on the front pages;
- the PDF's title and author;
- the settings;
- whether a page was formatted in the Book Editor.

The cases:
- the title and author filled in from the source;
- typed lines;
- blank lines (the source's own);
- very long lines;
- a dedication, plain and formatted;
- the extra front page after and before the contents, and with only a heading;
- no optional pages;
- reading the source again (typed lines kept, filled-in lines followed);
- a project saved and opened again.

The new screen's own checks run after the comparison.

Run:    python tests/test_ui_info.py                      (needs a display; skips without one)
Record: python tests/test_ui_info.py --app DIR --record OUT.json   (DIR: a BookForge 2.0.0 copy)"""
import hashlib
import json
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
ARGS = sys.argv[1:]
APP_DIR = ARGS[ARGS.index("--app") + 1] if "--app" in ARGS else ROOT
RECORD = ARGS[ARGS.index("--record") + 1] if "--record" in ARGS else None
sys.path.insert(0, APP_DIR)
TMP = tempfile.mkdtemp(prefix="bf_info_")
TMP_FORMS = sorted({TMP, os.path.realpath(TMP), os.path.abspath(TMP)}, key=len, reverse=True)


def at_tmp(t):
    """The test folder as <TMP>, and its paths with / on every system (the 2.0.0 records were made on Linux)."""
    for d in TMP_FORMS:
        t = t.replace(d, "<TMP>")
    return re.sub(r"<TMP>[^\n\"'|]*", lambda m: m.group(0).replace("\\", "/"), t)


os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
EXPECTED = os.path.join(HERE, "fixtures_ui", "info_expected_2.0.0.json")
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

from tkinter import filedialog, messagebox  # noqa: E402

import BookForge as BF      # noqa: E402
# (UI Phase 11: Generate asks before it replaces earlier files; these builds replace their own, as
#  before - tests/test_output_overwrite.py checks the question)
BF.App._ask_replace = lambda self, paths, folder: "replace"
import bf_matter            # noqa: E402
import bf_theme as th       # noqa: E402
from pypdf import PdfReader  # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "tools"))
import ui_golden            # noqa: E402
G = ui_golden.make_fixtures(os.path.join(TMP, "files"))

SAID = []
for _k in ("showinfo", "showwarning", "showerror"):
    setattr(messagebox, _k, (lambda k: lambda *a, **kw: SAID.append((k,) + tuple(str(x) for x in a[:2])))(_k))
messagebox.askyesno = lambda *a, **k: True
messagebox.askyesnocancel = lambda *a, **k: False
CHOSEN = [""]
filedialog.askopenfilename = lambda *a, **k: CHOSEN[0]
filedialog.asksaveasfilename = lambda *a, **k: CHOSEN[0]

app = BF.App()
app._no_save = True
app.geometry("1500x950+0+0")
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-600:])
INFO = th.tab_index("info")
KEYS = ("title", "subtitle", "author", "credit", "dedication", "note_title", "note_text", "note_place")


def pump(t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.02)


def idle(limit=300):
    pump(0.15)
    t0 = time.time()
    while app.busy and time.time() - t0 < limit:
        app.update()
        time.sleep(0.05)
    pump(0.4)


def widgets(w=None):
    w = w or app
    out = [w]
    for c in w.winfo_children():
        out += widgets(c)
    return out


def bound(cls, key, opt="textvariable"):
    name = str(app.var(key))
    return [w for w in widgets() if w.winfo_class() == cls and str(w.cget(opt)) == name]


def type_in(key, text):
    """Type into the field bound to this setting, as a person would (click, select all, type)."""
    e = bound("TEntry", key)[0]
    e.delete(0, "end")
    e.insert(0, text)


def type_box(key, text, focus=False):
    t = app.texts[key]
    if str(t.cget("state")) == "disabled":
        return False
    if focus:                   # (key events go to the box with the keyboard focus, as when a person types)
        t.focus_force()
        app.update()
    t.delete("1.0", "end")
    t.insert("1.0", text)
    t.event_generate("<KeyRelease>")
    return True


def place(value):
    cb = bound("TCombobox", "note_place")[0]
    cb.set(value)
    cb.event_generate("<<ComboboxSelected>>")


def to_info():
    app.shelf.select(INFO)
    pump(0.3)


def read_source(path):
    CHOSEN[0] = path
    app.browse_source()
    CHOSEN[0] = ""
    idle()


def build():
    out = tempfile.mkdtemp(dir=TMP, prefix="out_")
    app.var("out_dir").set(out)
    for k in ("fmt_impose", "fmt_cover", "fmt_epub", "fmt_docx", "fmt_html", "fmt_txt"):
        app.var(k).set(False)
    app.var("fmt_pdf").set(True)
    app.var("open_when_done").set(False)
    app.build()
    idle()
    pdfs = [os.path.join(d, f) for d, _s, fs in os.walk(out) for f in fs if f.endswith(" - Print.pdf")]
    return pdfs[0] if pdfs else None


def fonts(page):
    res = page.get("/Resources") or {}
    fs = res.get("/Font") or {}
    return sorted(re.sub(r"^[A-Z]{6}\+", "", str(fs[k].get_object().get("/BaseFont"))) for k in fs)


def pdfsig(path):
    if not path:
        return None
    rd = PdfReader(path)
    pages = [" ".join((p.extract_text() or "").split()) for p in rd.pages]
    flat = ["".join(t.split()) for t in pages]   # (no spaces: PDF readers differ in where they put them - pypdf 7.2)
    first = next((i for i, t in enumerate(pages) if "chapter 1" in t.lower() or "the lantern" in t.lower()[:40]),
                 len(pages))
    meta = rd.metadata or {}
    look = []
    for p in rd.pages[:6]:                  # (how each front page is drawn: fonts, sizes, places - not only words)
        c = p.get_contents()
        look.append(hashlib.md5(c.get_data() if c is not None else b"").hexdigest()[:12])
    return {"pages": len(pages), "hash": hashlib.md5("\n".join(flat).encode("utf-8")).hexdigest(),
            "front": [t[:160] for t in flat[:8]], "front_fonts": fonts(rd.pages[0]), "front_look": look,
            "meta": [str(meta.get("/Title", "")), str(meta.get("/Author", ""))], "first_chapter_page": first}


RESULTS = {}


def record(name, pdf=True):
    s = app.collect()
    book = app.book
    RESULTS[name] = {"settings": {k: s.get(k) for k in KEYS},
                     "edited": {k: bool(book is not None and bf_matter.is_edited(book, k))
                                for k in ("title", "dedication", "note")},
                     "box_state": {k: str(app.texts[k].cget("state")) for k in ("dedication", "note_text")},
                     "pdf": pdfsig(build()) if pdf else None,
                     "said": [[re.sub(r"out_[A-Za-z0-9_]+", "out_X", at_tmp(x)) for x in y]
                              for y in SAID]}
    SAID.clear()


def clear_fields():
    for k in ("title", "subtitle", "author", "credit", "note_title"):
        type_in(k, "")
    for k in ("dedication", "note_text"):
        type_box(k, "")
    place("After contents")


pump(0.8)
RESULTS["_defaults"] = {"settings": {k: app.collect().get(k) for k in KEYS}}

# ---------------------------------------------------------------- 1. the book information
print("== book information ==")
read_source(G["epub"])
to_info()
record("source_derived")                     # title and author filled in from the source, the rest blank
type_in("title", "Treasure Island")
type_in("subtitle", "A Tale of Pirates and Adventure")
type_in("author", "Robert Louis Stevenson")
type_in("credit", "Illustrations by N. C. Wyeth")
record("typed")
clear_fields()
record("blank_lines")                        # blank: the source's own title and author
type_in("title", "The Remarkable and Hitherto Untold History of the Lighthouse Keeper's Daughter and the Long "
                 "Winter of Eighteen Hundred and Eighty-Four, as Told by Herself")
type_in("subtitle", "Being a Faithful Account of the Storms, the Shipwrecks, the Letters, the Lamps and the Quiet "
                    "Courage of an Ordinary Household on a Very Ordinary Rock in the Middle of the Sea")
type_in("author", "Wilhelmina Augusta Ffoulkes-Montgomery-Throckmorton and Bartholomew Q. Featherstonehaugh III")
type_in("credit", "With Illustrations, Maps and Marginal Notes by the Members of the Northern Lights Historical "
                  "Society")
record("long_lines")
clear_fields()

# ---------------------------------------------------------------- 2. the dedication
print("== dedication ==")
type_box("dedication", "For those who find adventure between the pages.\n\nAnd for M., who kept the lamp lit.")
record("dedication_plain")
buttons = [w for w in widgets(app.pages[INFO]) if w.winfo_class() == "TButton" and
           str(w.cget("text")) == BF.T("Edit with formatting...")]
buttons[0].invoke()                          # the dedication's Edit with formatting...
pump(0.6)
ed = app.editor
opened = (app.cur_page == app.edit_tab(), getattr(ed, "sec", None))
ed.txt.tag_add("sel", "1.0", "end-1c")
ed.toggle("b")                               # bold, with the Book Editor's own button
pump(0.2)
to_info()                                    # leaving the Book Editor applies it
record("dedication_formatted")
RESULTS["dedication_formatted"]["opened"] = list(opened)

# ---------------------------------------------------------------- 3. the extra front page
print("== extra front page ==")
type_in("note_title", "About This Edition")
type_box("note_text", "This edition follows the first printing of 1883.\n\nSpelling has been modernised; the "
                      "maps are redrawn from the originals.")
place("After contents")
record("note_after_contents")
place("Before contents")
record("note_before_contents")
type_box("note_text", "")
record("note_heading_only")
type_in("note_title", "")
place("After contents")
record("note_empty")

# ---------------------------------------------------------------- 4. reading the source again, projects
print("== reading again and projects ==")
type_in("title", "My Own Title")
read_source(G["md"])                          # a typed title stays; the author was filled in, so it follows
to_info()
record("reread_typed_title_kept", pdf=False)
read_source(G["epub"])
to_info()
type_in("subtitle", "A Lighthouse Story")
type_in("credit", "Edited by A. Reader")
type_in("note_title", "A Note on the Text")
type_box("note_text", "Saved and opened again.")
place("Before contents")
proj = os.path.join(TMP, "details test.bookforge")
CHOSEN[0] = proj
app.save_project_dialog()
app.new_book()
idle()
app.open_project_dialog()
CHOSEN[0] = ""
idle()
to_info()
record("project_reopened")

check(not errors, f"no window errors {errors[:2]}")
if RECORD:
    json.dump(RESULTS, open(RECORD, "w", encoding="utf-8"), indent=1, ensure_ascii=False, sort_keys=True)
    print(f"recorded {len(RESULTS)} cases to {RECORD}")
    app.destroy()
    sys.exit(0)

# ---------------------------------------------------------------- 5. the same as 2.0.0
print("== compared with 2.0.0 ==")
want = json.load(open(EXPECTED, encoding="utf-8"))
check(set(want) == set(RESULTS), f"the same {len(want)} cases ({sorted(set(want) ^ set(RESULTS))[:4]})")
for name in sorted(want):
    got, exp = RESULTS.get(name, {}), want[name]
    diff = [k for k in exp if got.get(k) != exp[k]]
    p = exp.get("pdf") or {}
    check(not diff, f"{name}: the same as 2.0.0 ({p.get('pages', '-')} pages, front: "
                    f"{' | '.join(x[:24] for x in p.get('front', [])[:3])})" +
          ("" if not diff else " | DIFFERENT: " + "; ".join(f"{k}: {str(got.get(k))[:200]} != {str(exp[k])[:200]}"
                                                         for k in diff)))

# ---------------------------------------------------------------- 6. the new screen (UI Phase 4)
print("== the redesigned Book Details ==")
app.new_book()
idle()
to_info()
cards = app.matter_cards
check(not cards["dedication"].opened and not cards["note"].opened,
      "a new book: the Dedication and Additional front page sections are closed")
check(cards["dedication"].toggle_btn.text == BF.T("Add ⌄") and "Not added" in str(cards["dedication"].desc.cget("text")),
      f"an empty dedication says Add and Not added ({cards['dedication'].desc.cget('text')[-60:]!r})")
read_source(G["epub"])
to_info()
pump(0.5)
hint = {k: str(lab.cget("text")) for k, lab in app.info_hints.items()}
check(hint["title"] == BF.T("Filled in from your source. Type to change it.") and
      hint["author"] == hint["title"], f"title and author say they were filled in from the source ({hint['title']!r})")
check(hint["subtitle"] == BF.T("Optional.") and "Translated by" in hint["credit"],
      f"subtitle optional, credit line example ({hint['subtitle']!r}, {hint['credit'][:30]!r})")
book_title = app.book.title
type_in("title", "")
pump(0.5)
t_hint = str(app.info_hints["title"].cget("text"))
check(book_title in t_hint and BF.T("Blank: the source's own is used:") in t_hint,
      f"a blank title says the source's own is used ({t_hint!r})")
type_in("title", "Treasure Island")
pump(0.5)
check(not app.info_hints["title"].winfo_ismapped(), "a typed title: no hint under it")
check(app.collect()["title"] == "Treasure Island", "the typed title is the setting")
words = " ".join(bf_matter.plain_text(app.section_blocks("title")).split())
check("Treasure Island" in words, f"the Book Editor's title page has the same words ({words[:50]!r})")

# opening an empty section adds nothing
cards["dedication"].toggle()
cards["note"].toggle()
pump(0.5)
check(cards["dedication"].opened and cards["note"].opened, "Add opens the sections")
check(app.section_off("dedication") and app.section_off("note"), "opened but empty: still not printed")
sig_open = pdfsig(build())
check(sig_open and sig_open["pages"] == want["source_derived"]["pdf"]["pages"] and
      not any("For those" in x for x in sig_open["front"]),
      f"opened, empty sections: the same pages as with none ({sig_open and sig_open['pages']} pages)")
cards["dedication"].toggle()
cards["note"].toggle()
pump(0.3)

# Add, then typing: the section says it is printed; closing it keeps the words
cards["dedication"].toggle()
pump(0.3)
type_box("dedication", "For the readers by lamplight.", True)
pump(0.6)
check("Added" in str(cards["dedication"].desc.cget("text")) and cards["dedication"]._closed_text == "Show ⌄",
      f"a typed dedication: the section says Added ({cards['dedication'].desc.cget('text')[-30:]!r})")
cards["dedication"].toggle()
pump(0.4)
check(not cards["dedication"].opened and app.collect()["dedication"] == "For the readers by lamplight." and
      not app.section_off("dedication"), "closed again: the dedication is kept and still printed")
check(cards["dedication"].toggle_btn.text == BF.T("Show ⌄"), "a closed section with words says Show")
# words that arrive while the section is closed (Book Editor, a project, reading the source again) open it
cards["dedication"].toggle()
type_box("dedication", "", True)
cards["dedication"].toggle()
pump(0.4)
app._set_box("dedication", "For the readers by lamplight.")
app._panels_soon()
pump(0.6)
check(cards["dedication"].opened, "a dedication that arrives while the section is closed opens it")
place("After contents")
type_in("note_title", "A Note")
pump(0.6)
check(cards["note"].opened and "after the contents" in str(cards["note"].desc.cget("text")),
      f"a heading alone adds the extra page, after the contents ({cards['note'].desc.cget('text')[-40:]!r})")
place("Before contents")
pump(0.6)
check("before the contents" in str(cards["note"].desc.cget("text")), "Before contents: the section says so")
check(app.collect()["note_place"] == "Before contents", "the placement is the setting")

# the preview: page choices, honest placeholders, the exact pages
pnl = app.info_panel
pnl.show("dedication")
pump(0.5)
check(str(pnl.card.title_lab.cget("text")) == BF.T("Dedication Preview"), "the preview shows the dedication")
check(pnl.tag.text == BF.T("No preview yet"), f"before a preview: no fake page ({pnl.tag.text!r})")
app.panel_preview()
idle()
pump(0.8)
check(pnl.tag.text == BF.T("Exact page"), f"after Update preview: the exact dedication page ({pnl.tag.text!r})")
img, fresh, _w = app.exact_page("dedication")
check(img is not None and fresh, "the dedication page is rendered from the preview PDF")
import pypdfium2 as pdfium   # noqa: E402
doc = pdfium.PdfDocument(app.exact["pdf"])
first = min([p for _u, p in app.exact["chapter_pages"] if p] or [1])
i_ded = app._find_matter_page(doc, "dedication", app.exact["snap"], first)
i_note = app._find_matter_page(doc, "note", app.exact["snap"], first)
tp = doc[i_ded].get_textpage() if i_ded is not None else None
ded_txt = tp.get_text_range() if tp else ""
tp2 = doc[i_note].get_textpage() if i_note is not None else None
note_txt = tp2.get_text_range() if tp2 else ""
doc.close()
check("lamplight" in ded_txt, f"the page found is the dedication page (page {i_ded})")
check("A Note" in note_txt and (i_note or 0) > (i_ded or 0), f"the extra page is found after it (page {i_note})")
pnl.show("note")
pump(0.4)
check(pnl.tag.text == BF.T("Exact page"), "the extra page: exact too")
place("After contents")
pump(0.6)
check(pnl.tag.text == BF.T("Out of date"), f"a change after the preview: Out of date ({pnl.tag.text!r})")
pnl.show("title")
pump(0.4)
check(str(pnl.card.title_lab.cget("text")) == BF.T("Title Page Preview"), "back to the title page")
type_box("dedication", "", True)
pump(0.4)
pnl.show("dedication")
pump(0.6)
check(pnl.tag.text == BF.T("Not printed"), f"an empty dedication: Not printed ({pnl.tag.text!r})")
pnl.show("title")
type_box("dedication", "For the readers by lamplight.", True)
pump(0.5)

# the title page's own formatting, and the title page off
app.var("title_page").set(False)
pump(0.5)
check("off" in str(app.title_note.cget("text")), "the title page off: Book Details says so")
app.var("title_page").set(True)
pump(0.5)

# a PDF kept as it is: BookForge adds no pages to it, and Book Details says so instead of "Added"
mode = app.var("pdf_mode").get()
app.var("pdf_mode").set(BF.PDF_MODES[0])
read_source(G["pdf"])
to_info()
pump(0.6)
fixed = bool(getattr(app.book, "fixed_pdf", ""))
ded_desc = str(app.matter_cards["dedication"].desc.cget("text"))
check(fixed and BF.T("Not printed: a PDF kept as it is gets no added pages.") in ded_desc and
      "adds no title page" in str(app.title_note.cget("text")),
      f"a PDF kept as it is: the dedication says it is not printed ({ded_desc[-50:]!r})")
pnl.show("dedication")
pump(0.4)
check(pnl.tag.text == BF.T("Not printed"), f"... and the preview says Not printed ({pnl.tag.text!r})")
pnl.show("title")
check(app.collect()["dedication"] == "For the readers by lamplight.", "... and the dedication's words are kept")
app.var("pdf_mode").set(mode)
read_source(G["epub"])
to_info()
pump(0.6)
check("Added" in str(app.matter_cards["dedication"].desc.cget("text")), "back to the EPUB: Added again")

# themes and window sizes keep everything
before = {k: app.collect().get(k) for k in KEYS}
app._rebuild(not app.dark)
pump(1.0)
to_info()
pump(0.6)
check({k: app.collect().get(k) for k in KEYS} == before, "the other theme: every value kept")
check(app.matter_cards["dedication"].opened and app.matter_cards["note"].opened,
      "the other theme: sections with words are open")
check(app.texts["dedication"].get("1.0", "end-1c") == before["dedication"], "the other theme: the dedication box")
app._rebuild(not app.dark)
pump(1.0)
to_info()
check({k: app.collect().get(k) for k in KEYS} == before, "back again: every value kept")
app.geometry("1000x800+0+0")
pump(1.2)
check(app.info_panel_main.card.winfo_ismapped(), "a narrow window: the preview comes in the page")
app.geometry("1500x950+0+0")
pump(1.2)
check(not app.info_panel_main.card.winfo_ismapped(), "a wide window: the preview is in the side column only")

# Book Details and the Book Editor: the same data
buttons = [w for w in widgets(app.pages[INFO]) if w.winfo_class() == "TButton" and
           str(w.cget("text")) == BF.T("Edit with formatting...")]
buttons[0].invoke()
pump(0.6)
ed = app.editor
check(app.cur_page == app.edit_tab() and getattr(ed, "sec", None) == "dedication",
      "Edit with formatting... opens the dedication in Book Editor")
ed.txt.tag_add("sel", "1.0", "end-1c")
ed.toggle("i")
pump(0.2)
to_info()
pump(0.6)
check(str(app.texts["dedication"].cget("state")) == "disabled" and bf_matter.is_edited(app.book, "dedication"),
      "formatted in Book Editor: the Book Details box shows it and is changed there")
check(app.texts["dedication"].get("1.0", "end-1c").strip() == "For the readers by lamplight.",
      "the same words in both places")
check("Book Editor" in str(app.matter_notes["dedication"].cget("text")), "the box says where it is changed")
check(not errors, f"no window errors in the new screen's checks {errors[:2]}")
app.destroy()
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
