"""Checks for PDFs rebuilt as editable books (BF-014, BF-015, BF-016; plain Python - run:
python tests/test_pdf_rebuild_fidelity.py).

Pictures: a figure and pictures that contain letters (a sign, a chat screenshot) next to real text come in once
each, in order; a scanned page with an OCR text layer (invisible, or under the picture) gives its text once and no
page picture; a picture cropped in the PDF comes in cropped (the words hidden around it stay hidden) and in its
place; a picture inside a form XObject comes in where it is on the page; a picture with words printed on it keeps
both, with a note; a plain paper-coloured page background isn't a picture. Scans: a PDF of page pictures only
stops with clear advice; pages without text in a text PDF are named in a warning (pictures off) or kept as
pictures (on); OCR text is reported. Footnotes: markers become superscripts, each note follows the paragraph with
its marker, notes of two lines and notes going on to the next page are one note, a note whose marker isn't found
stays after its page's text with a warning; every word of the PDF is in the book once. "Keep the pages as they
are" gives the same pages as before. Preview = print PDF, editor round trip and projects keep it all.
Synthetic PDFs only. Nothing needs the internet.
"""
import copy
import io
import os
import re
import sys
import tempfile

try:
    sys.stdout.reconfigure(errors="backslashreplace")     # (a Windows console can't show every letter printed)
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
TMP = tempfile.mkdtemp(prefix="bf_pdfin_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["HOME"] = os.path.join(TMP, "home")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"
os.makedirs(os.environ["APPDATA"], exist_ok=True)

import pdfplumber                                                     # noqa: E402
from PIL import Image, ImageChops, ImageDraw, ImageStat               # noqa: E402
from reportlab.lib.utils import ImageReader                           # noqa: E402
from reportlab.pdfgen import canvas                                   # noqa: E402

import bf_edit                                                        # noqa: E402
import bf_pdfin                                                       # noqa: E402
from bf_build import build_preview, run_build                         # noqa: E402
from bf_core import DEFAULTS, apply_info, load_book, plain            # noqa: E402

FAILS = []
REBUILD = "Rebuild as an editable book"
W, H = 396, 612


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


def settings(path, **kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="file", source_path=path,
             pdf_mode=REBUILD, toc=False, title_page=False, fmt_pdf=True, fmt_impose=False, fmt_cover=False,
             fmt_epub=False, fmt_docx=False, fmt_html=False, fmt_txt=False)
    s.update(kw)
    return s


def reader(im):
    b = io.BytesIO()
    im.save(b, "PNG")
    b.seek(0)
    return ImageReader(b)


def pdf_path(name):
    return os.path.join(TMP, name + ".pdf")


def read(name, log=None, **kw):
    return load_book(settings(pdf_path(name), **kw), log=(log.append if log is not None else None))


def blocks(b):
    return [(x.kind, x.image if x.kind == "image" else (x.text or "")) for ch in b.chapters for x in ch.blocks]


# ------------------------------------------------------------------------------------------------ fixtures
def scan_picture(lines, figure=False):
    im = Image.new("L", (800, 1236), 255)
    d = ImageDraw.Draw(im)
    y = 120
    for i, t in enumerate(lines):
        if figure and i == 4:
            d.rectangle((150, y, 650, y + 300), fill=90)
            y += 340
        d.text((90, y), t, fill=0)
        y += 48
    return im


def ocr_layer(c, lines, mode=3, figure=False):
    t = c.beginText()
    t.setTextRenderMode(mode)
    t.setFont("Times-Roman", 12.6)
    y = 120
    for i, s in enumerate(lines):
        if figure and i == 4:
            y += 340
        t.setTextOrigin(44.5, H - (y + 22) * H / 1236)
        t.textOut(s)
        y += 48
    c.drawText(t)


def scan_lines(pg, n=16):
    return [f"Scanned page {pg} line {i + 1} of an old printed book." for i in range(n)]


def make_fixtures():
    # figures and pictures with letters next to real text
    c = canvas.Canvas(pdf_path("figures"), pagesize=(W, H))
    c.setFont("Times-Bold", 16)
    c.drawString(54, 560, "Chapter 1")
    y = 530
    for i in range(6):
        c.setFont("Times-Roman", 11)
        c.drawString(54, y, f"Body line {i + 1} of normal selectable text in the first chapter.")
        y -= 15
    c.drawImage(reader(Image.new("RGB", (300, 160), (90, 140, 200))), 54, 300, 288, 140)
    c.setFont("Times-Roman", 9)
    c.drawString(54, 285, "Figure 1. A plain blue figure.")
    c.setFont("Times-Roman", 11)
    c.drawString(54, 260, "More body text after the figure.")
    c.showPage()
    c.setFont("Times-Bold", 16)
    c.drawString(54, 560, "Chapter 2")
    c.setFont("Times-Roman", 11)
    c.drawString(54, 530, "The sign said WELCOME HOME in large letters:")
    sign = Image.new("RGB", (300, 160), (230, 200, 120))
    ImageDraw.Draw(sign).text((40, 70), "WELCOME HOME", fill=(0, 0, 0))
    c.drawImage(reader(sign), 54, 360, 288, 150)
    c.drawString(54, 340, "A screenshot of a chat follows.")
    chat = Image.new("RGB", (300, 80), (230, 230, 230))
    ImageDraw.Draw(chat).text((10, 30), "Alice: hi Bob", fill=(0, 0, 0))
    c.drawImage(reader(chat), 54, 250, 288, 77)
    c.drawString(54, 230, "The end of chapter two.")
    c.showPage()
    c.save()
    # scans: picture only; OCR text invisible over it; OCR text drawn under it
    for name, mode in (("scan", None), ("scan_ocr", 3), ("scan_under", 0)):
        c = canvas.Canvas(pdf_path(name), pagesize=(W, H))
        for pg in (1, 2):
            if mode == 0:
                ocr_layer(c, scan_lines(pg), mode=0)
            c.drawImage(reader(scan_picture(scan_lines(pg))), 0, 0, W, H)
            if mode == 3:
                ocr_layer(c, scan_lines(pg))
            c.showPage()
        c.save()
    # a text PDF with a scanned page (no text) in the middle
    c = canvas.Canvas(pdf_path("mixed"), pagesize=(W, H))
    for pg in (1, 2, 3):
        if pg == 2:
            c.drawImage(reader(scan_picture(scan_lines(2))), 0, 0, W, H)
        else:
            y = 530
            for i in range(24):
                c.setFont("Times-Roman", 11)
                c.drawString(54, y, f"Typed page {pg} line {i + 1} of ordinary selectable text.")
                y -= 15
        c.showPage()
    c.save()
    # a cropped picture whose hidden part has words; a picture in a form XObject; a caption on a picture
    big = Image.new("RGB", (600, 400), "white")
    d = ImageDraw.Draw(big)
    for yy in range(10, 400, 24):
        d.text((10, yy), "HIDDEN WORDS AROUND THE PICTURE " * 2, fill="black")
    d.rectangle((150, 100, 450, 300), fill=(60, 120, 200))

    def body(c, y0, tag):
        y = y0
        for i in range(6):
            c.setFont("Times-Roman", 11)
            c.drawString(54, y, f"{tag} line {i + 1} of ordinary body text that runs across the page width here.")
            y -= 15
        return y
    c = canvas.Canvas(pdf_path("clipped"), pagesize=(420, 595))
    y = body(c, 510, "Before")
    c.saveState()
    p = c.beginPath()
    p.rect(135, y - 110, 150, 100)
    c.clipPath(p, stroke=0, fill=0)
    c.drawImage(reader(big), 60, y - 160, width=300, height=200)
    c.restoreState()
    body(c, y - 125, "After")
    c.showPage()
    c.save()
    c = canvas.Canvas(pdf_path("form"), pagesize=(420, 595))
    c.beginForm("pic")
    c.drawImage(reader(Image.new("RGB", (150, 100), (200, 60, 60))), 0, 0, width=150, height=100)
    c.endForm()
    y = body(c, 510, "Before")
    c.saveState()
    c.translate(130, y - 115)
    c.doForm("pic")
    c.restoreState()
    body(c, y - 130, "After")
    c.showPage()
    c.save()
    c = canvas.Canvas(pdf_path("overlay"), pagesize=(420, 595))
    y = body(c, 510, "Before")
    c.drawImage(reader(Image.new("RGB", (300, 160), (200, 140, 60))), 110, y - 110, width=200, height=100)
    c.setFont("Times-Italic", 9)
    c.drawString(120, y - 60, "Caption written on the picture")
    body(c, y - 125, "After")
    c.showPage()
    c.save()
    # a pale paper texture behind every page
    tex = Image.new("RGB", (400, 618), (246, 238, 220))
    d = ImageDraw.Draw(tex)
    for k in range(0, 618, 7):
        d.line((0, k, 400, k + 3), fill=(240, 230, 210))
    c = canvas.Canvas(pdf_path("background"), pagesize=(W, H))
    for pg in (1, 2):
        c.drawImage(reader(tex), 0, 0, W, H)
        y = 530
        for i in range(24):
            c.setFont("Times-Roman", 11)
            c.drawString(54, y, f"Page {pg} line {i + 1} printed on a paper-coloured page.")
            y -= 15
        c.showPage()
    c.save()
    # footnotes
    c = canvas.Canvas(pdf_path("notes"), pagesize=(W, H))

    def line(y, text, marks=(), x0=54):
        x = x0
        words_ = text.split()
        by = dict(marks)
        seg = []
        for i, w in enumerate(words_):
            seg.append(w)
            if i in by or i == len(words_) - 1:
                s = (" " if x > x0 else "") + " ".join(seg)
                c.setFont("Times-Roman", 11)
                c.drawString(x, y, s)
                x += c.stringWidth(s, "Times-Roman", 11)
                seg = []
                if i in by:
                    c.setFont("Times-Roman", 7)
                    c.drawString(x + 0.5, y + 4, by[i])
                    x += 0.5 + c.stringWidth(by[i], "Times-Roman", 7)

    def note(y, mark, text):
        if mark:
            c.setFont("Times-Roman", 6)
            c.drawString(54, y + 3, mark)
        c.setFont("Times-Roman", 8)
        c.drawString(60, y, text)
    c.setFont("Times-Bold", 16)
    c.drawString(54, 560, "Chapter 1")
    rows = [("Alpha paragraph line one has the first marker here", [(8, "1")], 54),
            ("and it carries on for a second line to the end.", [], 54),
            ("Beta paragraph starts with an indent and keeps going", [], 72),
            ("with a second marker after this word and more text", [(6, "2")], 54),
            ("until it ends at the end of this third line here.", [], 54),
            ("Gamma paragraph mentions a starred aside right", [(5, "*")], 72),
            ("and then runs on over the page break, where it", [], 54)]
    y = 530
    for t, m, x0 in rows:
        line(y, t, m, x0)
        y -= 15
    c.setLineWidth(0.5)
    c.line(54, 120, 150, 120)
    note(108, "1", "The first note, short.")
    note(97, "2", "The second note is long enough that it needs two lines")
    note(87, "", "of small type at the bottom of the first page.")
    note(76, "*", "The starred note, which goes on to the next page where")
    c.setFont("Times-Roman", 9)
    c.drawCentredString(W / 2, 40, "1")
    c.showPage()
    rows = [("its last line has a dagger marker in it now", [(8, "†")], 54),
            ("and the paragraph finally ends on this line.", [], 54),
            ("Delta paragraph has the third numbered marker", [(6, "3")], 72),
            ("and ends here at last with nothing more to say.", [], 54)]
    y = 560
    for t, m, x0 in rows:
        line(y, t, m, x0)
        y -= 15
    c.line(54, 130, 150, 130)
    note(118, "", "it finishes: the end of the starred note.")
    note(107, "†", "The dagger note.")
    note(96, "3", "The third note.")
    note(85, "9", "A note whose marker isn't in the text.")
    c.setFont("Times-Roman", 9)
    c.drawCentredString(W / 2, 40, "2")
    c.showPage()
    c.save()


make_fixtures()

print("== 1. Pictures next to real text (unchanged)")
b = read("figures", include_images=True)
seq = [k for k, _ in blocks(b)]
texts = " ".join(plain(t) for k, t in blocks(b) if k != "image")
check(seq.count("image") == 3 and "WELCOME HOME in large letters" in texts and texts.count("chat follows") == 1,
      f"a figure, a sign and a chat screenshot: three pictures, the text once ({seq})")
order = [k for k, t in blocks(b) if k == "image" or "follows" in t or "large letters" in t or "end of chapter" in t]
check(order[-5:] == ["para", "image", "para", "image", "para"], f"... in their places ({order})")

print("== 2. Scans")
for name in ("scan_ocr", "scan_under"):
    for imgs in (False, True):
        log = []
        b = read(name, log, include_images=imgs)
        bl = blocks(b)
        text = " ".join(plain(t) for k, t in bl if k != "image")
        check(not any(k == "image" for k, _ in bl) and text.count("Scanned page 1 line 1 ") == 1 and
              "page 2 line 16" in text,
              f"{name}, pictures {'on' if imgs else 'off'}: the OCR text once, no page picture over it")
        check(any("comes from OCR" in m for m in log), "... the log says the text comes from OCR")
try:
    read("scan")
    check(False, "a PDF of page pictures only stops with advice")
except bf_pdfin.PdfProblem as e:
    check("Keep the pages as they are" in str(e) and "OCR" in str(e),
          "a PDF of page pictures only stops with advice: keep the pages as they are, or OCR it first")
log = []
b = read("mixed", log)
text = " ".join(plain(t) for _k, t in blocks(b))
check("Typed page 1 line 24" in text and "Typed page 3 line 1 " in text and
      any("WARNING" in m and "page(s) 2" in m and "no text" in m for m in log),
      "a page without text, pictures off: a warning names it (before: left out silently)")
log = []
b = read("mixed", log, include_images=True)
seq = [(k, plain(t)[:16] if k != "image" else "IMG") for k, t in blocks(b)]
ix = [k for k, _ in seq].index("image") if any(k == "image" for k, _ in seq) else -1
check(ix > 0 and "page 1" in seq[ix - 1][1] and "page 3" in seq[ix + 1][1],
      f"... pictures on: kept as a picture between pages 1 and 3 ({seq})")

print("== 3. Cropped, form and captioned pictures, page backgrounds")
b = read("clipped", include_images=True)
bl = blocks(b)
pic = [t for k, t in bl if k == "image"]
im = Image.open(io.BytesIO(pic[0])).convert("RGB") if pic else None
check(im is not None and abs(im.width / im.height - 1.5) < 0.05,
      f"a cropped picture comes in cropped ({im.size if im else None}, the part that shows is 150 x 100 pt)")
if im is not None:
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(pdf_path("clipped"))
    page = doc[0].render(scale=2).to_pil().convert("RGB")
    doc.close()
    y = 510 - 6 * 15
    region = page.crop((135 * 2, (595 - (y - 10)) * 2, 285 * 2, (595 - (y - 110)) * 2)).resize(im.size)
    diff = ImageStat.Stat(ImageChops.difference(region, im).convert("L")).mean[0]
    check(diff < 12, f"... and looks as the page shows it, no hidden words around it (difference {diff:.1f})")
check([k for k, _ in bl] == ["para", "image", "para"] and plain(bl[0][1]).count("Before line") == 6,
      f"... in its place after the paragraph above it, which stays whole ({[k for k, _ in bl]})")
b = read("form", include_images=True)
check([k for k, _ in blocks(b)] == ["para", "image", "para"], "a picture inside a form XObject: in its place")
log = []
b = read("overlay", log, include_images=True)
bl = blocks(b)
check([k for k, _ in bl] == ["para", "image", "para", "para"] and "Caption written" in plain(bl[2][1]) and
      any("words printed on them" in m for m in log),
      "a picture with a caption printed on it: both kept, the log says to check them")
log = []
b = read("background", log, include_images=True)
check(not any(k == "image" for k, _ in blocks(b)) and any("page background" in m for m in log),
      "a plain paper-coloured page background isn't a picture")

print("== 4. Footnotes")
for kw in ({}, {"keep_format": True}, {"include_images": True}):
    log = []
    b = read("notes", log, **kw)
    bl = [plain(t) for k, t in blocks(b)]
    raw = [t for k, t in blocks(b)]
    ix = {k: next((i for i, t in enumerate(bl) if t.startswith(k)), -1) for k in (
        "Alpha", "1 The first", "Beta", "2 The second", "Gamma", "* The starred", "† The dagger", "Delta",
        "3 The third", "9 A note")}
    check(all(v >= 0 for v in ix.values()) and list(ix.values()) == sorted(ix.values()) and
          ix["1 The first"] == ix["Alpha"] + 1 and ix["2 The second"] == ix["Beta"] + 1 and
          ix["* The starred"] == ix["Gamma"] + 1 and ix["3 The third"] == ix["Delta"] + 1,
          f"{kw or 'standard'}: each note right after the paragraph with its marker ({ix})")
    check(any("here<super>1</super>" in t for t in raw) and any("word<super>2</super> and more" in t for t in raw)
          and any("aside<super>*</super> right" in t for t in raw) and any("<super>†</super>" in t for t in raw),
          "... markers are superscripts, and the text after a marker stays in its paragraph")
    check(any("needs two lines of small type" in t for t in bl) and
          any("next page where it finishes: the end of the starred note." in t for t in bl),
          "... a note of two lines, and a note going on to the next page, are one note each")
    check(any("WARNING" in m and "marker wasn't found" in m for m in log) and
          bl.index(next(t for t in bl if t.startswith("9 A note"))) == len(bl) - 1,
          "... a note whose marker isn't in the text stays after its page's text, with a warning")
    with pdfplumber.open(pdf_path("notes")) as pdf:
        src = sorted(w for pg in pdf.pages for w in re.findall(r"[A-Za-z']+", pg.extract_text() or ""))
    got = sorted(w for t in bl for w in re.findall(r"[A-Za-z']+", t))
    check(src == got, f"... every word of the PDF is in the book once ({len(src)} / {len(got)}; missing "
                      f"{sorted(set(src) - set(got))[:5]}, extra {sorted(set(got) - set(src))[:5]})")
    sups = [m for t in raw for m in re.findall(r"<super>(.*?)</super>", t)]
    check(sorted(sups) == sorted(["1", "2", "*", "\u2020", "3", "1", "2", "*", "\u2020", "3", "9"]),
          f"... every marker once in the text and once on its note ({sups})")

print("== 5. Keep the pages as they are (unchanged)")
for name in ("figures", "clipped", "notes", "scan"):
    out = os.path.join(TMP, name + "_copy.pdf")
    bf_pdfin.copy_pages(pdf_path(name), out, log=lambda m: None)
    with pdfplumber.open(pdf_path(name)) as a, pdfplumber.open(out) as c:
        same = len(a.pages) == len(c.pages) and all((pa.extract_text() or "") == (pc.extract_text() or "") and
                                                    len(pa.images) == len(pc.images) for pa, pc in zip(a.pages, c.pages))
    check(same, f"{name}: the pages as they are - same pages, text and pictures")

print("== 6. Preview, print PDF, editor, project")
s = settings(pdf_path("notes"))
b = load_book(s)
prev = build_preview(apply_info(copy.deepcopy(b), dict(s)), dict(s), log=lambda m: None)
folder, made, _n = run_build(apply_info(copy.deepcopy(b), dict(s)), dict(s), log=lambda m: None)
printed = [m for m in made if m.endswith(" - Print.pdf")][0]


def pages_text(p):
    with pdfplumber.open(p) as pdf:
        return [pg.extract_text() or "" for pg in pdf.pages]


def raised(p):
    with pdfplumber.open(p) as pdf:
        for pg in pdf.pages:
            cs = pg.chars
            for k in range(1, len(cs)):
                if cs[k]["text"] == "1" and cs[k - 1]["text"] == "e" and cs[k]["size"] < cs[k - 1]["size"] and \
                        cs[k]["bottom"] < cs[k - 1]["bottom"]:
                    return True
    return False
check(pages_text(prev["pdf"]) == pages_text(printed), "the preview and the print PDF have the same pages")
check(raised(printed), "a marker prints smaller and raised")
paras = bf_edit.blocks_to_paras(b.chapters[0].blocks) if hasattr(bf_edit, "blocks_to_paras") else None
if paras is not None:
    back = bf_edit.paras_to_blocks(paras)
    check([x.text for x in back] == [x.text for x in b.chapters[0].blocks],
          "Book Editor's round trip keeps the superscript markers and the notes")
proj = os.path.join(TMP, "notes.bookforge")
bf_edit.save_project(proj, b, s, "test")
b2, s2 = bf_edit.load_project(proj)
check(blocks(b2) == blocks(b), "saved in a project and opened again: the same book")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
