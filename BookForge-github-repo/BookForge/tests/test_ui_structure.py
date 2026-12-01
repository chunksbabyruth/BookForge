"""UI redesign, Phase 5 (Book Structure): every front, back, contents and source-specific setting gives exactly the
book BookForge 2.0.0 gave.

Each case is done through the window's own controls (the control bound to the setting: a check box or switch is
clicked, a list is chosen from, a number or text box is typed in), Edit contents (rename, hide, add an entry) and
Book Editor (bold on a page), and saving and opening a project. Each case's printed book (Print PDF) is then compared
with the record made by running the same cases in the 2.0.0 window (tests/fixtures_ui/structure_expected_2.0.0.json):
- the number of pages and every page's text, in order (page numbers, running heads and folios included);
- how the first and last pages are drawn (fonts, sizes, places);
- the settings, the contents edits kept with the book, and which pages were formatted in Book Editor.

The cases:
- title page on and off; the bookplate on the title page, on its own page and none; custom bookplate wording;
- blank pages at the beginning and the end; THE END; lined Notes pages; all of them together;
- every contents setting: off, heading, numbers, title case, dot leaders, spacing (a long contents), fit on one page;
- custom contents entries (renamed, hidden, added) kept while contents settings change;
- pages formatted in Book Editor (title page, bookplate, THE END, Notes pages) kept while structure settings change;
- an AO3 work: work info, story summary, the four author's-note choices;
- a project saved and opened again.

The new screen's own checks run after the comparison.

Run:    python tests/test_ui_structure.py                      (needs a display; skips without one)
Record: python tests/test_ui_structure.py --app DIR --record OUT.json   (DIR: a BookForge 2.0.0 copy)"""
import hashlib
import json
import os
import re
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ARGS = sys.argv[1:]
APP_DIR = ARGS[ARGS.index("--app") + 1] if "--app" in ARGS else ROOT
RECORD = ARGS[ARGS.index("--record") + 1] if "--record" in ARGS else None
sys.path.insert(0, APP_DIR)
TMP = tempfile.mkdtemp(prefix="bf_struct_")
TMP_FORMS = sorted({TMP, os.path.realpath(TMP), os.path.abspath(TMP)}, key=len, reverse=True)


def at_tmp(t):
    """The test folder as <TMP>, and its paths with / on every system (the 2.0.0 records were made on Linux)."""
    for d in TMP_FORMS:
        t = t.replace(d, "<TMP>")
    return re.sub(r"<TMP>[^\n\"'|]*", lambda m: m.group(0).replace("\\", "/"), t)


os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
EXPECTED = os.path.join(HERE, "fixtures_ui", "structure_expected_2.0.0.json")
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

# ---------------------------------------------------------------- more sources: an AO3 work, a long contents
AO3 = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>The Glass Orchard - Example Author - Original Work [Archive of Our Own]</title></head>
<body class="logged-out"><div id="outer" class="wrapper">
<header id="header" class="region"><h1 class="heading"><a href="/"><span>Archive of Our Own</span></a></h1></header>
<div id="inner" class="wrapper"><div id="main" class="works-show region" role="main"><div class="work">
<div class="wrapper"><dl class="work meta group">
<dt class="rating tags">Rating:</dt><dd class="rating tags"><ul class="commas"><li><a class="tag">General Audiences</a></li></ul></dd>
<dt class="fandom tags">Fandom:</dt><dd class="fandom tags"><ul class="commas"><li><a class="tag">Original Work</a></li></ul></dd>
<dt class="freeform tags">Additional Tags:</dt><dd class="freeform tags"><ul class="commas"><li><a class="tag">Orchards</a></li><li><a class="tag">Glass</a></li></ul></dd>
<dt class="language">Language:</dt><dd class="language">English</dd>
<dt class="stats">Stats:</dt><dd class="stats"><dl class="stats"><dt class="published">Published:</dt><dd class="published">2026-01-02</dd>
<dt class="words">Words:</dt><dd class="words">1,234</dd><dt class="chapters">Chapters:</dt><dd class="chapters">2/2</dd></dl></dd></dl></div>
<div id="workskin"><div class="preface group"><h2 class="title heading">The Glass Orchard</h2>
<h3 class="byline heading"><a rel="author" href="#">Example Author</a></h3>
<div class="summary module" role="complementary"><h3 class="heading">Summary:</h3><blockquote class="userstuff"><p>A synthetic summary about an orchard of glass trees.</p></blockquote></div>
<div class="notes module" role="complementary"><h3 class="heading">Notes:</h3><blockquote class="userstuff"><p>A synthetic work note from the author.</p></blockquote></div></div>
<div id="chapters" role="article">{chapters}</div>
<div class="afterword preface group"><div id="work_endnotes" class="end notes module"><h3 class="heading">Notes:</h3>
<blockquote class="userstuff"><p>A synthetic work end note.</p></blockquote></div></div></div>
</div></div></div></div></body></html>"""


def ao3_chapter(n, title):
    body = "".join(f"<p>Chapter {n} paragraph {i}: Mara walked between the glass trees and listened to them ring "
                   f"in the wind, then wrote it all down in her notebook.</p>" for i in range(1, 6))
    return (f'<div class="chapter" id="chapter-{n}" role="article"><div class="chapter preface group">'
            f'<h3 class="title"><a href="#">Chapter {n}</a>: {title}</h3><div class="notes module"><h3 class="heading">'
            f'Notes:</h3><blockquote class="userstuff"><p>Start note for chapter {n}.</p></blockquote></div></div>'
            f'<div class="userstuff module" role="article"><h3 class="landmark heading">Chapter Text</h3>{body}</div>'
            f'<div class="chapter preface group"><div class="end notes module"><h3 class="heading">Notes:</h3>'
            f'<blockquote class="userstuff"><p>End note for chapter {n}.</p></blockquote></div></div></div>')


AO3_FILE = os.path.join(TMP, "files", "The Glass Orchard.html")
with open(AO3_FILE, "w", encoding="utf-8") as f:
    f.write(AO3.format(chapters=ao3_chapter(1, "Seeds") + ao3_chapter(2, "Bells")))
LONG_FILE = os.path.join(TMP, "files", "Forty Chapters.txt")
with open(LONG_FILE, "w", encoding="utf-8") as f:
    f.write("Forty Chapters\n\n" + "".join(
        f"Chapter {n}\n\nThe keeper walked the stairs for the {n}th night and counted the steps again.\n\n"
        for n in range(1, 41)))

SAID = []
for _k in ("showinfo", "showwarning", "showerror"):
    setattr(messagebox, _k, (lambda k: lambda *a, **kw: SAID.append((k,) + tuple(str(x) for x in a[:2])))(_k))
messagebox.askyesno = lambda *a, **k: True
messagebox.askyesnocancel = lambda *a, **k: False
CHOSEN = [""]
filedialog.askopenfilename = lambda *a, **k: CHOSEN[0]
filedialog.asksaveasfilename = lambda *a, **k: CHOSEN[0]
ASKED = []                                   # answers for the small "type a line" boxes (Edit contents)
BF.App.ask_text = lambda self, parent, title, prompt, initial="": ASKED.pop(0) if ASKED else None

app = BF.App()
app._no_save = True
app.geometry("1500x950+0+0")
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-600:])
FRONT = th.tab_index("front")
KEYS = ("title_page", "bookplate", "bookplate_text", "toc", "toc_title", "toc_numbers", "toc_case", "toc_dots",
        "toc_spacing", "toc_one_page", "blank_pages_start", "blank_pages_end", "the_end", "notes_pages", "fic_info",
        "fic_summary", "an_mode")
SECTIONS = ("title", "bookplate", "contents", "the_end", "notes_page", "work_info", "summary", "work_notes",
            "front_text", "end_matter")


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


def control(key):
    """The window's control for a setting (a check box or switch, a list, a number box or a text box)."""
    name = str(app.var(key))
    for w in widgets():
        cls = w.winfo_class()
        try:
            if cls == "TCheckbutton" and str(w.cget("variable")) == name:
                return w
            if cls in ("TCombobox", "TSpinbox", "TEntry") and str(w.cget("textvariable")) == name:
                return w
        except tk.TclError:
            pass
        if getattr(w, "bf_setting", None) == key:          # (a switch: a drawn control that names its setting)
            return w
    raise LookupError(key)


def use(key, value):
    """Set a setting as a person would, with its own control."""
    w = control(key)
    cls = w.winfo_class()
    if cls == "TCheckbutton" or getattr(w, "bf_setting", None) == key:
        if bool(app.var(key).get()) != bool(value):
            w.invoke()
    elif cls == "TCombobox":
        w.set(BF.T(value))
        w.event_generate("<<ComboboxSelected>>")
    else:
        w.delete(0, "end")
        w.insert(0, str(value))
    pump(0.1)


DEFAULT = {}


def reset():
    for k in KEYS:
        if app.collect().get(k) != DEFAULT[k]:
            use(k, DEFAULT[k])


def to_front():
    app.shelf.select(FRONT)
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


def look(page):
    c = page.get_contents()
    return hashlib.md5(c.get_data() if c is not None else b"").hexdigest()[:12]


def pdfsig(path):
    if not path:
        return None
    rd = PdfReader(path)
    pages = [" ".join((p.extract_text() or "").split()) for p in rd.pages]
    flat = ["".join(t.split()) for t in pages]   # (no spaces: PDF readers differ in where they put them - pypdf 7.2)
    return {"pages": len(pages), "hash": hashlib.md5("\n".join(flat).encode("utf-8")).hexdigest(),
            "front": [t[:90] for t in flat[:10]], "back": [t[:90] for t in flat[-6:]],
            "look": [look(p) for p in rd.pages[:6]] + [look(p) for p in rd.pages[-4:]]}


RESULTS = {}


def record(name, pdf=True):
    s = app.collect()
    book = app.book
    RESULTS[name] = {"settings": {k: s.get(k) for k in KEYS},
                     "edited": {k: bool(book is not None and bf_matter.is_edited(book, k)) for k in SECTIONS},
                     "toc": [[e.get("title"), e.get("show"), e.get("custom", False)] for e in (book.toc or [])]
                     if book is not None else [],
                     "pdf": pdfsig(build()) if pdf else None,
                     "said": [[re.sub(r"out_[A-Za-z0-9_]+", "out_X", at_tmp(x)) for x in y]
                              for y in SAID]}
    SAID.clear()
    print(f"..... {name}: {RESULTS[name]['pdf'] and RESULTS[name]['pdf']['pages']} pages", flush=True)


def format_page(key, flag="b", words=None):
    """Open a page in Book Editor (the Book Editor's own way in), type words on it if asked (the Notes pages start
    empty), make all its words bold, come back."""
    app.edit_section(key)
    pump(0.6)
    ed = app.editor
    if words:
        ed.txt.insert("1.0", words)
        ed.txt.event_generate("<KeyRelease>")
    ed.txt.tag_add("sel", "1.0", "end-1c")
    ed.toggle(flag)
    pump(0.2)
    to_front()


pump(0.8)
DEFAULT.update({k: app.collect().get(k) for k in KEYS})
RESULTS["_defaults"] = {"settings": dict(DEFAULT)}

# ---------------------------------------------------------------- 1. the beginning of the book
print("== beginning of the book ==")
read_source(G["epub"])
to_front()
record("defaults")
use("title_page", False)
record("title_page_off")
use("title_page", True)
use("bookplate", "Separate page")
record("bookplate_separate_page")
use("bookplate", "None")
record("bookplate_none")
use("bookplate", "On title page")
use("bookplate_text", "Ex Libris: Robert's Shelf")
record("bookplate_wording_on_title_page")
use("bookplate", "Separate page")
record("bookplate_wording_separate_page")
use("title_page", False)
record("bookplate_separate_title_page_off")
reset()
use("blank_pages_start", 2)
record("blank_pages_start_2")
reset()

# ---------------------------------------------------------------- 2. the end of the book
print("== end of the book ==")
use("the_end", True)
record("the_end_on")
use("the_end", False)
use("notes_pages", 3)
record("notes_pages_3")
use("notes_pages", 0)
use("blank_pages_end", 3)
record("blank_pages_end_3")
use("blank_pages_start", 1)
use("the_end", True)
use("notes_pages", 2)
use("bookplate", "Separate page")
record("everything_together")
reset()

# ---------------------------------------------------------------- 3. the contents page
print("== contents page ==")
use("toc", False)
record("contents_off")
use("toc", True)
use("toc_title", "WHAT'S INSIDE")
record("contents_heading")
use("toc_numbers", "Number (1.)")
record("contents_numbers_number")
use("toc_numbers", "Chapter N:")
record("contents_numbers_chapter_n")
use("toc_numbers", "None")
use("toc_case", "UPPERCASE")
record("contents_case_upper")
use("toc_case", "As written")
record("contents_case_as_written")
use("toc_dots", True)
record("contents_dot_leaders")
reset()
read_source(LONG_FILE)
to_front()
record("long_contents_defaults")
use("toc_spacing", BF.TOC_SPACING[1])
record("long_contents_spacing_normal")
use("toc_spacing", BF.TOC_SPACING[2])
record("long_contents_spacing_compact")
use("toc_spacing", BF.TOC_SPACING[0])
use("toc_one_page", True)
record("long_contents_fit_one_page")
use("toc_dots", True)
use("toc_numbers", "Chapter N:")
record("long_contents_fit_dots_numbers")
reset()

# custom entries, kept while the contents settings change
print("== custom contents entries ==")
read_source(G["epub"])
to_front()
app.edit_contents()
pump(0.5)
cw = app.contents_win
cw.tree.selection_set("0")
ASKED[:] = ["The First Night"]
cw.rename()
cw.tree.selection_set("2")
cw.toggle()
cw.tree.selection_set("3")
ASKED[:] = ["Map of the Coast", "9"]
cw.add()
cw.ok()
pump(0.4)
record("contents_custom_entries")
use("toc_dots", True)
use("toc_title", "Inside")
use("toc_case", "UPPERCASE")
record("contents_custom_entries_kept")
use("toc", False)
use("toc", True)
record("contents_custom_entries_off_and_on")
reset()

# ---------------------------------------------------------------- 4. pages formatted in Book Editor
print("== formatted pages ==")
read_source(G["epub"])                       # (a fresh book: the contents edits above stay with that book only)
to_front()
use("the_end", True)
use("notes_pages", 2)
use("bookplate", "Separate page")
format_page("title")
format_page("bookplate")
format_page("the_end")
format_page("notes_page", words="Ideas, quotes and places to remember.")
record("formatted_pages")
use("bookplate", "On title page")
record("formatted_bookplate_on_title_page")
use("bookplate", "Separate page")
use("title_page", False)
use("title_page", True)
use("the_end", False)
use("the_end", True)
use("notes_pages", 0)
use("notes_pages", 2)
record("formatted_pages_after_switching")
reset()

# ---------------------------------------------------------------- 5. an AO3 work: the source-specific options
print("== AO3 work ==")
read_source(AO3_FILE)
to_front()
record("ao3_defaults")
use("fic_info", "Add a work info page")
record("ao3_work_info")
use("fic_summary", "Leave out")
record("ao3_no_summary")
use("fic_summary", "Add a summary page")
for i, mode in enumerate(("Keep as written", "Leave out", bf_matter.AN_COLLECT)):
    use("an_mode", mode)
    record(f"ao3_notes_{i + 2}")
use("an_mode", "Set apart (smaller, indented)")
format_page("work_info")
record("ao3_work_info_formatted")
use("fic_info", "Leave out")
use("fic_info", "Add a work info page")
record("ao3_work_info_formatted_off_and_on")
reset()

# ---------------------------------------------------------------- 6. a project saved and opened again
print("== project ==")
read_source(G["epub"])
to_front()
for k, v in (("title_page", True), ("bookplate", "Separate page"), ("bookplate_text", "From the Library of M."),
             ("blank_pages_start", 1), ("blank_pages_end", 2), ("the_end", True), ("notes_pages", 2),
             ("toc_title", "Inside"), ("toc_numbers", "Number (1.)"), ("toc_case", "UPPERCASE"), ("toc_dots", True),
             ("toc_spacing", BF.TOC_SPACING[2]), ("toc_one_page", True)):
    use(k, v)
format_page("the_end")
proj = os.path.join(TMP, "structure test.bookforge")
CHOSEN[0] = proj
app.save_project_dialog()
app.new_book()
idle()
app.open_project_dialog()
CHOSEN[0] = ""
idle()
to_front()
record("project_reopened")

check(not errors, f"no window errors {errors[:2]}")
if RECORD:
    json.dump(RESULTS, open(RECORD, "w", encoding="utf-8"), indent=1, ensure_ascii=False, sort_keys=True)
    print(f"recorded {len(RESULTS)} cases to {RECORD}")
    app.destroy()
    sys.exit(0)

# ---------------------------------------------------------------- 7. the same as 2.0.0
print("== compared with 2.0.0 ==")
want = json.load(open(EXPECTED, encoding="utf-8"))
check(set(want) == set(RESULTS), f"the same {len(want)} cases ({sorted(set(want) ^ set(RESULTS))[:4]})")
for name in sorted(want):
    got, exp = RESULTS.get(name, {}), want[name]
    diff = [k for k in exp if got.get(k) != exp[k]]
    p = exp.get("pdf") or {}
    check(not diff, f"{name}: the same as 2.0.0 ({p.get('pages', '-')} pages, starts: "
                    f"{' | '.join(x[:20] for x in p.get('front', [])[:3])})" +
          ("" if not diff else " | DIFFERENT: " + "; ".join(f"{k}: {str(got.get(k))[:300]} != {str(exp[k])[:300]}"
                                                         for k in diff)))

# ---------------------------------------------------------------- 8. the new screen (UI Phase 5)
print("== the redesigned Book Structure ==")
import bf_ui_shell as shell   # noqa: E402
page = app.pages[FRONT]


def inside(w, top):
    while w is not None:
        if w is top:
            return True
        w = w.master
    return False


def order_names():
    return [x[1] for x in app._reading_order(app.collect())]


def state(key):
    return str(app.front_states[key].cget("text"))


app.new_book()
idle()
read_source(G["epub"])
to_front()
reset()                                       # (the project's settings stay after New book: back to the defaults)
pump(0.5)
check(all(inside(control(k), page) for k in KEYS),
      f"all {len(KEYS)} settings have their control on the Book Structure step")
sw = {k: control(k) for k in ("title_page", "toc", "the_end")}
check(all(isinstance(w, shell.Switch) for w in sw.values()), "title page, contents page and THE END are switches")
before = app.var("title_page").get()
app.focus_force()
pump(0.2)
sw["title_page"].focus_set()                  # (the switch at the top of the page: on screen)
pump(0.2)
sw["title_page"].event_generate("<KeyPress-space>")
pump(0.2)
after = app.var("title_page").get()
sw["title_page"].invoke()
pump(0.2)
check(after == (not before) and app.var("title_page").get() == before,
      "a switch turns over with Space and with a click")
app.var("toc").set(False)
pump(0.2)
check(not sw["toc"].on(), "a switch follows its setting however it is changed")
app.var("toc").set(True)

# what each line says, and the overview, follow the real rules; nothing off is shown as printed
use("bookplate", "On title page")
use("title_page", False)
pump(0.5)
check("Not printed" in state("bookplate") and "Title page" not in order_names() and
      "Bookplate" not in order_names(), f"bookplate on the title page, title page off: not printed ({state('bookplate')!r})")
sig = pdfsig(build())
check(sig and not any("Belongs" in t for t in sig["front"]), "... and the printed book has no bookplate")
use("title_page", True)
use("toc", False)
pump(0.5)
check("Off" in state("toc") and app.toc_off_note.winfo_ismapped() and "Contents" not in order_names(),
      "contents off: the row says so, its settings say they are kept, the overview has no contents")
use("toc", True)
pump(0.4)
check(not app.toc_off_note.winfo_ismapped(), "contents on: no note")

# the overview against the printed book: every part, in order, the same number of pages
use("blank_pages_start", 1)
use("bookplate", "Separate page")
app._set_box("dedication", "For the keepers of lamps.")
app.var("note_title").set("A Note")
app.var("note_place").set("Before contents")
use("the_end", True)
use("notes_pages", 2)
use("blank_pages_end", 2)
pump(0.5)
names = order_names()
want_names = [BF.T("Blank pages"), BF.T("Title page"), BF.T("Bookplate"), BF.T("Dedication"), "A Note",
              BF.T("Contents"), "Chapter 1", BF.T("Chapters 2–4"), BF.T("THE END"), BF.T("Notes pages"),
              BF.T("Blank pages")]
check(names == want_names, f"overview: every part in print order ({names})")
sig = pdfsig(build())
rd = PdfReader(sorted(os.path.join(d, f) for d, _s, fs in os.walk(TMP) for f in fs
                      if f.endswith(" - Print.pdf"))[-1]) if sig else None
rd_pages = []
if sig:
    newest = max((os.path.join(d, f) for d, _s, fs in os.walk(TMP) for f in fs if f.endswith(" - Print.pdf")),
                 key=os.path.getmtime)
    rd_pages = [" ".join((p.extract_text() or "").split()) for p in PdfReader(newest).pages]
first = next((i for i, t in enumerate(rd_pages) if t.startswith("Chapter 1")), -1)
check(first == 6 and rd_pages[0] == "" and "Lantern Keeper" in rd_pages[1] and "Belongs" in rd_pages[2] and
      "keepers of lamps" in rd_pages[3] and rd_pages[4].startswith("A Note") and "CONTENTS" in rd_pages[5],
      f"the printed book: blank, title, bookplate, dedication, the extra page, contents, then chapter 1 (page {first + 1})")
check(len(rd_pages) > 6 and rd_pages[-1] == "" and rd_pages[-2] == "" and rd_pages[-3].startswith("Notes") and
      rd_pages[-4].startswith("Notes") and any("THE END" in t for t in rd_pages[-6:-4]),
      "... and at the end: THE END after the last chapter, 2 Notes pages, 2 blank pages")
app._set_box("dedication", "")
app.var("note_title").set("")
reset()
pump(0.3)

# THE END emptied in Book Editor prints nothing: the screen says so
use("the_end", True)
app.edit_section("the_end")
pump(0.6)
app.editor.txt.delete("1.0", "end")
app.editor.txt.event_generate("<KeyRelease>")
pump(0.2)
to_front()
pump(0.5)
check("emptied" in state("the_end") and BF.T("THE END") not in order_names(),
      f"THE END emptied in Book Editor: not shown as printed ({state('the_end')!r})")
check(" (changed)" in str(app.matter_states["the_end"].cget("text")), "... and its formatting button says changed")
use("the_end", False)
use("the_end", True)
pump(0.3)
check(bf_matter.is_edited(app.book, "the_end"), "turning THE END off and on keeps the Book Editor page")
app.clear_section("the_end")
reset()

# Edit contents is on this step, and Chapters & Contents leads here
btn = [w for w in widgets(page) if w.winfo_class() == "TButton" and str(w.cget("text")) == BF.T("Edit contents...")]
check(len(btn) == 1, "Edit contents... is on Book Structure")
btn[0].invoke()
pump(0.4)
check(app.contents_win is not None and app.contents_win.alive(), "... and opens the contents window")
app.contents_win.cancel()
pump(0.2)
CHAP = th.tab_index("chap")
go = [w for w in widgets(app.pages[CHAP]) if w.winfo_class() == "TButton" and
      str(w.cget("text")) == BF.T("Contents page settings")]
ed2 = [w for w in widgets(app.pages[CHAP]) if w.winfo_class() == "TButton" and
       str(w.cget("text")) == BF.T("Edit contents...")]
app.shelf.select(CHAP)
pump(0.2)
go[0].invoke() if go else None
pump(0.3)
check(go and ed2 and app.cur_page == FRONT, "Chapters & Contents keeps Edit contents and leads to the contents settings")

# the blank-pages check as you type, in its row
app.tk.globalsetvar(str(app.var("blank_pages_end")), "1.5")
pump(0.3)
check("whole number" in str(app.blank_msgs["end"].cget("text")) and inside(app.blank_msgs["end"], page),
      "a wrong number of blank pages is pointed out in its row")
app.var("blank_pages_end").set(0)
pump(0.2)

# the source-specific options: what the book has, Guided closes the card, Advanced opens it
ff_card = next(c for c in app.adv_cards if inside(c, page))
check("none of these" in str(app.fic_state.cget("text")), "an ordinary book: the AO3 options say they change nothing")
app.experience.set("guided")
app._experience_changed()
pump(0.3)
closed = not ff_card.opened
ff_card.toggle()
pump(0.2)
opened = ff_card.opened
app.experience.set("advanced")
app._experience_changed()
pump(0.3)
check(closed and opened and ff_card.opened, "Special source options: closed in Guided mode (it can still be opened), "
                                            "open in Advanced")
read_source(AO3_FILE)
to_front()
pump(0.5)
txt = str(app.fic_state.cget("text"))
check("work info" in txt and "summary" in txt and "notes" in txt, f"an AO3 work: it says what the work has ({txt!r})")
use("fic_info", "Add a work info page")
pump(0.4)
names = order_names()
check(BF.T("Work info") in names and names.index(BF.T("Work info")) < names.index(BF.T("Contents")),
      f"the work info page is in the overview, before the contents ({names[:5]})")
use("an_mode", bf_matter.AN_COLLECT)
pump(0.4)
check(BF.T("Author's notes (collected)") in order_names(), "notes collected at the end are in the overview")
reset()

# a PDF kept as it is: no pages are added, and the screen says so
app.var("pdf_mode").set(BF.PDF_MODES[0])
read_source(G["pdf"])
to_front()
pump(0.5)
check(BF.T("A PDF kept as it is gets no added pages.") in state("title_page") and
      order_names()[0] == BF.T("The PDF's own pages"), "a PDF kept as it is: no added pages, in the rows and the overview")
read_source(G["epub"])
to_front()

# themes and window sizes
use("the_end", True)
use("notes_pages", 3)
before = {k: app.collect().get(k) for k in KEYS}
names = order_names()
app._rebuild(not app.dark)
pump(1.0)
to_front()
pump(0.6)
check({k: app.collect().get(k) for k in KEYS} == before and order_names() == names and
      isinstance(control("the_end"), shell.Switch) and control("the_end").on(),
      "the other theme: every value, the switches and the overview kept")
app._rebuild(not app.dark)
pump(1.0)
to_front()
app.geometry("1000x800+0+0")
pump(1.2)
check(app.order_main.winfo_ismapped(), "a narrow window: the overview comes in the page")
app.geometry("1500x950+0+0")
pump(1.2)
check(not app.order_main.winfo_ismapped(), "a wide window: the overview is in the side column")
rows = [w for w in widgets(app.order_boxes[0]) if w.winfo_class() == "TLabel"]
check(len(rows) >= 2 * len(order_names()), "the side overview lists every part")
reset()
check(not errors, f"no window errors in the new screen's checks {errors[:2]}")
app.destroy()
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
