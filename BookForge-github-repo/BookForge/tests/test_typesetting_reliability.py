"""Checks for typesetting reliability (BF-017, BF-021; plain Python - run: python tests/test_typesetting_reliability.py).

1. Very long paragraphs (thousands of lines: chat logs and poems joined with line breaks, a whole chapter as one
   paragraph): the same pages, characters and rendered pixels as ReportLab's own way of continuing a paragraph on
   the next page, and work that grows in step with the paragraph's length (it used to grow with its square).
2. Books that could make typesetting "hang": long chapters, a long word with no spaces, CJK text without spaces,
   many pictures, pictures taller than the page, deep lists, an indent wider than the text, many headings or
   notes in a row, a long contents. Each runs in its own process with a time limit and must reach new pages
   steadily (a stack dump is printed if one stops making progress).
3. Repeated runs in one session give the same PDF; the preview is the print PDF.
4. Cancel: typesetting stops at the next page (Cancelled); nothing is written to the output folder (an older file
   there is untouched, a folder made for the build is removed, temporary files are removed); once the files are
   being saved the build always finishes; the next preview / build after a cancel works and matches.
5. The "Typesetting pages" message (BF-021).
6. Window (where a display is available): the Cancel button, the page and time on the status line, Cancel and
   retry for the preview and the build, the window only changed from its own thread.
Nothing needs the internet.
"""
import copy
import io
import os
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
TMP = tempfile.mkdtemp(prefix="bf_rel_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["HOME"] = os.path.join(TMP, "home")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"
os.makedirs(os.environ["APPDATA"], exist_ok=True)
os.makedirs(os.path.join(os.environ["HOME"], "Documents"), exist_ok=True)

import pdfplumber                                                     # noqa: E402
import pypdf                                                          # noqa: E402
import pypdfium2 as pdfium                                            # noqa: E402
from reportlab.platypus import Paragraph                              # noqa: E402

import _tkinter                                                       # noqa: E402
import bf_build                                                       # noqa: E402
import bf_pdf                                                         # noqa: E402
from bf_build import build_preview, run_build, Cancelled, Progress    # noqa: E402
from bf_core import DEFAULTS, Book, Chapter, Block, apply_info        # noqa: E402
from bf_pdf import build_pdf                                          # noqa: E402

FAILS = []
DIGEST = "Half Letter / Digest (5.5 x 8.5 in)"
LOREM = "Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor incididunt ut labore. "


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


def settings(**kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="paste", page_size=DIGEST,
             toc=True, title_page=True, fmt_pdf=True, fmt_impose=False, fmt_cover=False, fmt_epub=False,
             fmt_docx=False, fmt_html=False, fmt_txt=False, imp_files="Aggregated file only")
    s.update(kw)
    return s


def png(w, h, col=(90, 140, 200)):
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (w, h), col).save(b, "PNG")
    return b.getvalue()


def make(book, s, path=None, log=None, progress=None):
    path = path or os.path.join(tempfile.mkdtemp(dir=TMP), "book.pdf")
    build_pdf(apply_info(copy.deepcopy(book), dict(s)), dict(s), path, log=log or (lambda m: None),
              progress=progress)
    return path


def streams(path):
    out = []
    for pg in pypdf.PdfReader(path).pages:
        c = pg.get_contents()
        out.append(c.get_data() if c is not None else b"")
    return out


def layout(path):
    """Every character (text, font, colour, size, position) and every line, box and picture of every page."""
    with pdfplumber.open(path) as pdf:
        return [([(c["text"], c["fontname"], str(c.get("non_stroking_color")), c["size"], c["x0"], c["top"])
                  for c in pg.chars],
                 [(o["x0"], o["top"], o["x1"], o["bottom"]) for o in pg.lines + pg.rects + pg.images])
                for pg in pdf.pages]


def same_layout(a, b, tol=0.001):
    """The same characters and drawings at the same places (to a thousandth of a point: arithmetic noise only)."""
    if len(a) != len(b):
        return False
    for (ca, oa), (cb, ob) in zip(a, b):
        if len(ca) != len(cb) or len(oa) != len(ob):
            return False
        for u, v in zip(ca, cb):
            if u[:3] != v[:3] or any(abs(x - y) > tol for x, y in zip(u[3:], v[3:])):
                return False
        for u, v in zip(oa, ob):
            if any(abs(x - y) > tol for x, y in zip(u, v)):
                return False
    return True


def renders_same(pa, pb, dpi=100):
    """Pages drawn at `dpi` with no visible difference (fewer than 50 pixels differ by more than a quarter)."""
    from PIL import ImageChops
    da, db = pdfium.PdfDocument(pa), pdfium.PdfDocument(pb)
    try:
        if len(da) != len(db):
            return False
        for i in range(len(da)):
            x = da[i].render(scale=dpi / 72).to_pil().convert("L")
            y = db[i].render(scale=dpi / 72).to_pil().convert("L")
            if x.size != y.size or sum(ImageChops.difference(x, y).histogram()[64:]) >= 50:
                return False
        return True
    finally:
        da.close()
        db.close()


def page_lines(path):
    """Each page's lines: (baseline, text) and the right end of the line."""
    out = []
    with pdfplumber.open(path) as pdf:
        for pg in pdf.pages:
            rows = {}
            for c in pg.chars:
                rows.setdefault(round(c["top"], 3), []).append(c)
            out.append([(t, "".join(c["text"] for c in v), max(c["x1"] for c in v)) for t, v in sorted(rows.items())])
    return out


def without_pieces(fn):
    """Run fn with every paragraph made the way ReportLab alone makes it (no LongParagraph pieces)."""
    keep = bf_pdf.LONG_PARA_CHARS
    bf_pdf.LONG_PARA_CHARS = 10 ** 12
    try:
        return fn()
    finally:
        bf_pdf.LONG_PARA_CHARS = keep


def long_books():
    """Books with very long paragraphs (each a different way of continuing a paragraph over many pages)."""
    chat = "<br/>".join(f"Line {i}: " + ("a message that is long enough to wrap " * (i % 4)).strip()
                        if i % 17 else "" for i in range(700))
    marked = []
    for i in range(5200):
        w = f"word{i}"
        marked.append(f"<i>{w} in italics</i>" if i % 37 == 0 else f"<b>{w}</b>" if i % 53 == 0 else
                      f'<font color="#c00000">{w}</font>' if i % 41 == 0 else
                      f'<font size="16">{w}</font>' if i % 211 == 0 else w)
        if i % 600 == 599:
            marked.append("<br/>")
    plain_words = " ".join(f"word{i}" for i in range(6000))
    mixed_log = "<br/>".join((f"Line {i} " + "long words that wrap " * (i % 9)) if i % 13 else "" for i in range(2000))
    return {
        "one paragraph of 6,000 words": (Book(title="Long", author="A", chapters=[
            Chapter("One", blocks=[Block("para", LOREM * 3), Block("para", plain_words), Block("para", LOREM)]),
            Chapter("Two", blocks=[Block("para", LOREM * 2)])]), {}),
        "a chat log of 700 lines (line breaks, wrapped and empty lines)": (Book(title="Chat", author="A", chapters=[
            Chapter("Log", blocks=[Block("para", chat), Block("para", LOREM)])]), {}),
        "a chat log of 2,000 lines with wrapped and empty lines, left aligned": (Book(title="Mixed", author="A",
            chapters=[Chapter("Log", blocks=[Block("para", mixed_log)])]), {"align": "Left"}),
        "a poem of 900 lines (verse)": (Book(title="Poem", author="A", chapters=[
            Chapter("Poem", blocks=[Block("verse", lines=[f"Line {i} of the poem" if i % 9 else "" for i in
                                                          range(900)]), Block("para", LOREM)])]), {}),
        "italics, bold, colours and line breaks across lines (kept formatting)": (Book(title="Marked", author="A",
            chapters=[Chapter("Marked", blocks=[Block("para", LOREM), Block("para", " ".join(
                m for m in marked if "size=" not in m))])]), {"keep_format": True}),
        "words set bigger than the text (continued the usual way)": (Book(title="Bigger", author="A",
            chapters=[Chapter("Bigger", blocks=[Block("para", LOREM), Block("para", " ".join(marked))])]),
            {"keep_format": True}),
        "left aligned, no hyphenation": (Book(title="Left", author="A", chapters=[
            Chapter("Left", blocks=[Block("para", plain_words)])]), {"align": "Left", "hyph_lang": "None"}),
        "first paragraph with a drop cap": (Book(title="Drop", author="A", chapters=[
            Chapter("Drop", blocks=[Block("para", "Once " + plain_words)])]), {"drop_cap": True}),
        "a block quote and an author's note": (Book(title="Quote", author="A", chapters=[
            Chapter("Quote", blocks=[Block("quote", plain_words),
                                     Block("anote", plain_words, label="Notes")])]), {}),
        "Letter page, larger type, continuous chapters": (Book(title="Big", author="A", chapters=[
            Chapter(f"Chapter {k}", blocks=[Block("para", plain_words), Block("para", LOREM)]) for k in range(2)]),
            {"page_size": "Letter (8.5 x 11 in)", "body_size": 15, "chapter_start": "Continuous"}),
    }


FIXTURES = ["long_chapter", "long_word", "cjk", "pictures", "tall_pictures", "deep_list", "wide_indent",
            "headings", "notes", "long_contents", "huge_paragraph", "huge_chat"]


def fixture_book(name):
    para = lambda i, n=100: Block("para", f"Para {i}. " + LOREM * (n // 15))  # noqa: E731
    kw = {}
    if name == "long_chapter":
        ch = [Chapter("One long chapter", blocks=[para(j) for j in range(2500)])]
    elif name == "long_word":
        ch = [Chapter("C", blocks=[para(0), Block("para", "x" * 60000), para(1),
                                   Block("para", "https://example.com/" + "/".join(f"part{i}" for i in range(4000)))])]
    elif name == "cjk":
        ch = [Chapter("C", blocks=[Block("para", "".join(chr(0x4E00 + (i * 7) % 2000) for i in range(30000)))])]
    elif name == "pictures":
        p = png(300, 160)
        ch = [Chapter(f"C{c}", blocks=[b for i in range(40) for b in (para(i, 40), Block("image", image=p,
                                                                                         image_name="p.png"))])
              for c in range(10)]
    elif name == "tall_pictures":
        p = png(300, 4000)
        ch = [Chapter("C", blocks=[b for i in range(40) for b in (para(i, 40), Block("image", image=p,
                                                                                    image_name="t.png"))])]
    elif name == "deep_list":
        ch = [Chapter("C", blocks=[Block("item", f"Item {i} " + LOREM, bullet="•", depth=i % 13)
                                   for i in range(3000)])]
    elif name == "wide_indent":                  # an editor indent wider than the text area
        ch = [Chapter("C", blocks=[Block("quote", f"Quote {i} " + LOREM * 2, indent=8) for i in range(60)])]
        kw.update(page_size="Custom", custom_w=2.6, custom_h=4.0, margin_inner=0.5, margin_outer=0.5,
                  margin_top=0.5, margin_bottom=0.5)
    elif name == "headings":                     # every line taken for a heading
        ch = [Chapter("C", blocks=[Block("head", f"Heading line {i}") for i in range(4000)])]
    elif name == "notes":
        ch = [Chapter("C", blocks=[Block("anote", f"Note {i} " + LOREM, label=f"Notes {i}") for i in range(2000)])]
    elif name == "long_contents":
        ch = [Chapter(f"Chapter title number {i + 1}", blocks=[para(i, 40)]) for i in range(1500)]
    elif name == "huge_paragraph":
        ch = [Chapter("C", blocks=[Block("para", ("word " * 40000).strip())])]
    elif name == "huge_chat":
        ch = [Chapter("C", blocks=[Block("verse", lines=[f"Line {i} of the log" for i in range(8000)])])]
    return Book(title=name, author="A", chapters=ch), kw


def run_fixture(name):
    """(in a child process) typeset one fixture; print the pages, the longest wait between pages and the time."""
    import faulthandler
    faulthandler.dump_traceback_later(170, exit=True)        # a stall prints where it is stuck
    book, kw = fixture_book(name)
    s = settings(**kw)
    seen = []
    prog = Progress(report=lambda t: None)
    orig = Progress.__call__

    def watch(self, kind, value):
        if kind == "PAGE":
            seen.append((time.monotonic(), int(value), self.passes))
        return orig(self, kind, value)
    Progress.__call__ = watch
    t0 = time.monotonic()
    path = make(book, s, progress=prog)
    dt = time.monotonic() - t0
    n = len(pypdf.PdfReader(path).pages)
    times = [t0] + [t for t, _p, _ps in seen]
    gap = max(b - a for a, b in zip(times, times[1:])) if len(times) > 1 else dt
    steady = all((p2 == p1 + 1) or ps2 != ps1 for (_a, p1, ps1), (_b, p2, ps2) in zip(seen, seen[1:]))
    print(f"RESULT {n} {gap:.2f} {dt:.2f} {int(steady)}", flush=True)


if len(sys.argv) > 2 and sys.argv[1] == "--fixture":
    run_fixture(sys.argv[2])
    sys.exit(0)

print("== 1. Very long paragraphs: the same pages as before, much less work")
for name, (book, extra) in long_books().items():
    s = settings(**extra)
    new = make(book, s)
    old = without_pieces(lambda: make(book, s))
    la, lb = layout(old), layout(new)
    same_l = same_layout(la, lb)
    same_pix = renders_same(old, new)
    check(len(la) > 20 and same_l and same_pix,
          f"{name}: {len(lb)} pages, every character, line and picture at the same place in the same font and "
          f"colour, and every page renders the same as without pieces ({len(la)} / {len(lb)} pages, layout {same_l}, "
          f"pixels {same_pix})")

book = Book(title="Mixed", author="A", chapters=[Chapter("Log", blocks=[Block("para", "<br/>".join(
    (f"Line {i} " + "long words that wrap " * (i % 9)) if i % 13 else "" for i in range(2000)))])])
s = settings()
la, lb = page_lines(without_pieces(lambda: make(book, s))), page_lines(make(book, s))
right = (5.5 - float(s["margin_outer"])) * 72          # the text's right edge on right-hand pages (inner = left)
moved = [(i, a[1][:30], round(a[2], 2), round(b[2], 2)) for i, (pa, pb) in enumerate(zip(la, lb)) for a, b in zip(pa, pb)
         if (a[0], a[1]) == (b[0], b[1]) and abs(a[2] - b[2]) > 0.001]
same_lines = len(la) == len(lb) and all([(a[0], a[1]) for a in pa] == [(b[0], b[1]) for b in pb] for pa, pb in zip(la, lb))
check(same_lines and all(b <= a and b <= max(right, 5.5 * 72 - float(s["margin_inner"]) * 72) + 0.01
                         for _i, _t, a, b in moved),
      f"the same chat log justified: the same lines on the same pages ({len(lb)}); {len(moved)} line(s) with "
      f"other word spacing, where ReportLab's old way went past the right margin {moved[:2]}")

# the work ReportLab does: words put into lines, counted in Paragraph.breakLines
WORK = [0]
_orig_break = Paragraph.breakLines


def counting_break(self, width):
    WORK[0] += len(self.frags)
    return _orig_break(self, width)


def work_for(lines, pieces=True):
    book = Book(title="W", author="A", chapters=[Chapter("C", blocks=[Block("para", "<br/>".join(
        f"Line {i} of the chat log" for i in range(lines)))])])
    s = settings(toc=False, title_page=False)
    WORK[0] = 0
    Paragraph.breakLines = counting_break
    try:
        if pieces:
            make(book, s)
        else:
            without_pieces(lambda: make(book, s))
    finally:
        Paragraph.breakLines = _orig_break
    return WORK[0]


w1, w2, w4 = work_for(1500), work_for(3000), work_for(6000)
o1, o2 = work_for(1500, False), work_for(3000, False)
check(w2 / w1 < 2.4 and w4 / w2 < 2.4,
      f"a paragraph twice as long takes about twice the work, not four times (1,500 / 3,000 / 6,000 lines: "
      f"{w1} / {w2} / {w4} words broken into lines)")
check(o2 / o1 > 3.3 and o2 > 5 * w2,
      f"(the test sees the old way: {o1} / {o2} words for 1,500 / 3,000 lines without pieces)")

t0 = time.time()
big = make(Book(title="Big", author="A", chapters=[Chapter("C", blocks=[Block("para", "<br/>".join(
    f"Line {i} of a very long chat log" for i in range(12000)))])]), settings())
dt = time.time() - t0
n_big = len(pypdf.PdfReader(big).pages)
check(n_big > 400 and dt < 120, f"a chat log of 12,000 lines: {n_big} pages in {dt:.1f} s (was about 7.5 minutes "
                                "and 4.7 GB of memory on the test machine)")

print("== 2. Books that could stop typesetting: each must keep reaching new pages")
for name in FIXTURES:
    t0 = time.time()
    try:
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "--fixture", name], capture_output=True,
                           text=True, timeout=200, env=dict(os.environ))
        out = [ln for ln in r.stdout.splitlines() if ln.startswith("RESULT ")]
        if out:
            _r, n, gap, dt, steady = out[-1].split()
            check(int(n) > 0 and float(gap) < 30 and steady == "1",
                  f"{name}: {n} pages in {float(dt):.1f} s, at most {float(gap):.2f} s between one page and the next, "
                  "pages reached one after another")
        else:
            check(False, f"{name}: didn't finish (exit {r.returncode}): {(r.stderr or r.stdout)[-1500:]}")
    except subprocess.TimeoutExpired:
        check(False, f"{name}: still typesetting after {time.time() - t0:.0f} s")

print("== 3. Repeated runs in one session; preview = print PDF")
book, extra = long_books()["a chat log of 700 lines (line breaks, wrapped and empty lines)"]
book.chapters += [Chapter(f"Chapter {i}", blocks=[Block("para", LOREM * 4) for _ in range(30)]) for i in range(5)]
s = settings()
runs = [streams(make(book, s)) for _ in range(3)]
check(runs[0] == runs[1] == runs[2], f"the same book typeset three times in one session: the same PDF ({len(runs[0])} pages)")
prev = build_preview(apply_info(copy.deepcopy(book), dict(s)), dict(s), log=lambda m: None)
s_b = settings()
folder, made, _notes = run_build(apply_info(copy.deepcopy(book), dict(s_b)), s_b, log=lambda m: None)
printed = [m for m in made if m.endswith(" - Print.pdf")][0]
check(streams(prev["pdf"]) == streams(printed) and prev["pages"] == len(runs[0]),
      f"the preview is the print PDF, page for page ({prev['pages']} pages)")

print("== 4. Cancel")
long_book = Book(title="Cancel me", author="A", chapters=[
    Chapter(f"Chapter {i}", blocks=[Block("para", LOREM * 6) for _ in range(60)]) for i in range(12)])


def stop_after(page):
    """A Progress that asks to stop once typesetting reaches `page`."""
    state = {"p": None}
    prog = Progress(report=lambda t: None, stop=lambda: state["p"] is not None and state["p"].page >= page)
    state["p"] = prog
    return prog


s = settings()
out = os.path.join(tempfile.mkdtemp(dir=TMP), "never.pdf")
reports, raised = [], False
prog = stop_after(5)
prog.report, prog.every = reports.append, 0
try:
    make(long_book, s, path=out, progress=prog)
except Cancelled:
    raised = True
check(raised and not os.path.exists(out) and 5 <= prog.page <= 6,
      f"typesetting stops at the next page after Cancel (stopped on page {prog.page}) and no PDF is written")
check(reports and reports[0] == "page 1" and "page 4" in reports,
      f"the progress says the page reached ({reports[:3]}...)")
p2 = Progress(report=lambda t: None)
p2("PASS", 1), p2("PAGE", 120), p2("PASS", 2), p2("PAGE", 7)
check(p2.text().startswith("page 7 of 120") and "contents" in p2.text(),
      f"the second pass says what it is doing ({p2.text()})")

# run_build: a new folder made for the book is removed; an existing folder and an older file are untouched
s = settings()
title_dir = os.path.join(s["out_dir"], "Cancel me")
try:
    run_build(apply_info(copy.deepcopy(long_book), dict(s)), s, log=lambda m: None, progress=stop_after(3))
    check(False, "a cancelled build raises Cancelled")
except Cancelled:
    check(not os.path.exists(title_dir), "a cancelled build leaves no folder it made (and no files) behind")
s = settings(fmt_epub=True, fmt_txt=True)
os.makedirs(os.path.join(s["out_dir"], "Cancel me"))
older = os.path.join(s["out_dir"], "Cancel me", "Cancel me - Print.pdf")
with open(older, "wb") as f:
    f.write(b"%PDF-1.4 an older book\n")
before = sorted(os.listdir(os.path.dirname(older)))
try:
    run_build(apply_info(copy.deepcopy(long_book), dict(s)), s, log=lambda m: None, progress=stop_after(3))
except Cancelled:
    pass
with open(older, "rb") as f:
    check(f.read() == b"%PDF-1.4 an older book\n" and sorted(os.listdir(os.path.dirname(older))) == before,
          "a cancelled build leaves the files already in the folder untouched and adds none")
# imposed sheets only (the print PDF is a temporary file) and the preview's temporary folder
made_tmp = []
_mk, _md = bf_build.tempfile.mkstemp, bf_build.tempfile.mkdtemp
bf_build.tempfile.mkstemp = lambda *a, **k: (lambda r: (made_tmp.append(r[1]), r)[1])(_mk(*a, **k))
bf_build.tempfile.mkdtemp = lambda *a, **k: (lambda r: (made_tmp.append(r), r)[1])(_md(*a, **k))
try:
    s = settings(fmt_pdf=False, fmt_impose=True)
    try:
        run_build(apply_info(copy.deepcopy(long_book), dict(s)), s, log=lambda m: None, progress=stop_after(3))
    except Cancelled:
        pass
    s = settings(fmt_impose=True, fmt_cover=True)
    try:
        build_preview(apply_info(copy.deepcopy(long_book), dict(s)), s, log=lambda m: None, progress=stop_after(3))
    except Cancelled:
        pass
finally:
    bf_build.tempfile.mkstemp, bf_build.tempfile.mkdtemp = _mk, _md
# (all or nothing, 2026-11-30: a build's files - the print PDF made only for imposing included - are made in its own
#  temporary folder, "BookForge-making-...", outside the output folder)
made_tmp = [p for p in made_tmp if p.endswith(".pdf") or "BookForge preview" in p or "BookForge-making-" in p]
check(len(made_tmp) == 2 and not any(os.path.exists(p) for p in made_tmp),
      f"cancelled: the build's temporary folder (with the print PDF made only for the sheets) and the preview's "
      f"temporary folder are removed {made_tmp}")
# once the files are being saved, Cancel doesn't stop the build
locks = []
s = settings(fmt_impose=True, fmt_epub=True, fmt_txt=True)
late = Progress(report=lambda t: None, stop=lambda: late.locked, on_lock=lambda: locks.append(1))
folder, made, _n = run_build(apply_info(copy.deepcopy(long_book), dict(s)), s, log=lambda m: None, progress=late)
check(locks == [1] and len(made) >= 4 and all(os.path.getsize(m) > 0 for m in made),
      f"Cancel pressed while the files are saved: every file is still finished ({len(made)} files)")
s = settings(fmt_pdf=False, fmt_epub=True)
locks = []
early = Progress(report=lambda t: None, stop=lambda: True, on_lock=lambda: locks.append(1))
folder, made, _n = run_build(apply_info(copy.deepcopy(long_book), dict(s)), s, log=lambda m: None, progress=early)
check(locks == [1] and made and made[0].endswith(".epub"),
      "a build with nothing to typeset (EPUB only) says at once that it can't be cancelled, and finishes")
# retry after cancelling: the same book as a fresh run
s = settings()
fresh = streams(make(long_book, s))
try:
    make(long_book, s, progress=stop_after(4))
except Cancelled:
    pass
check(streams(make(long_book, s)) == fresh, "typesetting again after a cancel gives the same PDF as before")

print("== 5. The typesetting message (BF-021)")
said = []
make(Book(title="Msg", author="A", chapters=[Chapter("C", blocks=[Block("para", LOREM)])]), settings(),
     log=said.append)
check("Typesetting pages (this can take a while for long books)..." in said and
      not any("a minute" in m for m in said), "the log says 'this can take a while for long books'")

# ============================================================================ window
try:
    import tkinter as tk
    _probe = tk.Tk()
    _probe.destroy()
    have_display = True
except Exception as e:                     # noqa: BLE001
    have_display = False
    print(f"SKIP  window checks (no display: {e})")

if have_display:
    print("== 6. Window")
    from tkinter import messagebox, filedialog
    SAID = []
    for k in ("askyesno", "askyesnocancel", "showinfo", "showerror", "showwarning", "askokcancel"):
        setattr(messagebox, k, (lambda kind: (lambda title="", message="", **kw: SAID.append((kind, title, message))
                                              or True))(k))
    filedialog.askopenfilename = lambda **kw: ""
    filedialog.asksaveasfilename = lambda **kw: ""
    import BookForge as BF
    # (UI Phase 11: Generate asks before it replaces earlier files; these builds replace their own, as
    #  before - tests/test_output_overwrite.py checks the question)
    BF.App._ask_replace = lambda self, paths, folder: "replace"
    app = BF.App()
    app._no_save = True
    errors = []
    app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a)))
    main = threading.current_thread()
    wrong_thread = []
    _conf = app.status.configure

    def conf(*a, **k):
        if threading.current_thread() is not main:
            wrong_thread.append(threading.current_thread().name)
        return _conf(*a, **k)
    app.status.configure = conf

    def tick():
        """The window's waiting events, one at a time, for a moment at most. (Tk's update() handles events until
        none is left - on a Mac, while a job animates the progress bar, that can last until the job has finished,
        so the test couldn't look at the window while BookForge works.)"""
        n = 0
        while n < 500 and app.tk.dooneevent(_tkinter.ALL_EVENTS | _tkinter.DONT_WAIT):
            n += 1

    def pump(sec=0.2):
        end = time.time() + sec
        while time.time() < end:
            tick()
            time.sleep(0.01)

    def idle(sec=300):
        end = time.time() + sec
        while time.time() < end:
            tick()
            if not app.busy:
                return True
            time.sleep(0.02)
        return False

    def until(cond, sec=120):
        end = time.time() + sec
        while time.time() < end:
            tick()
            if cond():
                return True
            time.sleep(0.02)
        return False

    out_dir = tempfile.mkdtemp(dir=TMP)
    app.var("source_mode").set("paste")
    app._mode_changed()
    app.var("out_dir").set(out_dir)
    for k, v in (("fmt_pdf", True), ("fmt_impose", False), ("fmt_cover", False), ("fmt_epub", False),
                 ("fmt_docx", False), ("fmt_html", False), ("fmt_txt", False), ("open_when_done", False)):
        app.var(k).set(v)
    app.texts["paste_text"].insert("1.0", "".join(f"Chapter {i}\n\n" + "".join(LOREM * 5 + "\n\n" for _ in range(60))
                                                  for i in range(1, 21)))
    app.var("page_size").set(DIGEST)
    app.scan(force=True)
    check(idle(120) and app.book is not None and len(app.book.chapters) == 20, "the window book is read (20 chapters)")
    app.var("title").set("Window book")
    pump()
    check(not app.cancel_btn.winfo_ismapped(), "no Cancel button while nothing is being made")
    real_typeset = bf_build.typeset

    def unhurried(book, s, pdf_path, log, progress=None):
        """The typesetting, slowed down a little, so the Cancel certainly comes before the pages are finished
        however fast the computer (GitHub's Windows machines finished first): every page / paragraph event waits
        10 ms."""
        if progress is not None:
            stop = progress.stop

            def slow_stop():
                time.sleep(0.01)
                return stop() if stop else False
            progress.stop = slow_stop
        return real_typeset(book, s, pdf_path, log, progress)

    bf_build.typeset = unhurried
    app.preview_book()
    pump(0.1)
    check(app.busy and app.cancel_btn.winfo_ismapped(), "Preview book: the Cancel button appears")
    check(until(lambda: "page " in str(app.status.cget("text")), 120),
          f"the status line shows the page reached ({app.status.cget('text')})")
    check(":0" in str(app.status.cget("text")) or ":1" in str(app.status.cget("text")),
          "... and the time so far")
    app.cancel_job()
    t_cancel = time.time()
    check("Cancelling" in str(app.status.cget("text")) and str(app.cancel_btn.cget("state")) == "disabled",
          "Cancel: the status line says it is stopping (until it has stopped)")
    check(idle(60) and time.time() - t_cancel < 20, f"the preview stops soon after Cancel ({time.time() - t_cancel:.1f} s)")
    bf_build.typeset = real_typeset
    pump(0.3)
    check("Preview cancelled" in str(app.status.cget("text")) and not app.cancel_btn.winfo_ismapped() and
          getattr(app, "preview_win", None) is None and str(app.build_btn.cget("state")) == "normal",
          f"cancelled: no preview window, buttons back, Cancel hidden ({app.status.cget('text')})")
    check(not SAID and not errors, f"no error message for a cancel {SAID[:1]} {errors[:1]}")
    app.preview_book()
    check(idle(300), "Preview book again after the cancel finishes")
    pump(0.5)
    pw = getattr(app, "preview_win", None)
    check(pw is not None and pw.alive() and "Preview ready" in str(app.status.cget("text")),
          f"... and shows the preview ({app.status.cget('text')})")
    bf_build.typeset = unhurried
    app.build()
    check(until(lambda: "page " in str(app.status.cget("text")), 120), "Generate printing files: the page is shown")
    app.cancel_job()
    check(idle(60), "the build stops after Cancel")
    bf_build.typeset = real_typeset
    pump(0.3)
    check("Cancelled" in str(app.status.cget("text")) and not os.listdir(out_dir),
          f"a cancelled build: the output folder is unchanged ({os.listdir(out_dir)}; {app.status.cget('text')})")
    app.build()
    check(idle(300), "Generate printing files again after the cancel finishes")
    pump(0.3)
    made_w = os.listdir(os.path.join(out_dir, "Window book")) if os.path.isdir(os.path.join(out_dir, "Window book")) else []
    check("Window book - Print.pdf" in made_w and "Finished" in str(app.status.cget("text")),
          f"... and makes the files ({made_w})")
    check(not wrong_thread, f"the status line was only changed from the window's own thread {wrong_thread[:2]}")
    check(not errors, f"no window errors {errors[:1]}")
    app.destroy()

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
