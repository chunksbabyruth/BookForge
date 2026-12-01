"""The words BookForge prints into a book, in the book's language (Phase 9; plain Python - run:
python tests/test_book_words_200.py).

With a book language chosen on the Chapters step, BookForge's own words in the book - the contents heading,
THE END, Notes, Summary, Author's Notes, the bookplate line, the e-book's "About this work" and contents page, the
Word file's contents field - are written in that language, in every format; with Auto (and in every project from
before 2.0) they stay English; words you typed yourself are never changed; the interface language doesn't decide
them. Lists in messages use the interface language's separators (、 in Chinese and Japanese, ، in Shahmukhi).
Nothing needs the internet.
"""
import copy
import html
import os
import re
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
TMP = tempfile.mkdtemp(prefix="bf_words_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"

import pdfplumber                                                     # noqa: E402

import bf_core                                                        # noqa: E402
import bf_i18n                                                        # noqa: E402
import bf_matter                                                      # noqa: E402
from bf_build import run_build                                        # noqa: E402
from bf_core import DEFAULTS, apply_info, load_book                   # noqa: E402

FAILS = []


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


SRC = os.path.join(TMP, "book.md")
with open(SRC, "w", encoding="utf-8") as f:
    f.write("# Uno\n\nTexto del primer capítulo, bastante largo para la prueba.\n\n# Dos\n\nMás texto aquí.\n")


def build(**kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="file", source_path=SRC,
             fmt_pdf=True, fmt_impose=False, fmt_epub=True, fmt_docx=True, fmt_html=True, fmt_txt=True,
             the_end=True, bookplate="Separate page", toc=True)
    s.update(kw)
    logs = []
    _f, made, _n = run_build(apply_info(load_book(s), s), s, logs.append)
    out = {"log": logs}
    for m in made:
        if m.endswith("Print.pdf"):
            with pdfplumber.open(m) as pdf:
                out["pdf"] = "\n".join(pg.extract_text() or "" for pg in pdf.pages)
        elif m.endswith(".epub"):
            with zipfile.ZipFile(m) as z:
                out["epub"] = "\n".join(z.read(n).decode("utf-8", "replace") for n in z.namelist() if n.endswith("html"))
        elif m.endswith(".docx"):
            with zipfile.ZipFile(m) as z:
                out["docx"] = html.unescape(re.sub(r"<[^>]+>", "", z.read("word/document.xml").decode("utf-8")))
        elif m.endswith(".html"):
            out["html"] = open(m, encoding="utf-8").read()
        elif m.endswith(".txt"):
            out["txt"] = open(m, encoding="utf-8").read()
    return out


# ---- 1. Spanish chosen: every format
es = build(book_language="es")
W = bf_core.BOOK_WORDS["es"]
for fmt in ("pdf", "epub", "docx", "html", "txt"):
    check(W["THE END"] in es[fmt] and "THE END" not in es[fmt], f"es, {fmt}: THE END is “{W['THE END']}”")
    check(W["CONTENTS"] in es[fmt] or W["Contents"] in es[fmt], f"es, {fmt}: the contents heading is in Spanish")
check(W["This Book Belongs To"] in es["pdf"], "es: the bookplate line is in Spanish")
check("F9" not in es["docx"] or W["Press F9 (or right-click > Update Field) to build the contents."] in es["docx"],
      "es: the Word file's contents field says how to fill it in Spanish")
check(bf_core.book_word({"book_language": "es"}, "Press F9 (or right-click > Update Field) to build the contents.")
      .startswith("Pulsa F9"), "es: the Word contents field's words are Spanish")

# ---- 2. Auto (and every project from before 2.0): English, as before
en = build(book_language="Auto")
for fmt in ("pdf", "epub", "docx", "html", "txt"):
    check("THE END" in en[fmt], f"Auto, {fmt}: THE END stays English (a Spanish text doesn't change it by itself)")
check("CONTENTS" in en["pdf"] and "This Book Belongs To" in en["pdf"], "Auto: CONTENTS and the bookplate line stay "
                                                                       "English")
check(bf_core.book_word({}, "THE END") == "THE END" and bf_core.book_word({"book_language": "Auto"}, "Notes") == "Notes",
      "projects from before 2.0 (no book language) print English words")

# ---- 3. your own words are kept
mine = build(book_language="ja", toc_title="Table of Things", bookplate_text="Robert's books")
check("Table of Things" in mine["pdf"] and "Robert's books" in mine["pdf"],
      "a contents heading and a bookplate line you typed are kept as typed")
end_ja = bf_core.BOOK_WORDS["ja"]["THE END"]
check(all(end_ja in mine[f] for f in ("epub", "docx", "html", "txt")),
      "ja: THE END is “完” in the e-book, Word file, web page and text file")
if any("aren't in any installed font" in m and end_ja in m for m in mine["log"]):
    # (a computer without a font that has Japanese letters - GitHub's Linux machines: BookForge says so in its log)
    print("SKIP  ja: THE END printed as “完” in the PDF (no installed font has Japanese letters here; the log says so)")
else:
    check(end_ja in mine["pdf"], "ja: THE END is “完” in the PDF")

# ---- 4. the interface language doesn't decide the book's words
bf_i18n.set_language("ru")
ru_ui = build(book_language="Auto")
bf_i18n.set_language("en")
check("THE END" in ru_ui["pdf"] and "КОНЕЦ" not in ru_ui["pdf"], "a Russian interface doesn't put Russian words into "
                                                                   "a book whose language isn't chosen")

# ---- 5. front / back page headings follow too
s = dict(DEFAULTS, book_language="bn", an_mode="Collect at the end of the book")
check(bf_matter.section_heading(load_book(dict(s, source_mode="file", source_path=SRC)), s, "notes_page") ==
      bf_core.BOOK_WORDS["bn"]["Notes"], "bn: the Notes pages' heading is in Bengali")

# ---- 6. lists in messages use the interface language's separators
for lang, sep in (("ja", "、"), ("zh-Hans", "、"), ("pa-Arab-PK", "، "), ("es", ", ")):
    bf_i18n.set_language(lang)
    check(bf_i18n.list_join(["a", "b", "c"]) == sep.join("abc"), f"{lang}: a list is written with “{sep.strip()}”")
bf_i18n.set_language("en")
check(bf_i18n.list_join(["a", "b"]) == "a, b", "English lists are unchanged")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
