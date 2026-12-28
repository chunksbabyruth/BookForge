"""UI redesign, Phase 3 (Import Book): every way of importing a book gives exactly the book BookForge 2.0.0 gave.

Each case is done through the window's own controls, as a person would:
- Browse... (the file dialog answered);
- the path box and Re-read source;
- the paste box;
- the two PDF modes;
- every source cleanup check box, ticked and unticked one at a time;
- the section-break markers box and the "symbols only" check box;
- pictures, the source's own look (fonts, sizes, colours, alignment);
- the error messages (missing file, empty paste box, a damaged EPUB, a file type BookForge reads as text);
- Re-read source with edits (asks first; No keeps the book).

(One message isn't 2.0.0's any more: a damaged EPUB is told in plain words, not "File is not a zip file" - 2026-12-25.
 And the plain text's book is another since 2026-12-28: its poem keeps its four lines, so "keep line breaks" has nothing left to change
 in it, and its contents list isn't kept with the text before chapter 1 when contents lists are left out. "python-docx" and "anonymous"
 in the Word and PDF samples aren't their author, and the Markdown sample's title is its first heading, not the file's name.)

Each case's book (every chapter, block, picture and setting that was used) and messages are compared with the record
made by running these same cases in the 2.0.0 window (tests/fixtures_ui/import_expected_2.0.0.json). The step names
in messages are compared after the approved D-2 renaming. Each cleanup case also checks that the option really
changes the book (so the test files exercise it).

The new screen's own checks (the summary shows only real data, the paste workspace, narrow windows, both themes,
projects keep the source settings) run after the comparison.

Run:    python tests/test_ui_import.py                      (needs a display; skips without one)
Record: python tests/test_ui_import.py --app DIR --record OUT.json   (DIR: a BookForge 2.0.0 copy)"""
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
TMP = tempfile.mkdtemp(prefix="bf_import_")
TMP_FORMS = sorted({TMP, os.path.realpath(TMP), os.path.abspath(TMP)}, key=len, reverse=True)


def at_tmp(t):
    """The test folder as <TMP>, and its paths with / on every system (the 2.0.0 records were made on Linux)."""
    for d in TMP_FORMS:
        t = t.replace(d, "<TMP>")
    return re.sub(r"<TMP>[^\n\"'|]*", lambda m: m.group(0).replace("\\", "/"), t)


os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
EXPECTED = os.path.join(HERE, "fixtures_ui", "import_expected_2.0.0.json")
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
import bf_theme as th       # noqa: E402
import bf_keepfmt           # noqa: E402
# The 2.0.0 record was made on a computer without Courier New, so the kept "Courier New" words use the built-in
# Courier. Windows and macOS have Courier New, and kept formatting rightly uses it there: the test sets aside that
# installed font so the books are compared with the record as made.
bf_keepfmt.usable_face("Times")                     # (reads the installed fonts' names)
bf_keepfmt._fams.pop("couriernew", None)

# ---------------------------------------------------------------- the test files (made here, nothing of anyone's)
F = os.path.join(TMP, "files")
os.makedirs(F)


FIXED_PICTURES = os.path.join(HERE, "fixtures_ui", "import_pictures")


def png(path, colour, size=(240, 160)):
    """A one-colour picture. The PNG files this made on the computer the 2.0.0 record was made on are kept in
    fixtures_ui/import_pictures and used as they are: Pillow's PNG compression can give other bytes for the same
    picture on another computer (Windows), and the record has the pictures' bytes."""
    fixed = os.path.join(FIXED_PICTURES, os.path.basename(path))
    if os.path.exists(fixed):
        with open(fixed, "rb") as src, open(path, "wb") as dst:
            dst.write(src.read())
        return path
    from PIL import Image
    Image.new("RGB", size, colour).save(path)
    return path


def words(seed, n):
    w = ("lantern harbour quiet morning keeper letter river window evening bridge garden winter stone light "
         "shadow tide salt rope gull wave anchor").split()
    return " ".join(w[(seed * 7 + i * 3) % len(w)] for i in range(n)).capitalize() + "."


def para(seed, n=3):
    return " ".join(words(seed + k, 9) for k in range(n))


PIC = png(os.path.join(F, "pic.png"), (40, 110, 120))
COVER = png(os.path.join(F, "cover.png"), (90, 40, 30), (300, 450))

# rich.txt: Gutenberg header and footer, a contents list, text before chapter 1, an empty chapter, a poem with
# line breaks, listed markers (* * *, §, ~~~, oOo, xXx), a symbols-only line not in the list (+-+-+), and •••
gut = ("The Project Gutenberg eBook of The Harbour Lights\n\nThis ebook is for the use of anyone anywhere in the "
       "United States and most other parts of the world at no cost.\n\n*** START OF THE PROJECT GUTENBERG EBOOK THE "
       "HARBOUR LIGHTS ***\n\n")
body = ("THE HARBOUR LIGHTS\n\nA short note before the story begins, written by the editor of this edition.\n\n"
        "CONTENTS\n\nChapter 1\nChapter 2\nChapter 3\nChapter 4\n\n"
        "Chapter 1\n\n" + para(1) + "\n\n* * *\n\n" + para(2) + "\n\nThe wind came down the hill,\nAnd rattled "
        "every pane,\nThe lamps burned low until\nThe morning came again.\n\n§\n\n" + para(3) + "\n\n"
        "Chapter 2\n\n" + para(4) + "\n\n•••\n\n" + para(5) + "\n\n~~~\n\n" + para(6) + "\n\n+-+-+\n\n" + para(7) +
        "\n\noOo\n\n" + para(9) + "\n\nxXx\n\n" + para(10) +
        "\n\nChapter 3\n\nChapter 4\n\n" + para(8) + "\n\n")
gut_end = ("*** END OF THE PROJECT GUTENBERG EBOOK THE HARBOUR LIGHTS ***\n\nUpdated editions will replace the "
           "previous one.\n")
RICH_TXT = os.path.join(F, "rich.txt")
open(RICH_TXT, "w", encoding="utf-8").write(gut + body + gut_end)


# rich.epub: a cover page, the contents page in the reading order, text before chapter 1, styled words and a
# centred line, a picture, markers, an empty chapter
def xhtml(title, inner):
    return (f'<?xml version="1.0" encoding="utf-8"?><html xmlns="http://www.w3.org/1999/xhtml"><head><title>{title}'
            f'</title></head><body>{inner}</body></html>')


RICH_EPUB = os.path.join(F, "rich.epub")
pages = [("cover", xhtml("Cover", '<div><img src="cover.png" alt="cover"/></div>')),
         ("nav", xhtml("Contents", '<nav xmlns:epub="http://www.idpf.org/2007/ops" epub:type="toc"><h1>Contents</h1>'
                                   '<ol>' + "".join(f'<li><a href="c{i}.xhtml">Chapter {i}</a></li>' for i in range(1, 5))
                       + '</ol></nav>')),
         ("front", xhtml("Note", f"<p>{para(10)}</p><p>{para(11)}</p>")),
         ("c1", xhtml("Chapter 1", f'<h1>Chapter 1</h1><p>{para(12)} <span style="color:#b00000;font-size:150%">'
                                   f'Red large words</span> and <span style="font-family:Courier New">typewriter</span>'
                                   f'.</p><p style="text-align:center">A centred line.</p><p>* * *</p><p>{para(13)}</p>')),
         ("c2", xhtml("Chapter 2", f'<h1>Chapter 2</h1><p>{para(14)}</p><p><img src="pic.png" alt="a picture"/></p>'
                                   f'<p>§</p><p>{para(15)}</p>')),
         ("c3", xhtml("Chapter 3", "<h1>Chapter 3</h1>")),
         ("c4", xhtml("Chapter 4", f"<h1>Chapter 4</h1><p>{para(16)}</p><p>{para(17)}</p>"))]
with zipfile.ZipFile(RICH_EPUB, "w") as z:
    z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip")
    z.writestr("META-INF/container.xml", '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:'
               'opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="'
               'application/oebps-package+xml"/></rootfiles></container>')
    man = "".join(f'<item id="{k}" href="{k}.xhtml" media-type="application/xhtml+xml"'
                  + (' properties="nav"' if k == "nav" else "") + "/>" for k, _x in pages)
    z.writestr("OEBPS/content.opf", '<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" '
               'unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="id">'
               'imp-1</dc:identifier><dc:title>The Rich Sample</dc:title><dc:creator>Test Author</dc:creator>'
               '<dc:language>en</dc:language><meta name="cover" content="cimg"/></metadata><manifest>' + man +
               '<item id="pic" href="pic.png" media-type="image/png"/><item id="cimg" href="cover.png" '
               'media-type="image/png" properties="cover-image"/></manifest><spine>' +
               "".join(f'<itemref idref="{k}"/>' for k, _x in pages) + '</spine></package>')
    for k, x in pages:
        z.writestr(f"OEBPS/{k}.xhtml", x)
    z.write(PIC, "OEBPS/pic.png")
    z.write(COVER, "OEBPS/cover.png")

# rich.docx: coloured / sized / other-font words, a centred paragraph, a picture, an empty chapter
import docx                                         # noqa: E402
from docx.shared import Pt, RGBColor, Inches       # noqa: E402
d = docx.Document()
d.core_properties.title = "Word Rich Sample"
d.add_paragraph(para(20))
for i in range(1, 5):
    d.add_heading(f"Chapter {i}", level=1)
    if i == 3:
        continue
    p = d.add_paragraph(para(21 + i))
    if i == 1:
        run = p.add_run(" Red words.")
        run.font.color.rgb = RGBColor(0xB0, 0, 0)
        run.font.size = Pt(18)
        run2 = p.add_run(" Typewriter.")
        run2.font.name = "Courier New"
        c = d.add_paragraph("A centred line.")
        c.alignment = 1
    if i == 2:
        d.add_picture(PIC, width=Inches(2))
        d.add_paragraph("* * *")
        d.add_paragraph(para(30))
RICH_DOCX = os.path.join(F, "rich.docx")
d.save(RICH_DOCX)

# rich.html: pictures, styled words, centred line, markers
RICH_HTML = os.path.join(F, "rich.html")
png(os.path.join(F, "web_pic.png"), (120, 60, 50))
open(RICH_HTML, "w", encoding="utf-8").write(
    "<html><head><title>Web Rich Sample</title></head><body>" + f"<p>{para(40)}</p>" +
    "".join(f"<h2>Chapter {i}</h2><p>{para(41 + i)}</p>" + (
        '<p><img src="web_pic.png"></p><p style="text-align:center">Centred.</p>'
        '<p><span style="color:#0000aa">Blue words</span> follow.</p><p>~~~</p>' if i == 1 else "") +
        f"<p>{para(50 + i)}</p>" for i in range(1, 4)) + "</body></html>")

# the plain samples (EPUB, Word, Markdown, text, HTML, PDF) of the golden-output check
sys.path.insert(0, os.path.join(ROOT, "tools"))
import ui_golden                                    # noqa: E402
G = ui_golden.make_fixtures(os.path.join(F, "golden"))

# error cases
BAD_EPUB = os.path.join(F, "damaged.epub")
open(BAD_EPUB, "wb").write(b"this is not a zip file at all")
ODD = os.path.join(F, "notes.rtf")
open(ODD, "w", encoding="utf-8").write("Chapter 1\n\n" + para(60) + "\n\nChapter 2\n\n" + para(61) + "\n")
MISSING = os.path.join(F, "gone.epub")
PASTE = "Chapter 1\n\n" + para(70) + "\n\n***\n\n" + para(71) + "\n\nChapter 2\n\n" + para(72) + "\n"

# ---------------------------------------------------------------- the window, with the dialogs answered
SAID = []
ANSWER = {"askyesno": True}


def _say(kind):
    def f(title=None, message=None, *a, **k):
        SAID.append((kind, str(title), str(message)))
        return ANSWER.get(kind, True)
    return f


for _k in ("showinfo", "showwarning", "showerror", "askyesno", "askyesnocancel"):
    setattr(messagebox, _k, _say(_k))
CHOSEN = [""]
filedialog.askopenfilename = lambda *a, **k: CHOSEN[0]

app = BF.App()
app._no_save = True
app.geometry("1500x950+0+0")
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-600:])


def pump(t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.02)


def idle(limit=240):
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


def bound(cls, key, opt="variable"):
    name = str(app.var(key))
    return [w for w in widgets() if w.winfo_class() == cls and str(w.cget(opt)) == name]


def tick(key):
    """Click the (first) check box that is bound to this setting."""
    boxes = bound("TCheckbutton", key)
    boxes[0].invoke()
    return len(boxes)


def radio(key, value):
    for w in bound("TRadiobutton", key):
        if str(w.cget("value")) == value:
            w.invoke()
            return True
    return False


def set_entry(key, text):
    e = bound("TEntry", key, "textvariable")[0]
    e.delete(0, "end")
    e.insert(0, text)


def set_path(path):
    radio("source_mode", "file")
    app.src_entry.delete(0, "end")
    app.src_entry.insert(0, path)


def set_paste(text):
    radio("source_mode", "paste")
    t = app.texts["paste_text"]
    t.configure(state="normal")
    t.delete("1.0", "end")
    t.insert("1.0", text)


def choose_pdf(value):
    cb = bound("TCombobox", "pdf_mode", "textvariable")
    if cb:
        cb[0].set(value)
        cb[0].event_generate("<<ComboboxSelected>>")
    else:                                       # (another language: the box shows the translation)
        app.var("pdf_mode").set(value)
    pump(0.1)


def reread():
    app.reread_btn.invoke()
    idle()


STEPS = [(r"Specific Text Edit", "Book Editor"),
         (r"\b(Source|Chapters|Layout|Output)(\s+)(step|tab)s?\b",
          lambda m: {"Source": "Import Book", "Chapters": "Chapters & Contents", "Layout": "Page Design",
                     "Output": "Print & Export"}[m.group(1)] + m.group(2) + "step")]


def norm(t):
    for pat, rep in STEPS:
        t = re.sub(pat, rep, t)
    return at_tmp(t)


def bsig(b):
    d = {k: getattr(b, k, None) for k in ("kind", "text", "lines", "image_name", "bullet", "depth", "label", "align",
                                          "indent", "space", "img_width", "img_place", "note")}
    d["image"] = hashlib.md5(b.image).hexdigest() if getattr(b, "image", None) else None
    return d


def booksig():
    b = app.book
    if b is None:
        return None
    full = {"title": b.title, "subtitle": b.subtitle, "author": b.author, "credit": b.credit, "language": b.language,
            "fixed_pdf": os.path.basename(b.fixed_pdf or ""), "fixed_pages": b.fixed_pages,
            "chapters": [{"title": c.title, "label": c.label, "level": c.level, "include": c.include,
                          "heading_kind": c.heading_kind, "blocks": [bsig(x) for x in c.blocks]} for c in b.chapters],
            "front": [bsig(x) for x in b.front_blocks], "fic_meta": list(b.fic_meta),
            "fic_summary": [bsig(x) for x in b.fic_summary], "fic_notes": [bsig(x) for x in b.fic_notes]}
    text = json.dumps(full, sort_keys=True, ensure_ascii=False, default=str)
    kinds = {}
    for c in b.chapters:
        for x in c.blocks:
            kinds[x.kind] = kinds.get(x.kind, 0) + 1
    return {"hash": hashlib.md5(text.encode("utf-8")).hexdigest(), "chapters": len(b.chapters),
            "titles": [c.display() for c in b.chapters][:12], "kinds": kinds, "front": len(b.front_blocks),
            "fixed_pages": b.fixed_pages}


SOURCE_KEYS = ("source_mode", "pdf_mode", "pdf_ocr", "ocr_lang", "strip_gutenberg", "skip_contents", "skip_cover",
               "include_images", "keep_front_text", "drop_empty", "preserve_breaks", "keep_format", "scene_markers",
               "scene_symbols", "line_paragraphs", "split_mode")
RESULTS = {}


def record(name):
    s = app.collect()
    rows = len(app.ctree.get_children())
    RESULTS[name] = {"book": booksig(), "said": [[k, norm(t), norm(m)] for k, t, m in SAID],
                     "settings": {k: s.get(k) for k in SOURCE_KEYS}, "rows": rows,
                     "path": os.path.basename(s.get("source_path") or "")}
    SAID.clear()


DEFAULTS = {k: app.collect().get(k) for k in SOURCE_KEYS}


def reset_defaults():
    for k, v in DEFAULTS.items():
        if k != "source_mode" and app.var(k).get() != v:     # (a write to pdf_mode reads a PDF source again)
            app.var(k).set(v)
    app.edited = False
    idle()


pump(0.8)
RESULTS["_defaults"] = {"settings": DEFAULTS}

# ---------------------------------------------------------------- 1. each format, through Browse...
print("== formats ==")
for name, path in (("epub", G["epub"]), ("docx", G["docx"]), ("md", G["md"]), ("txt", G["txt"]),
                   ("html", G["html"]), ("pdf_keep", G["pdf"]), ("rich_epub", RICH_EPUB), ("rich_docx", RICH_DOCX),
                   ("rich_html", RICH_HTML), ("rich_txt", RICH_TXT), ("ru_txt", G["ru"])):
    reset_defaults()
    CHOSEN[0] = path
    app.src_btn.invoke()                        # Browse... (the dialog answered with the file)
    idle()
    record("browse_" + name)
CHOSEN[0] = ""

# the PDF rebuilt as an editable book, and back to kept pages
reset_defaults()
set_path(G["pdf"])
choose_pdf(BF.PDF_MODES[1])
reread()
record("pdf_rebuild")
tick("keep_format")
reread()
record("pdf_rebuild_keep_format")
choose_pdf(BF.PDF_MODES[0])
idle()
record("pdf_keep_again")

# pasted text
reset_defaults()
set_paste(PASTE)
reread()
record("paste")
set_paste(PASTE + "\n§\n\n" + para(73) + "\n")
set_entry("scene_markers", "§")
reread()
record("paste_markers_changed")

# ---------------------------------------------------------------- 2. every cleanup check box, one at a time
print("== cleanup check boxes ==")
# (skip_cover: a cover page only changes the book when its picture is kept - pictures and the text before chapter 1
#  are ticked first; the text file's own contents list isn't a chapter, so skip_contents is tried on the EPUB)
PRE = {"skip_cover": ("include_images", "keep_front_text")}
CASES = {"strip_gutenberg": [RICH_TXT], "skip_contents": [RICH_EPUB], "skip_cover": [RICH_EPUB],
         "include_images": [RICH_EPUB, RICH_DOCX, RICH_HTML], "keep_front_text": [RICH_TXT, RICH_EPUB, RICH_DOCX],
         "drop_empty": [RICH_TXT, RICH_EPUB, RICH_DOCX], "preserve_breaks": [RICH_TXT],
         "keep_format": [RICH_DOCX, RICH_EPUB, RICH_HTML]}
for key, paths in CASES.items():
    for path in paths:
        reset_defaults()
        for k in PRE.get(key, ()):
            tick(k)
        set_path(path)
        reread()
        base = booksig()
        n = tick(key)
        reread()
        name = f"{key}_{os.path.basename(path).replace('.', '_')}"
        record(name)
        RESULTS[name]["changed"] = RESULTS[name]["book"] != base
        RESULTS[name]["boxes"] = n

# section breaks: the markers list and the symbols-only check box
for name, act in (("markers_section_only", lambda: set_entry("scene_markers", "§")),
                  ("markers_empty", lambda: set_entry("scene_markers", "")),
                  ("symbols_off", lambda: tick("scene_symbols"))):
    reset_defaults()
    set_path(RICH_TXT)
    reread()
    base = booksig()
    act()
    reread()
    record(name)
    RESULTS[name]["changed"] = RESULTS[name]["book"] != base

# ---------------------------------------------------------------- 3. errors and Re-read source
print("== errors and Re-read source ==")
reset_defaults()
set_path(MISSING)
reread()
record("missing_file")
set_paste("")
reread()
record("empty_paste")
reset_defaults()
set_path(BAD_EPUB)
reread()
record("damaged_epub")
set_path(ODD)
reread()
record("rtf_read_as_text")
# Re-read with edits: asks; No keeps the book, Yes reads it again
set_path(G["txt"])
reread()
app.book.chapters[0].title = "Renamed by hand"
app.edited = True
ANSWER["askyesno"] = False
reread()
record("reread_edited_no")
ANSWER["askyesno"] = True
reread()
record("reread_edited_yes")
app.edited = False

check(not errors, f"no window errors while importing {errors[:2]}")
if RECORD:
    json.dump(RESULTS, open(RECORD, "w", encoding="utf-8"), indent=1, ensure_ascii=False, sort_keys=True)
    print(f"recorded {len(RESULTS)} cases to {RECORD}")
    app.destroy()
    sys.exit(0)

# ---------------------------------------------------------------- 4. the same as 2.0.0
print("== compared with 2.0.0 ==")
want = json.load(open(EXPECTED, encoding="utf-8"))
check(set(want) == set(RESULTS), f"the same {len(want)} cases ({sorted(set(want) ^ set(RESULTS))[:4]})")
for name in sorted(want):
    got, exp = RESULTS.get(name, {}), want[name]
    if name == "_defaults":
        check(got.get("settings") == exp["settings"], f"default source settings unchanged {got.get('settings')}")
        continue
    same = all(got.get(k) == exp.get(k) for k in ("book", "said", "settings", "rows", "path"))
    extra = ""
    if "changed" in exp:
        # (keep line breaks: test_bughunt2_import.py has a paragraph that it changes)
        same = same and got.get("changed") == exp["changed"] and (exp["changed"] or name == "preserve_breaks_rich_txt")
        extra = " (the option changes the book, as in 2.0.0)" if exp["changed"] else " (NO EFFECT on this file)"
    detail = "" if same else " | " + "; ".join(f"{k}: {got.get(k)!r} != {exp.get(k)!r}"
                                               for k in ("book", "said", "settings", "rows", "path", "changed")
                                               if got.get(k) != exp.get(k))[:600]
    b = exp.get("book") or {}
    check(same, f"{name}: same book and messages as 2.0.0 ({b.get('chapters', '-')} chapters, "
                f"{b.get('kinds', {}).get('image', 0)} pictures){extra}{detail}")
for key in CASES:
    n = [RESULTS[k].get("boxes") for k in RESULTS if k.startswith(key + "_")]
    check(n and all(x == 1 for x in n), f"{key}: exactly one check box sets it ({n[:1]})")

# ---------------------------------------------------------------- 5. the new Import Book screen
print("== the Import Book screen ==")
page = app.pages[th.tab_index("src")]


def on_page(w):
    return str(w).startswith(str(page) + ".")


for cls, key, opt, n in (("TRadiobutton", "source_mode", "variable", 2), ("TEntry", "source_path", "textvariable", 1),
                         ("TCombobox", "pdf_mode", "textvariable", 1), ("TCheckbutton", "pdf_ocr", "variable", 1),
                         ("TCombobox", "ocr_lang", "textvariable", 1), ("TEntry", "scene_markers", "textvariable", 1),
                         ("TCheckbutton", "scene_symbols", "variable", 1)) + tuple(
        ("TCheckbutton", k, "variable", 1) for k in CASES):
    ws = bound(cls, key, opt)
    check(len(ws) == n and all(on_page(w) for w in ws), f"{key}: {n} control(s), on the Import Book step ({len(ws)})")
check(on_page(app.texts["paste_text"]) and on_page(app.reread_btn) and on_page(app.src_btn),
      "the paste box, Re-read source and Browse... are on the Import Book step")
app.shelf.select(th.tab_index("src"))
pump(0.3)


def shown(w):
    return bool(w.winfo_ismapped())


def summary(which="side"):
    w = (app.imp_side if which == "side" else app.imp_main).card.imp
    return {k: str(v.cget("text")) for k, v in w["rows"].items()} | {
        "file": str(w["file"].cget("text")), "kind": str(w["kind"].cget("text")),
        "title": str(w["notice"].title.cget("text")), "text": str(w["notice"].text.cget("text")),
        "warn": str(w["warn"].cget("text")), "notes": str(w["notes"].cget("text"))}


def refresh():
    app._refresh_import_summary()
    pump(0.3)
    return summary()


# the file view and the paste workspace, one at a time, in the same card
reset_defaults()
set_path(G["epub"])
app._mode_changed()
pump(0.2)
check(shown(app.src_file_view) and not shown(app.src_paste_view), "a file: the Browse area and the path are shown")
radio("source_mode", "paste")
pump(0.3)
check(shown(app.src_paste_view) and not shown(app.src_file_view) and int(app.texts["paste_text"].cget("height")) >= 14
      and str(app.texts["paste_text"].cget("state")) == "normal",
      f"pasted text: a large paste box ({app.texts['paste_text'].cget('height')} lines) takes the Browse area's place")
radio("source_mode", "file")
pump(0.2)
check(shown(app.src_file_view) and not shown(app.src_paste_view), "and back to the file")

# the summary: real values only
reset_defaults()
set_path("")
v = refresh()
check(v["chapters"] == v["pictures"] == v["words"] == v["format"] == "\u2014" and v["title"] == BF.T("Nothing chosen yet"),
      f"nothing chosen: no values, 'Nothing chosen yet' ({v['title']})")
CHOSEN[0] = G["epub"]
app.src_btn.invoke()
idle()
CHOSEN[0] = ""
b = app.book
words = sum(len(BF.plain(x.text).split()) + sum(len(BF.plain(l).split()) for l in x.lines)
            for c in b.chapters for x in c.blocks)
v = refresh()
check(v["file"] == "sample.epub" and v["kind"].startswith(BF.T("EPUB e-book")) and
      v["chapters"] == str(len([c for c in b.chapters if c.level == 1])) and v["words"] == f"{words:,}" and
      v["title"] == BF.T("\u2713 Source read"), f"an EPUB read: its name, kind, chapters and words ({v})")
check(v["pictures"] == BF.T("Not included (Source options)"),
      f"pictures not included: says so instead of a count of 0 ({v['pictures']})")
tick("include_images")
v = refresh()
check(v["title"] == BF.T("The source has changed") and v["chapters"] == "\u2014",
      f"a setting changed after reading: 'The source has changed', the old counts aren't shown ({v['title']})")
reread()
v = refresh()
pics = sum(1 for c in app.book.chapters for x in c.blocks if x.kind == "image")
check(v["pictures"] == str(pics) and pics == 1, f"pictures included: the real count ({v['pictures']})")
tick("include_images")
reread()
set_path(G["pdf"])
reread()
v = refresh()
check(v["chapters"] == BF.T("(kept as pages)") and v["words"] == "\u2014" and "12" in v["text"] and
      BF.T("Keep the pages as they are") in v["kind"], f"a PDF kept as pages: no chapter or word count, its pages "
                                                       f"({v['chapters']}, {v['text']})")
choose_pdf(BF.PDF_MODES[1])
idle()
v = refresh()
check(v["chapters"] == "3" and BF.T("Rebuild as an editable book") in v["kind"] and v["notes"].startswith(
    BF.T("Notes from reading the source:")), f"a PDF rebuilt: chapters, and the notes the reading made ({v['notes'][:80]})")
choose_pdf(BF.PDF_MODES[0])
idle()
set_path(G["txt"])
reread()
tick("keep_format")
v = refresh()
check("\u26a0" in v["warn"] and BF.T("Plain text: no formatting") == v["format"],
      f"a text file with 'keep the source's look': a warning that there is nothing to keep ({v['warn'][:60]})")
tick("keep_format")
reread()
set_path(MISSING)
v = refresh()
check(v["title"] == BF.T("Can't read the source yet") and "gone.epub" in v["text"] and v["chapters"] == "\u2014",
      f"a missing file: 'Can't read the source yet' and why ({v['title']})")
set_path(BAD_EPUB)
reread()
SAID.clear()
v = refresh()
check(v["title"] == BF.T("The source couldn't be read") and "damaged" in v["text"].lower(),
      f"a damaged EPUB: 'The source couldn't be read' and the error ({v['text'][:50]})")
set_path(ODD)
reread()
v = refresh()
check(BF.T("Read as plain text") in v["kind"] and "plain text" in v["warn"].lower(),
      f"an unknown file type: read as plain text, and the summary says so ({v['kind']})")
radio("source_mode", "paste")
set_paste(PASTE)
v = refresh()
check(v["file"] == BF.T("Pasted text") and v["title"] == BF.T("The source has changed"),
      f"pasted text before reading: 'The source has changed' ({v['title']})")
reread()
v = refresh()
check(v["chapters"] == "2" and v["title"] == BF.T("\u2713 Source read"), "pasted text read: 2 chapters")
radio("source_mode", "file")
set_path(G["epub"])
reread()

# dropping files on the Import Book step (tkinterdnd2 + tkdnd): through the same code as Browse...
print("== drag and drop ==")


def tk_drop(widget, seq, paths):
    """Run the widget's own drag-and-drop binding the way tkdnd runs it (tkdnd fills in the % fields, then runs the
    script), with these files as the dropped data. (A real drag from another program can't be made in a test.)"""
    cmd = app.tk.call("bind", str(widget), seq)
    if not cmd:
        return None
    data = " ".join("{%s}" % x for x in paths)
    vals = {"%CST": "DND_Files", "%CTT": "DND_Files", "%ST": "DND_Files", "%TT": "DND_Files", "%A": "copy",
            "%a": "copy", "%b": "1", "%C": "0", "%c": "{}", "%D": "{" + data + "}", "%e": seq, "%L": "DND_Files",
            "%m": "", "%T": "DND_Files", "%t": "DND_Files", "%W": str(widget), "%X": "0", "%Y": "0"}
    cmd = re.sub(r"%(CST|CTT|ST|TT|[AabCcDeLmTtWXY])", lambda m: vals["%" + m.group(1)], cmd)
    return app.tk.eval(cmd)


def zone_texts():
    z = app.drop_zone
    return [z.itemcget(i, "text") for i in z.find_all() if z.type(i) == "text"]


check(app.dnd, f"the drag-and-drop library loads (tkdnd {getattr(BF._dnd, 'TkdndVersion', None)})")
others = [p_ for i, p_ in enumerate(app.pages) if i != th.tab_index("src")]
check(bool(app.tk.call("bind", str(page), "<<Drop>>")) and not any(app.tk.call("bind", str(p_), "<<Drop>>")
                                                                   for p_ in others),
      "the Import Book step takes dropped files; the other steps don't")
check(BF.T("Drop your book file here") in zone_texts(), f"the Browse area says files can be dropped ({zone_texts()[:1]})")
tk_drop(page, "<<DropEnter>>", [])
pump(0.1)
check(app._drop_on and BF.T("Drop it to read this file") in zone_texts(), "dragging over the step: the area lights up")
tk_drop(page, "<<DropLeave>>", [])
pump(0.1)
check(not app._drop_on and BF.T("Drop your book file here") in zone_texts(), "and goes back when the drag leaves")
for name, path in (("epub", G["epub"]), ("docx", G["docx"]), ("pdf_keep", G["pdf"]), ("rich_html", RICH_HTML)):
    reset_defaults()
    set_path("")
    SAID.clear()
    tk_drop(page, "<<Drop>>", [path])
    idle()
    got = booksig()
    check(got == RESULTS["browse_" + name]["book"] == want["browse_" + name]["book"] and not SAID and
          app.var("source_path").get() == path and app.var("source_mode").get() == "file",
          f"a dropped {name} file: the same book as Browse... (and 2.0.0) ({(got or {}).get('chapters')} chapters)")
spaced_dir = os.path.join(TMP, "a folder with spaces")
os.makedirs(spaced_dir, exist_ok=True)
spaced = os.path.join(spaced_dir, "my book {1}.epub")
import shutil                                           # noqa: E402
shutil.copy(G["epub"], spaced)
tk_drop(page, "<<Drop>>", [spaced])
idle()
check(app.var("source_path").get() == spaced and app.book is not None and len(app.book.chapters) == 4,
      "a file whose folder and name have spaces and braces is read")
tk_drop(page, "<<Drop>>", [G["docx"], G["epub"]])
idle()
v = refresh()
check(app.var("source_path").get() == G["docx"] and len(app.book.chapters) == 3 and
      os.path.basename(G["docx"]) in v["warn"],
      f"several files dropped: the first is used, and the summary says so ({v['warn'][:70]})")
before = booksig()
tk_drop(page, "<<Drop>>", [spaced_dir])
idle()
check(booksig() == before and app.var("source_path").get() == G["docx"] and app._status_kind == "warn",
      f"a folder dropped: nothing changes, the status line says only a file can be dropped")
set_paste(PASTE)
tk_drop(page, "<<Drop>>", [G["epub"]])
idle()
check(app.var("source_mode").get() == "file" and shown(app.src_file_view) and len(app.book.chapters) == 4,
      "a file dropped while the paste box is shown: the file is used (as File > Open source file... does)")
app.busy = True
tk_drop(page, "<<Drop>>", [G["txt"]])
was_kind = app._status_kind
app.busy = False
check(app.var("source_path").get() == G["txt"] and was_kind == "warn" and len(app.book.chapters) == 4,
      "a file dropped while BookForge is busy: chosen, not read yet, and the status line says so")
reread()
set_path(G["epub"])
reread()

# narrow and wide windows: the summary is always somewhere you can see it
app.geometry("1000x700+0+0")
pump(1.2)
check(shown(app.imp_main.card) and not shown(app.imp_side.card),
      "a narrow window (1000 x 700): the summary is in the page itself")
app.geometry("1600x1100+0+0")
pump(1.2)
check(shown(app.imp_side.card) and not shown(app.imp_main.card),
      "a wide window (1600 x 1100): the summary is in the side column, not twice")
check(summary("side") == summary("main"), "both copies show the same values")

# Guided and Advanced: the cleanup card closes and opens, nothing changes
before = app.collect()
clean = [c for c in app.adv_cards if on_page(c)]
app.experience.set("guided")
app._experience_changed()
pump(0.3)
check(clean and not any(c.opened for c in clean) and app.collect() == before,
      "Guided: Text cleanup & section breaks is closed, no setting changed")
clean[0].set_open(True)
pump(0.2)
check(all(bound("TCheckbutton", k)[0].winfo_ismapped() for k in CASES if k not in ("include_images", "keep_format")),
      "... and its Show options button shows every cleanup check box")
app.experience.set("advanced")
app._experience_changed()
pump(0.3)
check(all(c.opened for c in clean) and app.collect() == before, "Advanced: open, no setting changed")

# both themes: the page is made again and keeps everything
SET = dict(pdf_mode=BF.PDF_MODES[1], keep_format=True, include_images=True, strip_gutenberg=False,
           skip_contents=False, skip_cover=False, keep_front_text=True, drop_empty=False, preserve_breaks=True,
           scene_markers="\u00a7, oOo", scene_symbols=False, pdf_ocr=True)
for k, v_ in SET.items():
    app.var(k).set(v_)
idle()
for dark in (not app.dark, not (not app.dark)):
    app._rebuild(dark)
    pump(0.8)
    got = {k: app.collect().get(k) for k in SET}
    check(got == SET and not errors, f"{'dark' if dark else 'light'} theme: every source setting kept ({not errors})")
    app._refresh_import_summary()
    pump(0.3)
    check(summary("side")["file"] == "sample.epub", "... and the summary is filled in")

# a project keeps the source settings
proj = os.path.join(TMP, "import test.bookforge")
filedialog.asksaveasfilename = lambda *a, **k: proj
app.save_project_dialog()
for k, v_ in DEFAULTS.items():
    if k != "source_mode":
        app.var(k).set(v_)
idle()
app.edited, app.unsaved = False, False
app.open_project(proj, ask=False)
idle()
got = {k: app.collect().get(k) for k in SET}
check(got == SET, f"a saved project opens with the same source settings ({[k for k in SET if got[k] != SET[k]]})")
check(not errors, f"no window errors {errors[:2]}")

app.destroy()
# without the drag-and-drop library (not installed, or BOOKFORGE_NO_DND=1): the screen doesn't offer it
os.environ["BOOKFORGE_NO_DND"] = "1"
app = BF.App()
app._no_save = True
pump(0.6)
page = app.pages[th.tab_index("src")]
check(not app.dnd and not app.tk.call("bind", str(page), "<<Drop>>") and BF.T("Choose your book file") in zone_texts(),
      f"without drag and drop: no drop target, and the Browse area says 'Choose your book file' ({zone_texts()[:1]})")
app.destroy()
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
