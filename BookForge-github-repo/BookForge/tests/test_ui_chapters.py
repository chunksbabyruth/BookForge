"""UI redesign, Phase 6 (Chapters & Contents, Edit contents): chapter detection, every chapter action and every
contents edit give exactly what BookForge 2.0.0 gave.

Everything is done through the window: the detection list and Find chapters again, the chapter list and its
buttons (Rename types in the list itself), the Edit contents window's actions, and saving and opening a project.
For each case the book's chapters (level, number line, title, included, every block's kind and text), the contents
edits kept with the book, and the printed book (Print PDF: page count, the contents pages' text, every page's text)
are compared with the record made by running the same cases in the 2.0.0 window
(tests/fixtures_ui/chapters_expected_2.0.0.json).

Then the new screens themselves: the step's cards and buttons, finding a chapter, the selected chapter's preview, the
keys in the list, Merge into previous asking first, the Table of contents summary, and the Edit table of contents
window (nothing changes on opening, greyed tools, typing in the list, every key, Remove asking for an added entry,
Apply / Cancel / Escape, fitting 1366 x 728, 1280 x 680 and 1100 x 640, the sample and the last preview's page and
when it is out of date, typed numbers kept after a preview, long titles), saving and opening again, the other theme
and a narrow window.

The books: 40 chapters; Roman-numeral chapters; very long titles with text before chapter 1; an EPUB with chapters
that have no title; unusual boundaries (a part, a prologue and an epilogue, chapter words inside sentences, a
"Chapter 3 (continued)" line, capital-letter lines); a custom pattern; headings at three levels (web page).

Run:    python tests/test_ui_chapters.py                      (needs a display; skips without one)
Record: python tests/test_ui_chapters.py --app DIR --record OUT.json   (DIR: a BookForge 2.0.0 copy)"""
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
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ARGS = sys.argv[1:]
APP_DIR = ARGS[ARGS.index("--app") + 1] if "--app" in ARGS else ROOT
RECORD = ARGS[ARGS.index("--record") + 1] if "--record" in ARGS else None
sys.path.insert(0, APP_DIR)
TMP = tempfile.mkdtemp(prefix="bf_chap_")
TMP_FORMS = sorted({TMP, os.path.realpath(TMP), os.path.abspath(TMP)}, key=len, reverse=True)


def at_tmp(t):
    """The test folder as <TMP>, and its paths with / on every system (the 2.0.0 records were made on Linux)."""
    for d in TMP_FORMS:
        t = t.replace(d, "<TMP>")
    return re.sub(r"<TMP>[^\n\"'|]*", lambda m: m.group(0).replace("\\", "/"), t)


os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
EXPECTED = os.path.join(HERE, "fixtures_ui", "chapters_expected_2.0.0.json")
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

from tkinter import filedialog, messagebox, ttk  # noqa: E402

import BookForge as BF      # noqa: E402
# (UI Phase 11: Generate asks before it replaces earlier files; these builds replace their own, as
#  before - tests/test_output_overwrite.py checks the question)
BF.App._ask_replace = lambda self, paths, folder: "replace"
import bf_theme as th       # noqa: E402
from pypdf import PdfReader  # noqa: E402

# ---------------------------------------------------------------- the test books
D = os.path.join(TMP, "books")
os.makedirs(D)
WORDS = ("the keeper walked along the harbour wall and counted every lamp before the storm came in from the grey "
         "sea while the gulls cried over the boats").split()


def para(n, k=40):
    return " ".join(WORDS[(n * 7 + i) % len(WORDS)] for i in range(k)).capitalize() + "."


def write(name, text):
    p = os.path.join(D, name)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    return p


BOOKS = {}
BOOKS["forty"] = write("Forty Chapters.txt", "Forty Chapters\n\n" + "".join(
    f"Chapter {n}\n\n{para(n)}\n\n{para(n + 50, 25)}\n\n" for n in range(1, 41)))
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]
NAMES = ["The Lamp", "The Wall", "The Storm", "The Boats", "The Gulls", "The Keeper", "Night", "Morning", "The Letter",
         "The Bell", "Fog", "Home Again"]
BOOKS["roman"] = write("Roman Chapters.txt", "".join(
    f"CHAPTER {r}. {n.upper()}\n\n{para(i)}\n\n{para(i + 30, 30)}\n\n" for i, (r, n) in enumerate(zip(ROMAN, NAMES))))
LONG = ("The Remarkable and Hitherto Untold History of the Lighthouse Keeper's Daughter and the Long Winter of "
        "Eighteen Hundred and Eighty-Four, as Told by Herself in Letters")
BOOKS["long"] = write("Long Titles.md", "A note before the first chapter: these letters were found in a box.\n\n"
                      "They are printed as they were written.\n\n" + "".join(
                          f"# Chapter {n}: {LONG}{' ' + 'Continued' * (n - 1) if n > 1 else ''}\n\n{para(n)}\n\n"
                          f"{para(n + 9)}\n\n" for n in range(1, 5)))
BOOKS["unusual"] = write("Unusual Boundaries.txt", (
    "Prologue\n\n" + para(1) + "\n\nPart One\n\nChapter 1\n\n" + para(2) + " It was chapter one of her life, she "
    "said.\n\nChapter 2\n\n" + para(3) + "\n\nChapter 3\n\n" + para(4) + "\n\nChapter 3 (continued)\n\n" + para(5) +
    "\n\nPART TWO\n\nCHAPTER FOUR\n\n" + para(6) + "\n\nA LINE IN CAPITALS\n\n" + para(7) + "\n\nChapter 5\n\n" +
    para(8) + "\n\nEpilogue\n\n" + para(9) + "\n"))
BOOKS["pattern"] = write("Custom Pattern.txt", "".join(
    f"Book {n} - {name}\n\n{para(n)}\n\n{para(n + 20, 20)}\n\n" for n, name in
    enumerate(["Spring", "Summer", "Autumn", "Winter", "The Year After"], 1)))
BOOKS["levels"] = write("Heading Levels.html", "<html><head><title>Heading Levels</title></head><body>" + "".join(
    f"<h1>Part {p}</h1>" + "".join(f"<h2>Chapter {p}.{c}</h2><p>{para(p * 10 + c)}</p><h3>Scene {c}a</h3>"
                                    f"<p>{para(p * 10 + c + 3)}</p>" for c in range(1, 4)) for p in range(1, 3)) +
                           "</body></html>")


def epub(name, chapters, title):
    p = os.path.join(D, name)
    with zipfile.ZipFile(p, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip")
        z.writestr("META-INF/container.xml", '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:'
                   'tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="'
                   'application/oebps-package+xml"/></rootfiles></container>')
        n = len(chapters)
        man = "".join(f'<item id="c{i}" href="c{i}.xhtml" media-type="application/xhtml+xml"/>' for i in range(1, n + 1))
        spine = "".join(f'<itemref idref="c{i}"/>' for i in range(1, n + 1))
        z.writestr("OEBPS/content.opf", f'<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" '
                   f'version="3.0" unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
                   f'<dc:identifier id="id">{name}</dc:identifier><dc:title>{title}</dc:title><dc:creator>Test Author'
                   f'</dc:creator><dc:language>en</dc:language></metadata><manifest>{man}</manifest><spine>{spine}'
                   f'</spine></package>')
        for i, body in enumerate(chapters, 1):
            z.writestr(f"OEBPS/c{i}.xhtml", f'<?xml version="1.0" encoding="utf-8"?><html xmlns="http://www.w3.org/'
                       f'1999/xhtml"><head><title>c{i}</title></head><body>{body}</body></html>')
    return p


BOOKS["untitled"] = epub("Untitled Chapters.epub", [
    f"<h1>The First Night</h1><p>{para(1)}</p><p>{para(2)}</p>", f"<p>{para(3)}</p><p>{para(4)}</p>",
    f"<h1>The Third Night</h1><p>{para(5)}</p>", f"<p>{para(6)}</p><p>{para(7)}</p>"], "Untitled Chapters")
BOOKS["plain"] = epub("Six Chapters.epub", [f"<h1>Chapter {i}</h1><p>{para(i)}</p><p>{para(i + 11)}</p>"
                                            for i in range(1, 7)], "Six Chapters")

# ---------------------------------------------------------------- the window
SAID = []
for _k in ("showinfo", "showwarning", "showerror"):
    setattr(messagebox, _k, (lambda k: lambda *a, **kw: SAID.append((k,) + tuple(str(x) for x in a[:2])))(_k))
ANSWER = {"askyesno": True, "askyesnocancel": True}
messagebox.askyesno = lambda *a, **k: ANSWER["askyesno"]
messagebox.askyesnocancel = lambda *a, **k: ANSWER["askyesnocancel"]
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
CHAP = th.tab_index("chap")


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


def button(label, top=None):
    """A button of the Chapters & Contents step (or of a window) by its words."""
    want = BF.T(label)
    for w in widgets(top or app.pages[CHAP]):
        if w.winfo_class() == "TButton" and str(w.cget("text")).strip() == want:
            return w
    raise LookupError(label)


def to_chap():
    app.shelf.select(CHAP)
    pump(0.3)


def read_source(path):
    CHOSEN[0] = path
    app.browse_source()
    CHOSEN[0] = ""
    idle()


def detection(mode_label):
    """Choose how chapters are marked (the step's own list); it finds them again."""
    cb = next(w for w in widgets(app.pages[CHAP]) if w.winfo_class() == "TCombobox" and
              str(w.cget("textvariable")) == str(app.split_disp))
    cb.set(BF.T(mode_label))
    cb.event_generate("<<ComboboxSelected>>")
    idle()


def select(*rows):
    app.ctree.selection_set([str(r) for r in rows])
    pump(0.1)


def press(label):
    button(label).invoke()
    pump(0.2)
    idle()


def rename_in_list(row, text):
    select(row)
    press("Rename")
    ent = next((w for w in app.ctree.winfo_children() if w.winfo_class() == "TEntry"), None)
    if ent is None:
        return False
    ent.delete(0, "end")
    ent.insert(0, text)
    ent.event_generate("<Return>")
    pump(0.2)
    return True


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


def pdfsig(path):
    if not path:
        return None
    rd = PdfReader(path)
    pages = [" ".join((p.extract_text() or "").split()) for p in rd.pages]
    flat = ["".join(t.split()) for t in pages]   # (no spaces: PDF readers differ in where they put them - pypdf 7.2)
    toc_title = "".join((app.collect().get("toc_title") or "CONTENTS").split())
    contents = [t for t in flat[:8] if t.startswith(toc_title)]
    return {"pages": len(pages), "hash": hashlib.md5("\n".join(flat).encode("utf-8")).hexdigest(),
            "contents": [t[:900] for t in contents]}


def chapsig(book):
    if book is None:
        return None
    out = []
    for c in book.chapters:
        blocks = hashlib.md5(json.dumps([[b.kind, b.text, list(b.lines)] for b in c.blocks],
                                        ensure_ascii=False).encode("utf-8")).hexdigest()[:12]
        out.append([c.level, c.label, c.title, c.include, len(c.blocks), blocks])
    front = hashlib.md5(json.dumps([[b.kind, b.text] for b in book.front_blocks],
                                   ensure_ascii=False).encode("utf-8")).hexdigest()[:12]
    return {"chapters": out, "front": front}


def tocsig(book):
    if book is None:
        return []
    return [{k: e.get(k) for k in ("title", "page", "show", "level", "custom") if k in e}
            | {"uid": "-" if not e.get("uid") else "chapter " + str(next(
                (i for i, c in enumerate(book.chapters) if c.uid == e.get("uid")), "?"))}
            for e in (book.toc or [])]


RESULTS = {}


def record(name, pdf=True):
    s = app.collect()
    RESULTS[name] = {"settings": {k: s.get(k) for k in ("split_mode", "custom_regex", "line_paragraphs", "toc",
                                                         "pn_mode")},
                     "book": chapsig(app.book), "toc": tocsig(app.book), "edited": bool(app.edited),
                     "pdf": pdfsig(build()) if pdf else None,
                     "said": [[re.sub(r"out_[A-Za-z0-9_]+", "out_X", at_tmp(x)) for x in y]
                              for y in SAID]}
    SAID.clear()
    b = RESULTS[name]["book"]
    print(f"..... {name}: {len(b['chapters']) if b else '-'} chapters, "
          f"{RESULTS[name]['pdf'] and RESULTS[name]['pdf']['pages']} pages", flush=True)


pump(0.8)
RESULTS["_defaults"] = {"settings": {k: app.collect().get(k) for k in ("split_mode", "custom_regex",
                                                                        "line_paragraphs")}}

# ---------------------------------------------------------------- 1. detection on every kind of book
print("== detection ==")
for key in ("forty", "roman", "long", "untitled", "unusual", "levels"):
    read_source(BOOKS[key])
    to_chap()
    record(f"detect_{key}_auto")
read_source(BOOKS["unusual"])
to_chap()
for i, (mode, label) in enumerate(BF.App.SPLIT_LABELS[1:4], 1):          # Chapter / Part lines, #, ALL-CAPS
    detection(label)
    record(f"detect_unusual_mode{i}")
detection(BF.App.SPLIT_LABELS[-1][1])                                   # No chapters
record("detect_unusual_no_chapters")
read_source(BOOKS["levels"])
to_chap()
for lvl in (4, 5, 6):                                                    # Heading level 1, 2, 3
    detection(BF.App.SPLIT_LABELS[lvl][1])
    record(f"detect_levels_heading{lvl - 3}")
detection(BF.App.SPLIT_LABELS[0][1])
read_source(BOOKS["pattern"])
to_chap()
record("detect_pattern_auto")
app.var("custom_regex").set(r"^Book \d+")
detection(BF.App.SPLIT_LABELS[7][1])                                    # My own pattern
record("detect_pattern_custom")
app.var("custom_regex").set("")
detection(BF.App.SPLIT_LABELS[0][1])
read_source(BOOKS["roman"])
to_chap()
app.var("line_paragraphs").set("Each line is a paragraph")
press("Find chapters again")
record("detect_roman_each_line")
app.var("line_paragraphs").set("Auto")
press("Find chapters again")

# ---------------------------------------------------------------- 2. the chapter actions
print("== chapter actions ==")
read_source(BOOKS["plain"])
to_chap()
check(rename_in_list(1, "The Second Night"), "Rename types in the list")
record("action_rename")
select(2)
press("Skip / include")
record("action_skip")
select(2)
press("Skip / include")
select(3)
press("Move up")
select(0)
press("Move down")
record("action_move_up_down")
select(4)
press("Merge into previous")
record("action_merge")
select(1, 3)
press("Skip / include")
record("action_skip_two")
press("Undo all changes")
record("action_undo_all")

# ---------------------------------------------------------------- 3. the contents: Edit contents
print("== contents edits ==")
read_source(BOOKS["roman"])
to_chap()
app.edit_contents()
pump(0.4)
cw = app.contents_win
cw.tree.selection_set("0")
ASKED[:] = ["The Lamp Is Lit"]
cw.rename()
cw.tree.selection_set("1")
ASKED[:] = ["7"]
cw.set_page()
cw.tree.selection_set("2")
cw.toggle()
cw.tree.selection_set("4")
cw.move(-1)
cw.tree.selection_set("5")
cw.indent()
cw.tree.selection_set("6")
ASKED[:] = ["A Map of the Coast", "30"]
cw.add()
cw.ok()
pump(0.3)
record("contents_edits")
app.edit_contents()
pump(0.4)
cw = app.contents_win
idx = next(i for i, r in enumerate(cw.rows) if r["custom"])
cw.tree.selection_set(str(idx))
cw.remove()
cw.tree.selection_set("3")
ASKED[:] = ["Storm Coming"]
cw.rename()
cw.cancel()
pump(0.3)
record("contents_cancel_keeps_before")
app.edit_contents()
pump(0.4)
cw = app.contents_win
idx = next(i for i, r in enumerate(cw.rows) if r["custom"])
cw.tree.selection_set(str(idx))
cw.remove()
cw.ok()
pump(0.3)
record("contents_remove_custom")
# chapter actions with an edited contents: the entries follow
select(5)
press("Move up")
record("contents_follow_move")
select(8)
press("Skip / include")
record("contents_follow_skip")
select(8)
press("Skip / include")
select(1)                                     # chapter 2 has a typed page number: merging keeps it on chapter 1
press("Merge into previous")
record("contents_follow_merge")
# typed numbers on both: the merge asks which to keep (Yes = the first chapter's)
app.edit_contents()
pump(0.4)
cw = app.contents_win
cw.tree.selection_set("2")
ASKED[:] = ["11"]
cw.set_page()
cw.tree.selection_set("3")
ASKED[:] = ["12"]
cw.set_page()
cw.ok()
pump(0.3)
ANSWER["askyesnocancel"] = False                   # No = keep the second chapter's number
select(3)
press("Merge into previous")
ANSWER["askyesnocancel"] = True
record("contents_merge_choose_number")
app.edit_contents()
pump(0.4)
cw = app.contents_win
cw.reset()
cw.ok()
pump(0.3)
record("contents_undo_all")

# page numbers on the contents: the numbering styles
app.var("pn_mode").set("Roman front matter, 1 on first chapter")
record("contents_roman_front_matter")
app.var("pn_mode").set("Start at 1 on first chapter")
record("contents_start_at_first_chapter")
app.var("pn_mode").set("Every page (title page = 1)")

# many chapters: typed numbers and hidden entries far down the list
read_source(BOOKS["forty"])
to_chap()
app.edit_contents()
pump(0.4)
cw = app.contents_win
for i, page in ((19, "100"), (38, "200")):
    cw.tree.selection_set(str(i))
    ASKED[:] = [page]
    cw.set_page()
for i in (10, 11, 12):
    cw.tree.selection_set(str(i))
    cw.toggle()
cw.ok()
pump(0.3)
record("contents_forty_typed_hidden")
select(30)
press("Skip / include")
select(5)
press("Move down")
record("contents_forty_excluded_reordered")

# ---------------------------------------------------------------- 4. a project saved and opened again
print("== project ==")
read_source(BOOKS["long"])
to_chap()
check(rename_in_list(0, "The Box of Letters"), "Rename before saving")
select(2)
press("Skip / include")
app.edit_contents()
pump(0.4)
cw = app.contents_win
cw.tree.selection_set("1")
ASKED[:] = ["5"]
cw.set_page()
cw.tree.selection_set("0")
ASKED[:] = ["An Afterword", ""]
cw.add()
cw.ok()
pump(0.3)
record("project_before_save")
proj = os.path.join(TMP, "chapters test.bookforge")
CHOSEN[0] = proj
app.save_project_dialog()
app.new_book()
idle()
app.open_project_dialog()
CHOSEN[0] = ""
idle()
to_chap()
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
    b = exp.get("book") or {}
    if name == "detect_unusual_mode3":
        # (3.1.0, on purpose: the prologue - ten paragraphs under a heading that isn't in capitals - was left out without a word)
        now = (got.get("book") or {}).get("chapters", [])
        check(now[:1] and now[0][2:5] == ["Prologue", True, 10] and now[1:] == b["chapters"] and set(diff) <= {"book", "pdf"},
              f"{name}: as 2.0.0, with the prologue it lost ({len(now)} chapters)")
        continue
    p = exp.get("pdf") or {}
    check(not diff, f"{name}: the same as 2.0.0 ({len(b.get('chapters', []))} chapters, {p.get('pages', '-')} pages)" +
          ("" if not diff else " | DIFFERENT: " + "; ".join(f"{k}: {str(got.get(k))[:300]} != {str(exp[k])[:300]}"
                                                         for k in diff)))

# ---------------------------------------------------------------- 6. the new screens (Phase 6 itself)
print("== the new Chapters & Contents step and Edit table of contents ==")
import bf_ui_shell as shell  # noqa: E402

ASKS = []


def asking(*a, **k):
    ASKS.append(" ".join(str(x) for x in a[:2]))
    return ANSWER["askyesno"]


messagebox.askyesno = asking


def titles():
    return [c.display() for c in app.book.chapters]


def inside(w, top):
    """w is shown whole inside top (its window)."""
    top.update_idletasks()
    return (w.winfo_ismapped() and w.winfo_rootx() >= top.winfo_rootx() - 1 and w.winfo_rooty() >= top.winfo_rooty() - 1
            and w.winfo_rootx() + w.winfo_width() <= top.winfo_rootx() + top.winfo_width() + 1
            and w.winfo_rooty() + w.winfo_height() <= top.winfo_rooty() + top.winfo_height() + 1)


def card_titles(top):
    return {str(w.cget("text")) for w in widgets(top) if w.winfo_class() == "TLabel"}


def key(w, seq):
    w.focus_force()
    pump(0.15)
    w.event_generate(seq)
    pump(0.25)


read_source(BOOKS["forty"])
to_chap()
heads = [w for w in widgets(app) if w.winfo_class() == "TButton" and
         str(w.cget("text")) == BF.T("Edit table of contents")]
check(all(BF.T(t) in card_titles(app) for t in ("Chapter detection", "Detected chapters", "Table of contents",
                                                 "Selected chapter")) and len(heads) == 1,
      "the step's cards (Chapter detection, Detected chapters, Table of contents, Selected chapter) and "
      "the header's Edit table of contents")
check(app.chap_count_tag.text == "40" and "40" in str(app.chap_summary.cget("text")),
      f"the chapter count on the card ({app.chap_count_tag.text!r})")
# every button kept, with its words
for lab in ("Rename", "Skip / include", "Move up", "Move down", "Merge into previous", "Undo all changes",
            "Find chapters again", "Edit contents..."):
    try:
        b = button(lab)
        app._focus_into_view(b)                     # (scrolled into view: a Mac doesn't map what is scrolled away)
        pump(0.1)
        check(b.winfo_ismapped(), f"the button {lab!r} is on the step")
    except LookupError:
        check(False, f"the button {lab!r} is on the step")

# find a chapter
app.chap_find.set("chapter 27")
pump(0.2)
sel = app._sel()
check(sel == [26] and BF.T("{0} of {1}").format(1, 1) == str(app.chap_find_note.cget("text")),
      f"Find: “chapter 27” chooses chapter 27 ({sel}, {app.chap_find_note.cget('text')!r})")
app.chap_find.set("chapter 1")
pump(0.2)
first = app._sel()
app._find_chapter(1)
second = app._sel()
app._find_chapter(-1)
check(first == [0] and second == [9] and app._sel() == [0] and
      str(app.chap_find_note.cget("text")) == BF.T("{0} of {1}").format(1, 11),
      f"Find: Enter goes to the next match, Shift+Enter back ({first}, {second}; {app.chap_find_note.cget('text')!r})")
app.chap_find.set("no such words here")
pump(0.2)
check(str(app.chap_find_note.cget("text")) == BF.T("No chapter matches") and len(app.ctree.get_children()) == 40,
      "Find: no match is said; the list keeps every chapter")
app.chap_find.set("")
pump(0.1)

# the selected chapter
select(4)
head = str(app.previews[0][0].cget("text"))
body = app.previews[0][1].get("1.0", "end")
check(head.startswith(BF.T("Chapter {0}").format(5)) and BF.T("Printed") in head and "Chapter 5" in body and
      para(5)[:30] in body, f"Selected chapter: its line and how it starts ({head!r})")
select(4, 5)
check(str(app.previews[0][0].cget("text")) == BF.T("{0} chapters chosen: Skip / include works on all of them.")
      .format(2), "Selected chapter: two chosen")

# the keys in the list
select(2)
key(app.ctree, "<space>")
skipped = not app.book.chapters[2].include
key(app.ctree, "<space>")
check(skipped and app.book.chapters[2].include, "Space leaves a chapter out and puts it back")
before = titles()
select(3)
key(app.ctree, "<Alt-Down>")
moved = titles()
key(app.ctree, "<Alt-Up>")
check(moved[3:5] == [before[4], before[3]] and titles() == before and app._sel() == [3],
      f"Alt+Down / Alt+Up move the chapter ({moved[3:5]})")
select(3)
key(app.ctree, "<Control-Down>")
moved = titles()
key(app.ctree, "<Control-Up>")
check(moved[3:5] == [before[4], before[3]] and titles() == before, "Ctrl+Down / Ctrl+Up move it too")
select(6)
key(app.ctree, "<F2>")
ent = next((w for w in app.ctree.winfo_children() if w.winfo_class() == "TEntry"), None)
typed = ent is not None
if ent is not None:
    ent.event_generate("<Escape>")
    pump(0.2)
check(typed and titles() == before, "F2 types the title in the list (Escape keeps it as it was)")
app.ctree.selection_set(())
pump(0.1)
app._ensure_chapter_focus()
check(app._sel() == [0], "reaching the list with Tab chooses the first chapter, so the keys work at once")

# Merge into previous asks first; the first chapter has nothing before it
n = len(app.book.chapters)
ASKS.clear()
ANSWER["askyesno"] = False
select(7)
press("Merge into previous")
asked = ASKS[:]
kept = len(app.book.chapters) == n
ANSWER["askyesno"] = True
select(7)
press("Merge into previous")
check(kept and asked and before[7] in asked[0] and before[6] in asked[0] and len(app.book.chapters) == n - 1,
      f"Merge into previous: asks first (No keeps both, Yes merges) ({asked[:1]})")
select(0)
press("Merge into previous")
check(len(app.book.chapters) == n - 1 and "first chapter" in str(app.status.cget("text")),
      "Merge into previous on the first chapter: says there is nothing before it")
press("Undo all changes")
check(titles() == before, "Undo all changes brings the merged chapter back")

# the Table of contents card follows Edit contents
app.edit_contents()
pump(0.6)
cw = app.contents_win
cw.tree.selection_set("0")
ASKED[:] = ["The Very First"]
cw.rename()
cw.tree.selection_set("1")
cw.toggle()
cw.tree.selection_set("2")
ASKED[:] = ["9"]
cw.set_page()
cw.tree.selection_set("3")
ASKED[:] = ["A Map", ""]
cw.add()
cw.ok()
pump(0.4)
st = str(app.toc_state.cget("text"))
check(all(BF.T(x) in st for x in ("1 renamed", "1 hidden", "1 added", "1 typed page number")) and
      BF.T("{0} entries on the contents page").format(40) in st, f"Table of contents card: what was changed ({st!r})")
app.var("toc").set(False)
pump(0.5)
app._refresh_toc_state()
st_off = str(app.toc_state.cget("text"))
app.var("toc").set(True)
pump(0.3)
check("contents page is off" in st_off, "contents page off: the entries are said to be kept")

# ---- Edit table of contents
toc_before = [dict(e) for e in app.book.toc]
edited_before = app.edited
app.edit_contents()
pump(0.6)
cw = app.contents_win
w = cw.w
check(cw.rows[2]["page"] == "9" and cw.rows[4]["custom"] and app.book.toc == toc_before and
      app.edited == edited_before, "opening the window changes nothing (the typed number and the added entry are there)")
check(str(w.title()) == BF.T("Edit contents") and BF.T("Edit table of contents") in card_titles(w) and
      BF.T("Contents entries") in card_titles(w) and BF.T("Contents page preview") in card_titles(w),
      "the window: heading, Contents entries, Contents page preview")
check(cw.count_tag.text == str(sum(1 for r in cw.rows if r["show"])), f"the entries' count ({cw.count_tag.text})")
check(str(cw.tree.item("2", "values")[2]) == "9   (typed)",
      f"a typed number is marked (typed) ({cw.tree.item('2', 'values')})")
check(cw.tree.tag_has("hidden", "1") and cw.tree.tag_has("edited", "0"), "a hidden entry is greyed, a changed one italic")


def state(lab):
    return "disabled" if cw.buttons[lab].instate(["disabled"]) else "normal"


cw.tree.selection_set(())
pump(0.1)
none = [state(x) for x in ("Rename...", "Page number...", "Show / hide", "Move up", "Move down", "Indent / outdent",
                           "Remove entry", "Add entry...", "Undo all changes")]
cw.tree.selection_set("0")
pump(0.1)
top = (state("Move up"), state("Move down"))
cw.tree.selection_set(str(len(cw.rows) - 1))
pump(0.1)
bottom = (state("Move up"), state("Move down"))
check(none == ["disabled"] * 7 + ["normal"] * 2 and top == ("disabled", "normal") and bottom == ("normal", "disabled"),
      f"the tools that can't do anything are greyed ({none}, {top}, {bottom})")

# typing in the list: F2 the words, F3 the page number; Escape keeps it as it was
cw.tree.selection_set("5")
key(cw.tree, "<F2>")
ent = next((x for x in cw.tree.winfo_children() if x.winfo_class() == "TEntry"), None)
if ent:
    ent.delete(0, "end")
    ent.insert(0, "Typed In The List")
    ent.event_generate("<Return>")
    pump(0.2)
key(cw.tree, "<F3>")
ent = next((x for x in cw.tree.winfo_children() if x.winfo_class() == "TEntry"), None)
if ent:
    ent.delete(0, "end")
    ent.insert(0, "17")
    ent.event_generate("<Return>")
    pump(0.2)
key(cw.tree, "<F2>")
ent = next((x for x in cw.tree.winfo_children() if x.winfo_class() == "TEntry"), None)
if ent:
    ent.delete(0, "end")
    ent.insert(0, "Not Kept")
    ent.event_generate("<Escape>")
    pump(0.2)
check(cw.rows[5]["title"] == "Typed In The List" and cw.rows[5]["page"] == "17",
      f"F2 / F3 type the entry and its page number in the list; Escape doesn't keep ({cw.rows[5]['title']!r})")
# the other keys
cw.tree.selection_set("6")
key(cw.tree, "<space>")
hid = not cw.rows[6]["show"]
key(cw.tree, "<space>")
key(cw.tree, "<Alt-Right>")
ind = cw.rows[6]["level"]
key(cw.tree, "<Alt-Right>")
ind2 = cw.rows[6]["level"]
key(cw.tree, "<Alt-Left>")
name6 = cw.rows[6]["auto"]
key(cw.tree, "<Alt-Down>")
down = cw._sel() == 7 and cw.rows[7]["auto"] == name6
key(cw.tree, "<Alt-Up>")
check(hid and cw.rows[6]["show"] and ind == 1 and ind2 == 1 and cw.rows[6]["level"] == 0 and down and
      cw.rows[6]["auto"] == name6, "Space shows / hides, Alt+Right / Alt+Left indent / outdent, Alt+arrows move")
ASKED[:] = ["Key Added", ""]
key(cw.tree, "<Insert>")
added = cw._sel() is not None and cw.rows[cw._sel()]["title"] == "Key Added"
if not added and sys.platform == "darwin":       # (a Mac keyboard has no Insert key: the Add entry button)
    print("SKIP  Insert adds an entry: a Mac keyboard has no Insert key (Add entry adds it)", flush=True)
    ASKED[:] = ["Key Added", ""]
    cw.add()
    pump(0.25)
    added = cw._sel() is not None and cw.rows[cw._sel()]["title"] == "Key Added"
DELETE = "<BackSpace>" if sys.platform == "darwin" else "<Delete>"    # (a Mac's delete key is BackSpace)
ASKS.clear()
ANSWER["askyesno"] = False
key(cw.tree, DELETE)
still = any(r["title"] == "Key Added" for r in cw.rows)
ANSWER["askyesno"] = True
key(cw.tree, DELETE)
check(added and still and ASKS and "Key Added" in ASKS[0] and not any(r["title"] == "Key Added" for r in cw.rows),
      "Insert adds; Delete asks before removing an entry you added")
ASKS.clear()
cw.tree.selection_set("8")
cw._remove_asking()
pump(0.2)
check(not ASKS and not cw.rows[8]["show"] and any(x[0] == "showinfo" for x in SAID),
      "Remove entry on a chapter's entry: hidden (said why), nothing to ask")
cw.toggle()
SAID.clear()

# Apply: the book has the changes, the window stays; Cancel (asking) goes back to how it was opened
cw._apply_now()
pump(0.3)
applied = app.book.toc == cw.edits() and cw.alive() and any(e.get("title") == "Typed In The List" for e in app.book.toc)
check(applied and BF.T("{0} renamed").format(2) in str(app.toc_state.cget("text")),
      f"Apply: the book has the changes, the window stays open ({app.toc_state.cget('text')!r})")
ASKS.clear()
ANSWER["askyesno"] = False
w.event_generate("<Escape>")
pump(0.3)
open_still = cw.alive() and len(ASKS) == 1
ANSWER["askyesno"] = True
cw._cancel_asking()
pump(0.3)
check(open_still and not cw.alive() and app.book.toc == toc_before,
      "Escape / Cancel ask first; Cancel goes back to the contents as they were when the window opened")
ASKS.clear()
app.edit_contents()
pump(0.5)
app.contents_win.w.event_generate("<Escape>")
pump(0.3)
check(not ASKS and app.contents_win is None, "Escape with nothing changed closes at once")

# the window fits common screens: the list, the tools, the preview and the buttons inside it
app.edit_contents()
pump(0.6)
cw = app.contents_win
w = cw.w
for size in ("1366x728", "1100x640", "1280x680"):
    w.geometry(size + "+0+0")
    pump(1.0)
    parts = [cw.ent_card, cw.pv_card, cw.buttons["OK"], cw.buttons["Cancel"], cw.buttons["Apply"], cw.tree_box,
             cw.canvas]
    whole = all(b.winfo_width() >= b.winfo_reqwidth() - 1 for b in list(cw.buttons.values())[:9])
    check(all(inside(p, w) for p in parts) and whole and cw.tree.winfo_height() > 120 and cw.canvas.winfo_height() > 120,
          f"{size}: the list, the preview, every tool and OK / Cancel / Apply are whole inside the window")

# the preview: your entries (a sample), then the page of the last preview, out of date after a change
check(cw.pv_card.tag.text == BF.T("Sample"), "the preview starts with your entries (Sample)")
items = sorted((cw.canvas.bbox(i) for i in cw.canvas.find_all() if cw.canvas.type(i) == "text" and
                cw.canvas.itemcget(i, "anchor") == "nw"), key=lambda b: b[1])
check(len(items) >= 5 and all(items[i][1] >= items[i - 1][3] - 1 for i in range(1, len(items))),
      f"the sample's entries don't overlap ({len(items)} entries drawn)")
cw.show_page("exact")
pump(0.3)
check(cw.pv_card.tag.text == BF.T("No preview yet"), f"Last preview before any preview: No preview yet "
                                                     f"({cw.pv_card.tag.text!r})")
cw._update_preview()
idle()
pump(1.0)
cw.draw_page()
pump(0.3)
check(cw.pv_card.tag.text == BF.T("Exact page") and cw._photo is not None,
      f"Update preview: the contents page as it printed ({cw.pv_card.tag.text!r})")
nums = [str(cw.tree.item(str(i), "values")[2]) for i in range(len(cw.rows))]
check(sum(1 for x in nums if x.isdigit()) >= 30 and nums[2] == "9   (typed)",
      f"after a preview: worked-out numbers shown, the typed one kept ({nums[:4]})")
cw.tree.selection_set("7")
ASKED[:] = ["Changed After"]
cw.rename()
pump(0.3)
check(cw.pv_card.tag.text == BF.T("Out of date"), f"a change after the preview: Out of date ({cw.pv_card.tag.text!r})")
cw.refresh()
pump(0.4)
check(cw.rows[2]["page"] == "9" and cw.rows[7]["title"] == "Changed After",
      "refreshed (after a preview or build): typed numbers and changes not yet kept stay")
cw.show_page("entries")
cw.ok()
pump(0.3)
check(any(e.get("title") == "Changed After" for e in app.book.toc), "OK keeps the changes")

# saved and opened again: the same entries in the window and the same summary on the card
app._refresh_toc_state()
st1, toc1 = str(app.toc_state.cget("text")), [dict(e) for e in app.book.toc]
proj = os.path.join(TMP, "contents window test.bookforge")
CHOSEN[0] = proj
app.save_project_dialog()
app.new_book()
idle()
app.open_project_dialog()
CHOSEN[0] = ""
idle()
to_chap()
pump(0.4)
app.edit_contents()
pump(0.6)
cw = app.contents_win
rows2 = [(r["title"], r["page"], r["show"], r["level"], r["custom"]) for r in cw.rows]
cw.cancel()
pump(0.2)
app._refresh_toc_state()
check(str(app.toc_state.cget("text")) == st1 and app.book.toc == toc1 and ("Changed After", "", True, 0, False) in rows2
      and any(p == "9" for _t, p, *_r in rows2), f"saved and opened again: the same contents edits ({st1!r})")

# long names: the list and the sample keep them whole (they wrap)
read_source(BOOKS["long"])
to_chap()
app.edit_contents()
pump(0.6)
cw = app.contents_win
cw.w.geometry("1100x640+0+0")
pump(1.0)
items = sorted((cw.canvas.bbox(i) for i in cw.canvas.find_all() if cw.canvas.type(i) == "text" and
                cw.canvas.itemcget(i, "anchor") == "nw"), key=lambda b: b[1])
check(len(items) >= 2 and all(items[i][1] >= items[i - 1][3] - 1 for i in range(1, len(items))) and
      all(b[2] <= cw.canvas.winfo_width() for b in items),
      f"long titles: the sample wraps them without overlapping ({len(items)} entries)")
cw.cancel()
pump(0.2)

# the book's language and its chapter words: the same controls, on their own card
lw_btn = button("Copy the language's words here")
app.lang_disp.set(app.lang_names[app.lang_codes.index("es")])
app._lang_chosen()
pump(0.2)
lw_btn.invoke()
pump(0.2)
lang_ok = app.collect().get("book_language") == "es" and "Capítulo" in app.var("chapter_words").get()
app.lang_disp.set(app.lang_names[0])
app._lang_chosen()
app.var("chapter_words").set("")
app.var("part_words").set("")
pump(0.2)
check(lang_ok and app.collect().get("book_language") == "Auto",
      "Chapter words and the book's language: Book language and Copy the language's words here work as before")

# themes and a narrow window
read_source(BOOKS["plain"])
to_chap()
was_dark = app.dark
app._rebuild(not app.dark)
pump(1.0)
to_chap()
pump(0.5)
app.edit_contents()
pump(0.6)
cw = app.contents_win
other = str(cw.w.cget("background")) == th.C["bg.app"] and len(app.ctree.get_children()) == 6
cw.cancel()
app._rebuild(was_dark)
pump(1.0)
to_chap()
pump(0.4)
check(other and app.dark == was_dark and len(app.ctree.get_children()) == 6,
      "the other theme: the step and the window are made in its colours, the chapters kept")
app.geometry("1000x800+0+0")
pump(1.2)
narrow = app.chap_preview_main.winfo_ismapped()
app.geometry("1500x950+0+0")
pump(1.2)
check(narrow and not app.chap_preview_main.winfo_ismapped(),
      "a narrow window: Selected chapter comes in the page; a wide one: in the side column")
check(not errors, f"no window errors in the new screens' checks {errors[:2]}")
app.destroy()
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
