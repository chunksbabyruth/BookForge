"""UI redesign, Phase 7 (Page Design): every page-design setting gives exactly the book BookForge 2.0.0 gave.

Each case is done through the window's own controls (the control bound to the setting: a check box is clicked, a
list is chosen from, a number box is typed in, the hyphenation dictionary is typed in its box), My fonts (a family
of font files added as the My fonts window adds it), a typography preset (saved, then applied) and saving and
opening a project. Each case's printed book (Print PDF) is then compared with the record made by running the same
cases in the 2.0.0 window (tests/fixtures_ui/layout_expected_2.0.0.json):
- the number of pages, every page's size, and every page's text in order (page numbers and running heads included);
- how every page is drawn (each page's drawing instructions: fonts, sizes, places, rules, pictures);
- the settings the case leaves, and what BookForge said (a warning, a reason it couldn't make the book).

The cases (on a book with two parts, five chapters, sub-headings, a chapter opening with a quote, section breaks,
a poem, long words, emoji, Greek and Chinese letters; and a Word file with footnotes):
- every book page size in the list, and custom sizes (small, large, wide, out of range);
- margins (narrow, wide, uneven, too big for the page);
- fonts: body, headings and drop cap fonts from those included, the built-in fonts, a My fonts family; bold titles;
- size, line spacing, paragraph indent and space, alignment, the first paragraph's indent, poems;
- chapters: where they start, every number line, title case, title and sub-heading sizes, the ornament, every
  section-break symbol, drop caps (heights, fonts, every way of treating an opening quote);
- page numbers: every position, a custom position (in a margin, over the text, the text flowing around it),
  every style, every numeral kind (Roman, digit pictures, whole-number pictures), numbering, the three Hide boxes,
  running headers;
- titles: title page, chapter and part titles' alignment, position and size;
- hyphenation: off, several languages, the shortest word, short last lines, your own dictionary;
- fonts for missing characters, every emoji choice, both footnote places;
- a typography preset saved and applied; a project saved and opened again.

(2.5.0) Five cases had an empty page in 2.0.0 - a chapter's last paragraph ending within its space after of the
bottom - which 2.5.0 no longer prints: they are compared with tests/fixtures_ui/layout_changes_2.5.0.json.

Then the new screen's own checks: every setting's control is on the step with 2.0.0's kinds, choices (in order),
number ranges and steps (compared with tests/fixtures_ui/layout_controls_2.0.0.json) and defaults; the eight
sections in order, Guided / Advanced, the section buttons; the size tiles, Custom's boxes, every size's exact
trimmed size and note, the text area and the page count; Page preview (a Sample before a preview, then the exact
pages - chapter opening, text page, title page - the arrows, Spread, Out of date); Apply typography preset asking
first; the other theme; narrow and short windows.

One line isn't 2.0.0's any more (2026-12-28): the title page of the two footnote cases has no author. It said "python-docx", the name of the
program that made the Word file; nothing else on their pages changed.

Run:    python tests/test_ui_layout.py                      (needs a display; skips without one)
Record: python tests/test_ui_layout.py --app DIR --record OUT.json   (DIR: a BookForge 2.0.0 copy)
        (--keep DIR also keeps some of the PDFs, for pictures of the pages)"""
import hashlib
import json
import os
import re
import shutil
import sys
try:
    sys.stdout.reconfigure(errors="backslashreplace")     # (a Windows console can't show every letter printed)
except Exception:
    pass
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ARGS = sys.argv[1:]
APP_DIR = ARGS[ARGS.index("--app") + 1] if "--app" in ARGS else ROOT
RECORD = ARGS[ARGS.index("--record") + 1] if "--record" in ARGS else None
KEEP = ARGS[ARGS.index("--keep") + 1] if "--keep" in ARGS else None
sys.path.insert(0, APP_DIR)
TMP = tempfile.mkdtemp(prefix="bf_layout_")
TMP_FORMS = sorted({TMP, os.path.realpath(TMP), os.path.abspath(TMP)}, key=len, reverse=True)


def at_tmp(t):
    """The test folder as <TMP>, and its paths with / on every system (the 2.0.0 records were made on Linux)."""
    for d in TMP_FORMS:
        t = t.replace(d, "<TMP>")
    return re.sub(r"<TMP>[^\n\"'|]*", lambda m: m.group(0).replace("\\", "/"), t)


os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
EXPECTED = os.path.join(HERE, "fixtures_ui", "layout_expected_2.0.0.json")
FAILS = []


def check(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg, flush=True)
    if not ok:
        FAILS.append(msg)


try:
    import tkinter as tk
    r = tk.Tk()
    r.destroy()
except Exception as e:
    print(f"SKIP  no display ({e})\n\n0 failure(s)")
    sys.exit(0)

from tkinter import filedialog, messagebox  # noqa: E402
import BookForge as BF      # noqa: E402
# (UI Phase 11: Generate asks before it replaces earlier files; these builds replace their own, as
#  before - tests/test_output_overwrite.py checks the question)
BF.App._ask_replace = lambda self, paths, folder: "replace"
import bf_theme as th       # noqa: E402
from pypdf import PdfReader  # noqa: E402
import logging  # noqa: E402
logging.getLogger("pypdf").setLevel(logging.ERROR)   # (its notes about the emoji's hidden text, not ours to fix)

# ---------------------------------------------------------------- the books
FILES = os.path.join(TMP, "files")
os.makedirs(FILES)
WORDS = ("the keeper walked along the harbour wall and counted every lamp before the storm came in from the grey sea "
         "while the gulls cried over the boats and an extraordinarily characteristic incomprehensibility of the "
         "weather kept the responsibilities of the night watch").split()


def para(n, k=70, end="."):
    return " ".join(WORDS[(n * 7 + i * 3) % len(WORDS)] for i in range(k)).capitalize() + end


def chapter(n, title, quote=False, extra=""):
    first = (f"<p>“{para(n, 12, '')},” said the keeper. {para(n + 1, 50)}</p>" if quote else
             f"<p>{para(n, 80)}</p>")
    return (f"<h2>Chapter {n}: {title}</h2>{first}" + "".join(f"<p>{para(n * 10 + i)}</p>" for i in range(3)) +
            f"<h3>The {title} at Night</h3>" + "".join(f"<p>{para(n * 20 + i, 60)} It was so.</p>" for i in range(2)) +
            "<hr/>" + f"<p>{para(n * 30, 90)}</p>" + extra + f"<p>{para(n * 40, 40)} At last a.</p>")


POEM = ('<div class="poem"><p>The lamp is lit upon the hill,<br/>the boats come home and all is still,<br/>'
        'the gulls are gone, the wind is low,<br/>and only keepers watch the glow.</p></div>')
ODD = ("<p>Emoji on the shelf: the lamp \U0001F525 and the boat ⛵ and a family \U0001F468‍\U0001F469"
       "‍\U0001F467 under a flag \U0001F1EC\U0001F1E7. Greek: Ὁ λύχνος. "
       "Chinese: 灯台.</p>")
BOOK = os.path.join(FILES, "The Salt Road.html")
with open(BOOK, "w", encoding="utf-8") as f:
    f.write('<html><head><meta charset="utf-8"><title>The Salt Road</title><meta name="author" content="A. Tester">'
            "</head><body><h1>Part One: The Coast</h1>" + chapter(1, "Harbour", quote=True, extra=POEM) +
            chapter(2, "Lamp") + chapter(3, "Storm", extra=ODD) + "<h1>Part Two: Inland</h1>" +
            chapter(4, "Road", quote=True) + chapter(5, "Inn") + "</body></html>")


def make_docx(path):
    """A Word file with footnotes (as tests/test_footnotes_200.py makes it)."""
    import zipfile
    from docx import Document
    from docx.oxml import parse_xml
    from docx.oxml.ns import nsdecls
    d = Document()
    n, notes = 0, []
    for c in range(1, 3):
        d.add_heading(f"Chapter {c}", level=1)
        for i in range(8):
            p = d.add_paragraph(para(c * 9 + i, 50))
            if i % 2 == 0:
                n += 1
                p._p.append(parse_xml(f'<w:r {nsdecls("w")}><w:rPr><w:vertAlign w:val="superscript"/></w:rPr>'
                                      f'<w:footnoteReference w:id="{n}"/></w:r>'))
                p.add_run(f" and sentence {n} ends here.")
                notes.append((n, f"Note {n}: " + para(n, 20)))
    d.save(path)
    foot = (f'<w:footnotes {nsdecls("w")}><w:footnote w:type="separator" w:id="-1"><w:p><w:r><w:separator/></w:r>'
            '</w:p></w:footnote>' + "".join(
                f'<w:footnote w:id="{k}"><w:p><w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:footnoteRef/>'
                f'</w:r><w:r><w:t xml:space="preserve"> {b}</w:t></w:r></w:p></w:footnote>' for k, b in notes) +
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


NOTES_DOC = os.path.join(FILES, "Notes.docx")
make_docx(NOTES_DOC)


def make_number_pictures():
    """Digit pictures 0-9 and whole-number pictures 1-80 (plain shapes drawn here, nothing from outside)."""
    from PIL import Image, ImageDraw
    dd, wd = os.path.join(FILES, "digits"), os.path.join(FILES, "numbers")
    os.makedirs(dd)
    os.makedirs(wd)
    for n in range(10):
        im = Image.new("RGBA", (30, 44), (255, 255, 255, 0))
        dr = ImageDraw.Draw(im)
        for b in range(n + 1):                  # n+1 bars: a different picture for every digit
            dr.rectangle((2 + b * 3, 4, 3 + b * 3, 40), fill=(20, 20, 20, 255))
        im.save(os.path.join(dd, f"{n}.png"))
    for n in range(1, 81):
        im = Image.new("RGBA", (40, 40), (255, 255, 255, 0))
        dr = ImageDraw.Draw(im)
        dr.ellipse((2, 2, 38, 38), outline=(20, 20, 20, 255), width=2)
        dr.rectangle((19, 38 - n // 3, 21, 38), fill=(20, 20, 20, 255))
        im.save(os.path.join(wd, f"{n}.png"))
        im.save(os.path.join(wd, f"{n:03d}.png"))             # (the same pictures with 3-digit names: 001.png)
    return dd, wd


DIGITS, NUMBERS = make_number_pictures()
FONTS = os.path.join(FILES, "my font")
os.makedirs(FONTS)
for st in ("Regular", "Italic", "Bold", "BoldItalic"):     # (an OFL font included with BookForge, as a file of mine)
    shutil.copy(os.path.join(APP_DIR, "fonts", "literata", f"Literata-{st}.ttf"), FONTS)

# ---------------------------------------------------------------- the window
SAID = []
for _k in ("showinfo", "showwarning", "showerror"):
    setattr(messagebox, _k, (lambda k: lambda *a, **kw: SAID.append((k,) + tuple(str(x) for x in a[:2])))(_k))
messagebox.askyesno = lambda *a, **k: True
messagebox.askyesnocancel = lambda *a, **k: False
CHOSEN = [""]
filedialog.askopenfilename = lambda *a, **k: CHOSEN[0]
filedialog.asksaveasfilename = lambda *a, **k: CHOSEN[0]

app = BF.App()
app._no_save = True
app.geometry("1500x950+0+0")
BUILD_LOG = []
_app_log = app.log


def _log(m):
    BUILD_LOG.append(str(m))
    _app_log(m)


app.log = _log                  # (what Generate says while it makes the files, to see which fonts it drew with)
FONT_LINE = re.compile(r"(Some characters aren't in the chosen font|Emoji: |Note: \d+ joined emoji|"
                       r"WARNING: \d+ character\(s\) aren't in any installed font)")
PDF_FONTS_USED = {}
# The fonts the 2.0.0 record's PDFs drew the characters BookForge's fonts don't have with (BookForge's log lines
# about fonts for missing characters, for each case), on the computer the record was made on. A computer with other
# fonts draws those characters differently, so its printed pages can't be compared with the record (see below).
# Made with: BF_RECORD_PDF_FONTS=OUT.json python tests/test_ui_layout.py
PDF_FONTS = os.path.join(HERE, "fixtures_ui", "layout_pdf_fonts_2.0.0.json")
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-600:])
LAY = th.tab_index("lay")
KEYS = ("page_size", "custom_w", "custom_h", "margin_top", "margin_bottom", "margin_inner", "margin_outer",
        "font_family", "heading_font", "dropcap_font", "heading_bold", "body_size", "line_spacing", "align",
        "indent", "para_space", "first_para_indent", "verse_style", "fallback_fonts", "emoji_mode", "fn_place",
        "hyph_lang", "hyph_min", "avoid_runts", "chapter_start", "chapter_label", "title_case", "title_size",
        "sub_size", "ornament", "drop_cap", "drop_cap_lines", "drop_cap_quote", "scene_break", "pn_position",
        "pn_custom_x", "pn_custom_y", "pn_custom_mirror", "pn_custom_over_text", "pn_custom_wrap", "pn_wrap_clear",
        "pn_wrap_min", "pn_style", "pn_numerals", "pn_digits_dir", "pn_glyphs_dir", "pn_glyph_pattern",
        "pn_img_height", "pn_img_gap", "pn_mode", "pn_hide_openers", "pn_hide_blank", "pn_hide_title",
        "running_heads", "tp_align", "tp_pos", "tp_title_size", "ch_align", "chapter_sink", "part_align",
        "part_pos", "part_size")


def pump(t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.02)


def idle(limit=300):
    pump(0.15)
    t0 = time.time()
    while app.busy and time.time() - t0 < limit:
        app.update()
        time.sleep(0.05)
    pump(0.3)


def widgets(w=None):
    w = w or app
    out = [w]
    for c in w.winfo_children():
        out += widgets(c)
    return out


def control(key):
    """The window's control for a setting (a check box, a list, a number box or a text box)."""
    if key == "hyph_words":
        return app.texts["hyph_words"]
    if key in ("pn_custom_over_text", "pn_custom_wrap"):     # (2.5.0) one choice for both (see use())
        return app.pn_inside_radios[0]
    name = str(app.var(key))
    for w in widgets(app.pages[LAY]):
        cls = w.winfo_class()
        try:
            if cls == "TCheckbutton" and str(w.cget("variable")) == name:
                return w
            if cls in ("TCombobox", "TSpinbox", "TEntry") and str(w.cget("textvariable")) == name:
                return w
            ch = getattr(w, "_bf_choices", None)
            if cls == "TCombobox" and ch is not None and str(ch.var) == name:
                return w
        except tk.TclError:
            pass
        if getattr(w, "bf_setting", None) == key:          # (a drawn control that names its setting)
            return w
    raise LookupError(key)


def use(key, value):
    """Set a setting as a person would, with its own control."""
    if key in ("pn_custom_over_text", "pn_custom_wrap"):
        # (2.5.0, issue #11) the two settings are one choice in the window, "When the number is inside the text
        # area": a person picks the answer that gives the value asked for (flows around keeps the other setting as
        # it was, as the two ticks did)
        over = bool(app.var("pn_custom_over_text").get())
        if key == "pn_custom_wrap":
            pick = "around" if value else ("over" if over else "margin")
        else:
            pick = "over" if value else "margin"
        app.pn_inside_radios[[v for v, _l in app.PN_INSIDE].index(pick)].invoke()
        pump(0.05)
        assert bool(app.var(key).get()) == bool(value), (key, value, pick)
        return
    w = control(key)
    cls = w.winfo_class()
    if key == "hyph_words":
        w.delete("1.0", "end")
        w.insert("1.0", value)
        w.event_generate("<KeyRelease>")
    elif cls == "TCheckbutton" or getattr(w, "bf_setting", None) == key:
        if bool(app.var(key).get()) != bool(value):
            w.invoke()
    elif cls == "TCombobox":
        w.set(BF.T(value) if str(w.cget("state")) == "readonly" else value)
        w.event_generate("<<ComboboxSelected>>")
    else:
        w.delete(0, "end")
        w.insert(0, str(value))
    pump(0.05)


DEFAULT = {}


def reset():
    for k in KEYS:
        if app.collect().get(k) != DEFAULT[k]:
            use(k, DEFAULT[k])
    if app.collect().get("hyph_words"):
        use("hyph_words", "")


def to_lay():
    app.shelf.select(LAY)
    pump(0.2)


def read_source(path):
    CHOSEN[0] = path
    app.browse_source()
    CHOSEN[0] = ""
    idle()


def build():
    out = tempfile.mkdtemp(dir=TMP, prefix="out_")
    app.var("out_dir").set(out)
    for k in ("fmt_impose", "fmt_cover", "fmt_epub", "fmt_docx", "fmt_html", "fmt_txt"):
        app.var(k).set(False)
    app.var("fmt_pdf").set(True)
    app.var("open_when_done").set(False)
    BUILD_LOG.clear()
    app.build()
    idle()
    PDF_FONTS_USED["last"] = sorted({m for m in BUILD_LOG if FONT_LINE.match(m)})
    pdfs = [os.path.join(d, f) for d, _s, fs in os.walk(out) for f in fs if f.endswith(" - Print.pdf")]
    return pdfs[0] if pdfs else None


def look(page):
    c = page.get_contents()
    return hashlib.md5(c.get_data() if c is not None else b"").hexdigest()[:12]


def pdfsig(path):
    if not path:
        return None
    rd = PdfReader(path)
    pages = [" ".join((p.extract_text() or "").split()) for p in rd.pages]
    flat = ["".join(t.split()) for t in pages]   # (no spaces: PDF readers differ in where they put them - pypdf 7.2)
    looks = [look(p) for p in rd.pages]
    sizes = sorted({(round(float(p.mediabox.width), 2), round(float(p.mediabox.height), 2)) for p in rd.pages})
    return {"pages": len(pages), "sizes": [list(x) for x in sizes],
            "text": hashlib.md5("\n".join(flat).encode("utf-8")).hexdigest(),
            "drawing": hashlib.md5("".join(looks).encode()).hexdigest(),
            "first": [t[:70] for t in flat[:6]], "looks": looks[:8]}


RESULTS = {}
KEPT = ("defaults", "size_trade_paperback_6_x_9_in", "fonts_eb_garamond__cinzel", "chapter_label_chapter_one",
        "drop_cap_3_quote_big", "pn_custom_wrap", "pn_digit_pictures", "titles_left_low", "running_heads_roman",
        "hyph_dictionary", "project_reopened")


def record(name, pdf=True):
    s = app.collect()
    path = build() if pdf else None
    if KEEP and path and name in KEPT:
        os.makedirs(KEEP, exist_ok=True)
        shutil.copy(path, os.path.join(KEEP, f"{name}.pdf"))
    RESULTS[name] = {"settings": {k: (at_tmp(s.get(k)) if isinstance(s.get(k), str) else s.get(k))
                                  for k in KEYS + ("hyph_words",)},
                     "pdf": pdfsig(path) if pdf else None,
                     "said": [[re.sub(r"out_[A-Za-z0-9_]+", "out_X", at_tmp(x)) for x in y]
                              for y in SAID]}
    if pdf:
        PDF_FONTS_USED[name] = PDF_FONTS_USED.pop("last", [])
    SAID.clear()
    print(f"..... {name}: {RESULTS[name]['pdf'] and RESULTS[name]['pdf']['pages']} pages", flush=True)


def slug(t):
    return re.sub(r"[^a-z0-9]+", "_", t.lower()).strip("_")[:40]


pump(0.8)
for _ in range(100):                                    # (the fonts included with BookForge are listed first)
    if "EB Garamond" in app.fonts:
        break
    pump(0.1)
DEFAULT.update({k: app.collect().get(k) for k in KEYS})
RESULTS["_defaults"] = {"settings": dict(DEFAULT)}
read_source(BOOK)
to_lay()
record("defaults")

# ---------------------------------------------------------------- 1. book size
print("== book size ==")
for name in BF.PAGE_SIZES:
    if name == "Custom":
        continue
    use("page_size", name)
    record("size_" + slug(name))
reset()
use("page_size", "Custom")
for w, h in ((5.25, 8.0), (4.0, 7.5), (2.0, 3.0), (17.0, 17.0), (8.5, 5.5), (0.05, 9.0)):
    use("custom_w", w)
    use("custom_h", h)
    record(f"custom_{w:g}_x_{h:g}")
reset()

# ---------------------------------------------------------------- 2. margins and spacing
print("== margins and spacing ==")
for t, b, i, o in ((0.5, 0.5, 0.75, 0.5), (1.25, 1.5, 1.0, 0.6), (0.2, 0.2, 0.2, 0.2), (0.85, 0.85, 1.4, 0.55)):
    for k, v in zip(("margin_top", "margin_bottom", "margin_inner", "margin_outer"), (t, b, i, o)):
        use(k, v)
    record(f"margins_{t:g}_{b:g}_{i:g}_{o:g}")
use("page_size", "Pocket (4 x 6 in)")
for k in ("margin_inner", "margin_outer"):
    use(k, 2.5)
record("margins_too_big_for_the_page")
reset()
for k, v in (("body_size", 10.5), ("body_size", 16), ("line_spacing", 1.1), ("line_spacing", 2.0),
             ("indent", 0), ("indent", 0.5), ("para_space", 0), ("para_space", 12)):
    use(k, v)
    record(f"{k}_{v:g}")
    use(k, DEFAULT[k])
use("align", "Left")
record("align_left")
use("align", "Justified")
use("first_para_indent", False)
record("first_para_not_indented")
use("first_para_indent", True)
use("verse_style", "Indented")
record("verse_indented")
reset()

# ---------------------------------------------------------------- 3. fonts
print("== fonts ==")
for body, head in (("EB Garamond", "Cinzel"), ("Crimson Pro", "Same as body text"), ("Libre Baskerville",
                                                                                         "Playfair Display"),
                   ("Lora", "Source Serif 4"), ("Cormorant Garamond", "Alegreya"), ("Helvetica (built-in)",
                                                                                     "Courier (built-in)")):
    use("font_family", body)
    use("heading_font", head)
    record(f"fonts_{slug(body)}__{slug(head)}")
use("heading_bold", False)
record("fonts_headings_not_bold")
reset()
err = app.add_custom_family({"name": "Salt Road Text", "R": os.path.join(FONTS, "Literata-Regular.ttf"),
                             "I": os.path.join(FONTS, "Literata-Italic.ttf"),
                             "B": os.path.join(FONTS, "Literata-Bold.ttf"),
                             "BI": os.path.join(FONTS, "Literata-BoldItalic.ttf")})
pump(0.3)
use("font_family", "Salt Road Text")
use("heading_font", "Salt Road Text")
record("fonts_my_fonts_family")
reset()

# ---------------------------------------------------------------- 4. chapters
print("== chapters ==")
for v in ("Right-hand page", "Continuous"):
    use("chapter_start", v)
    record("chapter_start_" + slug(v))
reset()
for v in ("Chapter 1", "Chapter One", "CHAPTER I", "1", "I"):
    use("chapter_label", v)
    record("chapter_label_" + slug(v))
reset()
for v in ("Title Case", "UPPERCASE"):
    use("title_case", v)
    record("title_case_" + slug(v))
reset()
for k, v in (("title_size", 14), ("title_size", 40), ("sub_size", 10), ("sub_size", 20)):
    use(k, v)
    record(f"{k}_{v:g}")
    use(k, DEFAULT[k])
use("ornament", True)
record("ornament")
reset()
for v in ("* * *", "*", "~ ~ ~", "# # #", "Blank space"):
    use("scene_break", v)
    record("scene_break_" + (slug(v) or {"* * *": "stars3", "*": "star", "~ ~ ~": "tildes", "# # #": "hashes"}[v]))
reset()
use("drop_cap", True)
for n in (2, 3, 5):
    use("drop_cap_lines", n)
    record(f"drop_cap_{n}")
use("drop_cap_lines", 3)
for v, nm in (("Quote at text size before the letter", "quote_small"), ("Make the quote big too", "quote_big"),
              ("No drop cap when a chapter opens with a quote", "no_drop_cap_quote")):
    use("drop_cap_quote", v)
    record(f"drop_cap_3_{nm}")
use("drop_cap_quote", "Hang the quote in the margin")
use("dropcap_font", "IM Fell English")
record("drop_cap_font_im_fell")
use("dropcap_font", "Same as body text")
record("drop_cap_font_same_as_body")
reset()

# ---------------------------------------------------------------- 5. page numbers and headers
print("== page numbers ==")
import bf_folio  # noqa: E402
for v in bf_folio.POSITIONS:
    if v in ("Bottom center", bf_folio.CUSTOM):
        continue
    use("pn_position", v)
    record("pn_position_" + slug(v))
reset()
use("pn_position", bf_folio.CUSTOM)
for k, v in (("pn_custom_x", 92), ("pn_custom_y", 50)):
    use(k, v)
record("pn_custom_margin")
use("pn_custom_mirror", False)
record("pn_custom_not_mirrored")
use("pn_custom_mirror", True)
for k, v in (("pn_custom_x", 50), ("pn_custom_y", 50)):
    use(k, v)
record("pn_custom_inside_refused")
use("pn_custom_over_text", True)
record("pn_custom_over_text")
use("pn_custom_wrap", True)
use("pn_wrap_clear", 12)
use("pn_wrap_min", 1.0)
record("pn_custom_wrap")
reset()
for v in ("Plain", "Dashes"):
    use("pn_style", v)
    record("pn_style_" + slug(v))
reset()
for v in bf_folio.NUMERALS[1:3]:
    use("pn_numerals", v)
    record("pn_numerals_" + slug(v))
reset()
use("pn_numerals", bf_folio.DIGIT_IMAGES)
use("pn_digits_dir", DIGITS)
record("pn_digit_pictures")
use("pn_img_height", 14)
use("pn_img_gap", 3)
record("pn_digit_pictures_sized")
reset()
use("pn_numerals", bf_folio.NUMERALS[4])
use("pn_glyphs_dir", NUMBERS)
use("pn_glyph_pattern", "{number}.png")
record("pn_number_pictures")
use("pn_glyph_pattern", "{number:3}.png")
record("pn_number_pictures_3_digit_names")
reset()
for v in ("Start at 1 on first chapter", "Roman front matter, 1 on first chapter"):
    use("pn_mode", v)
    record("pn_mode_" + slug(v))
reset()
for k, v in (("pn_hide_openers", True), ("pn_hide_blank", False), ("pn_hide_title", True)):
    use(k, v)
    record(f"{k}_{v}")
    use(k, DEFAULT[k])
use("running_heads", True)
record("running_heads")
use("pn_mode", "Roman front matter, 1 on first chapter")
use("pn_position", "Bottom outside")
record("running_heads_roman")
reset()

# ---------------------------------------------------------------- 6. titles
print("== titles ==")
for k, v in (("tp_align", "Left"), ("tp_pos", 60), ("tp_title_size", 40)):
    use(k, v)
record("titles_left_low")
reset()
use("tp_align", "Right")
use("tp_pos", 0)
record("title_page_right_top")
reset()
for k, v in (("ch_align", "Left"), ("chapter_sink", 1.5)):
    use(k, v)
record("chapter_titles_left_sunk")
use("ch_align", "Right")
use("chapter_sink", 4)
record("chapter_titles_right_deep")
reset()
for k, v in (("part_align", "Left"), ("part_pos", 10), ("part_size", 30)):
    use(k, v)
record("part_titles_left_high")
use("part_align", "Right")
use("part_pos", 60)
record("part_titles_right_low")
reset()

# ---------------------------------------------------------------- 7. hyphenation and line breaks
print("== hyphenation ==")
for v in ("Off", "English (UK)", "French", "German", "Spanish", "Dutch", "Russian", "Latin"):
    use("hyph_lang", v)
    record("hyph_" + slug(v))
reset()
for v in (3, 12):
    use("hyph_min", v)
    record(f"hyph_min_{v}")
reset()
use("avoid_runts", False)
record("runts_allowed")
reset()
use("hyph_words", "in-com-pre-hen-si-bil-i-ty\ncharacteristic\nextra-ordinarily\nre-spon-si-bil-i-ties")
record("hyph_dictionary")
reset()

# ---------------------------------------------------------------- 8. characters, emoji, footnotes
print("== characters, emoji, footnotes ==")
for v in ("Colour pictures", "One colour (from a font)"):
    use("emoji_mode", v)
    record("emoji_" + slug(v))
reset()
use("fallback_fonts", "DejaVu Sans, Noto Sans CJK SC")
record("fallback_fonts")
reset()
picker = next(w for w in widgets(app.pages[LAY]) if w.winfo_class() == "TCombobox" and
              str(getattr(getattr(w, "_bf_choices", None), "var", "")) == str(app.fb_pick))
picker.set("DejaVu Sans")                     # (the "Add a font..." list beside the box: adds the font to it)
picker.event_generate("<<ComboboxSelected>>")
pump(0.1)
record("fallback_fonts_added_from_the_list")
reset()
read_source(NOTES_DOC)
to_lay()
record("footnotes_bottom")
use("fn_place", "After their paragraph")
record("footnotes_after_paragraph")
reset()

# ---------------------------------------------------------------- 9. a typography preset; a project
print("== typography preset, project ==")
read_source(BOOK)
to_lay()
for k, v in (("font_family", "Gelasio"), ("heading_font", "Cinzel"), ("body_size", 11.5), ("line_spacing", 1.5),
             ("drop_cap", True), ("chapter_label", "Chapter One"), ("ornament", True)):
    use(k, v)
preset = os.path.join(TMP, "my typography.json")
CHOSEN[0] = preset
app.save_typography_preset()
CHOSEN[0] = ""
record("typography_before_preset")
reset()
app.apply_typography_preset(preset)
pump(0.3)
record("typography_preset_applied")
reset()
for k, v in (("page_size", "Trade Paperback (6 x 9 in)"), ("margin_inner", 0.9), ("font_family", "EB Garamond"),
             ("body_size", 11.5), ("chapter_start", "Right-hand page"), ("chapter_label", "CHAPTER I"),
             ("drop_cap", True), ("pn_position", "Bottom outside"), ("running_heads", True),
             ("pn_mode", "Roman front matter, 1 on first chapter"), ("tp_align", "Left"), ("part_pos", 40),
             ("hyph_lang", "English (UK)"), ("scene_break", "~ ~ ~")):
    use(k, v)
use("hyph_words", "in-com-pre-hen-si-bil-i-ty")
proj = os.path.join(TMP, "layout test.bookforge")
CHOSEN[0] = proj
app.save_project_dialog()
app.new_book()
idle()
app.open_project_dialog()
CHOSEN[0] = ""
idle()
to_lay()
record("project_reopened")
reset()

check(not errors, f"no window errors {errors[:2]}")
PDF_FONTS_USED.pop("last", None)
if os.environ.get("BF_RECORD_PDF_FONTS"):
    with open(os.environ["BF_RECORD_PDF_FONTS"], "w", encoding="utf-8") as f:
        json.dump(PDF_FONTS_USED, f, ensure_ascii=False, indent=1, sort_keys=True)
    print(f"recorded the fonts of {len(PDF_FONTS_USED)} cases' PDFs in {os.environ['BF_RECORD_PDF_FONTS']}")
if RECORD:
    json.dump(RESULTS, open(RECORD, "w", encoding="utf-8"), indent=1, ensure_ascii=False, sort_keys=True)
    print(f"recorded {len(RESULTS)} cases to {RECORD}")
    app.destroy()
    sys.exit(0)

def _d2(text):
    for a, b in D2.items():
        text = text.replace(a, b)
    return text


# ---------------------------------------------------------------- 10. the same as 2.0.0
print("== compared with 2.0.0 ==")
want = json.load(open(EXPECTED, encoding="utf-8"))
# the step names in BookForge's messages are the redesign's (D-2, approved 2026-11-18): "Layout step" is now
# "Page Design step"; nothing else in the messages may differ
D2 = {"Layout step": "Page Design step",
      # UI Phase 11 (approved terminology, 2026-11-30): a message points to the section by its own name
      "(Page Design step, Book page size.)": "(Page Design → Book size & pages)",
      "(Page Design step, Page numbers & headers.)": "(Page Design → Page numbers & headers)",
      "(Print & Export step, Printer & paper.)": "(Print & Export → Printer & paper)",
      "(Print & Export step, Binding layout.)": "(Print & Export → Binding & imposition)",
      "(Print & Export step, Cover.)": "(Print & Export → Book cover)",
      "(Print & Export step, Page placement.)": "(Print & Export → Advanced output settings → Page placement)",
      "(Print & Export step, Marks.)": "(Print & Export → Advanced output settings → Folding and cutting marks)",
      # 2.5.0, GitHub issue #11 (Robert, 2026-12-14): the two ticks for a custom number inside the text area became
      # one choice, "When the number is inside the text area", so the refusal names that choice
      "The custom page-number position is inside the text area, so the numbers would print over the text (BookForge "
      "doesn't move the text out of their way). Move it into a margin, or tick \u201cAllow it inside the text "
      "area\u201d.":
      "The custom page-number position is inside the text area, so the numbers would print over the text. Move it "
      "into a margin, or choose how the text meets it under \u201cWhen the number is inside the text area\u201d: it "
      "goes through the number, or flows around it."}
for case in want.values():
    if "said" in case:
        case["said"] = [[_d2(x) for x in y] for y in case["said"]]
        # UI Phase 11 (all or nothing - Robert, 2026-11-30): a build that fails says which step failed, that nothing
        # was made and that the folder's files weren't changed (these cases fail while the pages are typeset)
        case["said"] = [y[:2] + ["Generating the printing files stopped at this step: Typesetting the pages.\n\n" +
                                 y[2].replace("\n\n(Details saved", "\n\nNothing was made: the files in the "
                                              "folder weren't changed.\n\n(Details saved")] + y[3:]
                        if y[:2] == ["showerror", "Problem"] and len(y) > 2 else y for y in case["said"]]
# 2.5.0 (Robert, 2026-12-15): no empty page when a chapter's last paragraph ends within its space after of the bottom
# - 2.0.0 printed one there in these cases; their pages are 2.0.0's without those empty pages (see the file's _why)
CHANGES = json.load(open(os.path.join(HERE, "fixtures_ui", "layout_changes_2.5.0.json"), encoding="utf-8"))["cases"]
for name, ch in CHANGES.items():
    old_pdf = (want.get(name) or {}).get("pdf") or {}
    check(old_pdf.get("pages", 0) - len(ch["removed_empty_pages"]) == ch["pdf"]["pages"],
          f"{name}: 2.0.0's {old_pdf.get('pages')} pages without its empty pages {ch['removed_empty_pages']} are "
          f"2.5.0's {ch['pdf']['pages']}")
    want[name]["pdf"] = ch["pdf"]
# (3.1.0, on purpose: 2.0.0 left an empty line beside this drop cap; without it a line of the next page moves up. The rest of
# the book's settings and its pages are the same)
old_pdf, new_pdf = want["drop_cap_5"]["pdf"], (RESULTS.get("drop_cap_5") or {}).get("pdf") or {}
if new_pdf.get("drawing") != old_pdf["drawing"]:
    check(all(new_pdf.get(k) == old_pdf[k] for k in ("pages", "sizes")) and new_pdf["first"][:4] == old_pdf["first"][:4],
          "drop_cap_5: the same pages, with no empty line beside the drop cap")
    want["drop_cap_5"]["pdf"] = new_pdf
check(set(want) == set(RESULTS), f"the same {len(want)} cases ({sorted(set(want) ^ set(RESULTS))[:4]})")
WANT_FONTS = json.load(open(PDF_FONTS, encoding="utf-8")) if os.path.exists(PDF_FONTS) else {}
for name in sorted(want):
    got, exp = RESULTS.get(name, {}), want[name]
    diff = [k for k in exp if got.get(k) != exp[k]]
    p = exp.get("pdf") or {}
    if "pdf" in diff and name in WANT_FONTS and PDF_FONTS_USED.get(name) != WANT_FONTS[name] and p:
        # other fonts for the characters BookForge's fonts don't have: the PDF made with the same page size is
        # checked, its text and drawing aren't compared
        check(bool(got.get("pdf")) and got["pdf"].get("sizes") == p["sizes"],
              f"{name}: the Print PDF is made, with the same page size as 2.0.0's")
        print(f"SKIP  {name}: the printed pages aren't compared with 2.0.0's - this computer draws the characters "
              f"BookForge's fonts don't have with other fonts than the computer the record was made on (here: "
              f"{'; '.join(PDF_FONTS_USED.get(name) or ['none needed'])[:200]})", flush=True)
        diff.remove("pdf")
    check(not diff, f"{name}: the same as 2.0.0 ({p.get('pages', '-')} pages" +
          (f", {p['sizes'][0][0]:g} x {p['sizes'][0][1]:g} pt" if p.get("sizes") else "") + ")" +
          ("" if not diff else " | DIFFERENT: " + "; ".join(f"{k}: {str(got.get(k))[:300]} != {str(exp[k])[:300]}"
                                                         for k in diff)))


# ---------------------------------------------------------------- 11. the new screen (UI Phase 7)
print("== the redesigned Page Design step ==")
page = app.pages[LAY]
read_source(BOOK)
to_lay()
reset()
pump(0.5)


def inside(w, top):
    while w is not None:
        if w is top:
            return True
        w = w.master
    return False


check(all(inside(control(k), page) for k in KEYS + ("hyph_words",)) and app.font_count is not None,
      f"all {len(KEYS) + 1} page-design settings have their control on the Page Design step (and My fonts its "
      f"count)")


# every control as 2.0.0 had it: the same settings, kinds, choices (in order), number ranges and steps
def inventory():
    names = {str(v): k for k, v in app.vars.items()}
    out = []
    for w in widgets(page):
        cls = w.winfo_class()
        try:
            if cls in ("TCombobox", "TSpinbox", "TEntry"):
                ch = getattr(w, "_bf_choices", None)
                key = names.get(str(w.cget("textvariable"))) or (names.get(str(ch.var)) if ch is not None else None)
                rec = {"kind": cls, "key": key}
                if cls == "TCombobox":
                    vals = [str(v) for v in w.cget("values")]
                    if ch is not None and ch.to_val:
                        vals = [ch.to_val.get(v, v) for v in vals]
                    if key in (None, "font_family", "heading_font", "dropcap_font"):
                        # (the built-in fonts; Windows and macOS also have installed fonts named Times New Roman,
                        # Courier New... - those go with the other fonts)
                        fixed = [c for c in vals if c.startswith("Same as") or c.endswith("(built-in)")]
                        vals = fixed + (["<fonts>"] if len(vals) > len(fixed) else [])
                    rec["choices"] = vals
                if cls == "TSpinbox":
                    rec.update(lo=float(w.cget("from")), hi=float(w.cget("to")), step=float(w.cget("increment")))
                out.append(rec)
            elif cls == "TCheckbutton":
                out.append({"kind": cls, "key": names.get(str(w.cget("variable")))})
            elif cls == "TButton":
                out.append({"kind": cls, "label": str(w.cget("text"))})
            elif cls == "Text":
                key = next((k for k, t in app.texts.items() if t is w), None)
                if key:
                    out.append({"kind": "Text", "key": key})
        except tk.TclError:
            pass
    return out


old_inv = json.load(open(os.path.join(HERE, "fixtures_ui", "layout_controls_2.0.0.json"), encoding="utf-8"))
new_inv = inventory()


def by_key(inv):
    out = {}
    for r in inv:
        if r["kind"] != "TButton":
            out.setdefault((r["kind"], r.get("key")), []).append(
                {k: r[k] for k in ("choices", "lo", "hi", "step") if k in r})
    return out


ob, nb = by_key(old_inv["controls"]), by_key(new_inv)
# 2.5.0, GitHub issue #11 (Robert, 2026-12-14): the two tick boxes for a custom number inside the text area are one
# choice of three answers now, kept in the same two settings (tests/test_number_choice_250.py checks both ways)
CHOICE_250 = {("TCheckbutton", "pn_custom_over_text"), ("TCheckbutton", "pn_custom_wrap")}
check(CHOICE_250 <= set(ob) and not (CHOICE_250 & set(nb)) and len(app.pn_inside_radios) == 3 and
      all(inside(r, page) for r in app.pn_inside_radios),
      "2.0.0's two tick boxes for a number inside the text are the one three-answer choice on the Page Design step")
ob = {k: v for k, v in ob.items() if k not in CHOICE_250}
check(set(ob) == set(nb), f"the same {len(ob)} kinds of control for the same settings as 2.0.0 "
                          f"(differing: {sorted(set(ob) ^ set(nb), key=str)[:4]})")
drop = [k for k in ob if k[0] == "TCombobox"]
same = [k for k in drop if ob[k] == nb.get(k)]
check(len(same) == len(drop), f"every dropdown offers 2.0.0's choices in 2.0.0's order ({len(same)} of {len(drop)}: "
                              f"{[k[1] for k in drop if k not in same]})")
spins = [k for k in ob if k[0] == "TSpinbox"]
check(all(ob[k] == nb.get(k) for k in spins), f"every number box keeps 2.0.0's range and step ({len(spins)} boxes: "
                                              f"{[k[1] for k in spins if ob[k] != nb.get(k)]})")
olds = [r["label"] for r in old_inv["controls"] if r["kind"] == "TButton"]
news = [r["label"] for r in new_inv if r["kind"] == "TButton"]
check(all(news.count(x) >= olds.count(x) for x in olds), f"2.0.0's buttons are all there ({olds})")
check(all(app.collect().get(k) == DEFAULT[k] for k in KEYS) and DEFAULT == want["_defaults"]["settings"],
      "every page-design setting starts with 2.0.0's default")

# the sections, in order; the row of section buttons
titles = [str(c.title_lab.cget("text")) for c in (app.lay_cards[k] for k, _t, _i in BF.App.LAY_SECTIONS)]
# (2.5.0, GitHub issue #11: "Page designs" first - the book's odd and even pages laid out in the page designer)
check(titles == [BF.T(t) for t in ("Page designs", "Book size & pages", "Margins & spacing", "Fonts & typography",
                                   "Chapter styling", "Page numbers & headers", "Hyphenation & line breaks",
                                   "Title alignment & position", "Additional settings")],
      f"nine sections in order (2.0.0's eight after Page designs): {titles}")
rows = [int(app.lay_cards[k].grid_info()["row"]) for k, _t, _i in BF.App.LAY_SECTIONS]
check(rows == sorted(rows) and len(app.lay_nav) == 9, "a section button for each section, in the same order")
app.experience.set("guided")
app._experience_changed()
pump(0.4)
guided = [app.lay_cards[k].opened for k, _t, _i in BF.App.LAY_SECTIONS]
check(guided == [True, True, True, True, False, False, False, False, False],
      f"Guided: Page designs, Book size, Margins and Fonts open; the other five closed and openable ({guided})")
app.lay_nav["titles"].command()
pump(0.6)
card = app.lay_cards["titles"]
top = page.canvas.winfo_rooty()
at_end = page.canvas.yview()[1] >= 0.999
check(card.opened and (abs(card.winfo_rooty() - top) < 40 or (at_end and top <= card.winfo_rooty() <
                                                                top + page.canvas.winfo_height() - 100))
      and app.lay_nav["titles"].teal,
      f"a section button opens its section and brings it to the top, or as far up as the page goes "
      f"({card.winfo_rooty() - top} px, at the end: {at_end})")
app.lay_nav["more"].command()
pump(0.6)
card = app.lay_cards["more"]
check(card.opened and card.winfo_rooty() < page.canvas.winfo_rooty() + page.canvas.winfo_height() - 40,
      "the last section (Additional settings) can be brought into view")
app.lay_nav["size"].command()
pump(0.5)
app.experience.set("advanced")
app._experience_changed()
pump(0.4)
check(all(app.lay_cards[k].opened for k, _t, _i in BF.App.LAY_SECTIONS), "Advanced: all eight sections open")

# book size: the tiles, the full list, the custom boxes only for Custom, what the size is
for tile in app.size_tiles:
    tile._run()
    pump(0.35)
    if app.var("page_size").get() != tile.bf_size or not tile.is_on():
        break
check(app.var("page_size").get() == "Custom" and all(t.is_on() == (t.bf_size == "Custom") for t in app.size_tiles),
      "each size tile chooses its size (the same setting as the list) and shows it is chosen")
custom_shown = all(f.winfo_manager() for f in app.size_custom)
use("page_size", "Trade Paperback (6 x 9 in)")
pump(0.5)
custom_hidden = not any(f.winfo_manager() for f in app.size_custom)
check(custom_shown and custom_hidden, "Custom width and height are shown only when Custom is chosen")
bad = []
for name, wh in BF.PAGE_SIZES.items():
    if wh is None:
        continue
    use("page_size", name)
    app._refresh_layout_tags()
    w, h = wh
    want_txt = BF.T("Final trimmed size: {0} × {1} in ({2})").format(
        BF.App._inches(w), BF.App._inches(h), "%s × %s mm" % (("%.1f" % (w * 25.4)).rstrip("0").rstrip("."),
                                                            ("%.1f" % (h * 25.4)).rstrip("0").rstrip(".")))
    if str(app.size_info.cget("text")) != want_txt or not str(app.size_note.cget("text")):
        bad.append(name)
check(not bad, f"all {len(BF.PAGE_SIZES) - 1} sizes: the exact trimmed size in inches and mm, and what the size is "
               f"often used for ({bad[:3]})")
use("page_size", "Custom")
use("custom_w", "0.05")
app._refresh_layout_tags()
check("between 0.1 and 200" in str(app.size_info.cget("text")) and
      str(app.size_info.cget("foreground")) == th.C["state.error"], "a custom size out of range is said, in red")
reset()
app._refresh_layout_tags()
check(BF.T("Text area inside the margins: {0} × {1} in.").format("6.5", "9.3") in str(app.size_pages.cget("text")),
      f"the text area inside the margins ({app.size_pages.cget('text')!r})")

# the preview: a sample until a preview is made; then the pages as they print, one by one or as spreads
dp = app.lay_preview
check(isinstance(dp, BF.DesignPreview) and inside(dp.canvas, page), "Page preview is the step's preview card")
for kind in ("chapter", "body", "title"):
    dp.show(kind)
    pump(0.3)
    check(dp.tag.text == BF.T("Sample") and dp.prev.instate(["disabled"]) and
          len(dp.canvas.find_all()) >= 5, f"before a preview: {kind} page drawn as a Sample, no page browsing")
dp.show("chapter")
app.panel_preview()
idle()
pump(1.0)
n = app.exact_count()
dp.draw()
pump(0.3)
first = app.exact_index("chapter")
check(n > 5 and dp.tag.text == BF.T("Exact page") and str(dp.where.cget("text")) ==
      BF.T("Page {0} of {1}").format(first + 1, n), f"after Update preview: chapter 1's first page as it prints "
                                                    f"({dp.where.cget('text')!r})")
starts = {p for _u, p in app.exact["chapter_pages"] if p}
body = app.exact_index("body")
check(body is not None and body + 1 not in starts and body > first, f"Text page: a page of running text "
                                                                    f"(page {body and body + 1})")
app._refresh_layout_tags()
check(BF.T("Pages: {0} in your last preview.").format(n) in str(app.size_pages.cget("text")),
      "Book size & pages says how many pages the last preview has")
dp.step_page(1)
pump(0.2)
check(dp.at == first + 1 and BF.T("Page {0} of {1}").format(first + 2, n) == str(dp.where.cget("text")),
      "the arrows go to the next page of the preview")
dp.set_view(True)
pump(0.3)
left = dp.at if dp.at % 2 == 1 else dp.at - 1
check(len(dp._photos) == 2 and str(dp.where.cget("text")) == BF.T("Pages {0}-{1} of {2}").format(left + 1,
                                                                                                left + 2, n),
      f"Spread: two facing pages of the preview ({dp.where.cget('text')!r})")
dp.at = 0
dp.draw()
pump(0.2)
check(len(dp._photos) == 1 and str(dp.where.cget("text")) == BF.T("Page {0} of {1}").format(1, n),
      "Spread on page 1: it stands alone (a book opens on page 1)")
dp.set_view(False)
dp.show("title")
pump(0.3)
check(dp.at is None and dp.tag.text == BF.T("Exact page"), "Title page: the title page as it prints")
use("body_size", 15)
pump(0.6)
check(dp.tag.text == BF.T("Out of date"), "a changed setting: the page is marked Out of date")
reset()

# a typography preset: Apply asks first, says how many settings it changes, and changes nothing if told no
for k, v in (("font_family", "Gelasio"), ("body_size", 12.5), ("drop_cap", True)):
    use(k, v)
pre = os.path.join(TMP, "p7 preset.json")
CHOSEN[0] = pre
app.save_typography_preset()
reset()
ASKS = []
messagebox.askyesno = lambda *a, **k: ASKS.append(a[1] if len(a) > 1 else "") or False
app._apply_typography_asking()
pump(0.2)
no_change = app.collect().get("font_family") == DEFAULT["font_family"]
messagebox.askyesno = lambda *a, **k: ASKS.append(a[1] if len(a) > 1 else "") or True
app._apply_typography_asking()
pump(0.2)
applied = app.collect().get("font_family") == "Gelasio" and app.collect().get("body_size") == 12.5
SAID.clear()
app._apply_typography_asking()                     # (the same again: nothing to change, nothing asked)
CHOSEN[0] = ""
check(no_change and applied and len(ASKS) == 2 and "3" in ASKS[0] and any("nothing to change" in x[2] for x in SAID),
      f"Apply typography preset: asks first and says how many settings change; No changes nothing ({ASKS[:1]})")
messagebox.askyesno = lambda *a, **k: True
reset()

# the other theme, a narrow window, a short window
was_dark = app.dark
app._rebuild(not app.dark)
pump(1.0)
to_lay()
pump(0.4)
other = (len(app.size_tiles) == 6 and len(app.lay_nav) == 9 and
         all(inside(control(k), app.pages[LAY]) for k in KEYS))
app._rebuild(was_dark)
pump(1.0)
to_lay()
pump(0.4)
check(other and app.dark == was_dark, "the other theme: the step is made again with every control")
page = app.pages[LAY]
for geo in ("1000x800", "1366x768", "1100x640"):
    app.geometry(geo + "+0+0")
    pump(1.2)
    cw = page.canvas.winfo_width()
    wide = [k for k, c in app.lay_cards.items() if c.winfo_width() > cw + 2]
    nav_ok = all(t.winfo_x() + t.winfo_width() <= app.lay_nav["size"].master.winfo_width() + 1
                 for t in app.lay_nav.values())
    tiles_ok = all(t.winfo_width() > 60 for t in app.size_tiles)
    check(not wide and nav_ok and tiles_ok, f"{geo}: the sections fit the page's width, the section buttons wrap, the "
                                            f"size tiles stay readable ({wide})")
app.geometry("1500x950+0+0")
pump(0.8)
check(not errors, f"no window errors in the new screen's checks {errors[:2]}")

app.destroy()
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
