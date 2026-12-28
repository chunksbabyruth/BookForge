"""UI redesign, Phase 9 (Print & Export): every printing and export setting gives exactly the files BookForge 2.0.0
gave.

Each case is done through the window's own controls (the control bound to the setting: a check box is clicked, a
list is chosen from, a number box or a text box is typed in; the custom printer paper with its own tick, boxes and
unit list; the back cover text typed in its box). Each case then makes the files with Generate printing files, and
every file made is compared with the record made by running the same cases in the 2.0.0 window
(tests/fixtures_ui/print_export_expected_2.0.0.json):
- the files' names (the folder per book, the file names, the per-signature and fronts / backs files);
- every PDF: its number of pages, every page's size, every page's text in order (so the page order on the sheets),
  how every page is drawn (each page's drawing instructions: the pages placed, turned and scaled, every mark);
- the EPUB, Word, web page and plain text files' contents, and the printing notes;
- what BookForge said (a warning, a reason it couldn't make the files) and whether it opened the folder.

The cases, on a short book (3 chapters) and a long one (40 chapters):
- every format alone and all together; the output folder typed in or left blank; Open the folder when finished;
- every page layout (the four folds and the seven small layouts); every signature format; sheets per signature from
  1 to 40; custom signature sizes (and ones that can't be used); flyleafs; page ranges (and one that can't be used);
  every way of turning the source pages; every way of grouping the files;
- every printer paper size in the list; custom printer paper in every unit; every printer; turned paper and backs;
- page placement: every scaling and position, margins and offsets (and a margin that can't be used); the small
  layouts' spacing and padding;
- every mark: fold lines (each side), cut lines, edge marks at the spine and fore-edge, guillotine marks and their
  clearance, head and tail cut lines, signature order marks, sewing marks (each place, distance, stations, tape);
- the cover: every paper weight, a custom thickness (in and mm), a measured spine, front and back pictures, both
  picture fits, the title over the picture, every title alignment and position, the picture as the book's first
  page, back cover text.

One file isn't 2.0.0's any more (the bug hunt of 2026-12-25): the e-book's style.css, without the direction rules the
official EPUB checker refuses (right-to-left paragraphs carry dir="auto" instead). Nothing else in that e-book changed.
And two parts of the Word file since 2026-12-28: styles.xml (the chapter titles are in the book's heading font; they were in Word's
own) and settings.xml (its lines in the order Microsoft's schema asks for). The text of that Word file is as it was.

Then the new screen's own checks (not run with --app): see the second half of this file.

Run:    python tests/test_ui_print_export.py                      (needs a display; skips without one)
        (--screen: only the new screen's own checks, without the 198 cases)
Record: python tests/test_ui_print_export.py --app DIR --record OUT.json   (DIR: a BookForge 2.0.0 copy)
        (--keep DIR also keeps the PDFs of some cases, for pictures of their pages)"""
import faulthandler
import hashlib
import json
import os
import re
import shutil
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
KEEP = ARGS[ARGS.index("--keep") + 1] if "--keep" in ARGS else None
ONLY = ARGS[ARGS.index("--only") + 1] if "--only" in ARGS else None
SCREEN = "--screen" in ARGS             # only the new screen's own checks (no files made and compared)
sys.path.insert(0, APP_DIR)
TMP = tempfile.mkdtemp(prefix="bf_print_")
TMP_FORMS = sorted({TMP, os.path.realpath(TMP), os.path.abspath(TMP)}, key=len, reverse=True)


def at_tmp(t):
    """The test folder as <TMP>, and its paths with / on every system (the 2.0.0 records were made on Linux)."""
    for d in TMP_FORMS:
        t = t.replace(d, "<TMP>")
    return re.sub(r"<TMP>[^\n\"'|]*", lambda m: m.group(0).replace("\\", "/"), t)


os.environ.update(APPDATA=TMP, HOME=TMP, USERPROFILE=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")   # (USERPROFILE: Windows' ~)
EXPECTED = os.path.join(HERE, "fixtures_ui", "print_export_expected_2.0.0.json")
CONTROLS = os.path.join(HERE, "fixtures_ui", "print_export_controls_2.0.0.json")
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

from tkinter import filedialog, messagebox  # noqa: E402
import BookForge as BF      # noqa: E402
# (UI Phase 11: Generate asks before it replaces earlier files; these builds replace their own, as
#  before - tests/test_output_overwrite.py checks the question)
BF.App._ask_replace = lambda self, paths, folder: "replace"
import bf_theme as th       # noqa: E402
import bf_impose            # noqa: E402
from pypdf import PdfReader  # noqa: E402
import logging  # noqa: E402
logging.getLogger("pypdf").setLevel(logging.ERROR)
from PIL import Image, ImageDraw  # noqa: E402

# ---------------------------------------------------------------- the books and pictures
FILES = os.path.join(TMP, "files")
os.makedirs(FILES)
WORDS = ("the keeper walked along the harbour wall and counted every lamp before the storm came in from the grey sea "
         "while the gulls cried over the boats and the night watch kept the light").split()


def para(n, k=60):
    return " ".join(WORDS[(n * 7 + i * 3) % len(WORDS)] for i in range(k)).capitalize() + "."


SHORT = os.path.join(FILES, "The Short Book.html")
with open(SHORT, "w", encoding="utf-8") as f:
    f.write('<html><head><meta charset="utf-8"><title>The Short Book</title><meta name="author" content="A. Tester">'
            "</head><body>" + "".join(f"<h2>Chapter {i + 1}</h2>" + "".join(f"<p>{para(i * 5 + k)}</p>" for k in range(4))
                                      for i in range(3)) + "</body></html>")
LONG = os.path.join(FILES, "The Long Book.txt")
with open(LONG, "w", encoding="utf-8") as f:
    f.write("".join(f"Chapter {i}\n\n" + "\n\n".join(para(i * 3 + k, 70) for k in range(3)) + "\n\n"
                    for i in range(1, 41)))


def picture(name, size, colour):
    p = os.path.join(FILES, name)
    im = Image.new("RGB", size, colour)
    d = ImageDraw.Draw(im)
    d.rectangle((10, 10, size[0] - 10, size[1] - 10), outline=(250, 250, 250), width=8)
    d.line((0, 0, size[0], size[1]), fill=(255, 220, 0), width=6)
    im.save(p)
    return p


FRONT = picture("front.png", (600, 900), (30, 90, 140))
BACK = picture("back.png", (900, 500), (140, 60, 30))

# ---------------------------------------------------------------- the window
SAID = []
for _k in ("showinfo", "showwarning", "showerror"):
    setattr(messagebox, _k, (lambda k: lambda *a, **kw: SAID.append((k,) + tuple(str(x) for x in a[:2])))(_k))
messagebox.askyesno = lambda *a, **k: True
messagebox.askyesnocancel = lambda *a, **k: False
CHOSEN = [""]
filedialog.askopenfilename = lambda *a, **k: CHOSEN[0]
filedialog.asksaveasfilename = lambda *a, **k: CHOSEN[0]
filedialog.askdirectory = lambda *a, **k: CHOSEN[0]

OPENED = []
import subprocess  # noqa: E402
_popen = subprocess.Popen


def _no_open(args, *a, **k):
    """Open the folder when finished: noted, not opened (xdg-open / open would start a file manager)."""
    if isinstance(args, (list, tuple)) and args and args[0] in ("xdg-open", "open"):
        OPENED.append(str(args[-1]))
        return None
    return _popen(args, *a, **k)


subprocess.Popen = _no_open
if hasattr(os, "startfile"):                       # (Windows opens the folder with os.startfile)
    os.startfile = lambda path, *a, **k: OPENED.append(str(path))
app = BF.App()
app._no_save = True
app.geometry("1500x950+0+0")
app._open_folder = lambda path: OPENED.append(path)
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-600:])
OUT = th.tab_index("out")
KEYS = ("fmt_pdf", "fmt_impose", "fmt_cover", "fmt_epub", "fmt_docx", "fmt_html", "fmt_txt", "open_when_done",
        "imp_layout", "sig_format", "sig_sheets", "sig_custom", "flyleafs", "imp_range", "imp_source_rot",
        "imp_files", "sheet_size", "printer_type", "rotate_paper", "rotate_back", "imp_scaling", "imp_position",
        "imp_fore", "imp_binding", "imp_top", "imp_bottom", "imp_offset_x", "imp_offset_y", "wacky_spacing",
        "wacky_fore", "fold_marks", "fold_side", "cut_marks", "edge_marks", "guillotine_marks", "guillotine_clear",
        "fore_edge_ticks", "fore_edge_lines", "sig_marks", "sewing_marks", "sewing_where", "sewing_margin",
        "sewing_count", "sewing_tape", "paper", "paper_thickness", "paper_thickness_unit", "spine_width",
        "cover_front_image", "cover_back_image", "cover_image_fit", "cover_text_over_art", "cover_align",
        "cover_pos", "cover_art_in_book")


def pump(t=0.2):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.01)


def idle(limit=300):
    pump(0.1)
    t0 = time.time()
    while app.busy and time.time() - t0 < limit:
        app.update()
        time.sleep(0.03)
    pump(0.15)


def widgets(w=None):
    w = w or app.pages[OUT]
    out = [w]
    for c in w.winfo_children():
        out += widgets(c)
    return out


def control(key):
    """The Print & Export step's control for a setting (a check box, a list, a number box or a text box)."""
    if key == "blurb":
        return app.texts["blurb"]
    name = str(app.var(key))
    for w in widgets():
        cls = w.winfo_class()
        try:
            if cls == "TCheckbutton" and str(w.cget("variable")) == name:
                return w
            if cls in ("TCombobox", "TSpinbox", "TEntry") and str(w.cget("textvariable")) == name:
                return w
            ch = getattr(w, "_bf_choices", None)
            if cls == "TCombobox" and ch is not None and str(ch.var) == name:
                return w
        except tk.TclError:
            pass
        if getattr(w, "bf_setting", None) == key:
            return w
    raise LookupError(key)


def use(key, value):
    """Set a setting as a person would, with its own control."""
    w = control(key)
    cls = w.winfo_class()
    if key == "blurb":
        w.delete("1.0", "end")
        w.insert("1.0", value)
        w.event_generate("<KeyRelease>")
    elif cls == "TCheckbutton" or getattr(w, "bf_setting", None) == key:
        if bool(app.var(key).get()) != bool(value):
            w.invoke()
    elif cls == "TCombobox":
        w.set(BF.T(value) if str(w.cget("state")) == "readonly" else value)
        w.event_generate("<<ComboboxSelected>>")
    else:
        w.delete(0, "end")
        w.insert(0, str(value))
    pump(0.03)


def custom_paper(width, height, unit_name):
    """Custom printer paper, as a person sets it: the unit list, the tick, the two boxes."""
    for w in widgets():
        try:
            if w.winfo_class() == "TCombobox" and getattr(w, "_bf_choices", None) is not None and \
                    str(w._bf_choices.var) == str(app.unit_disp):
                w.set(BF.T(unit_name))
                w.event_generate("<<ComboboxSelected>>")
        except tk.TclError:
            pass
    pump(0.03)
    if not app.custom_paper_on.get():
        next(w for w in widgets() if w.winfo_class() == "TCheckbutton" and
             str(w.cget("text")) == "Use a custom printer paper size").invoke()
    for e, v in zip(app.sheet_entries, (width, height)):
        e.delete(0, "end")
        e.insert(0, str(v))
    pump(0.05)


DEFAULT, TYPED = {}, {}


def reset():
    """Back to 2.0.0's standard output settings, through the controls."""
    s = app.collect()
    if s.get("sheet_size") == "Custom" or app.custom_paper_on.get():
        use("sheet_size", "Letter")
    if s.get("sheet_unit", "in") != "in":
        for w in widgets():
            if w.winfo_class() == "TCombobox" and getattr(w, "_bf_choices", None) is not None and \
                    str(w._bf_choices.var) == str(app.unit_disp):
                w.set(BF.T("Inches"))
                w.event_generate("<<ComboboxSelected>>")
        pump(0.03)
    s = app.collect()
    for k in KEYS:
        if k in TYPED:                    # a number or text box: what it shows (a value it couldn't use too)
            if control(k).get() != TYPED[k]:
                use(k, TYPED[k])
        elif s.get(k) != DEFAULT[k]:
            use(k, DEFAULT[k])
    if app.texts["blurb"].get("1.0", "end").strip():
        use("blurb", "")


def to_out():
    app.shelf.select(OUT)
    pump(0.1)


def read_source(path):
    CHOSEN[0] = path
    app.browse_source()
    CHOSEN[0] = ""
    idle()
    to_out()


# the step names in BookForge's messages and printing notes are the redesign's (D-2, approved 2026-11-18)
D2 = {"Output tab": "Print & Export step", "Source tab": "Import Book step", "Chapters tab": "Chapters & Contents step",
      "Layout tab": "Page Design step", "Specific Text Edit": "Book Editor", "Output step": "Print & Export step",
      "Layout step": "Page Design step", "Source step": "Import Book step"}


# UI Phase 11 (approved terminology, 2026-11-30): where a message points, "(Print & Export → Book cover)" - the
# sections' own names (Book cover, not Cover; Binding & imposition, not Binding layout)
P11 = {"(Print & Export step, Binding layout.)": "(Print & Export → Binding & imposition)",
       "(Print & Export step, Cover.)": "(Print & Export → Book cover)",
       "(Print & Export step, Page placement.)": "(Print & Export → Advanced output settings → Page placement)",
       "(Print & Export step, Marks.)": "(Print & Export → Advanced output settings → Folding and cutting marks)",
       "(Print & Export step, Printer & paper.)": "(Print & Export → Printer & paper)",
       "(Page Design step, Book page size.)": "(Page Design → Book size & pages)",
       "(Page Design step, Page numbers & headers.)": "(Page Design → Page numbers & headers)"}


def d2(t):
    for a, b in list(D2.items()) + list(P11.items()):
        t = t.replace(a, b)
    return t


def norm_text(b):
    t = at_tmp(d2(b.decode("utf-8", "replace")).replace("\r\n", "\n"))
    t = re.sub(r"out_[a-z0-9_]{8}", "out_*", t)
    t = re.sub(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?Z?", "<DATE>", t)
    t = re.sub(r"urn:uuid:[0-9a-f-]{36}", "urn:uuid:<ID>", t)
    t = re.sub(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", "<ID>", t)
    # (2.5.0) the printing notes' "Book flow:" lines (the book in numbers, its flow checks) are new since the 2.0.0
    # record: compared without them (tests/test_book_flow_250.py checks them)
    t = re.sub(r"(?ms)^- Book flow: .*?(?:\n\n|\Z)", "", t)
    return t


def look(page):
    c = page.get_contents()
    return hashlib.md5(c.get_data() if c is not None else b"").hexdigest()[:12]


def filesig(path):
    """What a made file holds (dates and the random folder names left out)."""
    low = path.lower()
    if low.endswith(".pdf"):
        rd = PdfReader(path)
        pages = [" ".join((p.extract_text() or "").split()) for p in rd.pages]
        flat = ["".join(t.split()) for t in pages]   # (no spaces: PDF readers differ in where they put them - pypdf 7.2)
        sizes = sorted({(round(float(p.mediabox.width), 2), round(float(p.mediabox.height), 2)) for p in rd.pages})
        return {"pages": len(pages), "sizes": [list(x) for x in sizes],
                "text": hashlib.md5("\n".join(flat).encode("utf-8")).hexdigest(),
                "drawing": hashlib.md5("".join(look(p) for p in rd.pages).encode()).hexdigest(),
                "first": [t[:50] for t in flat[:3]]}
    if low.endswith((".epub", ".docx")):
        with zipfile.ZipFile(path) as z:
            return {n: hashlib.md5(norm_text(z.read(n)).encode("utf-8")).hexdigest()[:12] for n in sorted(z.namelist())}
    with open(path, "rb") as f:
        return hashlib.md5(norm_text(f.read()).encode("utf-8")).hexdigest()


def said_now():
    out = []
    for item in SAID:
        s = at_tmp(d2(" | ".join(item)))
        out.append(re.sub(r"out_[a-z0-9_]{8}", "out_*", s)[:300])
    SAID.clear()
    return out


RESULTS = {}
KEEP_CASES = {"layout: ", "marks: ", "cover: ", "paper: Letter", "paper: A4", "printer: ", "signatures: "}


VERIFIED = {"cases": 0, "files": 0, "counts": 0, "flip": 0, "spine": 0, "skipped": 0}


def verify_state(name, root, files):
    """(The new screen) what Print & Export says before generating - the files it lists, the sheets, signatures and
    blank pages, the edge to flip on, the cover's spine and size - against what this build really made and wrote in
    its printing notes. The page count is the build's own (its print PDF)."""
    from pypdf import PdfReader
    s = app.collect()
    notes_rel = [r for r in files if r.endswith("READ ME - printing notes.txt")]
    pdfs = [r for r in files if r.endswith(" - Print.pdf")]
    if not notes_rel or not pdfs:
        VERIFIED["skipped"] += 1
        return
    with open(os.path.join(root, notes_rel[0]), encoding="utf-8") as f:
        notes = f.read()
    n = len(PdfReader(os.path.join(root, pdfs[0])).pages)
    size = app._book_page_inches(s)
    info, sides, err = app._plan(s, n, size)
    VERIFIED["cases"] += 1
    folder, planned, _e = app._planned_files(s, info, sides, True)
    want = sorted(os.path.relpath(p, root).replace(os.sep, "/") for p in planned)
    ok = sorted(files) == want
    VERIFIED["files"] += ok
    check(ok, f"{name}: Save location lists exactly the files the build made" +
          ("" if ok else f" (listed {want}, made {sorted(files)})"))
    if s.get("fmt_impose"):
        m = re.search(r"Imposed for binding \(.*?\): (\d+) sheet\(s\) of", notes)
        bits = [m is not None and int(m.group(1)) == info["sheets"]]
        if info.get("signatures"):
            plan = info["plan"]
            words = (f"{info['signatures']} signature(s) of {plan[0]} sheet(s) each." if len(set(plan)) == 1 else
                     f"{info['signatures']} signature(s) of {', '.join(map(str, plan))} sheets.")
            bits.append(words in notes)
            bits.append(BF.App._sig_words(info) + "." in notes)
        import bf_build
        bits += [line in notes for line in bf_build.padding_lines(info)]
        st = app._print_state(dict(s))
        st_flip = ("short" if info["sheet"][0] > info["sheet"][1] else "long") if st["duplex"] else None
        flip_ok = (("FLIP ON SHORT EDGE" in notes) == (st_flip == "short") and
                   ("FLIP ON LONG EDGE" in notes) == (st_flip == "long") and
                   ("'fronts' file" in notes) == (st_flip is None) and st["flip"] == st_flip)
        VERIFIED["counts"] += all(bits)
        VERIFIED["flip"] += flip_ok
        check(all(bits), f"{name}: the sheets, signatures and blank pages shown are the printing notes' ({bits})")
        check(flip_ok, f"{name}: the flip edge shown is the printing notes' ({st_flip})")
    if s.get("fmt_cover"):
        sp = app._spine_state(s, n, info if s.get("fmt_impose") else None, size)
        ok = sp[0] in ("measured", "estimated") and f"Spine {sp[1]:.3f} in" in notes and \
            f"Cover: {sp[2]:.2f} x {sp[3]:.2f} in total" in notes
        VERIFIED["spine"] += ok
        check(ok, f"{name}: the spine and cover size shown are the printing notes' ({sp})")


def make(name, folder="new", note=""):
    """Generate printing files, then record every file made, what was said and whether the folder was opened."""
    if SCREEN or (ONLY and ONLY not in name):
        return
    out = tempfile.mkdtemp(dir=TMP, prefix="out_") if folder == "new" else folder
    if folder is not None:
        use("out_dir", out)
    OPENED.clear()
    t0 = time.time()
    app.build()
    idle()
    root = out if folder is not None else os.path.join(TMP, "Documents", "BookForge Books") \
        if os.path.isdir(os.path.join(TMP, "Documents")) else os.path.join(TMP, "BookForge Books")
    files = {}
    for d, _s, fs in os.walk(root):
        for fn in fs:
            p = os.path.join(d, fn)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            try:
                files[rel] = filesig(p)
            except Exception as e:
                files[rel] = f"unreadable: {type(e).__name__}"
            if KEEP and any(name.startswith(k) for k in KEEP_CASES) and fn.lower().endswith(".pdf"):
                os.makedirs(KEEP, exist_ok=True)
                shutil.copy(p, os.path.join(KEEP, re.sub(r"[^A-Za-z0-9]+", "_", name)[:60] + "__" + fn))
    if NEW and files:
        verify_state(name, root, files)
    res = {"files": files, "said": said_now(),
           "opened": [at_tmp(o.replace(out, "<OUT>")).replace("\\", "/") for o in OPENED]}
    if folder is None:
        shutil.rmtree(root, ignore_errors=True)
    elif folder == "new":
        shutil.rmtree(out, ignore_errors=True)
    RESULTS[name] = res
    print(f"  ... {name}: {len(files)} file(s){(' - ' + note) if note else ''}  [{time.time() - t0:.1f} s, "
          f"{time.time() - T0:.0f} s]", flush=True)


def only_print():
    for k in ("fmt_impose", "fmt_cover", "fmt_epub", "fmt_docx", "fmt_html", "fmt_txt"):
        use(k, False)
    use("fmt_pdf", True)


# ---------------------------------------------------------------- the cases
pump(0.5)
app.event_generate("<Motion>", warp=True, x=2, y=2)
to_out()
for _k in KEYS:
    DEFAULT[_k] = app.collect().get(_k)
    if control(_k).winfo_class() in ("TSpinbox", "TEntry"):
        TYPED[_k] = control(_k).get()
use("open_when_done", False)
DEFAULT["open_when_done"] = False
read_source(SHORT)

# 1. formats, the folder, opening it
for k in ("fmt_pdf", "fmt_impose", "fmt_cover", "fmt_epub", "fmt_docx", "fmt_html", "fmt_txt"):
    reset()
    for j in ("fmt_pdf", "fmt_impose", "fmt_cover", "fmt_epub", "fmt_docx", "fmt_html", "fmt_txt"):
        use(j, j == k)
    make(f"formats: {k} alone")
reset()
for j in ("fmt_pdf", "fmt_impose", "fmt_cover", "fmt_epub", "fmt_docx", "fmt_html", "fmt_txt"):
    use(j, True)
make("formats: all seven together")
reset()
for j in ("fmt_pdf", "fmt_impose", "fmt_cover", "fmt_epub", "fmt_docx", "fmt_html", "fmt_txt"):
    use(j, False)
make("formats: none ticked")
reset()
use("open_when_done", True)
make("folder: open the folder when finished")
reset()
use("out_dir", "")
make("folder: left blank (the standard folder)", folder=None)
reset()
fixed = os.path.join(TMP, "My Books")
os.makedirs(fixed, exist_ok=True)
make("folder: a folder typed in (first time)", folder=fixed)
make("folder: the same folder again (files made again)", folder=fixed)
shutil.rmtree(fixed, ignore_errors=True)

# 2. binding and imposition
read_source(LONG)
for lay in bf_impose.LAYOUT_NAMES:
    reset()
    use("imp_layout", lay)
    make(f"layout: {lay}")
for fmt in bf_impose.SIG_FORMATS[1:3]:
    reset()
    use("sig_format", fmt)
    make(f"signatures: {fmt}")
for n in (1, 2, 3, 4, 6, 8, 16, 40):
    reset()
    use("sig_sheets", n)
    make(f"signatures: standard, {n} sheet(s) each")
for txt in ("4, 4, 6, 6", "3", "2, 5", "1, 1, 1", "0", "x, 4", "4 6"):
    reset()
    use("sig_format", "Custom signature sizes")
    use("sig_custom", txt)
    make(f"signatures: custom '{txt}'")
reset()
use("imp_layout", "Quarto - 4 pages per side")
use("sig_format", "Custom signature sizes")
use("sig_custom", "2, 3")
make("signatures: custom '2, 3' on quarto")
for n in (1, 2, 5, 10):
    reset()
    use("flyleafs", n)
    make(f"flyleafs: {n}")
for rng in ("1-8, 10, 12-", "5", "3-", "1-4", "200-", "x"):
    reset()
    use("imp_range", rng)
    make(f"page range: '{rng}'")
for rot in list(bf_impose.SOURCE_ROT)[1:]:
    reset()
    use("imp_source_rot", rot)
    make(f"rotate source: {rot}")
for files in ("Both aggregated & per-signature files", "Signature files only"):
    reset()
    use("imp_files", files)
    make(f"files to make: {files}")
reset()
use("imp_files", "Signature files only")
use("printer_type", "Single-sided (fronts and backs files)")
make("files to make: signature files, single-sided")

# 3. printer and paper
read_source(SHORT)
for sheet in list(bf_impose.SHEETS):
    if sheet == "Custom":
        continue
    reset()
    use("sheet_size", sheet)
    make(f"paper: {sheet}")
for w, h, unit in ((12, 18, "Inches"), (300, 420, "Millimeters"), (30, 42, "Centimeters"), (864, 1296, "Points"),
                   (17, 11, "Inches"), (0, 11, "Inches"), (500, 11, "Inches")):
    reset()
    custom_paper(w, h, unit)
    make(f"paper: custom {w} x {h} {unit}")
for pt in ("Duplex (two-sided printer)", "Single-sided (fronts and backs files)",
           "Single-sided, backs in reverse order"):
    for back in (False, True):
        reset()
        use("printer_type", pt)
        use("rotate_back", back)
        make(f"printer: {pt}, backs turned {back}")
for lay in ("Folio - 2 pages per side", "Quarto - 4 pages per side", "Small book: 6 per side (3-folio signature)"):
    reset()
    use("imp_layout", lay)
    use("rotate_paper", True)
    make(f"printer: paper turned 90, {lay}")

# 4. page placement
for sc in bf_impose.SCALINGS:
    for pos in bf_impose.POSITIONS:
        reset()
        use("imp_scaling", sc)
        use("imp_position", pos)
        make(f"placement: {sc}, {pos}")
reset()
for k, v in (("imp_fore", 18), ("imp_binding", 12), ("imp_top", 9), ("imp_bottom", 27)):
    use(k, v)
make("placement: margins")
reset()
use("imp_offset_x", 10)
use("imp_offset_y", -14)
make("placement: offsets")
reset()
use("imp_fore", 5000)
make("placement: a margin too big for the page")
reset()
use("imp_fore", "abc")
make("placement: a margin that isn't a number")
for sp in ("Packed", "Distributed space"):
    for pad in (0, 12):
        reset()
        use("imp_layout", "Petite: 16 per side (4-folio signatures x 2)")
        use("wacky_spacing", sp)
        use("wacky_fore", pad)
        make(f"placement: small layout, {sp}, padding {pad}")

# 5. marks
reset()
use("fold_marks", False)
make("marks: no fold lines")
for side in bf_impose.FOLD_SIDES[1:]:
    reset()
    use("fold_side", side)
    make(f"marks: fold lines on {side}")
for k in ("cut_marks", "edge_marks", "fore_edge_ticks", "fore_edge_lines"):
    reset()
    use(k, True)
    make(f"marks: {k}")
reset()
use("sig_marks", False)
make("marks: no signature order marks")
for clear in (0, 9, 36):
    reset()
    use("guillotine_marks", True)
    use("guillotine_clear", clear)
    make(f"marks: guillotine marks, clearance {clear}")
for where in bf_impose.SEWING_WHERE:
    reset()
    use("sewing_marks", True)
    use("sewing_where", where)
    make(f"marks: sewing marks, {where}")
reset()
use("sewing_marks", True)
for k, v in (("sewing_margin", 36), ("sewing_count", 5), ("sewing_tape", 0)):
    use(k, v)
make("marks: sewing marks, 36 pt from the ends, 5 stations, single holes")
reset()
for k in ("cut_marks", "edge_marks", "guillotine_marks", "fore_edge_ticks", "fore_edge_lines", "sewing_marks"):
    use(k, True)
use("fold_side", "Both sides")
make("marks: every mark together")

# 6. the cover
read_source(LONG)
for paper in BF.PAPER_CHOICES:
    reset()
    only_print()
    use("fmt_cover", True)
    use("paper", paper)
    if paper == BF.PAPER_CUSTOM:
        use("paper_thickness", 0.0062)
    make(f"cover: paper {paper}")
reset()
only_print()
use("fmt_cover", True)
use("paper", BF.PAPER_CUSTOM)
use("paper_thickness_unit", "mm")
use("paper_thickness", 0.11)
make("cover: custom thickness 0.11 mm")
for spine in (0.5, 1.25):
    reset()
    only_print()
    use("fmt_cover", True)
    use("spine_width", spine)
    make(f"cover: measured spine {spine} in")
reset()
only_print()
use("fmt_cover", True)
use("fmt_impose", True)
use("flyleafs", 2)
make("cover: with imposition and flyleafs (blank pages count for the spine)")
for fit in BF.bf_pictures.COVER_FITS:
    reset()
    only_print()
    use("fmt_cover", True)
    use("cover_front_image", FRONT)
    use("cover_back_image", BACK)
    use("cover_image_fit", fit)
    make(f"cover: front and back pictures, {fit}")
for align in BF.COVER_ALIGNS:
    for pos in (10, 60):
        reset()
        only_print()
        use("fmt_cover", True)
        use("cover_align", align)
        use("cover_pos", pos)
        make(f"cover: title {align}, {pos}% down")
reset()
only_print()
use("fmt_cover", True)
use("cover_front_image", FRONT)
use("cover_text_over_art", True)
make("cover: title over the front picture")
reset()
only_print()
use("fmt_cover", True)
use("cover_front_image", FRONT)
use("cover_art_in_book", True)
make("cover: front picture also the book's first page")
reset()
only_print()
use("fmt_cover", True)
use("blurb", "A story of the sea and the light, told by the keeper of the last lamp on the coast.")
make("cover: back cover text")
reset()
use("cover_front_image", os.path.join(FILES, "missing.png"))
use("fmt_cover", True)
make("cover: a front picture that isn't there")
reset()
check(not errors, "no errors in the window during the cases" + ("" if not errors else ": " + errors[0][-300:]))

# ---------------------------------------------------------------- record, or compare with 2.0.0
if RECORD:
    with open(RECORD, "w", encoding="utf-8") as f:
        json.dump(RESULTS, f, ensure_ascii=False, indent=1, sort_keys=True)
    print(f"\nrecorded {len(RESULTS)} cases in {RECORD}")
    app.destroy()
    sys.exit(0)

with open(EXPECTED, encoding="utf-8") as f:
    WANT = json.load(f)
for _case in WANT.values():                 # (the record's messages in today's words: D-2, Phase 11 terminology)
    _case["said"] = [d2(x) for x in _case.get("said", [])]
# UI Phase 11 (all or nothing - Robert's brief, task 3, and his confirmation 2026-11-30): 2.0.0 left the print PDF it
# had made before the imposition failed; now a build that fails makes nothing and says which step failed
_case = WANT.get("placement: a margin too big for the page")
if _case is not None:
    _case["files"] = {}
    _case["said"] = [x.replace("showerror | Problem | ", "showerror | Problem | Generating the printing files stopped "
                               "at this step: Imposing the pages for binding.\n\n")
                      .replace("\n\n(Details saved", "\n\nNothing was made: the files in the folder weren't "
                               "changed.\n\n(Details saved")[:300] for x in _case["said"]]   # (as said_now)
if not ONLY and not SCREEN:
    check(sorted(WANT) == sorted(RESULTS), f"the same {len(WANT)} cases as the 2.0.0 record")
for name in sorted(RESULTS):
    a, b = WANT.get(name), RESULTS[name]
    diff = [k for k in sorted(set(a or {}) | set(b)) if (a or {}).get(k) != b.get(k)]
    check(a is not None and not diff, f"{name}: the same files as 2.0.0" + (f" (differs: {', '.join(diff)})"
                                                                           if diff else ""))
    for k in diff[:2]:
        print(f"      2.0.0: {str((a or {}).get(k))[:400]}\n      now:   {str(b.get(k))[:400]}")

if not NEW or (ONLY and not SCREEN):
    print(f"\n{len(FAILS)} failure(s)")
    app.destroy()
    sys.exit(1 if FAILS else 0)

# ================================================================ the new screen's own checks
import tkinter as tk  # noqa: E402
import bf_ui_shell as shell  # noqa: E402

print("\n== what Print & Export says before generating, checked against the builds above ==")
print(f"   {VERIFIED}")
if not SCREEN:
    check(VERIFIED["cases"] >= 150 and VERIFIED["files"] == VERIFIED["cases"],
          f"the files listed were the files made in all {VERIFIED['cases']} cases with a print PDF")


def walk(w):
    yield w
    for c in w.winfo_children():
        yield from walk(c)


def inventory():
    """Every control on the step (the same record as the 2.0.0 one: kind, setting, choices, number range, the
    words of check boxes and buttons)."""
    names = {str(v): k for k, v in app.vars.items()}
    rows = []
    for w in widgets():
        cls = w.winfo_class()
        try:
            if cls in ("TCombobox", "TSpinbox", "TEntry"):
                ch = getattr(w, "_bf_choices", None)
                key = names.get(str(w.cget("textvariable"))) or (names.get(str(ch.var)) if ch is not None else None)
                rec = {"kind": cls, "key": key}
                if cls == "TCombobox":
                    vals = list(w.cget("values"))
                    if ch is not None and ch.to_val:
                        vals = [ch.to_val.get(v, v) for v in vals]
                    rec["choices"] = [str(v) for v in vals]
                    rec["readonly"] = str(w.cget("state")) == "readonly"
                if cls == "TSpinbox":
                    rec.update(lo=float(w.cget("from")), hi=float(w.cget("to")), step=float(w.cget("increment")),
                               fmt=str(w.cget("format")))
            elif cls == "TCheckbutton":
                rec = {"kind": cls, "key": names.get(str(w.cget("variable"))), "label": str(w.cget("text"))}
            elif cls == "TButton":
                rec = {"kind": cls, "key": None, "label": str(w.cget("text"))}
            elif cls == "Text":
                key = next((k for k, t in app.texts.items() if t is w), None)
                if not key:
                    continue
                rec = {"kind": "Text", "key": key}
            else:
                continue
        except tk.TclError:
            continue
        rows.append(rec)
    return rows


def sig(rec):
    r = {k: v for k, v in rec.items() if k not in ("command",) and not (k == "label" and rec["kind"] in
                                                                           ("TEntry", "TCombobox", "TSpinbox", "Text"))}
    return json.dumps(r, sort_keys=True)


print("\n== every 2.0.0 control is on the new screen ==")
reset()
to_out()
pump(0.3)
with open(CONTROLS, encoding="utf-8") as f:
    OLD = json.load(f)
NOW = inventory()
missing = []
used = set()
for old in OLD["controls"]:
    want = json.loads(sig(old))
    hit = next((i for i, r in enumerate(NOW) if i not in used and all(r.get(k) == v for k, v in want.items())), None)
    if hit is None:
        missing.append(sig(old))
    else:
        used.add(hit)
check(not missing, f"all {len(OLD['controls'])} controls of 2.0.0's Output step: the same setting, kind, choices, "
      f"number range and words" + (f" - missing {missing[:3]}" if missing else ""))
check(all(BF.DEFAULTS.get(k) == v for k, v in OLD["defaults"].items()), "the standard output settings are 2.0.0's")

print("\n== sections ==")
order = [k for k, _t, _i in BF.App.OUT_SECTIONS]
rows = [int(app.out_cards[k].grid_info()["row"]) for k in order]
check(rows == sorted(rows) and list(app.out_nav) == order, f"a section button for each section, in order {order}")
mode0 = app.experience.get()
app.experience.set("guided")
app._experience_changed()
pump(0.3)
closed = [k for k in ("cover", "advanced") if not app.out_cards[k].opened] + \
    [k for k in ("bind_more", "printer_more") if not app.out_more[k].opened]
check(len(closed) == 4, f"Guided mode: Book cover, Advanced output settings and the two 'More' parts closed ({closed})")
page = app.pages[OUT]
for k in order:
    app.out_nav[k].command()
    pump(0.7)
    card = app.out_cards[k]
    top = abs(card.winfo_rooty() - page.canvas.winfo_rooty()) <= 6 or page.canvas.yview()[1] >= 0.999
    check(card.opened and top and app.out_nav[k].teal,
          f"section button {k}: the section opens and comes to the top, its button marked")
for key, value, part in (("sig_format", "Custom signature sizes", "bind_more"), ("sheet_size", "Custom", "printer_more")):
    app.out_more[part].set_open(False)
    use(key, value)
    pump(0.2)
    check(app.out_more[part].opened, f"choosing {value} opens the part that holds its boxes ({part})")
    reset()
app.experience.set(mode0)
app._experience_changed()
pump(0.3)

print("\n== Help me choose... ==")
reset()
before = app.collect()
app.binding_guide()
pump(0.6)
g = app.guide_win
tiles = [w for w in walk(g) if isinstance(w, shell.ChoiceTile)]
use_btn = next(w for w in walk(g) if w.winfo_class() == "TButton" and str(w.cget("text")) == "Use this setup")
cv = next(w for w in walk(g) if type(w) is tk.Canvas)
check(len(tiles) == 4 and str(use_btn.cget("state")) == "disabled", "four setups; nothing chosen yet, nothing to use")
ASKED = []
for i, setup in enumerate(BF.App.GUIDE_SETUPS):
    tiles[i]._run()
    pump(0.4)
    want = {k: v for k, v in setup[4].items() if before.get(k) != v}
    got = {k: new for k, _old, new in app._guide_changes(setup)}
    check(got == want and str(use_btn.cget("state")) == ("normal" if want else "disabled"),
          f"setup {setup[0]}: it lists exactly what it would change ({sorted(want)})")
    if setup[4].get("fmt_impose"):
        s2 = dict(before)
        s2.update(setup[4])
        st = app._print_state(s2)
        nums = sorted(cv.itemcget(t, "text") for t in cv.find_all() if cv.type(t) == "text" and
                      cv.itemcget(t, "text").isdigit())
        wantn = sorted(str(idx + 1) for side in st["sides"][:2] for idx, _pl in side["places"])
        check(nums == wantn, f"setup {setup[0]}: its picture is the engine's first sheet ({nums[:6]})")
    if not want:
        continue
    messagebox.askyesno = lambda *a, **k: (ASKED.append(" ".join(str(x) for x in a)), False)[1]
    use_btn.invoke()
    pump(0.3)
    check(app.collect() == before, f"setup {setup[0]}: answering No changes nothing")
    messagebox.askyesno = lambda *a, **k: (ASKED.append(" ".join(str(x) for x in a)), True)[1]
    use_btn.invoke()
    pump(0.3)
    after = app.collect()
    changed = {k for k in set(after) | set(before) if after.get(k) != before.get(k)}
    check(changed == set(want) and all(after[k] == v for k, v in want.items()),
          f"setup {setup[0]}: Yes changes exactly those settings ({sorted(changed)})")
    check(all(BF.T(BF.App.GUIDE_NAMES[k]) in ASKED[-1] for k in want), f"setup {setup[0]}: the question names them")
    for k in want:
        app.var(k).set(before[k])
    pump(0.3)
    check(app.collect() == before, f"setup {setup[0]}: set back")
messagebox.askyesno = lambda *a, **k: True
g.destroy()
pump(0.2)

print("\n== the printing sheets drawn ==")
view = next(v for v in app.print_views if v.shown)
for layout in BF.LAYOUT_NAMES:
    for printer in ("Duplex (two-sided printer)", "Single-sided (fronts and backs files)"):
        reset()
        use("imp_layout", layout)
        use("printer_type", printer)
        app._refresh_output_side()
        pump(0.15)
        st = view.st
        sides = st["sides"]
        total = (len(sides) + 1) // 2
        ok = bool(sides)
        c = view.canvas
        for sheet in sorted({0, 1, total - 1}):
            if sheet >= total or sheet < 0:
                continue
            view.at = sheet
            view.draw()
            pump(0.03)
            got = sorted((c.itemcget(t, "text"), round(float(c.itemcget(t, "angle"))) % 360) for t in c.find_all()
                         if c.type(t) == "text" and c.itemcget(t, "text").isdigit())
            want = sorted((str(idx + 1), round(pl.ang) % 360) for side in sides[2 * sheet: 2 * sheet + 2]
                          for idx, pl in side["places"])
            ok = ok and got == want and str(view.where.cget("text")).startswith(f"Sheet {sheet + 1} of {total}")
        check(ok, f"{layout[:28]}, {printer[:11]}: every sheet drawn has the engine's pages, turned as they print")
reset()

print("\n== with the book's own page count ==")
app._panel_only = True
app.preview_book()
idle()
pump(0.5)
app._refresh_output_side()
pump(0.3)
n = app._last_pages
st = view.st
check(n > 0 and not st["example"] and st["fresh"] and view.rows["pages"].cget("text").startswith(str(n)),
      f"after a preview: the book's {n} pages")
check(f"{st['info']['sheets']} sheet(s)" in str(view.rows["sheets"].cget("text")),
      f"its sheets from the engine's plan ({view.rows['sheets'].cget('text')})")
use("imp_layout", "Quarto - 4 pages per side")
app._refresh_output_side()
pump(0.2)
check(view.st["fresh"], "an imposition setting changed: the page count still holds (the pages are typeset first)")
b0 = app.var("body_size").get()
app.var("body_size").set(float(b0) + 2)
app._refresh_output_side()
pump(0.2)
check(not view.st["fresh"] and "settings changed since" in str(view.rows["pages"].cget("text")),
      "a page setting changed: the count says it is from before the change")
app.var("body_size").set(b0)
app._refresh_output_side()
pump(0.2)
check(view.st["fresh"], "set back: current again")
reset()

print("\n== files already in the folder ==")
out = tempfile.mkdtemp(dir=TMP, prefix="again_")
use("out_dir", out)
only_print()
use("fmt_impose", True)
app.build()
idle()
said_now()
app._refresh_output_side()
pump(0.3)
made = sorted(os.path.join(d, f) for d, _s, fs in os.walk(out) for f in fs)
st = view.st
check(sorted(st["existing"]) == made and app.save_warn.winfo_ismapped() and
      f"replaces {len(made)} file(s)" in str(app.save_warn.text.cget("text")),
      f"generated once: the {len(made)} files it would replace are named before generating again")
use("out_dir", tempfile.mkdtemp(dir=TMP, prefix="empty_"))
app._refresh_output_side()
pump(0.3)
check(not view.st["existing"] and not app.save_warn.winfo_ismapped(), "an empty folder: no warning")
reset()

print("\n== the full preview buttons ==")
buttons = {str(b.cget("text")): b for b in app.job_buttons if b.winfo_ismapped()}
for text, mode in (("Book pages", "pages"), ("Printing sheets", "sheets"), ("Cover", "cover")):
    if text == "Printing sheets":
        use("fmt_impose", False)
    before = app.collect()
    buttons[text].invoke()
    busy = app.busy and all(str(b.cget("state")) == "disabled" for b in app.job_buttons)
    idle()
    pump(0.4)
    pw = app.preview_win
    check(busy and pw is not None and pw.alive() and pw.mode == mode and app.collect() == before and
          all(str(b.cget("state")) == "normal" for b in app.job_buttons),
          f"{text}: the preview opens on {mode} (the buttons wait while it is made; no setting changes)")
    reset()
app.preview_win.close()
pump(0.3)
said_now()

print("\n== window sizes ==")
app.geometry("1000x900")
pump(1.0)
check(not page._side_shown and app.print_views[1].shown and app.print_views[1].card.winfo_ismapped(),
      "narrow window: no side column; the preview and the checks come at the end of the page")
app.geometry("1600x1000")
pump(1.0)
check(page._side_shown and not app.print_views[1].shown and not app.print_views[1].card.winfo_ismapped(),
      "wide window: in the side column again")
app.geometry("1600x640")
pump(1.0)
col = app.print_col
y0 = col.canvas.yview()[0]
r = col.bf_wheel(-120)
pump(0.2)
check(not col.fits() and r is True and col.canvas.yview()[0] > y0, "a low window: the side column scrolls on its own")
app.geometry("1500x950")
pump(0.8)

print("\n== dark and light ==")
before = app.collect()
dark0 = app.dark
for d in (not dark0, dark0):
    app._rebuild(d)
    pump(0.8)
    to_out()
    pump(0.5)
    now_s = app.collect()
    diff = [k for k in set(before) | set(now_s) if before.get(k) != now_s.get(k) and k != "dark_mode"]
    check(not diff and len(app.out_cards) == 6 and len(app.print_views) == 2 and
          app.print_views[0].st is not None, f"{'dark' if d else 'light'}: the step is rebuilt, every setting kept"
          + (f" (differs: {diff[:3]})" if diff else ""))
check(all(int(t.cget("takefocus") or 0) for t in list(app.out_nav.values()) + app.layout_tiles + app.out_tiles),
      "the section buttons and tiles take the keyboard focus")
check(not errors, "no errors in the window" + ("" if not errors else ": " + errors[0][-300:]))
print(f"\n{len(FAILS)} failure(s)  [{time.time() - T0:.0f} s]")
app.destroy()
sys.exit(1 if FAILS else 0)
