"""Title Case (contents and chapter titles) keeps Roman numerals and works in every alphabet (2026-12-01).

Before: "CHAPTER III" became "Chapter Iii" on a Title Case contents page (and "Henry VIII" "Henry Viii"); a word
starting with an accented or non-Latin letter got its second letter in capitals ("áNgel", "éCole") or none at all
("глава 1. маяк"); "1st" became "1St" (a word starting with a digit is otherwise as before: "Scene 1A").
Checked: the function itself on many titles (the numerals kept, words that look like numerals - "Mix", "Civil",
"Dim" - kept as words, the small words, hyphens, quotes, Mr. / St. abbreviations as before); the contents page and
the chapter titles of real books (English with Roman numerals, Russian, Spanish); "As written" and UPPERCASE as
before; and the window's sample page writes Title Case the same way (with a display).
2.2.0: the first word after ":", a dash, "?", "!" or a numbered full stop is capitalised ("Chapter 1: The Keeper's
Bargain" - before, "the"), and in a title that isn't all in capitals, words written with capitals inside them are kept
("NASA", "McDonald's", "iPhone"; before, "Nasa", "Mcdonald's", "Iphone").
Run: python tests/test_title_case_200.py"""
import copy
import os
import sys
import tempfile

try:
    sys.stdout.reconfigure(errors="backslashreplace")     # (a Windows console can't show every letter printed)
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
TMP = tempfile.mkdtemp(prefix="bf_titlecase_")
os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
FAILS = []


def check(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg, flush=True)
    if not ok:
        FAILS.append(msg)


import pdfplumber                                        # noqa: E402
import bf_core                                           # noqa: E402
from bf_build import run_build                           # noqa: E402
from bf_pdf import apply_case, title_case                # noqa: E402

# ---------------------------------------------------------------- 1. the function
print("== title_case ==")
CASES = {
    "CHAPTER III": "Chapter III", "chapter iii": "Chapter III", "Chapter vi": "Chapter VI",
    "CHAPTER XIV: THE RETURN": "Chapter XIV: The Return", "CHAPTER III. THE STAIR": "Chapter III. The Stair",
    "PART II — THE HOUSE": "Part II — The House", "III. THE STORM": "III. The Storm",
    "12. the sea": "12. The Sea", "BOOK I": "Book I", "ACT II, SCENE III": "Act II, Scene III",
    "CHAPTER LI": "Chapter LI", "CHAPTER III (CONTINUED)": "Chapter III (Continued)", "(XII)": "(XII)",
    "HENRY VIII AND HIS WIVES": "Henry VIII and His Wives", "WORLD WAR II": "World War II",
    # words made of numeral letters stay words
    "THE MIX TAPE": "The Mix Tape", "MR. LI COMES HOME": "Mr. Li Comes Home", "A DIM LIGHT": "A Dim Light",
    "CIVIL WAR": "Civil War", "VIVID DREAMS": "Vivid Dreams", "MIDNIGHT": "Midnight", "LIVID": "Livid",
    "the vi editor": "The Vi Editor",
    # 2.2.0: after a number word, a word that is also a numeral of 500 or more is a word ("Chapter Mix", not MIX;
    # 1009 is no likely chapter number); in capitals in a title that isn't all capitals it is kept as written
    "Chapter Mix": "Chapter Mix", "CHAPTER MIX": "Chapter Mix", "chapter mix": "Chapter Mix", "Part Di": "Part Di",
    "Chapter Dix: the end": "Chapter Dix: The End", "Book MIX": "Book MIX", "chapter li": "Chapter LI",
    "Chapter Liv": "Chapter LIV", "CHAPTER CIV": "Chapter CIV", "CHAPTER MCMXC": "Chapter MCMXC",
    # as before
    "the lord of the rings": "The Lord of the Rings", "A TALE OF TWO CITIES": "A Tale of Two Cities",
    "don't stop": "Don't Stop", "well-known facts": "Well-Known Facts", "I AM HERE": "I Am Here",
    "MR. AND MRS. SMITH": "Mr. and Mrs. Smith", "ST. OF THE CITY": "St. of the City", "'TIS THE SEASON":
    "'Tis the Season", "(the end)": "(The End)", "“quoted title”": "“Quoted Title”",
    "Washington DC": "Washington DC", "XL SIZE": "XL Size", "": "",
    # every alphabet; a word starting with a digit is left as it is
    "ángel de la guarda": "Ángel De La Guarda", "ÉCOLE DES FEMMES": "École Des Femmes",
    "über alles": "Über Alles", "ГЛАВА 1. МАЯК":
    "Глава 1. Маяк", "ГЛАВА III":
    "Глава III", "η ιλιάδα": "Η Ιλιάδα",
    "1st edition": "1st Edition", "22ND STREET": "22nd Street", "SCENE 1A": "Scene 1A", "3d printing": "3D Printing",
    "well-known 3-day trip": "Well-Known 3-Day Trip",
    "第一章 海": "第一章 海", "अध्याय १": "अध्याय १",
    # 2.2.0: the first word after ":", a dash, "?", "!" or a numbered full stop is capitalised; in a title (part)
    # that isn't all in capitals, acronyms and names written with capitals inside them are kept
    "Chapter 1: the Keeper's Bargain": "Chapter 1: The Keeper's Bargain", "Chapter 10: The End": "Chapter 10: The End",
    "Part II: of mice and men": "Part II: Of Mice and Men", "Chapter 2. the storm": "Chapter 2. The Storm",
    "Prologue - a new day": "Prologue - A New Day", "Chapter 3 \u2013 a turn": "Chapter 3 \u2013 A Turn",
    "Chapter 7\u2014the end": "Chapter 7\u2014The End", "III\u2014THE STORM": "III\u2014The Storm",
    "What now? a question": "What Now? A Question", "A man, a plan: a canal": "A Man, a Plan: A Canal",
    "Chapter 1: \u201cthe call\u201d": "Chapter 1: \u201cThe Call\u201d", "Book One. in the dark": "Book One. In the Dark",
    "NASA and the FBI": "NASA and the FBI", "iPhone stories": "iPhone Stories", "McDonald's farm": "McDonald's Farm",
    "O'Neill's war": "O'Neill's War", "Chapter 1: Welcome to NASA": "Chapter 1: Welcome to NASA",
    "CHAPTER ONE: the beginning": "Chapter One: The Beginning", "CHAPTER 2: the NASA years": "Chapter 2: The NASA Years",
    "Dr. Who and the daleks": "Dr. Who and the Daleks", "Mr. and Mrs. Smith": "Mr. and Mrs. Smith",
}
bad = [(k, title_case(k), v) for k, v in CASES.items() if title_case(k) != v]
check(not bad, f"{len(CASES)} titles in Title Case as expected {bad[:4]}")
check(apply_case("CHAPTER III", "As written") == "CHAPTER III" and apply_case("Chapter iii", "UPPERCASE") ==
      "CHAPTER III", "As written and UPPERCASE as before")

# ---------------------------------------------------------------- 2. real books
print("== books ==")
WORDS = "the lamp was lit and the keeper climbed the stair while the sea rose".split()


def book_file(name, heads, words=WORDS):
    p = os.path.join(TMP, name)
    with open(p, "w", encoding="utf-8") as f:
        for h in heads:
            f.write(h + "\n\n" + " ".join(words * 30) + "\n\n")
    return p


def pdf_text(src, **kw):
    s = copy.deepcopy(bf_core.DEFAULTS)
    s.update(source_path=src, title="T", author="A", out_dir=tempfile.mkdtemp(dir=TMP), open_when_done=False)
    s.update(kw)
    book = bf_core.load_book(s, log=lambda *a: None)
    _f, made, _n = run_build(book, s, lambda *a: None)
    pr = next(m for m in made if m.endswith(" - Print.pdf"))
    with pdfplumber.open(pr) as pdf:
        pages = [(p.extract_text() or "") for p in pdf.pages]
    toc = next((t for t in pages if any(h in t for h in ("CONTENTS", "ОГЛАВЛЕНИЕ", "ÍNDICE"))), "")
    return toc, "\n".join(pages)


toc, _all = pdf_text(book_file("roman.txt", ["CHAPTER I", "CHAPTER II", "CHAPTER III", "CHAPTER XIV"]))
check(all(x in toc for x in ("Chapter I ", "Chapter II ", "Chapter III ", "Chapter XIV ")) and "Iii" not in toc and
      "Xiv" not in toc, f"contents (Title Case, the standard): Chapter III, Chapter XIV - never Iii / Xiv "
                        f"({toc.splitlines()[1:5]})")
toc, _all = pdf_text(book_file("roman2.txt", ["CHAPTER I. THE LAMP", "CHAPTER II. THE SEA", "CHAPTER III. THE STAIR"]))
check("Chapter III. The Stair" in toc and "Chapter II. The Sea" in toc,
      "a numeral with a full stop, then a title: its first word capitalised (2.2.0; before, \"the\")")
toc, _all = pdf_text(book_file("roman3.txt", ["CHAPTER III", "CHAPTER IV"]), toc_case="As written")
check("CHAPTER III" in toc, "contents As written: the titles as they are")
_toc, alltext = pdf_text(book_file("roman4.txt", ["CHAPTER III", "CHAPTER IV"]), title_case="Title Case")
check("Chapter III" in alltext and "Chapter Iii" not in alltext and "Chapter IV" in alltext,
      "chapter titles in Title Case (Chapter title case on Page Design): the numerals kept")
RU = ("в доме у моря жил старый "
      "смотритель маяка").split()
toc, _all = pdf_text(book_file("ru.txt", ["Глава 1. Маяк",
                                          "Глава 2. Море",
                                          "Глава III. Шторм"], RU),
                     book_language="ru")
check("Глава 1. Маяк" in toc and
      "Глава III. Шторм" in toc and
      "глава" not in toc, f"a Russian contents page in Title Case keeps its capitals "
                                                     f"({toc.splitlines()[1:4]})")
toc, _all = pdf_text(book_file("es.txt", ["Capítulo 1. Ángel", "Capítulo 2. Éxodo"]),
                     book_language="es")
check("Ángel" in toc and "áNgel" not in toc and "Éxodo" in toc,
      f"Spanish: Ángel, Éxodo (not áNgel) ({toc.splitlines()[1:3]})")

# ---------------------------------------------------------------- 3. the window's sample page
print("== the window ==")
try:
    import tkinter as tk
    r = tk.Tk()
    r.destroy()
    display = True
except Exception as e:
    display = False
    print(f"SKIP  the window's sample page (no display: {e})")
if display:
    import BookForge as BF
    app = BF.App()
    app._no_save = True
    c = tk.Canvas(app, width=400, height=600)
    s = copy.deepcopy(bf_core.DEFAULTS)
    s.update(toc_case="Title Case", title_case="Title Case")
    app.book = bf_core.Book(title="T", chapters=[bf_core.Chapter("CHAPTER III", blocks=[bf_core.Block("para", text="x")]),
                                                 bf_core.Chapter("HENRY VIII", blocks=[bf_core.Block("para", text="y")])])
    texts = []
    for kind in ("contents", "chapter"):
        c.delete("all")
        try:
            BF.draw_sample_page(c, app, s, kind, 0, 0, 400, 600, 5.5, 8.5)
        except Exception as e:
            texts.append(f"error {e!r}")
        texts += [c.itemcget(i, "text") for i in c.find_all() if c.type(i) == "text"]
    joined = " | ".join(texts)
    check(joined.count("Chapter III") >= 2 and "Henry VIII" in joined and "Iii" not in joined and
          "Viii" not in joined and "error" not in joined,
          f"the window's sample pages write Title Case as the book prints it ({joined[:120]})")
    app.destroy()
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
