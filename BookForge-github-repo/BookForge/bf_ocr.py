"""Reading the words of scanned PDF pages (OCR) with Tesseract, when it is installed (Phase 9).

A scanned PDF is pictures of pages: there is no text in it to rebuild a book from. Tesseract - a free OCR program
(github.com/tesseract-ocr/tesseract) - can recognize the words in such pictures. BookForge doesn't include it and
never needs it: when Tesseract is installed and "Recognize text in scanned pages (OCR)" is ticked, the scanned
pages of a PDF opened with "Rebuild as an editable book" are drawn as pictures, Tesseract reads each one, and its
words come into the book as editable text. Nothing is downloaded and the PDF itself is never changed: the
recognized pages go into a copy in BookForge's own OCR folder (reused when the same PDF is read again with the
same language).

How a page is read: BookForge draws it at 300 dots per inch, Tesseract makes a one-page PDF of it with the
recognized words as a hidden text layer over the picture (as OCR programs do), and the copy's page is that one.
BookForge then reads the copy the way it reads any PDF with an OCR text layer: the words become the book's text,
the page pictures are left out (so nothing prints twice).
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time

from bf_i18n import N_

DPI = 300
PAGE_TIMEOUT = 300                       # seconds Tesseract may take for one page
# The book language (bf_core.CONTENT_LANGUAGES) -> Tesseract's name for its language data. Shahmukhi Punjabi is
# written with the Urdu alphabet, so Tesseract's Urdu data reads it.
LANGS = {"en": "eng", "es": "spa", "pt": "por", "ru": "rus", "tr": "tur", "vi": "vie", "zh-Hans": "chi_sim",
         "ja": "jpn", "hi": "hin", "bn": "ben", "pa-Arab-PK": "urd", "fr": "fra", "de": "deu", "it": "ita",
         "nl": "nld", "pl": "pol", "uk": "ukr", "ar": "ara", "he": "heb", "ko": "kor", "el": "ell",
         "zh-Hant": "chi_tra", "fa": "fas", "ur": "urd"}
OCR_LANGUAGES = ("Automatic", "eng", "spa", "por", "rus", "tur", "vie", "chi_sim", "jpn", "hin", "ben", "urd")
# Where Tesseract's installers put it, when it isn't on the PATH
PLACES = {"win32": [r"%ProgramFiles%\Tesseract-OCR\tesseract.exe", r"%ProgramFiles(x86)%\Tesseract-OCR\tesseract.exe",
                    r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe", r"%LOCALAPPDATA%\Tesseract-OCR\tesseract.exe"],
          "darwin": ["/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract", "/opt/local/bin/tesseract"],
          "linux": ["/usr/bin/tesseract", "/usr/local/bin/tesseract", "/snap/bin/tesseract"]}
INSTALL = {                              # (N_: in the translation catalog; translated where they are shown)
    "win32": N_("Windows: install Tesseract with the installer from the UB Mannheim page "
             "(github.com/UB-Mannheim/tesseract/wiki), keeping the suggested folder (C:\\Program Files\\Tesseract-OCR); "
             "under \"Additional language data\" tick the languages of your books."),
    "darwin": N_("Mac: with Homebrew (brew.sh), type in Terminal: brew install tesseract tesseract-lang"),
    "linux": N_("Linux: install the tesseract-ocr package and the data for your languages, e.g. sudo apt install "
             "tesseract-ocr tesseract-ocr-spa (Debian, Ubuntu) or sudo dnf install tesseract tesseract-langpack-spa "
             "(Fedora)."),
}


class OcrProblem(Exception):
    """OCR couldn't be done (no Tesseract, no data for the language, Tesseract failed): what to do about it."""


def _cancelled_class():
    try:
        from bf_pdf import Cancelled
    except Exception:                               # (bf_pdf not importable: OCR still stops)
        Cancelled = Exception
    return Cancelled


def cancelled():
    """The exception for "stopped with Cancel": bf_pdf.Cancelled, so the window treats it like any Cancel."""
    return _cancelled_class()("OCR cancelled")


# The window's progress line and Cancel for the thread reading the source (set by that thread, read by OCR)
_hooks = threading.local()


def set_hooks(progress=None, stop=None):
    _hooks.progress, _hooks.stop = progress, stop


def _thread_hooks():
    """(progress(text), stopped()) of the thread reading the source - for the threads OCR starts itself."""
    report, stop = getattr(_hooks, "progress", None), getattr(_hooks, "stop", None)

    def progress(text):
        if report is not None:
            try:
                report(text)
            except Exception:
                pass

    def stopped():
        try:
            return bool(stop and stop())
        except Exception:
            return False
    return progress, stopped


def platform_key():
    return "win32" if sys.platform.startswith("win") else "darwin" if sys.platform == "darwin" else "linux"


def install_help():
    return INSTALL[platform_key()]


# for tests: a command that stands in for Tesseract (a list, e.g. [sys.executable, "fake_tesseract.py"])
COMMAND = None


def find_tesseract(s=None):
    """The command that runs Tesseract on this computer (a list), or None when it isn't installed."""
    if COMMAND:
        return list(COMMAND)
    mine = str((s or {}).get("ocr_path") or "").strip().strip('"')
    if mine and os.path.isfile(mine):
        return [mine]
    found = shutil.which("tesseract")
    if found:
        return [found]
    for p in PLACES[platform_key()]:
        p = os.path.expandvars(p)
        if "%" not in p and os.path.isfile(p):
            return [p]
    return None


def _run(cmd, timeout=60, stop=None):
    """Run a command; (returncode, stdout, stderr). Stopped (None, "", "") when stop() turns true."""
    kw = {}
    if platform_key() == "win32":
        kw["creationflags"] = 0x08000000             # CREATE_NO_WINDOW: no console window flashes up
    env = dict(os.environ, OMP_THREAD_LIMIT="1")     # (one thread each: BookForge runs several pages at once)
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, env=env, **kw)
    t0 = time.monotonic()
    while True:
        try:
            out, err = p.communicate(timeout=0.25)
            return p.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace")
        except subprocess.TimeoutExpired:
            if (stop is not None and stop()) or time.monotonic() - t0 > timeout:
                p.kill()
                p.communicate()
                return (None if stop is not None and stop() else -9), "", "timed out"


_LANG_CACHE = {}


def version(cmd):
    try:
        rc, out, err = _run(cmd + ["--version"], 30)
    except OSError:
        return ""
    return ((out or err).strip().splitlines() or [""])[0]


def languages(cmd):
    """The languages Tesseract has data for on this computer (["eng", "spa", ...])."""
    key = tuple(cmd)
    if key not in _LANG_CACHE:
        try:
            rc, out, err = _run(cmd + ["--list-langs"], 30)
        except OSError as e:
            raise OcrProblem(f"Tesseract couldn't be started ({e}). " + install_help()) from e
        names = [ln.strip() for ln in (out + "\n" + err).splitlines()
                 if ln.strip() and " " not in ln.strip() and ":" not in ln and ln.strip() != "osd"]
        _LANG_CACHE[key] = names
    return _LANG_CACHE[key]


def language_for(s, book_lang=""):
    """The Tesseract language to read with: the one chosen for OCR, else the book's language (English when the
    book's language isn't chosen)."""
    chosen = str(s.get("ocr_lang") or "Automatic")
    if chosen != "Automatic":
        return chosen
    lang = s.get("book_language") or "Auto"
    if lang == "Auto":
        lang = book_lang or "en"
    return LANGS.get(lang, LANGS.get(lang.split("-")[0], "eng"))


def check_ready(s, book_lang=""):
    """(command, language) when OCR can run; OcrProblem saying what to install otherwise."""
    cmd = find_tesseract(s)
    if cmd is None:
        raise OcrProblem("Tesseract (the free OCR program BookForge uses to read scanned pages) isn't installed on "
                         "this computer. " + install_help() + " Then read the PDF again.")
    lang = language_for(s, book_lang)
    have = languages(cmd)
    missing = [p for p in lang.split("+") if p not in have]
    if missing:
        raise OcrProblem(f"Tesseract has no data for the language “{'+'.join(missing)}”, so it can't read these "
                         f"pages. Installed: {', '.join(have) or 'none'}. Add that language to Tesseract, or "
                         "choose another OCR language on the Import Book step. " + install_help())
    return cmd, lang


def _cache_dir():
    try:
        import bf_fonts
        base = bf_fonts.appdata_dir()
    except Exception:
        base = tempfile.gettempdir()
    d = os.path.join(base, "ocr")
    os.makedirs(d, exist_ok=True)
    return d


def _file_key(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ocr_pdf(path, pages, s, log=print, book_lang="", workers=None):
    """A copy of the PDF at `path` in which the pages `pages` (0-based) carry Tesseract's recognized words as a
    hidden text layer: its path. The PDF itself isn't changed. Raises OcrProblem (nothing could be read) or
    bf_pdf.Cancelled (Cancel)."""
    import pypdfium2 as pdfium
    from bf_pdfin import PDFIUM_LOCK, render_page

    cmd, lang = check_ready(s, book_lang)
    report, _stopped = _thread_hooks()
    pages = sorted(set(pages))
    key = hashlib.sha1(f"{_file_key(path)}|{lang}|{DPI}|{pages}|{version(cmd)}".encode()).hexdigest()[:20]
    out = os.path.join(_cache_dir(), f"{key}.pdf")
    if os.path.isfile(out):
        log(f"OCR: {len(pages)} scanned page(s) were read before with the same language ({lang}) - that text "
            "is used again.")
        return out
    log(f"OCR: reading the words of {len(pages)} scanned page(s) with Tesseract ({lang}). This takes a few "
        "seconds a page.")
    work = tempfile.mkdtemp(prefix="bf_ocr_")
    src = None
    try:
        with PDFIUM_LOCK:
            src = pdfium.PdfDocument(path)
        done, failed, lock = {}, {}, threading.Lock()
        todo = list(pages)
        n_workers = workers or max(1, min(4, (os.cpu_count() or 2) - 1, len(pages)))

        def one():
            while True:
                with lock:
                    if not todo or _stopped():
                        return
                    i = todo.pop(0)
                img, _size, _rot = render_page(src, i, DPI / 72.0)
                png = os.path.join(work, f"p{i:05d}.png")
                img.save(png, dpi=(DPI, DPI))
                del img
                base = os.path.join(work, f"p{i:05d}")
                try:
                    rc, _out, err = _run(cmd + [png, base, "-l", lang, "--dpi", str(DPI), "pdf"], PAGE_TIMEOUT,
                                         stop=_stopped)
                except OSError as e:
                    rc, err = -1, str(e)
                with lock:
                    if rc == 0 and os.path.isfile(base + ".pdf"):
                        done[i] = base + ".pdf"
                    elif rc is not None:
                        failed[i] = (err or "").strip().splitlines()[-1:] or [f"exit code {rc}"]
                    k = len(done) + len(failed)
                report(f"Recognizing text (OCR): page {k} of {len(pages)}")
                try:
                    os.remove(png)
                except OSError:
                    pass

        threads = [threading.Thread(target=one, daemon=True) for _ in range(n_workers)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        if _stopped():
            raise cancelled()
        if failed:
            where = ", ".join(str(i + 1) for i in sorted(failed)[:10]) + ("..." if len(failed) > 10 else "")
            first = failed[sorted(failed)[0]][0]
            if not done:
                raise OcrProblem(f"Tesseract couldn't read the scanned pages ({first}). The PDF wasn't changed.")
            log(f"WARNING: OCR: Tesseract couldn't read page(s) {where} ({first}); they stay scanned pictures.")
        with PDFIUM_LOCK:
            for i in sorted(done):
                one_page = pdfium.PdfDocument(done[i])
                src.del_page(i)
                src.import_pages(one_page, [0], index=i)
                one_page.close()
            tmp = out + ".part"
            src.save(tmp)
        os.replace(tmp, out)
        log(f"OCR: {len(done)} page(s) read. OCR can misread letters - check the text.")
        return out
    finally:
        if src is not None:
            with PDFIUM_LOCK:
                src.close()
        shutil.rmtree(work, ignore_errors=True)
