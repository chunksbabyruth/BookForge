"""3.0 (GitHub issue #12): the picture types and looks on the printed page and in the other formats.

Checked:
- every type prints its picture once (across two pages: a left-hand page and the right-hand page facing it), every
  paragraph is printed once and in order, and no page is left empty by it - in one book with all of them and in many
  books put together at random (chapter starts, drop caps, page sizes, margins, headings, section breaks);
- where each type goes: half pages, the picture facing a chapter, at its top and at its end, beside the text, behind it
  and in front of it, frames, words on a picture, one picture for every section break;
- the looks: fades, soft edges, rounded corners, oval, a line, paler, black and white, white becomes paper;
- a book without them is made without any of this; projects: kept through a save, format 4 only when they are used;
- e-book, web page and Word: every picture and every word, in order; pictures that come before a heading do.
Run: python tests/test_pictures_300.py   (PICTURE_BOOKS=500: more random books)"""
import copy
import io
import os
import random
import re
import sys
import tempfile
import zipfile

try:
    sys.stdout.reconfigure(errors="backslashreplace")
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
TMP = tempfile.mkdtemp(prefix="bf_pics300_")
os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
FAILS = []


def check(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg, flush=True)
    if not ok:
        FAILS.append(msg)


import pypdfium2 as pdfium                                 # noqa: E402
from PIL import Image, ImageDraw                           # noqa: E402
from reportlab.pdfgen.canvas import Canvas                 # noqa: E402

import bf_design                                           # noqa: E402
import bf_edit                                             # noqa: E402
import bf_export                                           # noqa: E402
import bf_pdf                                              # noqa: E402
import bf_pictures                                         # noqa: E402
from bf_core import DEFAULTS, Block, apply_info, load_book  # noqa: E402

NAMES = ("Amber Birch Cedar Delta Ember Fable Grove Haven Ivory Jewel Karma Lemon Maple Noble Ocean Pearl Quiet River "
         "Stone Tulip Umber Velvet Willow Xenia Yarrow Zephyr Acorn Bramble Clover Dusk Elder Fern Garnet Hazel Iris "
         "Juniper Kestrel Larch Meadow Nettle Orchid Poppy").split()
WORDS = ("the quick brown fox jumps over the lazy dog while seven extraordinary bookbinders carefully measure their "
         "margins beside a lamp and somebody laughs in another room").split()
DRAWN = []                                                 # (page, picture size) of the last pass
_draw = Canvas.drawImage
_begin = bf_pdf.BookDoc.beforeDocument


def draw(self, image, *a, **k):
    try:
        DRAWN.append((self.getPageNumber(), tuple(image.getSize())))
    except AttributeError:
        pass
    return _draw(self, image, *a, **k)


def begin(self):
    DRAWN.clear()
    return _begin(self)


Canvas.drawImage = draw
bf_pdf.BookDoc.beforeDocument = begin


def pic(w=300, h=200, seed=0, mode="PNG"):
    im = Image.new("RGB", (w, h), (120 + seed * 20 % 100, 170, 205))
    d = ImageDraw.Draw(im)
    d.polygon([(0, h * .7), (w * .4, h * .4), (w, h * .6), (w, h), (0, h)], fill=(60, 95 + seed * 13 % 90, 80))
    b = io.BytesIO()
    im.save(b, mode)
    return b.getvalue()


def book(chapters=2, paras=24, words=60, **settings):
    p, k = os.path.join(TMP, "b.txt"), 0
    with open(p, "w", encoding="utf-8") as f:
        for c in range(chapters):
            f.write(f"Chapter {c + 1}: Part {NAMES[c]}\n\n")
            for i in range(paras):
                n = words // 2 + (k * 37) % words
                f.write(f"{NAMES[(c * 7 + i) % len(NAMES)]}{'q' * (c + 1)}{'j' * (i // len(NAMES) + 1)} began. " + " ".join(
                    WORDS[(k + i * 7 + j) % len(WORDS)] for j in range(n)).capitalize() + ".\n\n")
                k += n
    s = copy.deepcopy(DEFAULTS)
    s.update(source_mode="file", source_path=p, page_size="Custom", custom_w=5.5, custom_h=8.5)
    s.update(settings)
    return apply_info(load_book(s), s), s


def img(place, data=None, **k):
    base = {x: k.pop(x) for x in ("align", "img_width") if x in k}
    return Block("image", image=data or pic(), image_name=place or "text", img_place=place, look=k or None, **base)


def make(b, s):
    out, log = os.path.join(TMP, "x.pdf"), []
    bf_pdf.build_pdf(copy.deepcopy(b), s, out, log=lambda m, *a: log.append(m))
    with open(out, "rb") as f:
        data = f.read()
    return pdfium.PdfDocument(data), log, data


def letters(t):
    return re.sub(r"[^A-Za-z]", "", re.sub("<[^>]+>", "", t).replace("\ufffe", ""))


def lost_words(text, b, also=()):
    """The paragraphs that aren't in the text once and in order."""
    t = letters(text)
    for x in also:
        t = t.replace(x, "")
    pos, bad = 0, []
    for c in b.chapters:
        for x in c.blocks:
            if x.kind != "para":
                continue
            k = letters(x.text)
            j = t.find(k, pos)
            if j < 0 or t.count(k) != 1:
                bad.append(x.text[:20])
            pos = j + len(k) if j >= 0 else pos
    return bad


def text_of(doc):
    return " ".join(doc[i].get_textpage().get_text_range() for i in range(len(doc)))


def pages_of(size):
    return [p for p, sz in DRAWN if sz == size]


# ---------------------------------------------------------------- one book with everything
print("== every type once ==")
b, s = book(3, 26, 60, running_heads=False)
c1, c2, c3 = b.chapters
put = [(c1, 3, img("beside", pic(301, 200), side="right")), (c1, 9, img("half", pic(302, 200))),
       (c1, 15, img("half", pic(303, 200), at="bottom", edge=True)), (c1, 20, img("spread", pic(304, 200), fold=0.2)),
       (c1, 99, img("tail", pic(305, 200))), (c2, 0, img("opening", pic(306, 200))),
       (c2, 8, img("behind", pic(307, 200), x=20.0, y=30.0, w=60.0)), (c2, 12, Block("scene", text="* * *")),
       (c2, 16, img("ornament", pic(308, 100), every=True)), (c2, 22, img("front", pic(309, 200), x=70.0, y=88.0, w=20.0)),
       (c3, 0, img("facing", pic(310, 400), edge=True, words="Words upon it")), (c3, 2, img("frame", pic(311, 400), scope="chapter")),
       (c3, 9, img("full", pic(312, 200))), (c3, 14, img("page", pic(313, 200)))]
for c, i, blk in put:
    c.blocks.insert(i, blk)
doc, log, data = make(b, s)
W, H = doc[0].get_width(), doc[0].get_height()
once = {"beside": 301, "half top": 302, "half bottom": 303, "end": 305, "top of the chapter": 306, "behind": 307, "front": 309,
        "facing": 310, "full": 312, "page of its own": 313}
for name, w in once.items():
    got = [p for p, sz in DRAWN if sz[0] == w]
    check(len(got) == 1, f"{name}: printed once ({got})")
sp = pages_of((304, 200))
check(len(sp) == 2 and sp[0] % 2 == 0 and sp[1] == sp[0] + 1, f"across two pages: a left-hand page and the one facing it {sp}")
check(len(pages_of((308, 100))) == 2, "the decoration prints where it stands and as the section break")
bad = lost_words(text_of(doc), b, ["Wordsuponit"])
check(not bad, f"every paragraph once and in order {bad[:3]}")
check("Wordsuponit" in letters(text_of(doc)), "the words on the picture are printed")
ch3 = next(i for i in range(len(doc)) if "Part Cedar" in doc[i].get_textpage().get_text_range() and i > 3) + 1
fa = pages_of((310, 400))[0]
check(fa % 2 == 0 and ch3 == fa + 1, f"the full page before the chapter faces it (picture {fa}, chapter {ch3})")
fr = pages_of((311, 400))
check(ch3 in fr and min(fr) >= ch3 and pages_of((312, 200))[0] not in fr,
      f"the frame is on this chapter's pages, not on the ones a picture has to itself ({fr[:4]}...)")
check(not any("nothing printed" in m for m in log), "no empty page")
check(any("across two pages" in m for m in log), "the log says what was done")
check(not any("glued spine" in m for m in log), "room left at the fold: no advice about it")

# ---------------------------------------------------------------- where on the page
print("== where on the page ==")


def rects(d, i):
    """Each picture on page i, also inside forms: (left, bottom, right, top)."""
    import pypdfium2.raw as raw
    return [o.get_bounds() if hasattr(o, "get_bounds") else o.get_pos() for o in d[i].get_objects(max_depth=1)
            if o.type == raw.FPDF_PAGEOBJ_IMAGE]


r = rects(doc, pages_of((303, 200))[0] - 1)
check(any(abs(x[1]) < 60 and x[3] > H / 2 - 2 and x[2] - x[0] >= W - 1 for x in r), f"half page to the edges: the page's lower half {r[:2]}")
p = pages_of((301, 200))[0]
r = [x for x in rects(doc, p - 1)]
check(any(x[0] > W * 0.5 and x[2] < W for x in r), f"beside the text: on the right {r[:2]}")
for side, odd_left in (("outside", False), ("inside", True)):
    b2, s2 = book(1, 40, 60)
    b2.chapters[0].blocks.insert(1, img("beside", pic(320, 200), side=side))
    b2.chapters[0].blocks.insert(30, img("beside", pic(321, 200), side=side))
    d2, _l, _d = make(b2, s2)
    good = True
    for w in (320, 321):
        q = pages_of((w, 200))[0]
        x = [x for x in rects(d2, q - 1) if x[2] - x[0] < W * 0.6][0]
        left = (x[0] + x[2]) / 2 < W / 2
        good = good and left == (odd_left if q % 2 else not odd_left)
    check(good, f"beside the text, {side}: the right side on left and right-hand pages")

# the text round a picture's own shape (a triangle: the lines get shorter down the page)
tri = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
ImageDraw.Draw(tri).polygon([(200, 5), (395, 395), (5, 395)], fill=(150, 80, 60, 255))
buf = io.BytesIO()
tri.save(buf, "PNG")
rows = bf_pictures.outline(img("shape", buf.getvalue()), 20)
check(rows[1][1] - rows[1][0] < 0.2 and rows[18][1] - rows[18][0] > 0.85, "a see-through picture's outline is found")
white = Image.new("RGB", (400, 400), "white")
ImageDraw.Draw(white).polygon([(200, 5), (395, 395), (5, 395)], fill=(150, 80, 60))
buf2 = io.BytesIO()
white.save(buf2, "PNG")
rows2 = bf_pictures.outline(img("shape", buf2.getvalue()), 20)
check(all(abs(a[0] - b[0]) < 0.03 and abs(a[1] - b[1]) < 0.03 for a, b in zip(rows, rows2)), "and a picture on white the same")
for side in ("left", "right"):
    b2, s2 = book(1, 14, 90)
    places = []
    b2.chapters[0].blocks.insert(1, img("shape", buf.getvalue(), side=side, img_width=45))
    bf_pdf.build_pdf(b2, dict(s2, _places=places), os.path.join(TMP, "shape.pdf"), log=lambda *a: None)
    pic_ = next(x for x in places if x[5][0] == "pic")
    beside = sorted({(round(x[2], 1), round(x[1], 1), round(x[3], 1)) for x in places if x[5][0] == "text" and x[0] == pic_[0] and
                     x[4] < 40 and pic_[2] - 1 <= x[2] + x[4] / 2 <= pic_[2] + pic_[4]}, reverse=True)
    ends = [(x + w if side == "right" else x) for _y, x, w in beside]
    good = len(beside) >= 4 and (all(a >= b - 0.5 for a, b in zip(ends[1:], ends[2:])) and ends[1] - ends[-1] > 20 if side == "right" else
                                 all(a <= b + 0.5 for a, b in zip(ends[1:], ends[2:])) and ends[-1] - ends[1] > 20)
    check(good, f"round its shape, {side}: each line ends where the triangle is ({[round(e) for e in ends]})")

# ---------------------------------------------------------------- the looks
print("== edges and looks ==")


def finished(**k):
    return Image.open(io.BytesIO(bf_pictures.finish(img("", pic(400, 300), **k)))).convert("RGBA")


plain = pic(400, 300)
check(bf_pictures.finish(img("", plain)) is not None and bf_pictures.finish(img("", plain)) == plain,
      "a picture without looks prints its own bytes, untouched")
a = finished(fade="bottom", fade_len=50)
check(a.getpixel((200, 10))[3] == 255 and 60 < a.getpixel((200, 225))[3] < 200 and a.getpixel((200, 299))[3] < 4,
      "fades at the bottom")
a = finished(fade="both", fade_len=40)
check(a.getpixel((200, 0))[3] < 4 and a.getpixel((200, 299))[3] < 4 and a.getpixel((200, 150))[3] == 255, "fades top and bottom")
a = finished(soft=20)
check(a.getpixel((0, 150))[3] < 4 and a.getpixel((200, 150))[3] == 255 and a.getpixel((399, 150))[3] < 4, "soft edges")
a = finished(corner=30)
check(a.getpixel((0, 0))[3] == 0 and a.getpixel((200, 0))[3] == 255, "rounded corners")
a = finished(oval=True)
check(a.getpixel((20, 20))[3] == 0 and a.getpixel((200, 150))[3] == 255, "oval")
a = finished(line="thick", line_color="#FF0000")
check(a.getpixel((1, 150))[:3] == (255, 0, 0) and a.getpixel((200, 150))[:3] != (255, 0, 0), "a line round it, in its colour")
a = finished(pale=60)
check(95 < a.getpixel((200, 150))[3] < 110, "paler")
a = finished(bw=True).getpixel((200, 290))
check(a[0] == a[1] == a[2], "black and white")
drawing = Image.new("RGB", (200, 100), "white")
ImageDraw.Draw(drawing).line([0, 50, 200, 50], fill="black", width=6)
bio = io.BytesIO()
drawing.save(bio, "PNG")
a = Image.open(io.BytesIO(bf_pictures.finish(img("", bio.getvalue(), clear=True))))
check(a.getpixel((100, 5))[3] == 0 and a.getpixel((100, 50))[3] == 255, "white becomes paper, the drawing stays")
big = bf_pictures.finish(img("", pic(5000, 3000, mode="JPEG"), pale=20), inches=4)
check(max(Image.open(io.BytesIO(big)).size) == 1200, "a big photo with looks is kept at 300 dots per inch")
check(bf_pictures.look(img("", fade_len="x"), "fade_len") == 40 and bf_pictures.look(img("", pale=500), "pale") == 95 and
      bf_pictures.look(img("", line_color="red"), "line_color") == "#000000", "values that make no sense aren't used")

# ---------------------------------------------------------------- without them; projects
print("== books without them, and projects ==")
b0, s0 = book(2, 12)
b0.chapters[0].blocks.insert(3, img(""))
b0.chapters[0].blocks.insert(7, img("full"))
_d, _l, raw_ = make(b0, s0)
check(b"bfpb" not in raw_, "a book without the new types is made without any of it")
_d, _l, raw_ = make(b, s)
check(b"bfpb" in raw_, "... and one with them uses it")
check(bf_design.project_format(b0) == 1 and bf_design.project_format(b) == 4, "project format 4 only when they are used")
p1 = os.path.join(TMP, "p.bookforge")
bf_edit.save_project(p1, b, s, "3.0.0")
again, _s = bf_edit.load_project(p1)
same = [(x.img_place, x.look, x.image == y.image) for c, d in zip(b.chapters, again.chapters) for x, y in zip(c.blocks, d.blocks)
        if x.kind == "image"]
check(all(z for _p, _l, z in same) and [x.look for c in b.chapters for x in c.blocks] ==
      [x.look for c in again.chapters for x in c.blocks], f"a project keeps all of it ({len(same)} pictures)")
bf_edit.save_project(p1, b0, s0, "3.0.0")
check('"look"' not in open(p1, encoding="utf-8").read(), "a project without them is written as before")

# ---------------------------------------------------------------- random books
n = int(os.environ.get("PICTURE_BOOKS") or 60)
print(f"== {n} random books ==")
KINDS = ["beside", "shape", "half", "spread", "opening", "facing", "tail", "ornament", "behind", "front", "page", "full", ""]
trouble = []
for seed in range(n):
    r = random.Random(seed)
    b2, s2 = book(r.randint(1, 4), r.randint(1, 26), r.choice([12, 40, 90, 200]),
                  chapter_start=r.choice(["New page", "Right-hand page", "Continuous"]), drop_cap=r.random() < .35,
                  running_heads=False, pn_position=r.choice(["Bottom center", "Top outside", "None"]))
    if r.random() < .25:
        s2.update(custom_w=4.25, custom_h=6.9, margin_inner=.6, margin_outer=.4)
    want, k = [], 0
    for c in b2.chapters:
        for blk in (Block("head", text="A heading"), Block("scene", text="* * *")):
            if r.random() < .3 and c.blocks:
                c.blocks.insert(r.randrange(len(c.blocks)), blk)
        for _ in range(r.choice([0, 1, 1, 2, 3, 6])):
            k += 1
            size, place = (300 + k * 3, r.choice([120, 300, 460]) + k), r.choice(KINDS)
            kw = {"half": dict(at=r.choice(["top", "bottom"]), edge=r.random() < .5),
                  "beside": dict(side=r.choice(["left", "right", "outside", "inside"])),
                  "facing": dict(edge=r.random() < .5),
                  "shape": dict(side=r.choice(["left", "right", "outside", "inside"]), oval=r.random() < .6),
                  "front": dict(x=float(r.randint(0, 70)), y=float(r.randint(0, 80)), w=float(r.randint(5, 60)))}.get(place, {})
            c.blocks.insert(r.randint(0, len(c.blocks)), img(place, pic(*size, seed=k), img_width=r.choice([0, 0, 30, 60, 100]),
                                                             align=r.choice(["", "left", "right"]), **kw))
            want.append((size, place))
    try:
        d2, l2, _x = make(b2, s2)
    except Exception as e:                                 # noqa: BLE001
        trouble.append((seed, type(e).__name__, str(e)[:80]))
        continue
    wrong = [(pl, sz) for sz, pl in want if len(pages_of(sz)) != (2 if pl == "spread" else 1)]
    wrong += [("not facing", pages_of(sz)) for sz, pl in want if pl == "spread" and len(pages_of(sz)) == 2 and
              (pages_of(sz)[0] % 2 or pages_of(sz)[1] != pages_of(sz)[0] + 1)]
    lost = lost_words(text_of(d2), b2)
    empty = [m[:60] for m in l2 if "nothing printed" in m or "couldn't" in m]
    if wrong or lost or empty:
        trouble.append((seed, wrong[:2], lost[:2], empty[:1]))
check(not trouble, f"every picture printed, every word once and in order, no empty page {trouble[:4]}")

# ---------------------------------------------------------------- the other formats
print("== e-book, web page, Word ==")
ep, ht, dx = (os.path.join(TMP, "o" + x) for x in (".epub", ".html", ".docx"))
bf_export.build_epub(b, s, ep)
bf_export.build_html(b, s, ht)
bf_export.build_docx(b, s, dx)
z = zipfile.ZipFile(ep)
ch = [z.read(x).decode("utf-8") for x in sorted(z.namelist()) if re.search(r"/ch\d+\.xhtml", x)]
import xml.dom.minidom                                     # noqa: E402
for t in ch:
    xml.dom.minidom.parseString(t.encode("utf-8"))
check(not lost_words(" ".join(ch), b), "e-book: every paragraph once and in order")
pics = sum(t.count("<img ") for t in ch)
check(pics == len(put) - 2 + 1, f"e-book: every picture (the frame left out, the section break's too): {pics}")
inner = [t[t.index("<body"):] for t in ch]
check(inner[2].index("<img ") < inner[2].index("Part Cedar") and inner[1].index("<img ") < inner[1].index("Part Birch"),
      "e-book: a picture facing or opening a chapter comes before its title")
check("float:right" in ch[0], "e-book: the text goes on beside a picture")
with open(ht, encoding="utf-8") as f:
    page = f.read()
check(not lost_words(re.sub("<style.*?</style>", "", page, flags=re.S), b) and page.count("<img ") == pics, "web page: the same")
import docx                                                # noqa: E402
D = docx.Document(dx)
check(not lost_words(" ".join(x.text for x in D.paragraphs), b), "Word: every paragraph once and in order")
body = D.element.xml
check(body.count("<wp:anchor") == 3 and body.count("<pic:pic") == pics, f"Word: every picture, three of them floating ({body.count('<wp:anchor')})")
z2 = bf_export.reflowed(b0)
check(z2 is b0, "a book without them goes to these formats as it is")

print("\n%d failure(s)" % len(FAILS))
for f in FAILS:
    print("  -", f)
sys.exit(1 if FAILS else 0)
