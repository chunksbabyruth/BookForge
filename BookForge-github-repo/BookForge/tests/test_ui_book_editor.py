"""UI redesign, Phase 8 (Book Editor): every editing action gives exactly what BookForge 2.0.0 gave.

Each case is done through the window's own controls: the pages & chapters list, the toolbar's buttons and lists,
the keyboard (shortcuts, typing, the clipboard), the chapter buttons, the title box, Find & replace, Insert
picture and the picture's settings (opened by double-clicking the picture), Back to automatic, Save project...
and Open project..., and Preview this chapter. After each case the case's results are compared with the record
made by running the same cases in the 2.0.0 window (tests/fixtures_ui/editor_expected_2.0.0.json):
- the book as the project file keeps it (every chapter's and page's text, formatting, pictures and order) and the
  settings the editor changes (title page words, dedication...);
- the text box's own record of the page shown (every paragraph, style, alignment, indent, space and run);
- the printed book (Print PDF): number of pages, page sizes, every page's text, how every page is drawn;
- what BookForge said (a note in the status line, a message).

The book: six chapters with a picture, a very long paragraph (about 3,000 words), Unicode and mixed-language text
(Greek, Cyrillic, Chinese, Arabic, accents, emoji, symbols), a poem and a section break; a second book of 120
chapters. The cases: every character format (buttons and shortcuts), colour and Clear, every paragraph style, font
and size, the five alignments, indents and space above, section and line breaks; typing (letters, Return,
Backspace, Delete), pasting text from outside and copying / cutting / pasting formatted text inside the editor;
Undo and Redo (buttons and keys); Find & replace (Find next, Replace, Replace all, Match capitals); the chapter
title; Add, Delete, Move up, Move down; edits kept when moving between chapters and pages; every front and back
page edited (title page, dedication, extra front page with a picture, contents, THE END, end pages, notes pages,
back-cover blurb) and Back to automatic; a picture inserted, resized, aligned, placed on its own page, replaced
and removed; a project saved, a new book read, the project opened again; Ctrl+S, Ctrl+F and Ctrl+H; leaving the
step with Ctrl+number (the edits are kept); Preview this chapter (the preview opens at the chapter); the
120-chapter book (a chapter far down the list edited).

Then the new screen's own checks (not run with --app): see the second half of this file.

One printed page isn't 2.0.0's any more (the bug hunt of 2026-12-25): "06 the five alignment buttons" - a centred paragraph's
first line is in the middle now, not half the first-line indent to the right of it; nothing else on the page moved.
And since 2026-12-28 a line with Greek or Russian words is written in fewer pieces: the record has the new way of writing it, and all
526 pages were compared as pictures with those of 3.1.0 (the same, but for the centred paragraph).

Run:    python tests/test_ui_book_editor.py                      (needs a display; skips without one)
Record: python tests/test_ui_book_editor.py --app DIR --record OUT.json   (DIR: a BookForge 2.0.0 copy)"""
import faulthandler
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
TMP = tempfile.mkdtemp(prefix="bf_editor_")
TMP_FORMS = sorted({TMP, os.path.realpath(TMP), os.path.abspath(TMP)}, key=len, reverse=True)


def deep_tmp(x):
    """at_tmp for every text in a project's data."""
    if isinstance(x, str):
        return at_tmp(x)
    if isinstance(x, list):
        return [deep_tmp(v) for v in x]
    if isinstance(x, dict):
        return {k: deep_tmp(v) for k, v in x.items()}
    return x


def at_tmp(t):
    """The test folder as <TMP>, and its paths with / on every system (the 2.0.0 records were made on Linux)."""
    for d in TMP_FORMS:
        t = t.replace(d, "<TMP>")
    return re.sub(r"<TMP>[^\n\"'|]*", lambda m: m.group(0).replace("\\", "/"), t)


os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
EXPECTED = os.path.join(HERE, "fixtures_ui", "editor_expected_2.0.0.json")
# The fonts the 2.0.0 record's PDFs drew the book's Chinese, Arabic, emoji... with (BookForge's log lines about fonts
# for missing characters, for each case), on the computer the record was made on. A computer with other fonts draws
# those letters differently, so its printed pages can't be compared with the record (see compare below).
# Made with: BF_RECORD_PDF_FONTS=OUT.json python tests/test_ui_book_editor.py
PDF_FONTS = os.path.join(HERE, "fixtures_ui", "editor_pdf_fonts_2.0.0.json")
CONTROLS = os.path.join(HERE, "fixtures_ui", "editor_controls_2.0.0.json")
NEW = APP_DIR == ROOT and not RECORD
FAILS = []
faulthandler.enable()
T0 = time.time()


def check(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg, flush=True)
    if not ok:
        FAILS.append(msg)


try:
    import tkinter as tk
    r = tk.Tk()
    r.destroy()
except Exception as e:
    print(f"SKIP  no display ({e})\n\n0 failure(s)")
    sys.exit(0)

from tkinter import colorchooser, filedialog, messagebox  # noqa: E402
import BookForge as BF      # noqa: E402
# (UI Phase 11: Generate asks before it replaces earlier files; these builds replace their own, as
#  before - tests/test_output_overwrite.py checks the question)
BF.App._ask_replace = lambda self, paths, folder: "replace"
import bf_theme as th       # noqa: E402
import bf_edit              # noqa: E402
from pypdf import PdfReader  # noqa: E402
import logging  # noqa: E402
logging.getLogger("pypdf").setLevel(logging.ERROR)

# ---------------------------------------------------------------- the books
FILES = os.path.join(TMP, "files")
os.makedirs(FILES)
WORDS = ("the keeper walked along the harbour wall and counted every lamp before the storm came in from the grey sea "
         "while the gulls cried over the boats and the night watch kept the light").split()


def para(n, k=60, end="."):
    return " ".join(WORDS[(n * 7 + i * 3) % len(WORDS)] for i in range(k)).capitalize() + end


from PIL import Image, ImageDraw  # noqa: E402


FIXED_PICTURES = os.path.join(HERE, "fixtures_ui", "editor_pictures")


def picture(name, size, colour):
    """One of the book's pictures. The PNG files this made on the computer the 2.0.0 record was made on are kept in
    fixtures_ui/editor_pictures and used as they are: Pillow's PNG compression (zlib-ng) can give other bytes for the
    same picture on another processor, and the record has the pictures' bytes (the project file keeps them)."""
    p = os.path.join(FILES, name)
    fixed = os.path.join(FIXED_PICTURES, name)
    if os.path.exists(fixed):
        with open(fixed, "rb") as src, open(p, "wb") as dst:
            dst.write(src.read())
        return p
    im = Image.new("RGB", size, colour)
    d = ImageDraw.Draw(im)
    d.rectangle((10, 10, size[0] - 10, size[1] - 10), outline=(250, 250, 250), width=6)
    d.line((0, 0, size[0], size[1]), fill=(255, 220, 0), width=5)
    im.save(p)
    return p


PIC_SOURCE = picture("harbour.png", (480, 320), (30, 90, 140))
PIC_NEW = picture("lamp.png", (300, 420), (150, 60, 30))
PIC_OTHER = picture("gull.png", (400, 400), (40, 130, 70))
UNI = ("Mixed languages: Greek Ὁ λύχνος καίει, Russian Маяк светит, Chinese 灯塔的光, Arabic المنارة, "
       "accents café naïve Ångström, symbols © ± → ½ ∞, quotes “double” ‘single’ and an emoji \U0001F525.")
LONG = " ".join(para(i, 30) for i in range(100))       # one paragraph of about 3,000 words
POEM = ('<div class="poem"><p>The lamp is lit upon the hill,<br/>the boats come home and all is still,<br/>'
        'the gulls are gone, the wind is low.</p></div>')
BOOK = os.path.join(FILES, "The Lantern Keeper.html")
NAMES = ["The Beginning", "The Lamp", "The Long Night", "The Boats", "The Gulls", "Homecoming"]
with open(BOOK, "w", encoding="utf-8") as f:
    body = []
    for i, n in enumerate(NAMES):
        ps = [f"<p>{para(i * 9 + k)}</p>" for k in range(5)]
        if i == 0:
            ps.insert(2, f"<p>{UNI}</p>")
            ps.append(POEM)
        if i == 1:
            ps.insert(1, f'<p><img src="{os.path.basename(PIC_SOURCE)}" alt="The harbour"/></p>')
            ps.insert(3, "<hr/>")
        if i == 2:
            ps.insert(1, f"<p>{LONG}</p>")
        body.append(f"<h2>Chapter {i + 1}: {n}</h2>" + "".join(ps))
    f.write('<html><head><meta charset="utf-8"><title>The Lantern Keeper</title><meta name="author" content="A. '
            'Tester"></head><body>' + "".join(body) + "</body></html>")
BIG = os.path.join(FILES, "Many Chapters.txt")
with open(BIG, "w", encoding="utf-8") as f:
    f.write("".join(f"Chapter {i}\n\n" + "\n\n".join(para(i * 3 + k, 25) for k in range(2)) + "\n\n"
                    for i in range(1, 121)))

# ---------------------------------------------------------------- the window
SAID = []
for _k in ("showinfo", "showwarning", "showerror"):
    setattr(messagebox, _k, (lambda k: lambda *a, **kw: SAID.append((k,) + tuple(str(x) for x in a[:2])))(_k))
ASKED = []
messagebox.askyesno = lambda *a, **k: (ASKED.append(str(a[0]) if a else ""), True)[1]
messagebox.askyesnocancel = lambda *a, **k: False
CHOSEN = [""]
filedialog.askopenfilename = lambda *a, **k: CHOSEN[0]
filedialog.asksaveasfilename = lambda *a, **k: CHOSEN[0]
colorchooser.askcolor = lambda *a, **k: ((170, 51, 17), "#aa3311")

app = BF.App()
app._no_save = True
BUILD_LOG = []
_app_log = app.log


def _log(m):
    BUILD_LOG.append(str(m))
    _app_log(m)


app.log = _log                  # (what Generate says while it makes the files, to see which fonts it drew with)
FONT_LINE = re.compile(r"(Some characters aren't in the chosen font|Emoji: |Note: \d+ joined emoji|"
                       r"WARNING: \d+ character\(s\) aren't in any installed font)")
PDF_FONTS_USED = {}
app.geometry("1500x950+0+0")
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-600:])
EDIT = th.tab_index("edit")
ed = app.editor
txt = ed.txt


def pump(t=0.25):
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
    pump(0.3)


def widgets(w):
    out = [w]
    for c in w.winfo_children():
        out += widgets(c)
    return out


def button(label, root=None):
    """The button with these words (on the Book Editor step, or in a window)."""
    for w in widgets(root or app.pages[EDIT]):
        try:
            if w.winfo_class() == "TButton" and str(w.cget("text")).strip() == label:
                return w
        except tk.TclError:
            pass
    raise LookupError(label)


def press(label, root=None):
    b = button(label, root)
    if "disabled" in b.state():
        return False
    b.invoke()
    pump(0.08)
    return True


def combo(var):
    for w in widgets(app.pages[EDIT]):
        try:
            if w.winfo_class() == "TCombobox" and str(w.cget("textvariable")) == str(var):
                return w
        except tk.TclError:
            pass
    raise LookupError(var)


def choose(var, value):
    w = combo(var)
    w.set(BF.T(value))
    w.event_generate("<<ComboboxSelected>>")
    pump(0.08)


def row_of(kind, val):
    return ed.rows.index((kind, val))


def pick(kind, val):
    """Open a page or chapter by clicking its line in the pages & chapters list."""
    n = row_of(kind, val)
    ed.lst.selection_clear(0, "end")
    ed.lst.selection_set(n)
    ed.lst.event_generate("<<ListboxSelect>>")
    pump(0.15)


def line_with(word):
    for i in range(1, int(txt.index("end").split(".")[0])):
        if word in txt.get(f"{i}.0", f"{i}.end"):
            return i
    raise LookupError(word)


def select(a, b):
    txt.tag_remove("sel", "1.0", "end")
    txt.tag_add("sel", a, b)
    txt.mark_set("insert", b)
    pump(0.03)


def words(ln, first, n):
    """The range of n words starting at word number first on line ln."""
    s = txt.get(f"{ln}.0", f"{ln}.end")
    spans = [m.span() for m in re.finditer(r"\S+", s)]
    return f"{ln}.{spans[first][0]}", f"{ln}.{spans[first + n - 1][1]}"


def key(seq, **kw):
    txt.focus_force()
    pump(0.03)
    txt.event_generate(seq, **kw)
    pump(0.06)


def typed(s):
    """Type with the keyboard (key events, as a person types)."""
    txt.focus_force()
    pump(0.03)
    names = {" ": "space", "\n": "Return", ".": "period", ",": "comma", "'": "apostrophe", ":": "colon"}
    for ch in s:
        txt.event_generate("<KeyPress>", keysym=names.get(ch, ch))
        txt.event_generate("<KeyRelease>", keysym=names.get(ch, ch))
    pump(0.08)


def double_click(x, y):
    """A double-click on the text (what the text box's double-click binding is given)."""
    ed._double_click(type("Click", (), {"x": x, "y": y, "widget": txt, "x_root": 0, "y_root": 0})())
    pump(0.3)


def to_edit():
    app.shelf.select(EDIT)
    pump(0.25)


def read_source(path):
    CHOSEN[0] = path
    app.browse_source()
    CHOSEN[0] = ""
    idle()
    to_edit()


UIDS = {}


def norm(x):
    """Folders as <TMP>, the output folder's random name as out_*, and the chapters' random ids (new ones each time
    a book is read) as U1, U2... in the order the book lists them."""
    s = json.dumps(deep_tmp(x), ensure_ascii=False)
    s = re.sub(r"out_[a-z0-9_]{8}", "out_*", s)
    for u in re.findall(r'"uid": "([0-9a-f]{12})"', s):
        UIDS.setdefault(u, f"U{len(UIDS) + 1}")
    for u, v in UIDS.items():
        s = s.replace(u, v)
    return json.loads(s)


def project_parts():
    """The book as a project file keeps it, and the settings 2.0.0 saved (folders shown as <TMP>)."""
    p = os.path.join(TMP, "probe.bookforge")
    bf_edit.save_project(p, app.book, app.collect(), "x")
    UIDS.clear()
    with open(p, encoding="utf-8") as f:
        data = norm(json.load(f))
    os.remove(p)
    data["settings"].pop("out_dir", None)          # (a new folder for every case's book)
    return data["book"], data["settings"]


def shown():
    """The text box's own record of the page shown (paragraphs, styles, runs)."""
    return [[p.style, p.align, p.indent, p.space, p.label, [[t, sorted(f.items())] for t, f in p.runs],
             (p.block.kind, hashlib.md5(p.block.image or b"").hexdigest()[:10], p.block.image_name,
              p.block.img_width, p.block.align, p.block.img_place) if p.block is not None else None]
            for p in ed.read()]


def build():
    ed.commit()
    out = tempfile.mkdtemp(dir=TMP, prefix="out_")
    app.var("out_dir").set(out)
    for k in ("fmt_impose", "fmt_cover", "fmt_epub", "fmt_docx", "fmt_html", "fmt_txt"):
        app.var(k).set(False)
    app.var("fmt_pdf").set(True)
    app.var("open_when_done").set(False)
    BUILD_LOG.clear()
    app.build()
    idle()
    PDF_FONTS_USED["last"] = sorted({m for m in BUILD_LOG if FONT_LINE.match(m)})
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
    looks = [look(p) for p in rd.pages]
    sizes = sorted({(round(float(p.mediabox.width), 2), round(float(p.mediabox.height), 2)) for p in rd.pages})
    return {"pages": len(pages), "sizes": [list(x) for x in sizes],
            "text": hashlib.md5("\n".join(flat).encode("utf-8")).hexdigest(),
            "drawing": hashlib.md5("".join(looks).encode()).hexdigest(), "first": [t[:60] for t in flat[:4]]}


def md5(x):
    return hashlib.md5(json.dumps(x, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


STEP_NAMES = {"Layout step": "Page Design step", "Source tab": "Import Book step", "Layout tab": "Page Design step",
              "(Front & back)": "(Book Structure)"}


def said_now():
    out = []
    for item in SAID:
        s = " | ".join(item)
        for a, b in STEP_NAMES.items():
            s = s.replace(a, b)
        out.append(re.sub(r"out_[a-z0-9_]{8}", "out_*", at_tmp(s)))
    SAID.clear()
    return out


RESULTS = {}
TIMES = {}


def record(name, pdf=True, note=""):
    """The case's results (compared with 2.0.0's)."""
    book, settings = project_parts()
    status = str(ed.status.cget("text"))
    for a, b in STEP_NAMES.items():
        status = status.replace(a, b)
    res = {"book": md5(book), "shown": md5(norm(shown())), "title": ed.title_var.get(), "status": status,
           "said": said_now(), "asked": [re.sub(r"\s+", " ", a)[:80] for a in ASKED]}
    ASKED.clear()
    res["settings"] = settings
    if pdf:
        res["pdf"] = pdfsig(build())
        PDF_FONTS_USED[name] = PDF_FONTS_USED.pop("last", [])
    RESULTS[name] = res
    print(f"  ... {name}" + (f" ({note})" if note else "") + f"  [{time.time() - T0:.0f} s]", flush=True)


def fresh():
    read_source(BOOK)
    pick("ch", 0)


# ---------------------------------------------------------------- the cases
pump(0.5)
app.event_generate("<Motion>", warp=True, x=2, y=2)    # (the pointer in a corner, not resting on the page)
app.var("the_end").set(True)
app.var("include_images").set(True)
fresh()
record("00 the book, opened in the editor")

# character formats with the buttons
L = line_with(para(1)[:30])
for n, lab in enumerate(("B", "I", "U", "S", "x²", "x₂")):
    select(*words(L, n * 3, 2))
    press(lab)
select(*words(L, 20, 4))
press("B")
press("I")
record("01 B I U S x² x₂ with the buttons")

fresh()
L = line_with(para(2)[:30])
select(*words(L, 1, 3))
key("<Control-b>")
select(*words(L, 5, 3))
key("<Control-i>")
select(*words(L, 9, 3))
key("<Control-u>")
select(*words(L, 9, 3))
key("<Control-u>")                    # (pressed again: off)
record("02 Ctrl+B, Ctrl+I, Ctrl+U (twice: off)")

fresh()
L = line_with(para(3)[:30])
select(*words(L, 0, 6))
press("Colour")
select(*words(L, 2, 6))
press("B")
choose(ed.size_var, "18")
select(*words(L, 3, 2))
press("Clear")
record("03 Colour, then Clear on part of it")

fresh()
start = line_with(para(0)[:30])
for n, style in enumerate(("Heading", "Chapter subtitle", "Quotation", "List item", "Poetry line", "Section break",
                           "Author's note", "Normal text")):
    select(f"{start + n}.0", f"{start + n}.5")
    choose(ed.style_var, style)
record("04 every paragraph style from the list")

fresh()
L = line_with(para(4)[:30])
select(*words(L, 0, 5))
choose(ed.font_var, "EB Garamond")
select(*words(L, 6, 5))
choose(ed.font_var, "Cinzel")
choose(ed.size_var, "24")
select(*words(L, 12, 3))
choose(ed.size_var, "9")
select(*words(L, 12, 3))
choose(ed.size_var, "(default)")
record("05 fonts and sizes from the lists")

fresh()
start = line_with(para(0)[:30])
for n, lab in enumerate(("Left", "Centre", "Right", "Justify", "Auto")):
    txt.tag_remove("sel", "1.0", "end")
    txt.mark_set("insert", f"{start + n}.3")
    press(lab)
record("06 the five alignment buttons")

fresh()
start = line_with(para(0)[:30])
txt.tag_remove("sel", "1.0", "end")
txt.mark_set("insert", f"{start}.2")
press("Indent +")
press("Indent +")
press("Indent +")
press("Indent −")
txt.mark_set("insert", f"{start + 1}.2")
choose(ed.space_var, "12")
txt.mark_set("insert", f"{start + 2}.2")
choose(ed.space_var, "36")
txt.mark_set("insert", f"{start + 2}.2")
choose(ed.space_var, "0")
txt.mark_set("insert", f"{start + 3}.2")
choose(ed.space_var, "24")
record("07 Indent + / Indent −, Space above")

fresh()
L = line_with(para(1)[:30])
txt.tag_remove("sel", "1.0", "end")
txt.mark_set("insert", f"{L}.end")
press("Section break")
L2 = line_with(para(3)[:30])
txt.mark_set("insert", words(L2, 6, 1)[1])
press("Line break")
record("08 Section break and Line break")

fresh()
L = line_with(para(2)[:30])
txt.tag_remove("sel", "1.0", "end")
txt.mark_set("insert", f"{L}.0")
typed("Typed words. ")
txt.mark_set("insert", f"{L}.end")
typed("\nA new paragraph, typed")
txt.mark_set("insert", "insert-5c")
key("<KeyPress>", keysym="BackSpace")
key("<KeyPress>", keysym="Delete")
TYPED_OK = "Typed words." in txt.get(f"{L}.0", f"{L}.end")
record("09 typing: letters, Return, Backspace, Delete", note=f"typed: {TYPED_OK}")

fresh()
L = line_with(para(3)[:30])
app.clipboard_clear()
app.clipboard_append("Pasted from outside: " + UNI)
txt.tag_remove("sel", "1.0", "end")
txt.mark_set("insert", f"{L}.0")
key("<<Paste>>")
pick("ch", 1)
pick("ch", 0)
record("10 pasting Unicode text from outside")

fresh()
L = line_with(para(1)[:30])
select(*words(L, 0, 4))
press("B")
select(*words(L, 2, 4))
press("I")
select(*words(L, 0, 8))
key("<<Copy>>")
L3 = line_with(para(4)[:30])
txt.tag_remove("sel", "1.0", "end")
txt.mark_set("insert", f"{L3}.0")
key("<<Paste>>")
L5 = line_with(para(3)[:30])
select(*words(L5, 1, 5))
key("<<Cut>>")
txt.mark_set("insert", f"{L5}.end")
key("<<Paste>>")
record("11 copy, cut and paste formatted text in the editor")

fresh()
L = line_with(para(2)[:30])
for n, lab in enumerate(("B", "I", "U")):
    select(*words(L, n * 4, 3))
    press(lab)
press("Undo")
press("Undo")
press("Redo")
select(*words(L, 20, 2))
press("S")
key("<Control-z>")
key("<Control-z>")
key("<Control-y>")
record("12 Undo and Redo (buttons and keys)")

fresh()
pick("ch", 1)          # (not chapter 1: Tk 8.6.14's search without Match capitals crashes on its emoji - see the report)
press("Find & replace")
fw = ed.find_win
fv, rv = ed.find_funcs[0], ed.find_funcs[1]
fv.set("keeper")
rv.set("warden")
press("Find next", fw)
press("Replace", fw)
press("Find next", fw)
fv.set("Lamp")
rv.set("LANTERN")
for w in widgets(fw):
    if w.winfo_class() == "TCheckbutton":
        w.invoke()                          # Match capitals
press("Replace all", fw)
fv.set("the")
rv.set("THE")
for w in widgets(fw):
    if w.winfo_class() == "TCheckbutton":
        w.invoke()                          # (off again)
press("Replace all", fw)
FIND_SAID = " ".join(str(w.cget("text")) for w in widgets(fw) if w.winfo_class() == "TLabel")
fw.destroy()
record("13 Find & replace: Find next, Replace, Replace all, Match capitals", note=FIND_SAID.strip())

fresh()
ent = next(w for w in widgets(app.pages[EDIT]) if w.winfo_class() == "TEntry" and
           str(w.cget("textvariable")) == str(ed.title_var))
ent.delete(0, "end")
ent.insert(0, "Chapter 1: A New Beginning — «Ünïcødé»")
pick("ch", 2)
record("14 the chapter title box")

fresh()
pick("ch", 1)
press("Add chapter")
typed(" more")
pick("ch", 2)
press("Move up")
press("Move up")
press("Move down")
pick("ch", 4)
press("Delete chapter")
record("15 Add chapter, Move up, Move down, Delete chapter")

fresh()
L = line_with(para(0)[:30])
select(*words(L, 0, 3))
press("B")
pick("ch", 2)
L = line_with(LONG[:30])
txt.mark_set("insert", f"{L}.0+12000c")
typed(" INSERTED ")
select(f"{L}.0+15000c", f"{L}.0+15300c")
press("I")
pick("sec", "dedication")
typed("For the night watch")
pick("ch", 5)
pick("ch", 0)
record("16 edits kept when moving between chapters and pages (the long paragraph too)")

fresh()
pick("sec", "title")
select("1.0", "1.end")
press("I")
pick("sec", "dedication")
txt.delete("1.0", "end")
typed("For Ada, who kept the light")
select("1.0", "1.end")
press("B")
pick("sec", "note")
typed("An extra page before the story.")
CHOSEN[0] = PIC_NEW
press("Insert picture...")
CHOSEN[0] = ""
pick("sec", "contents")
txt.mark_set("insert", "1.0")
typed("Opening: ")
pick("sec", "the_end")
select("1.0", "1.end")
press("U")
pick("sec", "end_matter")
typed("Afterword: thank you for reading.")
pick("sec", "notes_page")
typed(" Write here.")
pick("sec", "blurb")
typed("A story of the sea and the light.")
pick("ch", 0)
record("17 every front and back page edited")

pick("sec", "dedication")
press("Back to automatic")
pick("sec", "contents")
press("Back to automatic")
record("18 Back to automatic (dedication, contents)")

fresh()
L = line_with(para(2)[:30])
txt.tag_remove("sel", "1.0", "end")
txt.mark_set("insert", f"{L}.end")
CHOSEN[0] = PIC_NEW
press("Insert picture...")
CHOSEN[0] = ""
record("19 a picture inserted with Insert picture...")
ln = next(i for i in range(1, int(txt.index("end").split(".")[0])) if ed._is_pic_line(i))
txt.see(f"{ln}.0")
pump(0.1)
bx = txt.bbox(f"{ln}.0")
double_click(bx[0] + 3, bx[1] + 3)
pump(0.3)
pw = ed.picture_win
for w in widgets(pw):
    cls = w.winfo_class()
    if cls == "TCheckbutton" and str(w.cget("text")) == "Automatic":
        w.invoke()
for w in widgets(pw):
    cls = w.winfo_class()
    if cls == "TSpinbox":
        w.delete(0, "end")
        w.insert(0, "45")
    elif cls == "TCombobox":
        w.set(BF.T("Right"))
        w.event_generate("<<ComboboxSelected>>")
    elif cls == "TRadiobutton" and str(w.cget("value")) == "In the text":
        w.invoke()
press("OK", pw)
record("20 the picture's settings: 45 %, right, in the text")
ln = next(i for i in range(1, int(txt.index("end").split(".")[0])) if ed._is_pic_line(i))
bx = txt.bbox(f"{ln}.0")
double_click(bx[0] + 3, bx[1] + 3)
pump(0.3)
pw = ed.picture_win
for w in widgets(pw):
    if w.winfo_class() == "TRadiobutton" and str(w.cget("value")) == "On a page of its own":
        w.invoke()
CHOSEN[0] = PIC_OTHER
press("Replace picture...", pw)
CHOSEN[0] = ""
press("OK", pw)
record("21 the picture replaced and put on a page of its own")
pick("ch", 1)                                   # the source's own picture
ln = next(i for i in range(1, int(txt.index("end").split(".")[0])) if ed._is_pic_line(i))
bx = txt.bbox(f"{ln}.0")
double_click(bx[0] + 3, bx[1] + 3)
pump(0.3)
press("Remove picture", ed.picture_win)
pick("ch", 0)
record("22 the source's picture removed")

fresh()
L = line_with(para(1)[:30])
select(*words(L, 0, 5))
press("B")
choose(ed.style_var, "Quotation")
pick("sec", "dedication")
typed("Kept in the project")
pick("ch", 2)
PROJ = os.path.join(TMP, "My Lantern.bookforge")
CHOSEN[0] = PROJ
press("Save project...")
CHOSEN[0] = ""
pump(0.3)
record("23 a project saved with Save project...", pdf=True)
before = RESULTS["23 a project saved with Save project..."]
read_source(BIG)
CHOSEN[0] = PROJ
press("Open project...")
CHOSEN[0] = ""
idle()
to_edit()
pick("ch", 0)
record("24 another book read, then the project opened with Open project...")
check(RESULTS["24 another book read, then the project opened with Open project..."]["book"] == before["book"],
      "the project opened again holds the same book as when it was saved")

fresh()
L = line_with(para(4)[:30])
select(*words(L, 0, 3))
press("U")
CHOSEN[0] = os.path.join(TMP, "Keys.bookforge")
key("<Control-s>")
CHOSEN[0] = ""
CTRL_S = os.path.exists(os.path.join(TMP, "Keys.bookforge"))
key("<Control-f>")
CTRL_F = getattr(ed, "find_win", None) is not None and ed.find_win.winfo_exists()
ed.find_win.destroy() if CTRL_F else None
key("<Control-h>")
CTRL_H = getattr(ed, "find_win", None) is not None and ed.find_win.winfo_exists()
ed.find_win.destroy() if CTRL_H else None
select(*words(L, 5, 3))
press("I")
key(f"<Control-Key-{th.tab_index('lay') + 1}>")
LEFT = th.TABS[app.cur_page][0]
to_edit()
record("25 Ctrl+S, Ctrl+F, Ctrl+H; leaving with Ctrl+5 and coming back",
       note=f"saved {CTRL_S}, find {CTRL_F}/{CTRL_H}, left to {LEFT}")

fresh()
pick("ch", 3)
press("Preview this chapter")
t0 = time.time()
while time.time() - t0 < 120 and not (getattr(app, "preview_win", None) is not None and app.preview_win.alive()
                                      and getattr(app.preview_win, "i", 0) > 0):
    pump(0.2)
idle()
PREVIEW_AT = app.preview_win.i if getattr(app, "preview_win", None) is not None and app.preview_win.alive() else None
RESULTS["26 Preview this chapter"] = {"preview page": PREVIEW_AT, "said": said_now()}
print(f"  ... 26 Preview this chapter (page {PREVIEW_AT})", flush=True)
if getattr(app, "preview_win", None) is not None and app.preview_win.alive():
    app.preview_win.close()
    pump(0.2)

read_source(BIG)
n_ch = len(ed.chapter_rows())
pick("ch", 99)
L = 1
typed("Chapter one hundred, edited. ")
select("1.0", "1.12")
press("B")
pick("ch", 118)
press("Move up")
pick("ch", 5)
record("27 a book of 120 chapters: chapter 100 edited, chapter 119 moved", note=f"{n_ch} chapters listed")

check(not errors, "no errors in the window during the cases" + ("" if not errors else ": " + errors[0][-300:]))

# ---------------------------------------------------------------- record, or compare with 2.0.0
PDF_FONTS_USED.pop("last", None)
if os.environ.get("BF_RECORD_PDF_FONTS"):
    with open(os.environ["BF_RECORD_PDF_FONTS"], "w", encoding="utf-8") as f:
        json.dump(PDF_FONTS_USED, f, ensure_ascii=False, indent=1, sort_keys=True)
    print(f"recorded the fonts of {len(PDF_FONTS_USED)} cases' PDFs in {os.environ['BF_RECORD_PDF_FONTS']}")
if RECORD:
    with open(RECORD, "w", encoding="utf-8") as f:
        json.dump(RESULTS, f, ensure_ascii=False, indent=1)
    print(f"\nrecorded {len(RESULTS)} cases in {RECORD}")
    app.destroy()
    sys.exit(0)

with open(EXPECTED, encoding="utf-8") as f:
    WANT = json.load(f)
WANT_FONTS = {}
if os.path.exists(PDF_FONTS):
    with open(PDF_FONTS, encoding="utf-8") as f:
        WANT_FONTS = json.load(f)
check(sorted(WANT) == sorted(RESULTS), f"the same {len(WANT)} cases as the 2.0.0 record")
for name in sorted(WANT):
    a, b = WANT[name], RESULTS.get(name, {})
    if "settings" in a:                     # (only the settings 2.0.0 had)
        b = dict(b)
        b["settings"] = {k: v for k, v in (b.get("settings") or {}).items() if k in a["settings"]}
    diff = [k for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)]
    if "pdf" in diff and name in WANT_FONTS and PDF_FONTS_USED.get(name) != WANT_FONTS[name] and a.get("pdf"):
        # other fonts for the letters BookForge's fonts don't have: the same PDF made, its page sizes checked, its
        # text and drawing not compared
        pa, pb = a["pdf"], b.get("pdf") or {}
        check(bool(pb) and pb.get("sizes") == pa["sizes"],
              f"{name}: the Print PDF is made, with the same page size as 2.0.0's")
        print(f"SKIP  {name}: the printed pages aren't compared with 2.0.0's - this computer draws the letters "
              f"BookForge's fonts don't have (Chinese, Arabic, emoji...) with other fonts than the computer the record "
              f"was made on (here: {'; '.join(PDF_FONTS_USED.get(name) or ['none needed'])[:200]})", flush=True)
        diff.remove("pdf")
    check(not diff, f"{name}: the same as 2.0.0" + (f" (differs: {', '.join(diff)})" if diff else ""))
    for k in diff[:3]:
        print(f"      2.0.0: {str(a.get(k))[:300]}\n      now:   {str(b.get(k))[:300]}")

if not NEW:
    print(f"\n{len(FAILS)} failure(s)")
    sys.exit(1 if FAILS else 0)

# ================================================================ the new screen's own checks
import bf_matter                 # noqa: E402
import bf_ui_shell as shell      # noqa: E402
print("\n== the new screen")
with open(CONTROLS, encoding="utf-8") as f:
    WAS = json.load(f)
sc = shell.scaling(app)
app.geometry("1600x1000+0+0")
pump(0.5)
INV = os.path.join(FILES, "book.txt")          # (the book 2.0.0's controls were listed with)
with open(INV, "w", encoding="utf-8") as f:
    f.write("".join(f"Chapter {i}\n\n" + "\n\n".join(f"Words of paragraph {p} in chapter {i}." for p in range(4)) +
                    "\n\n" for i in range(1, 4)))
app.var("include_images").set(False)
read_source(INV)
for _k in list(app.book.matter):          # (pages edited in the cases above are kept with any book: not these)
    app.clear_section(_k)
app.book.toc = []
for _k in ("note_text", "blurb"):          # (and the words they gave the extra front page and the back cover)
    app.texts[_k].delete("1.0", "end")
app.texts["dedication"].delete("1.0", "end")
app.texts["dedication"].insert("1.0", "For you")
pump(0.3)
to_edit()


def controls_now():
    out = []
    for w in widgets(app.pages[EDIT]):
        cls = w.winfo_class()
        try:
            if cls == "TButton":
                out.append(("button", str(w.cget("text")), "disabled" not in w.state()))
            elif cls == "TCombobox":
                tv = str(w.cget("textvariable"))
                out.append(("combo", next((k for k, v in vars(ed).items() if isinstance(v, tk.Variable) and str(v) == tv),
                                          tv), None))
            elif cls == "TEntry":
                tv = str(w.cget("textvariable"))
                out.append(("entry", next((k for k, v in vars(ed).items() if isinstance(v, tk.Variable) and str(v) == tv),
                                          tv), None))
            elif cls == "Text":
                out.append(("text", None, None))
        except tk.TclError:
            pass
    return out


def combo_values(var):
    return [str(x) for x in combo(var).cget("values")]


for page, go in (("chapter", lambda: pick("ch", 0)), ("dedication", lambda: pick("sec", "dedication")),
                 ("contents", lambda: pick("sec", "contents"))):
    go()
    now = controls_now()
    want = [(c["kind"], c.get("text") or c.get("var"), c.get("on")) for c in WAS["pages"][page]["controls"]]
    missing = [c for c in want if c not in now]
    check(not missing, f"{page}: every 2.0.0 control is on the step, enabled as in 2.0.0 ({len(want)})" +
          (f" - not: {missing}" if missing else ""))
    extra = sorted({c[1] for c in now if (c[0], c[1]) not in {(w[0], w[1]) for w in want}})
    # (UI Phase 10: in Guided mode the step's guidance under the heading has a "Next: Print & Export" button)
    check(set(extra) <= {"find_var", "Find a page or chapter", "Go to Import Book", "Open project...", "Start writing",
                         "Go to Book Details", "Go to Book Structure", "Go to Print & Export", "Add chapter", "",
                         "Next: Print & Export",
                         "New page before"},              # (2.5.0 Phase 7: a flow fix, Robert asked - issue #11)
          f"{page}: the only new controls are the list's search, the empty page's buttons, (Guided) the step "
          f"guidance's Next button and (2.5.0) New page before ({extra})")
    for c in WAS["pages"][page]["controls"]:
        if c["kind"] == "combo" and c["var"] != "font_var":
            check(combo_values(getattr(ed, c["var"])) == c["values"],
                  f"{page}: the {c['var'].replace('_var', '')} list has 2.0.0's choices, in order")
    lines = [[it[0], str(it[1]), ed._item_text(it).strip()] for it in ed.rows]
    check(lines == WAS["pages"][page]["rows"], f"{page}: the list has 2.0.0's lines (front pages, chapters, back pages)"
          + ("" if lines == WAS["pages"][page]["rows"] else f" - {[x for x in lines if x not in WAS['pages'][page]['rows']]}"))
    check(str(ed.status.cget("text")) == WAS["pages"][page]["status"], f"{page}: the status line as in 2.0.0")
fonts = combo_values(ed.font_var)
check(fonts[:4] == WAS["pages"]["chapter"]["controls"][[c.get("var") for c in WAS["pages"]["chapter"]["controls"]]
                                                       .index("font_var")]["values"][:4] and len(fonts) > 15,
      f"the font list as in 2.0.0 ((default font), the built-in fonts, then every font: {len(fonts)})")
check(set(WAS["txt_bindings"]) <= set(txt.bind()), "the text box keeps all of 2.0.0's keys (Ctrl+B/I/U/Z/Y/F/H, "
                                                   "clipboard, double-click...)")
check(set(WAS["app_bindings"]) <= set(app.bind_all()), "the window keeps 2.0.0's shortcuts (Ctrl+S, Ctrl+1-7, "
                                                       "Ctrl+Tab)")
ed.find_window()
pump(0.2)
fd = [(w.winfo_class(), str(w.cget("text")) if w.winfo_class() in ("TButton", "TCheckbutton") else "")
      for w in widgets(ed.find_win) if w.winfo_class() in ("TButton", "TCheckbutton", "TEntry")]
check(fd == [("TEntry", ""), ("TEntry", ""), ("TCheckbutton", "Match capitals"), ("TButton", "Find next"),
             ("TButton", "Replace"), ("TButton", "Replace all")], "Find & replace: 2.0.0's window")
ed.find_win.destroy()
check(isinstance(txt, tk.Text) and txt.tag_cget("st|quote", "lmargin1") != "" and txt.tag_cget("f_u", "underline"),
      "the page is 2.0.0's rich-text box (a Tk text box with the same formatting marks)")

# ---- the list of pages and chapters
pick("ch", 0)
heads = [r for r in ed.lst.rows if r.get("head")]
check([h["text"] for h in heads] == ["FRONT PAGES", "CHAPTERS", "BACK PAGES"] and heads[1]["count"] == 3,
      "the list's headings: FRONT PAGES, CHAPTERS · 3, BACK PAGES")
listed = [it[1] for it in ed.rows if it[0] == "sec"]
check(listed == [k for k in bf_matter.FRONT + bf_matter.BACK if ed._listed(k)],
      f"every front and back page the book has is listed, in order ({len(listed)})")
notes = {it[1]: ed.lst.rows[n].get("note") for n, it in enumerate(ed.rows) if it[0] == "sec"}
check(notes.get("note") == "empty" and notes.get("blurb") == "cover" and notes.get("notes_page") == "off",
      f"each page's note: empty, cover, off ({notes.get('note')}, {notes.get('blurb')}, {notes.get('notes_page')})")
ed.lst.update_idletasks()
y_head = ed.lst.ys[row_of("head", "CHAPTERS")] + 4
ed.lst.event_generate("<Button-1>", x=40, y=int(y_head - ed.lst.canvasy(0)))
pump(0.1)
check(ed.cur == 0 and ed.sec is None, "clicking a heading opens nothing")
n2 = row_of("ch", 1)
ed.lst.see(n2)
pump(0.1)
ed.lst.event_generate("<Button-1>", x=40, y=int(ed.lst.ys[n2] + 6 - ed.lst.canvasy(0)))
pump(0.2)
check(ed.cur == 1, "clicking a chapter opens it")
ed.lst.focus_set()
ed.lst.event_generate("<Down>")
pump(0.2)
check(ed.cur == 2, "the Down key opens the next chapter")
ed.lst.event_generate("<Down>")
pump(0.2)
check(ed.sec == bf_matter.BACK[0] or ed.sec == [it[1] for it in ed.rows if it[0] == "sec" and it[1] in bf_matter.BACK][0],
      f"Down goes over the BACK PAGES heading to the first back page ({ed.sec})")
ed.lst.event_generate("<Home>")
pump(0.2)
check(ed.sec == "title", "Home opens the first line (the title page)")
ed.lst.event_generate("<End>")
pump(0.2)
check(ed.sec == listed[-1], "End opens the last line")
check(not ed.find_entry.winfo_manager(), "the list's search box is hidden until it's needed")
ed.search_btn.invoke()
pump(0.1)
check(bool(ed.find_entry.winfo_manager()), "the search button shows the search box")
ed.find_var.set("chapter 3")
pump(0.2)
check(ed.lst.active == row_of("ch", 2) and ed.sec == listed[-1],
      "typing finds the line (marked, not opened yet)")
ed.find_entry.event_generate("<Return>")
pump(0.2)
check(ed.cur == 2 and ed.sec is None, "Enter opens it")
ed.find_entry.event_generate("<Escape>")
pump(0.1)
check(not ed.find_entry.winfo_manager() and ed.find_var.get() == "", "Escape clears and hides the search box")

app.shelf.select(th.tab_index("lay"))
pump(0.2)
app.edit_chapter(id(app.book.chapters[1]))          # (the preview's Edit this chapter)
pump(0.3)
check(th.TABS[app.cur_page][0] == "edit" and ed.cur == 1 and ed.sec is None,
      "Edit this chapter (in the preview) opens the editor at that chapter")

# ---- the two panes
w0 = ed.nav.winfo_width()
ed.pane.sash_place(0, int(400 * sc), 1)
pump(0.2)
ed.pane.event_generate("<ButtonRelease-1>")
pump(0.2)
w1 = ed.nav.winfo_width()
check(abs(w1 - int(400 * sc)) < 30 and w1 > w0 + 50, f"the line between the list and the editor can be dragged "
                                                      f"({w0} -> {w1} px)")
ed.pane.sash_place(0, 40, 1)
pump(0.2)
check(ed.nav.winfo_width() >= int(185 * sc), f"the list can't be made too narrow ({ed.nav.winfo_width()} px)")
ed.pane.sash_place(0, int(330 * sc), 1)
pump(0.2)
ed._remember_width()

# ---- the heading, the title bar, the status line
pick("ch", 1)
check(ed.prev_btn.master is app.pages[EDIT].head_right and str(ed.prev_btn.cget("text")) == "Preview this chapter",
      "Preview this chapter is in the step's heading")
check(app.edit_pill.text == BF.T("Chapter 2 of 3") if hasattr(app.edit_pill, "text") else True,
      "the heading's pill names the chapter shown")
check(str(ed.title_lab.cget("text")) == "Chapter title" and not ed.auto_btn.winfo_manager() and
      not ed.sec_hint.winfo_manager(), "a chapter: Chapter title (no Back to automatic, no page note)")
pick("sec", "dedication")
check(str(ed.prev_btn.cget("text")) == "Preview the book" and bool(ed.auto_btn.winfo_manager()) and
      "disabled" in ed.auto_btn.state() and bool(ed.sec_hint.winfo_manager()),
      "a front page: Preview the book, Back to automatic (only when changed), what the page is")
pill = getattr(app.edit_pill, "text", "")
check(not pill or "Dedication" in pill, f"the heading's pill names the page shown ({pill})")
check("Book page" in str(ed.info.cget("text")) and "8.5 × 11 in" in str(ed.info.cget("text")),
      f"the status line says the book's page size ({ed.info.cget('text')})")
app.var("page_size").set("Trade Paperback (6 x 9 in)")
pump(0.6)
check("6 × 9 in" in str(ed.info.cget("text")), "... and follows Page Design")
app.var("page_size").set("Letter (8.5 x 11 in)")
pump(0.4)

# ---- empty pages
app.texts["dedication"].delete("1.0", "end")
pick("sec", "title")
pick("sec", "dedication")
check(ed._empty_kind_shown == "empty_page" and ed.empty.winfo_manager() == "place" and
      str(ed.empty_title.cget("text")) == "This page is empty", "an empty page (dedication): This page is empty")
check(str(ed.empty_go.cget("text")) == "Start writing" and str(ed.empty_alt.cget("text")) == "Go to Book Details",
      "... with Start writing, and Go to Book Details (where the dedication's words are)")
check(all("disabled" not in button(b).state() for b in ("B", "Indent +", "Undo", "Find & replace", "Add chapter")),
      "... and nothing else is turned off while it shows")
ed.empty_go.invoke()
pump(0.1)
check(not ed.empty.winfo_manager() and app.focus_get() is txt, "Start writing: the text box, ready to type in")
pick("sec", "note")
check(ed._empty_kind_shown == "empty_page", "another empty page shows the help again")
typed("A")
check(not ed.empty.winfo_manager() and txt.get("1.0", "end-1c").startswith("A"),
      "typing on the empty page's help goes to the text box")
pick("sec", "dedication")
ed.empty.event_generate("<Button-1>", x=10, y=10)
pump(0.1)
check(not ed.empty.winfo_manager(), "a click on the empty page goes to the text box")
pick("ch", 0)
check(not ed.empty.winfo_manager(), "a chapter with text: no help over it")
pick("sec", "note")
txt.delete("1.0", "end")
pick("sec", "dedication")
ed.empty_alt.invoke()
pump(0.3)
check(th.TABS[app.cur_page][0] == "info", "Go to Book Details opens Book Details")
to_edit()
for _ in range(3):
    pick("ch", 0)
    press("Delete chapter")
check(not ed.chapters() and ed._empty_kind_shown == "no_chapters" and
      str(ed.empty_go.cget("text")) == "Add chapter", "no chapters left: This book has no chapters, with Add chapter")
ed.empty_go.invoke()
pump(0.3)
check(len(ed.chapters()) == 1 and ed.cur == 0 and not ed.empty.winfo_manager(), "... which adds one and opens it")
PDF = os.path.join(FILES, "Scan.pdf")
Image.new("RGB", (600, 800), (250, 250, 250)).save(PDF)
read_source(PDF)
check(getattr(app.book, "fixed_pdf", "") and ed._empty_kind_shown == "fixed" and
      "printed as it is" in str(ed.empty_title.cget("text")), "a PDF printed as it is: says there is no text to edit")

# ---- other theme, other window sizes
app.var("include_images").set(True)
read_source(BOOK)
pick("ch", 1)
L = line_with(para(9)[:20])
select(*words(L, 0, 2))
press("B")
before = shown()
wide = app._ed_nav_w
app._rebuild(not app.dark)
pump(0.8)
to_edit()
ed, txt = app.editor, app.editor.txt
check(ed.cur == 1 and shown() == before, "the other theme: the same chapter, with the edit")
check(abs(ed.nav.winfo_width() - wide) < 20, f"... and the list keeps the width it was given ({wide} px)")
check("1 picture" in str(ed.info.cget("text")), f"the status line counts the pictures ({ed.info.cget('text')})")


def bars_ok():
    """No toolbar control is cut off; how many rows each toolbar line takes; the page's height."""
    cut, rows = [], []
    for bar in ed._bar_frames:
        W = bar.winfo_width()
        ys = set()
        for w in bar.place_slaves():
            if w.winfo_x() + w.winfo_width() > W + 1:
                cut.append(str(w.cget("text")) if w.winfo_class() == "TButton" else w.winfo_class())
            ys.add(w.winfo_y() // 8)
        rows.append(len({round(y / 3) for y in ys}))
    return cut, rows, ed.txt.winfo_height(), ed.paper.winfo_width(), ed.desk.winfo_width()


for geo in ("1600x1000", "1366x768", "1100x700", "2200x1300"):
    app.geometry(geo + "+0+0")
    pump(0.8)
    cut, rows, th_, pw_, dw = bars_ok()
    check(not cut and th_ >= int(110 * sc) and pw_ <= dw,
          f"{geo}: no toolbar control cut off ({rows} rows), the page {pw_} px wide and {th_} px tall")
    if geo == "1600x1000":
        check(rows == [1, 1], f"1600x1000: the toolbar takes two rows ({rows})")
    if geo == "2200x1300":
        check(pw_ <= int(BF.BookEditor.PAPER_W * sc) + 2 and abs((dw - pw_) / 2 - ed.paper.winfo_x()) < 20,
              f"a wide window: the page keeps a reading width ({pw_} px), in the middle")
app.geometry("1600x1000+0+0")
pump(0.5)
read_source(BIG)
lst = ed.lst
top = lst.yview()[0]
lst.event_generate("<MouseWheel>", delta=-240) if sys.platform == "win32" else app._wheel(
    type("W", (), {"widget": lst, "delta": -240})())
pump(0.2)
check(lst.yview()[0] > top, "the mouse wheel over the list scrolls the list")
check(not errors, "no errors in the window" + ("" if not errors else ": " + errors[0][-300:]))
print(f"\n{len(FAILS)} failure(s)")
app.destroy()
sys.exit(1 if FAILS else 0)
