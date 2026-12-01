"""Chapters and parts in any language, and the book's content language (BF-001, BF-002; plain Python - run:
python tests/test_language_chapters_200.py).

Synthetic sample books in the 11 content languages (English, Simplified Chinese, Spanish, Hindi, Portuguese,
Bengali, Russian, Japanese, Western Punjabi in Shahmukhi, Turkish, Vietnamese): a part, chapters with native /
full-width digits and number words, body text with accents and combining marks, an author's note and a sentence
that only starts with the chapter word. Checked: the chapters and parts found (Auto-detect and the language chosen),
no chapter from "Chapter Notes" or from a sentence, English books and EPUB contents read exactly as before, your
own words (# and * too), the "My own pattern" regular expression (and a plain message when it's not valid), the
chapter number lines in the chosen language, the words kept exactly (no normalising, no transliteration) through a
project, the preview / print PDF and the e-book, Word, web page and text files. Nothing needs the internet.
"""
import copy
import os
import sys
import tempfile
import unicodedata
import zipfile

try:
    sys.stdout.reconfigure(errors="backslashreplace")     # (a Windows console can't show every letter printed)
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
TMP = tempfile.mkdtemp(prefix="bf_lang_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["HOME"] = os.path.join(TMP, "home")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"
os.makedirs(os.environ["APPDATA"], exist_ok=True)

import docx                                                           # noqa: E402

import bf_core                                                        # noqa: E402
import bf_edit                                                        # noqa: E402
from bf_build import run_build                                        # noqa: E402
from bf_core import DEFAULTS, apply_info, load_book, plain            # noqa: E402
from bf_export import chapter_heads                                   # noqa: E402

FAILS = []


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


def settings(path=None, **kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="file", source_path=path or "",
             toc=True, title_page=False, fmt_pdf=True, fmt_impose=False, fmt_cover=False, fmt_epub=False,
             fmt_docx=False, fmt_html=False, fmt_txt=False)
    s.update(kw)
    return s


def write(name, text, enc="utf-8"):
    p = os.path.join(TMP, name)
    with open(p, "w", encoding=enc, newline="\n") as f:
        f.write(text)
    return p


LONG = {   # a longer paragraph in each language (repeated), so each book has some body
    "en": "The wind came down from the hills and the old house creaked as if it remembered every winter. ",
    "zh-Hans": "风从山上吹下来，老房子吱吱作响，好像记得每一个冬天。",
    "es": "El viento bajó de las colinas y la vieja casa crujió como si recordara cada invierno. ",
    "hi": "पहाड़ियों से हवा उतरी और पुराना घर ऐसे चरमराया मानो उसे हर सर्दी याद हो। ",
    "pt": "O vento desceu das colinas e a velha casa rangeu como se lembrasse de cada inverno. ",
    "bn": "পাহাড় থেকে বাতাস নেমে এল আর পুরোনো বাড়িটা এমনভাবে ক্যাঁচক্যাঁচ করল যেন প্রতিটি শীত মনে রেখেছে। ",
    "ru": "Ветер спустился с холмов, и старый дом заскрипел, будто помнил каждую зиму. ",
    "ja": "風が丘から吹き下ろし、古い家はまるで冬をひとつ残らず覚えているかのようにきしんだ。",
    "pa-Arab-PK": "ہوا پہاڑیاں توں تھلے آئی تے پرانا گھر انج چیکیا جیویں اوہنوں ہر سیال یاد ہووے۔ ",
    "tr": "Rüzgâr tepelerden indi ve eski ev her kışı hatırlıyormuş gibi gıcırdadı. Işık, ılık ve İstanbul. ",
    "vi": "Gió từ trên đồi thổi xuống và ngôi nhà cũ kêu cót két như thể nó nhớ từng mùa đông. ",
}
# (language, part line, [(chapter line, expected title)], a sentence that starts with the chapter word, note line)
SAMPLES = {
    "zh-Hans": ("第一部", ["第一章 回家", "第二章", "第１２章 再会"], "第一章的时候他说了很多话然后离开了村子。"),
    "es": ("Parte primera", ["Capítulo 1", "Capítulo 2: El regreso", "CAPÍTULO III"],
           "Capítulo aparte merece la abuela, dijo él."),
    "hi": ("भाग १", ["अध्याय १", "अध्याय 2", "तीसरा अध्याय"], "अध्याय में लिखा है कि वह शाम को आया।"),
    "pt": ("Parte Um", ["Capítulo 1", "Capítulo 2 - A volta", "Capítulo três"], "Capítulo novo, disse ela sorrindo."),
    "bn": ("পর্ব ১", ["অধ্যায় ১", "দ্বিতীয় অধ্যায়", "পরিচ্ছেদ ৩"], "অধ্যায় শেষ হলে সে চলে গেল বাড়ি।"),
    "ru": ("Часть первая", ["Глава 1", "Глава 2. Возвращение", "Глава четвёртая"],
           "Глава семьи сказал, что ужин готов."),
    "ja": ("第一部", ["第一章", "第2話 再会", "第十二章　別れ"], "第一章を読み終えた彼は、静かに本を閉じて窓の外を見た。"),
    "pa-Arab-PK": ("حصہ ۱", ["باب ۱", "باب 2", "باب تیجا"], "باب وچ اوہ آیا تے بیٹھ گیا۔"),
    "tr": ("BİRİNCİ KISIM", ["1. Bölüm", "İkinci Bölüm", "BÖLÜM 3"], "Bölüm sonunda herkes sessizce gitti."),
    "vi": ("Phần 1", ["Chương 1", "CHƯƠNG 2", "Chương ba: Khởi đầu"], "Chương này rất dài và buồn lắm."),
}


def sample_text(lang):
    part, chaps, sentence = SAMPLES[lang]
    body = LONG[lang] * 6
    out = [part, ""]
    for i, c in enumerate(chaps):
        out += [c, "", body, ""]
        if i == 0:
            out += [sentence, "", "Chapter Notes", "", "A note from the author.", ""]
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- the 11 languages, Auto-detect and chosen
print("== 11 content languages ==")
check(len(bf_core.CONTENT_LANGUAGES) == 11 and set(bf_core.CHAPTER_WORD_PRESETS) == set(bf_core.CONTENT_LANGUAGE_CODES),
      f"11 content languages, each with chapter / part words: {bf_core.CONTENT_LANGUAGE_CODES}")
for lang, (part, chaps, sentence) in SAMPLES.items():
    p = write(f"{lang}.txt", sample_text(lang))
    for how in ("Auto", lang):
        logs = []
        b = load_book(settings(p, book_language=how), log=logs.append)
        got = [(c.level, c.title) for c in b.chapters]
        want = [(1, c) for c in chaps]
        want = [(0, part)] + want                 # (a single Part line is a part too - 2.0)
        check(got == want, f"{lang} ({how}): the part and the chapters found {got}")
        words = " ".join(plain(x.text) for c in b.chapters for x in c.blocks)
        check(sentence in words and "Chapter Notes" not in [c.title for c in b.chapters],
              f"{lang} ({how}): the sentence that starts with the chapter word and 'Chapter Notes' stay text")
        if how == "Auto":
            check(b.language == lang and any("looks like" in m for m in logs),
                  f"{lang}: Auto-detect says the language ({b.language}) in the log")
    b = load_book(settings(p, book_language=lang, lang_words=False))
    check(len(b.chapters) <= 1, f"{lang}: with the language's words turned off, only your own words count "
                                f"({len(b.chapters)} chapter)")

# ---------------------------------------------------------------- English, EPUB contents, Chapter Notes
print("== English books read as before ==")
en_txt = "\n".join(["Chapter 1: The Start", "", LONG["en"] * 4, "", "Chapter Notes", "", "A note.", "",
                    "Chapter 2", "", LONG["en"] * 4, "", "Chapter two was short, she said.", "", "Part Two", "",
                    "Chapter 3", "", LONG["en"] * 3, ""])
p = write("english.txt", en_txt)
base = [(c.level, c.title, c.label, len(c.blocks)) for c in load_book(settings(p, book_language="en")).chapters]
for how in ("Auto", "en", "ru", "tr"):
    got = [(c.level, c.title, c.label, len(c.blocks)) for c in load_book(settings(p, book_language=how)).chapters]
    check(got == base, f"English book with Book language {how}: the same chapters {[g[1] for g in got]}")
# (2.0, at Robert's request: a sentence on a line of its own such as "Chapter two was short, she said." is text,
# not a chapter; a single "Part Two" line is a part)
check([(l, t) for l, t, _a, _n in base] == [(1, "Chapter 1: The Start"), (1, "Chapter 2"), (0, "Part Two"),
                                            (1, "Chapter 3")],
      f"English: no chapter from 'Chapter Notes' or from a sentence line; the single part kept {base}")
words = " ".join(plain(x.text) for c in load_book(settings(p, book_language="en")).chapters for x in c.blocks)
check("Chapter two was short, she said." in words, "English: the sentence line stays in the text")
for line, is_head in (("Chapter two was short, she said.", False), ("Part two of the plan failed.", False),
                      ("Chapter one is over, he thought", False), ("Chapter 3 begins here...", False),
                      ("Chapter 12 the storm", True), ("Chapter One: The Start", True), ("CHAPTER I. IN WHICH", True),
                      ("Chapter 1. Down the Rabbit-Hole", True), ("Chapter Two", True)):
    check(bool(bf_core.SENTENCE_LINE_RE.match(line)) != is_head,
          f"'{line}': {'a heading' if is_head else 'a sentence, not a heading'}")


def make_epub(path, chapters, toc, lang="ru"):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("mimetype", "application/epub+zip")
        z.writestr("META-INF/container.xml", '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:'
                   'tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type='
                   '"application/oebps-package+xml"/></rootfiles></container>')
        man = "".join(f'<item id="c{i}" href="c{i}.xhtml" media-type="application/xhtml+xml"/>' for i in range(len(chapters)))
        spine = "".join(f'<itemref idref="c{i}"/>' for i in range(len(chapters)))
        z.writestr("OEBPS/content.opf", f'<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" '
                   f'version="3.0" unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
                   f'<dc:title>Книга</dc:title><dc:language>{lang}</dc:language><dc:identifier id="id">x</dc:identifier>'
                   f'</metadata><manifest>{man}<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" '
                   f'properties="nav"/></manifest><spine>{spine}</spine></package>')
        nav = "".join(f'<li><a href="c{i}.xhtml">{t}</a></li>' for i, t in toc)
        z.writestr("OEBPS/nav.xhtml", '<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub='
                   f'"http://www.idpf.org/2007/ops"><body><nav epub:type="toc"><ol>{nav}</ol></nav></body></html>')
        for i, (head, body) in enumerate(chapters):
            z.writestr(f"OEBPS/c{i}.xhtml", f'<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml"><body>'
                       f'{head}{body}</body></html>')


print("== EPUB contents stay in charge ==")
ep = os.path.join(TMP, "ru.epub")
body = "<p>" + LONG["ru"] * 3 + "</p>"
make_epub(ep, [("<h2>Глава 1. Начало</h2>", body), ("<h2>Глава 2</h2>", body + "<h2>Письмо</h2>" + body),
               ("<h2>Глава 3</h2>", body)], [(0, "Глава 1. Начало"), (1, "Глава 2"), (2, "Глава 3")])
for how in ("Auto", "ru", "en"):
    b = load_book(settings(ep, book_language=how))
    check([c.title for c in b.chapters] == ["Глава 1. Начало", "Глава 2", "Глава 3"],
          f"EPUB ({how}): chapters as its contents list them; a heading inside the story ('Письмо') stays in it")
check(load_book(settings(ep)).language == "ru", "EPUB: Auto takes the book's own language (dc:language ru)")
ep2 = os.path.join(TMP, "ru_paras.epub")
make_epub(ep2, [("", "<p>Глава 1</p>" + body + "<p>Глава 2</p>" + body + "<p>Глава 3</p>" + body)], [(0, "Книга")])
b = load_book(settings(ep2))
check([c.title for c in b.chapters] == ["Глава 1", "Глава 2", "Глава 3"],
      f"EPUB with chapters only as 'Глава N' lines in the text: found {[c.title for c in b.chapters]}")

# ---------------------------------------------------------------- your own words, placeholders, regex
print("== your own words and patterns ==")
fr = write("fr.txt", "Chapitre premier\n\n" + "Il était une fois. " * 20 + "\n\nChapitre II\n\nLa suite.\n\n"
           "Chapitre 3 - La fin\n\nFin.\n")
check(len(load_book(settings(fr)).chapters) == 1, "French (not one of the 11): one chapter without your words")
b = load_book(settings(fr, chapter_words="Chapitre"))
check([c.title for c in b.chapters] == ["Chapitre premier", "Chapitre II", "Chapitre 3 - La fin"],
      "French with 'Chapitre' as your word: 3 chapters")
de = write("de.txt", "1. Kapitel\n\n" + "Es war einmal. " * 20 + "\n\n2. Kapitel\n\nWeiter.\n\nKapitel drei\n\nEnde.\n")
b = load_book(settings(de, chapter_words="#. Kapitel, Kapitel"))
check([c.title for c in b.chapters] == ["1. Kapitel", "2. Kapitel", "Kapitel drei"], "'#. Kapitel' (# = number)")
lab = write("label.txt", "Глава 1\n\nВозвращение\n\n" + LONG["ru"] * 4 + "\n\nГлава 2\n\nДорога\n\n" + LONG["ru"] * 4 + "\n")
b = load_book(settings(lab, book_language="ru"))
check([(c.label, c.title) for c in b.chapters] == [("Глава 1", "Возвращение"), ("Глава 2", "Дорога")],
      "'Глава 1' with its title on the next line: one chapter (label + title)")
rx = load_book(settings(fr, split_mode="Custom pattern", custom_regex=r"^Chapitre\b"))
check(len(rx.chapters) == 3, "'My own pattern' (regular expression) still works")
try:
    load_book(settings(fr, split_mode="Custom pattern", custom_regex="^(Глава"))
    check(False, "an invalid pattern gives a plain message")
except ValueError as e:
    check("isn't a pattern BookForge can use" in str(e) and "Chapter words" in str(e),
          f"an invalid pattern gives a plain message: {e}")
nfd = write("vi_nfd.txt", unicodedata.normalize("NFD", sample_text("vi")))
b = load_book(settings(nfd, book_language="vi"))
check(len(b.chapters) == 4 and unicodedata.is_normalized("NFD", b.chapters[1].title) and
      unicodedata.normalize("NFC", b.chapters[1].title) == "Chương 1",
      "Vietnamese saved decomposed (NFD): chapters found, the words kept exactly as written (not normalised)")
s_tr = {"_lang_words": bf_core.CHAPTER_WORD_PRESETS["tr"]}
check(all(bf_core.user_heading(x, s_tr) for x in ("KISIM 2", "Kısım 2", "BÖLÜM 4", "Birinci Bölüm", "BİRİNCİ BÖLÜM")),
      "Turkish: dotted / dotless I in any case (KISIM = Kısım, BİRİNCİ)")
check(bf_core.user_heading("第１２章", {"_lang_words": bf_core.CHAPTER_WORD_PRESETS["zh-Hans"]}) == "chapter" and
      bf_core.user_heading("باب ۱۲", {"_lang_words": bf_core.CHAPTER_WORD_PRESETS["pa-Arab-PK"]}) == "chapter" and
      bf_core.user_heading("অধ্যায় ১২", {"_lang_words": bf_core.CHAPTER_WORD_PRESETS["bn"]}) == "chapter",
      "full-width digits (１２), Extended Arabic-Indic (۱۲) and Bengali digits (১২) count as numbers")

# ---------------------------------------------------------------- chapter number lines
print("== chapter number lines in the chosen language ==")
p = write("ru_plain.txt", "Глава 1\n\n" + LONG["ru"] * 3 + "\n\nГлава 2\n\n" + LONG["ru"] * 3 + "\n")
pz = write("zh_plain.txt", "第一章 回家\n\n" + LONG["zh-Hans"] * 5 + "\n\n第二章 再会\n\n" + LONG["zh-Hans"] * 5 + "\n")
for path, how, style, want in ((p, "Auto", "Chapter 1", ["Chapter 1", "Chapter 2"]),
                                (pz, "Auto", "Chapter One", ["Chapter One", "Chapter Two"]),
                                (pz, "zh-Hans", "Chapter One", ["", ""]), (pz, "zh-Hans", "Chapter 1", ["", ""]),
                                (p, "ru", "Chapter 1", ["", ""])):
    s = settings(path, book_language=how, chapter_label=style)
    b = load_book(s)
    labels = [lbl for _c, lbl, _t in chapter_heads(b, s)]
    check(labels == want, f"{os.path.basename(path)}, {how}, '{style}': chapter number lines {labels} (Auto: "
                          "English, as before; a chosen language: none when the title already starts with its word)")
pz2 = write("zh_titles.txt", "回家\n\n" + LONG["zh-Hans"] * 5 + "\n\n再会\n\n" + LONG["zh-Hans"] * 5 + "\n")
for how, style, want in (("Auto", "Chapter One", ["Chapter One", "Chapter Two"]),
                         ("zh-Hans", "Chapter One", ["第一章", "第二章"]), ("zh-Hans", "Chapter 1", ["第1章", "第2章"]),
                         ("ru", "Chapter 1", ["Глава 1", "Глава 2"]), ("hi", "Chapter One", ["अध्याय १", "अध्याय २"])):
    s = settings(pz2, book_language=how, chapter_label=style, split_mode="ALL-CAPS lines")
    b = load_book(dict(s, split_mode="Auto"))
    b.chapters = [bf_core.Chapter(title="回家", blocks=b.chapters[0].blocks), bf_core.Chapter(title="再会")]
    labels = [lbl for _c, lbl, _t in chapter_heads(b, s)]
    check(labels == want, f"titles without a label, {how}, '{style}': {labels} (Auto keeps English, as before)")

# ---------------------------------------------------------------- project, preview / PDF, other formats
print("== project, PDF and the other formats keep every word ==")
for lang in ("hi", "bn", "pa-Arab-PK", "vi", "tr", "ja"):
    p = write(f"{lang}_out.txt", unicodedata.normalize("NFD", sample_text(lang)) if lang == "vi" else sample_text(lang))
    s = settings(p, book_language=lang, chapter_words="Глава", fmt_epub=True, fmt_docx=True, fmt_html=True,
                 fmt_txt=True, fmt_pdf=True)
    b = load_book(s)
    proj = os.path.join(TMP, f"{lang}.bookforge")
    bf_edit.save_project(proj, b, s, "test")
    b2, s2 = bf_edit.load_project(proj)
    check([c.title for c in b2.chapters] == [c.title for c in b.chapters] and s2.get("book_language") == lang and
          s2.get("chapter_words") == "Глава" and b2.language == b.language,
          f"{lang}: a project keeps the chapters, the book language and your words")
    logs = []
    folder, made, _n = run_build(apply_info(b2, s2), s2, logs.append)
    texts = {}
    for m in made:
        if m.endswith(".epub"):
            with zipfile.ZipFile(m) as z:
                texts["epub"] = " ".join(z.read(n).decode("utf-8") for n in z.namelist() if n.endswith("html"))
                opf = " ".join(z.read(n).decode("utf-8") for n in z.namelist() if n.endswith(".opf"))
        elif m.endswith(".docx"):
            texts["docx"] = "\n".join(x.text for x in docx.Document(m).paragraphs)
        elif m.endswith((".html", ".txt")):
            texts[m.rsplit(".", 1)[1]] = open(m, encoding="utf-8").read()
    want = (unicodedata.normalize("NFD", LONG[lang]) if lang == "vi" else LONG[lang]).strip()
    check(len(texts) == 4 and all(want in v for v in texts.values()),
          f"{lang}: the e-book, Word file, web page and text file have the words exactly as written "
          f"({sorted(texts)})")
    check(f"<dc:language>{lang}</dc:language>" in opf, f"{lang}: the e-book says its language ({lang})")
    check(any(m.endswith(".pdf") for m in made), f"{lang}: the print PDF is made")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
