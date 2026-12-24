"""BookForge 3.0.1: the bugs found by making thousands of random books with random settings (2026-12-23, before the release).
Each part failed in 3.0.0; most of them in every version before it.

- a word longer than a line near the foot of a page stopped the whole book ("Splitting error");
- a picture shaped into the text with a wide first-line indent stopped the whole book;
- a chapter title taller than the page before a drop cap: the book was never finished (it went round in circles);
- the rest of a hyphenated endless word ran off the paper beside a drop cap;
- a long chapter title as the running head climbed off the top of the paper;
- letters a font hasn't got: the drop cap was a black box or nothing (Russian, Polish, Greek, Chinese, Vietnamese, Hebrew with
  the standard font), the cover's title, author and spine were rows of black boxes, and bold and italic words lost their look;
- fonts without plain letters (Greek only, symbols): text, page numbers and drop caps were blank;
- a very long title ran off the cover;
- a converted font that was only half saved broke that font for good.

Run: python tests/test_bughunt_301.py"""
import io
import os
import random
import re
import sys
import tempfile
import time
import unicodedata

try:
    sys.stdout.reconfigure(errors="backslashreplace")     # (a Windows console can't show every letter printed)
except Exception:                                           # noqa: BLE001
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
HOME = tempfile.mkdtemp(prefix="bf-hunt301-")
os.environ.update(HOME=HOME, APPDATA=HOME, BOOKFORGE_NO_UPDATE_CHECK="1", BOOKFORGE_NO_OPEN="1")
import faulthandler  # noqa: E402

faulthandler.dump_traceback_later(1500, exit=True)
fails = []


def check(ok, what):
    print(("PASS  " if ok else "FAIL  ") + what, flush=True)
    if not ok:
        fails.append(what)


import bf_core  # noqa: E402
import bf_export  # noqa: E402
import bf_fonts  # noqa: E402
import bf_pdf  # noqa: E402
import bf_script  # noqa: E402
import pypdfium2 as pdfium  # noqa: E402
from bf_core import Block, Book, Chapter  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

D = bf_core.DEFAULTS
OUT = os.path.join(HOME, "a.pdf")
QUIET = dict(title_page=False, toc=False)


def make(chapters, **kw):
    """Makes the PDF: "" or the error."""
    try:
        bf_pdf.build_pdf(Book(title=kw.pop("title", "T"), author="A", chapters=chapters), dict(D, **kw), OUT, log=lambda *a: None)
        return ""
    except Exception as e:                                      # noqa: BLE001
        return f"{type(e).__name__}: {str(e)[:120]}"


def pages():
    d = pdfium.PdfDocument(OUT)
    out = []
    for p in d:
        tp = p.get_textpage()
        w, h = p.get_size()
        out.append((tp.get_text_bounded(), [tp.get_rect(i) for i in range(tp.count_rects())], w, h))
    d.close()
    return out


def letters(t):
    return re.sub(r"\W|_", "", unicodedata.normalize("NFKC", t.replace("\u00ad", "").replace("\x02", ""))).casefold()


# ---------------------------------------------------------------- endless words near the foot of a page
bad = []
for seed in (45, 46, 47, 48):
    r = random.Random(seed)
    s = dict(drop_cap=r.random() < .5, chapter_sink=r.choice([0, 1.3]), body_size=r.choice([9, 11, 13, 16]),
             margin_top=r.choice([.5, 1.7, 3.0]), margin_bottom=.3)
    bl = []
    for _i in range(24):
        u = "".join(r.choice(["ba", "do", "li", "re", "mu", "ta", "no", "ki"]) for _ in range(r.choice([20, 45, 75, 200])))
        w = " ".join("".join(r.choice("abcdeilmnoprst") for _ in range(r.randint(2, 9))) for _ in range(r.randint(1, 45)))
        bl.append(Block("para", text=r.choice([f"{w} {u} {w}", u, f"{u} {w}", f"{w} {u}", w])))
    e = make([Chapter(title="One", blocks=bl)], **QUIET, **s)
    if e:
        bad.append((seed, e))
        continue
    got = letters("".join(t for t, _r, _w, _h in pages()))
    if not all(letters(b.text)[-30:] in got for b in bl):
        bad.append((seed, "words missing"))
check(not bad, f"endless words at any height of the page: the book is made, with every word {bad}")

word = ("sifapekatatonefelenawebakametoladisaladetabibiloremiradubasavagomabesevarinemalatagapavasiwavatewafemawasigotosivevemew"
        "asasikakemiwavelikavebosidiwadepedelatinamogolomopada")
bad = []
for size in (11, 16, 22, 28.96):
    for cap in (True, False):
        t = f"Sobe gogomaside dababovere paradada bi wavife va va beduteri bu{word} wa sodutoto dubate va tekapabuva pa teke ropa. " * 2
        e = make([Chapter(title="One", blocks=[Block("para", text=t)])], **QUIET, page_size="Square (8 x 8 in)", body_size=size,
                 drop_cap=cap)
        if e or any(q[2] > w + 1 for _t, rr, w, _h in pages() for q in rr):
            bad.append((size, cap, e))
check(not bad, f"an endless word never leaves the paper, beside a drop cap too {bad}")

# ---------------------------------------------------------------- a picture shaped into the text, a wide indent
im = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
ImageDraw.Draw(im).ellipse((10, 10, 390, 390), fill=(200, 120, 40, 255))
buf = io.BytesIO()
im.save(buf, "PNG")
bad = []
for indent in (0.25, 0.8, 1.17, 1.6):
    for wide in (4.0, 5.35, 6.0):
        for text in ("Sesa!", "Short words here for the picture. " * 12):
            e = make([Chapter(title="", blocks=[Block("para", text="Ti!"),
                                                Block("image", image=buf.getvalue(), image_name="p", img_place="shape"),
                                                Block("para", text=text)])],
                     **QUIET, page_size="Custom", custom_w=wide, custom_h=8.0, margin_inner=.5, margin_outer=.5, indent=indent,
                     first_para_indent=True, drop_cap=True)
            if e or letters(text)[:12] not in letters("".join(t for t, *_x in pages())):
                bad.append((indent, wide, len(text), e))
check(not bad, f"text shaped round a picture with any first-line indent {bad}")

# ---------------------------------------------------------------- titles taller than the page before a drop cap
bad = []
t0 = time.time()
for size in (36, 52):
    for n in (100, 160, 300):
        for page in ("Square (8 x 8 in)", "A5 (5.83 x 8.27 in)"):
            title = ("The long and winding tale of what happened when " * 9)[:n].strip()
            e = make([Chapter(title=title, blocks=[Block("para", text="The quick brown fox jumps over the lazy dog. " * 6)] * 3)],
                     **QUIET, page_size=page, title_size=size, drop_cap=True, pn_position="None")
            if e or letters(title) not in letters("".join(t for t, *_x in pages())):
                bad.append((size, n, page, e))
check(not bad and time.time() - t0 < 300, f"a chapter title taller than the page before a drop cap: the book is finished {bad}")


class Stuck(bf_pdf.BookParagraph):
    """A paragraph that always asks for another try (what ReportLab's groups did)."""

    def getKeepWithNext(self):
        return 0


doc = bf_pdf.BookDoc.__new__(bf_pdf.BookDoc)
doc.page, doc.frame = 7, type("F", (), {"_y": 100.0})()
st = bf_pdf.ParagraphStyle("x", fontName="Times-Roman")
msg = ""
try:
    for _i in range(5000):
        doc._in_circles([Stuck("Some words", st)])
except ValueError as e:
    msg = str(e)
check(msg.startswith("Page 7 can't be laid out") and "Some words" in msg, f"a page that never gets finished stops with a message ({msg})")
ok = True
doc = bf_pdf.BookDoc.__new__(bf_pdf.BookDoc)
doc.page, doc.frame = 7, type("F", (), {"_y": 100.0})()
try:
    for i in range(9000):
        doc._in_circles([None] * (9000 - i))
except ValueError:
    ok = False
check(ok, "... and a long row of marks that is worked off doesn't")

# ---------------------------------------------------------------- running heads
bad = []
for size in (11, 18, 25.5):
    for top in (0.2, 0.28, 0.5, 0.85):
        for title in ("De mapa movafa welotesi tiviwebo gogame sa naive ellada waso visasa pelo mirata", "One"):
            e = make([Chapter(title=title, blocks=[Block("para", text="The quick brown fox jumps over the lazy dog. " * 40)] * 2)],
                     **QUIET, title=title, page_size="A6 (4.13 x 5.83 in)" if "A6 (4.13 x 5.83 in)" in bf_core.PAGE_SIZES
                     else "A5 (5.83 x 8.27 in)", body_size=size, margin_top=top, running_heads=True, pn_position="Bottom center")
            over = [(round(q[1]), round(q[3]), round(h)) for _t, rr, _w, h in pages() for q in rr if q[1] > h - 4]
            if e or over:
                bad.append((size, top, len(title), e, over[:2]))
check(not bad, f"running heads stay on the paper {bad}")

# ---------------------------------------------------------------- letters the chosen font hasn't got
TEXTS = {"Russian": "Все счастливые семьи похожи друг на друга. ", "Polish": "Światło lampy padało na stół. ",
         "Greek": "Ήταν μια φορά ένας βιβλιοδέτης. ", "Vietnamese": "Ồ, trời hôm nay đẹp quá. ",
         "Turkish": "İstanbul'da bir kış günü. ", "Chinese": "却说宝玉自进花园以来，心满意足。", "Hebrew": "בראשית ברא אלהים את השמים. ",
         "English": "What a lamp, said the bookbinder. ", "French": "Élodie posa la lampe. "}
cov = bf_pdf.Coverage("Times-Roman")
able = {k for k, t in TEXTS.items() if all(cov.covered(c) for c in t)}       # (what this computer has a font for)
print("      (this computer has fonts for: " + ", ".join(sorted(able)) + ")")
check({"Russian", "Polish", "Greek", "English", "French"} <= able, "this computer has a font for Russian, Polish and Greek")
bad = []
for k in sorted(able):
    t = TEXTS[k]
    e = make([Chapter(title="1", blocks=[Block("para", text=t * 6)])], **QUIET, drop_cap=True)
    got = "".join(x for x, *_y in pages())
    if e or "\u25a0" in got or letters(got).count(letters(t)[0]) < 6 or letters(t)[1:9] not in letters(got):
        if k != "Hebrew" or e or "\u25a0" in got or t[0] not in got:
            bad.append((k, e, got[:40]))
check(not bad, f"the drop cap is the letter, in every language {bad}")
if "Hebrew" in able:
    make([Chapter(title="1", blocks=[Block("para", text=TEXTS["Hebrew"] * 6)])], **QUIET, drop_cap=True)
    d = pdfium.PdfDocument(OUT)
    tp = d[0].get_textpage()
    rr = sorted((tp.get_rect(i) for i in range(tp.count_rects())), key=lambda q: q[1] - q[3])
    big = next(q for q in rr if letters(tp.get_text_bounded(*q)) == TEXTS["Hebrew"][0])
    check(big[0] > d[0].get_size()[0] / 2, "Hebrew: the drop cap is on the right, where the line starts")
check(all(bf_script.RTL_ALONE.match(c) is None for c in "بह"), "Arabic and Hindi letters are never cut off their word")
make([Chapter(title="1", blocks=[Block("para", text="E\u0301lodie posa la lampe. " * 6)])], **QUIET, drop_cap=True)
got = "".join(x for x, *_y in pages())
check("\u00c9" in got, "a letter and its accent as two signs: one drop cap")

m = cov.apply("Он <i>курсив</i> <b>жирный</b> <b><i>оба</i></b> прямо", 12)
faces = re.findall(r'<font face="([^"]+)">([^<]+)</font>', m)
look = {w.split()[0]: f for f, w in faces}
tr = bf_pdf.FALLBACK_STYLES.get(look.get("Он"), ())
check(len(tr) == 4 and (look["курсив"], look["жирный"], look["оба"], look["прямо"]) == (tr[2], tr[1], tr[3], tr[0])
      and len(set(tr)) == 4, f"italic, bold and both keep their look in a font for missing characters ({look})")
hb = bf_pdf.Coverage("Times-Bold").apply("Глава", 12)
check(f'"{tr[1]}"' in hb if len(tr) == 4 else False, f"a bold chapter title is bold in it too ({hb})")
check(cov.apply("Plain <i>words</i>", 12) == "Plain <i>words</i>", "plain words are left alone")

COVERS = {"Russian": ("Война и мир", "Лев Толстой"), "Polish": ("Światło książki", "Żółć"), "Greek": ("Ελληνικά νησιά", "Γ. Σεφέρης"),
          "Chinese": ("红楼梦", "曹雪芹"), "Vietnamese": ("Việt Nam quê hương", "Nguyễn"), "English": ("The Lamp", "A. Writer")}
bad = []
for k, (t, a) in COVERS.items():
    if k not in able:
        continue
    for align in ("Left", "Centered", "Right"):
        s = dict(D, title=t, author=a, spine_width=0.6, cover_align=align, blurb=f"{t}. " * 5)
        bf_export.build_cover(Book(title=t, author=a, subtitle=t, chapters=[]), s, OUT, 200)
        (got, rr, w, h), = pages()
        g = letters(got)
        if "\u25a0" in got or g.count(letters(t)) < 8 or g.count(letters(a)) < 2 or any(q[0] < 0 or q[2] > w for q in rr):
            bad.append((k, align, got[:60]))
check(not bad, f"the cover's title, subtitle, author, spine and back text in every language {bad}")
long_title = "The Extraordinary and Very Long Tale of What Happened When the Bookbinder Lost His Bone Folder in the River and Swam"
bad = []
for pos in (5, 32, 85):
    for page in ("A5 (5.83 x 8.27 in)", "Letter (8.5 x 11 in)"):
        s = dict(D, title=long_title, author="A. Writer", spine_width=0.5, cover_pos=pos, page_size=page)
        info = bf_export.build_cover(Book(title=long_title, author="A. Writer", subtitle="And back", chapters=[]), s, OUT, 200)
        (got, rr, w, h), = pages()
        front = (info["trim"][0] + info["spine"]) * 72
        words = [q for q in rr if q[2] - q[0] > q[3] - q[1]]
        if letters(long_title) not in letters(got) or any(q[0] < front or q[2] > w or q[3] > h or q[1] < 0 for q in words) \
                or any(q[3] > h or q[1] < 0 for q in rr):
            bad.append((pos, page, got[:50], [tuple(round(v) for v in q) for q in rr][:6]))
check(not bad, f"a very long title goes on on more lines, on the front of the cover {bad}")

# ---------------------------------------------------------------- a font without plain letters
src = next((bf_pdf.font_index()[n] for n in ("dejavuserif.ttf", "dejavusans.ttf", "times.ttf", "arial.ttf", "freeserif.ttf",
                                             "times new roman.ttf") if n in bf_pdf.font_index()), None)
if src is None:
    check(False, "a font to make the test font from")
else:
    from fontTools.ttLib import TTFont
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    f = TTFont(src)
    cm = f.getBestCmap()
    for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789":
        f["glyf"][cm[ord(c)]] = TTGlyphPen(None).glyph()         # (there, but empty - as in GFS Porson)
    for rec in f["name"].names:
        if rec.nameID in (1, 4, 6, 16):
            rec.string = "BFGreekOnly"
    p = os.path.join(HOME, "BFGreekOnly.ttf")
    f.save(p)
    s = dict(font_family="My own font file" if "My own font file" in getattr(bf_fonts, "CHOICES", ()) else "BFGreekOnly",
             custom_font_path=p, custom_fonts=[p])
    os.makedirs(os.path.join(HOME, ".fonts"), exist_ok=True)
    bf_pdf._ttf("BFGreekOnly", p)
    c = bf_pdf.Coverage("BFGreekOnly")
    check(not c.latin() and "<font" in c.apply("Plain words", 12), "letters a font has only as empty shapes come from another font")
    check("<font" not in c.apply("λόγος", 12), "... and the letters it has from itself")
    check(c.whole("0123456789") != "BFGreekOnly" and c.whole("λ") == "BFGreekOnly", "page numbers and drop caps too")

# ---------------------------------------------------------------- lines with an emoji, short first paragraphs, giant type
seen = []
old_lines = bf_pdf.BookParagraph.breakLines


def lines_of(self, width):
    bl = old_lines(self, width)
    if getattr(bl, "kind", 0) == 1:
        for ln in bl.lines:
            if any(hasattr(w, "cbDefn") for w in ln.words):
                seen.append((ln.wordCount, "".join("x" if hasattr(w, "cbDefn") else w.text for w in ln.words).rstrip(" ").count(" ") + 1))
    return bl


bf_pdf.BookParagraph.breakLines = lines_of
make([Chapter(title="1", blocks=[Block("para", text="One two \U0001f642 three four, five \U0001f642\U0001f642 six. " * 12 + "end" * 30)])], **QUIET,
     hyph_lang="Off")
bf_pdf.BookParagraph.breakLines = old_lines
if seen:
    check(all(a_ == b_ for a_, b_ in seen), f"a justified line with emoji is spread over all its spaces ({len(seen)} lines)")
else:
    print("      (no colour emoji font here: emoji are ordinary letters)")

bad = []
for cap in (2, 3, 4):
    for k in range(12, 100, 4):
        w = ("Lanterns were lit along the river when the bookbinder came home with his paper and his thread " * 9).split()[:k]
        make([Chapter(title="C", blocks=[Block("para", text=" ".join(w) + ".")])], **QUIET, bookplate="None", drop_cap=True,
             drop_cap_lines=cap, hyph_lang="Off", pn_position="None")
        rr = sorted((q for q in pages()[0][1] if q[3] < 700 and q[3] - q[1] < 20), key=lambda q: -q[1])
        ys = []
        for q in rr:
            if not ys or ys[-1] - q[1] > 6:
                ys.append(q[1])
        gaps = [a_ - b_ for a_, b_ in zip(ys, ys[1:])]
        if gaps and max(gaps) > min(gaps) * 1.5:
            bad.append((cap, k))
check(not bad, f"no empty line beside a drop cap, however short the paragraph {bad}")
bad = []
for k in range(8, 80, 3):
    w = ("Haven starts and seven extraordinary bookbinders carefully measure their margins beside a lamp " * 6).split()[:k]
    make([Chapter(title="C", blocks=[Block("para", text=" ".join(w) + ".")])], **QUIET, bookplate="None", drop_cap=True,
         page_size="A5 (5.83 x 8.27 in)", hyph_lang="Off", pn_position="None")
    d = pdfium.PdfDocument(OUT)
    tp = d[0].get_textpage()
    rr = [(tp.get_rect(i), tp.get_text_bounded(*tp.get_rect(i))) for i in range(tp.count_rects())]
    big = next(q for q, t in rr if t.strip() == "H")
    first = max((q for q, t in rr if "aven" in t), key=lambda q: q[3])
    if first[0] < big[2] or first[3] < big[1]:
        bad.append(k)
    d.close()
check(not bad, f"the first line is beside the drop cap, not under it, also in a paragraph of three lines {bad}")

e = make([Chapter(title="One", blocks=[Block("para", text="Words. " * 30)])], page_size="A6 (105 x 148 mm)" if "A6 (105 x 148 mm)" in
         bf_core.PAGE_SIZES else "A5 (5.83 x 8.27 in)", tp_title_size=144.0, title="Lanterns along the river")
check(not e, f"a title so big that a page holds one line of it is printed over more pages {e}")
e = make([Chapter(title="One", blocks=[Block("para", text="Words. " * 30)])] * 3, page_size="A5 (5.83 x 8.27 in)", toc_num_size=700.0,
         toc_entry_size=60.0, margin_top=3.0)
check(not e or e.startswith("ValueError: Page ") and "too big for the page" in e, f"what can't fit is said in plain words {e[:90]}")

# ---------------------------------------------------------------- the contents estimate, asked for again
bk = Book(title="T", author="A", chapters=[Chapter(title=f"Chapter {i}: The Lamp", blocks=[Block("para", text="x")]) for i in range(60)])
s = dict(D, toc=True)
a_, b_ = bf_pdf.contents_fit_estimate(bk, s), bf_pdf.contents_fit_estimate(bk, s)
bf_pdf._FIT_SEEN.clear()
c_ = bf_pdf.contents_fit_estimate(bk, s)
bk.chapters[3].title = "A much longer title that goes on and on until it takes a second line in the contents of this book, at least"
d_ = bf_pdf.contents_fit_estimate(bk, s)
check(a_ == b_ == c_ and d_["normal"] > a_["normal"], "the contents estimate is remembered, and made again when a title changes")

# ---------------------------------------------------------------- half-saved converted fonts
code = open(os.path.join(ROOT, "bf_fonts.py"), encoding="utf-8").read()
check(".part" in code and "os.replace(" in code, "a converted font is saved whole or not at all")

print(f"\n{len(fails)} failure(s)")
os._exit(1 if fails else 0)
