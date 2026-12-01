"""Scanned PDFs read with OCR (Tesseract, when it is installed) (Phase 9; plain Python - run:
python tests/test_ocr_200.py).

Checked:
- a PDF of scanned pages opened with "Rebuild as an editable book" is recognized as scans; without OCR BookForge
  says what to do - offering OCR when Tesseract is installed, saying how to install it when it isn't;
- OCR is never on by itself, and a PDF with text is read exactly as before with it on;
- with Tesseract installed (SKIPPED when it isn't): a multi-page scan becomes an editable book - its chapters and
  paragraphs, the words right, the page pictures left out - in English, and in Spanish and Chinese when Tesseract
  has those languages (Chinese without spaces between its words); only the scanned pages of a PDF that has text
  pages too are read; the result is reused when the same PDF is read again; the book saves, reopens and builds
  in every format; the PDF itself is never changed;
- errors, with a stand-in for Tesseract (on every computer): no data for the language, Tesseract failing on a
  page, Cancel.
Nothing needs the internet.
"""
import copy
import hashlib
import os
import sys
try:
    sys.stdout.reconfigure(errors="backslashreplace")     # (a Windows console can't show every letter printed)
except Exception:
    pass
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, APP)
TMP = tempfile.mkdtemp(prefix="bf_ocr_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"

import pypdfium2 as pdfium                                            # noqa: E402
from PIL import Image, ImageFilter                                    # noqa: E402

import bf_edit                                                        # noqa: E402
import bf_ocr                                                         # noqa: E402
import bf_pdfin                                                       # noqa: E402
from bf_build import run_build                                        # noqa: E402
from bf_core import DEFAULTS, apply_info, load_book, plain            # noqa: E402
from bf_pdf import Cancelled                                          # noqa: E402

FAILS, SKIPS = [], []


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


def skip(msg):
    print("SKIP  " + msg, flush=True)
    SKIPS.append(msg)


EN = ("# The First Chapter\n\nIt was a bright cold day in April, and the bookbinder was folding signatures at the "
      "long table by the window. She counted the sheets twice, because a missing sheet means a missing story.\n\n"
      "The second paragraph follows here, with more ordinary words about paper, thread and glue.\n\n"
      + ("The press stood ready and the boards were cut to size. " * 12 + "\n\n") * 3
      + "# The Second Chapter\n\nMorning came with rain, and the workshop smelled of paste and leather.\n\n"
      + ("Every signature was sewn on tapes and the spine was rounded by hand. " * 14 + "\n\n") * 3)
ES = ("# El primer capítulo\n\nEra un día frío de abril y la encuadernadora doblaba los pliegos junto a la "
      "ventana. Contó las hojas dos veces, porque una hoja perdida es una historia perdida.\n\n"
      "# El segundo capítulo\n\nLa mañana llegó con lluvia. La prensa estaba lista y las tapas cortadas.\n")
ZH = ("# 第一章\n\n那是四月里一个寒冷的日子，装订工人正在窗边折叠书页。她把纸张数了两遍，因为少一张纸就少一个故事。\n\n"
      "# 第二章\n\n早晨下着雨。压书机已经准备好了。\n")


def text_pdf(md, lang="en", log=None):
    """A book PDF made by BookForge from `md` (pages with text); BookForge's log goes to `log` when given."""
    d = tempfile.mkdtemp(dir=TMP)
    p = os.path.join(d, "src.md")
    with open(p, "w", encoding="utf-8") as f:
        f.write(md)
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=d, source_mode="file", source_path=p, fmt_pdf=True, fmt_impose=False,
             toc=False, title_page=False, page_size="Custom", custom_w=5.5, custom_h=8.5, body_size=12,
             book_language=lang)
    _f, made, _n = run_build(apply_info(load_book(s), s), s, log or (lambda m: None))
    return next(m for m in made if m.endswith("Print.pdf"))


def scan_of(pdf, keep_text=()):
    """The PDF's pages as scans (pictures, slightly turned and blurred); pages in keep_text stay text pages."""
    out = os.path.join(tempfile.mkdtemp(dir=TMP), "scanned.pdf")
    src = pdfium.PdfDocument(pdf)
    new = pdfium.PdfDocument.new()
    for i in range(len(src)):
        if i in keep_text:
            new.import_pages(src, [i])
            continue
        im = src[i].render(scale=200 / 72).to_pil().convert("L").rotate(0.4, fillcolor=255)
        im = im.filter(ImageFilter.GaussianBlur(0.6)).convert("RGB")
        one = os.path.join(TMP, f"page{i}.pdf")
        im.save(one, resolution=200)
        new.import_pages(pdfium.PdfDocument(one), [0])
    new.save(out)
    return out


def read(path, **kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(source_mode="file", source_path=path, pdf_mode="Rebuild as an editable book")
    s.update(kw)
    logs = []
    book = load_book(s, log=logs.append)
    return book, s, logs


def words(book):
    return " ".join(plain(b.text) for ch in book.chapters for b in ch.blocks if getattr(b, "text", "")).split()


def digest(p):
    return hashlib.sha1(open(p, "rb").read()).hexdigest()


EN_PDF = text_pdf(EN)
EN_SCAN = scan_of(EN_PDF)
n_pages = len(pdfium.PdfDocument(EN_SCAN))
src_hash = digest(EN_SCAN)

# ---- 1. a scanned PDF is recognized, and BookForge says what to do
check(not DEFAULTS["pdf_ocr"], "OCR is off unless you tick it")
try:
    read(EN_SCAN)
    check(False, "a scanned PDF without OCR is refused")
except bf_pdfin.PdfProblem as e:
    if bf_ocr.find_tesseract() is not None:
        check(getattr(e, "ocr_offer", False) and "Recognize text in scanned pages (OCR)" in str(e),
              "Tesseract installed: BookForge offers to read the scanned pages")
    else:
        skip("the offer to read the pages: Tesseract isn't installed here")
real_find = bf_ocr.find_tesseract
bf_ocr.find_tesseract = lambda s=None: None
try:
    read(EN_SCAN)
except bf_pdfin.PdfProblem as e:
    check(not getattr(e, "ocr_offer", False) and bf_ocr.install_help() in str(e) and "Tesseract" in str(e),
          "Tesseract not installed: the message says how to install it (for this computer)")
try:
    read(EN_SCAN, pdf_ocr=True)
    check(False, "OCR ticked without Tesseract is refused")
except bf_ocr.OcrProblem as e:
    check("isn't installed" in str(e) and bf_ocr.install_help() in str(e),
          "OCR ticked but Tesseract not installed: a clear message, nothing made")
bf_ocr.find_tesseract = real_find
check(bf_pdfin.scanned_pages(bf_pdfin._read_lines(pdfium.PdfDocument(EN_PDF), print)) == [],
      "a PDF with text has no scanned pages")

# ---- 2. a PDF with text is read as before with OCR on
b1, _s, l1 = read(EN_PDF)
b2, _s, l2 = read(EN_PDF, pdf_ocr=True)
check(words(b1) == words(b2) and not any("OCR" in m for m in l2), "a PDF with text: OCR on changes nothing")

# ---- 3. real OCR with Tesseract
cmd = bf_ocr.find_tesseract()
have = bf_ocr.languages(cmd) if cmd else []
if not cmd or "eng" not in have:
    skip("reading scans with Tesseract: Tesseract (with English) isn't installed here")
else:
    book, s, logs = read(EN_SCAN, pdf_ocr=True)
    want = words(b1)
    got = words(book)
    same = sum(1 for a, b in zip(want, got) if a == b)
    check([c.title for c in book.chapters] == ["The First Chapter", "The Second Chapter"],
          f"{n_pages} scanned pages: the two chapters are found ({[c.title for c in book.chapters]})")
    check(len(got) == len(want) and same >= 0.97 * len(want),
          f"the words are right ({same} of {len(want)} in place)")
    check(len(book.chapters[0].blocks) == len([b for b in b1.chapters[0].blocks]),
          f"the paragraphs are rebuilt ({len(book.chapters[0].blocks)})")
    check(not any(getattr(b, "kind", "") == "image" for ch in book.chapters for b in ch.blocks),
          "the page pictures are left out (the words would print twice)")
    check(any("OCR: reading the words of" in m for m in logs) and any("comes from OCR" in m for m in logs),
          "the log says the pages were read with OCR")
    check(digest(EN_SCAN) == src_hash, "the scanned PDF itself is not changed")
    _b, _s, logs2 = read(EN_SCAN, pdf_ocr=True)
    check(any("were read before" in m for m in logs2) and words(_b) == got,
          "reading the same PDF again reuses the recognized text")
    # mixed: the first page has text, the rest are scans
    mixed = scan_of(EN_PDF, keep_text=(0,))
    mb, _s, mlogs = read(mixed, pdf_ocr=True)
    check(any(f"reading the words of {n_pages - 1} scanned page(s)" in m for m in mlogs) and
          [c.title for c in mb.chapters] == [c.title for c in b1.chapters] and words(mb)[:40] == want[:40],
          "a PDF with text and scanned pages: only the scanned pages are read, and the chapters are found as in the "
          "text PDF")
    # save, reopen, build every format
    proj = os.path.join(TMP, "scan.bookforge")
    out = tempfile.mkdtemp(dir=TMP)
    s.update(open_when_done=False, out_dir=out, fmt_pdf=True, fmt_impose=True, fmt_epub=True, fmt_docx=True,
             fmt_html=True, fmt_txt=True, toc=True)
    bf_edit.save_project(proj, book, s, "2.0.0")
    book2, s2 = bf_edit.load_project(proj)
    check(words(book2) == got, "the recognized book saves and reopens unchanged")
    _f, made, _n = run_build(apply_info(book2, s2), s2, lambda m: None)
    txt = open(next(m for m in made if m.endswith(".txt")), encoding="utf-8").read()
    with zipfile.ZipFile(next(m for m in made if m.endswith(".epub"))) as z:
        ep = " ".join(z.read(n).decode("utf-8") for n in z.namelist() if n.endswith("html"))
    pr = pdfium.PdfDocument(next(m for m in made if m.endswith("Print.pdf")))
    ptxt = " ".join(pg.get_textpage().get_text_range() for pg in pr)
    check(all("bookbinder was folding" in t for t in (txt, ep, ptxt)) and len(made) >= 6,
          f"it builds in every format with the recognized words ({len(made)} files)")
    for lang, md, sample, code in (("es", ES, "encuadernadora doblaba", "spa"),
                                   ("zh-Hans", ZH, "装订工人正在窗边", "chi_sim")):
        if code not in have:
            skip(f"{lang}: Tesseract has no {code} data here")
            continue
        made_log = []
        src_pdf = text_pdf(md, lang, made_log.append)
        if any("aren't in any installed font" in m for m in made_log):
            skip(f"{lang}: no installed font has these letters here, so the test pages print as boxes (the log "
                 "says so) and there is nothing to read")
            continue
        lb, _s, _l = read(scan_of(src_pdf), pdf_ocr=True, book_language=lang)
        t = " ".join(words(lb))
        check(sample in t, f"{lang}: read with Tesseract's {code} data (“{sample}” in {t[:40]}...)")
        if lang == "zh-Hans":
            check("窗 边" not in t and "工人正在窗边" in t and "正在 窗边" not in t,
                  "Chinese: no spaces between its words, also where lines were joined")

# ---- 4. errors, with a stand-in for Tesseract
FAKE = os.path.join(TMP, "fake_tesseract.py")
with open(FAKE, "w", encoding="utf-8") as f:
    f.write("import sys, time\n"
            "a = sys.argv[1:]\n"
            "if a[:1] == ['--version']: print('tesseract 0.0 (stand-in)'); sys.exit(0)\n"
            "if a[:1] == ['--list-langs']: print('List of available languages (2):'); print('eng'); "
            "print('osd'); sys.exit(0)\n"
            "import os\n"
            "if os.environ.get('FAKE_MODE') == 'slow': time.sleep(30)\n"
            "sys.stderr.write('Error: stand-in failure\\n'); sys.exit(1)\n")
bf_ocr.COMMAND = [sys.executable, FAKE]
try:
    try:
        read(EN_SCAN, pdf_ocr=True, ocr_lang="jpn")
        check(False, "no data for the language: refused")
    except bf_ocr.OcrProblem as e:
        check("“jpn”" in str(e) and "Installed: eng" in str(e), "no data for the language: the message names it "
                                                                 "and what is installed")
    try:
        read(EN_SCAN, pdf_ocr=True)
        check(False, "Tesseract failing: refused")
    except bf_ocr.OcrProblem as e:
        check("couldn't read the scanned pages" in str(e) and "stand-in failure" in str(e),
              "Tesseract failing on every page: a clear message with Tesseract's own words")
    os.environ["FAKE_MODE"] = "slow"
    import time
    t0 = time.monotonic()
    bf_ocr.set_hooks(None, lambda: time.monotonic() - t0 > 1.5)
    try:
        read(EN_SCAN, pdf_ocr=True)
        check(False, "Cancel stops OCR")
    except Cancelled:
        check(time.monotonic() - t0 < 10, f"Cancel stops OCR at once ({time.monotonic() - t0:.1f} s)")
    finally:
        bf_ocr.set_hooks(None, None)
        os.environ.pop("FAKE_MODE", None)
finally:
    bf_ocr.COMMAND = None
check(digest(EN_SCAN) == src_hash, "after all of it, the scanned PDF is still unchanged")
check(bf_ocr.LANGS["pa-Arab-PK"] == "urd" and bf_ocr.LANGS["bn"] == "ben" and bf_ocr.LANGS["zh-Hans"] == "chi_sim",
      "every BookForge book language has its Tesseract language (Shahmukhi: Urdu data)")

# ---- 5. the window: the OCR box, the offer when a scanned PDF is met, Cancel
try:
    import tkinter
    tkinter.Tk().destroy()
    have_display = True
except Exception as ex:                                              # noqa: BLE001
    have_display = False
    skip(f"window checks (no display: {ex})")
if have_display and cmd and "eng" in have:
    import time
    from tkinter import messagebox
    SAID = []
    for k in ("askyesno", "showinfo", "showerror", "showwarning", "askokcancel"):
        setattr(messagebox, k, (lambda kind: (lambda title="", message="", **kw: SAID.append((kind, title, message))
                                              or True))(k))
    import BookForge as BF
    app = BF.App()
    app._no_save = True
    errors = []
    app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a)))

    def wait(cond, sec=180):
        end = time.time() + sec
        while time.time() < end:
            app.update()
            if cond():
                return True
            time.sleep(0.02)
        return False

    check(app.var("pdf_ocr").get() is False and app.var("ocr_lang").get() == "Automatic" and
          "Tesseract reads the words" in app.ocr_note.cget("text"),
          "the Import Book step has the OCR box (off), its language (Automatic) and says Tesseract is installed")
    fresh = scan_of(EN_PDF)                         # (not read before: no reused text)
    app.var("source_mode").set("file")
    app.var("pdf_mode").set("Rebuild as an editable book")
    wait(lambda: not app.busy, 5)
    app.var("source_path").set(fresh)
    app.scan(force=True)
    asked = wait(lambda: any(k == "askyesno" and "Tesseract" in m for k, _t, m in SAID), 120)
    check(asked, "a scanned PDF: BookForge asks whether to read its words with Tesseract")
    done = wait(lambda: not app.busy and app.book is not None and len(app.book.chapters) == 2, 240)
    check(done and app.var("pdf_ocr").get() is True,
          f"answering yes ticks the box and reads the book ({len(app.book.chapters) if app.book else 0} chapters)")
    check(not errors, f"no errors in the window ({errors[:1]})")
    app.destroy()

print(f"\n{len(FAILS)} failure(s), {len(SKIPS)} skipped")
sys.exit(1 if FAILS else 0)
