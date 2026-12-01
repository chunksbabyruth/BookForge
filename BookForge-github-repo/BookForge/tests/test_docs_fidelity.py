"""Checks for Word, Markdown and plain-text sources (BF-018; plain Python - run: python tests/test_docs_fidelity.py).

Each format on its own, with what it can carry. Word: bold, italic, underline, strike, colour (with "Keep the
source's formatting"), superscript / subscript, text Word shows in capitals, Insert > Symbol characters (a warning
for symbols with no Unicode letter), line and page breaks, link text, footnotes (number as a superscript, the note
after its paragraph), endnotes (at the end), text boxes, lists, tables, headings, every Unicode letter. Markdown:
headings (# and underlined), emphasis (also ***both***, snake_case left alone), escapes, code, links, pictures on a
line of their own (with "Include pictures"), hard line breaks, quotes, lists, code blocks, tables, the simple HTML
tags, entities. Plain text: UTF-8 (with or without its mark), UTF-16 (Notepad's "Unicode", with or without its
mark), Windows Cyrillic / KOI8-R / Windows Greek / Windows Western code pages - and no styling made up (*stars*
stay stars). Then through the editor, a project, the preview, the print PDF and the e-book / Word / web / text
files. Synthetic files only. Nothing needs the internet.
"""
import copy
import os
import re
import sys
import tempfile
import zipfile

try:
    sys.stdout.reconfigure(errors="backslashreplace")     # (a Windows console can't show every letter printed)
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
TMP = tempfile.mkdtemp(prefix="bf_docs_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["HOME"] = os.path.join(TMP, "home")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"
os.makedirs(os.environ["APPDATA"], exist_ok=True)

import docx                                                           # noqa: E402
import pdfplumber                                                     # noqa: E402
from docx.enum.text import WD_BREAK                                   # noqa: E402
from docx.oxml import parse_xml                                       # noqa: E402
from docx.oxml.ns import nsdecls                                      # noqa: E402
from docx.shared import RGBColor                                      # noqa: E402
from PIL import Image                                                 # noqa: E402

import bf_edit                                                        # noqa: E402
from bf_build import build_preview, run_build                         # noqa: E402
from bf_core import DEFAULTS, apply_info, load_book, plain            # noqa: E402

FAILS = []
UNI = "Ελληνικά καλημέρα · Русский текст: Привет, мир · café naïve Øresund ß · 中文 · עברית · emoji 😀"


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


def settings(path, **kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="file", source_path=path,
             toc=False, title_page=False, fmt_pdf=True, fmt_impose=False, fmt_cover=False, fmt_epub=False,
             fmt_docx=False, fmt_html=False, fmt_txt=False)
    s.update(kw)
    return s


def read(path, log=None, **kw):
    return load_book(settings(path, **kw), log=(log.append if log is not None else None))


def texts(b):
    return [x.text or "" for ch in b.chapters for x in ch.blocks if x.kind != "image"]


def find(b, start):
    return next((t for t in texts(b) if plain(t).startswith(start)), None)


# ------------------------------------------------------------------------------------------------ Word
def make_docx(path):
    d = docx.Document()
    d.core_properties.title = "Word Fidelity"
    d.add_heading("Chapter One", level=1)
    p = d.add_paragraph("Plain, ")
    p.add_run("bold").bold = True
    p.add_run(", ")
    p.add_run("italic").italic = True
    p.add_run(", ")
    p.add_run("underlined").underline = True
    p.add_run(", ")
    r = p.add_run("struck")
    r.font.strike = True
    p.add_run(", ")
    r = p.add_run("red words")
    r.font.color.rgb = RGBColor(0xC0, 0, 0)
    p.add_run(", E = mc")
    r = p.add_run("2")
    r.font.superscript = True
    p.add_run(", H")
    r = p.add_run("2")
    r.font.subscript = True
    p.add_run("O, ")
    r = p.add_run("shown in capitals")
    r.font.all_caps = True
    p.add_run(".")
    p2 = d.add_paragraph("Symbols: arrow ")
    p2.add_run()._r.append(parse_xml(f'<w:sym {nsdecls("w")} w:font="Symbol" w:char="F0AE"/>'))
    p2.add_run(" alpha ")
    p2.add_run()._r.append(parse_xml(f'<w:sym {nsdecls("w")} w:font="Symbol" w:char="F061"/>'))
    p2.add_run(" check ")
    p2.add_run()._r.append(parse_xml(f'<w:sym {nsdecls("w")} w:font="Wingdings" w:char="F0FC"/>'))
    p2.add_run(" odd ")
    p2.add_run()._r.append(parse_xml(f'<w:sym {nsdecls("w")} w:font="Webdings" w:char="F021"/>'))
    p2.add_run(" end.")
    d.add_paragraph(UNI)
    p3 = d.add_paragraph("Line one")
    p3.add_run().add_break()
    p3.add_run("line two.")
    p4 = d.add_paragraph("A link to ")
    p4._p.append(parse_xml(f'<w:hyperlink {nsdecls("w", "r")} r:id="rIdX"><w:r><w:t>the example site</w:t></w:r>'
                           '</w:hyperlink>'))
    p4.add_run(" here.")
    p5 = d.add_paragraph("A sentence with a footnote")
    p5._p.append(parse_xml(f'<w:r {nsdecls("w")}><w:rPr><w:vertAlign w:val="superscript"/></w:rPr>'
                           '<w:footnoteReference w:id="1"/></w:r>'))
    p5.add_run(" and an endnote")
    p5._p.append(parse_xml(f'<w:r {nsdecls("w")}><w:rPr><w:vertAlign w:val="superscript"/></w:rPr>'
                           '<w:endnoteReference w:id="1"/></w:r>'))
    p5.add_run(" in it.")
    p6 = d.add_paragraph("Before the text box. ")
    p6._p.append(parse_xml(
        f'<w:r {nsdecls("w", "wp", "a")} xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
        'xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" xmlns:v="urn:schemas-microsoft-'
        'com:vml"><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing><wp:inline><wp:extent cx="2000000" '
        'cy="500000"/><wp:docPr id="5" name="Text Box 5"/><a:graphic><a:graphicData uri="http://schemas.microsoft.'
        'com/office/word/2010/wordprocessingShape"><wps:wsp><wps:cNvSpPr txBox="1"/><wps:spPr/><wps:txbx>'
        '<w:txbxContent><w:p><w:r><w:t>Words inside a text box.</w:t></w:r></w:p></w:txbxContent></wps:txbx>'
        '<wps:bodyPr/></wps:wsp></a:graphicData></a:graphic></wp:inline></w:drawing></mc:Choice><mc:Fallback>'
        '<w:pict><v:shape><v:textbox><w:txbxContent><w:p><w:r><w:t>Words inside a text box.</w:t></w:r></w:p>'
        '</w:txbxContent></v:textbox></v:shape></w:pict></mc:Fallback></mc:AlternateContent></w:r>'))
    p6.add_run("After the text box.")
    d.add_paragraph("First bullet", style="List Bullet")
    d.add_paragraph("First number", style="List Number")
    t = d.add_table(rows=1, cols=2)
    t.cell(0, 0).text, t.cell(0, 1).text = "Привет", "😀"
    p7 = d.add_paragraph("Before a page break.")
    p7.add_run().add_break(WD_BREAK.PAGE)
    p7.add_run("After the page break.")
    d.add_heading("Chapter Two", level=1)
    d.add_paragraph("Second chapter text.")
    d.save(path)
    foot = (f'<w:footnotes {nsdecls("w")}><w:footnote w:type="separator" w:id="-1"><w:p><w:r><w:separator/></w:r>'
            '</w:p></w:footnote><w:footnote w:id="1"><w:p><w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr>'
            '<w:footnoteRef/></w:r><w:r><w:t xml:space="preserve"> The footnote text, with </w:t></w:r><w:r><w:rPr>'
            '<w:i/></w:rPr><w:t>italics</w:t></w:r><w:r><w:t>.</w:t></w:r></w:p></w:footnote></w:footnotes>')
    end = (f'<w:endnotes {nsdecls("w")}><w:endnote w:id="1"><w:p><w:r><w:endnoteRef/></w:r><w:r>'
           '<w:t xml:space="preserve"> The endnote text.</w:t></w:r></w:p></w:endnote></w:endnotes>')
    with zipfile.ZipFile(path) as z:
        items = {n: z.read(n) for n in z.namelist()}
    items["word/footnotes.xml"], items["word/endnotes.xml"] = foot.encode(), end.encode()
    ct = items["[Content_Types].xml"].decode().replace(
        "</Types>", '<Override PartName="/word/footnotes.xml" ContentType="application/vnd.openxmlformats-'
        'officedocument.wordprocessingml.footnotes+xml"/><Override PartName="/word/endnotes.xml" ContentType='
        '"application/vnd.openxmlformats-officedocument.wordprocessingml.endnotes+xml"/></Types>')
    items["[Content_Types].xml"] = ct.encode()
    rels = items["word/_rels/document.xml.rels"].decode().replace(
        "</Relationships>", '<Relationship Id="rIdFn" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
        'relationships/footnotes" Target="footnotes.xml"/><Relationship Id="rIdEn" Type="http://schemas.'
        'openxmlformats.org/officeDocument/2006/relationships/endnotes" Target="endnotes.xml"/><Relationship '
        'Id="rIdX" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" '
        'Target="https://example.org/" TargetMode="External"/></Relationships>')
    items["word/_rels/document.xml.rels"] = rels.encode()
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, data in items.items():
            z.writestr(n, data)


DOCX = os.path.join(TMP, "fidelity.docx")
make_docx(DOCX)
print("== 1. Word")
for kw in ({}, {"keep_format": True}):
    log = []
    b = read(DOCX, log, **kw)
    first = find(b, "Plain") or ""
    check("<b>bold</b>" in first and "<i>italic</i>" in first and "<u>underlined</u>" in first and
          "<strike>struck</strike>" in first, f"{kw or 'standard'}: bold, italic, underline, strike")
    check(("#c00000" in first) == bool(kw), "... the colour only with the source's formatting kept")
    check("mc<super>2</super>" in first and "H<sub>2</sub>O" in first and "SHOWN IN CAPITALS" in first,
          "... superscript, subscript and text Word shows in capitals")
    sym = find(b, "Symbols") or ""
    check("arrow → alpha α check ✔ odd" in plain(sym) and
          any("WARNING" in m and "Webdings" in m for m in log),
          f"... Insert > Symbol characters become letters; one with no letter is named in a warning ({plain(sym)})")
    check(find(b, UNI[:10]) == UNI, "... every Unicode letter as written")
    check(find(b, "Line one") == "Line one<br/>line two.", "... a line break")
    check(plain(find(b, "A link") or "") == "A link to the example site here.", "... a link's words")
    allt = texts(b)
    k = next(i for i, t in enumerate(allt) if t.startswith("A sentence"))
    check("footnote<super>1</super>" in allt[k] and "endnote<super>i</super>" in allt[k] and
          allt[k + 1] == "<super>1</super> The footnote text, with <i>italics</i>." and
          allt[-1] == "<super>i</super> The endnote text.",
          "... a footnote: its number raised, its text (with its look) after the paragraph; an endnote at the end")
    k = next(i for i, t in enumerate(allt) if t.startswith("Before the text box"))
    check(allt[k + 1] == "Words inside a text box." and sum(t.count("inside a text box") for t in allt) == 1,
          "... a text box's words after its paragraph, once")
    check("Before a page break." in allt and "After the page break." in allt, "... a page break starts a new paragraph")
    items = [(x.bullet, x.text) for ch in b.chapters for x in ch.blocks if x.kind == "item"]
    check(items == [("•", "First bullet"), ("1.", "First number")] and "Привет 😀" in allt and
          [ch.title for ch in b.chapters] == ["Chapter One", "Chapter Two"],
          "... lists, a table row and chapters as before")

# ------------------------------------------------------------------------------------------------ Markdown
print("== 2. Markdown")
os.makedirs(os.path.join(TMP, "pics"))
Image.new("RGB", (40, 40), (220, 30, 30)).save(os.path.join(TMP, "pics", "dot.png"))
MD = "\n".join([
    "First Chapter", "=============", "",
    "Plain *italic* and **bold** and ***both*** and _under_ and ~~struck~~; snake_case_name and 2*3*4 stay.",
    "An escaped \\*star\\*, a [link](https://example.org/x) and `code *not italic*` and &eacute; and x<sup>2</sup>.",
    "A line with two trailing spaces  ", "breaks here.", "",
    "> A quoted paragraph", "> over two lines.", "",
    "![a red dot](pics/dot.png)", "",
    "![missing](pics/none.png)", "",
    "- bullet one", "- bullet two", "",
    "```", "code line one", "    indented code", "```", "",
    "| Name | Value |", "|------|-------|", "| alpha | 1 |", "",
    UNI, "",
    "A closing sentence.", "---", "", "After the break.", "",
    "Second Chapter", "==============", "",
    "Text of the second chapter.", "",
    "A Section", "---------", "",
    "Its text."])
MDP = os.path.join(TMP, "fidelity.md")
with open(MDP, "w", encoding="utf-8") as f:
    f.write(MD)
log = []
b = read(MDP, log, include_images=True)
allb = [(x.kind, x.text or "", x.lines) for ch in b.chapters for x in ch.blocks]
first = next(t for k, t, _l in allb if t.startswith("Plain"))
check([ch.title for ch in b.chapters] == ["First Chapter", "Second Chapter"] and
      ("head", "A Section", []) in allb, "underlined (setext) headings: === chapters, --- a heading inside")
check("<i>italic</i>" in first and "<b>bold</b>" in first and "<b><i>both</i></b>" in first and
      "<i>under</i>" in first and "<strike>struck</strike>" in first and "snake_case_name and 2*3*4" in first,
      "emphasis, also ***both***; snake_case and 2*3*4 left alone")
check("escaped *star*, a link and code *not italic* and é and x<super>2</super>." in first,
      "escapes, link words, code as written, entities, simple HTML tags")
check("spaces<br/>breaks here." in first, "two trailing spaces: a line break")
check(("quote", "A quoted paragraph over two lines.", []) in allb, "a quoted block is a quotation")
pics = [x for ch in b.chapters for x in ch.blocks if x.kind == "image"]
check(len(pics) == 1 and any("couldn't be included" in m and "none.png" in m for m in log) and
      any(t == "missing" for _k, t, _l in allb), "a picture on its own line comes in; a missing one is named "
                                                  "(its description stays)")
check([t for k, t, _l in allb if k == "item"] == ["bullet one", "bullet two"], "lists")
check(any(k == "verse" and lines == ["code line one", "&#160;" * 4 + "indented code"] for k, _t, lines in allb),
      "a code block keeps its lines and indents")
check(("para", "Name Value", []) in allb and ("para", "alpha 1", []) in allb, "a table: a line per row")
check(any(t == UNI for _k, t, _l in allb), "every Unicode letter")
check(any(k == "scene" for k, _t, _l in allb) and any(t == "A closing sentence." for _k, t, _l in allb),
      "a --- line under a sentence stays a section break")
log = []
b = read(MDP, log)
check(not any(x.kind == "image" for ch in b.chapters for x in ch.blocks) and
      any("has 2 picture(s)" in m for m in log), "pictures off: none, and a note says how many there are")

# ------------------------------------------------------------------------------------------------ text
print("== 3. Plain text")
TXT = f"Chapter 1\n\nThe first line.\n{UNI}\n“Curly” — dashes … ½ © € *not italic*.\n\nChapter 2\n\nEnd.\n"
cases = [("utf8", TXT.encode("utf-8"), None, TXT), ("utf8bom", TXT.encode("utf-8-sig"), None, TXT),
         ("utf16", TXT.encode("utf-16"), "UTF-16", TXT), ("utf16le_nobom", TXT.encode("utf-16-le"), "UTF-16", TXT),
         ("utf16be_nobom", TXT.encode("utf-16-be"), "UTF-16", TXT)]
RU = "Глава 1\n\nЭто текст на русском языке. Съешь же ещё этих мягких французских булок, да выпей чаю.\n"
GR = "Κεφάλαιο 1\n\nΚαλημέρα κόσμε, αυτό είναι ελληνικό κείμενο για τη δοκιμή.\n"
WE = "Chapter 1\n\nCafé crème, naïve façade, “quotes” – dashes … and € signs. Ærø.\n"
cases += [("cp1251", RU.encode("cp1251"), "cp1251", RU), ("koi8r", RU.encode("koi8_r"), "KOI8-R", RU),
          ("cp1253", GR.encode("cp1253"), "cp1253", GR), ("cp1252", WE.encode("cp1252"), "cp1252", WE)]
for name, data, enc, want in cases:
    p = os.path.join(TMP, name + ".txt")
    with open(p, "wb") as f:
        f.write(data)
    log = []
    b = read(p, log)
    got = " ".join([ch.title for ch in b.chapters] + [plain(t) for t in texts(b)])
    wanted = [w for w in re.findall(r"\w+", want) if not w.startswith(("Chapter", "Глава", "Κεφάλαιο"))]
    ok = all(w in got for w in wanted)
    said = any("isn't saved as UTF-8" in m and enc in m for m in log) if enc else \
        not any("isn't saved as UTF-8" in m for m in log)
    check(ok and said, f"{name}: every letter read right{f', the log says {enc}' if enc else ''}")
b = read(os.path.join(TMP, "utf8.txt"))
check(any("*not italic*" in t for t in texts(b)), "a text file gets no styling made up (*stars* stay stars)")

# ------------------------------------------------------------------------------------------------ outputs
print("== 4. Editor, project, preview, print PDF, other formats")
for path, kw in ((DOCX, {"keep_format": True}), (MDP, {"include_images": True}), (os.path.join(TMP, "utf16.txt"), {})):
    name = os.path.basename(path)
    s = settings(path, fmt_epub=True, fmt_docx=True, fmt_html=True, fmt_txt=True, **kw)
    b = load_book(s)
    ch = b.chapters[0]
    if hasattr(bf_edit, "blocks_to_paras"):
        back = bf_edit.paras_to_blocks(bf_edit.blocks_to_paras(ch.blocks))
        check([plain(x.text or "").split() for x in back if x.kind != "image"] ==
              [plain(x.text or "").split() for x in ch.blocks if x.kind != "image"] and
              sum((x.text or "").count("<super>") for x in back) == sum((x.text or "").count("<super>")
                                                                         for x in ch.blocks),
              f"{name}: Book Editor's round trip keeps the words and superscripts")
    proj = os.path.join(TMP, name + ".bookforge")
    bf_edit.save_project(proj, b, s, "test")
    b2, _s2 = bf_edit.load_project(proj)
    check(texts(b2) == texts(b), f"{name}: a saved project opens with the same text")
    prev = build_preview(apply_info(copy.deepcopy(b), dict(s)), dict(s), log=lambda m: None)
    said = []
    folder, made, _n = run_build(apply_info(copy.deepcopy(b), dict(s)), dict(s), log=said.append)
    with pdfplumber.open(prev["pdf"]) as pa, pdfplumber.open([m for m in made if m.endswith(" - Print.pdf")][0]) as pb:
        same = [p.extract_text() for p in pa.pages] == [p.extract_text() for p in pb.pages]
        ptext = " ".join(p.extract_text() or "" for p in pb.pages)
    check(same, f"{name}: the preview and the print PDF have the same pages")
    if any("aren't in any installed font" in m and ("\u041f" in m or "\u03ba" in m) for m in said):
        print(f"SKIP  {name}: Cyrillic / Greek printed (no installed font has them here; the log says so)")
    else:
        check("Привет" in ptext and "καλημέρα" in ptext, f"{name}: Cyrillic and Greek letters printed")
    outs = {}
    for m in made:
        if m.endswith(".epub"):
            with zipfile.ZipFile(m) as z:
                outs["epub"] = " ".join(z.read(n).decode("utf-8", "ignore") for n in z.namelist() if n.endswith("html"))
        elif m.endswith(".docx"):
            outs["docx"] = " ".join(p.text for p in docx.Document(m).paragraphs)
        elif m.endswith((".html", ".txt")):
            outs[m.rsplit(".", 1)[1]] = open(m, encoding="utf-8").read()
    check(all("Привет" in v and "καλημέρα" in v for v in outs.values()) and len(outs) == 4,
          f"{name}: the e-book, Word, web page and text file have the letters ({sorted(outs)})")
    if name.endswith(".docx"):
        check("<sup>" in outs["epub"] and "<sup>" in outs["html"] and "<sub>" in outs["epub"],
              f"{name}: the e-book and web page keep superscripts and subscripts")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
