"""Checks for five printing fixes found while doing BF-017 (plain Python - run: python tests/test_print_fixes.py).

1. The PDF engine (pdfium) is never used by two threads at once: a PDF source read in the background while
   pages are drawn (as the preview window does) - before, this could crash BookForge.
2. A link (or other word) longer than a line stays on the page: it is broken at the end of each line instead of
   running past the margin and being cut off in print. Every letter is still printed, in order.
3. A poem or chat log (lines with line breaks) that goes on over a page doesn't start the next page with an
   empty line; every line is printed once, in order; empty lines between stanzas stay.
4. An indent wider than the text area no longer puts one word per line: the indent is made smaller so the text
   keeps at least 1 inch; ordinary indents are exactly as before.
5. A chapter title longer than a page no longer stops the book: the contents shows its beginning with "...",
   the chapter itself keeps the whole title.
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
TMP = tempfile.mkdtemp(prefix="bf_fix_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["HOME"] = os.path.join(TMP, "home")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"
os.makedirs(os.environ["APPDATA"], exist_ok=True)

import pdfplumber                                                     # noqa: E402

import bf_pdfin                                                       # noqa: E402
from bf_core import DEFAULTS, Book, Chapter, Block, apply_info, load_book, PDF_MODES   # noqa: E402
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
             fmt_docx=False, fmt_html=False, fmt_txt=False)
    s.update(kw)
    return s


def make(book, s, log=None):
    path = os.path.join(tempfile.mkdtemp(dir=TMP), "book.pdf")
    build_pdf(apply_info(copy.deepcopy(book), dict(s)), dict(s), path, log=log or (lambda m: None))
    return path


def lines_of(path):
    """Every page's text lines: [(top, text, left, right)] (body pages only - no page numbers)."""
    out = []
    with pdfplumber.open(path) as pdf:
        for pg in pdf.pages:
            rows = {}
            for c in pg.chars:
                rows.setdefault(round(c["top"], 1), []).append(c)
            out.append([(t, "".join(c["text"] for c in sorted(v, key=lambda c: c["x0"])),
                         min(c["x0"] for c in v), max(c["x1"] for c in v)) for t, v in sorted(rows.items())])
    return out, pdf.pages[0].width


def test_pdf(path):
    """A small PDF made with ReportLab: two pages of text and a picture."""
    from reportlab.pdfgen import canvas
    from reportlab.lib.utils import ImageReader
    from PIL import Image
    c = canvas.Canvas(path, pagesize=(420, 595))
    for pg in range(3):
        c.setFont("Times-Bold", 16)
        c.drawString(54, 540, f"Chapter {pg + 1}")
        c.setFont("Times-Roman", 11)
        for i in range(25):
            c.drawString(54, 510 - i * 15, f"Line {i} of page {pg + 1}: ordinary text that runs across the page.")
        b = io.BytesIO()
        Image.new("RGB", (120, 80), (40 * pg, 120, 200)).save(b, "PNG")
        b.seek(0)
        c.drawImage(ImageReader(b), 120, 60, width=120, height=80)
        c.showPage()
    c.save()


# ============================================================================ 1. pdfium and threads
def stress(seconds):
    """(child process) read a PDF source in a thread while drawing pages in this thread, through bf_pdfin."""
    import faulthandler
    faulthandler.enable()
    src, view = os.path.join(TMP, "src.pdf"), os.path.join(TMP, "view.pdf")
    test_pdf(src)
    test_pdf(view)
    stop = time.time() + seconds
    reads, draws, errors = [0], [0], []

    def worker():
        while time.time() < stop:
            try:
                s = settings(source_mode="file", source_path=src, pdf_mode=PDF_MODES[1], include_images=True)
                load_book(s, log=lambda m: None)
                reads[0] += 1
            except Exception as e:                       # noqa: BLE001
                errors.append(repr(e))
    t = threading.Thread(target=worker, daemon=True)
    t.start()
    while time.time() < stop:
        doc = bf_pdfin.open_pdf(view)
        for i in range(bf_pdfin.page_count(doc)):
            bf_pdfin.render_page(doc, i, 1.5)
            draws[0] += 1
        bf_pdfin.close_pdf(doc)
    t.join(30)
    print(f"RESULT {reads[0]} {draws[0]} {len(errors)}", flush=True)


if len(sys.argv) > 2 and sys.argv[1] == "--stress":
    stress(float(sys.argv[2]))
    sys.exit(0)

print("== 1. PDF engine and threads")
ok_runs, detail = 0, []
for run in range(3):
    r = subprocess.run([sys.executable, os.path.abspath(__file__), "--stress", "6"], capture_output=True, text=True,
                       timeout=180, env=dict(os.environ))
    res = [ln for ln in r.stdout.splitlines() if ln.startswith("RESULT ")]
    if r.returncode == 0 and res and res[-1].split()[3] == "0" and int(res[-1].split()[1]) > 0:
        ok_runs += 1
    detail.append((r.returncode, res[-1] if res else (r.stderr or "")[-300:]))
check(ok_runs == 3, f"a PDF source read while pages are drawn, 3 runs: no crash, no error {detail}")
import inspect                                                         # noqa: E402
import BookForge as BF                                                 # noqa: E402
import bf_placement                                                    # noqa: E402
src = inspect.getsource(BF.PreviewWindow) + inspect.getsource(bf_placement.PlacementWindow)
check("pypdfium2" not in src and "PdfDocument(" not in src and "bf_pdfin.render_page" in src and
      "bf_pdfin.open_pdf" in src and "bf_pdfin.close_pdf" in src,
      "the preview and page-placement windows draw pages only through bf_pdfin's lock")

# ============================================================================ 2. long links
print("== 2. Long links and words stay on the page")
url = "https://archiveofourown.org/works/123456/chapters/" + "-".join(f"segment{i}" for i in range(16))
words = "Some ordinary words before the link so that it starts in the middle of a line, then "
for kw in ({}, {"align": "Left"}, {"hyph_lang": "None"}, {"page_size": "Letter (8.5 x 11 in)"}):
    s = settings(toc=False, title_page=False, **kw)
    said = []
    book = Book(title="L", author="A", chapters=[Chapter("C", blocks=[
        Block("para", words + url + " and more ordinary words after it. " + LOREM * 3),
        Block("para", "A long link alone: " + url + url.replace("https://", "/"))])])
    rows, W = lines_of(make(book, s, said.append))
    right = W - float(s["margin_outer"]) * 72
    over = [r for pg in rows for r in pg if r[3] > W - float(s["margin_inner"]) * 72 + 0.5 and r[3] > right + 0.5]
    text = "".join(r[1] for pg in rows for r in pg).replace(" ", "").replace("-", "")
    check(not over and url.replace("-", "") in text,
          f"{kw or 'default'}: the link is broken at the line ends, nothing past the margin, every letter printed "
          f"({len(over)} line(s) past the margin)")
s = settings(toc=False, title_page=False)
plain_book = Book(title="P", author="A", chapters=[Chapter("C", blocks=[Block("para", LOREM * 10)])])
said = []
make(plain_book, s, said.append)
check(not any("Links longer than a line" in m for m in said), "paragraphs without long links: no note")
said = []
make(Book(title="L", author="A", chapters=[Chapter("C", blocks=[Block("para", words + url)])]), s, said.append)
check(any("Links longer than a line" in m for m in said), "a long link: the log says how it is printed")

# ============================================================================ 3. no empty line at the page top
print("== 3. Poems and chat logs over a page break")
for name, block in (("a poem (verse block)", Block("verse", lines=[f"Line {i} of the poem" if i % 8 else ""
                                                                     for i in range(300)])),
                    ("a chat log (line breaks)", Block("para", "<br/>".join(f"Line {i} of the chat"
                                                                            for i in range(300)))),
                    ("a long chat log (pieces)", Block("para", "<br/>".join(f"Line {i} of the chat log, a long one"
                                                                            for i in range(2500))))):
    s = settings(toc=False, title_page=False)
    rows, W = lines_of(make(Book(title="V", author="A", chapters=[Chapter("C", blocks=[block])]), s))
    tops = [pg[0][0] for pg in rows[1:] if pg and "Line" in pg[0][1]]
    first_body = rows[1][0][0] if len(rows) > 1 and rows[1] else None
    printed = [r[1] for pg in rows for r in pg if r[1].startswith("Line ")]
    want = [ln for ln in (block.lines if block.kind == "verse" else
                          [x for x in block.text.split("<br/>")]) if ln]
    top_line = float(s["margin_top"]) * 72
    gaps = [t for t in tops if t > min(tops) + 1] if tops else ["no pages"]
    check(printed == want and not gaps,
          f"{name}: every line once and in order ({len(printed)}/{len(want)}); every continued page starts with "
          f"text at the top of the text area (first lines at {sorted(set(round(t, 1) for t in tops))[:3]})")
# a stanza break exactly at a page break is not doubled; stanza breaks inside a page stay
s = settings(toc=False, title_page=False)
verse = Block("verse", lines=[(f"Line {i}" if i % 5 else "") for i in range(1, 400)])
rows, W = lines_of(make(Book(title="V", author="A", chapters=[Chapter("C", blocks=[verse])]), s))
gaps_inside = 0
for pg in rows:
    tops = [t for t, txt, _a, _b in pg if txt.startswith("Line ")]
    steps = [round(b - a, 1) for a, b in zip(tops, tops[1:])]
    if steps:
        base = min(steps)
        gaps_inside += sum(1 for x in steps if x > base * 1.5)
check(gaps_inside > 50, f"empty lines between stanzas are kept inside pages ({gaps_inside} stanza gaps)")

# ============================================================================ 4. indents wider than the text
print("== 4. Indents wider than the text area")
small = dict(page_size="Custom", custom_w=2.6, custom_h=4.0, margin_inner=0.5, margin_outer=0.5, margin_top=0.5,
             margin_bottom=0.5, toc=False, title_page=False)
quotes = [Block("quote", f"Quote {i}. " + LOREM * 2, indent=8) for i in range(20)]
said = []
p = make(Book(title="I", author="A", chapters=[Chapter("C", blocks=quotes)]), settings(**small), said.append)
rows, W = lines_of(p)
widths = [r[3] - r[2] for pg in rows for r in pg if r[1].startswith(("Quote", "Lorem")) or " " in r[1]]
check(len(rows) < 80 and widths and max(widths) >= 60,
      f"20 quotes indented 2 in on a page whose text is 1.6 in wide: {len(rows)} pages (were 264), lines up to "
      f"{max(widths) if widths else 0:.0f} pt wide")
check(any("indents were wider" in m for m in said), "the log says the indents were made smaller")
text = " ".join(r[1] for pg in rows for r in pg)
check(all(f"Quote {i}." in text for i in range(20)), "every quote is printed")
s = settings(toc=False, title_page=False)
normal = [Block("quote", "A quote. " + LOREM, indent=2), Block("para", LOREM, indent=3)]
said = []
make(Book(title="I", author="A", chapters=[Chapter("C", blocks=normal)]), s, said.append)
check(not any("indents were wider" in m for m in said), "ordinary indents: unchanged, no note")

# ============================================================================ 5. very long chapter titles
print("== 5. A chapter title longer than a page")
title = " ".join(["Title"] * 2000)
said = []
book = Book(title="T", author="A", chapters=[Chapter(title, blocks=[Block("para", LOREM)]),
                                            Chapter("Second chapter", blocks=[Block("para", LOREM)])])
try:
    p = make(book, settings(), said.append)
    err = None
except Exception as e:                                   # noqa: BLE001
    p, err = None, f"{type(e).__name__}: {e}"
check(err is None, f"the book is made ({err})")
if p:
    with pdfplumber.open(p) as pdf:
        texts = [pg.extract_text() or "" for pg in pdf.pages]
    toc = next((t for t in texts if "CONTENTS" in t[:40]), "")
    body = " ".join(texts)
    check("…" in toc and "second chapter" in toc.lower() and toc.count("Title") < 600,
          "the contents shows the beginning of the long title with ... and the next chapter")
    check(body.count("Title") >= 2000, "the chapter itself prints its whole title")
    check(any("very long title" in m for m in said), "the log says the contents shortens it")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
