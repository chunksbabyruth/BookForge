"""Checks for author's notes collected at the end of the book (BF-008; plain Python - run:
python tests/test_notes_appendix.py).

"Author's notes" keeps its three choices exactly as before (Set apart - the standard -, Keep as written, Leave
out) and gets a fourth, "Collect at the end of the book": the chapters then print without their notes, and an
"Author's Notes" section after THE END has every chapter's notes, in book order, each under its chapter's name,
with their labels, text and formatting, each note once (AO3's "See the end of the chapter" pointers aren't
needed there). The section has an entry in the contents with its page, which Edit contents can rename or hide.
Chapters left out leave their notes out. The e-book, Word, web page and text files do the same; the preview and
the PDF have the same pages; projects keep the choice. Synthetic AO3 download only. Nothing needs the internet.
"""
import copy
import os
import re
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
TMP = tempfile.mkdtemp(prefix="bf_notes_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["HOME"] = os.path.join(TMP, "home")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"
os.makedirs(os.environ["APPDATA"], exist_ok=True)

import pdfplumber                                                     # noqa: E402

import bf_edit                                                        # noqa: E402
import bf_matter                                                      # noqa: E402
from bf_build import build_preview, run_build                         # noqa: E402
from bf_core import DEFAULTS, apply_info, load_book                   # noqa: E402

FAILS = []
DIGEST = "Half Letter / Digest (5.5 x 8.5 in)"
NOTES = ["Opening note one", "Closing note one", "Opening note three", "The work's end note"]
SEE = "See the end of the chapter"


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


def settings(**kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="file", page_size=DIGEST,
             toc=True, title_page=False, the_end=True, fmt_pdf=True, fmt_impose=False, fmt_cover=False, fmt_epub=False,
             fmt_docx=False, fmt_html=False, fmt_txt=False)
    s.update(kw)
    return s


def chapter(n, title, start="", end=""):
    pre = (f'<p>Chapter Notes</p><blockquote class="userstuff"><p>{start}</p></blockquote>' +
           (f'<p>(See the end of the chapter for <a href="#chapter_{n}_endnotes">more notes</a>)</p>' if end else "")
           ) if start else ""
    post = (f'<div class="endnotes" id="chapter_{n}_endnotes"><p>Chapter End Notes</p>'
            f'<blockquote class="userstuff"><p>{end}</p></blockquote></div>') if end else ""
    body = "".join(f"<p>Chapter {n} story paragraph {i} about the lighthouse keeper and the long winter.</p>"
                   for i in range(1, 6))
    return (f'<div class="meta group"><h2 class="heading">Chapter {n}: {title}</h2>{pre}</div>'
            f'<div class="userstuff">{body}</div>{post}')


HTML = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><title>Lamp Notes</title></head><body>
<div id="preface"><p class="message"><b>Lamp Notes</b></p><div class="meta"><dl class="tags"><dt>Rating:</dt>
<dd>General Audiences</dd><dt>Fandom:</dt><dd>Original Work</dd><dt>Stats:</dt><dd>Published: 2026-01-02 Words: 999
Chapters: 3/3</dd></dl><h1>Lamp Notes</h1><div class="byline">by <a rel="author" href="#">Example Author</a></div>
</div></div>
<div id="chapters" class="userstuff">{chapter(1, "Dusk", "Opening note one <i>in italics</i>.", "Closing note one.")}
{chapter(2, "Night")}{chapter(3, "Dawn", "Opening note three.")}</div>
<div id="afterword"><p class="message">End Notes</p><blockquote class="userstuff"><p>The work's end note.</p></blockquote>
<p class="message">Please <a href="#">drop by the Archive and comment</a> to let the creator know if you enjoyed their
work!</p></div></body></html>"""
d = tempfile.mkdtemp(dir=TMP)
SRC = os.path.join(d, "Lamp Notes.html")
with open(SRC, "w", encoding="utf-8") as f:
    f.write(HTML)


def pages(pdf_path):
    with pdfplumber.open(pdf_path) as pdf:
        return [" ".join((pg.extract_text() or "").split()) for pg in pdf.pages]


def preview(b, s):
    return build_preview(apply_info(copy.deepcopy(b), dict(s)), dict(s), log=lambda m: None)["pdf"]


def where(pgs, text):
    return [i for i, t in enumerate(pgs) if text in t]


def body_pages(pgs):
    """The pages of the chapters (from the first chapter heading to THE END)."""
    a = where(pgs, "Chapter 1 story paragraph 1")[0]
    z = where(pgs, "THE END")[0]
    return pgs[a:z + 1]


B = load_book(settings(source_path=SRC))
check([sum(x.kind == "anote" for x in ch.blocks) for ch in B.chapters] == [3, 0, 2],
      "the AO3 download's chapter notes are read as author's notes (as before)")

print("== 1. The three choices as before")
for mode in ("Set apart (smaller, indented)", "Keep as written"):
    s = settings(source_path=SRC, an_mode=mode)
    pgs = pages(preview(B, s))
    body = " ".join(body_pages(pgs))
    check(all(body.count(n) == 1 for n in NOTES) and not where(pgs, "Author's Notes") and
          bf_matter.notes_appendix(B, s) is None,
          f"{mode}: every note once, in its chapter; no notes section")
s = settings(source_path=SRC, an_mode="Leave out")
pgs = pages(preview(B, s))
check(not any(n in " ".join(pgs) for n in NOTES) and not where(pgs, "Author's Notes"),
      "Leave out: no notes anywhere")
check(DEFAULTS["an_mode"] == "Set apart (smaller, indented)", "the standard choice is unchanged (Set apart)")

print("== 2. Collect at the end of the book")
s = settings(source_path=SRC, an_mode=bf_matter.AN_COLLECT)
prev_pdf = preview(B, s)
pgs = pages(prev_pdf)
body = " ".join(body_pages(pgs))
check(not any(n in body for n in NOTES) and SEE not in body and "Chapter 3 story paragraph 5" in body,
      "the chapters print without their notes, story text complete")
ap = where(pgs, "Author's Notes")
end = where(pgs, "THE END")[0]
check(len(ap) == 2 and ap[0] < where(pgs, "Chapter 1: Dusk")[-1] and ap[1] > end,
      f"an Author's Notes section after THE END (and its entry in the contents) {ap} > {end}")
tail = " ".join(pgs[ap[1]:])
order = [tail.find(x) for x in ("Author's Notes", "Chapter 1: Dusk", "Chapter Notes", "Opening note one",
                                "Chapter End Notes", "Closing note one", "Chapter 3: Dawn", "Opening note three",
                                "End Notes The work's", "The work's end note")]
check(all(i >= 0 for i in order) and order == sorted(order),
      "notes in book order, under their chapters' names, with their labels")
check(all(tail.count(n) == 1 for n in NOTES) and all(" ".join(pgs).count(n) == 1 for n in NOTES),
      "each note printed once in the whole book")
check("Chapter 2: Night" not in tail and SEE not in tail,
      "a chapter without notes isn't listed; AO3's 'see the end' pointer isn't needed there")
toc = pgs[ap[0]]
m = re.search(r"Author's Notes\W*(\d+)", toc)
printed_no = re.findall(r"(?:^|\s)(\d+)(?:\s|$)", pgs[ap[1]])
check(m is not None and m.group(1) in printed_no,
      f"the contents entry has the section's page number ({m.group(1) if m else None} vs {printed_no})")
blocks = bf_matter.notes_appendix(B, s)[1]
check(any("<i>in italics</i>" in (x.text or "") for x in blocks), "the notes keep their formatting (italics)")

folder, made, _n = run_build(apply_info(copy.deepcopy(B), dict(s)), dict(s, fmt_impose=True), log=lambda m: None)
printed = [m for m in made if m.endswith(" - Print.pdf")][0]
check(pages(printed) == pgs, "the print PDF has the same pages as the preview")

pgs_ne = pages(preview(B, dict(s, the_end=False)))
ap_ne = where(pgs_ne, "Author's Notes")
check(len(ap_ne) == 2 and ap_ne[1] > where(pgs_ne, "Chapter 3 story paragraph 5")[0] and
      not where(pgs_ne, "THE END"), "without THE END: the section follows the last chapter")

print("== 3. Edit contents and chapters left out")
b2 = copy.deepcopy(B)
b2.toc = [{"uid": bf_matter.NOTES_APPENDIX_UID, "title": "Notes from the Author", "show": True}]
pgs2 = pages(preview(b2, s))
check("Notes from the Author" in pgs2[0] and "Author's Notes" not in pgs2[0],
      "Edit contents can rename the section's entry")
b2.toc = [{"uid": bf_matter.NOTES_APPENDIX_UID, "show": False}]
pgs3 = pages(preview(b2, s))
check(len(where(pgs3, "Author's Notes")) == 1 and where(pgs3, "Author's Notes")[0] > where(pgs3, "THE END")[0],
      "... or hide it (the section itself still prints)")
b3 = copy.deepcopy(B)
b3.chapters[0].include = False
tail3 = " ".join(pages(preview(b3, s))[where(pages(preview(b3, s)), "THE END")[0]:])
check("Opening note one" not in tail3 and "Opening note three" in tail3, "a chapter left out leaves its notes out")
b4 = copy.deepcopy(B)
for ch in b4.chapters:
    ch.blocks = [x for x in ch.blocks if x.kind != "anote"]
check(bf_matter.notes_appendix(b4, s) is None and not where(pages(preview(b4, s)), "Author's Notes"),
      "a book without notes: no empty section")

print("== 4. E-book, Word, web page, text")
s_all = dict(s, fmt_pdf=False, fmt_epub=True, fmt_docx=True, fmt_html=True, fmt_txt=True,
             out_dir=tempfile.mkdtemp(dir=TMP))
folder, made, _n = run_build(apply_info(copy.deepcopy(B), dict(s_all)), s_all, log=lambda m: None)


def text_of(path):
    if path.endswith(".epub"):
        with zipfile.ZipFile(path) as z:
            names = [n for n in z.namelist() if n.endswith((".xhtml", ".html")) and "nav" not in n]
            spine = re.findall(r'idref="([^"]+)"', z.read([n for n in z.namelist() if n.endswith(".opf")][0])
                               .decode())
            opf = z.read([n for n in z.namelist() if n.endswith(".opf")][0]).decode()
            href = dict(re.findall(r'<item[^>]*id="([^"]+)"[^>]*href="([^"]+)"', opf))
            order = [n for i in spine for n in names if n.endswith(href.get(i, "\0"))]
            return " ".join(re.sub(r"<[^>]+>", " ", z.read(n).decode()) for n in order).replace("&#x27;", "'")\
                .replace("&#39;", "'").replace("&rsquo;", "’")
    if path.endswith(".docx"):
        import docx
        return " ".join(p.text for p in docx.Document(path).paragraphs)
    raw = open(path, encoding="utf-8").read()
    return re.sub(r"<[^>]+>", " ", raw).replace("&#x27;", "'").replace("&#39;", "'") if path.endswith(".html") \
        else raw


for ext in (".epub", ".docx", ".html", ".txt"):
    f = [m for m in made if m.endswith(ext)]
    t = " ".join(text_of(f[0]).replace("’", "'").split()) if f else ""
    head = t.rfind("Author's Notes")
    ok = f and head > t.find("Chapter 3 story paragraph 5") > 0 and all(t.count(n) == 1 for n in NOTES) and \
        all(t.find(n) > head for n in NOTES) and t.find("Opening note one") < t.find("Opening note three")
    check(bool(ok), f"{ext}: the notes once, at the end, in order")
with zipfile.ZipFile([m for m in made if m.endswith(".epub")][0]) as z:
    nav = z.read([n for n in z.namelist() if n.endswith("nav.xhtml")][0]).decode()
txt = open([m for m in made if m.endswith(".txt")][0], encoding="utf-8").read()
htm = open([m for m in made if m.endswith(".html")][0], encoding="utf-8").read()
check('href="authornotes.xhtml">Author' in nav and txt.find("Author's Notes") < txt.find("Chapter 1 story") and
      'href="#authornotes"' in htm, "their contents list the section too")
b6 = copy.deepcopy(B)
b6.toc = [{"uid": bf_matter.NOTES_APPENDIX_UID, "title": "Notes from the Author", "show": True}]
s6 = dict(s_all, out_dir=tempfile.mkdtemp(dir=TMP))
folder, made6, _n = run_build(apply_info(copy.deepcopy(b6), dict(s6)), s6, log=lambda m: None)
with zipfile.ZipFile([m for m in made6 if m.endswith(".epub")][0]) as z:
    nav6 = z.read([n for n in z.namelist() if n.endswith("nav.xhtml")][0]).decode()
txt6 = open([m for m in made6 if m.endswith(".txt")][0], encoding="utf-8").read()
b6.toc = [{"uid": bf_matter.NOTES_APPENDIX_UID, "show": False}]
s7 = dict(s_all, out_dir=tempfile.mkdtemp(dir=TMP))
folder, made7, _n = run_build(apply_info(copy.deepcopy(b6), dict(s7)), s7, log=lambda m: None)
with zipfile.ZipFile([m for m in made7 if m.endswith(".epub")][0]) as z:
    nav7 = z.read([n for n in z.namelist() if n.endswith("nav.xhtml")][0]).decode()
    has_section = any(n.endswith("authornotes.xhtml") for n in z.namelist())
check("Notes from the Author" in nav6 and "Notes from the Author" in txt6 and "authornotes" not in nav7 and
      has_section, "... following Edit contents (renamed, or hidden while the section stays)")
s_set = dict(s_all, an_mode="Set apart (smaller, indented)", out_dir=tempfile.mkdtemp(dir=TMP))
folder, made2, _n = run_build(apply_info(copy.deepcopy(B), dict(s_set)), s_set, log=lambda m: None)
txt = open([m for m in made2 if m.endswith(".txt")][0], encoding="utf-8").read()
check("Author's Notes" not in txt and txt.find("Opening note one") < txt.find("Chapter 1 story paragraph 1"),
      "Set apart: the text file has the notes in their chapters (as before)")

print("== 5. Projects")
proj = os.path.join(TMP, "notes.bookforge")
bf_edit.save_project(proj, B, s, "test")
b5, s5 = bf_edit.load_project(proj)
check(s5.get("an_mode") == bf_matter.AN_COLLECT and pages(preview(b5, s5)) == pgs,
      "saved in a project and opened again: the choice is kept, the same pages")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
