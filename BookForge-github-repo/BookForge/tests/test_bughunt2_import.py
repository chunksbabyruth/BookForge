"""The second bug hunt (2026-12-25), reading books. Every part failed in 3.1.0.

- e-books and web pages: a poem's title and author outside its stanzas were lost; boxes called "reverse" or "universe" became
  poems; classes such as "capital" became italics; italics and bold made with the stylesheet, and the quotation marks of <q>,
  were lost; lists numbered a, b, c or i, ii, iii came in as 1, 2, 3;
- the joiners in Persian, Urdu, Hindi and Bengali words were removed; a no-break space before "!" or in "10 000" became an
  ordinary one;
- Markdown: words in italics that go on in the next line, list points of two lines, "## Title ##", comments and page tags;
- sentences such as "Part of me wanted to run." became parts and chapters;
- Word: the Emphasis and Strong styles, equations, readings over words, list and automatic chapter numbers, headings in a style of
  one's own;
  hidden text was printed;
- text files: one damaged byte turned every accent into rubbish; Chinese, Japanese and Korean files were read as Russian;
- PDFs: every line of a quotation became a paragraph, the text after a list was joined to its last point, on a page of short
  paragraphs all became one, "Chapter 2" became the last words of chapter 1, "old-fashioned" became "oldfashioned" at the end
  of a line, and a book whose headings are only a little bigger than its text had no chapters;
- Project Gutenberg's texts: the book was called "11-0", without its author; a book with a list of its chapters and no "Chapter 1"
  lines was one chapter; poems were run together as prose; "By Rudyard Kipling" was the first chapter, and the page's "enlarge"
  buttons were pictures of the book;
- e-books with only their fonts scrambled were called DRM-protected; a picture as a page of its own was read as text; an Arabic
  or French book was taken for Punjabi or Spanish;
- e-books with small mistakes in their lists didn't open; other kinds of files made pages of rubbish; errors in Python's words.

Run: python tests/test_bughunt2_import.py"""
import textwrap
import os
import random
import sys
import tempfile
import zipfile

try:
    sys.stdout.reconfigure(errors="backslashreplace")
except Exception:                                           # noqa: BLE001
    pass
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
HOME = tempfile.mkdtemp(prefix="bf-hunt2a-")
os.environ.update(HOME=HOME, APPDATA=HOME, BOOKFORGE_NO_UPDATE_CHECK="1", BOOKFORGE_NO_OPEN="1")
import bf_core  # noqa: E402

fails = []


def check(ok, what, got=None):
    print(("PASS  " if ok else "FAIL  ") + what + ("" if ok or got is None else f"   got {got!r}"), flush=True)
    if not ok:
        fails.append(what)


def put(data, ext):
    p = tempfile.mktemp(suffix=ext, dir=HOME)
    with open(p, "wb") as f:
        f.write(data if isinstance(data, bytes) else data.encode("utf-8"))
    return p


def epub(body, css="", opf=None, container=None):
    p = tempfile.mktemp(suffix=".epub", dir=HOME)
    first = "<h2>Chapter 1</h2><p>" + "Words here. " * 20 + "</p>"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("mimetype", "application/epub+zip")
        if container is not False:
            z.writestr("META-INF/container.xml", container or '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
                       '<rootfiles><rootfile full-path="O/c.opf"/></rootfiles></container>')
        z.writestr("O/c.opf", opf or OPF)
        z.writestr("O/s.css", css)
        for name, b in (("a", first), ("b", "<h2>Chapter 2</h2>" + body)):
            z.writestr(f"O/{name}.xhtml", '<html xmlns="http://www.w3.org/1999/xhtml"><head><title>x</title></head><body>'
                       + b + "</body></html>")
    return p


OPF = ('<package xmlns="http://www.idpf.org/2007/opf"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>T</dc:title>'
       '</metadata><manifest><item id="a" href="a.xhtml" media-type="application/xhtml+xml"/><item id="b" href="b.xhtml" '
       'media-type="application/xhtml+xml"/><item id="s" href="s.css" media-type="text/css"/></manifest><spine>'
       '<itemref idref="a"/><itemref idref="b"/></spine></package>')


def load(path=None, paste="", **kw):
    log = []
    s = dict(bf_core.DEFAULTS, **kw)
    s.update(source_mode="paste") if path is None else s.update(source_path=path)
    return bf_core.load_book(s, paste, log.append), log


def last(body, css="", **kw):
    return load(epub(body, css), **kw)[0].chapters[-1].blocks


# ---------------------------------------------------------------- e-books and web pages
b = last('<div class="poem"><p class="t">The Title</p><div class="stanza"><p>one</p><p>two</p></div><p>Keats</p></div>')
check([x.lines for x in b] == [["The Title", "", "one", "two", "", "Keats"]], "a poem's title and author outside its stanzas",
      [x.lines for x in b])
b = last('<div class="stanza"><p class="stanza-line">one</p><p class="stanza-line">two</p></div>')
check(b[0].lines == ["one", "two"], "lines called stanza-line aren't stanzas", b[0].lines)
b = last('<div class="poem"><h3>The Raven</h3><p>one</p><p>two</p></div>')
check([(x.kind, x.text or x.lines) for x in b] == [("head", "The Raven"), ("verse", ["one", "two"])], "a poem's heading is a heading",
      [(x.kind, x.text, x.lines) for x in b])
for cls in ("flex-row-reverse", "universe", "conversation"):
    b = last(f'<div class="{cls}"><p>First.</p><p>Second.</p></div>')
    check([x.kind for x in b] == ["para", "para"], f"a box called {cls} isn't a poem", [x.kind for x in b])
b = last('<p><span class="capital">T</span>he <span class="digital">x</span> <span class="italic">i</span></p>')
check(b[0].text == "The x <i>i</i>", "capital and digital aren't italics", b[0].text)
CSS = ".C1{font-style:italic} span.C2{font-weight:700} .big{font-weight:bold}"
b = last('<p>a <span class="C1">ship</span> <span class="C2">b</span> <span style="font-weight:bold">c</span> <i class="C1">d</i></p>'
         '<p class="C1">A letter.</p><p>Plain words, more of them than in the letter.</p>', CSS)
check(b[0].text == "a <i>ship</i> <b>b</b> <b>c</b> <i>d</i>", "italics and bold from the stylesheet", b[0].text)
check(b[1].text == "<i>A letter.</i>" and b[2].text.startswith("Plain"), "a paragraph in italics by its style", b[1].text)
b = last('<p class="big">Everything is</p><p class="big">set in bold here.</p>', CSS)
check(b[0].text == "Everything is", "... but not when most of the page looks so", b[0].text)
p = put("<html><head><style>.c3{font-style:italic}</style></head><body><h2>A</h2><p>x <span class='c3'>y</span></p><h2>B</h2>"
        "<p>z</p></body></html>", ".html")
check(load(p)[0].chapters[0].blocks[0].text == "x <i>y</i>", "the same in a web page")
b = last('<ol type="a"><li>x</li><li>y</li></ol><ol type="I" start="3"><li>x</li><li value="7">y</li></ol><ol class="r"><li>x</li>'
         '</ol><ol reversed="reversed"><li>x</li><li>y</li></ol>', ".r{list-style-type:lower-roman}")
check([x.bullet for x in b] == ["a.", "b.", "III.", "VII.", "i.", "2.", "1."], "list numbers as the page shows them",
      [x.bullet for x in b])
b = last("<p><q>Yes</q> and <q>\u201cno\u201d</q></p>")
check(b[0].text == "\u201cYes\u201d and \u201cno\u201d", "the quotation marks of <q>", b[0].text)
FA, BN = "\u0645\u06cc\u200c\u0631\u0648\u0645", "\u09b0\u200d\u09cd\u09af\u09be\u09ac"
b = last(f"<p>{FA} {BN} soft\u200bly zero\u200dwidth</p>")
check(b[0].text == f"{FA} {BN} softly zerowidth", "joiners stay in Persian and Bengali words, and only there", b[0].text)
b = last("<p>Oui\u00a0! \u00ab\u202fNon\u202f\u00bb 10\u202f000 a\u00a0b \u00a0\u00a0 c</p><p>\u00a0</p>")
check(b[0].text == "Oui\u00a0! \u00ab\u00a0Non\u00a0\u00bb 10\u00a0000 a b c" and len(b) == 1, "no-break spaces before marks and in numbers",
      b[0].text)

# ---------------------------------------------------------------- e-books with small mistakes, damaged and other files
for name, kw in (("something before the first tag", dict(opf=' \n<?xml version="1.0"?>' + OPF)),
                 ("a bare & and &nbsp; in the title", dict(opf=OPF.replace(">T<", ">A &nbsp; B & C<"))),
                 ("no namespace", dict(opf=OPF.replace(' xmlns="http://www.idpf.org/2007/opf"', ""))),
                 ("no container file", dict(container=False))):
    check(len(load(epub("<p>x</p>", **kw))[0].chapters) == 2, f"an e-book with {name} opens")


def problem(path, **kw):
    try:
        load(path, **kw)
    except ValueError as e:
        return str(e)
    except Exception as e:                                  # noqa: BLE001
        return f"{type(e).__name__}: {e}"
    return "no error"


raw = open(epub("<p>x</p>"), "rb").read()
check(problem(put(raw[:len(raw) // 2], ".epub")) == bf_core.EPUB_PROBLEM, "half an e-book: plain words")
check(problem(epub("<p>x</p>", opf=OPF.split("<spine>")[0] + "</package>")) == bf_core.EPUB_PROBLEM, "no reading order: plain words")
check(problem(put(b"x" * 99, ".docx")) == bf_core.DOCX_PROBLEM, "a .docx that isn't one: plain words")
for name, data in ((".doc", bytes.fromhex("d0cf11e0a1b11ae1") + b"a\0" * 400), (".rtf", b"{\\rtf1 Hello}"), (".odt", raw),
                   (".mobi", b"T" * 60 + b"BOOKMOBI" + b"\0" * 99)):
    check(problem(put(data, name)) == bf_core.KIND_PROBLEM, f"a {name} file isn't read as text")

ENC = ('<encryption xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><EncryptedData xmlns="http://www.w3.org/2001/04/xmlenc#">'
       '<EncryptionMethod Algorithm="%s"/><CipherData><CipherReference URI="%s"/></CipherData></EncryptedData></encryption>')


def with_file(name, data, **kw):
    p = epub("<p>x</p>", **kw)
    with zipfile.ZipFile(p, "a") as z:
        z.writestr(name, data)
    return p


for how in ("http://www.idpf.org/2008/embedding", "http://ns.adobe.com/pdf/enc#RC"):
    check(problem(with_file("META-INF/encryption.xml", ENC % (how, "O/f.otf"))) == "no error", f"an e-book with scrambled fonts opens ({how[7:20]})")
check("DRM" in problem(with_file("META-INF/encryption.xml", ENC % ("http://www.w3.org/2001/04/xmlenc#aes128-cbc", "O/a.xhtml"))),
      "... one with DRM still doesn't")
import io  # noqa: E402

from PIL import Image  # noqa: E402

png = io.BytesIO()
Image.effect_noise((200, 300), 90).save(png, "PNG")
opf = OPF.replace("</manifest>", '<item id="p" href="p.png" media-type="image/png"/></manifest>').replace("</spine>", '<itemref idref="p"/></spine>')
bk = load(with_file("O/p.png", png.getvalue(), opf=opf), include_images=True)[0]
check([x.kind for x in bk.chapters[-1].blocks] == ["para", "image"], "a picture that is a page of its own",
      [x.kind for x in bk.chapters[-1].blocks][:9])
FR = "Il y avait une fois un petit gar\u00e7on qui ne voulait pas aller \u00e0 l'\u00e9cole. La m\u00e8re ne disait rien, que faire ? " * 3
check(bf_core.detect_language(FR) is None and bf_core.content_language({}, "\u0645\u0627 \u0647\u0648 " * 30, {"language": "ar"}) is None,
      "French isn't Spanish, and a book that says it is Arabic isn't Punjabi", bf_core.detect_language(FR))

# ---------------------------------------------------------------- Project Gutenberg
HEAD = ("The Project Gutenberg EBook of The Wood Book, by Ann Lee\n\nTitle: The Wood Book\n\nAuthor: Ann Lee\n\n"
        "*** START OF THIS PROJECT GUTENBERG EBOOK THE WOOD BOOK ***\n\n\n")
PROSE = ("It was seven o'clock of a very warm evening in the hills when the\nfather woke up from his day's rest, scratched himself, yawned, and\n"
         "spread out his hands one after the other to get rid of the sleep.\n\n")
POEM = ("     Now the kite brings home the night\n        That the bat sets free--\n     The herds are shut in byre and hut\n"
        "        For loosed till dawn are we.\n\n     This is the hour of pride and power,\n        Talon and tush and claw.\n\n")
QUOTE = ("     He wrote that he had seen the place, and that it was a very\n     good place, with water and trees and a road that went down to\n"
         "     the sea, and that he would come home in the spring.\n\n")
names = ["The First Night", "Hunting", "The White Seal", "Home Again"]
body = "THE WOOD BOOK\n\nBy Ann Lee\n\n\nContents\n\n" + "".join(f"     {n}\n" for n in names) + "\n\n\n" + \
       "".join(f"{n}\n\n{POEM}{PROSE * 2}{QUOTE}{PROSE}\nGUNS\n\n{PROSE}DRUMS\n\n{PROSE}\n" for n in names)
bk = load(put(HEAD + body + "*** END OF THIS PROJECT GUTENBERG EBOOK ***\n", ".txt"))[0]
check((bk.title, bk.author) == ("The Wood Book", "Ann Lee"), "its title and author, not the file's name", (bk.title, bk.author))
check([c.title for c in bk.chapters] == names, "chapters from its list of contents", [c.title for c in bk.chapters])
b = bk.chapters[0].blocks
check(b[0].kind == "verse" and b[0].lines == ["Now the kite brings home the night", "That the bat sets free--", "The herds are shut in byre and hut",
      "For loosed till dawn are we.", "", "This is the hour of pride and power,", "Talon and tush and claw."], "a poem keeps its lines",
      (b[0].kind, b[0].lines or b[0].text))
check(b[3].kind == "para" and b[3].text.startswith("He wrote") and b[3].text.endswith("in the spring."), "a quotation that is set in isn't a poem", b[3].kind)
page = ("<html><head><title>The Wood Book, by Ann Lee</title></head><body><pre>" + HEAD + "</pre><h1>THE WOOD BOOK</h1><h2>By Ann Lee</h2>"
        "<p><a href='images/a.png'><img src='images/enlarge.png'></a></p>" +
        "".join(f"<h2>{n}</h2><p>{PROSE}</p><div><img src='images/a.png'><br><a href='images/a.png'><img src='images/enlarge.png'></a></div>"
                for n in names) + "</body></html>")
folder = tempfile.mkdtemp(dir=HOME)
os.makedirs(os.path.join(folder, "images"))
for n in ("a", "enlarge"):
    Image.new("RGB", (300, 200) if n == "a" else (30, 28), "#335577").save(os.path.join(folder, "images", n + ".png"))
with open(os.path.join(folder, "p.html"), "w", encoding="utf-8") as f:
    f.write(page)
bk = load(os.path.join(folder, "p.html"), include_images=True)[0]
check((bk.title, bk.author, [c.title for c in bk.chapters]) == ("The Wood Book", "Ann Lee", names), "the same in a web page of theirs",
      (bk.title, bk.author, [c.title for c in bk.chapters]))
check([x.kind for x in bk.chapters[0].blocks] == ["para", "image"], '... without its "enlarge" buttons', [x.kind for x in bk.chapters[0].blocks])

# ---------------------------------------------------------------- Markdown and text
b = load(put("# One ##\n\nThis is *words that\ngo on* here.\n\n- point one\n  goes on\n- point two\n\n<!-- a\nnote --><div align=\"center\">mid</div>\n"
             "\n[w](http://x.org/a_(b)) `<!-- c -->`\n\n# E=mc<sup>2</sup>\n\nx\n", ".md"))[0]
check([c.title for c in b.chapters] == ["One", "E=mc2"], "Markdown headings without their marks and tags", [c.title for c in b.chapters])
got = [(x.kind, x.text) for x in b.chapters[0].blocks]
check(got == [("para", "This is <i>words that go on</i> here."), ("item", "point one goes on"), ("item", "point two"), ("para", "mid"),
              ("para", "w &lt;!-- c --&gt;")], "Markdown over two lines, comments and page tags", got)
LINE = "It was a long day and nobody wanted to go home. They sat.\n\n"
b = load(paste="Chapter 1\n\n" + LINE * 2 + "Part of me wanted to run.\n\n" + LINE + "Act natural, he said.\n\nBook it!\n\n" + LINE +
         "Chapter 2\n\n" + LINE * 2)[0]
check([(c.level, c.title) for c in b.chapters] == [(1, "Chapter 1"), (1, "Chapter 2")], "sentences aren't parts or chapters",
      [(c.level, c.title) for c in b.chapters])
b = load(paste="Part One\n\nChapter 1\n\n" + LINE * 2 + "Part the Second: Home\n\nChapter 2\n\n" + LINE + "Introduction to Magic\n\n" + LINE)[0]
check([(c.level, c.title) for c in b.chapters] == [(0, "Part One"), (1, "Chapter 1"), (0, "Part the Second: Home"), (1, "Chapter 2"), (1, "Introduction to Magic")],
      "headings still are; two parts of a chapter each", [(c.level, c.title) for c in b.chapters])
check(all(not bf_core.keyword_sentence(x) for x in ("Chapter two", "Book the first.", "Part iv.", "Introduction to magic.", "Prologue.",
                                                  "Act V: the end.", "Section A.")), "headings that end like a sentence stay headings")
b = load(paste="Chapter 1\n\nab\x1a\x01c\n\nChapter 2\n\nx\n")[0]
check(b.chapters[0].blocks[0].text == "abc", "control characters are left out")

TEXTS = {
    "gb18030": "\u7b2c\u4e00\u7ae0\n\n\u4eca\u5929\u5929\u6c14\u5f88\u597d\u3002\u6211\u4eec\u53bb\u516c\u56ed\u73a9\u4e86\u4e00\u6574\u5929\uff0c\u5927\u5bb6\u90fd\u5f88\u9ad8\u5174\u3002\n",
    "big5": "\u7b2c\u4e00\u7ae0\n\n\u4eca\u5929\u5929\u6c23\u5f88\u597d\u3002\u6211\u5011\u53bb\u516c\u5712\u73a9\u4e86\u4e00\u6574\u5929\uff0c\u5927\u5bb6\u90fd\u5f88\u9ad8\u8208\u3002\n",
    "cp932": "\u7b2c\u4e00\u7ae0\n\n\u4eca\u65e5\u306f\u3068\u3066\u3082\u5929\u6c17\u304c\u3044\u3044\u3067\u3059\u3002\u79c1\u305f\u3061\u306f\u516c\u5712\u3078\u884c\u304d\u307e\u3057\u305f\u3002\n",
    "euc_jp": "\u7b2c\u4e00\u7ae0\n\n\u4eca\u65e5\u306f\u3068\u3066\u3082\u5929\u6c17\u304c\u3044\u3044\u3067\u3059\u3002\u79c1\u305f\u3061\u306f\u516c\u5712\u3078\u884c\u304d\u307e\u3057\u305f\u3002\n",
    "euc_kr": "\uc81c1\uc7a5\n\n\uc624\ub298\uc740 \ub0a0\uc528\uac00 \uc544\uc8fc \uc88b\uc2b5\ub2c8\ub2e4. \uc6b0\ub9ac\ub294 \uacf5\uc6d0\uc5d0 \uac14\uc2b5\ub2c8\ub2e4.\n",
    "cp1251": "\u0413\u043b\u0430\u0432\u0430 1\n\n\u0421\u0435\u0433\u043e\u0434\u043d\u044f \u0431\u044b\u043b\u0430 \u043e\u0447\u0435\u043d\u044c \u0445\u043e\u0440\u043e\u0448\u0430\u044f \u043f\u043e\u0433\u043e\u0434\u0430. \u041c\u044b \u043f\u043e\u0448\u043b\u0438 \u0432 \u043f\u0430\u0440\u043a.\n",
    "koi8_r": "\u0413\u043b\u0430\u0432\u0430 1\n\n\u0421\u0435\u0433\u043e\u0434\u043d\u044f \u0431\u044b\u043b\u0430 \u043e\u0447\u0435\u043d\u044c \u0445\u043e\u0440\u043e\u0448\u0430\u044f \u043f\u043e\u0433\u043e\u0434\u0430. \u041c\u044b \u043f\u043e\u0448\u043b\u0438 \u0432 \u043f\u0430\u0440\u043a.\n",
    "cp1253": "\u039a\u03b5\u03c6\u03ac\u03bb\u03b1\u03b9\u03bf 1\n\n\u03a3\u03ae\u03bc\u03b5\u03c1\u03b1 \u03bf \u03ba\u03b1\u03b9\u03c1\u03cc\u03c2 \u03ae\u03c4\u03b1\u03bd \u03c0\u03bf\u03bb\u03cd \u03ba\u03b1\u03bb\u03cc\u03c2.\n",
    "cp1252": "Chapitre 1\n\nL\u2019\u00e9t\u00e9, Zo\u00e9 \u00e9tait tr\u00e8s fatigu\u00e9e chez son fr\u00e8re a\u00een\u00e9.\n"}
for enc, t in TEXTS.items():
    wrong = [n for n in (1, 30) if bf_core.decode_text((t * n).encode(enc))[0] != t * n]
    check(not wrong, f"a text file saved as {enc}")
t = "caf\u00e9 na\u00efve \u2019 \u2014 \u201cx\u201d " * 8
check(bf_core.decode_text(t.encode() + b"it\x92s")[0] == t + "it\u2019s", "one damaged letter doesn't spoil the others")

# ---------------------------------------------------------------- Word
import docx  # noqa: E402
from docx.shared import Pt  # noqa: E402
from pypdf import PdfReader  # noqa: E402
from docx.oxml import parse_xml  # noqa: E402
from docx.oxml.ns import nsdecls  # noqa: E402


def word(fill, **kw):
    d = docx.Document()
    fill(d)
    p = tempfile.mktemp(suffix=".docx", dir=HOME)
    d.save(p)
    return load(p, **kw)


def fill(d):
    d.add_heading("One", 1)
    p = d.add_paragraph("a ")
    p.add_run("b", style="Emphasis")
    p.add_run(" ")
    p.add_run("c", style="Strong")
    p.add_run(" ")
    p.add_run("secret words").font.hidden = True
    d.add_paragraph("A saying", style="Quote")
    p = d.add_paragraph("the ")
    p._p.append(parse_xml(f'<w:r {nsdecls("w")}><w:ruby><w:rt><w:r><w:t>kan</w:t></w:r></w:rt><w:rubyBase><w:r><w:t>BASE</w:t></w:r>'
                          '</w:rubyBase></w:ruby></w:r>'))
    p._p.append(parse_xml('<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"><m:r><m:t> x=</m:t></m:r><m:f>'
                          '<m:num><m:r><m:t>a+1</m:t></m:r></m:num><m:den><m:r><m:t>b</m:t></m:r></m:den></m:f><m:sSup><m:e><m:r><m:t>c</m:t>'
                          '</m:r></m:e><m:sup><m:r><m:t>2</m:t></m:r></m:sup></m:sSup></m:oMath>'))
    n = d.part.numbering_part.element
    n.insert(0, parse_xml(f'<w:abstractNum {nsdecls("w")} w:abstractNumId="77"><w:lvl w:ilvl="0"><w:start w:val="26"/><w:numFmt '
                          'w:val="lowerLetter"/><w:lvlText w:val="(%1)"/></w:lvl><w:lvl w:ilvl="1"><w:start w:val="1"/><w:numFmt '
                          'w:val="decimal"/><w:lvlText w:val="%1.%2"/></w:lvl></w:abstractNum>'))
    n.append(parse_xml(f'<w:num {nsdecls("w")} w:numId="88"><w:abstractNumId w:val="77"/></w:num>'))
    for t, lv in (("i", 0), ("ii", 0), ("sub", 1)):
        p = d.add_paragraph(t)
        p._p.get_or_add_pPr().append(parse_xml(f'<w:numPr {nsdecls("w")}><w:ilvl w:val="{lv}"/><w:numId w:val="88"/></w:numPr>'))
    for _ in range(4):
        d.add_paragraph("Ordinary words, so that most of the document isn't in italics.")
    d.add_heading("Two", 1)
    d.add_paragraph("x")


bk, log = word(fill)
got = [(x.bullet, x.text) for x in bk.chapters[0].blocks][:6]
check(got[0][1] == "a <i>b</i> <b>c</b>", "Word's Emphasis and Strong; hidden text isn't printed", got[0][1])
check(any("hidden text" in x for x in log), "... and BookForge says so")
check(got[1][1] == "<i>A saying</i>", "a paragraph style in italics", got[1][1])
check(got[2][1] == "the BASE(kan) x=(a+1)/b" + "c<super>2</super>", "readings and equations", got[2][1])
check([x[0] for x in got[3:6]] == ["(z)", "(aa)", "aa.1"], "list numbers as Word shows them", [x[0] for x in got[3:6]])


def own_style(d):
    st = d.styles.add_style("Chapter Name", 1)
    st.base_style = d.styles["Heading 1"]
    for i in range(3):
        d.add_paragraph(f"The Name {i}", style="Chapter Name")
        d.add_paragraph("Words. " * 9)


check([c.title for c in word(own_style)[0].chapters] == ["The Name 0", "The Name 1", "The Name 2"], "chapters in a heading style of one's own")



def numbered(d):
    n = d.part.numbering_part.element
    n.insert(0, parse_xml(f'<w:abstractNum {nsdecls("w")} w:abstractNumId="60"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt '
                          'w:val="cardinalText"/><w:pStyle w:val="Heading1"/><w:lvlText w:val="Chapter %1:"/></w:lvl></w:abstractNum>'))
    n.append(parse_xml(f'<w:num {nsdecls("w")} w:numId="160"><w:abstractNumId w:val="60"/></w:num>'))
    d.styles["Heading 1"].element.get_or_add_pPr().append(parse_xml(f'<w:numPr {nsdecls("w")}><w:numId w:val="160"/></w:numPr>'))
    for t in ("The Road", "", "Home"):
        d.add_heading(t, 1)
        d.add_paragraph("Words. " * 9)
    d.add_paragraph("a point", style="List Number")
    d.add_paragraph("its next paragraph", style="List Paragraph")
    d.add_paragraph("Ordinary words.")
    d.add_paragraph("No mark in Word.", style="List Paragraph")


bk = word(numbered)[0]
check([(c.label, c.title) for c in bk.chapters] == [("Chapter One", "The Road"), ("", "Chapter Two"), ("Chapter Three", "Home")],
      "Word's automatic chapter numbers, and a chapter that has nothing else", [(c.label, c.title) for c in bk.chapters])
check([(x.kind, x.bullet) for x in bk.chapters[-1].blocks[1:]] == [("item", "1."), ("item", ""), ("para", ""), ("para", "")],
      "paragraphs without a mark in Word don't get one", [(x.kind, x.bullet) for x in bk.chapters[-1].blocks[1:]])

# ---------------------------------------------------------------- PDFs
from reportlab.pdfgen.canvas import Canvas  # noqa: E402


def pdf(pages, size=11, bold_head=13):
    """pages: [[(kind, x, text)]]: "head", "label", "" (a line), "gap"."""
    p = tempfile.mktemp(suffix=".pdf", dir=HOME)
    c = Canvas(p, pagesize=(432, 648))
    for page in pages:
        y = 590
        for kind, x, t in page:
            if kind == "gap":
                y -= 10
                continue
            big = kind == "head"
            c.setFont("Times-Bold" if big else "Times-Roman", bold_head if big else size)
            (c.drawCentredString if big or kind == "label" else c.drawString)(216 if big or kind == "label" else x, y, t)
            y -= 26 if big else 14
        c.showPage()
    c.save()
    return load(p, pdf_mode=bf_core.PDF_MODES[1])[0]


FULL = ["Nobody in the village knew where the old road went, and nobody had ever asked,",
        "because the people there were busy with their own affairs and had been for years",
        "and years; it was enough to know that it went somewhere, as all the roads do, and",
        "that somebody must have made it once, for a reason that was good enough at the time."]
quote = ["The road goes on as far as the river, and there it stops, as if it",
         "had never meant to go further; the ferry was sold long ago to a",
         "man from the coast, who took it away on a cart and left the rope."]
body = [("", 72, FULL[0]), ("", 54, FULL[1]), ("", 54, FULL[2]), ("", 54, "that somebody must have made it once.")]
one = [("label", 0, "Chapter 1"), ("head", 0, "The Road")] + body + [("", 84, x) for x in quote] + body + \
      [("", 60, "\u2022 bread and cheese for the first day of the walk"), ("", 60, "\u2022 a map")] + body + body
two = [("label", 0, "Chapter 2"), ("head", 0, "The River")] + body + [("", 72, f"\u201cIs it far?\u201d said number {i}.") for i in range(14)] + \
      [("", 72, "It was an old-fashioned question, and he thought about it on the way home, old-"),
       ("", 54, "fashioned or not, for he had a mother-in-law and a half-finished house, and a com-"),
       ("", 54, "munity to think of, which was never easy for a man who had been well-"), ("", 54, "known once.")] + body
three = [("", 72, f"\u201cHow far?\u201d said number {i}.") for i in range(20)] + body + [("label", 0, "Chapter 3"), ("head", 0, "Home")] + body
b = pdf([one, two, three])
check([(c.label, c.title) for c in b.chapters] == [("Chapter 1", "The Road"), ("Chapter 2", "The River"), ("Chapter 3", "Home")],
      "a PDF's chapters: headings a little bigger than the text, with their number lines", [(c.label, c.title) for c in b.chapters])
P = " ".join(FULL[:3]) + " that somebody must have made it once."
if len(b.chapters) == 3:
    c1, c2, c3 = ([bf_core.plain(x.text) for x in c.blocks] for c in b.chapters)
    check(c1 == [P, " ".join(quote), P, "bread and cheese for the first day of the walk", "a map", P, P],
          "a PDF's quotation is one paragraph, and the text after a list isn't part of it", [x[:30] for x in c1])
    check(c2[1:15] == [f"\u201cIs it far?\u201d said number {i}." for i in range(14)] and
          c2[17:-1] == [f"\u201cHow far?\u201d said number {i}." for i in range(20)], "every short paragraph is one", [x[:30] for x in c2])
    check("home, old-fashioned or not" in c2[15] and "a community to" in c2[15] and "been well-known once" in c2[15],
          "words cut at the end of a line: their own hyphens stay, the others go", c2[15])

# ---- plain texts as people and Project Gutenberg write them ---------------------------------------------------------------------
P1 = ("It was a long road and nobody knew where it went, although everybody had been asked about\nit at one time or another, and "
      "most of them had an answer ready for the traveller who came\nby, which was never the same one twice, and never the right one.")


def text(t, **k):
    return load(put(t.encode("utf-8"), ".txt"), **k)[0]


def heads(b):
    return [(c.level, c.label, c.title) for c in b.chapters]


def words(c):
    return [bf_core.plain(x.text or "") if x.kind != "verse" else [bf_core.plain(l) for l in x.lines] for x in c.blocks]


NAMES = ("Long", "Short", "Old", "New")
b = text("\n\n".join(f"Chapter {i}\nThe {w} Road\n\n{P1}\n\n{P1}" for i, w in enumerate(NAMES, 1)))
check(heads(b) == [(1, f"Chapter {i}", f"The {w} Road") for i, w in enumerate(NAMES, 1)] and len(b.chapters[0].blocks) == 2,
      "a text's title right under the chapter line", heads(b))
b = text("\n\n".join(f"Chapter {i}\n{P1}\n\n{P1}" for i in range(1, 5)))
check([c.title for c in b.chapters] == [f"Chapter {i}" for i in range(1, 5)] and words(b.chapters[0]) == [P1.replace("\n", " ")] * 2,
      "a text's first paragraph right under the chapter line", heads(b))
b = text("\n\n".join(f"CHAPTER {i} -- CONCERNING THE {w.upper()} ROAD, AND THOSE WHO CAME BY IT\nWITHOUT KNOWING WHERE IT WENT\n\n{P1}"
                       for i, w in enumerate(NAMES, 1)))
check([c.title for c in b.chapters] == [f"CHAPTER {i} -- CONCERNING THE {w.upper()} ROAD, AND THOSE WHO CAME BY IT WITHOUT KNOWING WHERE "
                                        "IT WENT" for i, w in enumerate(NAMES, 1)], "a text's headings of two lines", heads(b))
b = text("\n\n".join(f"CHAPTER {i}.\n\nCONCERNING THE {w.upper()} ROAD, AND THOSE WHO CAME BY IT\nWITHOUT KNOWING WHERE IT WENT\n\n\n{P1}"
                       for i, w in enumerate(NAMES, 1)))
check([(c.label, len(c.blocks)) for c in b.chapters] == [(f"CHAPTER {i}.", 1) for i in range(1, 5)] and
      b.chapters[0].title.endswith("WITHOUT KNOWING WHERE IT WENT"), "a text's titles of two lines under the number", heads(b))
b = text("\n\n".join(f"Chapter {i}. " + (f"Of the {w} Road" if i != 2 else "Of the Short Road, and of the Longer Way Round that was\nTaken "
                                          "by Nobody") + f"\n\n{P1}" for i, w in enumerate(NAMES + ("Last", "Very Last"), 1)))
check(len(b.chapters) == 6 and b.chapters[1].title.endswith("that was Taken by Nobody"), "one heading of two lines among others", heads(b))

LIST = [("The Old Sea-dog at the Inn", "THE OLD SEA-DOG AT THE INN"), ("Black Dog Appears", "BLACK DOG APPEARS"),
        ("The Black Spot", "THE BLACK SPOT"), ("The Sea-chest", "THE SEA-CHEST"), ("The Blind Man", "THE BLIND MAN")]
T5 = "\n\n".join([P1] * 5)
parts = "CONTENTS\n\nPART ONE\nThe Inn\n\n" + "\n".join(f"{i}.  {t} . . . . . {i * 9}" for i, (_a, t) in enumerate(LIST[:3], 1)) + \
    "\n\nPART TWO\nThe Road\n\n" + "\n".join(f"{i}.  {t} . . . . . {i * 9}" for i, (_a, t) in enumerate(LIST[3:], 4)) + "\n\n\n\n"
b = text("A Book\n\n" + parts + "PART ONE--The Inn\n\n\n" + "\n\n".join(f"{i}\n\n{a}\n\n{T5}" for i, (a, _t) in enumerate(LIST[:3], 1)) +
         "\n\nPART TWO--The Road\n\n\n" + "\n\n".join(f"{i}\n\n{a}\n\n{T5}" for i, (a, _t) in enumerate(LIST[3:], 4)))
check(heads(b) == [(0, "", "PART ONE--The Inn")] + [(1, str(i), a) for i, (a, _t) in enumerate(LIST[:3], 1)] +
      [(0, "", "PART TWO--The Road")] + [(1, str(i), a) for i, (a, _t) in enumerate(LIST[3:], 4)],
      "a contents list with parts, numbers and pages isn't the book's first chapters", heads(b))
who = ["Jonathan Harker's Journal", "Jonathan Harker's Journal", "Letters", "Dr. Seward's Diary", "Mina Harker's Journal"]
roman = ["I", "II", "III", "IV", "V"]
b = text("Contents\n\n" + "\n\n".join(f"CHAPTER {r}\n\n{w}      {i}" for i, (r, w) in enumerate(zip(roman, who), 1)) + "\n\n\n\n" +
         "\n\n".join(f"CHAPTER {r}\n\n{w.upper()}\n\n{T5}" for r, w in zip(roman, who)))
check([(c.label, c.title) for c in b.chapters] == [(f"CHAPTER {r}", w.upper()) for r, w in zip(roman, who)],
      "a contents list with every title under its number", heads(b))
b = text("Contents\n\n" + "\n".join([f"Letter {i}" for i in (1, 2, 3)] + [f"Chapter {i}" for i in (1, 2, 3)]) + "\n\n\n\n" +
         "\n\n".join(f"{k} {i}\n\nMy dear sister,\n\n{T5}" for k in ("Letter", "Chapter") for i in (1, 2, 3)))
check([c.title for c in b.chapters] == [f"{k} {i}" for k in ("Letter", "Chapter") for i in (1, 2, 3)], "letters before chapter 1", heads(b))
b = text("Stories\n\n" + "\n".join(f"  {r}. {a}" for r, (a, _t) in zip(roman, LIST)) + "\n\n\n\n" +
         "\n\n".join(f"{'ADVENTURE ' if i < 3 else ''}{r}. {t}\n\n" + (f"I.\n\n{T5}\n\nII.\n\n{T5}" if not i else T5)
                     for i, (r, (_a, t)) in enumerate(zip(roman, LIST))))
check([c.title for c in b.chapters] == [f"{'ADVENTURE ' if i < 3 else ''}{r}. {t}" for i, (r, (_a, t)) in enumerate(zip(roman, LIST))],
      "a list without the word Contents, and a story with numbered parts", heads(b))
vol = "\n\n".join(f"CHAPTER {r}\nOF THE {t}" for r, (_a, t) in zip(roman, LIST))
b = text("\n\n\n".join(f"VOLUME {v}\n\n{vol}\n\n\n\nVOLUME {v}\n\n" + "\n\n".join(f"CHAPTER {r}.\n\nOF THE {t}\n\n{T5}" for r, (_a, t) in zip(roman, LIST))
                         for v in ("I", "II")))
check([(c.level, c.label or c.title) for c in b.chapters] ==
      [x for v in ("I", "II") for x in [(0, f"VOLUME {v}")] + [(1, f"CHAPTER {r}.") for r in roman]], "a list before every volume", heads(b))
b = text("\n\n".join([T5, "I.", T5, "He signed it with one letter:", "M.", T5]))
check(len(b.chapters) == 1, "one letter on a line isn't a chapter's number", heads(b))
b = text("\n\n".join(f"[ {i} ]\n\n" + "\n\n".join([P1] * 60) for i in (1, 2, 3)))
check([c.title for c in b.chapters] == ["[ 1 ]", "[ 2 ]", "[ 3 ]"], "chapter numbers in brackets", heads(b))
b = text("\n\n".join(f"[ {i} ]\n\n{P1}" for i in range(1, 9)))
check(len(b.chapters) == 1, "page numbers in brackets aren't chapters", heads(b))

LONG = textwrap.fill(" ".join([P1] * 30), 90)
b = text("\n\n".join(f"Chapter {i}\n\n{LONG}\n\n{LONG}" for i in (1, 2)))
check([len(c.blocks) for c in b.chapters] == [2, 2], "long paragraphs with cut lines are still paragraphs", [len(c.blocks) for c in b.chapters])
play = ("CHORUS.\nTwo households, both alike in dignity,\nIn fair Verona, where we lay our scene,\nFrom ancient grudge break to new "
        "mutiny,\nWhere civil blood makes civil hands unclean.\n\nROMEO.\nGive me a torch, I am not for this ambling;\nBeing but heavy I "
        "will bear the light.\n\nSERVANT.\nWhen good manners shall lie all in one or two men\u2019s hands, and they\nunwash\u2019d too, "
        "\u2019tis a foul thing.")
b = text("ACT I\n\n" + play + "\n\n" + P1 + "\n\nACT II\n\n" + play + "\n\n" + P1)
check([x.text for x in b.chapters[0].blocks] == [
    "CHORUS.<br/>Two households, both alike in dignity,<br/>In fair Verona, where we lay our scene,<br/>From ancient grudge break to new "
    "mutiny,<br/>Where civil blood makes civil hands unclean.", "ROMEO.<br/>Give me a torch, I am not for this ambling;<br/>Being but heavy I "
    "will bear the light.", "SERVANT.<br/>When good manners shall lie all in one or two men\u2019s hands, and they unwash\u2019d too, "
    "\u2019tis a foul thing.", P1.replace("\n", " ")], "a play keeps its speakers and its verse", [x.text for x in b.chapters[0].blocks])
b = text("\n\n".join(f"Chapter {i}\n\nHe came home late.\nShe was still up.\nThey said nothing.\n\n{P1}" for i in (1, 2)))
check(b.chapters[0].blocks[0].text == "He came home late. She was still up. They said nothing.", "a sentence a line isn't a poem",
      b.chapters[0].blocks[0].text)
b = text("\n\n".join(f"Chapter {i}\n\n{P1}" for i in (1, 2)), preserve_breaks=True)
check(b.chapters[0].blocks[0].text == P1.replace("\n", "<br/>"), "keep line breaks keeps them", b.chapters[0].blocks[0].text)
gut = "*** START OF THE PROJECT GUTENBERG EBOOK X ***\n\n%s\n\n*** END OF THE PROJECT GUTENBERG EBOOK X ***\n"
inner = "He read _The Times_ and the\nsnake_case_name of _a very\nlong_ thing_ there.\n\n" + P1
b = text(gut % ("\n\n".join(f"Chapter {i}\n\n{inner}" for i in (1, 2))))
check(b.chapters[0].blocks[0].text == "He read <i>The Times</i> and the snake_case_name of <i>a very long</i> thing_ there.",
      "a Gutenberg text's _italics_", b.chapters[0].blocks[0].text)
b = text("\n\n".join(f"Chapter {i}\n\n{inner}" for i in (1, 2)))
check("_The Times_" in b.chapters[0].blocks[0].text, "somebody else's text keeps its underscores", b.chapters[0].blocks[0].text)
b = text("Project Gutenberg Etext of Romeo and Juliet by Shakespeare\n\nPlease read this.\n\n*END*THE SMALL PRINT! FOR PUBLIC DOMAIN ETEXTS"
         "*Ver.04.29.93*END*\n\nACT I.\n\n" + play + "\n\nACT II.\n\n" + play)
check((b.title, b.author) == ("Romeo and Juliet", "Shakespeare") and "read this" not in " ".join(str(words(c)) for c in b.chapters),
      "a Gutenberg text of the 1990s", (b.title, b.author))

p = epub("<h2>Chapter 2</h2><p>More words.</p>", container='<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>'
         '<rootfile full-path="PDF/book.pdf" media-type="application/pdf"/><rootfile full-path="O/c.opf" '
         'media-type="application/oebps-package+xml"/></rootfiles></container>')
b = load(p)[0]
check(len(b.chapters) == 2, "an e-book that has a PDF of the book in it too", heads(b))

b = load(put("""# One

> ### A note
>
> In this *chapter
> we* walk.
> - one point
>   that goes on
>
> > nested words
>
> ```
> def f(x):
>     return x < 1
> ```
> Roses are red,  
> Violets are blue

> ```
> not closed

Text after.

# Two

Text.
""", ".md"))[0]
check([(x.kind, x.text) for x in b.chapters[0].blocks] == [
    ("quote", "<b>A note</b>"), ("quote", "In this <i>chapter we</i> walk."), ("quote", "\u2022 one point that goes on"), ("quote", "nested words"),
    ("quote", "def f(x):<br/>&#160;&#160;&#160;&#160;return x &lt; 1"), ("quote", "Roses are red,<br/>Violets are blue"), ("quote", "not closed"),
    ("para", "Text after.")], "a heading, a list, code and line breaks in a Markdown quotation", [(x.kind, x.text) for x in b.chapters[0].blocks])

# ---- the headings of web pages and e-books ----------------------------------------------------------------------------------
PP = "<p>" + "Words that go on and on until the end of the road is seen. " * 8 + "</p>"


def page(body, title="The Long Road"):
    return load(put(f"<html><head><title>{title}</title></head><body>{body}</body></html>", ".html"))[0]


chapters3 = "".join(f"<h2>Chapter {i}</h2>{PP}{PP}" for i in (1, 2, 3))
b = page("<h2>By Jane Austen</h2>" + "<p>A line of the title page.</p>" * 5 + chapters3)
check(heads(b) == [(1, "", f"Chapter {i}") for i in (1, 2, 3)] and b.author == "Jane Austen", "the author's name as a heading", (heads(b), b.author))
b = page("<h1>The Long Road</h1><p>1912</p><h1>THE LONG ROAD</h1>" + chapters3)
check(heads(b) == [(1, "", f"Chapter {i}") for i in (1, 2, 3)], "the book's title twice in the biggest heading", heads(b))
b = page("<h1>The Long Road</h1><h2>By Ann Author</h2><h2>Contents</h2>" + "".join(f"<p>{i}. The {w}</p>" for i, w in enumerate(NAMES, 1)) +
         "<h1>THE LONG ROAD</h1>" + "".join(f"<h3>{i}. The {w}</h3>{PP}" for i, w in enumerate(NAMES, 1)))
check(heads(b) == [(1, "", f"{i}. The {w}") for i, w in enumerate(NAMES, 1)], "... with its author and contents list, over small chapter headings", heads(b))
b = page("<h1>The Long Road</h1>" + PP * 9 + "<h1>The River</h1>" + PP * 3 + "<h1>The Hill</h1>" + PP * 3)
check([c.title for c in b.chapters] == ["The Long Road", "The River", "The Hill"], "a story with the book's name stays", heads(b))
b = page("<h2>PART ONE</h2>" + chapters3 + "<h2>PART TWO: The River</h2>" + chapters3)
check(heads(b) == [x for t in ("PART ONE", "PART TWO: The River") for x in [(0, "", t)] + [(1, "", f"Chapter {i}") for i in (1, 2, 3)]],
      "parts in the same heading size as the chapters", heads(b))
b = page("<h1>PART ONE</h1>" + chapters3 + "<h2>PART TWO</h2>" + chapters3)
check([c.level for c in b.chapters] == [0, 1, 1, 1, 0, 1, 1, 1], "... and only the first in a bigger one", heads(b))
b = page("".join(f"<h2>Chapter {i}</h2><h5></h5><h3>The {w}</h3>{PP}{PP}" for i, w in enumerate(NAMES, 1)))
check(heads(b) == [(1, f"Chapter {i}", f"The {w}") for i, w in enumerate(NAMES, 1)] and [x.kind for x in b.chapters[0].blocks] == ["para", "para"],
      "a chapter's title in a smaller heading under its number", heads(b))
b = page("".join(f"<h2>Chapter {i}</h2><h3>Monday</h3>{PP}<h3>Tuesday</h3>{PP}" for i in (1, 2, 3)))
check(heads(b) == [(1, "", f"Chapter {i}") for i in (1, 2, 3)] and [x.kind for x in b.chapters[0].blocks] == ["head", "para"] * 2,
      "headings inside a chapter stay inside it", heads(b))

b = page("<h2>One</h2><p>First line <i>of it.<br><br>Second one</i> here.<br/>&nbsp;<br/>Third.</p><p>Roses are red,<br/>Violets are blue.<br/><br/>"
         "Sugar is sweet,<br/>And so on.</p><noscript>Switch on JavaScript</noscript><h2>Two</h2>" + PP)
check([x.text for x in b.chapters[0].blocks] == ["First line <i>of it.</i>", "<i>Second one</i> here.", "Third.",
                                                "Roses are red,<br/>Violets are blue.<br/><br/>Sugar is sweet,<br/>And so on."],
      "paragraphs made with empty lines in one paragraph; a poem stays one", [x.text for x in b.chapters[0].blocks])
def stanza(*lines):
    return "<p>" + "<br/>".join(f'<span{" class=" + chr(34) + "i1" + chr(34) if x.startswith(">") else ""}>{x.strip(">")}</span>' for x in lines) + "</p>"


b = page("<h2>One</h2>" + PP + stanza("Roses are red,", ">Violets are <i>blue</i>,", "And so on.") + stanza("One line alone.") + stanza("Two", "lines") + PP +
         '<section epub:type="z3998:song"><p>La la la<br/>la la</p></section><p>Dear Ann,<br/>come home.</p><h2>Two</h2>' + PP)
check([(x.kind, x.lines or x.text[:9]) for x in b.chapters[0].blocks] == [
    ("para", "Words tha"), ("verse", ["Roses are red,", "&#160;&#160;&#160;Violets are <i>blue</i>,", "And so on.", "", "One line alone.", "", "Two", "lines"]),
    ("para", "Words tha"), ("verse", ["La la la", "la la"]), ("para", "Dear Ann,")], "stanzas are a poem, a letter isn't",
      [(x.kind, x.lines or x.text[:9]) for x in b.chapters[0].blocks])
sections = "".join(f"<h1>{t}</h1>%s" + "".join(f"<h2>{t} {x}</h2>{PP}" for x in ("one", "two", "three")) for t in ("Folding", "Sewing", "Gluing"))
b = page(sections % (PP, PP, PP))
check([(c.level, c.title) for c in b.chapters] == [(1, "Folding"), (1, "Sewing"), (1, "Gluing")], "chapters with sections aren't parts", heads(b))
b = page(sections % ("", "", ""))
check([c.level for c in b.chapters] == [0, 1, 1, 1] * 3, "... big headings without a text of their own are", heads(b))

# ---- what stands over a chapter's title ------------------------------------------------------------------------------------
DOT = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="


def files(bodies, lang="en", toc=(), nav=False):
    """An e-book with every one of these as a file of its own. toc: its list of contents, (title, place, level)."""
    p = tempfile.mktemp(suffix=".epub", dir=HOME)
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("META-INF/container.xml", '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile '
                   'full-path="c.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        ids = range(len(bodies))
        z.writestr("c.opf", '<package xmlns="http://www.idpf.org/2007/opf"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
                   f'<dc:title>The Long Road</dc:title><dc:language>{lang}</dc:language></metadata><manifest>' + (
                       '<item id="t" href="t.xhtml" media-type="application/xhtml+xml" properties="nav"/>' if nav else
                       '<item id="t" href="t.ncx" media-type="application/x-dtbncx+xml"/>' if toc else "") + "".join(
                       f'<item id="a{i}" href="a{i}.xhtml" media-type="application/xhtml+xml"/>' for i in ids) + "</manifest><spine>" +
                   "".join(f'<itemref idref="a{i}"/>' for i in ids) + "</spine></package>")
        open_, close = (("<li><a href='{1}'>{0}</a><ol>", "</ol></li>") if nav else
                        ("<navPoint><navLabel><text>{0}</text></navLabel><content src='{1}'/>", "</navPoint>"))
        rows, deep = "", 0
        for t, where, level in list(toc) + [("", "", 1)]:
            rows += close * (deep - level + 1)
            if t:
                rows += open_.format(t, where)
            deep = level
        if nav:
            z.writestr("t.xhtml", f"<html><body><nav epub:type='toc'><ol>{rows}</ol></nav></body></html>")
        elif toc:
            z.writestr("t.ncx", f'<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/"><navMap>{rows}</navMap></ncx>')
        for i, t in enumerate(bodies):
            z.writestr(f"a{i}.xhtml", '<html xmlns="http://www.w3.org/1999/xhtml"><head><title>x</title></head><body>' + t + "</body></html>")
    return p


for lab, lang in (("Chapter {}", "en"), ("{}", "en"), ("Cap\u00edtulo {}", "es")):
    b = load(files([f'<p class="number">{lab.format(i)}</p><h2>The {w} Road</h2>{PP}{PP}' for i, w in enumerate(NAMES, 1)], lang))[0]
    check(heads(b) == [(1, lab.format(i), f"The {w} Road") for i, w in enumerate(NAMES, 1)] and {len(c.blocks) for c in b.chapters} == {2},
          f"\u201c{lab.format(2)}\u201d as a line over the title isn't the end of the chapter before", heads(b))
b = load(files([f'<img src="{DOT}"/><p>{i}</p><h2>The {w} Road</h2>{PP}{PP}' for i, w in enumerate(NAMES, 1)]), include_images=True)[0]
check(heads(b) == [(1, str(i), f"The {w} Road") for i, w in enumerate(NAMES, 1)] and
      [[x.kind for x in c.blocks] for c in b.chapters] == [["image", "para", "para"]] * 4, "... nor is the picture over it",
      [(c.label, [x.kind for x in c.blocks]) for c in b.chapters])
b = load(files([f"<p>Ann</p><h2>The {w} Road</h2>{PP}{PP}" for w in NAMES]))[0]
check([bf_core.plain(c.blocks[0].text) for c in b.chapters] == ["Ann"] * 4, "... nor the name of the one who tells it", heads(b))
b = load(files([f"<h2>The {w} Road</h2>{PP}{PP}" for w in NAMES] + [f"<p>He went.</p><h2>The End</h2>{PP}"]))[0]
check(bf_core.plain(b.chapters[3].blocks[-1].text) == "He went.", "a last line in the next file stays the last line", len(b.chapters))
b = page("".join(f"<p>Chapter {i}</p><h2>The {w} Road</h2>{PP}{PP}" for i, w in enumerate(NAMES, 1)))
check(heads(b) == [(1, f"Chapter {i}", f"The {w} Road") for i, w in enumerate(NAMES, 1)], "the same in one web page", heads(b))

# ---- e-books without headings: their list of contents --------------------------------------------------------------------------
for nav in (False, True):
    toc = [("Cover", "a0.xhtml", 1), ("Copyright", "a1.xhtml", 1)] + [(f"The {w} Road", f"a{i}.xhtml", 1) for i, w in enumerate(NAMES, 2)]
    b = load(files(["<p>The Long Road</p>", "<p>All rights reserved.</p>"] + [f'<p class="c7"><b>THE {w.upper()} ROAD</b></p>{PP}{PP}' for w in NAMES],
                   toc=toc, nav=nav))[0]
    check(heads(b) == [(1, "", f"The {w} Road") for w in NAMES] and {len(c.blocks) for c in b.chapters} == {2},
          "an e-book without headings: its list of contents says where the chapters are" + (" (EPUB 3)" if nav else ""), heads(b))
b = load(files(["".join(f'<div><p class="n"><a id="c{i}"></a>Chapter {i}</p><p class="t">The {w} Road</p></div>{PP}{PP}' for i, w in enumerate(NAMES, 1))],
               toc=[(f"Chapter {i}: The {w} Road", f"a0.xhtml#c{i}", 1) for i, w in enumerate(NAMES, 1)]))[0]
check(heads(b) == [(1, f"Chapter {i}", f"The {w} Road") for i, w in enumerate(NAMES, 1)] and {len(c.blocks) for c in b.chapters} == {2},
      "... with all its chapters in one file, each number and title on lines of their own", heads(b))
toc, bodies = [], []
for p_, part in enumerate(("The Inn", "The Sea")):
    toc.append((f"Part {p_ + 1}: {part}", f"a{len(bodies)}.xhtml", 1))
    bodies.append(f"<p>Part {p_ + 1}</p><p>{part}</p>")
    for w in NAMES:
        toc.append((f"{part}, {w}", f"a{len(bodies)}.xhtml", 2))
        bodies.append(PP + PP)
b = load(files(bodies, toc=toc))[0]
check([c.level for c in b.chapters] == [0, 1, 1, 1, 1] * 2 and b.chapters[1].title == "The Inn, Long", "... with parts", heads(b))
b = load(files([f'<p>ACT {r}</p><h2>SCENE {i}. A street.</h2>{PP}' for i, r in enumerate(roman, 1)],
               toc=[(f"ACT {r}: SCENE {i}. A street.", f"a{i - 1}.xhtml", 1) for i, r in enumerate(roman, 1)]))[0]
check(heads(b) == [(1, f"ACT {r}", f"SCENE {i}. A street.") for i, r in enumerate(roman, 1)], "a list of contents with number and title together", heads(b))
b = load(files([f"<h2>The {w} Road</h2>{PP}{PP}" for w in NAMES], toc=[(f"{w} I", f"a{i}.xhtml", 1) for i, w in enumerate(NAMES)]))[0]
check(heads(b) == [(1, "", f"The {w} Road") for w in NAMES], "an e-book with headings keeps them", heads(b))
b = page("".join(f"<h2>CHAPTER {r}<br/>THE {w.upper()} ROAD</h2>{PP}" for r, w in zip(roman, NAMES)))
check(heads(b) == [(1, f"CHAPTER {r}", f"THE {w.upper()} ROAD") for r, w in zip(roman, NAMES)], "a heading of two lines: number and title", heads(b))
b = page("".join(f"<h2><i>I</i> am {w}</h2>{PP}" for w in NAMES))
check(heads(b) == [(1, "", f"I am {w}") for w in NAMES], "... but \u201cI am ...\u201d isn't chapter one", heads(b))

# ---- Word again ---------------------------------------------------------------------------------------------------------------
d = docx.Document()
p = d.add_paragraph()
for t, look in (("Really", "i"), (" ", "i"), ("cool", "i"), (" and plain ", ""), ("bold", "b"), (" ", "b"), ("too", ""), ("", "i"), (".", "")):
    r = p.add_run(t)
    r.italic, r.bold = look == "i" or None, look == "b" or None
for i in range(2):
    q = d.add_paragraph(f"Goal {i}: everybody finds the road")
    q._p.get_or_add_pPr().append(parse_xml(f'<w:outlineLvl {nsdecls("w")} w:val="2"/>'))
q = d.add_paragraph("The end of the road")
q.alignment, q.paragraph_format.space_before = 2, Pt(12)
f = tempfile.mktemp(suffix=".docx", dir=HOME)
d.save(f)
b = load(f)[0]
check(b.chapters[0].blocks[0].text == "<i>Really</i> <i>cool</i> and plain <b>bold</b> too.", "a space with a format of its own stays",
      b.chapters[0].blocks[0].text)
check(len(b.chapters) == 1 and len(b.chapters[0].blocks) == 4, "a deep outline level alone doesn't make chapters", heads(b))
strict = tempfile.mktemp(suffix=".docx", dir=HOME)
with zipfile.ZipFile(f) as z, zipfile.ZipFile(strict, "w") as w:
    for n in z.namelist():
        t = z.read(n)
        if n.endswith((".xml", ".rels")):
            for a, c in bf_core._STRICT_NS:
                t = t.replace(c.encode(), a.encode())
            t = t.replace(b'<w:jc w:val="right"/>', b'<w:jc w:val="end"/>')
        w.writestr(n, t)
b2 = load(strict, keep_format=True)[0]
check([x.text for x in b2.chapters[0].blocks] == [x.text for x in load(f, keep_format=True)[0].chapters[0].blocks] and
      b2.chapters[0].blocks[-1].align == "right", "a Word file saved as Strict Open XML", [x.text for x in b2.chapters[0].blocks])

# ---- a PDF of two columns ---------------------------------------------------------------------------------------------------
def columns(numbers=12):
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import BaseDocTemplate, Frame, NextPageTemplate, PageBreak, PageTemplate, Paragraph
    p = tempfile.mktemp(suffix=".pdf", dir=HOME)
    body = ParagraphStyle("b", fontName="Times-Roman", fontSize=10, leading=12, firstLineIndent=12, alignment=4)
    big = ParagraphStyle("h", fontName="Times-Bold", fontSize=20, leading=24, alignment=1)
    story, texts = [], []
    for c in (1, 2):
        story += [Paragraph(f"Chapter {c}", big), NextPageTemplate("b")]
        for i in range(30):
            t = f"Paragraph {c}.{i} begins here. " + " ".join(FULL) * (1 + i % 3) + f" That was {c}.{i}."
            story.append(Paragraph(t, body))
            texts.append(t)
        story += [NextPageTemplate("a"), PageBreak()]
    d = BaseDocTemplate(p, pagesize=(612, 792))

    def number(c, _d):
        c.setFont("Helvetica", numbers)
        c.drawCentredString(306, 30, str(c.getPageNumber()))
    d.addPageTemplates([PageTemplate("a", [Frame(54, 700, 504, 40, 0, 0, 0, 0), Frame(54, 54, 240, 630, 0, 0, 0, 0), Frame(318, 54, 240, 630, 0, 0, 0, 0)],
                                     onPage=number),
                        PageTemplate("b", [Frame(54, 54, 240, 684, 0, 0, 0, 0), Frame(318, 54, 240, 684, 0, 0, 0, 0)], onPage=number)])
    d.build(story)
    return p, texts


p, texts = columns()
b, said = load(p, pdf_mode=bf_core.PDF_MODES[1])
got = [bf_core.plain(x.text) for c in b.chapters for x in c.blocks]
check([c.title for c in b.chapters] == ["Chapter 1", "Chapter 2"] and got == [" ".join(t.split()) for t in texts],
      "a PDF of two columns: its paragraphs go on from column to column, and its page numbers aren't text",
      (len(got), len(texts), [(a[-50:], w[-50:]) for a, w in zip(got, texts) if a != w][:2]))
check(any(f"read {len(PdfReader(p).pages)} pages" in x for x in said), "... and its pages are counted as they are", said)

# ---- how programs write their PDFs ------------------------------------------------------------------------------------------
def drawn(turn=0, scaled=False, corner=0, slug=False):
    """The book of `one`, `two` and `three` above, as other programs write it: in letters of size 1 made bigger, on turned pages, on
    pages whose corner isn't 0, 0, or with the printer's marks around them."""
    from reportlab.pdfgen import canvas
    p = tempfile.mktemp(suffix=".pdf", dir=HOME)
    W, H = 432, 648
    page = (H, W) if turn in (90, 270) else (W, H)
    c = canvas.Canvas(p, pagesize=page)
    for no, rows in enumerate([one, two, three], 1):
        c.setPageSize(page)
        c.saveState()
        c.transform(*{0: (1, 0, 0, 1, 0, 0), 90: (0, 1, -1, 0, H, 0), 180: (-1, 0, 0, -1, W, H), 270: (0, -1, 1, 0, 0, W)}[turn])
        c.translate(corner, corner)

        def put_text(font, size, x, y, t, mid=False):
            if mid:
                x -= c.stringWidth(t, font, size) / 2
            o = c.beginText()
            o.setFont(font, 1 if scaled else size)
            o.setTextTransform(*((size, 0, 0, size) if scaled else (1, 0, 0, 1)), x, y)
            o.textOut(t)
            c.drawText(o)
        y = 590
        for kind, x, t in rows:
            big = kind == "head"
            put_text("Times-Bold" if big else "Times-Roman", 16 if big else 11, 216 if big or kind == "label" else x, y, t, big or kind == "label")
            y -= 26 if big else 14
        if slug:
            put_text("Helvetica", 6, 60, 646 - 8, f"the-road.indb   {no}   03/04/2019   10:2{no}")
        c.restoreState()
        c.showPage()
    c.save()
    if corner or slug or turn:
        from pypdf import PdfWriter
        from pypdf.generic import RectangleObject
        w = PdfWriter(clone_from=p)
        for g in w.pages:
            if turn:
                g.rotate(turn)
            elif corner:
                g.mediabox = g.cropbox = RectangleObject((corner, corner, corner + W, corner + H))
            else:
                g.trimbox = RectangleObject((20, 20, W - 20, H - 20))
        w.write(p)
    return p


def shape(b):
    return [(c.label, c.title, [(x.kind, bf_core.plain(x.text)) for x in c.blocks]) for c in b.chapters]


plainly = shape(load(drawn(), pdf_mode=bf_core.PDF_MODES[1])[0])
check(len(plainly) == 3 and plainly[0][:2] == ("Chapter 1", "The Road"), "a PDF drawn plainly", plainly[:1])
for what, k in (("letters of size 1 made bigger", dict(scaled=True)), ("pages turned by 90", dict(turn=90)), ("... by 180", dict(turn=180)),
                ("... by 270", dict(turn=270)), ("pages whose corner isn't 0, 0", dict(corner=300)),
                ("the printer's file name beside the page", dict(slug=True))):
    got = shape(load(drawn(**k), pdf_mode=bf_core.PDF_MODES[1])[0])
    check(got == plainly, "the same book with " + what, [(a[:2], b[:2], [y for y in b[2] if y not in a[2]][:2]) for a, b in zip(plainly, got) if a != b][:2]
          or len(got))

# ---------------------------------------------------------------- short works downloaded from AO3 (their text was taken for the title page)
def ao3_work(body, name="The Sale", after=True):
    tags = "".join(f"<dt>{a}:</dt><dd><a>{b}</a></dd>" for a, b in (("Rating", "General Audiences"), ("Category", "Gen"), ("Fandom", "Some Books"),
                   ("Relationship", "A/B"), ("Characters", "A, B"), ("Language", "English"), ("Stats", "Published: 2020-01-01 Words: 100 Chapters: 1/1")))
    return ("<!DOCTYPE html><html><head><title>" + name + " - someone_9 - Some Books</title></head><body><div id='preface'><h2 class='toc-heading'>Preface</h2>"
            f"<p class='message'><b>{name}</b><br/>Posted originally on the <a>Archive of Our Own</a> at <a>http://archiveofourown.org/works/1</a>.</p>"
            f"<div class='meta'><dl class='tags'>{tags}</dl><h1>{name}</h1><div class='byline'>by <a rel='author'>someone_9</a></div><p>Summary</p>"
            "<blockquote class='userstuff'><p>They meet.</p></blockquote></div></div><div id='chapters' class='userstuff'>" + body + "</div>" +
            ("<div id='afterword'><h2 class='toc-heading'>Afterword</h2><div class='meta'><div id='endnotes'><p>End Notes</p><blockquote class='userstuff'>"
             "<p>Thank you!</p></blockquote></div></div><p class='message'>Please <a>drop by the Archive and comment</a> to let the creator know.</p></div>"
             if after else "") + "</body></html>")


for what, body, after in (("with its title over it", "<h2 class='toc-heading'>The Sale</h2><p>Hundred words of a drabble.</p><p>\u201cYes,\u201d she said.</p>", True),
                          ("without a heading", "<p>Hundred words of a drabble.</p><p>\u201cYes,\u201d she said.</p>", True),
                          ("without a heading or an end", "<p>Hundred words of a drabble.</p><p>\u201cYes,\u201d she said.</p>", False)):
    b = load(put(ao3_work(body, after=after).encode(), ".html"))[0]
    got = [(c.title, [x.text for x in c.blocks if x.kind == "para"]) for c in b.chapters]
    check(got == [("The Sale", ["Hundred words of a drabble.", "\u201cYes,\u201d she said."])] and len(b.fic_meta) >= 6 and b.author == "someone_9",
          f"a short AO3 work {what} keeps its text", (got, len(b.fic_meta), b.author))
b = load(put(ao3_work("".join(f"<h2 class='heading'>Chapter {n}: {t}</h2><p>Text {n}.</p>" for n, t in ((1, "The Sale"), (2, "After")))).encode(), ".html"))[0]
check([(c.title, len(c.blocks)) for c in b.chapters] == [("Chapter 1: The Sale", 1), ("Chapter 2: After", 2)], "and one with chapters has only these",
      [(c.title, len(c.blocks)) for c in b.chapters])

# ---------------------------------------------------------------- web pages whose <head> isn't closed, or with text after </body>
P2 = "<p>" + "Words of the text go on here. " * 30 + "</p>"
for what, html in (("no </head>", "<html><head><title>T</title><h1>One</h1>" + P2 + "<h1>Two</h1>" + P2),
                   ("text after </body>", "<html><head><title>T</title></head><body><h1>One</h1>" + P2 + "</body><h1>Two</h1>" + P2 + "</html>"),
                   ("two pages in one file", "<html><head><title>T</title></head><body><h1>One</h1>" + P2 + "</body></html>\n<!DOCTYPE html><html><head><title>U</title>"
                                             "</head><body><h1>Two</h1>" + P2 + "</body></html>")):
    b = load(put(html, ".html"))[0]
    check([(c.title, len(c.blocks)) for c in b.chapters] == [("One", 1), ("Two", 1)], f"a web page with {what} is read whole",
          [(c.title, len(c.blocks)) for c in b.chapters])
b = load(put("<html><head><title>The Change</title></head><body><h1>The Change</h1><h2>Translated by A. Man</h2>" + P2 + P2 + "<h2>II</h2>" + P2 + "<h2>III</h2>" + P2 +
             "</body></html>", ".html"))[0]
check([c.title for c in b.chapters] == ["I", "II", "III"], "the first chapter isn't called \u201cTranslated by\u201d", [c.title for c in b.chapters])
b = load(put("<html><head><title>Tales</title></head><body><h2>By the River</h2>" + P2 + "<h2>At Home</h2>" + P2 + "</body></html>", ".html"))[0]
check([c.title for c in b.chapters] == ["By the River", "At Home"], "a first chapter called \u201cBy the River\u201d stays", [c.title for c in b.chapters])

# ---------------------------------------------------------------- PDFs printed from a browser: space between paragraphs, no first-line indent
def printed(pages, head=()):
    """Pages of lines (x, size, text, space above in lines); x None = centred. head: lines at the top of every page."""
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.pdfgen import canvas
    p = tempfile.mktemp(suffix=".pdf", dir=HOME)
    c = canvas.Canvas(p, pagesize=(432, 648))
    c.setAuthor("")
    for page in pages:
        for k, h in enumerate(head):
            c.setFont("Times-Roman", 8)
            c.drawString(54, 628 - 10 * k, h)
        y = 580
        for x, size, line, above in page:
            y -= 14 * (1 + above)
            c.setFont("Times-Bold" if size > 12 else "Times-Roman", size)
            c.drawString(216 - stringWidth(line, "Times-Roman", size) / 2 if x is None else x, y, line)
        c.showPage()
    c.save()
    return p


def full(start="", end="."):
    """A line of text that fills the page's width."""
    from reportlab.pdfbase.pdfmetrics import stringWidth
    rnd, line = random.Random(start + end), start
    while stringWidth(line + end, "Times-Roman", 11) < 312:
        line += (" " if line else "") + rnd.choice("some more words are said here and there by people who know it well".split())
    return line + end


def para(k, lines, end="."):
    return [(54, 11, full(f"Paragraph {k} starts", "" if lines > 1 else end), 1)] + [
        (54, 11, full("and", "" if n < lines - 2 else end), 0) for n in range(lines - 1)]


def shape_of(p, **kw):
    """(the book, its paragraphs without the last chapter's)"""
    b = load(p, pdf_mode=bf_core.PDF_MODES[1], **kw)[0]
    return b, [(x.kind, bf_core.plain(x.text or " / ".join(x.lines))) for c in b.chapters[:-1] for x in c.blocks]


last_one = [[(54, 16, "Chapter 2", 0)] + para(90, 6)]
start = [(54, 16, "Chapter 1", 0)]
b, got = shape_of(printed([start + sum((para(k, 1 + (k % 5 == 0)) for k in range(12)), []), sum((para(k, 1 + (k % 4 == 0)) for k in range(12, 24)), [])] + last_one))
check(len(got) >= 23 and all(t.startswith("Paragraph") for _k, t in got), "a page of short paragraphs keeps them apart, also with full lines", len(got))
talk = [(54, 11, full("\u201cI say", ".\u201d"), 1), (54, 11, full("\u201cAnd I say", ".\u201d"), 1)]
b, got = shape_of(printed([start + para(1, 5) + para(2, 6) + talk[:1], talk[1:] + para(3, 6) + para(4, 4)] + last_one))
check(len(got) == 6, "someone else speaking at the top of a page starts a paragraph", [t[:20] for _k, t in got])
poem = [(110, 9, x, a) for x, a in (("The arts and sciences,", 1), ("And a thousand things,", 0), ("The wind that blows", 0), ("Is all that anybody knows.", 0))]
b, got = shape_of(printed([start + para(1, 6) + para(2, 6) + para(3, 6) + para(4, 6) + poem + para(5, 3), para(6, 6) + para(7, 3)] + last_one))
check([k for k, _t in got] == ["para"] * 4 + ["verse"] + ["para"] * 2 and got[4][1].count(" / ") == 3,
      "a poem in small letters low on a page stays a poem in its place (not a footnote)", [(k, t[:24]) for k, t in got])
b, got = shape_of(printed([start + para(1, 6) + para(2, 6), para(3, 6), para(4, 6), para(5, 4)] + last_one, head=("12/28/26 The Long Title of This Book, and Another", "Book, by Somebody")))
check(got and "Somebody" not in str(got), "a running head of two lines is left out", [t[-40:] for _k, t in got])
long_head = [(54, 16, "Chapter 2: Of the Way to Govern Cities or", 2)]
b, got = shape_of(printed([start + para(1, 6) + para(2, 6) + long_head, [(54, 16, "Lands That Lived Under Their Own Laws", 0)] + para(3, 6) + para(4, 6)]))
check([c.title for c in b.chapters] == ["Chapter 1", "Chapter 2: Of the Way to Govern Cities or Lands That Lived Under Their Own Laws"],
      "a chapter's title that goes on at the top of the next page is one title", [c.title for c in b.chapters])
labels = []
for a, v in (("Rating:", "Explicit"), ("Category:", "Gen"), ("Fandom:", "Some Books"), ("Characters:", "Ann, Bob"), ("Language:", "English"), ("Stats:", "Words: 1,000")):
    labels += [(54, 11, a, 0 if labels else 1), (84, 11, v, 0)]

b, got = shape_of(printed([[(54, 16, "Preface", 0), (None, 11, "The Sale", 1), (None, 11, "Posted originally on the Archive of Our Own at http://a/works/1.", 0)] + labels +
                           [(None, 16, "The Sale", 1), (None, 11, "by someone_9", 0), (54, 11, "Summary", 1), (84, 11, "They meet.", 1)],
                           [(54, 16, "Chapter 1: One", 0)] + para(1, 6) + para(2, 6), [(54, 16, "Chapter 2: Two", 0)] + para(3, 6) + para(4, 6)]))
check((b.title, b.author) == ("The Sale", "someone_9") and len(b.fic_meta) == 6 and "Rating: Explicit" in bf_core.plain(b.fic_meta[0]) and len(b.fic_summary) == 1 and
      [c.title for c in b.chapters] == ["Chapter 1: One", "Chapter 2: Two"], "the PDF of an AO3 work: its title page is known",
      (b.title, b.author, b.fic_meta, len(b.fic_summary), [c.title for c in b.chapters]))

# ---------------------------------------------------------------- Markdown and texts made by other programs (pandoc)
LONG = "Words of the text go on here and there, and nobody minds it at all.\n" * 4
b = load(put("```\nThe Project Gutenberg EBook of The Sale, by A. Man\n\nTitle: The Sale\n\nAuthor: A. Man\n\n*** START OF THIS PROJECT GUTENBERG EBOOK THE SALE ***\n\n"
             "Produced by somebody\n```\n\n## One\n\n" + LONG + "\n## Two\n\n" + LONG, ".md"))[0]
check([(c.title, [x.kind for x in c.blocks]) for c in b.chapters] == [("One", ["para"]), ("Two", ["para"])], "a Gutenberg header in a code block doesn't make the book code",
      [(c.title, [x.kind for x in c.blocks]) for c in b.chapters])
b = load(put("# One\n\n<h3 align=\"center\">A <em>raw</em> head</h3>\n\n<ul>\n<li>first</li>\n<li>second</li>\n</ul>\n\n<blockquote>said</blockquote>\n\n<hr>\n\n"
             "<table><tr><td>a</td><td>b</td></tr></table>\n\nIn <img\nsrc=\"x.png\" alt=\"a map\" /> it, [](http://y) and <q>so</q> x < y.\n\n# Two\n\nEnd.\n", ".md"))[0]
got = [(x.kind, bf_core.plain(x.text)) for x in b.chapters[0].blocks]
check([k for k, _t in got] == ["head", "item", "item", "quote", "scene", "para", "para"] and got[0][1] == "A raw head" and
      got[6][1] == "In a map it, and \u201cso\u201d x < y." and "<" not in "".join(t for _k, t in got[:6]), "HTML in a Markdown file isn't printed as tags", got)
titles = ["The Cyclone", "The Council", "The Road", "The Rescue", "The Lion", "The Journey"]
one_gap = "The Book\n\nContents\n\n" + "\n".join(f"      {i}.  {x}" for i, x in enumerate(titles, 1)) + "\n\n" + LONG + "\n" + "".join(
    f"{i}. {x}\n\n{LONG}\n{LONG}\n" for i, x in enumerate(titles, 1))
b = load(put(one_gap, ".txt"))[0]
check([(c.title or c.label).lower().endswith(x.lower()) for c, x in zip(b.chapters[-6:], titles)] == [True] * 6, "a list of contents with one empty line under it",
      [(c.label, c.title, len(c.blocks)) for c in b.chapters])

# ---------------------------------------------------------------- the title page of a converted Gutenberg book
def converted(d):
    d.core_properties.title = "  The Project Gutenberg eBook of The Sale, by Ann B. Man  "
    d.add_heading("THE SALE", 1)
    d.add_heading("By Ann B. Man [Ann Betty Man]", 1)
    for x in ("CONTENTS", "Chapter 1 THE ROAD", "Chapter 2 THE RIVER", "Chapter 3 HOME"):
        d.add_paragraph(x)
    for x in ("Chapter 1 THE ROAD", "Chapter 2 THE RIVER", "Chapter 3 HOME"):
        d.add_heading(x, 1)
        d.add_paragraph("Words of the text go on here and there. " * 9)


b = word(converted)
b = b[0] if isinstance(b, tuple) else b
check((b.title, b.author) == ("The Sale", "Ann B. Man") and [c.title for c in b.chapters] == ["Chapter 1 THE ROAD", "Chapter 2 THE RIVER", "Chapter 3 HOME"],
      "\u201cBy ...\u201d with the list of contents under it isn't the first chapter", (b.title, b.author, [c.title for c in b.chapters]))

# ---------------------------------------------------------------- a small heading over every title
hebrew = ["\u05e8\u05d0\u05e9\u05d5\u05df", "\u05e9\u05e0\u05d9", "\u05e9\u05dc\u05d9\u05e9\u05d9", "\u05e8\u05d1\u05d9\u05e2\u05d9"]
for toc in ((), [(f"The {w} Road", f"a{i}.xhtml", 1) for i, w in enumerate(NAMES)]):
    b = load(files([f"<h5>\u05e4\u05e8\u05e7 {h}</h5><h3>The {w} Road</h3>{PP}{PP}" for h, w in zip(hebrew, NAMES)], "he", toc))[0]
    check(heads(b) == [(1, f"\u05e4\u05e8\u05e7 {h}", f"The {w} Road") for h, w in zip(hebrew, NAMES)] and {len(c.blocks) for c in b.chapters} == {2},
          "a small heading over every chapter's title is its number line, in any language", heads(b))
b = load(files([f"<h5>The Long Road</h5><h3>The {w} River</h3>{PP}{PP}" for w in NAMES]))[0]
check([c.title for c in b.chapters] == [f"The {w} River" for w in NAMES] and {len(c.blocks) for c in b.chapters} == {2}, "the book's title over every chapter isn't its text",
      [(c.title, len(c.blocks)) for c in b.chapters])
b = load(files([f"<h3>The {w} Road</h3>{PP}<h5>{x}</h5>{PP}" for w, x in zip(NAMES, ("One", "Two", "Three", "Four"))]))[0]
check([(c.title, [x.kind for x in c.blocks]) for c in b.chapters] == [(f"The {w} Road", ["para", "head", "para"]) for w in NAMES], "smaller headings with text of their own stay",
      [(c.title, [x.kind for x in c.blocks]) for c in b.chapters])

# ---------------------------------------------------------------- pictures as Word shows them
def two_colours(d):
    from PIL import Image
    im, g = Image.new("RGB", (400, 200), (255, 0, 0)), io.BytesIO()
    im.paste((0, 0, 255), (200, 0, 400, 200))
    im.save(g, "PNG")
    d.add_heading("One", 1)
    for how in ("", "l", "rot", "both", "box"):
        g.seek(0)
        d.add_paragraph("A picture:")
        d.add_picture(g)
        blip = next(d.paragraphs[-1]._p.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}blip"))
        fill = blip.getparent()
        if how in ("l", "both"):
            cut = blip.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}srcRect", {"l": "50000"})
            blip.addnext(cut)
        if how in ("rot", "both"):
            next(fill.getparent().iter("{http://schemas.openxmlformats.org/drawingml/2006/main}xfrm")).set("rot", "5400000")
        if how == "box":                  # (in a text box, with the copy for older programs that Word writes)
            from copy import deepcopy
            from lxml import etree
            run = d.paragraphs[-1].runs[0]._r
            W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            box = etree.fromstring(f'<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" xmlns:w="{W}">'
                                   '<mc:Choice Requires="wps"><w:txbxContent><w:p/></w:txbxContent></mc:Choice>'
                                   '<mc:Fallback><w:txbxContent><w:p/></w:txbxContent></mc:Fallback></mc:AlternateContent>')
            for q in box.iter(f"{{{W}}}p"):
                q.append(deepcopy(run))
            for child in list(run):
                run.remove(child)
            run.append(box)
    d.add_paragraph("End.")


b = word(two_colours, include_images=True)
b = b[0] if isinstance(b, tuple) else b
from PIL import Image  # noqa: E402
seen = []
for x in b.chapters[0].blocks:
    if x.image:
        im = Image.open(io.BytesIO(x.image)).convert("RGB")
        seen.append((im.size, im.getpixel((5, 5))[0] > 200, im.getpixel((im.width - 5, im.height - 5))[2] > 200))
check(seen == [((400, 200), True, True), ((200, 200), False, True), ((200, 400), True, True), ((200, 200), False, True), ((400, 200), True, True)],
      "pictures cut or turned in Word print as Word shows them, and one in a text box prints once", seen)

# ---------------------------------------------------------------- pictures of saved web pages
pics_dir = tempfile.mkdtemp(dir=HOME)
for n in "abcd":
    Image.new("RGB", (40, 30), (200, 0, 0)).save(os.path.join(pics_dir, n + ".png"))
with open(os.path.join(pics_dir, "x.html"), "w", encoding="utf-8") as f:
    f.write("<html><body><h1>One</h1><p>A</p><img src='data:image/gif;base64,R0lGODlhAQABAAAAACw=' data-src='a.png'/><p>B</p><img srcset='b.png 2x, no.png 1x'/>"
            "<p>C</p><object data='c.png' type='image/png'>words</object><p>D</p><img src='d.png' data-src='no.png'/></body></html>")
said = []
b = bf_core.load_book(dict(bf_core.DEFAULTS, source_path=os.path.join(pics_dir, "x.html"), include_images=True), "", said.append)
check([x.image_name for x in b.chapters[0].blocks if x.image] == ["a.png", "b.png", "c.png", "d.png"], "pictures a website loads later, and pictures as objects",
      ([x.image_name for x in b.chapters[0].blocks if x.image], said))

# ---------------------------------------------------------------- texts saved or copied from Word: every paragraph is one long line
W1 = "This is a paragraph from a letter that goes on for a while, with several sentences in it, as people write. " * 3
b = load(paste="\n".join([W1, W1, "\u201cYes,\u201d she said.", W1]))[0]
check([bf_core.plain(x.text)[:9] for c in b.chapters for x in c.blocks] == ["This is a", "This is a", "\u201cYes,\u201d sh", "This is a"],
      "paragraphs copied from Word, without empty lines between them, stay apart", [bf_core.plain(x.text)[:9] for c in b.chapters for x in c.blocks])
for what, gap in (("without empty lines", ""), ("with empty lines round the titles only", "\n")):
    b = load(put("".join(f"{gap}Chapter {n}\n{t}\n{gap}{W1}\n{W1}\n\u201cNo.\u201d\nHe went home.\n{W1}\n" for n, t in enumerate(("The Road", "The River", "The Sea"), 1)), ".txt"))[0]
    check([(c.label, c.title, len(c.blocks)) for c in b.chapters] == [(f"Chapter {n}", t, 5) for n, t in enumerate(("The Road", "The River", "The Sea"), 1)],
          f"... and the chapters of such a text are found ({what})", [(c.label, c.title, len(c.blocks)) for c in b.chapters])

W2 = ["the night was long and she did not know what he had meant by it".split()[(7 * k + 3 * n) % 15] for n in range(40) for k in range(30)]
PP = [" ".join(W2[30 * n:30 * n + 14 + n % 13]).capitalize() + "." for n in range(40)]
b = load(paste="\n".join(textwrap.fill(x, 70) for x in PP))[0]
got = [bf_core.plain(x.text) for c in b.chapters for x in c.blocks]
check(sum(x in PP for x in got) >= 30, "a text cut at a width, with nothing between its paragraphs: a new one begins where a line ended early", len(got))

b = load(epub("".join(f'<section epub:type="chapter"><header><hgroup><h2 epub:type="ordinal">{n}</h2><p epub:type="title">{x}</p></hgroup>'
                      f'<blockquote epub:type="epigraph"><p>\u201cA motto.\u201d</p></blockquote></header><p>{P1}</p><p>{P1}</p></section>'
                      for n, x in (("I", "The Road"), ("II", "The River"), ("III", "The Sea")))))[0]
check([(c.label, c.title, [x.kind for x in c.blocks]) for c in b.chapters[1:]] == [(n, x, ["quote", "para", "para"]) for n, x in (("I", "The Road"), ("II", "The River"), ("III", "The Sea"))],
      "a chapter's number and title in a group, with a motto under them", [(c.label, c.title, [x.kind for x in c.blocks]) for c in b.chapters])

b = text("THE BOOK\n\n\n\n" + "\n\n\n\n".join(f"{n}.  The {x}\n\n{P1}\n\n{P1}\n\n{'LET HER GO HOME' if n == 3 else 'Then.'}\n\n{P1}" for n, x in
                                             enumerate(("Storm", "River", "Sea", "Hill", "Road", "House"), 1)))
check([c.title for c in b.chapters][-6:] == [f"{n}.  The {x}" for n, x in enumerate(("Storm", "River", "Sea", "Hill", "Road", "House"), 1)],
      "numbered titles are the chapters, not two lines in capitals (BookForge's own text files)", [c.title for c in b.chapters])

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
