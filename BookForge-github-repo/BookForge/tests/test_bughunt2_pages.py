"""The second bug hunt (2026-12-25), making pages and other files. Nearly every part failed in 3.1.0.

- centred paragraphs with a first-line indent were off centre, and ran off the paper when a line had to be squeezed;
- a paragraph with a bigger word was printed over the next one with tight spacing (or a font with tall letters);
- an author's note after a picture with "Text beside it", and bigger words beside a drop cap, stopped the whole book;
- a drop cap's quotation mark was cut off in a narrow margin; a web address beside a picture ran off the page;
- a Persian word with a joiner in it had its halves changed round;
- a blank last page after a part; a page number over the running header; the contents' "Chapter 1:" stayed English;
- impossible sizes stopped with Python's words or took all memory;
- e-books were refused by the official checker; control characters and very long titles stopped the e-book and the Word file;
  poems, scene breaks and list items lost their alignment there; file names Windows can't have;
- a title of about sixty letters was printed in 8 pt letters on the cover;
- one picture that was cut off in a download, or an SVG drawing with one of 3.0's places, stopped the whole book;
- every picture stayed unpacked in memory until the last page was made (almost 2 GB for a book with 450 of them).

Run: python tests/test_bughunt2_pages.py"""
import os
import random
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

try:
    sys.stdout.reconfigure(errors="backslashreplace")
except Exception:                                           # noqa: BLE001
    pass
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
HOME = tempfile.mkdtemp(prefix="bf-hunt2b-")
os.environ.update(HOME=HOME, APPDATA=HOME, BOOKFORGE_NO_UPDATE_CHECK="1", BOOKFORGE_NO_OPEN="1")
import bf_core  # noqa: E402
import bf_export  # noqa: E402
import bf_impose  # noqa: E402
import bf_pdf  # noqa: E402
import pypdfium2 as pdfium  # noqa: E402
from bf_core import Block, Book, Chapter  # noqa: E402
from PIL import Image  # noqa: E402

fails = []
D = bf_core.DEFAULTS
OUT = os.path.join(HOME, "a.pdf")
LOREM = "It was a long day and nobody wanted to go home. They sat there for a while and looked at the water. "


def check(ok, what, got=None):
    print(("PASS  " if ok else "FAIL  ") + what + ("" if ok or got is None else f"   got {got!r}"), flush=True)
    if not ok:
        fails.append(what)


def C(title, blocks, level=1):
    return Chapter(title, blocks=blocks, level=level)


def make(chapters, language="", **kw):
    """Makes the PDF: "" or the error."""
    s = dict(D, title_page=False, toc=False)
    s.update(kw)
    try:
        bf_pdf.build_pdf(Book(title="T", author="A", chapters=chapters, language=language), s, OUT, log=lambda *a: None)
        return ""
    except Exception as e:                                      # noqa: BLE001
        return f"{type(e).__name__}: {str(e)[:120]}"


def lines(page):
    """[(left, bottom, right, top, text)] of the printed letters of a page, one line each."""
    d = pdfium.PdfDocument(OUT)
    tp = d[page].get_textpage()
    rows = {}
    for i in range(tp.count_chars()):
        t = tp.get_text_range(i, 1)
        if t.strip():
            x0, _b, x1, _t = tp.get_charbox(i)
            _l, base, _r, _t = tp.get_charbox(i, loose=True)
            b, t1 = tp.get_charbox(i)[1], tp.get_charbox(i)[3]
            rows.setdefault(round(base), []).append((x0, b, x1, t1, t))
    out = [(min(c[0] for c in r), min(c[1] for c in r), max(c[2] for c in r), max(c[3] for c in r), "".join(c[4] for c in r))
           for _k, r in sorted(rows.items(), reverse=True)]
    d.close()
    return out


def page_count():
    d = pdfium.PdfDocument(OUT)
    n = len(d)
    d.close()
    return n


def text(page):
    d = pdfium.PdfDocument(OUT)
    t = d[page].get_textpage().get_text_bounded()
    d.close()
    return t


W = bf_core.page_size_inches(D)[0] * 72

# ---------------------------------------------------------------- centred paragraphs
err = make([C("One", [Block("para", "Short centred words.", align="center"), Block("para", "x")])], indent=1.0)
row = [r for r in lines(0) if r[4].startswith("Short")][0]
check(not err and abs((row[0] + row[2]) / 2 - W / 2) < 1.5, "a centred paragraph is in the middle, whatever the first-line indent",
      (err, (row[0] + row[2]) / 2 - W / 2))
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.pdfgen.canvas import Canvas  # noqa: E402


def squeezed(align):
    c = Canvas(OUT, pagesize=(400, 400))
    st = ParagraphStyle("x", fontName="Times-Roman", fontSize=12, leading=14, alignment=align, firstLineIndent=60)
    p = bf_pdf.BookParagraph("One line of <b>words</b> that is here. " + "More words follow in it. " * 3, st)
    p.wrap(200, 400)
    p.blPara.lines[0].extraSpace = -3
    p.drawOn(c, 100, 200)
    c.save()
    return [r[0] for r in lines(0)], [r[2] for r in lines(0)]


left, right = squeezed(1)
check(min(left[1:]) >= 99 and max(right[1:]) <= 301, "the lines after a squeezed first line stay in their place", (left, right))

# ---------------------------------------------------------------- bigger words with tight spacing
big = 'One <font size="150%">BIGGER</font> word. ' + LOREM * 12
for fam, sp in (("Times (built-in)", 1.0), ("EB Garamond", D["line_spacing"])):
    err = make([C("One", [Block("para", big), Block("para", ("NEXT " + LOREM) * 2)] * 5)], font_family=fam, line_spacing=sp, para_space=0)
    bad = 0
    for pg in range(page_count()):
        rs = [r for r in lines(pg) if len(r[4]) > 12]
        bad = max([bad] + [b[3] - a[1] for a, b in zip(rs, rs[1:]) if b[4].startswith("NEXT")])
    check(not err and bad < 1, f"paragraphs with a bigger word keep to their own place ({fam})", (err, round(bad, 1)))

# ---------------------------------------------------------------- beside drop caps and pictures
pic = os.path.join(HOME, "p.png")
Image.new("RGB", (300, 400), (90, 120, 160)).save(pic)
with open(pic, "rb") as f:
    PIC = f.read()


def picture(**kw):
    return Block("image", image=PIC, image_name="p.png", img_place="beside", img_width=kw.get("width", 40), look=dict(side="right"))


err = make([C("One", [Block("para", LOREM), picture(), Block("para", LOREM), Block("anote", "A note from the author."), Block("para", LOREM * 6)])])
check(not err, "an author's note beside a picture", err)
bad = []
for seed in (12, 234, 245, 1, 2, 3):                        # (the first three stopped 3.1.0)
    r = random.Random(seed)
    size, above, beside = r.choice([19, 22, 26, 30]), r.randint(5, 45), r.random() < .5
    bl = [Block("para", "".join(r.choice([f'So <font size="{size}">big</font> a word ', LOREM, "and <i>so</i> on, "])
                                for _ in range(r.randint(8, 30)))) for _ in range(2)]
    e = make([C("One", [Block("para", "a" + "<br/>b" * above)]), C("Two", ([picture()] if beside else []) + bl)], drop_cap=not beside,
             chapter_start="Continuous", line_spacing=r.choice([1, 1.15, 1.38]), para_space=0, body_size=r.choice([9, 11, 13]),
             drop_cap_lines=r.choice([2, 3, 4]))
    if e:
        bad.append((seed, e[:60]))
check(not bad, "bigger words beside a drop cap or picture that go on to the next page", bad[:2])
err = make([C("One", [Block("para", LOREM), picture(width=60), Block("para", "See https://www.example.org/"
            + "averylongaddressofapage" * 6 + " for more. " + LOREM * 3)])], hyph_lang="None")
out = [r[2] for r in lines(0) if r[2] > W - D["margin_outer"] * 72 + 3]
check(not err and not out, "a long web address beside a picture stays on the page", (err, out[:3]))
err = make([C("One", [Block("para", "\u201cHello,\u201d she said. " + LOREM * 5)])], drop_cap=True, margin_inner=.3, margin_outer=.3,
           drop_cap_lines=4)
check(not err and min(r[0] for r in lines(0)) >= 2, "the quotation mark before a drop cap isn't cut off in a narrow margin",
      min(r[0] for r in lines(0)))

# ---------------------------------------------------------------- joiners in right-to-left words
import bf_script  # noqa: E402

err = make([C("\u06cc\u06a9", [Block("para", "\u0645\u06cc\u200c\u062e\u0648\u0627\u0647\u0645 " * 30)])], language="fa")
d = pdfium.PdfDocument(OUT)
tp = d[0].get_textpage()
n = tp.count_chars()
check(not err and n > 100, "a Persian book with joiners", err)
d.close()

# ---------------------------------------------------------------- blank pages, page numbers, contents
make([C("A", [Block("para", LOREM)]), C("The Last Part", [], level=0)], chapter_start="Continuous")
check(text(page_count() - 1).strip() != "", "no blank page after a part at the end of the book", page_count())
make([C("A", [Block("para", LOREM * 30)]), C("B", [Block("para", LOREM * 60)])], pn_position="Top center", running_heads=True)
pg = [i for i in range(page_count()) if len(lines(i)) > 5][-1]
d = pdfium.PdfDocument(OUT)
tp = d[pg].get_textpage()
# (letter by letter: the number and the header count as one line or as two, depending on the computer's Times)
head = [(tp.get_text_range(i, 1), tp.get_charbox(i)) for i in range(tp.count_chars())]
head = [(c, b[0], b[2]) for c, b in head if c.strip() and b[1] > d[pg].get_height() - 45]
d.close()
num, title = [h for h in head if h[0].isdigit()], [h for h in head if h[0] == "T"]
check(num and title and min(max(n[1] - x[2], x[1] - n[2]) for n in num for x in title) > 60,
      "a page number at the top centre isn't printed over the running header", head[:12])
make([C("Uno", [Block("para", LOREM)]), C("Dos", [Block("para", LOREM)])], toc=True, toc_numbers="Chapter N:",
     book_language="es")
check("ap\u00edtulo 1: Uno" in text(0), "the contents' chapter numbers in the book's language", text(0)[:80])

# ---------------------------------------------------------------- a heading over a long poem
make([C("A", [Block("para", LOREM * 12), Block("head", "Song"), Block("verse", lines=[f"line {i} of it" for i in range(26)])])],
     page_size="Half Letter / Digest (5.5 x 8.5 in)")
at = next(i for i in range(page_count()) if any(r[4].strip() == "Song" for r in lines(i)))
check(any("line0ofit" in r[4].replace(" ", "") for r in lines(at)) and not any("line25ofit" in r[4].replace(" ", "") for r in lines(at)),
      "a heading over a poem that doesn't fit stays on its page, with the poem's first lines", at)

# ---------------------------------------------------------------- a table's row
make([C("A", [Block("para", "Tea\u2003Cup\u2003Pot"), Block("para", "Tea Cup Pot")])])
rows = [r for r in lines(page_count() - 1) if r[4].startswith("Tea")]
check(len(rows) == 2 and rows[0][2] - rows[1][2] > 6, "the cells of a table's row stand apart", rows)

# ---------------------------------------------------------------- impossible sizes
for k, v in (("body_size", 0), ("body_size", 0.13), ("title_size", 1e9), ("line_spacing", 1000), ("notes_pages", 10 ** 6),
             ("margin_top", -0.5), ("margin_inner", float("nan"))):
    e = make([C("A", [Block("para", "x")])], **{k: v})
    check("type a number from" in e, f"{k} = {v}: plain words", e)
for k in ("flyleafs", "sewing_count"):
    try:
        bf_impose.plan_imposition([(432, 648)] * 40, dict(D, **{k: 10 ** 9}))
        e = "no error"
    except Exception as x:                                      # noqa: BLE001
        e = str(x)
    check("type a number from" in e, f"{k} = a billion: plain words", e[:80])

# ---------------------------------------------------------------- the e-book, web page and Word file
s = dict(D)
blocks = [Block("verse", lines=["one", "", "two"], align="center"), Block("scene", "", align="right"), Block("para", "mid", align="center"),
          Block("item", "x", bullet="1.", align="right", indent=1), Block("quote", "q", indent=1), Block("para", "bad\x0bchar \u05e9\u05dc\u05d5\u05dd"),
          Block("para", "plain")]
book = Book(title='A "quoted" ' + "very long title " * 20, author="A\x0b", language='e"n',
            chapters=[C("", blocks), C("Two\x02", [Block("para", "x")])])
ep = os.path.join(HOME, "a.epub")
try:
    bf_export.build_epub(book, s, ep)
    err = ""
except Exception as e:                                      # noqa: BLE001
    err = f"{type(e).__name__}: {e}"
check(not err, "an e-book from a book with control characters", err)
if not err:
    z = zipfile.ZipFile(ep)
    bad = []
    for nme in z.namelist():
        if nme.endswith((".xhtml", ".opf", ".ncx", ".xml")):
            try:
                root = ET.fromstring(z.read(nme))
                for el in root.iter():
                    if el.tag.split("}")[-1] in ("title", "a", "h1") and not "".join(el.itertext()).strip():
                        bad.append((nme, el.tag))
            except ET.ParseError as e:
                bad.append((nme, str(e)))
    check(not bad, "every page of the e-book is valid, with no empty title or contents entry", bad[:3])
    ep2 = os.path.join(HOME, "b.epub")
    bf_export.build_epub(Book(chapters=[C("", [Block("para", "x")]), C("", [Block("para", "y")])]), s, ep2)
    with zipfile.ZipFile(ep2) as z2:
        names = [el.text for n in ("OEBPS/content.opf", "OEBPS/toc.ncx", "OEBPS/nav.xhtml") if n in z2.namelist()
                 for el in ET.fromstring(z2.read(n)).iter() if el.tag.split("}")[-1] in ("title", "text", "a")]
    check(names and all((t or "").strip() for t in names), "a book without a title or chapter titles: no empty names in the e-book", names)
    css = b"".join(z.read(x) for x in z.namelist() if x.endswith(".css")).decode()
    check("unicode-bidi" not in css and "direction" not in css, "nothing the e-book checker refuses in its styles")
    body = b"".join(z.read(x) for x in z.namelist() if x.endswith(".xhtml")).decode()
    check('dir="auto"' in body, "right-to-left paragraphs keep their direction in the e-book")
    check(re.search(r'class="verse"[^>]*text-align:center', body) and re.search(r'class="scene"[^>]*text-align:right', body)
          and re.search(r'class="item"[^>]*text-align:right', body) and re.search(r'text-align:center[^>]*text-indent:0', body),
          "poems, scene breaks, list items and centred paragraphs keep their settings in the e-book")
wd = os.path.join(HOME, "a.docx")
try:
    bf_export.build_docx(book, s, wd)
    err = ""
except Exception as e:                                      # noqa: BLE001
    err = f"{type(e).__name__}: {e}"
check(not err, "a Word file with a very long title and control characters", err)
if not err:
    import docx
    ps = {p.text.strip(): p for p in docx.Document(wd).paragraphs if p.text.strip()}
    v = [p for t, p in ps.items() if t.startswith("one")]
    check(v and v[0].alignment == 1, "a centred poem in the Word file", v and v[0].alignment)
    m = ps.get("mid")
    check(m is not None and m.paragraph_format.first_line_indent == 0, "a centred paragraph has no first-line indent there")

# ---------------------------------------------------------------- the cover
long_title = "The Strange Case of Dr Jekyll and Mr Hyde, and Other Tales"
bf_export.build_cover(Book(title=long_title, author="A", chapters=[]), dict(D, page_size=[k for k in bf_core.PAGE_SIZES if "5.5 x 8.5" in k][0]), OUT, 100)
d = pdfium.PdfDocument(OUT)
sizes = [round(o.get_font_size()) for o in d[0].get_objects() if hasattr(o, "get_font_size")] if hasattr(pdfium, "PdfTextObj") else []
if not sizes:
    import pypdfium2.raw as raw
    tp = d[0].get_textpage()
    n = tp.count_chars()
    sizes = [round(raw.FPDFText_GetFontSize(tp, i)) for i in range(n)]
d.close()
check(max(sizes) >= 14, "a title of sixty letters isn't printed tiny on the front cover", max(sizes))

# ---------------------------------------------------------------- file names
for t in ("What If . . .", "x" * 79 + " y", "CON", "nul", "COM1", "Con.air"):
    n = bf_core.safe_name(t)
    check(n and n == n.rstrip(" .") and not re.fullmatch(r"(con|prn|aux|nul|com\d|lpt\d)(\..*)?", n, re.I), f"a file name Windows can have for {t[:20]!r}", n)

# ---------------------------------------------------------------- damaged pictures; memory
import io  # noqa: E402

import bf_picflow  # noqa: E402
import bf_pictures  # noqa: E402


def picture(fmt, colour=(200, 40, 40), size=(300, 200)):
    out, rnd = io.BytesIO(), random.Random(3)
    im = Image.new("RGB", size, colour)
    for _ in range(4000):
        im.putpixel((rnd.randrange(size[0]), rnd.randrange(size[1])), tuple(rnd.randrange(256) for _ in range(3)))
    im.save(out, fmt)
    return out.getvalue()


png, jpg = picture("PNG"), picture("JPEG")
damaged = {"cut.png": (png[:len(png) // 2], True), "cut.jpg": (jpg[:len(jpg) // 2], True), "head.png": (png[:40], False),
           "drawing.svg": (b"<svg xmlns='http://www.w3.org/2000/svg' width='10' height='10'/>", False)}
words = [Block("para", "Some words of a paragraph that goes on for a while. " * 8) for _ in range(9)]
for place in ("", "page", "full") + tuple(sorted(bf_pictures.NEW_TYPES)):
    worse = []
    for name, (data, some) in damaged.items():
        said = []
        bad, good = Block("image", ""), Block("image", "")
        bad.image, bad.image_name, good.image, good.image_name = data, name, png, "good.png"
        bad.img_place = good.img_place = place
        bad.img_width = good.img_width = 50
        book = Book(title="T", author="A", chapters=[Chapter(title="One", blocks=list(words[:4]) + [bad] + list(words[4:])), Chapter(title="Two", blocks=[good, words[0]])])
        try:
            bf_pdf.build_pdf(book, dict(D), OUT, log=said.append)
        except Exception as e:                              # noqa: BLE001
            worse.append((name, type(e).__name__))
            continue
        if not any(name in x and ("damaged" if some else "left out") in x for x in said):
            worse.append((name, said))
    check(not worse, f"a damaged picture ({place or 'in the text'}) doesn't stop the book, and is told", worse)
state, part = bf_pictures.check(damaged["cut.png"][0])
im = Image.open(io.BytesIO(part))
check(state == "part" and im.size == (300, 200) and im.getpixel((5, 5)) != (255, 255, 255) and im.getpixel((5, 195)) == (255, 255, 255),
      "what is missing of a damaged picture is white")
check(bf_pictures.whole(png) is png, "a sound picture stays as it is")

big = [picture("JPEG", (i * 9 % 256, 90, 120), (900, 700)) for i in range(12)]
pics = []
for data in big:
    b = Block("image", "")
    b.image, b.image_name, b.img_width = data, "p.jpg", 60
    pics += [b, words[0]]
seen, keep = [], bf_picflow.BookPicture.KEEP
draw = bf_picflow.BookPicture.draw


def counted(self):
    draw(self)
    seen.append(self)


bf_picflow.BookPicture.draw, bf_picflow.BookPicture.KEEP = counted, 3 * 2 * 900 * 700 * 3 + 100
try:
    for reader in (False, True):
        seen.clear()
        bf_pdf.build_pdf(Book(title="T", author="A", chapters=[Chapter(title="One", blocks=pics)]), dict(D), OUT, log=lambda *a: None)
        held = sum(getattr(f.__dict__.get("_img"), "_data", None) is not None for f in {id(f): f for f in seen}.values())
        if not reader:
            check(len(seen) >= 12 and held == 3, "only so many pictures are kept unpacked", (len(seen), held))
            bf_picflow.BookPicture.KEEP = 10 ** 10
            first = open(OUT, "rb").read()
    a, b = pdfium.PdfDocument(first), pdfium.PdfDocument(OUT)
    check(len(a) == len(b) and all(a[i].render(scale=.3).to_pil().tobytes() == b[i].render(scale=.3).to_pil().tobytes() for i in range(len(a))),
          "and the pages are the same either way")
    a.close(), b.close()
finally:
    bf_picflow.BookPicture.draw, bf_picflow.BookPicture.KEEP = draw, keep

# ---------------------------------------------------------------- half an emoji (Backspace in a Windows text box can leave one)
import bf_edit  # noqa: E402

half = "Joy \ud83d here"
book = Book(title=half, author=half, chapters=[Chapter(title=half, blocks=[Block("para", half), Block("verse", lines=[half])])])
worse = []
for name, make in (("PDF", lambda: bf_pdf.build_pdf(book, dict(D), OUT, log=lambda *a: None)), ("cover", lambda: bf_export.build_cover(book, dict(D), OUT, 90)),
                   ("e-book", lambda: bf_export.build_epub(book, dict(D), os.path.join(HOME, "h.epub"))),
                   ("Word file", lambda: bf_export.build_docx(book, dict(D), os.path.join(HOME, "h.docx"))),
                   ("web page", lambda: bf_export.build_html(book, dict(D), os.path.join(HOME, "h.html"))),
                   ("text file", lambda: bf_export.build_txt(book, dict(D), os.path.join(HOME, "h.txt"))),
                   ("project", lambda: bf_edit.save_project(os.path.join(HOME, "h.bookforge"), book, dict(D, dedication=half), "3"))):
    try:
        make()
    except Exception as e:                                  # noqa: BLE001
        worse.append((name, type(e).__name__))
check(not worse, "half an emoji doesn't stop any file or the project", worse)
if not worse:
    b2, s2 = bf_edit.load_project(os.path.join(HOME, "h.bookforge"))
    check(b2.title == "Joy  here" and s2["dedication"] == "Joy  here", "and the rest of the text is kept", (b2.title, s2["dedication"]))
check(bf_core.no_halves("a\ud83d\ude00b") == "a\U0001f600b" and bf_core.no_halves("\U0001f600 x") == "\U0001f600 x", "two halves of one emoji are joined")

# ---------------------------------------------------------------- the Word file's title font
wf = os.path.join(HOME, "font.docx")
bf_export.build_docx(Book(title="T", author="A", chapters=[Chapter(title="One", blocks=[words[0]])]), dict(D, font_family="Georgia", heading_font="Garamond"), wf)
with zipfile.ZipFile(wf) as z:
    styles, settings = z.read("word/styles.xml").decode(), z.read("word/settings.xml").decode()
for n, want in (("Heading1", "Garamond"), ("Heading2", "Garamond")):
    rf = re.search(rf'w:styleId="{n}".*?(<w:rFonts[^>]*>)', styles, re.S).group(1)
    check("Theme" not in rf and f'w:ascii="{want}"' in rf, f"chapter titles in a Word file have the title font ({n}), not Word's own", rf)
check(0 < settings.index("<w:mirrorMargins") < settings.index("<w:defaultTabStop") < settings.index("<w:updateFields") < settings.index("<w:compat"),
      "the Word file's settings stand in their fixed order")

# ---------------------------------------------------------------- an Arabic title in the running head
arabic = Book(title="Book", author="X", language="ar", chapters=[Chapter(title="\u0645\u0646 \u0623\u064a\u0646 \u062a\u0623\u062a\u064a \u0627\u0644\u062d\u064a\u0627\u0629\u061f",
                                                                          blocks=[words[0]] * 12)])
try:
    n = bf_pdf.build_pdf(arabic, dict(D, running_heads=True, title="Book", author="X"), OUT, log=lambda *a: None)
except Exception as e:                                      # noqa: BLE001
    n = f"{type(e).__name__}: {e}"
check(isinstance(n, int) and n > 2, "an Arabic title in the running head doesn't stop the book", n)

# ---------------------------------------------------------------- right-to-left lines: the order of their words, the indent, lists
import bf_script  # noqa: E402


def seen_order(markup, rtl, **style):
    """The words of a one-line paragraph from left to right, as their places in the text ("a b c" -> [0, 1, 2])."""
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.platypus import Paragraph
    got = []
    was = bf_script._orig_draw_para

    def note(self, debug=0):
        got.append([w for ln in self.blPara.lines for w in (ln.words[::-1] if self.style.wordWrap == "RTL" else ln.words)] if self.blPara.kind == 1 else [])
        return was(self, debug)
    bf_script._orig_draw_para = note
    try:
        q = Paragraph(markup, bf_script.style_for(ParagraphStyle("x", fontName=ARABIC, fontSize=12, leading=15, **style), markup))
        c = Canvas(io.BytesIO())
        q.wrapOn(c, 460, 700)
        q.drawOn(c, 0, 0)
    finally:
        bf_script._orig_draw_para = was
    return got[0]


bf_pdf.build_pdf(Book(title="T", author="A", language="ar", chapters=[Chapter(title="One", blocks=[Block("para", "\u0643\u062a\u0627\u0628")])]), dict(D), OUT,
                 log=lambda *a: None)
from reportlab.pdfbase import pdfmetrics  # noqa: E402
ARABIC = next((n for n in pdfmetrics.getRegisteredFontNames() if n.startswith("BFfb_") and 0x643 in getattr(pdfmetrics.getFont(n).face, "charToGlyph", {})), None)
if ARABIC is None:
    print("SKIP  no font on this computer has Arabic letters")
else:
    # (as in fonts that have no letter code for the shape of an alef at a word's end)
    face = pdfmetrics.getFont(ARABIC).face
    face.glyphToChar.pop(face.charToGlyph.get(0xFE8E), None)
    # every word is told by its width: they are all of another length
    line = ["\u0628" * n + ("\u0646\u064b\u0627" if n in (2, 3, 6) else "\u0628\u0628\u0628") for n in (1, 2, 3, 4, 5, 6)]
    from reportlab.pdfgen.canvas import Canvas  # noqa: E402,F401
    out = [str(w.text) for w in seen_order(" ".join(line), True) if str(w.text).strip()]
    sizes = [len(x) for x in out]
    check(sizes == sorted(sizes, reverse=True) and len(sizes) == 6, "Arabic words whose shapes have no letter code stay in their order", sizes)
    # (many fonts, also Windows' own, have one glyph for a space and a no-break space; then the two words changed places. Both kinds.)
    hard, was = next((g for g, signs in face.glyphToChar.items() if 0xA0 in signs), None), dict(face.glyphToChar)
    for signs, kind in (([0xA0], "with a glyph of its own"), ([0x20, 0xA0], "with the same glyph as a space")):
        if hard is not None:
            face.glyphToChar[hard] = signs
        held = [str(w.text) for w in seen_order(" ".join(line[:4]) + "\u00a0" + line[4], True)]
        sizes = [len(x) for w in held for x in re.split("[ \u00a0]", w) if x]
        check(sizes == sorted(sizes, reverse=True) and len(sizes) == 5, "... also the last two, held together by a no-break space " + kind, sizes)
    face.glyphToChar.clear()
    face.glyphToChar.update(was)
    number = "".join(str(w.text) for w in seen_order("\u05d1\u05d1 2010, \u05d1\u05d1\u05d1", True))
    check(re.sub(r"[^\d, ]", "", number).strip() == ",2010", "a comma after a number stands on its left in a Hebrew line", number)
words_h = " ".join(["\u05d4\u05d5\u05d0 \u05d4\u05dc\u05da \u05d4\u05d1\u05d9\u05ea\u05d4"] * 14)
heb = Book(title="T", author="A", language="he", chapters=[Chapter(title="One", blocks=[Block("para", words_h), Block("item", words_h, bullet="\u2022"), Block("para", words_h, indent=2)])])
bf_pdf.build_pdf(heb, dict(D, indent=0.5, toc=False, title_page=False, align="Justified"), OUT, log=lambda *a: None)
d = pdfium.PdfDocument(OUT)
tp = d[0].get_textpage()
rows = {}
for i in range(tp.count_chars()):
    x0, y0, x1, y1 = tp.get_charbox(i)
    if x1 - x0 > .5 and "\u0590" < tp.get_text_range(i, 1) < "\u05ff":
        r = rows.setdefault(round((y0 + y1) / 28), [999, 0])
        r[0], r[1] = min(r[0], x0), max(r[1], x1)
ends = [(round(a), round(b)) for _y, (a, b) in sorted(rows.items(), reverse=True)]
right = max(b for _a, b in ends)
check(len(ends) >= 7 and abs(ends[0][1] - (right - 36)) < 4 and abs(ends[1][1] - right) < 4 and min(a for a, _b in ends) == min(ends[0][0], ends[1][0], *(a for a, _b in ends)) and
      abs(ends[0][0] - ends[1][0]) < 5, "a Hebrew paragraph's first line is set in on the right", ends)
d.close()

# the contents page of a Hebrew book: the titles on the right, the page numbers on the left, nothing over each other
heb = Book(title="T", author="A", language="he", chapters=[Chapter(title="\u05d4\u05d5\u05d0 \u05d4\u05dc\u05da \u05d4\u05d1\u05d9\u05ea\u05d4", blocks=[Block("para", words_h)]) for _ in range(3)])
for kw in (dict(toc_dots=True), dict(toc_dots=True, toc_leader="Line", toc_num_size=14), dict(toc_num_pos=bf_pdf.TOC_NUM_POS[1])):
    bf_pdf.build_pdf(heb, dict(D, title_page=False, **kw), OUT, log=lambda *a: None)
    d = pdfium.PdfDocument(OUT)
    tp = d[0].get_textpage()
    rows = {}
    for i in range(tp.count_chars()):
        c, (x0, y0, x1, y1) = tp.get_text_range(i, 1), tp.get_charbox(i)
        if x1 - x0 > .3 and 200 < (y0 + y1) / 2 < 680 and (c.isdigit() or c == "." or "\u0590" < c < "\u05ff"):
            rows.setdefault(round(y0 / 12), {}).setdefault("n" if c.isdigit() else "." if c == "." else "t", []).append((x0, x1))
    d.close()
    good = [r for r in rows.values() if "t" in r and "n" in r and max(b for _a, b in r["n"]) < min(a for a, _b in r["t"]) and
            max(b for _a, b in r["t"]) > 520 and all(a >= max(b for _a, b in r["n"]) - 1 and b <= min(a for a, _b in r["t"]) + 1 for a, b in r.get(".", []))]
    check(len(good) == 3, f"a Hebrew contents page: titles on the right, numbers on the left ({', '.join(kw)})", rows)

# the same book as an e-book and a Word file
heb.chapters[0].blocks = [Block("para", words_h), Block("item", words_h, bullet="1."), Block("para", "Latin words.")]
bf_export.build_epub(heb, dict(D), os.path.join(HOME, "heb.epub"))
bf_export.build_docx(heb, dict(D, title_size=20), os.path.join(HOME, "heb.docx"))
with zipfile.ZipFile(os.path.join(HOME, "heb.epub")) as z:
    check('page-progression-direction="rtl"' in z.read("OEBPS/content.opf").decode(), "a Hebrew e-book's pages turn from right to left")
with zipfile.ZipFile(os.path.join(HOME, "heb.docx")) as z:
    doc, styles = z.read("word/document.xml").decode(), z.read("word/styles.xml").decode()
paras_ = re.findall(r"<w:p>.*?</w:p>", doc, re.S)
hebrew_ = [x for x in paras_ if "\u05d4\u05d5\u05d0" in x]
check(len(hebrew_) >= 5 and all("<w:bidi/>" in x and "<w:rtl/>" in x for x in hebrew_) and not any("<w:bidi/>" in x for x in paras_ if "Latin" in x),
      "a Word file says which paragraphs run from right to left", (len(hebrew_), sum("<w:bidi/>" in x for x in hebrew_)))
check('<w:szCs w:val="40"/>' in re.search(r'w:styleId="Heading1".*?</w:style>', styles, re.S).group(0), "... and their titles have the titles' size")

# ---------------------------------------------------------------- designed pages: letters the font hasn't got (they were black boxes)
import bf_design  # noqa: E402
s_ = dict(bf_core.DEFAULTS, toc_dots=True)
pw_, ph_ = (x * 72 for x in bf_core.page_size_inches(s_))
for what, names, body in (("Russian and Polish", ["\u0413\u043b\u0430\u0432\u0430 \u043f\u0435\u0440\u0432\u0430\u044f", "\u0141\u00f3d\u017a w nocy", "The end"], "Text. "),
                          ("Hebrew", ["\u05e4\u05e8\u05e7 \u05e8\u05d0\u05e9\u05d5\u05df", "\u05d4\u05e1\u05d5\u05e3 \u05e9\u05dc \u05d4\u05e1\u05e4\u05e8"], "\u05d4\u05d5\u05d0 \u05d4\u05dc\u05da. ")):
    b = Book(title=names[0], author="A", chapters=[C(n, [Block("para", body * 20)]) for n in names])
    b.designs = {"contents": bf_design.from_automatic("contents", b, s_, pw_, ph_)}
    out = tempfile.mktemp(suffix=".pdf")
    bf_pdf.build_pdf(b, s_, out, log=lambda m: None)
    pdf = pdfium.PdfDocument(out)
    page = next(p for p in pdf if "CONTENTS" in p.get_textpage().get_text_range())
    tp = page.get_textpage()
    words_ = tp.get_text_range()
    left_ = {}
    for i in range(tp.count_chars()):
        ch = tp.get_text_range(i, 1)
        if ch.isalnum() and ch not in "CONTENTS":
            left_.setdefault(ch.isdigit(), []).append(tp.get_charbox(i)[0])
    if what == "Hebrew":
        check(left_ and max(left_[True]) < min(left_[False]), "a designed contents list with Hebrew titles is mirrored: numbers left, titles right",
              {k: (min(v), max(v)) for k, v in left_.items()})
    else:
        check(all(n.lower() in words_.lower() for n in names) and min(left_[True]) > max(left_[False]), f"a designed contents list prints its titles in {what}", words_)
fo = bf_design.Fonts(s_, *(bf_pdf.font_roles(s_, lambda m: None)[:2]))
check("<font" in fo.letters("\u0416\u0416", fo.pick(""), 12) and fo.letters("Plain", fo.pick(""), 12) == "Plain",
      "... and so do the designer's page and the title page's picture for the e-book", fo.letters("\u0416\u0416", fo.pick(""), 12))

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
