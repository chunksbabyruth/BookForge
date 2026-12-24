"""BookForge 3.0.1: no word and no picture of a book gets lost when it is read (found by making messy files and following every
word, 2026-12-23, before the release). Each part failed in 3.0.0 and before.

- e-books: chapters and pictures whose file names have a space or letters of another alphabet (part%2001.html), pictures made
  with SVG or written into the page; what is missing from the file is said;
- web pages and e-books: old pages without closing tags, <font> / <a name> / <span> round whole paragraphs, pages laid out with
  tables, lists right in lists, captions, <dl> with <div>, pictures in headings, tables and definitions, formulas, ruby;
- a prologue whose heading is of another size than the chapters' is a chapter; other text left out before chapter 1 is said;
- Word: text in content controls (templates, cover pages), in the body and in tables; not Word's own table of contents.

Run: python tests/test_import_301.py"""
import io
import os
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
HOME = tempfile.mkdtemp(prefix="bf-import301-")
os.environ.update(HOME=HOME, APPDATA=HOME, BOOKFORGE_NO_UPDATE_CHECK="1", BOOKFORGE_NO_OPEN="1")
import faulthandler  # noqa: E402

faulthandler.dump_traceback_later(600, exit=True)
fails = []


def check(ok, what):
    print(("PASS  " if ok else "FAIL  ") + what, flush=True)
    if not ok:
        fails.append(what)


import bf_core  # noqa: E402
from PIL import Image  # noqa: E402

D = bf_core.DEFAULTS
b_ = io.BytesIO()
Image.new("RGB", (60, 40), "navy").save(b_, "PNG")
PNG = b_.getvalue()
open(os.path.join(HOME, "p.png"), "wb").write(PNG)
logs = []


def read(path, **kw):
    logs.clear()
    return bf_core.load_book(dict(D, source_path=path, **kw), log=logs.append)


def epub(docs, extra=(), names=None):
    """docs: [(name in the ZIP file, name in the list, body)]"""
    p = os.path.join(HOME, "b.epub")
    man = "".join(f'<item id="i{i}" href="{h}" media-type="application/xhtml+xml"/>' for i, (_n, h, _b) in enumerate(docs))
    spine = "".join(f'<itemref idref="i{i}"/>' for i in range(len(docs)))
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("META-INF/container.xml", '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>'
                   '<rootfile full-path="OEBPS/c.opf"/></rootfiles></container>')
        z.writestr("OEBPS/c.opf", '<package xmlns="http://www.idpf.org/2007/opf"><metadata '
                   'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>The Lamp</dc:title></metadata><manifest>'
                   f'{man}</manifest><spine>{spine}</spine></package>')
        for n, _h, body in docs:
            if n:
                z.writestr("OEBPS/" + n, f'<html xmlns="http://www.w3.org/1999/xhtml"><body>{body}</body></html>')
        for n, data in extra:
            z.writestr("OEBPS/" + n, data)
    return p


def page(body, title="The Lamp"):
    p = os.path.join(HOME, "p.html")
    open(p, "w", encoding="utf-8").write(f"<html><head><title>{title}</title></head><body>{body}</body></html>")
    return p


def shape(book):
    """[(title, [(kind, text) or "PICTURE"])]"""
    return [(c.title, ["PICTURE" if x.kind == "image" else (x.kind, bf_core.plain(x.text or " / ".join(x.lines or []))) for x in c.blocks])
            for c in book.chapters]


# ---------------------------------------------------------------- e-books: the names of their files
C = "<p>Words of chapter %d.</p>"
docs = [("part 01.html", "part%2001.html"), ("part 02.html", "part 02.html"), ("\u0433\u043b\u0430\u0432\u0430 3.xhtml", "%D0%B3%D0%BB%D0%B0%D0%B2%D0%B0%203.xhtml"),
        ("Text/Ch4.XHTML", "text/ch4.xhtml"), ("50% off.html", "50% off.html"), ("a&b.html", "a&amp;b.html"), ("c%20d.html", "c%20d.html"),
        ("cafe\u0301.html", "caf%C3%A9.html"), ("e.html", "e.html#start")]
b = read(epub([(n, h, f"<h2>Chapter {i}</h2>" + C % i) for i, (n, h) in enumerate(docs, 1)]))
got = [i for i in range(1, len(docs) + 1) if f"Words of chapter {i}." in str(shape(b))]
check(len(got) == len(docs), f"an e-book's chapters are found by every way of writing their file names ({len(got)} of {len(docs)})")
pics = [("my picture.png", "my%20picture.png"), ("\u043a\u043e\u0442.png", "%D0%BA%D0%BE%D1%82.png"), ("Images/A.PNG", "images/a.png")]
import base64  # noqa: E402

body = "<h2>Chapter 1</h2>" + "".join(f'<p><img src="{h}"/></p>' for _n, h in pics) + \
    "<div><svg xmlns='http://www.w3.org/2000/svg' xmlns:xlink='http://www.w3.org/1999/xlink'><image xlink:href='my%20picture.png'/></svg></div>" + \
    f"<p><img src='data:image/png;base64,{base64.b64encode(PNG).decode()}'/></p><h2>Chapter 2</h2><p>x</p>"
b = read(epub([("a.xhtml", "a.xhtml", body)], extra=[(n, PNG) for n, _h in pics]), include_images=True)
n = sum(x.kind == "image" for c in b.chapters for x in c.blocks)
check(n == 5, f"... and its pictures, in SVG and in the page itself too ({n} of 5)")
b = read(epub([("a.xhtml", "a.xhtml", "<h2>Chapter 1</h2><p>x</p>"), ("", "gone.xhtml", ""), ("c.xhtml", "c.xhtml", "<h2>Chapter 3</h2><p>x</p>")]))
check(any("1 part(s) of this e-book are missing" in m for m in logs), f"a part that isn't in the file is said {logs}")

# ---------------------------------------------------------------- web pages
CASES = [
    ("paragraphs without closing tags", "<H2>Chapter 1</H2><P>one<P>two<BR>more<H2>Chapter 2</H2><P>three",
     [("Chapter 1", [("para", "one"), ("para", "two more")]), ("Chapter 2", [("para", "three")])]),
    ("lists, tables and definitions without them", "<p>a<UL><LI>aa<LI>bb</UL><TABLE><TR><TD>a<TD>b<TR><TD>c</TABLE><DL><DT>t<DD>d</DL>",
     [("The Lamp", [("para", "a"), ("item", "aa"), ("item", "bb"), ("para", "a b"), ("para", "c"), ("para", "t d")])]),
    ("<font>, <a name>, <b> round paragraphs and headings",
     "<font size=3><a name='x'><h2>Chapter 1</h2></a><p>one</p><b><p>two</p></b></font><h2>Chapter 2</h2><span><div>x</div><div>y</div></span>",
     [("Chapter 1", [("para", "one"), ("para", "two")]), ("Chapter 2", [("para", "x"), ("para", "y")])]),
    ("a page laid out with a table", "<table><tr><td><h2>Chapter 1</h2><p>one</p><p>two</p><h2>Chapter 2</h2><p>three</p></td></tr></table>",
     [("Chapter 1", [("para", "one"), ("para", "two")]), ("Chapter 2", [("para", "three")])]),
    ("a table with a caption, a table in it and pictures",
     "<table><caption>Cap</caption><tr><td>a</td><td>b <img src='p.png'></td></tr><tr><td>o<table><tr><td>i1</td><td>i2</td></tr></table></td></tr></table>",
     [("The Lamp", [("para", "Cap"), ("para", "a b"), "PICTURE", ("para", "o"), ("para", "i1 i2")])]),
    ("lists right in lists, words between the points", "<ul>loose<li>one</li><ul><li>in</li></ul><p>p</p><li>two</li></ul>",
     [("The Lamp", [("item", "loose"), ("item", "one"), ("item", "in"), ("item", "p"), ("item", "two")])]),
    ("definitions in <div>s, with paragraphs", "<dl><div><dt>t</dt><dd>d</dd></div><dt>u</dt><dd><p>One</p><p>Two</p></dd></dl>",
     [("The Lamp", [("para", "t d"), ("para", "u One"), ("para", "Two")])]),
    ("chapter headings that are pictures", "<h2><img src='p.png' alt='Chapter One'></h2><p>a</p><h2><img src='p.png' alt='Chapter Two'></h2><p>b</p>",
     [("Chapter One", ["PICTURE", ("para", "a")]), ("Chapter Two", ["PICTURE", ("para", "b")])]),
    ("small tags in running text", "<div>Press <kbd>Ctrl</kbd> at <time>noon</time>, <samp>ok</samp></div>",
     [("The Lamp", [("para", "Press Ctrl at noon, ok")])]),
    ("formulas", "<p>If <math><mi>x</mi><mo>=</mo><mfrac><mn>1</mn><mn>2</mn></mfrac><annotation>TeX</annotation></math> then</p>",
     [("The Lamp", [("para", "If x = 1/2 then")])]),
    ("readings over characters", "<p><ruby>\u6f22<rp>(</rp><rt>\u304b\u3093</rt><rp>)</rp>\u5b57<rt>\u3058</rt></ruby> end</p>",
     [("The Lamp", [("para", "\u6f22\u5b57\uff08\u304b\u3093\u3058\uff09 end")])]),
]
for what, html_, want in CASES:
    got = shape(read(page(html_), include_images=True))
    norm = [(t, [x if x == "PICTURE" else (x[0], " ".join(x[1].split())) for x in bl]) for t, bl in got]
    check(norm == want, f"{what}" + ("" if norm == want else f": {norm}"))
b = read(page("<i><p>one</p><p>two</p></i>"))
check([x.text for x in b.chapters[0].blocks] == ["<i>one</i>", "<i>two</i>"], "italics round two paragraphs stay on both")

# ---------------------------------------------------------------- before the first chapter
P = "<p>" + "The prologue tells of the lamp and the storm. " * 12 + "</p>"
CH = "<h2>Chapter 1</h2><p>One.</p><h2>Chapter 2</h2><p>Two.</p>"
for what, head in (("a bigger heading", "<h1>Prologue</h1>"), ("a smaller one", "<h1>The Lamp</h1><h3>Prologue</h3>"),
                   ("a bold line", "<h1>The Lamp</h1><p><b>Prologue</b></p>"), ("in Russian", "<h1>\u041f\u0440\u043e\u043b\u043e\u0433</h1>")):
    b = read(page(head + P + CH))
    check(len(b.chapters) == 3 and "storm" in str(shape(b)[0]), f"a prologue under {what} is a chapter {[c.title for c in b.chapters]}")
b = read(page("<h1>The Lamp</h1>" + P * 2 + CH))
check(len(b.chapters) == 2 and any("words before the first chapter aren't in the book" in m for m in logs), "other text left out is said")
b = read(page("<h1>The Lamp</h1><p>by A. Writer</p><p>1901</p>" + CH))
check(len(b.chapters) == 2 and not logs, "a title page isn't worth a word")
b = read(page("<h1>Prologue</h1><p>Short.</p>" + CH))
check([c.title for c in b.chapters] == ["Chapter 1", "Chapter 2"], "a heading with hardly any text after it is left alone")

# ---------------------------------------------------------------- Word
import docx  # noqa: E402
from docx.oxml import parse_xml  # noqa: E402
from docx.oxml.ns import nsdecls  # noqa: E402

d = docx.Document()
d.add_heading("Chapter 1", 1)
d.add_paragraph("Before.")
t = d.add_table(1, 2)
t.cell(0, 0).paragraphs[0].add_run("cell")
W = nsdecls("w")


def control(text, gallery=""):
    g = f'<w:sdtPr><w:docPartObj><w:docPartGallery w:val="{gallery}"/></w:docPartObj></w:sdtPr>' if gallery else "<w:sdtPr/>"
    return parse_xml(f"<w:sdt {W}>{g}<w:sdtContent><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:sdtContent></w:sdt>")


body = d.element.body
body.insert(1, control("Cover words.", "Cover Pages"))
body.insert(2, control("Contents 1 2 3", "Table of Contents"))
body.insert(3, control("Template words."))
t.cell(0, 1)._tc.append(control("Cell words."))
d.add_heading("Chapter 2", 1)
d.add_paragraph("After.")
p = os.path.join(HOME, "w.docx")
d.save(p)
tx = str(shape(read(p)))
check(all(w in tx for w in ("Cover words.", "Template words.", "Cell words.", "Before.", "After.")), f"Word: text in content controls ({tx[:300]})")
check("Contents 1 2 3" not in tx, "... but not Word's own table of contents")
check("Contents 1 2 3" in str(shape(read(p, skip_contents=False))), "... unless the contents list is kept")

# ---------------------------------------------------------------- the same as before where nothing was wrong
b = read(page("<h1>The Lamp</h1><h2>Chapter 1</h2><p>A <i>word</i> or <b>two</b>.<br>Next line.</p><ul><li>one<ul><li>in</li></ul></li></ul>"
              "<table><tr><td>a</td><td>b</td></tr></table><blockquote>q</blockquote><hr><p>z</p><h2>Chapter 2</h2><p>x</p>"))
want = [("para", "A <i>word</i> or <b>two</b>.<br/>Next line."), ("item", "one"), ("item", "in"), ("para", "a\u2003b"), ("quote", "q"),
        ("scene", ""), ("para", "z")]
got = [(x.kind, x.text) for x in b.chapters[0].blocks]
check(got == want, "an ordinary page is read as before" + ("" if got == want else f" {got}"))

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
