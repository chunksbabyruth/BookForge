"""Checks for text colours from the source (BF-012; plain Python - run: python tests/test_source_colours.py).

With "Keep the source's formatting" ON, speakers' colours set by the source reach the printed book: inline styles,
class rules, AO3 work-skin rules (#workskin .speaker), colours set on a message box and passed on to its
paragraphs, nested spans (the inner colour wins). With it OFF the book's typography is exactly as before (no
colours). A site's own colours (a dark-mode page style, near-white text, body/p rules) never become printed
text colours. Colours survive the editor's project save / reopen and are the same in the preview and the PDF;
the Word document keeps them too. Synthetic pages only. Nothing needs the internet.
"""
import copy
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
TMP = tempfile.mkdtemp(prefix="bf_col_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["HOME"] = os.path.join(TMP, "home")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"
os.makedirs(os.environ["APPDATA"], exist_ok=True)

import pdfplumber                                                     # noqa: E402

import bf_edit                                                        # noqa: E402
from bf_build import build_preview, run_build                         # noqa: E402
from bf_core import DEFAULTS, apply_info, load_book, plain            # noqa: E402

FAILS = []
DIGEST = "Half Letter / Digest (5.5 x 8.5 in)"
RED, BLUE, GREEN, PURPLE = (0.8, 0.0, 0.0), (0.0, 0.0, 0.8), (0.0, 0.5, 0.0), (0.5, 0.0, 0.5)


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


SKIN = """<style type="text/css">
#workskin .ana { color: #cc0000; }
#workskin .ben { color: #0000cc; }
#workskin .msg.cleo { color: rgb(0, 128, 0); }
#workskin .thread p.dev { color: #800080; }
#workskin .faint { color: #fafafa; }
</style>"""
SITE = """<style>body { background: #111; color: #dddddd; } p { color: #d0d0d0; } .userstuff { color: #cfcfcf; }</style>"""


def page(body, skin=SKIN, site=SITE):
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Colours</title>{site}{skin}</head><body>
<div id="main" class="works-show"><div class="wrapper"><dl class="work meta group"><dt>Rating:</dt><dd>General Audiences</dd></dl></div>
<div id="workskin"><div class="preface group"><h2 class="title heading">Colours</h2><h3 class="byline heading"><a rel="author">A</a></h3></div>
<div id="chapters"><div class="chapter"><div class="chapter preface group"><h3 class="title">Chapter 1: Talk</h3></div>
<div class="userstuff module">{body}</div></div><div class="chapter"><div class="chapter preface group"><h3 class="title">Chapter 2: More</h3></div>
<div class="userstuff module"><p>Plain words in chapter two.</p></div></div></div></div></div></body></html>"""


BODY = """<p><span class="ana">Ana: are you there?</span></p>
<p><span class="ben">Ben: yes, here.</span> <span style="color:#cc0000">inline red</span> and plain.</p>
<div class="msg cleo"><p>Cleo writes in green.</p><p>Second green line with <span class="ben">blue Ben inside</span>.</p></div>
<div class="thread"><p class="dev">Dev in purple.</p><p>Thread line without colour.</p></div>
<p><span class="faint">Near-white words stay black.</span></p>
<div class="msg cleo">Loose green text in a box.</div>"""


def write(text):
    d = tempfile.mkdtemp(dir=TMP)
    p = os.path.join(d, "colours.html")
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    return p


def word_colours(pdf_path):
    """{word: set of colours} from the PDF (colours as rounded RGB tuples)."""
    out = {}
    with pdfplumber.open(pdf_path) as pdf:
        for pg in pdf.pages:
            for w in pg.extract_words(extra_attrs=["non_stroking_color"]):
                c = w["non_stroking_color"]
                c = tuple(round(float(x), 1) for x in c) if isinstance(c, (list, tuple)) and len(c) == 3 else \
                    ((0.0, 0.0, 0.0) if not c or (isinstance(c, (list, tuple)) and float(c[0]) == 0) else c)
                out.setdefault(w["text"].strip(".,:?!"), set()).add(c)
    return out


def coloured(wc, word, col):
    return col in wc.get(word, set())


src = write(page(BODY))
print("== 1. Keep the source's formatting ON")
s = settings(source_path=src, keep_format=True)
b = load_book(s)
prev = build_preview(apply_info(copy.deepcopy(b), dict(s)), dict(s), log=lambda m: None)
wc = word_colours(prev["pdf"])
check(coloured(wc, "Ana", RED) and coloured(wc, "there", RED), "an AO3 work-skin class (#workskin .ana): red")
check(coloured(wc, "Ben", BLUE) and coloured(wc, "inline", RED) and coloured(wc, "plain", (0.0, 0.0, 0.0)),
      "a second speaker blue, an inline style red, the rest of the line black")
check(coloured(wc, "Cleo", GREEN) and coloured(wc, "Second", GREEN) and coloured(wc, "Loose", GREEN),
      "a colour set on a message box passes to its paragraphs and its loose text (green)")
check(coloured(wc, "inside", BLUE) and not coloured(wc, "inside", GREEN), "a nested span: the inner colour wins (blue)")
check(coloured(wc, "Dev", PURPLE) and coloured(wc, "Thread", (0.0, 0.0, 0.0)),
      "a rule for paragraphs of a class inside a box (#workskin .thread p.dev): purple; its neighbour black")
check(coloured(wc, "Near-white", (0.0, 0.0, 0.0)) and coloured(wc, "Plain", (0.0, 0.0, 0.0)),
      "near-white source colours and the site's own grey (dark-mode) styles are never printed")
folder, made, _n = run_build(apply_info(copy.deepcopy(b), dict(s)), dict(s), log=lambda m: None)
pdf = [m for m in made if m.endswith(" - Print.pdf")][0]
check(word_colours(pdf) == wc, "the print PDF has the same colours as the preview")

print("== 2. Keep the source's formatting OFF: typography as before")
s_off = settings(source_path=src)
b_off = load_book(s_off)
wc_off = word_colours(build_preview(apply_info(copy.deepcopy(b_off), dict(s_off)), dict(s_off),
                                    log=lambda m: None)["pdf"])
check(all(cols == {(0.0, 0.0, 0.0)} for cols in wc_off.values()), "off: every word black (no source colours)")
check(not any("<font" in (x.text or "") for ch in b_off.chapters for x in ch.blocks),
      "off: no colour markup in the book at all")

print("== 3. Editor and projects")
proj = os.path.join(TMP, "colours.bookforge")
bf_edit.save_project(proj, b, s, "test")
b2, s2 = bf_edit.load_project(proj)
check([x.text for ch in b2.chapters for x in ch.blocks] == [x.text for ch in b.chapters for x in ch.blocks],
      "saved in a project and opened again: the same coloured text")
ch1 = b.chapters[0]
paras = bf_edit.blocks_to_paras(ch1.blocks) if hasattr(bf_edit, "blocks_to_paras") else None
if paras is not None:
    back = bf_edit.paras_to_blocks(paras)
    b3 = copy.deepcopy(b)
    b3.chapters[0].blocks = back
    wc3 = word_colours(build_preview(apply_info(b3, dict(s)), dict(s), log=lambda m: None)["pdf"])
    check([plain(x.text) for x in back] == [plain(x.text) for x in ch1.blocks] and wc3 == wc,
          "Book Editor's round trip keeps every word and its colour")
wc2 = word_colours(build_preview(apply_info(copy.deepcopy(b2), dict(s2)), dict(s2), log=lambda m: None)["pdf"])
check(wc2 == wc, "the reopened project prints the same colours")

print("== 4. Word document")
s_doc = settings(source_path=src, keep_format=True, fmt_pdf=False, fmt_docx=True)
folder, made, _n = run_build(apply_info(copy.deepcopy(b), dict(s_doc)), s_doc, log=lambda m: None)
import docx                                                            # noqa: E402
d = docx.Document([m for m in made if m.endswith(".docx")][0])
runs = {r.text.strip(): (str(r.font.color.rgb) if r.font.color is not None and r.font.color.type is not None
                         else "") for p in d.paragraphs for r in p.runs if r.text.strip()}
check(any("Ana" in k and v.upper() == "CC0000" for k, v in runs.items()) and
      any("Cleo" in k and v.upper() == "008000" for k, v in runs.items()),
      "the Word document keeps the speakers' colours")

print("== 5. A plain web page (not AO3) with its own class colours")
plainpage = """<html><head><style>.villain{color:#990000} .chat .hero{color:#000099} p{color:#eeeeee}</style></head>
<body><h1>T</h1><h2>Chapter 1</h2><p class="villain">The villain speaks.</p><div class="chat"><p><span class="hero">Hero answers.</span></p></div>
<h2>Chapter 2</h2><p>Narration.</p></body></html>"""
s3 = settings(source_path=write(plainpage), keep_format=True)
wc3 = word_colours(build_preview(apply_info(load_book(s3), dict(s3)), dict(s3), log=lambda m: None)["pdf"])
check(coloured(wc3, "villain", (0.6, 0.0, 0.0)) and coloured(wc3, "Hero", (0.0, 0.0, 0.6)) and
      coloured(wc3, "Narration", (0.0, 0.0, 0.0)),
      "class colours and colours of classes inside boxes are kept; a page-wide p colour isn't")

print("== 6. A page's own frame (a box around nearly all its text) is its normal look, not a look to keep")
framed = """<html><head><style>.content{color:#cccccc;font-family:Georgia;margin-left:220px;text-align:center}
.speaker{color:#aa0000} .aside{margin-left:40px}</style></head><body><div class="content"><h1>T</h1><h2>Chapter 1</h2>
<p>Ordinary narration in the site's frame, long enough to be most of the page's text, one.</p>
<p>Ordinary narration in the site's frame, long enough to be most of the page's text, two.</p>
<div class="speaker"><p>Red speaker line.</p></div><div class="aside"><p>Indented aside.</p></div>
Loose words in the frame.<h2>Chapter 2</h2><p>More narration, three.</p></div></body></html>"""
s4 = settings(source_path=write(framed), keep_format=True)
b4 = load_book(s4)
blocks4 = {plain(x.text or ""): x for ch in b4.chapters for x in ch.blocks}
narr = [x for k, x in blocks4.items() if k.startswith(("Ordinary", "More narration", "Loose words"))]
check(len(narr) == 4 and all("<font" not in x.text and not x.align and not x.indent for x in narr),
      "the frame's grey colour, font, centring and wide margin aren't put on the ordinary text")
sp = blocks4.get("Red speaker line.")
aside = blocks4.get("Indented aside.")
check(sp is not None and "#aa0000" in sp.text and aside is not None and aside.indent >= 1,
      "a speaker's box inside the frame keeps its colour, an indented box its indent")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
