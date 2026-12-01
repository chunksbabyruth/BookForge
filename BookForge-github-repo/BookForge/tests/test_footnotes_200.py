"""Footnotes at the foot of the page in the print PDF (Phase 9; plain Python - run:
python tests/test_footnotes_200.py).

The footnotes of a Word file (and of a PDF rebuilt as a book) are kept as footnotes (Block.note). In the print PDF
each one is printed at the foot of the page its paragraph ends on, under a short rule, smaller than the text -
or, when that page has no room left, at the foot of the next page; a note longer than two fifths of a page
follows its paragraph instead. Checked: where the notes are, that they never overlap the text or the page
number, that every note is printed once, "After their paragraph" and projects from before 2.0 set as before,
the e-book / Word / web page unchanged, editing and saving keep a note a note, the preview is the print PDF,
and the fallback when the text flows around the page numbers. Nothing needs the internet.
"""
import copy
import os
import re
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, APP)
TMP = tempfile.mkdtemp(prefix="bf_fn_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"

import pdfplumber                                                     # noqa: E402
from docx import Document                                             # noqa: E402
from docx.oxml import parse_xml                                       # noqa: E402
from docx.oxml.ns import nsdecls                                      # noqa: E402

import bf_edit                                                        # noqa: E402
from bf_build import build_preview, run_build                         # noqa: E402
from bf_core import DEFAULTS, apply_info, load_book                   # noqa: E402

FAILS = []


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


W = "the quick brown fox jumps over the lazy dog while seven bookbinders measure margins and fold".split()


def make_docx(path, chapters=2, paras=14, every=2, long_note_at=()):
    """A Word file whose every `every`-th paragraph has a footnote ("Note n text ...")."""
    d = Document()
    n, notes = 0, []
    for c in range(1, chapters + 1):
        d.add_heading(f"Chapter {c}", level=1)
        for i in range(paras):
            p = d.add_paragraph(f"Paragraph {c}.{i} " + " ".join((W * 6)[: 40 + (i * 7) % 30]))
            if i % every == 0:
                n += 1
                p._p.append(parse_xml(f'<w:r {nsdecls("w")}><w:rPr><w:vertAlign w:val="superscript"/></w:rPr>'
                                      f'<w:footnoteReference w:id="{n}"/></w:r>'))
                p.add_run(f" and sentence {n} ends here.")
                notes.append((n, f"Note {n} text " + "with more words about the note " * (40 if n in long_note_at
                                                                                          else 2)))
    d.save(path)
    foot = (f'<w:footnotes {nsdecls("w")}><w:footnote w:type="separator" w:id="-1"><w:p><w:r><w:separator/></w:r>'
            '</w:p></w:footnote>' + "".join(
                f'<w:footnote w:id="{k}"><w:p><w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:footnoteRef/>'
                f'</w:r><w:r><w:t xml:space="preserve"> {b.strip()}</w:t></w:r></w:p></w:footnote>' for k, b in notes) +
            '</w:footnotes>')
    with zipfile.ZipFile(path) as z:
        items = {nm: z.read(nm) for nm in z.namelist()}
    items["word/footnotes.xml"] = foot.encode()
    items["[Content_Types].xml"] = items["[Content_Types].xml"].decode().replace(
        "</Types>", '<Override PartName="/word/footnotes.xml" ContentType="application/vnd.openxmlformats-'
        'officedocument.wordprocessingml.footnotes+xml"/></Types>').encode()
    items["word/_rels/document.xml.rels"] = items["word/_rels/document.xml.rels"].decode().replace(
        "</Relationships>", '<Relationship Id="rIdFn" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
        'relationships/footnotes" Target="footnotes.xml"/></Relationships>').encode()
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for nm, data in items.items():
            z.writestr(nm, data)
    return notes


SRC = os.path.join(TMP, "notes.docx")
NOTES = make_docx(SRC, long_note_at=(5,))


def settings(**kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="file", source_path=SRC,
             fmt_pdf=True, fmt_impose=False, toc=False, title_page=False, page_size="Custom", custom_w=5.5,
             custom_h=8.5)
    s.update(kw)
    return s


def build(s, book=None):
    logs = []
    book = book if book is not None else load_book(s, log=logs.append)
    _f, made, _n = run_build(apply_info(book, s), s, logs.append)
    return made, logs


def pages_of(pdf_path):
    """[(lines: [(top, bottom, size, text)], height)] per page (lines from pdfplumber's words)."""
    out = []
    with pdfplumber.open(pdf_path) as pdf:
        for pg in pdf.pages:
            rows = {}
            for c in pg.chars:
                if c["text"].strip():
                    rows.setdefault(round(c["bottom"]), []).append(c)
            lines = []
            for k in sorted(rows):
                cs = sorted(rows[k], key=lambda c: c["x0"])
                text = "".join(c["text"] for c in cs)
                lines.append((min(c["top"] for c in cs), max(c["bottom"] for c in cs),
                              sorted(c["size"] for c in cs)[len(cs) // 2], text))
            out.append((lines, pg.height, pg.lines))
    return out


# ---- 1. the notes of a Word file are footnotes
book = load_book(settings())
flagged = [b for ch in book.chapters for b in ch.blocks if b.kind == "para" and b.note]
check(len(flagged) == len(NOTES), f"the {len(NOTES)} Word footnotes are kept as footnotes ({len(flagged)})")

# ---- 2. at the foot of the page
s = settings()
made, logs = build(s)
pr = next(m for m in made if m.endswith("Print.pdf"))
pages = pages_of(pr)
body = max((ln[2] for lines, _h, _l in pages for ln in lines), key=lambda z: sum(
    1 for lines, _h, _l in pages for ln in lines if ln[2] == z))
where, marker_page, after, below, overlap, once = {}, {}, [], [], [], {}
for pi, (lines, height, rules) in enumerate(pages):
    small = [ln for ln in lines if ln[2] < body * 0.9 and not re.fullmatch(r"\d+", ln[3])]
    text = [ln for ln in lines if ln[2] >= body * 0.95 and not re.fullmatch(r"\d+", ln[3])]
    for ln in small:
        m = re.match(r"\d*Note(\d+)text", ln[3])
        if m:
            where[int(m.group(1))] = pi
            once[int(m.group(1))] = once.get(int(m.group(1)), 0) + 1
            if text and ln[0] < max(t[1] for t in text) - 0.5:
                below.append((pi + 1, m.group(1)))
    joined = "".join(ln[3] for ln in text).replace("-", "")
    for k, _b in NOTES:                     # (the page the note's paragraph ends on)
        if k not in marker_page and re.search(rf"sentence{k}(?!\d)", joined):
            marker_page[k] = pi if re.search(rf"sentence{k}endshere", joined) else pi + 1
    for a in small:
        for t in text:
            if a[0] < t[1] - 0.5 and a[1] > t[0] + 0.5:
                overlap.append((pi + 1, a[3][:12], t[3][:12]))
    num = [lines[-1]] if lines and re.fullmatch(r"\d+", lines[-1][3]) else []      # (the page number: lowest)
    if small and num and max(a[1] for a in small) > min(n[0] for n in num) + 0.5:
        overlap.append((pi + 1, "page number"))
short = [k for k, _b in NOTES if k != 5]
same = [k for k in short if where.get(k) == marker_page.get(k)]
nxt = [k for k in short if where.get(k) == (marker_page.get(k) or 0) + 1]
check(set(where) == set(short) and all(v == 1 for v in once.values()),
      f"every short note is printed once, in small type ({sorted(where)})")
check(len(same) + len(nxt) == len(short) and len(same) >= len(short) * 0.7,
      f"each note is at the foot of the page its paragraph ends on ({len(same)}), or of the next page when that "
      f"page is full ({len(nxt)})")
check(not below, f"the notes are below the page's text ({below[:3]})")
check(not overlap, f"no note overlaps the text or the page number ({overlap[:3]})")
rules = sum(1 for _l, _h, r in pages for ln in r if abs(ln["top"] - ln["bottom"]) < 1 and
            abs(ln["x1"] - ln["x0"] - 108) < 1)                # (1.5 in)
check(rules == len(set(where.values())), f"a short rule above the notes on each page that has some ({rules})")
check(any("Footnotes:" in m and "at the foot of the page" in m for m in logs), "the log says where they went")
txt = "".join(ln[3] for lines, _h, _l in pages for ln in lines)
check("Note5textwithmorewords" in txt.replace(" ", "") and
      any("longer than two fifths of a page follow their paragraph" in m for m in logs),
      "a note longer than two fifths of a page follows its paragraph (and the log says so)")
pv = build_preview(apply_info(load_book(s), s), s, lambda m: None)
check([[ln[3] for ln in lines] for lines, _h, _l in pages_of(pv["pdf"])] ==
      [[ln[3] for ln in lines] for lines, _h, _l in pages], "the preview is the print PDF")

# ---- 3. "After their paragraph", and projects from before 2.0: as before
made_a, _l = build(settings(fn_place="After their paragraph"))
old = load_book(settings())
for ch in old.chapters:
    for b in ch.blocks:
        b.note = ""                                   # (a book saved before 2.0 has no footnote marks)
made_o, _l = build(settings(), old)


def chars(p):
    with pdfplumber.open(p) as pdf:
        return [[(round(c["x0"], 1), round(c["top"], 1), c["text"]) for c in pg.chars] for pg in pdf.pages]


pa, po = (next(m for m in mm if m.endswith("Print.pdf")) for mm in (made_a, made_o))
check(chars(pa) == chars(po), "“After their paragraph” sets the notes as books before 2.0 did")

# ---- 4. other formats unchanged
made_x, _l = build(settings(fmt_epub=True, fmt_docx=True, fmt_html=True, fmt_txt=True, fmt_pdf=False))
html = open(next(m for m in made_x if m.endswith(".html")), encoding="utf-8").read()
check(html.index("Note 1 text") > html.index("sentence 1 ends here") and
      html.index("Note 1 text") < html.index("Paragraph 1.1 "),
      "the web page (and e-book, Word file) keep each note after its paragraph")

# ---- 5. editing and saving keep a note a note
paras = bf_edit.blocks_to_paras(book.chapters[0].blocks)
back = bf_edit.paras_to_blocks(paras)
check([b.note for b in back if b.note] == [b.note for b in book.chapters[0].blocks if b.note],
      "Book Editor keeps footnotes as footnotes")
proj = os.path.join(TMP, "notes.bookforge")
bf_edit.save_project(proj, book, settings(), "2.0.0")
b2, _s2 = bf_edit.load_project(proj)
check([b.note for ch in b2.chapters for b in ch.blocks if b.note] == [b.note for b in flagged],
      "saving and reopening the project keeps them")

# ---- 6. text flowing around the page numbers: notes after their paragraph
made_z, logs_z = build(settings(pn_position="Custom position", pn_custom_x=50, pn_custom_y=50,
                                pn_custom_wrap=True))
check(any("flows around the page numbers" in m and "follow their paragraph" in m for m in logs_z),
      "when the text flows around the page numbers, the notes follow their paragraph (and the log says why)")

# ---- 7. a PDF rebuilt as a book: its footnotes are footnotes too
from reportlab.pdfgen import canvas                                   # noqa: E402

PDF = os.path.join(TMP, "notes.pdf")
c = canvas.Canvas(PDF, pagesize=(432, 648))
c.setFont("Times-Bold", 16)
c.drawString(54, 560, "Chapter 1")
y = 530
for words, mark in (("Alpha paragraph line one has the first marker", "1"), ("and it carries on for a second line "
                                                                           "to the end of it.", ""),
                    ("Beta paragraph has another line of ordinary words", "2"), ("and it ends right here at last "
                                                                               "with nothing more.", "")):
    c.setFont("Times-Roman", 11)
    c.drawString(54, y, words)
    if mark:
        c.setFont("Times-Roman", 7)
        c.drawString(54.5 + c.stringWidth(words, "Times-Roman", 11), y + 4, mark)
    y -= 15
c.setLineWidth(0.5)
c.line(54, 120, 150, 120)
for yy, mark, words in ((108, "1", "The first note, short."), (97, "2", "The second note, also short.")):
    c.setFont("Times-Roman", 6)
    c.drawString(54, yy + 3, mark)
    c.setFont("Times-Roman", 8)
    c.drawString(60, yy, words)
c.setFont("Times-Roman", 9)
c.drawCentredString(216, 40, "1")
c.showPage()
c.save()
pb = load_book(settings(source_path=PDF, pdf_mode="Rebuild as an editable book"))
pnotes = [b for ch in pb.chapters for b in ch.blocks if b.note]
check([b.note for b in pnotes] == ["1", "2"] and "first note" in pnotes[0].text,
      f"a rebuilt PDF's footnotes are footnotes ({[b.note for b in pnotes]})")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
