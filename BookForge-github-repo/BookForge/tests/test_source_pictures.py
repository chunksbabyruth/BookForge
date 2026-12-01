"""Checks for pictures in web pages (BF-011; plain Python - run: python tests/test_source_pictures.py).

With "Include pictures" on (it stays off by default), a page's pictures are kept in the story's order - also
between the words of a paragraph: PNG, JPEG, WebP and GIF files next to the page (a "Save Page As, complete"
folder, URL-encoded names, file:// links) and pictures embedded in the page (data:). The print PDF uses one
still frame of an animated GIF - the first that shows something - while the e-book keeps the animation. A
picture that can't be included (missing file, on the internet, damaged) is named in a warning and never
downloaded. With the option off, a note says how many pictures there are. Pictures survive a project save and
reopen; the preview and the PDF have the same pictures in the same order. Nothing needs the internet (any use
of the network fails this test).
"""
import base64
import copy
import io
import os
import socket
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
TMP = tempfile.mkdtemp(prefix="bf_pic_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["HOME"] = os.path.join(TMP, "home")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"
os.makedirs(os.environ["APPDATA"], exist_ok=True)

NET = []

def _no_network(self, *a, **k):
    NET.append(a)
    raise OSError("network use is not allowed in this test")


socket.socket.connect = _no_network

import pdfplumber                                                     # noqa: E402
from PIL import Image                                                 # noqa: E402

import bf_edit                                                        # noqa: E402
import bf_pictures                                                    # noqa: E402
from bf_build import build_preview, run_build                         # noqa: E402
from bf_core import DEFAULTS, apply_info, load_book, plain            # noqa: E402

FAILS = []
DIGEST = "Half Letter / Digest (5.5 x 8.5 in)"


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


def settings(**kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="file", page_size=DIGEST,
             toc=False, title_page=False, fmt_pdf=True, fmt_impose=False, fmt_cover=False, fmt_epub=False,
             fmt_docx=False, fmt_html=False, fmt_txt=False)
    s.update(kw)
    return s


def picture(fmt, col, size=(80, 50)):
    b = io.BytesIO()
    Image.new("RGB", size, col).save(b, fmt)
    return b.getvalue()


def animated_gif():
    """Three frames: the first one empty (all white), then a red square, then a blue one."""
    frames = []
    for c in (None, (220, 20, 20), (20, 20, 220)):
        fr = Image.new("RGB", (60, 40), (255, 255, 255))
        if c:
            fr.paste(c, (15, 10, 45, 30))
        frames.append(fr)
    b = io.BytesIO()
    frames[0].save(b, "GIF", save_all=True, append_images=frames[1:], duration=200, loop=0)
    return b.getvalue()


d = tempfile.mkdtemp(dir=TMP)
files = os.path.join(d, "My Story_files")
os.makedirs(files)
open(os.path.join(files, "one.png"), "wb").write(picture("PNG", (200, 40, 40)))
open(os.path.join(files, "two photo.jpg"), "wb").write(picture("JPEG", (40, 160, 40)))
open(os.path.join(files, "three.webp"), "wb").write(picture("WEBP", (40, 40, 200)))
open(os.path.join(files, "four.gif"), "wb").write(animated_gif())
open(os.path.join(files, "broken.png"), "wb").write(b"not a picture")
EMBED = "data:image/png;base64," + base64.b64encode(picture("PNG", (240, 200, 0))).decode()
FILE_URL = "file:///" + os.path.join(files, "one.png").replace(os.sep, "/").lstrip("/")
HTML = f"""<html><head><title>My Story</title></head><body><h1>My Story</h1>
<h2>Chapter 1</h2>
<p>Before the first picture.</p>
<p><img src="My%20Story_files/one.png"></p>
<p>Words before <img src="My Story_files/two%20photo.jpg"> words after.</p>
<p><img src="My%20Story_files/three.webp"></p>
<h2>Chapter 2</h2>
<p><img src="My Story_files/four.gif"></p>
<p><img src="{EMBED}"></p>
<p><img src="{FILE_URL}"></p>
<p><img src="My Story_files/missing.png"></p>
<p><img src="https://example.com/remote.png"></p>
<p><img src="My Story_files/broken.png"></p>
<p>The end.</p>
</body></html>"""
src = os.path.join(d, "My Story.html")
with open(src, "w", encoding="utf-8") as f:
    f.write(HTML)


def seq(b):
    """The story in order: 'T:<words>' for text, 'P:<colour of the picture>' for pictures."""
    out = []
    for ch in b.chapters:
        for x in ch.blocks:
            if x.kind == "image":
                im = Image.open(io.BytesIO(bf_pictures.print_still(x.image))).convert("RGB")
                out.append("P:" + "%02x%02x%02x" % im.getpixel((im.width // 2, im.height // 2)))
            else:
                out.append("T:" + plain(x.text or ""))
    return out


def near(hexcol, rgb, tol=40):
    c = tuple(int(hexcol[i:i + 2], 16) for i in (0, 2, 4))
    return all(abs(a - b) <= tol for a, b in zip(c, rgb))


print("== 1. Include pictures on")
log = []
s = settings(source_path=src, include_images=True)
b = load_book(s, log=log.append)
sq = seq(b)
pics = [x for x in sq if x.startswith("P:")]
check(len(pics) == 6, f"six pictures are included: PNG, JPEG, WebP, GIF, embedded, file:// ({len(pics)})")
want_cols = [(200, 40, 40), (40, 160, 40), (40, 40, 200), (220, 20, 20), (240, 200, 0), (200, 40, 40)]
check([x[0] for x in sq] == ["T", "P", "T", "P", "T", "P", "P", "P", "P", "T"] and
      all(near(p[2:], c) for p, c in zip(pics, want_cols)),
      f"in the story's order, also between the words of a paragraph ({[x[:22] for x in sq]})")
check(sq[2] == "T:Words before" and sq[4] == "T:words after.", "the paragraph around the picture keeps its words")
gif = [x for ch in b.chapters for x in ch.blocks if x.kind == "image" and x.image[:4] == b"GIF8"]
check(len(gif) == 1 and bf_pictures.is_animated(gif[0].image),
      "the GIF is kept as it is (animated) in the book")
check(near(pics[3][2:], (220, 20, 20)), "the print still of the GIF is its first frame that shows something (red, "
                                        "not the empty first frame)")
webp = [x for ch in b.chapters for x in ch.blocks if x.kind == "image" and "three" in (x.image_name or "")]
check(webp and bf_pictures.kind(webp[0].image) in ("png", "jpg"), "WebP is turned into a picture every output can use")
warn = " ".join(m for m in log if "WARNING" in m)
check("missing.png" in warn and "remote.png" in warn and "never downloads" in warn and "broken.png" in warn,
      f"a warning names the missing, the internet and the damaged picture ({warn[:200]})")
check(not NET, f"nothing was fetched from the internet ({len(NET)} attempts)")

print("== 2. Preview, PDF, imposition, e-book")
prev = build_preview(apply_info(copy.deepcopy(b), dict(s)), dict(s), log=lambda m: None)
with pdfplumber.open(prev["pdf"]) as pdf:
    pdf_pics = sum(len(pg.images) for pg in pdf.pages)
s_all = settings(source_path=src, include_images=True, fmt_epub=True, fmt_impose=True)
folder, made, _n = run_build(apply_info(copy.deepcopy(b), dict(s_all)), s_all, log=(blog := []).append)
printed = [m for m in made if m.endswith(" - Print.pdf")][0]
with pdfplumber.open(printed) as pdf:
    print_pics = sum(len(pg.images) for pg in pdf.pages)
check(pdf_pics == 6 and print_pics == 6, f"six pictures in the preview and in the print PDF ({pdf_pics}, {print_pics})")
check(any("animated picture" in m for m in blog), "the log says the GIF prints one still frame")
ep = [m for m in made if m.endswith(".epub")][0]
with zipfile.ZipFile(ep) as z:
    gifs = [n for n in z.namelist() if n.lower().endswith(".gif")]
    anim = gifs and bf_pictures.is_animated(z.read(gifs[0]))
check(anim, "the EPUB keeps the GIF animated")

print("== 3. Include pictures off (the standard)")
log = []
b_off = load_book(settings(source_path=src), log=log.append)
check(not any(x.kind == "image" for ch in b_off.chapters for x in ch.blocks) and
      any("has 9 picture(s)" in m and "Include pictures" in m for m in log),
      f"no pictures, and a note says how many there are and where to turn them on ({log[-1:]})")
check(seq(b_off) == ["T:Before the first picture.", "T:Words before words after.", "T:The end."],
      f"the text is as before - the paragraph around a picture stays one paragraph ({seq(b_off)})")

print("== 4. Projects")
proj = os.path.join(TMP, "pics.bookforge")
bf_edit.save_project(proj, b, s, "test")
b2, _s2 = bf_edit.load_project(proj)
check(seq(b2) == seq(b) and [x.image for ch in b2.chapters for x in ch.blocks if x.kind == "image"] ==
      [x.image for ch in b.chapters for x in ch.blocks if x.kind == "image"],
      "saved in a project and opened again: the same pictures, bytes and order")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
