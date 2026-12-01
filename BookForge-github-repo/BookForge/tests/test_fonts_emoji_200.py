"""Fonts for missing characters and emoji (BF-009, BF-010; plain Python - run: python tests/test_fonts_emoji_200.py).

A small colour emoji font is made for the test (COLR layers, a joined "family" emoji made by the font's own ligature
rule), so nothing depends on the fonts of the computer. Checked: emoji and their joiners / emoji marks are kept when
a source is read (stray joiners are still tidied away), the font's ligature gives one picture for a joined emoji,
the pictures are in colour, "Colour pictures" / "One colour" / Automatic, the order of your fonts for missing
characters (the chosen font still draws everything it has), real styles only, a plain warning for a font that
isn't there, the e-book / web page / text file keeping the emoji, and a very long paragraph with emoji pictures
split over pages exactly like a normal one. Nothing needs the internet.
"""
import copy
import os
import sys
import tempfile
import zipfile

try:
    sys.stdout.reconfigure(errors="backslashreplace")     # (a Windows console can't show every letter printed)
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
TMP = tempfile.mkdtemp(prefix="bf_emoji_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["HOME"] = os.path.join(TMP, "home")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"
os.makedirs(os.environ["APPDATA"], exist_ok=True)

import pypdfium2 as pdfium                                            # noqa: E402
from fontTools.fontBuilder import FontBuilder                         # noqa: E402
from fontTools.pens.ttGlyphPen import TTGlyphPen                      # noqa: E402
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString    # noqa: E402
from fontTools.colorLib.builder import buildCOLR, buildCPAL           # noqa: E402
from PIL import Image                                                 # noqa: E402

import bf_core                                                        # noqa: E402
import bf_emoji                                                       # noqa: E402
import bf_pdf                                                         # noqa: E402
from bf_build import run_build                                        # noqa: E402
from bf_core import DEFAULTS, apply_info, load_book                   # noqa: E402

FAILS = []
FAMILY = "\U0001F468‍\U0001F469"
SMILE = "\U0001F600"


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


def square(pen, x0, y0, x1, y1):
    pen.moveTo((x0, y0))
    pen.lineTo((x0, y1))
    pen.lineTo((x1, y1))
    pen.lineTo((x1, y0))
    pen.closePath()


def make_colour_font(path):
    """A tiny COLR / CPAL font: 😀, 👨, 👩 and the joined 👨‍👩 (a ligature), each in coloured layers."""
    order = [".notdef", "space", "uni200D", "u1F600", "u1F468", "u1F469", "fam", "ly", "lb", "lr", "lk"]
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({0x20: "space", 0x200D: "uni200D", 0x1F600: "u1F600", 0x1F468: "u1F468",
                          0x1F469: "u1F469"})
    glyphs = {}
    for name in order:
        pen = TTGlyphPen(None)
        if name in ("ly", "u1F600", "u1F468", "u1F469", "fam"):
            square(pen, 50, -100, 950, 800)
        elif name in ("lb", "lr"):
            square(pen, 300, 200, 700, 600)
        elif name == "lk":
            square(pen, 100, 0, 400, 300)
        glyphs[name] = pen.glyph()
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({n: (0 if n == "uni200D" else 1000, 0) for n in order})
    fb.setupHorizontalHeader(ascent=900, descent=-200)
    fb.setupNameTable({"familyName": "Test Emoji", "styleName": "Regular"})
    fb.setupOS2(sTypoAscender=900, sTypoDescender=-200, usWinAscent=900, usWinDescent=200)
    fb.setupPost()
    font = fb.font
    font["CPAL"] = buildCPAL([[(1.0, 0.8, 0.1, 1.0), (0.1, 0.3, 0.9, 1.0), (0.9, 0.1, 0.1, 1.0), (0, 0, 0, 1.0)]])
    font["COLR"] = buildCOLR({"u1F600": [("ly", 0), ("lk", 3)], "u1F468": [("ly", 1)], "u1F469": [("ly", 2)],
                              "fam": [("ly", 1), ("lr", 2)]})
    addOpenTypeFeaturesFromString(font, "languagesystem DFLT dflt;\nfeature ccmp { sub u1F468 uni200D u1F469 by fam; } ccmp;")
    font.save(path)


def settings(path, **kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="file", source_path=path,
             toc=False, title_page=False, fmt_pdf=True, fmt_impose=False, fmt_cover=False, fmt_epub=False,
             fmt_docx=False, fmt_html=False, fmt_txt=False)
    s.update(kw)
    return s


def build(s):
    logs = []
    b = load_book(s)
    folder, made, _n = run_build(apply_info(b, s), s, logs.append)
    pdf = next(m for m in made if m.endswith(".pdf") and "mpos" not in os.path.basename(m))
    doc = pdfium.PdfDocument(pdf)
    try:
        images = sum(1 for page in doc for obj in page.get_objects() if obj.type == pdfium.raw.FPDF_PAGEOBJ_IMAGE)
        text = "\n".join(page.get_textpage().get_text_range() for page in doc)
        pages = len(doc)
    finally:
        doc.close()      # (closed: on Windows an open file can't be replaced by the next build into the same folder)
    return b, made, logs, images, text, pages


EMOJI_FONT = os.path.join(TMP, "TestEmoji.ttf")
make_colour_font(EMOJI_FONT)
MY = [{"name": "Test Emoji", "R": EMOJI_FONT}]

print("== reading keeps emoji ==")
raw = f"a {FAMILY} b ❤️ c ‍ d 1️⃣ e ️"
cl = bf_core.clean_chars(raw)
check(FAMILY in cl and "❤️" in cl and "1️⃣" in cl,
      "joined emoji, emoji marks and keycaps are kept when a source is read")
check(" c  d " in cl and not cl.endswith("️"), "a joiner or emoji mark on its own is still tidied away")
src = os.path.join(TMP, "emoji.txt")
with open(src, "w", encoding="utf-8") as f:
    f.write(f"Chapter 1\n\nHello {SMILE} and the family {FAMILY} here.\n\nChapter 2\n\nMore {SMILE} text.\n")
b = load_book(settings(src))
check(FAMILY in bf_core.plain(b.chapters[0].blocks[0].text), "the family emoji is in the book after reading")

print("== the colour font ==")
cf = bf_emoji.colour_font(EMOJI_FONT, 0, "Test Emoji")
check(cf is not None and cf.kind == "COLR", "the test font is a colour (COLR) font")
check(cf.shape(FAMILY) == ["fam"] and cf.shape(SMILE) == ["u1F600"],
      f"the font's own ligature makes one shape for the joined emoji: {cf.shape(FAMILY)}")
pic = cf.picture(FAMILY)
check(pic is not None and os.path.exists(pic[0]), "a picture is made for the joined emoji")
if pic:
    im = Image.open(pic[0]).convert("RGBA")
    colours = {px[:3] for px in im.getdata() if px[3] > 200}
    check((25, 76, 229) in colours or any(b > 150 and r < 80 for r, g, b in colours),
          f"the picture is in colour (blue and red layers): {sorted(colours)[:4]}")
check(bf_emoji.is_sequence(FAMILY) and not bf_emoji.is_sequence(SMILE) and bf_emoji.is_emoji(SMILE) and
      not bf_emoji.is_emoji("©"), "joined vs single emoji; (c) is a text symbol, not an emoji")

print("== emoji in the print PDF ==")
_b, made, logs, images, text, _d = build(settings(src, custom_fonts=MY, fallback_fonts="Test Emoji",
                                                  emoji_mode="Colour pictures"))
check(images >= 3, f"Colour pictures: every emoji is a picture ({images} picture objects)")
check(any("colour pictures from Test Emoji" in m for m in logs), "the log says which colour font drew them")
_b, made, logs, images, text, _d = build(settings(src, custom_fonts=MY, fallback_fonts="Test Emoji",
                                                  emoji_mode="One colour (from a font)"))
check(images == 0, f"One colour (from a font): no pictures ({images})")
_b, made, logs, images, text, _d = build(settings(src, custom_fonts=MY, fallback_fonts="Test Emoji"))
check(images >= 3, f"Automatic, a book with a joined emoji: all its emoji are pictures ({images})")
plain_src = os.path.join(TMP, "symbols.txt")
with open(plain_src, "w", encoding="utf-8") as f:
    f.write("Chapter 1\n\nA (c) © sign and a star ★ and an arrow →.\n\nChapter 2\n\nEnd.\n")
_b, made, logs, images, text, _d = build(settings(plain_src, custom_fonts=MY, fallback_fonts="Test Emoji"))
check(images == 0 and "©" in text, "Automatic, text symbols only: drawn from fonts as before, no pictures")

print("== fonts for missing characters ==")
s = settings(src, fallback_fonts="EB Garamond, Literata")
names, colour = bf_pdf.user_fallbacks(s, lambda m: None)
cov = bf_pdf.Coverage("Times-Roman", names)
first = cov.font_for("Ж")
check(first is not None and bf_pdf.FALLBACK_NAMES.get(first) == "EB Garamond" and cov.font_for("a") is None,
      f"Cyrillic from the first of your fonts ({bf_pdf.FALLBACK_NAMES.get(first)}); plain letters stay in the chosen font")
names2, _c = bf_pdf.user_fallbacks(settings(src, fallback_fonts="Literata, EB Garamond"), lambda m: None)
cov2 = bf_pdf.Coverage("Times-Roman", names2)
check(bf_pdf.FALLBACK_NAMES.get(cov2.font_for("Ж")) == "Literata", "the order you give is the order used")
from reportlab.lib.fonts import tt2ps                                  # noqa: E402
r = names[0]
check(tt2ps(r, 1, 0) != r and tt2ps(r, 0, 1) != r, "your fallback font's real bold and italic are used")
logs = []
names3, _c = bf_pdf.user_fallbacks(settings(src, fallback_fonts="No Such Font 123"), logs.append)
check(names3 == [] and any("isn't installed on this PC, so it isn't used for missing characters" in m for m in logs),
      "a font that isn't there: a plain warning, nothing replaced")
logs = []
bf_pdf.user_fallbacks(settings(src, fallback_fonts="Cinzel"), logs.append)
names4, _c = bf_pdf.user_fallbacks(settings(src, fallback_fonts="Cinzel"), lambda m: None)
check(bf_pdf.FALLBACK_NOTES.get(names4[0]) and "no italic" in " ".join(bf_pdf.FALLBACK_NOTES[names4[0]]),
      "a font without italic: noted (the nearest real style is used, nothing faked)")

print("== the other formats keep emoji as text ==")
_b, made, logs, images, text, _d = build(settings(src, fmt_epub=True, fmt_html=True, fmt_txt=True))
outs = {}
for m in made:
    if m.endswith(".epub"):
        with zipfile.ZipFile(m) as z:
            outs["epub"] = " ".join(z.read(n).decode("utf-8") for n in z.namelist() if n.endswith("html"))
    elif m.endswith((".html", ".txt")):
        outs[m.rsplit(".", 1)[1]] = open(m, encoding="utf-8").read()
check(len(outs) == 3 and all(FAMILY in v for v in outs.values()), f"e-book, web page, text file: {sorted(outs)}")

print("== a very long paragraph with emoji pictures ==")
long_src = os.path.join(TMP, "long.txt")
with open(long_src, "w", encoding="utf-8") as f:
    f.write("Chapter 1\n\n" + " ".join(f"Word{i} {FAMILY if i % 40 == 0 else 'text'}" for i in range(1600)) +
            "\n\nChapter 2\n\nEnd.\n")
s = settings(long_src, custom_fonts=MY, fallback_fonts="Test Emoji", emoji_mode="Colour pictures")
_b, _m, _l, images1, text1, doc1 = build(s)
old = bf_pdf.LONG_PARA_CHARS
bf_pdf.LONG_PARA_CHARS = 10 ** 9
try:
    _b, _m, _l, images2, text2, doc2 = build(s)
finally:
    bf_pdf.LONG_PARA_CHARS = old
check(doc1 == doc2 and images1 == images2 and text1 == text2,
      f"split in pieces or not: the same pages ({doc1}), pictures ({images1}) and text")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
