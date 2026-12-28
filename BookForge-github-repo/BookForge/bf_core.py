"""BookForge core: book model, defaults, and source parsers.

Text is kept verbatim. Only whitespace that exists purely for source-file
line wrapping is normalised; italics/bold/superscripts and line breaks are
carried through as a tiny markup subset: <i> <b> <super> <sub> <br/>.
"""
import bisect
import html
import io
import math
import os
import posixpath
import re
import time
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass, field

from bs4 import BeautifulSoup, CData, NavigableString, Tag, Comment

APP_NAME = "BookForge"
APP_VERSION = "3.2.0"
BUILD_DATE = "2026-12-28"     # shown next to the version so different builds can be told apart
APP_AUTHOR = "ChunksBabyRuth"

# --------------------------------------------------------------------------
# Defaults (every option the GUI exposes lives here)
# --------------------------------------------------------------------------
DEFAULTS = {
    # Source
    "source_mode": "file", "source_path": "", "split_mode": "Auto",
    "custom_regex": "", "strip_gutenberg": True, "skip_contents": True,
    # Your own chapter and part words, any language (BF-001): "Глава, Capítulo" - a line of its own that
    # starts with one (and a number, a word or a title) starts a chapter / a part. Empty = as before.
    "chapter_words": "", "part_words": "",
    # The book's content language (BF-002): "Auto" (the book's own, or a guess from its letters) or one of
    # CONTENT_LANGUAGE_CODES. Its chapter / part words are used too while lang_words is on (not for English, which
    # keeps BookForge's own finding). Chosen (not Auto), it also names the chapter number lines ("Глава 1").
    "book_language": "Auto", "lang_words": True,
    "skip_cover": True, "include_images": False, "keep_front_text": False,
    "drop_empty": True, "line_paragraphs": "Auto", "preserve_breaks": False,
    "pdf_mode": "Keep the pages as they are", "keep_format": False,
    # scanned PDF pages read with Tesseract when it is installed (Phase 9, bf_ocr): off unless ticked
    "pdf_ocr": False, "ocr_lang": "Automatic", "ocr_path": "",
    # footnotes of Word and PDF sources in the print PDF (Phase 9): "Bottom of the page" | "After their paragraph"
    "fn_place": "Bottom of the page",
    # Book info
    "title": "", "subtitle": "", "author": "", "credit": "",
    # Layout
    "page_size": "Letter (8.5 x 11 in)", "custom_w": 6.0, "custom_h": 9.0,
    "margin_top": 0.85, "margin_bottom": 0.85, "margin_inner": 1.0,
    "margin_outer": 1.0, "font_family": "Times (built-in)",
    # Fonts for characters the chosen fonts don't have, tried in this order before the computer's own (BF-009),
    # e.g. "Noto Serif CJK SC, Segoe UI Symbol". Empty = as before. Emoji in the print PDF (BF-010): see bf_emoji.
    "fallback_fonts": "", "emoji_mode": "Automatic",
    "custom_font_path": "", "body_size": 13.0, "line_spacing": 1.38,
    "align": "Justified", "indent": 0.25, "para_space": 6.0,
    "first_para_indent": True, "title_size": 23.0, "sub_size": 14.5,
    "heading_font": "Same as body text", "dropcap_font": "Same as headings", "heading_bold": True,
    "custom_fonts": [], "fonts_dir": "", "dark_mode": True,
    "hyph_lang": "English (US)", "hyph_min": 6, "hyph_words": "", "avoid_runts": True,
    "drop_cap_lines": 2, "drop_cap_quote": "Hang the quote in the margin",
    "scene_markers": "***, * * *, *, ~, ~~~, #, ###, o0o, oOo, xXx, -o-, \u2042, \u00a7",
    "scene_symbols": True,
    "fic_info": "Leave out", "fic_summary": "Add a summary page",
    "an_mode": "Set apart (smaller, indented)",
    "chapter_label": "None", "title_case": "As written",
    "chapter_start": "New page", "chapter_sink": 0.0, "ornament": False,
    # Titles: alignment and position (the defaults print exactly as before these settings existed)
    "tp_align": "Centered",            # title page: title, subtitle, author and credit lines
    "tp_pos": 20.0,                    # title page: where the title starts, % down the text area
    "tp_title_size": 0.0,              # book title size in pt (0 = automatic: 1.5 x chapter title size, min 30)
    "ch_align": "Centered",            # chapter number line, title, subtitle, ornament + generated headings
    "part_align": "Centered",          # part label, part title and its ornament
    "part_pos": 30.0,                  # part pages: where the part title starts, % down the text area
    "part_size": 0.0,                  # part title size in pt (0 = automatic: 1.2 x chapter title size)
    "drop_cap": False, "scene_break": "Keep the source's own", "verse_style": "Centered italic",
    "pn_position": "Bottom center", "pn_style": "Rule above",
    "pn_mode": "Every page (title page = 1)", "pn_hide_openers": False,
    "pn_hide_blank": True, "pn_hide_title": False, "running_heads": False,
    # Page numbers as Roman numerals or pictures (bf_folio; the standard prints exactly as before 1.8.1)
    "pn_numerals": "Arabic numerals (1, 2, 3)",
    "pn_digits_dir": "",               # folder with the digit pictures 0-9 ("Custom digit images")
    "pn_glyphs_dir": "",               # folder with one picture per page number ("Custom whole-number images")
    "pn_glyph_pattern": "{number}.png",  # their file names ({number:4} = with zeros, 0001.png)
    "pn_img_height": 0.0,              # pt, 0 = automatic
    "pn_img_gap": 1.0,                 # pt between digit pictures
    # "Custom position" (BF-003, bf_folio): the middle of the number in % of the finished page - across from the
    # spine (fold) edge, down from the top; mirrored on facing pages or measured from the left edge of every
    # page; inside the text area only when allowed (the number then prints over the text).
    "pn_custom_x": 50.0, "pn_custom_y": 96.0, "pn_custom_mirror": True, "pn_custom_over_text": False,
    # BF-004: a custom number inside the text area with the text flowing around it (off as standard)
    "pn_custom_wrap": False, "pn_wrap_clear": 6.0, "pn_wrap_min": 1.5,
    # Front & back matter
    "title_page": True, "bookplate": "On title page",
    "bookplate_text": "This Book Belongs To", "dedication": "", "toc": True,
    "toc_title": "CONTENTS", "toc_dots": False, "toc_numbers": "None",
    "toc_num_size": 0.0,               # the contents page's page numbers, in pt (0 = the size of the entries)
    "toc_entry_size": 0.0,             # the contents page's entries (chapter names), in pt (0 = automatic)
    "toc_case": "Title Case", "toc_spacing": "Automatic (avoid a nearly empty last page)",
    "toc_one_page": False,             # "Fit contents on one page" (off: the contents take the pages they need)
    # (2.2.0) the automatic contents page's own look (PDF): every value "automatic" = the look as before
    "toc_font": "Same as body text",    # the entries' font
    "toc_num_font": "Same as the entries",
    "toc_entry_gap": 0.0,              # pt between entries (0 = from Contents spacing)
    "toc_indent": 0.0,                 # in, each level below a part / chapter (0 = 0.3 in)
    "toc_title_font": "Same as headings",
    "toc_title_size": 0.0,             # pt (0 = the chapter title size)
    "toc_title_gap": 0.0,              # pt under the heading (0 = 20 pt)
    "toc_leader": "Dots",              # with Dot leaders on: Dots / Line / My own character
    "toc_leader_char": "\u00b7",
    "toc_num_pos": "At the right edge",  # or "After the title"
    "note_title": "", "note_text": "",
    "note_place": "After contents", "the_end": False, "notes_pages": 0,
    "blank_pages_start": 0, "blank_pages_end": 0,     # blank pages before / after the book (0 = none)
    # Output
    "out_dir": "", "fmt_pdf": True, "fmt_impose": True, "fmt_cover": False,
    "fmt_epub": False, "fmt_docx": False, "fmt_html": False, "fmt_txt": False,
    "sheet_size": "Letter", "sig_sheets": 8, "fold_marks": True,
    "sig_marks": True, "rotate_back": False,
    "paper": "20 lb / 75 gsm (0.0040 in)", "blurb": "", "open_when_done": True,
    "spine_width": 0.0, "cover_front_image": "", "cover_back_image": "",
    # BF-020: "Custom thickness" in the paper list - one sheet's thickness as typed, in inches or millimetres
    "paper_thickness": 0.004, "paper_thickness_unit": "in",
    "cover_image_fit": "Fill the panel (edges may be trimmed)", "cover_text_over_art": False,
    "cover_art_in_book": False,
    "cover_align": "Same as title page",    # front cover: title, subtitle and author lines
    "cover_pos": 32.0,                       # front cover: where the title line sits, % down the front panel
    # App
    "check_updates": True,
}
PDF_MODES = ["Keep the pages as they are", "Rebuild as an editable book"]
TITLE_ALIGNS = ["Centered", "Left", "Right"]
# Title alignment/position settings added in 1.8.0: projects and settings files from before then don't have
# them and open with these defaults, which print the titles exactly where earlier versions did.
TITLE_LAYOUT_KEYS = ("tp_align", "tp_pos", "tp_title_size", "ch_align", "part_align", "part_pos", "part_size",
                     "cover_align", "cover_pos")
# Page-number settings added in 1.8.1: older projects don't have them and open with these defaults (Arabic
# numerals, exactly as earlier versions printed them).
PAGE_NUMBER_KEYS = ("pn_numerals", "pn_digits_dir", "pn_glyphs_dir", "pn_glyph_pattern", "pn_img_height",
                    "pn_img_gap", "pn_custom_x", "pn_custom_y", "pn_custom_mirror", "pn_custom_over_text",
                    "pn_custom_wrap", "pn_wrap_clear", "pn_wrap_min")
# The front cover's title lines: the title page's alignment unless one is chosen for the cover itself.
COVER_ALIGNS = ["Same as title page"] + TITLE_ALIGNS
# "Blank pages at beginning / end": at most this many each, which keeps building and imposing quick
# (a block of 500 blank pages is far thicker than anything bound by hand).
BLANK_PAGES_MAX = 500
_BLANK_LABEL = {"start": "Blank pages at beginning", "end": "Blank pages at end"}


def parse_blank_count(v, label="Blank pages"):
    """A number of blank pages -> int. Whole numbers 0..BLANK_PAGES_MAX only; anything else raises ValueError
    with a plain message (nothing is rounded or replaced)."""
    if isinstance(v, bool):
        raise ValueError(f"{label}: type a whole number from 0 to {BLANK_PAGES_MAX}.")
    if isinstance(v, int):
        n = v
    elif isinstance(v, float):
        if not math.isfinite(v) or v != int(v):
            raise ValueError(f"{label}: use a whole number of pages (0 to {BLANK_PAGES_MAX}), not {v:g}.")
        n = int(v)
    else:
        t = str(v if v is not None else "").strip()
        if not re.fullmatch(r"[+-]?\d+", t):
            raise ValueError(f"{label}: \u201c{t}\u201d isn't a whole number of pages (0 to {BLANK_PAGES_MAX}).")
        n = int(t)
    if n < 0:
        raise ValueError(f"{label}: the number of pages can't be negative.")
    if n > BLANK_PAGES_MAX:
        raise ValueError(f"{label}: at most {BLANK_PAGES_MAX} pages.")
    return n


def blank_pages(s, which):
    """How many blank pages to put at the 'start' or 'end' of the book (checked; see parse_blank_count)."""
    return parse_blank_count(s.get(f"blank_pages_{which}", 0), _BLANK_LABEL[which])

# Finished book page sizes (the trimmed book page), width x height in INCHES, always upright (portrait or
# square). Sizes defined in millimetres are stored exactly (mm / 25.4); the name only shows them rounded and
# is never read back. Names are what projects store, so existing names never change.
_MM = 25.4
PAGE_SIZES = {
    "Letter (8.5 x 11 in)": (8.5, 11.0),
    "Half Letter / Digest (5.5 x 8.5 in)": (5.5, 8.5),
    "Trade Paperback (6 x 9 in)": (6.0, 9.0),
    "Paperback (5 x 8 in)": (5.0, 8.0),
    "Mass Market (4.25 x 6.87 in)": (4.25, 6.87),
    "A4 (8.27 x 11.69 in)": (210 / _MM, 297 / _MM),
    "A5 (5.83 x 8.27 in)": (148 / _MM, 210 / _MM),
    "Legal (8.5 x 14 in)": (8.5, 14.0),
    # more US trade sizes
    "Pocket (4 x 6 in)": (4.0, 6.0),
    "Trade (5.25 x 8 in)": (5.25, 8.0),
    "Textbook (7 x 10 in)": (7.0, 10.0),
    "Large (8 x 10 in)": (8.0, 10.0),
    "Square (8 x 8 in)": (8.0, 8.0),
    "Square (8.5 x 8.5 in)": (8.5, 8.5),
    "5.06 x 7.81 in": (5.06, 7.81),
    "6.69 x 9.61 in": (6.69, 9.61),
    "7.5 x 9.25 in": (7.5, 9.25),
    "8.25 x 11 in": (8.25, 11.0),
    # ISO and JIS
    "A6 (105 x 148 mm)": (105 / _MM, 148 / _MM),
    "B4 (250 x 353 mm)": (250 / _MM, 353 / _MM),
    "B5 (176 x 250 mm)": (176 / _MM, 250 / _MM),
    "B6 (125 x 176 mm)": (125 / _MM, 176 / _MM),
    "JIS B5 (182 x 257 mm)": (182 / _MM, 257 / _MM),
    "JIS B6 (128 x 182 mm)": (128 / _MM, 182 / _MM),
    # traditional British book sizes (metric) and paperbacks
    "A-format Paperback (111 x 178 mm)": (111 / _MM, 178 / _MM),
    "Penguin Small Paperback (111 x 181 mm)": (111 / _MM, 181 / _MM),
    "Crown Octavo (123 x 186 mm)": (123 / _MM, 186 / _MM),
    "Large Crown Octavo / B-format (129 x 198 mm)": (129 / _MM, 198 / _MM),
    "Demy Octavo (138 x 216 mm)": (138 / _MM, 216 / _MM),
    "Royal Octavo (156 x 234 mm, 6.14 x 9.21 in)": (156 / _MM, 234 / _MM),
    "Crown Quarto (189 x 246 mm, 7.44 x 9.69 in)": (189 / _MM, 246 / _MM),
    "Large Crown Quarto (201 x 258 mm)": (201 / _MM, 258 / _MM),
    "Demy Quarto (219 x 276 mm)": (219 / _MM, 276 / _MM),
    "Royal Quarto (237 x 312 mm)": (237 / _MM, 312 / _MM),
    "Custom": None,
}
CUSTOM_PAGE_MIN_IN, CUSTOM_PAGE_MAX_IN = 0.1, 200.0     # a custom finished page: 0.1 to 200 inches a side (PDF limit)
PAPERS = {"20 lb / 75 gsm (0.0040 in)": 0.0040,
          "21 lb / 80 gsm (0.0042 in)": 0.0042,          # (BF-020: the common A4 / European office paper)
          "24 lb / 90 gsm (0.0045 in)": 0.0045,
          "28 lb / 105 gsm (0.0050 in)": 0.0050,
          "32 lb / 120 gsm (0.0055 in)": 0.0055}
# BF-020: any other paper - the thickness of one sheet (a leaf: two pages), typed in inches or millimetres
# (measure ten sheets together and divide by ten, or take it from the paper's data sheet). gsm is a weight: the
# same weight can be thicker or thinner, so the thickness itself is asked for, never worked out from gsm.
PAPER_CUSTOM = "Custom thickness (type it below)"
PAPER_CHOICES = list(PAPERS) + [PAPER_CUSTOM]
PAPER_UNITS = ["in", "mm"]
PAPER_THICK_MIN_IN, PAPER_THICK_MAX_IN = 0.001, 0.05       # 0.025 to 1.27 mm a sheet


def paper_thickness_in(s, raw=None):
    """The thickness of one sheet in inches: from the paper list, or the custom thickness as typed (raw: the box's
    text, "0,1" too). Raises ValueError with a plain message when the custom thickness can't be used."""
    if s.get("paper") != PAPER_CUSTOM:
        return PAPERS.get(s.get("paper"), 0.004)
    unit = s.get("paper_thickness_unit") if s.get("paper_thickness_unit") in PAPER_UNITS else "in"
    v = s.get("paper_thickness") if raw is None else raw
    ex = "0.1" if unit == "mm" else "0.004"
    try:
        v = float(str(v).strip().replace(",", ".")) if not isinstance(v, bool) else None
    except (TypeError, ValueError):
        v = None
    if v is None or not math.isfinite(v) or v <= 0:
        raise ValueError(f"Paper thickness: type the thickness of one sheet in {unit} (for example {ex}).")
    inches = v / 25.4 if unit == "mm" else v
    if not PAPER_THICK_MIN_IN - 1e-12 <= inches <= PAPER_THICK_MAX_IN + 1e-12:
        raise ValueError(f"Paper thickness: {v:g} {unit} a sheet can't be right - paper is between 0.001 and 0.05 "
                         "in (0.025 and 1.27 mm) a sheet. Measure ten sheets together and divide by ten.")
    return inches


# BF-019: the settings a typography preset holds - how the text and its headings look, never what the book is
# (its text, chapters, title, author, pictures) or where and how it is printed (page size, margins, page numbers,
# paper, imposition, output). File > Save typography preset / Apply typography preset.
TYPOGRAPHY_KEYS = ("font_family", "heading_font", "dropcap_font", "heading_bold", "fallback_fonts",
                   "body_size", "line_spacing", "align", "indent", "para_space", "first_para_indent",
                   "title_size", "sub_size", "tp_title_size", "part_size", "tp_align", "ch_align", "part_align",
                   "chapter_label", "title_case", "chapter_sink", "ornament",
                   "drop_cap", "drop_cap_lines", "drop_cap_quote",
                   "hyph_lang", "hyph_min", "avoid_runts", "scene_break", "verse_style")
TYPOGRAPHY_MARK = "bookforge_typography_preset"            # (the file's own key, so it can be told apart)



def check_ranges(s, ranges):
    """ValueError in plain words when a number setting is outside what can be used: {key: (lowest, highest)}."""
    for key, (lo, hi) in ranges.items():
        v = float(s.get(key, DEFAULTS.get(key, lo)) or 0)
        if not lo <= v <= hi:                          # (not a number at all: never in the range either)
            import bf_forge
            raise ValueError(f"{bf_forge.LABELS[key]}: type a number from {lo:g} to {hi:g}.")


def page_size_inches(s):
    """The finished book page (width, height) in inches: a preset, or the custom size (checked)."""
    v = PAGE_SIZES.get(s["page_size"])
    if v is None:
        return custom_page_inches(s.get("custom_w"), s.get("custom_h"))
    return v


def custom_page_inches(w, h):
    """A custom finished page size in inches, checked: ordinary numbers from CUSTOM_PAGE_MIN_IN to CUSTOM_PAGE_MAX_IN."""
    out = []
    for name, v in (("width", w), ("height", h)):
        try:
            x = float(v.strip().replace(",", ".") if isinstance(v, str) else v)
        except (TypeError, ValueError):
            raise ValueError(f"Custom book page {name}: \u201c{v}\u201d isn't a number of inches.") from None
        if not math.isfinite(x) or not CUSTOM_PAGE_MIN_IN <= x <= CUSTOM_PAGE_MAX_IN:
            raise ValueError(f"Custom book page {name} must be between {CUSTOM_PAGE_MIN_IN:g} and "
                             f"{CUSTOM_PAGE_MAX_IN:g} inches (it is {v}).")
        out.append(x)
    return tuple(out)


# --------------------------------------------------------------------------
# Model
# --------------------------------------------------------------------------
@dataclass
class Block:
    kind: str            # para | verse | quote | head | scene | image
    text: str = ""       # markup for para/quote/head
    lines: list = field(default_factory=list)   # verse lines (markup)
    image: bytes = None
    image_name: str = ""
    bullet: str = ""     # list items: "\u2022", "1." ...
    depth: int = 0       # list nesting level
    label: str = ""      # author's notes: "Notes", "Chapter End Notes", "Summary" ...
    align: str = ""      # set in the editor: "" (style default) | left | center | right | justify
    indent: int = 0      # set in the editor: extra left indent, in steps of 0.25 in
    space: int = 0       # set in the editor: extra space above the paragraph, in points
    img_width: int = 0   # pictures: width as a % of the text width (0 = automatic size)
    img_place: str = ""  # pictures: "" in the text | "page" on a page of its own | "full" whole page, edge to edge
    note: str = ""       # a footnote's text (Word and PDF sources; its mark, e.g. "1"): the print PDF puts it at the
    #                      foot of the page (Phase 9); everywhere else it follows its paragraph, as before
    look: dict = None    # (3.0) pictures: what their type needs, and their edges and looks (bf_pictures.LOOK's keys;
    #                      img_place is one of bf_pictures.TYPES). None: nothing set. Never changed in place
    page_before: bool = False   # (2.5.0) "Start a new page before this paragraph" (Book Editor, Single pages): the
    #                             print PDF starts a new page here unless the page is still empty


def new_uid():
    import uuid
    return uuid.uuid4().hex[:12]


@dataclass
class Chapter:
    title: str
    label: str = ""      # e.g. "CHAPTER I" when the source splits label/title
    level: int = 1       # 0 = part, 1 = chapter
    blocks: list = field(default_factory=list)
    include: bool = True
    heading_kind: str = "head"   # what the heading was in the source: "head" (a heading) or "para" (a line)
    uid: str = field(default_factory=new_uid)   # stays the same when chapters are renamed or moved

    def display(self):
        if self.label and self.title:
            return f"{self.label} \u2014 {self.title}"
        return self.title or self.label


@dataclass
class Book:
    title: str = ""
    subtitle: str = ""
    author: str = ""
    credit: str = ""
    language: str = "en"
    chapters: list = field(default_factory=list)
    front_blocks: list = field(default_factory=list)
    fic_meta: list = field(default_factory=list)      # fanfic work info lines (markup)
    fic_summary: list = field(default_factory=list)   # Blocks
    fic_notes: list = field(default_factory=list)     # Blocks (work-level author's notes)
    # Changes made in "Edit contents": [{"uid", "title", "page", "show", "level", "custom"}] in display
    # order. Empty = the automatic contents. Saved in projects with the book.
    toc: list = field(default_factory=list)
    # Front & back pages edited in Specific Text Edit (see bf_matter): {key: {"blocks": [Block] or None,
    # "title": heading or None}}. Empty = every page made automatically, as before. Saved in projects.
    matter: dict = field(default_factory=dict)
    # Copies of the cover pictures, saved in projects so they still work if the picture files move
    cover_front: bytes = None
    cover_back: bytes = None
    # Copies of the page-number digit pictures ({"0": bytes ... "9": bytes}), saved in projects like the cover
    # pictures, used when the folder they came from isn't there any more
    pn_digits: dict = field(default_factory=dict)
    # A PDF whose own pages are printed as they are ("Keep the pages as they are"); no chapters then
    fixed_pdf: str = ""
    fixed_pages: int = 0
    # (2.2.0) Designed title page and contents page (bf_design): {"title": design, "contents": design}. Empty = the
    # automatic pages, as before. Saved in projects with the book (pictures inside), never in settings or presets.
    designs: dict = field(default_factory=dict)
    # (2.5.0) Forgemaster's record for this book (bf_ui_forge.forge_state): the settings you set yourself (locked),
    # the items left as they are, its last report and what Undo puts back. Empty = never used (not saved then).
    forge: dict = field(default_factory=dict)

    def active(self):
        return [c for c in self.chapters if c.include]


# --------------------------------------------------------------------------
# Markup helpers
# --------------------------------------------------------------------------
# Invisible / typographic-spacing characters that fonts often lack. Removing or
# normalising them changes spacing only, never the words themselves.
_INVISIBLE = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff\ufe0e\ufe0f\u00ad\u200a"), None)
_INVISIBLE.update({ord(c): " " for c in "\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u205f"})
_INVISIBLE[0x202F] = "\u00a0"                 # (a narrow no-break space: norm_ws keeps it where it holds two words together)
_INVISIBLE[0x2011] = "-"
# Control characters (the end mark of old DOS text files, rubbish from a copy): no letters, and one of them made the Word
# document fail and the e-book unreadable
_INVISIBLE.update(dict.fromkeys([*range(0x00, 0x09), *range(0x0E, 0x20), 0x7F, 0xFFFE, 0xFFFF]))
_INVISIBLE.update(dict.fromkeys(range(0xD800, 0xE000)))       # (half an emoji: Backspace in a Windows text box can leave one)


def no_halves(t):
    """Text without half characters, which no file can hold: two halves that belong together are joined, others removed."""
    if not re.search("[\ud800-\udfff]", t):
        return t
    return t.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "ignore")


def swap_in(new, path):
    """Put a finished file in another's place in one step. On Windows a file that OneDrive or a virus scanner is just reading can't be
    replaced for a moment: that is waited for."""
    for wait in (0.05, 0.1, 0.2, 0.4, 0.8):
        try:
            return os.replace(new, path)
        except PermissionError:
            if os.name != "nt":
                raise
            time.sleep(wait)
    os.replace(new, path)


# The joiners U+200C / U+200D inside Persian, Urdu, Hindi, Bengali... words are part of the spelling (they were removed,
# which joined letters that stand apart or built another letter group)
_JOINERS = re.compile("(?<=[\u0620-\u06ff\u0750-\u08ff\u0900-\u0dff])[\u200c\u200d](?=[\u0620-\u06ff\u0750-\u08ff\u0900-\u0dff])")


# Emoji (BF-010): the characters that can be emoji, and the sequences made of them - joined with U+200D (a family,
# a rainbow flag), with U+FE0F (shown as emoji), a skin tone, a keycap, a flag's two letters or tags. Inside such a
# sequence the joiner and the emoji mark are kept (the e-book, Word and web page show the joined emoji, the print
# PDF draws it as one picture or as its parts); anywhere else they are tidied away as before.
EMOJI_CHARS = ("\u00a9\u00ae\u203c\u2049\u2122\u2139\u2194-\u2199\u21a9\u21aa\u231a\u231b\u2328\u23cf"
               "\u23e9-\u23f3\u23f8-\u23fa\u24c2\u25aa\u25ab\u25b6\u25c0\u25fb-\u25fe\u2600-\u27bf"
               "\u2934\u2935\u2b05-\u2b07\u2b1b\u2b1c\u2b50\u2b55\u3030\u303d\u3297\u3299"
               "\U0001f000-\U0001f1e5\U0001f200-\U0001faff")
_E = f"[{EMOJI_CHARS}]"
_MOD = "[\U0001f3fb-\U0001f3ff]"
_RI = "[\U0001f1e6-\U0001f1ff]"
_TAGS = "[\U000e0020-\U000e007e]+\U000e007f"
EMOJI_UNIT = f"{_E}\ufe0f?{_MOD}?(?:{_TAGS})?"
EMOJI_SEQ_RE = re.compile(f"{_RI}{_RI}|[0-9#*]\ufe0f?\u20e3|{EMOJI_UNIT}(?:\u200d{EMOJI_UNIT})*")


def clean_chars(t):
    t = no_halves(t)
    if ("\u200c" in t or "\u200d" in t) and _JOINERS.search(t):
        out, last = [], 0
        for m in _JOINERS.finditer(t):
            out += [clean_chars(t[last:m.start()]), m.group(0)]
            last = m.end()
        return "".join(out) + clean_chars(t[last:])
    if "\u200d" not in t and "\ufe0f" not in t:
        return t.translate(_INVISIBLE)
    out, last = [], 0
    for m in EMOJI_SEQ_RE.finditer(t):          # an emoji sequence keeps its joiners and emoji marks (BF-010)
        if "\u200d" in m.group(0) or "\ufe0f" in m.group(0):
            out.append(t[last:m.start()].translate(_INVISIBLE))
            out.append(m.group(0).replace("\ufe0e", ""))
            last = m.end()
    out.append(t[last:].translate(_INVISIBLE))
    return "".join(out)


def esc(t):
    return html.escape(clean_chars(t), quote=False)


def esc_attr(t):
    """Text for a value in quotes (alt="...")."""
    return html.escape(clean_chars(t), quote=True)


# A no-break space that holds a mark to its word (French "Oui !", a dash, 10 000, 50 %) stays; any other is an ordinary
# space, as before (web pages use rows of them as padding). Without it a line could start with "!".
_NBSP = re.compile("(?<=[\u00ab\u2039])\u00a0(?=\\S)|(?<=[^\\s>])\u00a0(?=[!?:;%\u00bb\u203a\u2013\u2014])|(?<=\\d)\u00a0(?=\\d)")


def norm_ws(m):
    keep = "\u00a0" in m and _NBSP.search(m) is not None
    if keep:
        m = _NBSP.sub("\ue0fe", m)
    m = re.sub(r"\s+", " ", m)
    if keep:
        m = m.replace("\ue0fe", "\u00a0")
    m = re.sub(r"\s*<br/>\s*", "<br/>", m)
    for _ in range(4):
        # (a space in italics of its own is a space: "<i>really</i><i> </i><i>cool</i>" became "reallycool")
        m = re.sub(r" ?<(i|b|super|sub|strike|u)>(\s*)</\1>( ?)", lambda f: " " if f.group(0)[0] == " " or f.group(2) or f.group(3) else "", m)
        m = re.sub(r"^\s*(<br/>\s*)+|(\s*<br/>)+\s*$", "", m)
    return m.strip()


def plain(markup):
    t = re.sub(r"<br/>", "\n", markup)
    t = re.sub(r"<[^>]+>", "", t)
    return html.unescape(t)


ITAL = {"i", "em", "cite", "var", "dfn"}
BOLD = {"b", "strong"}
INLINE = ITAL | BOLD | {"a", "span", "sup", "sub", "small", "big", "u", "s",
                        "abbr", "br", "font", "code", "tt", "q", "ins",
                        "del", "mark", "label", "acronym", "strike", "img",
                        # (3.1.0: each of these in a <div>'s text started a new paragraph)
                        "kbd", "samp", "time", "data", "bdi", "bdo", "ruby", "wbr", "nobr", "math"}
SKIP = {"script", "noscript", "style", "head", "title", "meta", "link", "svg"}
# (3.1.0) tags that stand on lines of their own: they end an open <p> (_Page), and inside an inline tag their text is read as
# paragraphs of its own (walk)
BLOCKS = {"address", "article", "aside", "blockquote", "center", "details", "dialog", "dir", "div", "dl", "fieldset", "figcaption",
          "figure", "footer", "form", "h1", "h2", "h3", "h4", "h5", "h6", "header", "hgroup", "hr", "main", "menu", "nav", "ol", "p",
          "pre", "section", "table", "ul", "li", "dt", "dd", "tr", "td", "th", "caption"}


class _Page(BeautifulSoup):
    """(3.1.0) A page as a browser reads it when closing tags are missing: a new paragraph, heading or list ends the open <p>, a
    new <li> the open <li>, a new table cell or row the one before it. They were read one inside the other: a whole old web page
    became one paragraph, its words stuck together at every join and its chapters lost."""
    _P_SCOPE = {"table", "td", "th", "caption", "object", "button", "template", "svg", "math"}
    _SAME = {"li": ({"li"}, {"ul", "ol", "menu", "dir"}), "dt": ({"dt", "dd"}, {"dl"}), "dd": ({"dt", "dd"}, {"dl"}),
             "td": ({"td", "th"}, {"tr"}), "th": ({"td", "th"}, {"tr"}), "tr": ({"tr"}, set()),
             "tbody": ({"tbody", "thead", "tfoot"}, set()), "thead": ({"tbody", "thead", "tfoot"}, set()),
             "tfoot": ({"tbody", "thead", "tfoot"}, set())}

    def _end(self, names, scope):
        for i in range(len(self.tagStack) - 1, 0, -1):
            n = self.tagStack[i].name
            if n in names:
                self.endData()                              # (the text read so far belongs to the tag that ends)
                while len(self.tagStack) > i:
                    self.popTag()
                return
            if n in scope or n == "table":
                return

    def handle_starttag(self, name, *args, **kw):
        if name in self._SAME:
            self._end(*self._SAME[name])
        if name in BLOCKS:
            self._end({"p"}, self._P_SCOPE)
        return BeautifulSoup.handle_starttag(self, name, *args, **kw)


_HEAD_TAGS = {"title", "meta", "link", "style", "script", "base", "noscript", "template", "basefont", "object"}


def _one_body(page):
    """Everything a browser shows is in the page's <body>: also what comes when <head> isn't closed (a whole book was read as nothing),
    after </body>, and in the next pages of a file that was put together from several."""
    head = page.find("head")
    if page.body is None and head is not None:
        nodes = list(head.children)
        k = next((k for k, x in enumerate(nodes) if isinstance(x, Tag) and x.name not in _HEAD_TAGS or
                  type(x) is NavigableString and x.strip()), None)
        if k is not None:
            body = page.new_tag("body")
            for x in nodes[k:]:
                body.append(x.extract())
            head.insert_after(body)
    body = page.body
    if body is None or body.find_parent("head") is not None:
        return page
    node = body
    while node is not None and node is not page:
        for x in list(node.next_siblings):
            if isinstance(x, Tag) and x.name not in ("head", "frameset") and x.name not in _HEAD_TAGS:
                for b in ([x] if x.name not in ("html", "body") else x.find_all("body", recursive=x.name == "html") or [x]):
                    if b.name in ("html", "body"):
                        for y in list(b.children):
                            if not (isinstance(y, Tag) and y.name == "head"):
                                body.append(y.extract())
                    else:
                        body.append(b.extract())
            elif type(x) is NavigableString and x.strip():
                body.append(x.extract())
        node = node.parent
    return page


def _page(raw):
    page = _one_body(_Page(raw, "html.parser"))
    # Project Gutenberg's "enlarge" button under a picture (a link to the same picture, bigger): not a picture of the book
    for t in page.find_all("img", src=re.compile(r"(^|/)enlarge\.\w+$", re.I)):
        if t.parent is not None and t.parent.name == "a" and \
                re.search(r"\.(jpe?g|png|gif|webp)$", t.parent.get("href") or "", re.I):
            t.decompose()
    for t in page.find_all("img"):
        # a page saved from a website holds the picture's place with an empty one until it is scrolled to; the picture's own address
        # stands beside it
        src = (t.get("src") or "").strip()
        if src and not (src.startswith("data:") and len(src) < 400) and not re.search(
                r"(^|/)(blank|spacer|placeholder|lazy|loading|pixel|transparent|1x1)[\w-]*\.(gif|png|svg)$", src, re.I):
            continue
        sizes = []
        for part in re.split(r",\s+", t.get("data-srcset") or t.get("srcset") or ""):
            m = re.match(r"(\S+)(?:\s+([\d.]+)[wx])?\s*$", part.strip())
            if m:
                sizes.append((float(m.group(2) or 1), m.group(1)))
        other = next((t.get(a) for a in ("data-src", "data-lazy-src", "data-original", "data-lazy", "data-image-src") if (t.get(a) or "").strip()),
                     max(sizes)[1] if sizes else None)
        if other:
            t["src"] = other.strip()
    for t in page.find_all("object"):
        if (t.get("type") or "").startswith("image/") or re.search(r"\.(jpe?g|png|gif|webp|bmp)$", t.get("data") or "", re.I):
            if t.get("data") and t.find("img") is None:
                t.replace_with(page.new_tag("img", src=t["data"], alt=" ".join(t.get_text(" ").split())))
    return page


_LOOSE = BeautifulSoup("", "html.parser")           # (makes tags that belong to no page; one for each word took a third of the time)


def _has(node, names):
    """Is there a tag with one of these names in this one?"""
    return any(isinstance(d, Tag) and d.name in names for d in node.descendants)


def _box(*nodes):
    """Copies of some nodes in a tag of their own (for walk and inline_markup)."""
    x = _LOOSE.new_tag("x")
    for c in nodes:
        x.append(c.__copy__() if isinstance(c, Tag) else NavigableString(str(c)))
    return x


def _heading_lines(c):
    """A heading's words as [title], or [number line, title] when it says "Chapter 4" on a line of its own and its title under it
    (they were run together: "CHAPTER IV JONATHAN HARKER'S JOURNAL")."""
    whole = _heading_text(c)
    if not whole:
        return []
    first = None
    if c.find("br") is not None:
        copy_ = c.__copy__()
        for br in copy_.find_all("br"):
            br.replace_with("\ue0fd")
        rows = [r for r in (norm_ws(r).strip() for r in _heading_text(copy_).split("\ue0fd")) if r]
        first = rows[0] if len(rows) > 1 else None
    else:
        kids = [k for k in c.children if isinstance(k, Tag) or str(k).strip()]
        if len(kids) > 1 and isinstance(kids[0], Tag):
            first = _heading_text(kids[0])
            first = first if first and not NUM_RE.match(first) else None           # ("I am ..." isn't chapter one)
    if first and LABEL_RE.match(first) and whole.startswith(first) and whole[len(first):].strip():
        return [first, whole[len(first):].strip()]
    return [whole]


def _heading_text(c):
    """A heading's words (plain text), one space at every join."""
    if _has(c, ("ruby", "math")):
        return plain(norm_ws(inline_markup(c)).replace("<br/>", " "))
    return html.unescape(norm_ws(esc(c.get_text(" "))))


def _pictures(node, but=()):
    """The sources of the pictures in a tag, in their order: <img>, and the <image> of an SVG (a cover, a picture page)."""
    return [t.get("src") or t.get("xlink:href") or t.get("href") or "" for t in node.descendants
            if isinstance(t, Tag) and t.name.lower().split(":")[-1] in ("img", "image") and not any(t is b for b in but)]


def _picture_words(node):
    """The words a picture stands for (its alt text), for a heading that is only a picture; "" when they say nothing."""
    alt = " ".join(" ".join((t.get("alt") or "").split()) for t in node.find_all("img")).strip()
    if not 0 < len(alt) <= 120 or not re.search(r"\w", alt) or re.search(r"\.(png|jpe?g|gif|svg|webp|bmp)$", alt, re.I) or \
            alt.lower() in ("image", "picture", "cover", "logo", "decoration", "ornament", "illustration", "heading", "title",
                            "chapter heading", "header", "divider"):
        return ""
    return alt


def _math_text(t):
    """(3.1.0) A formula (MathML) as text: x = a/b, with raised and lowered letters. It was left out of the sentence."""
    n = t.name.lower().split(":")[-1]
    if n in ("annotation", "annotation-xml"):
        return ""
    kids = [k for k in t.children if isinstance(k, Tag)]
    if not kids:
        x = esc(" ".join(t.get_text().split()))
        return f" {x} " if n == "mo" and html.unescape(x) in tuple("=<>\u2264\u2265\u2260\u2248+\u2212-\u00b1\u00d7\u00f7\u2192\u00b7") else x
    p = [_math_text(k) for k in kids]

    def one(x):
        return f"({x.strip()})" if re.search(r"\s", x.strip()) else x.strip()
    if n == "mfrac" and len(p) == 2:
        return f"{one(p[0])}/{one(p[1])}"
    if n == "msup" and len(p) == 2:
        return f"{one(p[0])}<super>{p[1].strip()}</super>"
    if n == "msub" and len(p) == 2:
        return f"{one(p[0])}<sub>{p[1].strip()}</sub>"
    if n == "msubsup" and len(p) == 3:
        return f"{one(p[0])}<sub>{p[1].strip()}</sub><super>{p[2].strip()}</super>"
    if n == "msqrt":
        return "\u221a" + one("".join(p))
    if n == "mfenced":
        return esc(t.get("open", "(")) + ", ".join(p) + esc(t.get("close", ")"))
    if n in ("mtr", "mlabeledtr", "mtable"):
        return ("; " if n == "mtable" else ", ").join(x.strip() for x in p)
    return "".join(p)


def _ruby_text(t):
    """(3.1.0) The words with their reading behind them, as a browser without ruby shows them: \u6f22\u5b57\uff08\u304b\u3093\u3058\uff09. The readings
    were left out."""
    base, read = [], []
    for c in t.children:
        n = c.name.lower() if isinstance(c, Tag) else ""
        if n in ("rt", "rtc"):
            read.append(esc("".join(str(x) for x in c.descendants if isinstance(x, NavigableString) and not isinstance(x, Comment))))
        elif n != "rp" and not isinstance(c, Comment):
            base.append(inline_markup(_box(c)))
    a, b = "".join(base), " ".join("".join(read).split())
    if not b.strip():
        return a
    return f"{a}\uff08{b}\uff09" if re.search("[\u3040-\u30ff\u3400-\u9fff]", b) else f"{a}({b})"
PG_IDS = {"pg-header", "pg-footer", "pg-machine-header", "pg-start-separator",
          "pg-end-separator"}


def _classes(tag):
    c = tag.get("class") or []
    return " ".join(c).lower() if isinstance(c, list) else str(c).lower()


def _poem_class(c):
    """Is this a poem's class name? ("reverse", "universe"... only have the letters in them: a web page's boxes became verse)"""
    c = re.sub(r"(uni|re|con|di|in|tra|ob|ad|per|a|multi)vers[ei]", "", c)
    return any(k in c for k in ("poem", "verse", "stanza", "poetry"))


def _ital_class(c):
    """A class name for italics ("italic", "ital"), not "capital", "digital"..."""
    return "ital" in re.sub(r"(cap|dig|v|hosp|orb|rec|mar|gen)ital", "", c)


def _css_emph(tag):
    """(italic, bold) as the source's own styles show this tag: its style="" and its classes in the stylesheet (e-books made with
    InDesign, web pages saved from Google Docs... mark their italics and bold only there, and they were lost)."""
    import bf_keepfmt
    ctx = bf_keepfmt.emphasis()
    if ctx is None and not tag.get("style"):
        return False, False
    d = ctx._style(tag) if ctx is not None else bf_keepfmt._decls(tag.get("style"))
    return bf_keepfmt.is_italic(d), bf_keepfmt.is_bold(d)


def _list_style(tag):
    """A list's list-style-type, from its own style or the stylesheet."""
    import bf_keepfmt
    ctx = bf_keepfmt.emphasis()
    d = ctx._style(tag) if ctx is not None else bf_keepfmt._decls(tag.get("style"))
    v = (d.get("list-style-type") or d.get("list-style") or "").lower().split()
    return next((x for x in v if x.startswith(("lower-", "upper-"))), "")


def _ol_mark(n, typ):
    """A list number as the page shows it: 1. a. A. i. I. (type="a" and list-style-type)"""
    if typ in ("a", "lower-alpha", "lower-latin"):
        return list_number(n, "lowerLetter")
    if typ in ("A", "upper-alpha", "upper-latin"):
        return list_number(n, "upperLetter")
    if typ in ("i", "lower-roman"):
        return list_number(n, "lowerRoman")
    if typ in ("I", "upper-roman"):
        return list_number(n, "upperRoman")
    return f"{n}."


def list_number(n, fmt):
    """n as Word and web pages number lists: 27 = aa, 4 = iv; anything out of their range as 1, 2, 3."""
    if fmt in ("lowerLetter", "upperLetter") and 0 < n <= 780:
        c = chr(ord("a") + (n - 1) % 26) * ((n - 1) // 26 + 1)
        return (c.upper() if fmt == "upperLetter" else c) + "."
    if fmt in ("lowerRoman", "upperRoman") and 0 < n < 4000:
        vals = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"),
                (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
        r, x = "", n
        for v, sym in vals:
            while x >= v:
                r, x = r + sym, x - v
        return (r.lower() if fmt == "lowerRoman" else r) + "."
    if fmt in ("cardinalText", "ordinalText") and 0 < n < 100:       # (Word's "Chapter One")
        ones = ("One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve Thirteen Fourteen Fifteen Sixteen Seventeen "
                "Eighteen Nineteen").split()
        tens = "Twenty Thirty Forty Fifty Sixty Seventy Eighty Ninety".split()
        w = ones[n - 1] if n < 20 else tens[n // 10 - 2] + (f"-{ones[n % 10 - 1]}" if n % 10 else "")
        if fmt == "ordinalText":
            for a, b in (("One", "First"), ("Two", "Second"), ("Three", "Third"), ("Five", "Fifth"), ("Eight", "Eighth"),
                         ("Nine", "Ninth"), ("Twelve", "Twelfth"), ("ty", "tieth"), ("", "th")):
                if w.endswith(a):
                    w = w[:len(w) - len(a)] + (b.lower() if a[:1].isupper() and "-" in w else b)
                    break
        return w + "."
    if fmt == "ordinal":
        return f"{n}{'th' if n % 100 in (11, 12, 13) else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}."
    if fmt == "decimalZero":
        return f"{n:02d}."
    return f"{n}."


BACK_ARROWS = re.compile(r"^[\s\u21a9\u21aa\u2191\u2934\u2b11\u21b5\u2b8c\ufe0e\ufe0f^]+$")


def _semantics(tag):
    return " ".join(str(tag.get(k, "")) for k in ("epub:type", "role", "class", "rel")).lower()


def _is_backlink(tag):
    sem = _semantics(tag)
    if "backlink" in sem or "footnote-back" in sem or "footnote-return" in sem:
        return True
    return bool(BACK_ARROWS.match(tag.get_text() or "")) and bool(tag.get_text().strip())


def _is_noteref(tag):
    sem = _semantics(tag)
    if "noteref" in sem or "footnote-ref" in sem or "fnref" in sem:
        return tag.find("sup") is None and tag.parent is not None and tag.parent.name != "sup"
    return False


def _keepfmt_ctx():
    """The "keep the source's look" context while a file is read with that option on, else None."""
    import bf_keepfmt
    return bf_keepfmt.current()


def inline_markup(node):
    out = []
    for c in node.children:
        if isinstance(c, Comment):
            continue
        if isinstance(c, NavigableString):
            if type(c) in (NavigableString, CData):
                out.append(esc(str(c)))
            continue
        if not isinstance(c, Tag):
            continue
        n = c.name.lower()
        if n in SKIP or n == "img":
            continue
        if n == "a" and _is_backlink(c):
            continue
        if n == "math":
            out.append(_math_text(c) or esc(c.get("alttext") or ""))
            continue
        if n == "ruby":
            out.append(_ruby_text(c))
            continue
        if n in BLOCKS and out:                            # (3.1.0: "One" and "Two" in a table cell were "OneTwo")
            out.append(" ")
        kf = _keepfmt_ctx()
        kf_o, kf_c = kf.span_font(c) if kf is not None and n != "br" else ("", "")
        blockish = n != "br" and _layout_block(c)        # shown on a line of its own (BF-013)
        if blockish and out and not "".join(out).rstrip().endswith("<br/>"):
            out.append("<br/>")
        start = len(out)
        css_i, css_b = _css_emph(c) if n not in ITAL and n not in BOLD and n != "br" else (False, False)
        if n == "br":
            out.append("<br/>")
        elif n == "a" and _is_noteref(c):
            out.append("<super>" + inline_markup(c) + "</super>")
        elif n in ITAL or (n == "span" and (_ital_class(_classes(c)) or
                           "italic" in (c.get("style") or "").lower())):
            out.append("<i>" + inline_markup(c) + "</i>")
            css_i = False
        elif n in BOLD or (n == "span" and "bold" in _classes(c)):
            out.append("<b>" + inline_markup(c) + "</b>")
            css_b = False
        elif n in ("s", "strike", "del") or (n == "span" and (
                "line-through" in (c.get("style") or "").lower() or "strike" in _classes(c))):
            out.append("<strike>" + inline_markup(c) + "</strike>")
        elif n in ("u", "ins") or (n == "span" and (
                "underline" in (c.get("style") or "").lower() or "underline" in _classes(c))):
            out.append("<u>" + inline_markup(c) + "</u>")
        elif n == "sup":
            out.append("<super>" + inline_markup(c) + "</super>")
        elif n == "sub":
            out.append("<sub>" + inline_markup(c) + "</sub>")
        elif n == "q":                             # (a browser puts the quotation marks round it: they were left out)
            m = inline_markup(c)
            bare = plain(m).strip()[:1] in tuple("\"'\u201c\u2018\u00ab\u201e\u300c\u300e")
            a, z = ("\u2018", "\u2019") if c.find_parent("q") is not None else ("\u201c", "\u201d")
            out.append(m if bare or not m.strip() else a + m + z)
        else:
            out.append(inline_markup(c))
        if (css_i or css_b) and "".join(out[start:]).strip():
            seg = "".join(out[start:])
            seg = f"<i>{seg}</i>" if css_i else seg
            out[start:] = [f"<b>{seg}</b>" if css_b else seg]
        if kf_o:                                   # the source's own font/size/colour for this tag
            seg = "".join(out[start:])
            del out[start:]
            out.append(kf_o + seg + kf_c if seg.strip() else seg)
        if blockish:
            out.append("<br/>")
        elif n in BLOCKS:
            out.append(" ")
    return "".join(out)


def _dress(c):
    """(before, after): what inline_markup puts round the words of this inline tag (its italics, colour...)."""
    hole = "\ue0ff"
    x = BeautifulSoup("", "html.parser")
    t = x.new_tag(c.name, attrs=dict(c.attrs))
    t.string = hole
    a, _h, b = inline_markup(_box(t)).partition(hole)
    return a, b


# --------------------------------------------------------------------------
# HTML walker -> flat event list
#   ("head", level, text) ("para", markup) ("verse", lines) ("quote", markup)
#   ("scene",) ("image", src)
# --------------------------------------------------------------------------
BOILER_TYPES = {"imprint", "colophon", "copyright-page", "titlepage", "halftitlepage"}


def _is_pg(tag):
    if tag.get("id") in PG_IDS:
        return True
    c = _classes(tag)
    if "pg-boilerplate" in c or "pgheader" in c:
        return True
    types = set(str(tag.get("epub:type", "")).lower().split())
    return bool(types & BOILER_TYPES)


def _verse_lines(tag):
    # (the outermost ones: <p class="stanza-line"> in a stanza is a line of it, not a stanza of its own)
    all_st = tag.find_all(lambda t: isinstance(t, Tag) and "stanza" in _classes(t))
    ids = {id(t) for t in all_st} | ({id(tag)} if "stanza" in _classes(tag) else set())
    stanzas = [t for t in all_st if not any(id(p) in ids for p in t.parents)]
    if stanzas:                                    # a title over them, a name under them: lines of their own (they were lost)
        groups = []

        def gather(node):
            loose = []
            for ch in node.children:
                if any(ch is t for t in stanzas) or (isinstance(ch, Tag) and any(ch is p for t in stanzas for p in t.parents)):
                    if loose:
                        groups.append(_box(*loose))
                        loose = []
                    if any(ch is t for t in stanzas):
                        groups.append(ch)
                    else:
                        gather(ch)
                elif not isinstance(ch, Comment):
                    loose.append(ch)
            if loose:
                groups.append(_box(*loose))
        gather(tag)
        stanzas = [g for g in groups if g.get_text(strip=True)]
    stanzas = stanzas or [tag]
    lines = []
    for st in stanzas:
        if lines:
            lines.append("")
        buf = []
        for ch in st.children:
            if isinstance(ch, Tag) and ch.name.lower() not in ("br",) and \
                    ch.name.lower() not in INLINE:
                if buf:
                    lines.extend(x for x in norm_ws("".join(buf)).split("<br/>") if x)
                    buf = []
                t = norm_ws(inline_markup(ch))
                lines.extend(x for x in t.split("<br/>") if x)
            elif isinstance(ch, Tag):
                if ch.name.lower() == "br":
                    buf.append("<br/>")
                else:
                    tmp = BeautifulSoup("", "html.parser")
                    wrap = tmp.new_tag("x")
                    wrap.append(ch.__copy__())
                    buf.append(inline_markup(wrap))
            elif type(ch) is NavigableString:
                buf.append(esc(str(ch)))
        if buf:
            lines.extend(x for x in norm_ws("".join(buf)).split("<br/>") if x)
    while lines and lines[-1] == "":
        lines.pop()
    return lines


def _stanza(p, alone=True):
    """A <p> that is a stanza - its lines each in a <span> with <br/> between them, or lines with <br/> in a part of the book that says
    it is verse (epub:type) - as its lines, or None. (Every stanza was a paragraph, its first line set in.)"""
    kids = [x for x in p.children if isinstance(x, Tag) or type(x) is NavigableString and x.strip()]
    breaks = sum(1 for x in kids if isinstance(x, Tag) and x.name == "br")
    if alone and breaks < 2 and kids and all(isinstance(x, Tag) and x.name in ("span", "br") for x in kids) and len(kids) == 2 * breaks + 1:
        # a stanza of one line or two: when the one above or below it is a stanza
        for near in (p.previous_siblings, p.next_siblings):
            for t in (x for x in near if isinstance(x, Tag)):
                if t.name != "p" or not t.find("span", recursive=False) or \
                        not all(x.name in ("span", "br") if isinstance(x, Tag) else not x.strip() for x in t.children):
                    break
                if _stanza(t, False):
                    return [norm_ws(inline_markup(_box(x))) for x in kids if x.name == "span"]
    if not breaks:
        return None
    kinds = " ".join(str(t.get("epub:type") or "") for t in [p, *p.parents] if isinstance(t, Tag))
    said = re.search(r"z3998:(verse|poem|song|hymn|lyrics|sonnet|ballad)", kinds) is not None
    spans = [x for x in kids if isinstance(x, Tag) and x.name == "span"]
    if len(spans) + breaks == len(kids) and len(spans) >= 2 and breaks >= len(spans) - 1 and (said or breaks >= 2):
        out = []
        for x in spans:
            line = norm_ws(inline_markup(_box(x)))
            step = re.search(r"(?:^|\s)i(\d)(?:\s|$)", _classes(x))      # (class="i2": this line stands two steps in)
            out += [("&#160;" * (3 * int(step.group(1))) if step and line else "") + line]
        return [x for x in out if x] or None
    if said:
        return [x for x in norm_ws(inline_markup(p)).split("<br/>") if x.strip()] or None
    return None


def _poem_parts(tag):
    """A poem's box as its headings with the lines between them in boxes of their own."""
    whole = BeautifulSoup("", "html.parser")
    out = whole.new_tag("div")
    box = [None]

    def add(node):
        for ch in list(node.children):
            if isinstance(ch, Tag) and re.fullmatch(r"h[1-6]", ch.name.lower()):
                box[0] = None
                out.append(ch.__copy__())
            elif isinstance(ch, Tag) and ch.find(re.compile(r"^h[1-6]$")) is not None:
                add(ch)
            elif not isinstance(ch, Comment) and (isinstance(ch, Tag) or str(ch).strip()):
                if box[0] is None:
                    box[0] = whole.new_tag("div")
                    box[0]["class"] = ["poem"]
                    out.append(box[0])
                box[0].append(ch.__copy__() if isinstance(ch, Tag) else NavigableString(str(ch)))
    add(tag)
    return out


NOTE_WORDS = {"notes", "note", "endnotes", "end-notes", "chapter-notes", "chapternotes", "summary",
              "authors-note", "author-note", "authors-notes", "authornote", "fff_chapter_notes",
              "fff_head_notes", "fff_foot_notes", "fff_chapter_summary", "chapter-summary"}
BULLETS = ("\u2022", "\u2013", "\u2022")


def _note_kind(tag):
    """'notes' / 'summary' when an element is an author's-note box (AO3, FanFicFare...), else None."""
    sem = _semantics(tag)
    if any(k in sem for k in ("endnote", "footnote", "rearnote")) and "fff" not in sem:
        return None                      # real endnotes (Standard Ebooks etc.) stay as text
    words = set(_classes(tag).replace(",", " ").split()) | {str(tag.get("id", "")).lower()}
    if not words & NOTE_WORDS:
        return None
    return "summary" if any("summary" in w for w in words) else "notes"


def _box_look(node):
    """(open, close, fmt) of the kept look for text that sits loose in a box (a <div> of a chat or e-mail layout,
    not in a <p>): the box's own colour / font, or the ones it gets from enclosing boxes, and its alignment."""
    kf = _keepfmt_ctx()
    if kf is None or not isinstance(node, Tag) or node.name in ("body", "html", "[document]"):
        return "", "", None
    o, c = kf.block_font(node, box=True)
    return o, c, (kf.block_fmt(node, box=True) or None)


def _layout_block(tag):
    """True when the page's stylesheet shows this inline tag on lines of its own (bf_keepfmt.layout)."""
    import bf_keepfmt
    lay = bf_keepfmt.layout()
    return lay is not None and tag.name in ("span", "a", "b", "i", "em", "strong", "small", "big", "cite") and \
        lay.is_block(tag)


def _para_emph(p):
    """(italic, bold) for a whole paragraph the source's styles show so - unless that is how most of the page looks."""
    it, bo = _css_emph(p)
    if not it and not bo:
        return False, False
    import bf_keepfmt
    root = p
    while root.parent is not None and root.name not in ("body", "[document]"):
        root = root.parent
    share = bf_keepfmt.emph_share(root, _css_emph)
    return it and share[0] <= 0.5, bo and share[1] <= 0.5


PICTURES_IN_PLACE = []      # set while a web page is read with "Include pictures" on (BF-011)


_TALL = ["h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "dl", "table", "blockquote", "hr", "pre"]


def _several(cell):
    """Does a table cell or a <dd> hold paragraphs of its own (more than one, a heading, a list...)? Then it is read as such."""
    return cell.find(_TALL) is not None or sum(1 for p in cell.find_all(["p", "div"]) if p.get_text(strip=True)
                                               and p.find(["p", "div"]) is None) > 1


def _walk_dl(c, out, strip_pg, depth):
    """Words and their meanings: "<b>word</b> meaning"."""
    term = None
    for ch in c.children:
        if not isinstance(ch, Tag):
            if type(ch) is NavigableString and ch.strip():
                out.append(("para", norm_ws(esc(str(ch)))))
            continue
        n = ch.name.lower()
        if n == "div":                                       # (3.1.0: <dl><div><dt>... was left out)
            if term:
                out.append(("para", term))
                term = None
            _walk_dl(ch, out, strip_pg, depth)
        elif n == "dt":
            if term:
                out.append(("para", term))
            term = norm_ws(inline_markup(ch))
            out.extend(("image", src) for src in _pictures(ch))
        elif n == "dd" and _several(ch):
            sub = []
            walk(ch, sub, strip_pg, depth)
            if term and sub and sub[0][0] == "para":
                sub[0] = ("para", f"<b>{term}</b> " + sub[0][1]) + tuple(sub[0][2:])
            elif term:
                out.append(("para", term))
            term = None
            out.extend(sub)
        elif n == "dd":
            out.append(("para", (f"<b>{term}</b> " if term else "") + norm_ws(inline_markup(ch))))
            term = None
            out.extend(("image", src) for src in _pictures(ch))
        elif n not in SKIP:
            if term:
                out.append(("para", term))
                term = None
            walk(_box(ch), out, strip_pg, depth)
    if term:
        out.append(("para", term))


def _walk_table(c, out, strip_pg, depth):
    """A table: each row on a line, its cells beside each other. A cell with paragraphs, headings or lists (a page laid out with
    a table) is read as the text it is (3.1.0: it became one paragraph with the words stuck together; a table in a table was
    read twice; captions and pictures were left out)."""
    def mine(t):
        return t.find_parent("table") is c
    for cap in c.find_all("caption"):
        if mine(cap):
            walk(cap, out, strip_pg, depth)
    for tr in c.find_all("tr"):
        if not mine(tr):
            continue
        tds = [td for td in tr.find_all(["td", "th"]) if td.find_parent("tr") is tr]
        if any(_several(td) for td in tds):
            for td in tds:
                walk(td, out, strip_pg, depth)
            continue
        cells = [norm_ws(inline_markup(td)) for td in tds]
        cells = [x for x in cells if x]
        if cells:
            out.append(("para", "\u2003".join(cells)))
        out.extend(("image", src) for td in tds for src in _pictures(td))


def walk(node, out, strip_pg, depth=0):
    buf = []
    look = []

    def flush():
        if buf:
            m = norm_ws("".join(buf))
            if m:
                if not look:
                    look.append(_box_look(node))
                    em = _para_emph(node) if node.name in ("div", "center", "li", "td", "dd", "figcaption") else (False, False)
                    look.append((("<b>" if em[1] else "") + ("<i>" if em[0] else ""),
                                 ("</i>" if em[0] else "") + ("</b>" if em[1] else "")))
                o, cl, fmt = look[0]
                m = look[1][0] + m + look[1][1]
                out.append(("para", o + m + cl, fmt) if fmt else ("para", o + m + cl))
            buf.clear()

    lvl = 2
    for c in node.children:
        if isinstance(c, Comment):
            continue
        if isinstance(c, NavigableString):
            if type(c) in (NavigableString, CData):
                buf.append(esc(str(c)))
            continue
        if not isinstance(c, Tag):
            continue
        n = c.name.lower()
        if n.split(":")[-1] == "svg":                      # (3.1.0: a picture page made with SVG was left out)
            pics = _pictures(c)
            if pics:
                flush()
                out.extend(("image", src) for src in pics)
            continue
        if n in SKIP:
            continue
        if strip_pg and _is_pg(c):
            flush()
            continue
        if n in INLINE and n not in ("img", "math") and _has(c, BLOCKS):
            # (3.1.0) <font>, <a name>, <span>... round whole paragraphs and headings: they became one paragraph
            flush()
            sub = []
            walk(c, sub, strip_pg, depth)
            a, z = _dress(c)
            for ev in sub:
                if a and ev[0] in ("para", "quote", "item", "subtitle") and ev[1]:
                    ev = (ev[0], a + ev[1] + z) + tuple(ev[2:])
                elif a and ev[0] == "verse":
                    ev = ("verse", [a + x + z if x else x for x in ev[1]])
                out.append(ev)
            continue
        if n in INLINE and n != "img":
            if n == "br":
                buf.append("<br/>")
            elif _layout_block(c):                 # a name, time stamp... shown on a line of its own (BF-013)
                flush()
                tmp = _LOOSE.new_tag("x")
                tmp.append(c.__copy__())
                buf.append(inline_markup(tmp))
                flush()
            else:
                tmp = _LOOSE.new_tag("x")
                tmp.append(c.__copy__())
                buf.append(inline_markup(tmp))
            for src in _pictures(c):
                flush()
                out.append(("image", src))
            continue
        flush()
        cls = _classes(c)
        nk = _note_kind(c) if n in ("div", "section", "aside", "blockquote") else None
        if nk:
            sub = []
            walk(c, sub, strip_pg, depth)
            out.append(("note_open", nk))
            out.extend(sub)
            out.append(("note_close",))
            continue
        if n in ("header", "hgroup") and c.find(re.compile(r"^h[1-6]$")):
            kids = []                      # (<header><hgroup>number, title</hgroup>, a motto</header>: the title was a paragraph)
            for ch in c.children:
                if isinstance(ch, Tag) and ch.name.lower() in ("header", "hgroup") and ch.find(re.compile(r"^h[1-6]$")):
                    kids.extend(ch.children)
                else:
                    kids.append(ch)
            for ch in kids:
                if not isinstance(ch, Tag):
                    if type(ch) is NavigableString and ch.strip():
                        out.append(("para", norm_ws(esc(str(ch)))))
                    continue
                cn = ch.name.lower()
                if re.fullmatch(r"h[1-6]", cn):
                    for t in _heading_lines(ch) or [_picture_words(ch)]:
                        if t:
                            out.append(("head", int(cn[1]), t))
                            lvl = int(cn[1])
                    out.extend(("image", src) for src in _pictures(ch))
                elif cn in ("p", "div", "span"):
                    m = norm_ws(inline_markup(ch))
                    pics = _pictures(ch)
                    if pics or not m:
                        if m:
                            out.append(("subtitle", m))
                        out.extend(("image", src) for src in pics)
                        continue
                    et = str(ch.get("epub:type", "")).lower().split()
                    if "title" in et and len(plain(m)) < 90:
                        out.append(("head", lvl, plain(m)))
                    else:
                        out.append(("subtitle", m))
                elif cn == "blockquote":
                    sub = []
                    walk(ch, sub, strip_pg, depth)
                    out.extend(("quote",) + tuple(ev[1:]) if ev[0] == "para" else ev for ev in sub)
                else:
                    walk(ch, out, strip_pg, depth)
        elif re.fullmatch(r"h[1-6]", n):
            for t in _heading_lines(c) or [_picture_words(c)]:
                if t:
                    out.append(("head", int(n[1]), t))
            out.extend(("image", src) for src in _pictures(c))      # (3.1.0: a chapter heading that is a picture was left out)
        elif n == "img":
            out.append(("image", c.get("src", "")))
        elif n == "pre":
            lines = [esc(l.rstrip()) for l in c.get_text().split("\n")]
            while lines and not lines[0].strip():
                lines.pop(0)
            while lines and not lines[-1].strip():
                lines.pop()
            lines = [re.sub(r"\s+", " ", l).strip() for l in lines]
            if lines:
                out.append(("verse", lines))
        elif n == "div" and _poem_class(cls) and c.find(re.compile(r"^h[1-6]$")) is not None and "stanza" not in cls:
            walk(_poem_parts(c), out, strip_pg, depth)     # (a poem's own heading is a heading: it became a line of verse)
        elif n == "div" and _poem_class(cls):
            lines = _verse_lines(c)
            if lines:
                out.append(("verse", lines))
            out.extend(("image", src) for src in _pictures(c))
        elif n == "p" and _stanza(c) and not _pictures(c):
            lines = _stanza(c)
            above = next((x for x in c.previous_siblings if isinstance(x, Tag)), None)
            if out and out[-1][0] == "verse" and above is not None and above.name == "p" and _stanza(above):
                out[-1] = ("verse", out[-1][1] + [""] + lines)          # (the next stanza of the same poem)
            else:
                out.append(("verse", lines))
        elif n == "p":
            kf = _keepfmt_ctx()
            o, cl = kf.block_font(c) if kf is not None else ("", "")
            fmt = kf.block_fmt(c) if kf is not None else None

            em_i, em_b = _para_emph(c)

            def para(m):
                m = norm_ws(m)
                if m:
                    m = f"<i>{m}</i>" if em_i else m
                    m = f"<b>{m}</b>" if em_b else m
                    out.append(("para", o + m + cl, fmt) if fmt else ("para", o + m + cl))
            direct = [x for x in c.children if isinstance(x, Tag) and x.name.lower() == "img"] \
                if PICTURES_IN_PLACE else []
            if direct:                             # pictures between the words: in their place (BF-011)
                part = _LOOSE.new_tag("x")
                for x in list(c.children):
                    if isinstance(x, Tag) and x.name.lower() == "img":
                        para(inline_markup(part))
                        part = _LOOSE.new_tag("x")
                        out.append(("image", x.get("src", "")))
                    else:
                        part.append(x.__copy__() if isinstance(x, Tag) else NavigableString(str(x))
                                    if type(x) is NavigableString else x.__copy__())
                para(inline_markup(part))
            else:
                para(inline_markup(c))
            for src in _pictures(c, but=direct):
                out.append(("image", src))
        elif n == "hr":
            out.append(("scene",))
        elif n == "blockquote":
            sub = []
            walk(c, sub, strip_pg, depth)
            for ev in sub:
                out.append(("quote",) + tuple(ev[1:]) if ev[0] == "para" else ev)
        elif n in ("ul", "ol"):
            try:
                start = int(c.get("start") or (sum(1 for x in c.children if isinstance(x, Tag) and x.name == "li")
                                               if n == "ol" and c.has_attr("reversed") else 1))
            except ValueError:
                start = 1
            step = -1 if n == "ol" and c.has_attr("reversed") else 1
            num = start - step
            typ = c.get("type") or _list_style(c)            # (a. b. c. was printed 1. 2. 3.)
            for li in c.children:
                sub = []
                if not isinstance(li, Tag):
                    if type(li) is NavigableString and li.strip():
                        out.append(("item", norm_ws(esc(str(li))), "", depth))
                    continue
                if li.name.lower() != "li":                  # (3.1.0: a list right in a list, words between the points)
                    walk(_box(li), sub, strip_pg, depth + 1)
                    out.extend(("item", ev[1], "", depth) if ev[0] == "para" else ev for ev in sub)
                    continue
                try:
                    num = int(li.get("value"))
                except (TypeError, ValueError):
                    num += step
                walk(li, sub, strip_pg, depth + 1)
                bullet = BULLETS[depth % 3] if n == "ul" else _ol_mark(num, typ)
                if sub and sub[0][0] == "para":
                    out.append(("item", sub[0][1], bullet, depth))
                    sub = sub[1:]
                else:
                    out.append(("item", "", bullet, depth))
                for ev in sub:      # further paragraphs of the same item line up with its text
                    out.append(("item", ev[1], "", depth) if ev[0] == "para" else ev)
        elif n == "dl":
            _walk_dl(c, out, strip_pg, depth)
        elif n == "table":
            _walk_table(c, out, strip_pg, depth)
        else:
            walk(c, out, strip_pg, depth)
    flush()


# --------------------------------------------------------------------------
# Events -> Book
# --------------------------------------------------------------------------
START_RE = re.compile(r"\*\*\*\s*START OF (THE|THIS) PROJECT GUTENBERG|^\s*\*END\*?\s*THE SMALL PRINT", re.I)
END_RE = re.compile(r"(\*\*\*\s*END OF (THE|THIS) PROJECT GUTENBERG|"
                    r"^\s*End of (the )?Project Gutenberg|FULL PROJECT GUTENBERG LICEN[CS]E)", re.I)
BYLINE_RE = re.compile(r"^\s*((translated|illustrated|edited|written|retold)\s+)?by\s", re.I)
CONTENTS_RE = re.compile(r"^\s*(table of )?contents\.?\s*$|^\s*list of (illustrations|plates)\.?\s*$", re.I)
NUM_WORDS = (r"(?:(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|"
             r"fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|"
             r"ninety|hundred|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|last|final)"
             r"(?:[- ](?:one|two|three|four|five|six|seven|eight|nine|first|second|third|fourth|fifth|"
             r"sixth|seventh|eighth|ninth))?)")
LABEL_RE = re.compile(r"^\s*((chapter|chap\.|part|book|section|canto|letter|stave|act)\s+"
                      r"([ivxlcdm]+|\d+|" + NUM_WORDS + r")\.?|[ivxlcdm]+\.?|\d+\.?)\s*$", re.I)
# AO3 / fanfic page labels that start with "Chapter" but are not chapters
AO3_LABEL_RE = re.compile(r"^\s*(chapter\s+(summary|notes|end\s+notes|text)|(work\s+)?(end\s+)?notes|"
                          r"summary|author'?s'?\s+notes?)\s*:?\s*$", re.I)
PARA_CHAPTER_RE = re.compile(r"^\s*(chapter|part|prologue|epilogue|interlude)\b.{0,50}$", re.I)
# (3.1.0) headings of what comes before chapter 1 and belongs to the book, in the languages BookForge knows
OPENING_RE = re.compile(
    r"^\W*(prologue|prelude|preface|foreword|introduction|prolog|vorwort|einleitung|einf\u00fchrung|pr\u00e9lude|pr\u00e9face|avant-propos|"
    r"pr\u00f3logo|prefacio|introducci\u00f3n|pref\u00e1cio|introdu\u00e7\u00e3o|prologo|prefazione|introduzione|proloog|voorwoord|inleiding|"
    r"wst\u0119p|przedmowa|\u00f6ns\u00f6z|giri\u015f|l\u1eddi n\u00f3i \u0111\u1ea7u|l\u1eddi m\u1edf \u0111\u1ea7u|m\u1edf \u0111\u1ea7u|\u043f\u0440\u043e\u043b\u043e\u0433|\u043f\u0440\u0435\u0434\u0438\u0441\u043b\u043e\u0432\u0438\u0435|\u0432\u0432\u0435\u0434\u0435\u043d\u0438\u0435|\u0432\u0441\u0442\u0443\u043f\u043b\u0435\u043d\u0438\u0435|"
    r"\u043f\u0435\u0440\u0435\u0434\u043c\u043e\u0432\u0430|\u03c0\u03c1\u03cc\u03bb\u03bf\u03b3\u03bf\u03c2|\u03b5\u03b9\u03c3\u03b1\u03b3\u03c9\u03b3\u03ae|\u5e8f\u7ae0|\u5e8f\u5e55|\u5e8f\u8a00|\u5e8f\u6587|\u524d\u8a00|\u5f15\u5b50|\u6954\u5b50|\u30d7\u30ed\u30ed\u30fc\u30b0|\u306f\u3058\u3081\u306b|\u307e\u3048\u304c\u304d|\ud504\ub864\ub85c\uadf8|\uba38\ub9ac\ub9d0|\uc11c\ubb38|"
    r"\u0645\u0642\u062f\u0645\u0629|\u062a\u0645\u0647\u064a\u062f|\u05d4\u05e7\u05d3\u05de\u05d4|\u05e4\u05e8\u05d5\u05dc\u05d5\u05d2|\u092a\u094d\u0930\u0938\u094d\u0924\u093e\u0935\u0928\u093e|\u09ad\u09c2\u09ae\u09bf\u0995\u09be)\W*$", re.I)
FIC_FRONT_RE = re.compile(r"^\s*(preface|afterword)\s*$", re.I)


# --------------------------------------------------------------------------
# Your own chapter / part words (BF-001), any language and script
# --------------------------------------------------------------------------
def keyword_list(text):
    """"Глава, Capítulo; Chapitre" -> ["Глава", "Capítulo", "Chapitre"] (commas, semicolons or new lines)."""
    out = []
    for w in re.split(r"[,;\n\u060c\u3001\uff0c]+", text or ""):          # (also the Arabic and CJK commas)
        w = unicodedata.normalize("NFC", " ".join(w.split()))
        if w and w.lower() not in (x.lower() for x in out):
            out.append(w)
    return out


# Book content languages (BF-002): the 11 languages, as standard tags, with their names in that language.
CONTENT_LANGUAGES = (("en", "English"), ("zh-Hans", "\u4e2d\u6587\uff08\u7b80\u4f53\uff09"), ("es", "Espa\u00f1ol"),
                     ("hi", "\u0939\u093f\u0928\u094d\u0926\u0940"), ("pt", "Portugu\u00eas (Brasil)"),
                     ("bn", "\u09ac\u09be\u0982\u09b2\u09be"), ("ru", "\u0420\u0443\u0441\u0441\u043a\u0438\u0439"),
                     ("ja", "\u65e5\u672c\u8a9e"), ("pa-Arab-PK", "\u067e\u0646\u062c\u0627\u0628\u06cc (\u0634\u0627\u06c1\u0645\u06a9\u06be\u06cc)"),
                     ("tr", "T\u00fcrk\u00e7e"), ("vi", "Ti\u1ebfng Vi\u1ec7t"))
CONTENT_LANGUAGE_CODES = tuple(c for c, _n in CONTENT_LANGUAGES)
# Chapter and part words for each language (shown on the Chapters step, where they can be changed). "#" is where
# the number goes (1, ১, ۱, 一, ４, IV) and "*" one word in front ("Birinci Bölüm", "প্রথম অধ্যায়"). English uses
# BookForge's own Chapter / Part finding, as before. The Western Punjabi (Shahmukhi) words need a check by a
# Punjabi speaker.
CHAPTER_WORD_PRESETS = {
    "en": ("Chapter", "Part, Book"),
    "zh-Hans": ("\u7b2c#\u7ae0, \u7b2c#\u56de", "\u7b2c#\u90e8, \u7b2c#\u5377, \u7b2c#\u7bc7"),
    "es": ("Cap\u00edtulo", "Parte, Libro"),
    "hi": ("\u0905\u0927\u094d\u092f\u093e\u092f, * \u0905\u0927\u094d\u092f\u093e\u092f", "\u092d\u093e\u0917, \u0916\u0902\u0921"),
    "pt": ("Cap\u00edtulo", "Parte, Livro"),
    "bn": ("\u0985\u09a7\u09cd\u09af\u09be\u09af\u09bc, * \u0985\u09a7\u09cd\u09af\u09be\u09af\u09bc, \u09aa\u09b0\u09bf\u099a\u09cd\u099b\u09c7\u09a6", "\u09aa\u09b0\u09cd\u09ac, \u0996\u09a3\u09cd\u09a1"),
    "ru": ("\u0413\u043b\u0430\u0432\u0430", "\u0427\u0430\u0441\u0442\u044c, \u041a\u043d\u0438\u0433\u0430"),
    "ja": ("\u7b2c#\u7ae0, \u7b2c#\u8a71", "\u7b2c#\u90e8, \u7b2c#\u5dfb"),
    "pa-Arab-PK": ("\u0628\u0627\u0628", "\u062d\u0635\u06c1"),
    "tr": ("B\u00f6l\u00fcm, #. B\u00f6l\u00fcm, * B\u00f6l\u00fcm", "K\u0131s\u0131m, #. K\u0131s\u0131m, * K\u0131s\u0131m"),
    "vi": ("Ch\u01b0\u01a1ng", "Ph\u1ea7n, Quy\u1ec3n"),
}
_SCRIPTS = (("ja", "\u3040-\u30ff"), ("zh-Hans", "\u4e00-\u9fff"), ("hi", "\u0900-\u097f"), ("bn", "\u0980-\u09ff"),
            ("pa-Arab-PK", "\u0600-\u06ff"), ("ru", "\u0400-\u04ff"))
_LATIN_HINTS = (("vi", "\u01a1\u01b0\u0111\u1ea1-\u1ef9"), ("tr", "\u0131\u015f\u011f\u0130\u015e\u011e"))
_LATIN_WORDS = (("es", ("el", "los", "las", "que", "del", "por", "una", "con", "para", "pero", "y", "la", "en", "es",
                        "al", "lo")),
                ("pt", ("n\u00e3o", "uma", "os", "do", "da", "com", "mas", "voc\u00ea", "est\u00e1", "o", "e", "das",
                        "dos", "em", "um", "ao", "pelo", "pela", "\u00e9")),
                ("en", ("the", "and", "of", "to", "was", "he", "she", "it", "that", "with")),
                # languages BookForge has no words for: known by theirs, so they aren't taken for Spanish or Portuguese
                ("", ("le", "les", "des", "et", "une", "est", "dans", "pour", "qui", "pas", "sur", "il", "elle", "ne", "que", "la",
                      "en", "du", "un")),
                ("", ("il", "che", "di", "non", "per", "una", "\u00e8", "gli", "della", "del", "con", "la", "un", "si", "e", "i")),
                ("", ("der", "die", "und", "das", "ist", "nicht", "ein", "zu", "den", "mit", "von", "sie", "ich", "es", "er")),
                ("", ("de", "het", "een", "en", "van", "ik", "niet", "dat", "hij", "ze", "op", "te", "zijn", "was", "met")))


def detect_language(text):
    """One of the 11 content languages for a text, from its letters (a guess: None when there's too little text).
    Japanese = kana, Chinese = Chinese characters without kana, Hindi = Devanagari, Bengali = Bengali script,
    Western Punjabi = Arabic script (the same letters as Urdu, Arabic or Persian - only a guess), Russian =
    Cyrillic; Latin letters: Vietnamese / Turkish by their own letters, else Spanish / Portuguese / English by
    their most common words."""
    sample = (text or "")[:200000]
    letters = sum(1 for ch in sample if ch.isalpha())
    if letters < 20:
        return None
    for code, rng in _SCRIPTS:
        n = len(re.findall(f"[{rng}]", sample))
        if code == "ja" and n >= 5:
            return "ja"
        if code != "ja" and n > letters * 0.3:
            return code
    for code, rng in _LATIN_HINTS:
        if len(re.findall(f"[{rng}]", sample)) > letters * (0.02 if code == "vi" else 0.004):
            return code
    words = re.findall(r"[^\W\d_]+", sample.lower())
    best, score = None, 0
    for code, common in _LATIN_WORDS:
        sc = sum(1 for w in words if w in common)
        if sc > score:
            best, score = code, sc
    return best or None if score >= 3 else None


def content_language(s, text="", meta=None):
    """The book's content language: the one chosen, or (Auto) the book's own (an EPUB says it) or a guess from
    its letters. None when unknown."""
    lang = s.get("book_language") or "Auto"
    if lang in CONTENT_LANGUAGE_CODES:
        return lang
    tag = ((meta or {}).get("language") or "").strip()
    if tag:
        low = tag.lower()
        for code in CONTENT_LANGUAGE_CODES:
            c = code.lower()
            if low == c or low.split("-")[0] == c.split("-")[0] and code not in ("zh-Hans", "pa-Arab-PK"):
                return code
        if low.startswith("zh"):
            return "zh-Hans"
        if low.startswith("pa") and "guru" not in low:
            return "pa-Arab-PK"
        if low.split("-")[0] not in ("en", "und", "mul", "zxx", "x"):
            return None                  # (Arabic, Persian, Ukrainian...: the book says so itself - it was taken for Punjabi or Russian)
    return detect_language(text)


# The chapter number line in each language ("Chapter 1" on the Titles step), when the book's language is chosen
CHAPTER_LABELS = {"zh-Hans": "\u7b2c{n}\u7ae0", "ja": "\u7b2c{n}\u7ae0", "es": "Cap\u00edtulo {n}", "pt": "Cap\u00edtulo {n}",
                  "ru": "\u0413\u043b\u0430\u0432\u0430 {n}", "tr": "B\u00f6l\u00fcm {n}", "vi": "Ch\u01b0\u01a1ng {n}",
                  "hi": "\u0905\u0927\u094d\u092f\u093e\u092f {n}", "bn": "\u0985\u09a7\u09cd\u09af\u09be\u09af\u09bc {n}",
                  "pa-Arab-PK": "\u0628\u0627\u0628 {n}"}
NATIVE_DIGITS = {"hi": "\u0966", "bn": "\u09e6", "pa-Arab-PK": "\u06f0"}      # the language's own 0


def native_number(n, lang):
    """n in the language's own way of writing numbers: 一 二 十二 (Chinese, Japanese), १२ (Hindi), ১২ (Bengali),
    ۱۲ (Western Punjabi); other languages use 12."""
    if lang in ("zh-Hans", "ja") and 0 < n < 10000:
        d = "\u3007\u4e00\u4e8c\u4e09\u56db\u4e94\u516d\u4e03\u516b\u4e5d"
        out, gap = "", False
        for unit, ch in ((1000, "\u5343"), (100, "\u767e"), (10, "\u5341"), (1, "")):
            q, n = divmod(n, unit)
            if not q:
                gap = bool(out)
                continue
            if gap and lang == "zh-Hans":
                out += "\u96f6"                        # Chinese: 一百零五 (Japanese: 百五)
            gap = False
            one = q == 1 and unit > 1 and (lang == "ja" or (unit == 10 and not out))
            out += ("" if one else d[q]) + ch
        return out
    zero = NATIVE_DIGITS.get(lang)
    if zero:
        return "".join(chr(ord(zero) + int(c)) for c in str(n))
    return str(n)


# The words BookForge itself prints into a book (Phase 9): in the book's chosen language (Chapters step - not
# Auto, so books and projects from before 2.0 print as they did), like the chapter number lines. A word you
# typed yourself (your contents heading, your bookplate line) is never changed. Machine translations: they
# need a check by a native speaker, like the interface's.
BOOK_WORDS = {
    "es": ("ÍNDICE", "Índice", "FIN", "Notas", "Resumen", "Notas del autor", "Este libro pertenece a", "Sobre esta obra",
           "Pulsa F9 (o clic derecho > Actualizar campo) para crear el índice."),
    "pt": ("SUMÁRIO", "Sumário", "FIM", "Notas", "Resumo", "Notas do autor", "Este livro pertence a", "Sobre esta obra",
           "Pressione F9 (ou clique com o botão direito > Atualizar campo) para criar o sumário."),
    "ru": ("ОГЛАВЛЕНИЕ", "Оглавление", "КОНЕЦ", "Примечания", "Краткое содержание", "Примечания автора",
           "Эта книга принадлежит", "Об этом произведении",
           "Нажмите F9 (или правая кнопка мыши > Обновить поле), чтобы создать оглавление."),
    "tr": ("İÇİNDEKİLER", "İçindekiler", "SON", "Notlar", "Özet", "Yazarın notları", "Bu kitabın sahibi",
           "Bu eser hakkında", "İçindekileri oluşturmak için F9'a basın (veya sağ tık > Alanı Güncelleştir)."),
    "vi": ("MỤC LỤC", "Mục lục", "HẾT", "Ghi chú", "Tóm tắt", "Lời tác giả", "Sách này thuộc về", "Về tác phẩm này",
           "Nhấn F9 (hoặc nhấp chuột phải > Cập nhật trường) để tạo mục lục."),
    "zh-Hans": ("目录", "目录", "全书完", "注释", "简介", "作者的话", "本书属于", "关于本作品",
                "按 F9（或右键单击 > 更新域）生成目录。"),
    "ja": ("目次", "目次", "完", "注", "あらすじ", "作者あとがき", "この本の持ち主", "この作品について",
           "F9 キーを押す（または右クリック > フィールドの更新）と目次が作成されます。"),
    "hi": ("विषय-सूची", "विषय-सूची", "समाप्त", "टिप्पणियाँ", "सारांश", "लेखक की टिप्पणियाँ", "यह पुस्तक इनकी है",
           "इस रचना के बारे में", "विषय-सूची बनाने के लिए F9 दबाएँ (या राइट-क्लिक > फ़ील्ड अपडेट करें)।"),
    "bn": ("সূচিপত্র", "সূচিপত্র", "সমাপ্ত", "টীকা", "সারসংক্ষেপ", "লেখকের টীকা", "এই বইটির মালিক",
           "এই রচনা সম্পর্কে", "সূচিপত্র তৈরি করতে F9 চাপুন (বা ডান-ক্লিক > ফিল্ড আপডেট করুন)।"),
    "pa-Arab-PK": ("فہرست", "فہرست", "ختم", "نوٹ", "خلاصہ", "لکھاری دے نوٹ", "ایہہ کتاب ایہناں دی اے", "ایس لکھت بارے",
                   "فہرست بنان لئی F9 دباؤ (یا سجا کلک > فیلڈ اپ ڈیٹ کرو)۔"),
}
_BOOK_WORD_KEYS = ("CONTENTS", "Contents", "THE END", "Notes", "Summary", "Author's Notes", "This Book Belongs To",
                   "About this work", "Press F9 (or right-click > Update Field) to build the contents.")
BOOK_WORDS = {lang: dict(zip(_BOOK_WORD_KEYS, words)) for lang, words in BOOK_WORDS.items()}


def book_word(s, word):
    """One of the words BookForge prints into a book ("THE END", "Notes"...), in the book's chosen language."""
    lang = label_language(s or {})
    return BOOK_WORDS.get(lang, {}).get(word, word) if lang else word


def setting_word(s, key):
    """A setting printed into the book (toc_title, bookplate_text): in the book's language while it still has
    BookForge's own English value; as typed otherwise."""
    v = (s or {}).get(key)
    return book_word(s, v) if v is not None and v == DEFAULTS.get(key) else v


def label_language(s):
    """The chosen (not Auto) non-English content language, for chapter number lines - else None (English)."""
    lang = s.get("book_language") or "Auto"
    return lang if lang in CHAPTER_LABELS else None


def with_language(s, text="", meta=None, log=None):
    """Settings for reading one book: the content language's chapter / part words (not for English, which keeps
    BookForge's own finding) go with your own words. s itself is not changed."""
    if "_lang" in s:
        return s
    lang = content_language(s, text, meta)
    s2 = dict(s, _lang=lang or "")
    if lang and lang != "en" and lang in CHAPTER_WORD_PRESETS and s.get("lang_words", True):
        s2["_lang_words"] = CHAPTER_WORD_PRESETS[lang]
        if log and (s.get("book_language") or "Auto") == "Auto":
            name = dict(CONTENT_LANGUAGES).get(lang, lang)
            log(f"Book language: looks like {name} ({lang}) - its chapter and part words are used too. If that's "
                "wrong, choose the book's language on the Chapters & Contents step.")
    return s2


_UW_CACHE = {}
_UW_NUM = (r"(?:\d{1,4}|[IVXLCDMivxlcdm]{1,8}|"
           r"[\u4e00\u4e8c\u4e09\u56db\u4e94\u516d\u4e03\u516b\u4e5d\u5341\u767e\u5343\u96f6\u3007\u4e24\u58f1\u5f10\u53c2]{1,6})")
# one word: letters with their accents / vowel signs (Devanagari, Bengali, Arabic marks), no digits or marks
_UW_WORD = r"[^\W\d_][^\s\d.,:;!?()\[\]\"\'\u00ab\u00bb\u201c\u201d\u201e\u060c\u061f\u06d4\u0964\u0965\u3002\uff0c\uff1a-]{0,29}"


def _word_re(w):
    """One of the user's words as a pattern: letters as typed (any case), spaces as any space, "#" as a number
    (1, 12, IV, 十二, ১২) and "*" as one word in front ("* Bölüm" = "Birinci Bölüm")."""
    return "".join(_UW_NUM if part == "#" else _UW_WORD if part == "*" else r"\s+" if part == " " else re.escape(part)
                   for part in re.split(r"([#*]| )", w) if part)


def _all_words(s):
    own = (s.get("chapter_words") or "", s.get("part_words") or "")
    lw = s.get("_lang_words") or ("", "")
    return (", ".join(x for x in (own[0], lw[0]) if x), ", ".join(x for x in (own[1], lw[1]) if x))


def user_heading_res(s):
    """(chapter line, part line, label, numbered title) patterns for the user's words (and the book language's),
    or Nones without any. A heading line starts with one of the words and then has a number (1, 12, IV), one word
    ("первая", "Uno") and / or a title after a mark (": Возвращение", ". El regreso", "- La fin") - or is the word
    alone. A sentence that only starts with the word ("Глава семьи сказал...") isn't one. A word with "#" or "*"
    in it already holds its number ("第#章"): a title may follow it after a space or a mark. The label pattern is
    the word with a number or a word only (its title may be the next line); "numbered title" finds "Chapter 3 The
    Storm" (a number, then a title that starts with a capital letter - checked in user_heading)."""
    key = _all_words(s)
    if key in _UW_CACHE:
        return _UW_CACHE[key]
    num = r"(?:\d{1,4}|[IVXLCDMivxlcdm]{1,8})\.?"
    word = _UW_WORD
    title = r"\s*[.:\-\u2013\u2014\uff1a\uff0e\u3001\u06d4]\s*\S.{0,70}"     # (also the full-width ： ． 、 and ۔)
    pats, labels, numt = [], [], []
    for words in key:
        ws = keyword_list(words)
        plain_ws = sorted((w for w in ws if "#" not in w and "*" not in w), key=len, reverse=True)
        num_ws = sorted((w for w in ws if "#" in w or "*" in w), key=len, reverse=True)
        alts = []
        nt = None
        if plain_ws:
            kw = "|".join(_word_re(w) for w in plain_ws)
            alts.append(rf"(?:{kw})(?:\s+(?:{num}|{word})(?:{title})?|{title}|\.?)")
            labels.append(rf"(?:{kw})\s+(?:{num}|{word})")
            nt = re.compile(rf"^\s*(?:{kw})\s+{num}\s+(\S.{{0,70}}?)\s*$", re.I)
        numt.append(nt)
        if num_ws:
            kw = "|".join(_word_re(w) for w in num_ws)
            alts.append(rf"(?:{kw})\.?(?:{title}|\s+\S.{{0,70}})?")
            labels.append(rf"(?:{kw})\.?")
        pats.append(re.compile(rf"^\s*(?:{'|'.join(alts)})\s*$", re.I) if alts else None)
    label = re.compile(rf"^\s*(?:{'|'.join(labels)})\s*$", re.I) if labels else None
    _UW_CACHE[key] = (pats[0], pats[1], label, numt)
    return _UW_CACHE[key]


def is_label(text, s=None):
    """A chapter / part label without a title ("Chapter IV", "Глава 4"): the title may be the next line."""
    if LABEL_RE.match(text):
        return True
    lab = user_heading_res(s or {})[2]
    return bool(lab and lab.match(unicodedata.normalize("NFC", text)) and not AO3_LABEL_RE.match(text))


def custom_pattern(text):
    """The "My own pattern" regular expression, or a plain-words error (instead of Python's own) when it's
    not a valid one."""
    try:
        return re.compile(text, re.I)
    except re.error as e:
        raise ValueError(f"\u201c{text}\u201d isn't a pattern BookForge can use ({e.msg}"
                         f"{f' at character {e.pos + 1}' if e.pos is not None else ''}). Check its brackets, or "
                         "use Chapter words instead - they need no pattern.") from None


def user_heading(text, s):
    """"chapter" / "part" when a line is a heading made with the user's words, else None."""
    ch_re, part_re, _lab, numt = user_heading_res(s)
    if ch_re is None and part_re is None:
        return None
    t = unicodedata.normalize("NFC", text.strip())       # (words typed one way match text stored the other)
    if not t or len(t) >= 80 or AO3_LABEL_RE.match(t):
        return None
    for kind, rx, nt in (("part", part_re, numt[1]), ("chapter", ch_re, numt[0])):
        if rx is not None and rx.match(t):
            return kind
        m = nt.match(t) if nt is not None else None
        if m and m.group(1)[0].isupper() and not m.group(1).endswith((".", ",", ";", "!", "?", "\u0964", "\u06d4")):
            return kind                    # "Глава 3 Возвращение": a number, then a title with a capital letter
    return None


def _ev_text(ev):
    if ev[0] == "head":
        return ev[2]
    if ev[0] in ("para", "quote", "subtitle", "item"):
        return plain(ev[1])
    if ev[0] == "verse":
        return " ".join(plain(l) for l in ev[1])
    return ""


def cut_gutenberg(events):
    start = 0
    for i, ev in enumerate(events):
        if START_RE.search(_ev_text(ev)):
            start = i + 1
            break
    end = len(events)
    for i in range(start, len(events)):
        if END_RE.search(_ev_text(events[i])):
            end = i
            break
    return events[start:end]


NOTE_LABEL_RE = re.compile(r"^\(?\s*((chapter|work)\s+)?(end\s+)?(notes?|summary|author'?s'?\s+notes?)"
                           r"(\s*\(.*\))?\s*:?\s*\)?$", re.I)
SEE_END_RE = re.compile(r"^\(?\s*see the end of the (chapter|work) for (more )?notes\.?\s*\)?$", re.I)
AN_RE = re.compile(r"^\s*[\(\[]?\s*(?:A/N\b|A/N:|AN\s*:|(?i:author'?s'?\s+notes?)\s*:)")
META_RE = re.compile(r"^(rating|archive warnings?|warnings?|categor(y|ies)|fandoms?|relationships?|"
                     r"pairings?|characters?|additional tags|freeform tags|tags|language|series|stats|"
                     r"published|updated|completed|words|chapters|comments|kudos|bookmarks|hits|status|"
                     r"collections?|genres?|rated|story url|author url|source|packaged)\s*:", re.I)
SUMMARY_RE = re.compile(r"^\s*summary\s*:\s*", re.I)
FIC_BOILER_RE = re.compile(r"^(please drop by the archive and comment|posted originally on the archive of our own|"
                           r"works inspired by this one|for more notes, see|this story was (archived|downloaded))",
                           re.I)
SYMBOLS_ONLY = re.compile(r"^[^\w\s\"'\u2018\u2019\u201c\u201d\u00ab\u00bb()\[\]]"
                          r"[^\w\"'\u2018\u2019\u201c\u201d\u00ab\u00bb()\[\]]{0,24}$")


def scene_markers(s):
    raw = s.get("scene_markers") or ""
    return {m.strip().lower() for m in re.split(r"[,\n]", raw) if m.strip()}


def is_scene(text, s, markers=None):
    t = text.strip()
    if not t or len(t) > 30:
        return False
    markers = scene_markers(s) if markers is None else markers
    if t.lower() in markers or re.sub(r"\s+", " ", t).lower() in markers:
        return True
    return bool(s.get("scene_symbols", True) and SYMBOLS_ONLY.match(t))


def _apart(m):
    """A paragraph with empty lines in it (<br/><br/>, how many web pages and fanfiction sites write their paragraphs) as the paragraphs
    it is: a whole chapter was one single paragraph. A poem in one paragraph keeps its lines and its empty lines."""
    if "<br/><br/>" not in m:
        return [m]
    rows = [plain(x).strip() for x in m.split("<br/>")]
    rows = [x for x in rows if x]
    parts = [x for x in re.split(r"(?:<br/>){2,}", m) if plain(x).strip()]
    if len(rows) > len(parts) and sum(map(len, rows)) < 80 * len(rows):
        return [m]
    out, on = [], []
    for part in parts:
        part = "".join(on) + part                      # (italics that go on over the empty line)
        on = []
        for close, tag, whole in ((f.group(1), f.group(2), f.group(0)) for f in re.finditer(r"<(/?)([a-z]+)\b[^>]*?(?<!/)>", part)):
            if not close:
                on.append(whole)
            elif on:
                on.pop()
        out.append(norm_ws(part + "".join(f"</{re.match(r'<([a-z]+)', t).group(1)}>" for t in reversed(on))))
    return out


def _evfmt(ev):
    """Paragraph formatting a reader kept from the source ("keep_format"): a dict at the end of an event."""
    f = ev[-1] if len(ev) > 2 and isinstance(ev[-1], dict) else {}
    out = {}
    if f.get("align") in ("left", "center", "right", "justify"):
        out["align"] = f["align"]
    if f.get("note"):                          # a footnote (Phase 9): see Block.note
        out["note"] = str(f["note"])[:12]
    for k in ("indent", "space"):
        try:
            if int(f.get(k) or 0) > 0:
                out[k] = int(f[k])
        except (TypeError, ValueError):
            pass
    return out


def _openings(events, s, chap_level, part_level):
    """(3.1.0) A prologue, preface or numbered chapter before the first chapter whose heading is of another size (or only a bold
    line), with real text after it, is a chapter of its own. It was taken for the title page and left out without a word."""
    first = next((i for i, e in enumerate(events) if e[0] == "head" and e[1] in (chap_level, part_level)), None)
    if not first:
        return events
    marks = []
    for i, e in enumerate(events[:first]):
        if e[0] not in ("head", "para"):
            continue
        t = plain(e[1]).strip() if e[0] == "para" else e[2].strip()
        if len(t) <= 80 and (OPENING_RE.match(t) or (e[0] == "head" and (is_label(t, s) or user_heading(t, s)
                                                                         or PARA_CHAPTER_RE.match(t)))) \
                and not AO3_LABEL_RE.match(t):
            marks.append((i, t))
    if not marks:
        return events
    if any(e[0] == "note_open" for e in events[:first]) or \
            sum(1 for e in events[:first] if e[0] == "para" and META_RE.match(plain(e[1]).strip())) >= 2:
        return events                                        # (the page a fanfic download starts with)
    out = list(events)
    for (i, t), z in zip(marks, [m[0] for m in marks[1:]] + [first]):
        body = "".join(_ev_text(e) for e in events[i + 1:z] if e[0] in ("para", "quote", "verse", "item"))
        if len(body) >= 300 or len(re.findall("[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7a3]", body)) >= 100:
            out[i] = ("head", chap_level, t)
    return out


FRONT_LEVEL = -9            # a heading of the title page
PART_LEVEL = -8             # "PART ONE" in the same heading size as the chapters


def _front_heads(events, meta, s):
    """The book's title, its author and "Contents" as headings before the text, often twice (the title page and the half title): not
    counted when the chapters' heading level is looked for. With two titles in the biggest heading a whole book was one chapter."""
    def norm(t):
        return re.sub(r"[\W_]+", "", t).lower()
    title, author = norm(meta.get("title") or ""), norm(meta.get("author") or "")
    if title and meta.get("title_is_file") == meta.get("title"):       # (only the file's name)
        title = ""
    lists = ("contents", "tableofcontents", "listofillustrations")
    at = [i for i, e in enumerate(events) if e[0] == "head" and e[2].strip()]
    if len(at) < 3:
        return events
    if not title and at[0] < at[1] and len(at) >= 4 and events[at[0]][1] == events[at[1]][1] == min(events[i][1] for i in at) and \
            not is_label(events[at[0]][2], s) and not PARA_CHAPTER_RE.match(events[at[0]][2]) and \
            sum(len(_ev_text(e)) for e in events[at[0] + 1:at[1]]) <= 60 and events[at[0]][1] != FRONT_LEVEL:
        meta["title"] = events[at[0]][2].strip()           # ("# My Book", "# Part One", "## Chapter 1": the first one has no text)
        title = norm(meta["title"])
    out, twice, marks = list(events), Counter(norm(events[i][2]) for i in at[:12]), []
    for k, i in enumerate(at[:12]):
        t = norm(events[i][2])
        end = at[k + 1] if k + 1 < len(at) else len(events)
        body = [len(_ev_text(e)) for e in events[i + 1:end] if e[0] in ("para", "quote", "verse", "item")]
        size = sum(body)
        if len(body) >= 8 and max(body) <= 160 and size <= 80 * len(body) and not any(_ev_text(e).rstrip().endswith((".", "!", "?", "\u201d", '"'))
                                                                                      for e in events[i + 1:end][-3:]):
            size = 0                            # (a list of the chapters under the title)
        mine = t and (t == title or title and title.startswith(t) and len(t) >= 5 and twice[t] > 1 or t == "by" or
                      author and t.endswith(author) and len(t) <= len(author) + 14 or t in lists)
        if not author and marks and marks[-1][0] == i - 1 and re.fullmatch(r"(?:[A-Z][\w.'\u2019-]*\s+){1,3}[A-Z][\w.'\u2019-]+", events[i][2].strip()) \
                and i + 1 < len(events) and events[i + 1][0] == "para" and CONTENTS_RE.match(plain(events[i + 1][1]).strip()):
            meta["author"], mine = events[i][2].strip(), True            # (title, author, "Contents": the author's name isn't a chapter)
            size = 0
        again = any(norm(events[j][2]) == t for j in at[k + 1:12])
        if mine and (size <= 300 or t in lists or again):             # (one with a text is a story with the book's name)
            marks.append((i, k))
        elif size > 1500 or is_label(events[i][2], s) or PARA_CHAPTER_RE.match(events[i][2]):
            break
    # (only when the headings that are left still say what the chapters are)
    left = Counter(events[i][1] for i in at if i not in {m for m, _k in marks} and not FIC_FRONT_RE.match(events[i][2]))
    if not any(n >= 2 for n in left.values()):
        return events
    for i, _k in marks:
        out[i] = ("head", FRONT_LEVEL, events[i][2])
    return out


def _chapter_number(text, s=None):
    """Is this short line only a chapter's number: "Chapter 4", "IV", "12." - and, when the book's language isn't known yet (s is None),
    any word with a number, "Cap\u00edtulo 4"?"""
    t = text.strip()
    return len(t) < 40 and not AO3_LABEL_RE.match(t) and (is_label(t, s) or s is None and bool(re.match(
        r"[^\W\d_]{2,14}\.?\s+([ivxlc]+|\d+)\.?$", t, re.I)))


def _number_paras(events, chap_level, s):
    """"Chapter 2" as an ordinary line right over the chapter's title (many e-books and Word files have it so) is the chapter's number
    line, not the last line of the chapter before."""
    marks = []
    heads = [i for i, e in enumerate(events) if e[0] == "head" and e[1] == chap_level]
    for i in heads:
        j = i - 1
        while j >= 0 and events[j][0] == "image":
            j -= 1
        if j >= 0 and events[j][0] == "para" and _chapter_number(plain(events[j][1]), s) and not is_label(events[i][2], s):
            marks.append((i, j, plain(events[j][1]).strip()))
    if not marks:
        return events
    worded = [m for m in marks if not NUM_RE.match(m[2])]
    nums = [_number_of(m[2]) for m in marks if NUM_RE.match(m[2])]
    rising = sum(1 for a, b in zip(nums, nums[1:]) if b == a + 1)
    if len(nums) < 2 or rising < 0.7 * (len(nums) - 1) or len(nums) < 0.3 * len(heads):
        marks = worded                          # (a bare "2" now and then is something else)
    move = {j: ("head", chap_level, t) for _i, j, t in marks}
    over = {i: j for i, j, _t in marks}
    out = []
    for k, e in enumerate(events):
        if k in move:
            out.append(move[k])
        elif k in over and over[k] < k - 1:     # (a picture between the number and the title comes after the title)
            pics = out[-(k - 1 - over[k]):]
            out[-len(pics):] = [e] + pics
        else:
            out.append(e)
    return out


def _small_heads_over(events, meta, s, chap_level):
    """(events, labels): a smaller heading right over the title of (nearly) every chapter is its number line, in any language ("\u05e4\u05e8\u05e7 \u05e9\u05e0\u05d9");
    the book's title there is only a running title. They ended the chapter before."""
    at = [i for i, e in enumerate(events) if e[0] == "head"]
    chapters = [i for i in at if events[i][1] == chap_level]
    follows = {i: j for i, j in zip(at, at[1:]) if events[j][1] == chap_level and all(e[0] == "image" for e in events[i + 1:j]) and
               not is_label(events[j][2], s)}
    for lvl in sorted({events[i][1] for i in at if events[i][1] > chap_level}):
        mine = [i for i in at if events[i][1] == lvl]
        over = [i for i in mine if i in follows]
        texts = Counter(events[i][2].strip() for i in over)
        if len(over) < 3 or len(over) < 0.8 * len(mine) or len(over) < 0.6 * len(chapters) or any(len(t) > 40 for t in texts):
            continue
        if len(texts) == 1:
            if re.sub(r"[\W_]+", "", next(iter(texts))).lower() == re.sub(r"[\W_]+", "", meta.get("title") or "").lower():
                return [e for i, e in enumerate(events) if i not in over], set()
            continue
        if len(texts) >= 0.8 * len(over):
            return [("head", chap_level, e[2]) if i in over else e for i, e in enumerate(events)], set(texts)
    return events, set()


def _head_roles(events, s, chap_level, part_level):
    """(events, part level): "PART ONE" and "VOLUME II" in the same heading size as "Chapter 1" are parts (with no text of their own
    they were left out as empty chapters), and a smaller heading right under "Chapter 1", in every chapter, is its title."""
    at = [i for i, e in enumerate(events) if e[0] == "head" and e[1] != FRONT_LEVEL]
    same = [i for i in at if events[i][1] == chap_level]
    chapters = sum(1 for i in same if re.match(r"\s*(chapter|chap\.)\s+\S", events[i][2], re.I) or NUM_RE.match(events[i][2]) or
                   DRESSED_NUM_RE.match(events[i][2]) or user_heading(events[i][2], s) == "chapter")
    parts = [i for i in at if (events[i][1] == chap_level or events[i][1] < chap_level and part_level is None) and
             (re.match(r"\s*(part|book|volume|vol\.)\s+([ivxlcdm]+|\d+|" + NUM_WORDS + r")\b", events[i][2], re.I) and
              not keyword_sentence(events[i][2]) or user_heading(events[i][2], s) == "part")]
    after = {i: j for i, j in zip(at, at[1:]) if not any(_ev_text(e).strip() for e in events[i + 1:j])}
    for i in same:                              # ("- II -" right over "[ 4 ]")
        if DRESSED_NUM_RE.match(events[i][2]) and i in after and DRESSED_NUM_RE.match(events[after[i]][2]) and \
                events[after[i]][1] == chap_level:
            parts.append(i)
            chapters -= 1
    others = [i for i in same if i not in parts and not any(after.get(p) == i for p in parts)]
    if parts and not chapters and len(others) >= 2 * len(parts) and all(events[after[p]][1] == chap_level for p in parts if p in after) and \
            all(p in after for p in parts):
        chapters = len(others)                  # ("Part One", "The River", "The Sea" ...: it isn't the number line of "The River")
    if chapters >= 3 and 0 < len(parts) <= chapters:
        events = list(events)
        part_level = PART_LEVEL if part_level is None else part_level
        for i in parts:
            events[i] = ("head", part_level, events[i][2])
    labels = [i for i in same if i not in parts and is_label(events[i][2], s)]
    under = Counter(events[after[i]][1] for i in labels if i in after and events[after[i]][1] > chap_level and
                    not is_label(events[after[i]][2], s))
    if under and len(labels) >= 2:
        lvl, n = under.most_common(1)[0]
        if n >= 0.7 * len(labels) and sum(1 for i in at if events[i][1] == lvl) <= 1.3 * n + 1:
            out, done = [], set()
            for i, e in enumerate(events):
                j = after.get(i) if i in labels else None
                if j is not None and events[j][1] == lvl and not is_label(events[j][2], s):
                    out += [e, ("head", chap_level, events[j][2])]         # (a picture between them comes after the title)
                    done.add(j)
                elif i not in done:
                    out.append(e)
            events = out
    return events, part_level


# what programs write as the author when nobody has given one
NO_AUTHOR_RE = re.compile(r"\s*(?:anonymous|\(anonymous\)|(?i:python-docx|unknown( author)?|author|user|admin(istrator)?|microsoft office user|owner|un-named))\s*$")


def events_to_book(events, s, meta=None, images=None, log=None):
    meta = meta or {}
    if NO_AUTHOR_RE.match(meta.get("author") or ""):
        meta = dict(meta, author="")
    images = images or {}
    if "_lang" not in s:                       # the book's content language and its chapter words (BF-002)
        sample, n = [], 0
        for ev in events:
            tx = _ev_text(ev)
            sample.append(tx)
            n += len(tx)
            if n > 200000:
                break
        s = with_language(s, " ".join(sample), meta, log)
    if s.get("strip_gutenberg") and not s.get("_gut_cut_done"):
        events = cut_gutenberg(events)
    # headings inside author's-note boxes are note labels, not chapters
    depth, fixed = 0, []
    for ev in events:
        if ev[0] == "note_open":
            depth += 1
        elif ev[0] == "note_close":
            depth = max(0, depth - 1)
        elif ev[0] == "head" and depth:
            ev = ("notelabel", ev[2])
        fixed.append(ev)
    events = fixed
    toc = {re.sub(r"\W+", "", t.lower()) for t in (meta or {}).get("toc_titles", [])}
    toc.discard("")
    events = [x for e in events for x in ([(e[0], m) + tuple(e[2:]) for m in _apart(e[1])] if e[0] == "para" and "<br/><br/>" in e[1] else [e])]
    heads = [e for e in events if e[0] == "head" and not AO3_LABEL_RE.match(e[2])]
    events = [e for e in events if not (e[0] == "head" and AO3_LABEL_RE.match(e[2]))]
    # Chapters marked only by "Chapter 1." paragraphs (e.g. AO3 one-shots with chapters in the text)
    para_mode = False
    if s.get("split_mode", "Auto") == "Auto":
        mtitle = re.sub(r"\W+", "", (meta or {}).get("title", "").lower())
        story_heads = {re.sub(r"\W+", "", e[2].lower()) for e in heads if not FIC_FRONT_RE.match(e[2])}
        story_heads = {h for h in story_heads if h and not (mtitle and mtitle.startswith(h))}
        para_marks = [i for i, e in enumerate(events) if e[0] == "para" and len(plain(e[1]).strip()) <= 60
                      and (PARA_CHAPTER_RE.match(plain(e[1]).strip()) and not keyword_sentence(plain(e[1]))
                           or user_heading(plain(e[1]), s))
                      and not AO3_LABEL_RE.match(plain(e[1]).strip())]
        if len(story_heads) <= 1 and len(para_marks) >= 2:
            para_mode = True
            for i in para_marks:
                events[i] = ("head", 99, plain(events[i][1]).strip())
            heads = [e for e in events if e[0] == "head"]
    mode = s.get("split_mode", "Auto")
    if mode == "Auto" and not para_mode:
        events = _front_heads(events, meta, s)
        heads = [e for e in events if e[0] == "head"]
    counts = {}
    for e in heads:
        if e[1] != FRONT_LEVEL:
            counts[e[1]] = counts.get(e[1], 0) + 1
    part_level = None
    if para_mode:
        chap_level = 99
    elif mode.startswith("Heading level"):
        chap_level = int(mode[-1])
    elif mode == "No chapters":
        chap_level = None
    else:
        levels = sorted(l for l, n in counts.items() if n >= 2)
        chap_level = levels[0] if levels else None
        if chap_level is None and meta.get("chapter_level") in counts:
            chap_level = meta["chapter_level"]     # (an AO3 work page knows its chapter titles, even just one)
        elif chap_level is not None:
            deeper = [l for l in levels if l > chap_level]
            # (3.1.0: big headings that say "Chapter" are the chapters, however many sections they have - they were made parts)
            named = sum(1 for e in heads if e[1] == chap_level and (re.match(r"\s*(chapter|chap\.)\s+\S", e[2], re.I)
                                                                    or user_heading(e[2], s) == "chapter"))
            # ("Part One", "Part Two" over "Chapter 1", "Chapter 2"... are parts, however few chapters they have: the chapters
            # of such a short book became sub-headings)
            parts = sum(1 for e in heads if e[1] == chap_level and (re.match(r"\s*(part|book|volume)\s+\S", e[2], re.I) or
                                                                    user_heading(e[2], s) == "part"))
            under = sum(1 for e in heads if deeper and e[1] == deeper[0] and (re.match(r"\s*(chapter|chap\.)\s+\S", e[2], re.I) or
                                                                              user_heading(e[2], s) == "chapter"))
            # (big headings with a text of their own under them, before the smaller ones come, are chapters with sections, not parts)
            big = [i for i, e in enumerate(events) if e[0] == "head" and e[1] == chap_level]
            texts = 0
            for i in big:
                size = 0
                for e in events[i + 1:]:
                    if e[0] == "head" or size >= 300:
                        break
                    size += len(_ev_text(e))
                texts += size >= 300
            if deeper and (counts[deeper[0]] >= 2 * counts[chap_level] and counts[chap_level] <= 12 and
                           named * 2 < counts[chap_level] and texts * 2 < counts[chap_level] or
                           parts * 2 > counts[chap_level] and under * 2 > counts[deeper[0]]):
                part_level, chap_level = chap_level, deeper[0]
            elif s.get("_kw_parts") and counts.get(chap_level - 1):
                part_level = chap_level - 1   # "Part One" lines in a text file are parts, even just one (2.0)

    small_labels = set()
    if chap_level is not None:
        if mode == "Auto" and not para_mode:
            events = _number_paras(events, chap_level, s)
            events, part_level = _head_roles(events, s, chap_level, part_level)
            events, small_labels = _small_heads_over(events, meta, s, chap_level)
        events = _openings(events, s, chap_level, part_level)
        if not s.get("skip_contents", True):      # (the contents page is wanted: a chapter like the others)
            events = [("head", chap_level) + tuple(e[2:]) if e[0] == "head" and e[1] == FRONT_LEVEL and CONTENTS_RE.match(e[2]) else e
                      for e in events]
    book = Book(title=meta.get("title", ""), author=meta.get("author", ""),
                language=meta.get("language") or s.get("_lang") or "en")
    markers = scene_markers(s)
    strip = s.get("strip_gutenberg", True)
    # EPUB table of contents: if it lists most chapter headings, headings it leaves out are
    # headings the author used inside the story, not chapters.
    lvl_heads = [e[2] for e in heads if chap_level is not None and e[1] == chap_level]
    in_toc = [h for h in lvl_heads if re.sub(r"\W+", "", h.lower()) in toc]
    use_toc = bool(toc) and len(in_toc) >= 2 and len(in_toc) >= 0.6 * len(lvl_heads)
    cur = None
    note_depth, note_label = 0, ""
    see_label = ""
    pending_label = None

    def add_block(b):
        if cur is None:
            book.front_blocks.append(b)
        else:
            cur.blocks.append(b)

    def note(text, label):
        add_block(Block("anote", text, label=label))

    for idx, ev in enumerate(events):
        k = ev[0]
        nxt = events[idx + 1][0] if idx + 1 < len(events) else None
        if k == "note_open":
            note_depth += 1
            note_label = "Summary" if ev[1] == "summary" else ""
            continue
        if k == "note_close":
            note_depth = max(0, note_depth - 1)
            if not note_depth:
                note_label = ""
            continue
        if k == "notelabel":
            note_label = ev[1].strip().rstrip(":").strip()
            continue
        if k == "head" and ev[1] == FRONT_LEVEL:
            if chap_level is not None and sum(len(plain(b.text or "")) for c in book.chapters for b in c.blocks) < 300:
                for c in book.chapters:        # (what comes before it is the title page's too)
                    book.front_blocks.extend(c.blocks)
                book.chapters.clear()
                cur = None
            continue
        if k == "head" and chap_level is not None and (ev[1] == chap_level or ev[1] == part_level):
            pending_label = None
            text = ev[2].strip()
            by = re.match(r"[Bb][Yy]\s+((?:[A-Z][\w.'\u2019-]*\s+){1,4}[A-Z][\w.'\u2019-]+)$", text)
            if by and not book.author and not any(c.blocks for c in book.chapters) and \
                    next((is_label(e[2], s) or bool(PARA_CHAPTER_RE.match(e[2])) for e in events[idx + 1:] if e[0] == "head"), False):
                book.author = by.group(1)      # (a file that doesn't say its author: this heading of its title page does)
            who = re.findall(r"[^\W\d_]+", book.author.lower())
            if who and re.match(r"by\s", text, re.I) and len(text) < 90 and who[-1] in text.lower() and \
                    not any(c.blocks for c in book.chapters):
                book.chapters.clear()          # ("By Rudyard Kipling" under the book's title: not its first chapter, and what
                cur = None                     # comes before it isn't one either)
                continue
            fresh = cur is not None and not cur.blocks and not cur.label and (is_label(cur.title, s) or cur.title in small_labels)      # ("ACT I", its title comes now)
            if use_toc and cur is not None and not fresh and text not in small_labels and not is_label(text, s) and not user_heading(text, s) and \
                    not FIC_FRONT_RE.match(text) and re.sub(r"\W+", "", text.lower()) not in toc:
                add_block(Block("head", esc(text)))         # heading inside the story text
                continue
            lvl = 0 if ev[1] == part_level else 1
            if cur is not None and not cur.blocks and cur.level == lvl and \
                    (is_label(cur.title, s) or cur.title in small_labels) and not cur.label and not is_label(text, s):
                cur.label, cur.title = cur.title, text
                continue
            cur = Chapter(title=text, level=lvl,
                          heading_kind="para" if (s.get("_gut_cut_done") or para_mode) else "head")
            book.chapters.append(cur)
            continue
        txt = _ev_text(ev).strip() if k in ("para", "quote", "verse", "item", "subtitle") else ""
        # ---- author's notes, summaries, work info (fanfiction downloads)
        if note_depth and k in ("para", "quote", "verse", "item", "subtitle"):
            if k == "para" and len(txt) < 45 and NOTE_LABEL_RE.match(txt):
                note_label = txt.rstrip(":").strip()
                continue
            note(ev[1] if k != "verse" else "<br/>".join(ev[1]), note_label)
            continue
        if k == "quote" and pending_label is not None:
            note(ev[1], pending_label)
            continue
        pending_label = None
        if k == "para":
            if len(txt) < 45 and NOTE_LABEL_RE.match(txt) and nxt == "quote":
                pending_label = txt.rstrip(":").strip()
                continue
            if len(txt) < 45 and NOTE_LABEL_RE.match(txt) and nxt == "para" and \
                    SEE_END_RE.match(_ev_text(events[idx + 1]).strip()):
                see_label = txt.rstrip(":").strip()
                continue
            if SEE_END_RE.match(txt) or AN_RE.match(txt):
                note(ev[1], see_label if SEE_END_RE.match(txt) else "")
                see_label = ""
                continue
            if strip and FIC_BOILER_RE.match(txt):
                continue
            segs = ev[1].split("<br/>")
            if len(segs) > 1 and sum(1 for sg in segs if META_RE.match(plain(sg).strip())) >= 2:
                for sg in segs:          # title-page block of "Label: value" lines (FanFicFare)
                    pt = plain(sg).strip()
                    if not pt:
                        continue
                    if SUMMARY_RE.match(pt):
                        note(SUMMARY_RE.sub("", re.sub(r"^\s*<b>(.*?)</b>", r"\1", sg)).strip(), "Summary")
                    elif META_RE.match(pt):
                        add_block(Block("meta", sg))
                    else:
                        add_block(Block("para", sg))
                continue
            if SUMMARY_RE.match(txt) and (cur is None or len(cur.blocks) < 20) and \
                    any(b.kind == "meta" for b in (cur.blocks if cur else book.front_blocks)):
                note(SUMMARY_RE.sub("", re.sub(r"^\s*<b>(.*?)</b>", r"\1", ev[1])).strip(), "Summary")
                continue
            if META_RE.match(txt) and len(txt) < 4000:      # AO3 tag lists can be long
                add_block(Block("meta", ev[1]))
                continue
            if is_scene(txt, s, markers):
                add_block(Block("scene", ev[1]))
                continue
        # ---- ordinary content
        if k == "head":
            if chap_level is not None and ev[1] < chap_level and cur is None:
                h, t = (re.sub(r"\W+", "", x.lower()) for x in (ev[2], book.title or ""))
                if h and not t and not is_label(ev[2], s) and not PARA_CHAPTER_RE.match(ev[2]):
                    book.title = ev[2].strip()                 # (3.1.0: a file without a title of its own: this is it)
                elif h and h not in t and (len(t) < 4 or t not in h):
                    add_block(Block("head", esc(ev[2])))       # (not the book's title: text before the first chapter)
                continue          # book title etc. before first chapter
            if strip and chap_level is not None and ev[1] != chap_level and FIC_FRONT_RE.match(ev[2]):
                continue          # AO3 "Afterword" page heading
            add_block(Block("head", esc(ev[2])))
        elif k == "para":
            add_block(Block("para", ev[1], **_evfmt(ev)))
        elif k == "quote":
            add_block(Block("quote", ev[1], **_evfmt(ev)))
        elif k == "item":
            add_block(Block("item", ev[1], bullet=ev[2], depth=ev[3], **_evfmt(ev)))
        elif k == "subtitle":
            add_block(Block("subtitle", ev[1]) if cur is not None and not cur.blocks
                      else Block("para", ev[1], **_evfmt(ev)))
        elif k == "verse":
            add_block(Block("verse", lines=ev[1]))
        elif k == "scene":
            add_block(Block("scene", ev[1] if len(ev) > 1 else ""))
        elif k == "image":
            if s.get("include_images") and ev[1] in images:
                add_block(Block("image", image=images[ev[1]], image_name=ev[1]))

    if not book.chapters:
        ch = Chapter(title=book.title or "Untitled", blocks=book.front_blocks)
        book.chapters = [ch]
        book.front_blocks = []

    # ---- fanfic work info / summary / notes: from the front, or from a preface "chapter"
    def harvest(blocks):
        rest = []
        for b in blocks:
            if b.kind == "meta":
                book.fic_meta.append(b.text)
            elif b.kind == "anote" and "summary" in b.label.lower():
                book.fic_summary.append(b)
            elif b.kind == "anote":
                book.fic_notes.append(b)
            else:
                rest.append(b)
        return rest

    def text_after(ch):
        """Is there a chapter with text after this one? (The text of a short work - AO3's drabbles - was taken for its title page.)"""
        k = next(k for k, c in enumerate(book.chapters) if c is ch)
        return any(c.include and any(b.kind not in ("meta", "anote", "scene") for b in c.blocks) and
                   not FIC_FRONT_RE.match(c.title or "") for c in book.chapters[k + 1:])

    def cover_line(b):
        """A line of a downloaded work's title page: its title, its author, where it was posted."""
        pt = plain(b.text).strip()
        return b.kind in ("para", "item", "head") and (
            not pt or bool(BYLINE_RE.match(pt) or FIC_BOILER_RE.match(pt) or b.kind == "head" and FIC_FRONT_RE.match(pt)) or pt.lower() == (book.title or "").lower() or
            "posted originally on the archive" in pt.lower())

    book.front_blocks = harvest(book.front_blocks)
    if meta.get("title_is_file") and meta["title_is_file"] == book.title:
        for b in (b for c in book.chapters[:1] for b in c.blocks[:3]):          # (the first line of an AO3 work's own page)
            m = re.match(r"(.{1,200}?)\s*Posted originally on the Archive of Our Own", " ".join(plain(b.text).split()), re.I)
            if m and m.group(1).strip():
                book.title = m.group(1).strip()
    if not book.author and len(book.fic_meta) + sum(b.kind == "meta" for c in book.chapters[:2] for b in c.blocks) >= 3:
        for b in (b for bs in [book.front_blocks] + [c.blocks[:40] for c in book.chapters[:3]] for b in bs):
            m = re.match(r"by (\S[^\n]{0,79})$", plain(b.text).strip()) if b.kind == "para" else None
            if m:                            # (a work saved as a web page: "by name" under its title is all that tells the author)
                book.author = m.group(1)
                if book.title.endswith(" - " + book.author):
                    book.title = book.title[:-len(book.author) - 3].strip()
                break
    for ch in book.chapters[:2]:
        if sum(1 for b in ch.blocks if b.kind == "meta") >= 3:
            ch.blocks = harvest(ch.blocks)
            if not text_after(ch) and any(not cover_line(b) for b in ch.blocks):
                while cover_line(ch.blocks[0]):         # (the work itself comes under its title page, without a heading)
                    ch.blocks.pop(0)
                if FIC_FRONT_RE.match(ch.title or "") and book.title:
                    ch.title = book.title
            elif all(b.kind in ("para", "head", "scene") and len(plain(b.text)) < 200 for b in ch.blocks):
                ch.include = False          # nothing but the work's title page
    if len(book.fic_meta) >= 3 and not meta.get("chapter_level"):   # a fanfic download: its "Preface" pages
        # are not chapters (an AO3 work page's preface is already apart from its chapters: see ao3_work_page)
        tnorm = re.sub(r"\W+", "", (book.title or "").lower())
        for ch in book.chapters[:3]:
            if not ch.include or not (FIC_FRONT_RE.match(ch.title or "") and ch.title.strip().lower() == "preface"
                                      or (tnorm and re.sub(r"\W+", "", ch.title.lower()) == tnorm)):
                continue
            if sum(len(plain(b.text)) for b in ch.blocks if b.kind in ("para", "verse")) > 4000 or not text_after(ch):
                continue                     # real story text: leave it alone
            if not FIC_FRONT_RE.match(ch.title or "") and ch.blocks and not any(b.kind in ("meta", "anote") or cover_line(b)
                                                                                for b in ch.blocks):
                continue                     # (a chapter with the work's name)
            rest = harvest(ch.blocks)
            for b in rest:                   # e.g. "Translation into ... available" lists
                pt = plain(b.text).strip()
                if b.kind in ("para", "item") and pt and not BYLINE_RE.match(pt) and \
                        not FIC_BOILER_RE.match(pt) and pt.lower() != (book.title or "").lower() and \
                        "posted originally on the archive" not in pt.lower():
                    book.fic_meta.append(b.text)
            ch.include = False
    if len(book.fic_meta) < 3:              # not really a fanfic header: put lines back
        book.front_blocks = [Block("para", m) for m in book.fic_meta] + book.front_blocks
        book.fic_meta = []
    for ch in book.chapters:                # stray meta lines inside a story stay as text
        for b in ch.blocks:
            if b.kind == "meta":
                b.kind = "para"
    if len([c for c in book.chapters if c.include and c.level == 1]) == 1:
        only = next(c for c in book.chapters if c.include and c.level == 1)
        if only.title.strip().lower() == "chapter text" and book.title:
            only.title = book.title

    # ---- clean up
    out, empty = [], []
    seen_real = False
    for ch in book.chapters:
        if not ch.include:
            continue
        if not seen_real and BYLINE_RE.match(ch.title or ""):
            size = sum(len(plain(b.text or " ".join(b.lines or []))) for b in ch.blocks)
            says = [re.sub(r"[\W_]+", "", plain(b.text or " ".join(b.lines or []))).lower() for b in ch.blocks]
            later = {re.sub(r"[\W_]+", "", x).lower() for c in book.chapters for x in (c.title or "", (c.label or "") + (c.title or "")) if c is not ch}
            named = re.match(r"\s*(?:by|By|BY)\s+((?:[A-Z\u00c0-\u00de][\w.'\u2019-]*\s*){1,5})", ch.title)
            listed = not CONTENTS_RE.match(ch.title) and len(ch.blocks) >= 3 and sum(1 for t in says if t in later or re.sub(r"^[\divxlc]+", "", t) in later) >= 0.6 * len(says)
            if len(ch.blocks) <= 3 and size < 400 or listed:       # (the title page, or the title page and the list of contents)
                if named and not book.author and re.search(r"[A-Z]\S*\s+\S*[A-Z]", named.group(1)):
                    book.author = named.group(1).strip()
                book.front_blocks.extend(ch.blocks)
                continue
            if re.match(r"\s*(translated|illustrated|edited|written|retold)\s+by\s", ch.title, re.I) and size > 400 and not ch.label:
                # (the text of the first chapter comes right under the title page: "Translated by ..." isn't its title)
                k = next(k for k, c in enumerate(book.chapters) if c is ch)
                then = (book.chapters[k + 1].title or "").strip() if k + 1 < len(book.chapters) else ""
                ch.title = {"II": "I", "2": "1", "II.": "I.", "2.": "1.", "Chapter 2": "Chapter 1", "Chapter II": "Chapter I", "CHAPTER II": "CHAPTER I",
                            "CHAPTER 2": "CHAPTER 1"}.get(then, book.title or ch.title)
        if ch.blocks:
            seen_real = True
        while ch.blocks and ch.blocks[0].kind == "scene":
            ch.blocks.pop(0)
        while ch.blocks and ch.blocks[-1].kind == "scene":
            ch.blocks.pop()
        if s.get("skip_contents") and CONTENTS_RE.match(ch.title or ""):
            continue
        if strip and re.match(r"^\s*afterword\s*$", ch.title or "", re.I) and \
                all(b.kind == "anote" for b in ch.blocks):
            if out:                          # AO3 "Afterword" = the work's end notes
                out[-1].blocks.extend(ch.blocks)
            continue
        if s.get("drop_empty") and ch.level == 1 and not ch.blocks:
            empty.append((ch.label + " " + ch.title).strip())
            continue
        out.append(ch)
    book.chapters = out
    whole = " ".join((book.title or "").split())
    name = re.sub(r"^The Project Gutenberg e-?(?:book|text) of\s+", "", whole, flags=re.I)
    m = re.match(r"(.+?),? by ([^,]+?)\.?$", name) if name != whole or book.author else None
    if m and (not book.author or re.sub(r"[\W_]+", "", m.group(2)).lower() == re.sub(r"[\W_]+", "", book.author).lower()):
        book.title, book.author = m.group(1), book.author or m.group(2)      # ("Peter Pan, by J. M. Barrie")
    elif name != (book.title or ""):
        book.title = name
    if empty and out and log is not None:
        names = ", ".join(f"\u201c{t[:60]}\u201d" for t in empty[:6]) + (", \u2026" if len(empty) > 6 else "")
        log(f"Headings with no text under them were left out: {names}. Untick \u201cDrop empty chapters\u201d on the Import Book step to keep them.")
    if not s.get("keep_front_text"):
        n = sum(len(plain(b.text or " ".join(b.lines or [])).split()) for b in book.front_blocks)
        if n >= 60 and log is not None:                      # (3.1.0: it was left out without a word)
            log(f"About {n} words before the first chapter aren't in the book: tick \u201cKeep text before the first chapter\u201d on "
                "the Import Book step to keep them.")
        book.front_blocks = []
    else:
        book.front_blocks = [b for b in book.front_blocks if b.kind != "scene"]
    return book


# --------------------------------------------------------------------------
# EPUB
# --------------------------------------------------------------------------
NS = {"opf": "http://www.idpf.org/2007/opf", "dc": "http://purl.org/dc/elements/1.1/",
      "c": "urn:oasis:names:tc:opendocument:xmlns:container"}


class _EpubNames:
    """The files of an e-book by the names its pages use for them: %20 for a space, letters of other alphabets as %D0%B3,
    capitals or accents written another way, back slashes. (3.1.0: only a name written exactly as in the ZIP file was found - the
    other chapters and pictures were left out without a word.)"""

    def __init__(self, z):
        self.names = set(z.namelist())
        self.others = {}
        for n in self.names:
            self.others.setdefault(self._key(n), n)
            try:                                             # (a ZIP file that doesn't say its names are UTF-8)
                self.others.setdefault(self._key(n.encode("cp437").decode("utf-8")), n)
            except (UnicodeEncodeError, UnicodeDecodeError):
                pass

    @staticmethod
    def _key(n):
        return unicodedata.normalize("NFC", n.replace("\\", "/")).casefold().lstrip("/")

    def find(self, base, href):
        """The file's name in the ZIP file (the plain path when there is none)."""
        href = (href or "").strip()
        first = posixpath.normpath(posixpath.join(base, href))
        for h in (href, _unquote(href), re.split("[#?]", href)[0], _unquote(re.split("[#?]", href)[0])):
            p = posixpath.normpath(posixpath.join(base, h.replace("\\", "/")))
            for q in (p, p.lstrip("/")):
                if q in self.names:
                    return q
            got = self.others.get(self._key(p))
            if got is not None:
                return got
        return first


EPUB_PROBLEM = ("This e-book can't be read: the file is damaged, only partly downloaded, or not really an EPUB. If it opens in an "
                "e-book program, save it again from there as EPUB and choose that file.")
DOCX_PROBLEM = ("This Word document can't be read: the file is damaged, password-protected, or not really a .docx file. If it opens "
                "in Word, save it again as a Word document (.docx) without a password and choose that file.")
KIND_PROBLEM = ("BookForge can't read this kind of file. Open it in the program it was made with, save it as a Word document (.docx), "
                "EPUB or plain text, and choose that file.")


# How publishers scramble only the fonts inside an e-book (InDesign and others do it by themselves): its text is open
FONT_SCRAMBLE = ("http://www.idpf.org/2008/embedding", "http://ns.adobe.com/pdf/enc#rc")


def _is_locked(enc):
    """Whether an e-book's encryption list (META-INF/encryption.xml) locks its text (DRM). Books with only their fonts scrambled
    were refused as "DRM-protected" too."""
    parts = re.findall(r"<(?:\w+:)?EncryptedData\b.*?</(?:\w+:)?EncryptedData>", enc, re.S)
    if not parts:
        return "EncryptedData" in enc
    for p in parts:
        how = re.search(r"""EncryptionMethod[^>]*Algorithm=["']([^"']*)""", p)
        what = re.search(r"""CipherReference[^>]*URI=["']([^"']*)""", p)
        if not (how and (how.group(1).lower().strip() in FONT_SCRAMBLE or "obfuscation" in how.group(1).lower()) or
                what and re.search(r"\.(otf|ttf|ttc|woff2?|dfont)$", what.group(1), re.I)):
            return True
    return False


def _xml(raw):
    """An e-book's own lists (container, package file), also when they aren't quite correct XML: something before the first tag, a
    bare "&" or a web page's &nbsp; in the title. (Such a book opened everywhere else, but not in BookForge.)"""
    try:
        return ET.fromstring(raw)
    except ET.ParseError:
        t = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", "replace").lstrip("\ufeff \t\r\n")
        t = re.sub(r"^<\?xml[^>]*\?>", "", t)
        t = re.sub(r"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)([A-Za-z][A-Za-z0-9]*;)?", lambda m: html.escape(
            html.unescape("&" + m.group(1)), quote=False) if m.group(1) else "&amp;", t)
        return ET.fromstring(t)


def parse_epub(path, s, log=None):
    log = log or (lambda m: None)
    try:
        z = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError) as e:
        if isinstance(e, OSError) and not isinstance(e, zipfile.BadZipFile) and not os.path.isfile(path):
            raise
        raise ValueError(EPUB_PROBLEM) from e
    files = _EpubNames(z)
    names = files.names
    if "META-INF/encryption.xml" in names:
        if _is_locked(z.read("META-INF/encryption.xml").decode("utf-8", "ignore")):
            raise ValueError("This EPUB is DRM-protected and can't be opened.")
    try:
        try:
            roots = _xml(z.read("META-INF/container.xml")).findall(".//{*}rootfile")
            root = next((r for r in roots if "oebps-package" in (r.get("media-type") or "")),       # (not the PDF that is in it too)
                        roots[0] if roots else None)
            opf_path = files.find("", root.get("full-path"))
            if opf_path not in names:
                raise KeyError(opf_path)
        except (KeyError, AttributeError, ET.ParseError):       # (no list of its parts: its package file is looked for)
            opf_path = sorted((n for n in names if n.lower().endswith(".opf")), key=len)[0]
        base = posixpath.dirname(opf_path)
        opf = _xml(z.read(opf_path))
        manifest_el, spine_el = opf.find("{*}manifest"), opf.find("{*}spine")
        if manifest_el is None or spine_el is None:
            raise KeyError("manifest / spine")
    except (KeyError, IndexError, ET.ParseError, zipfile.BadZipFile, UnicodeDecodeError) as e:
        raise ValueError(EPUB_PROBLEM) from e
    meta = {}
    t = opf.find(".//dc:title", NS)
    creators = [(x.text or "").strip() for x in opf.findall(".//dc:creator", NS) if (x.text or "").strip()]
    l = opf.find(".//dc:language", NS)
    meta["title"] = (t.text or "").strip() if t is not None else ""
    meta["author"] = " and ".join(creators[:3])
    meta["language"] = (l.text or "en").strip() if l is not None else "en"
    manifest = {}
    for it in manifest_el:
        manifest[it.get("id")] = (files.find(base, it.get("href", "")),
                                  it.get("media-type", ""), it.get("properties", "") or "")
    toc_titles = []
    for _id, (href, mt, props) in manifest.items():
        try:
            if mt == "application/x-dtbncx+xml" and href in names:
                import warnings
                from bs4 import XMLParsedAsHTMLWarning
                warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
                ncx = BeautifulSoup(z.read(href), "html.parser")
                toc_titles += [x.get_text(" ", strip=True) for x in ncx.find_all("navlabel")]
            elif "nav" in props and href in names:
                nav = BeautifulSoup(z.read(href), "html.parser")
                toc_titles += [a.get_text(" ", strip=True) for a in nav.find_all("a")]
        except Exception:
            pass
    meta["toc_titles"] = toc_titles
    import bf_keepfmt
    css = ""
    for _id, (href, mt, _props) in manifest.items():
        if mt == "text/css" and href in names:
            css += z.read(href).decode("utf-8", "ignore") + "\n"
    rules = bf_keepfmt.css_rules(css)
    bf_keepfmt.set_emphasis(bf_keepfmt.Context(rules))       # (italics and bold made with the stylesheet)
    if s.get("keep_format"):
        bf_keepfmt.set_current(bf_keepfmt.Context(rules))
    try:
        return _epub_spine(z, files, opf, manifest, meta, s, log)
    finally:
        bf_keepfmt.set_emphasis(None)
        if s.get("keep_format"):
            bf_keepfmt.set_current(None)


def _openings_first(docs):
    """The parts of an e-book, with what stands over a part's first heading put under it: the chapter's ornament, its number
    ("Chapter 2" as a small line over the title; it stays right above it), a name or a date. They were the last lines of the
    chapter before."""
    plans = []
    for k, ev in enumerate(docs):
        h = next((i for i, e in enumerate(ev) if e[0] == "head"), None)
        pre = ev[:h] if h else []
        if not pre or len(pre) > 6 or not all(e[0] in ("image", "scene") or e[0] == "para" and len(plain(e[1])) <= 80 for e in pre):
            continue
        j = h
        while j < len(ev) and ev[j][0] == "head":
            j += 1
        number = [e for e in pre if e[0] == "para" and _chapter_number(plain(e[1]))]
        rest = [e for e in pre if e not in number]
        plans.append((k, number + ev[h:j] + rest + ev[j:], any(e[0] == "para" for e in rest)))
    usual = sum(1 for _k, _ev, words in plans if words)
    heads = sum(1 for ev in docs if any(e[0] == "head" for e in ev))
    for k, ev, words in plans:
        if not words or usual >= 2 and usual >= 0.5 * heads:         # (once only: it can be the last line of the chapter before)
            docs[k] = ev
    return docs


# the parts of a book that its list of contents names, but that aren't chapters
_TOC_FRONT = re.compile(r"^\W*(front\s+)?(cover|title\s*page|half[\s-]*title(\s+page)?|copyright(\s+page)?|(table\s+of\s+)?contents|imprint|"
                        r"dedication|epigraph|frontispiece|start|begin(ning)?(\s+reading)?)\W*$", re.I)


def _toc_marks(z, files, manifest):
    """[(file, the place in it or "", level, title)]: the chapters of an e-book as its list of contents names them."""
    out = []

    def ends(base, href):
        path, _hash, frag = (href or "").strip().partition("#")
        return files.find(base, path), _unquote(frag)
    for _id, (href, mt, props) in manifest.items():
        if href not in files.names or not ("nav" in props.split() or mt == "application/x-dtbncx+xml"):
            continue
        got, base = [], posixpath.dirname(href)
        try:
            page = BeautifulSoup(z.read(href), "html.parser")
        except Exception:
            continue
        if "nav" in props.split():
            nav = next((n for n in page.find_all("nav") if "toc" in str(n.get("epub:type") or n.get("role") or "")), page.find("nav"))
            for a in nav.find_all("a", href=True) if nav is not None else ():
                got.append(ends(base, a["href"]) + (len(a.find_parents("ol")), norm_ws(a.get_text(" ")).strip()))
        else:
            for p in page.find_all("navpoint"):
                label, src = p.find("navlabel"), p.find("content")
                if label is not None and src is not None:
                    got.append(ends(base, src.get("src")) + (len(p.find_parents("navpoint")) + 1, norm_ws(label.get_text(" ")).strip()))
        got = [g for g in got if g[0] in files.names and g[3]]
        if len(got) > len(out):
            out = got
    seen, places = [], set()
    for g in out:
        if g[:2] not in places:                 # (two entries for one place: the first)
            places.add(g[:2])
            seen.append(g)
    return seen


_TOC_SIGN = "\ue0fc"


def _mark_chapters(soup, marks):
    """Put the chapters that an e-book's list of contents names into its page as headings (signed, so that they are known again)."""
    body = soup.body or soup
    for _href, frag, level, title in marks:
        new = soup.new_tag(f"h{min(level, 6)}")
        new.string = _TOC_SIGN + title
        at = body.find(id=frag) or body.find("a", attrs={"name": frag}) if frag else None
        while at is not None and at.parent is not None and at.parent is not body and \
                (at.name in INLINE or at.parent.name in ("p", "li", "tr", "td", "table") or at.name in ("li", "tr", "td")):
            at = at.parent
        if at is not None and at is not body:
            at.insert_before(new)
        else:
            body.insert(0, new)


def _toc_heads(events):
    """The signed headings of _mark_chapters as chapter headings: the page's own lines with the same words ("CHAPTER ONE" / "The Road")
    are that heading, not text under it."""
    def norm(t):
        return re.sub(r"[\W_]+", "", t).lower()
    out, i = [], 0
    while i < len(events):
        e = events[i]
        if e[0] != "head" or not e[2].startswith(_TOC_SIGN):
            out.append(e)
            i += 1
            continue
        title, i = e[2][len(_TOC_SIGN):], i + 1
        t, acc, used, pics = norm(title), "", [], []
        while i < len(events) and len(used) + len(pics) < 6:
            x = events[i]
            if x[0] == "image":
                pics.append(x)
                i += 1
                continue
            words = plain(x[1]) if x[0] in ("para", "subtitle") else x[2] if x[0] == "head" else ""
            n = norm(words)
            if not n or x[0] == "head" and x[2].startswith(_TOC_SIGN) or not (
                    t.startswith(acc + n) or not acc and len(n) > 3 and t.endswith(n) or
                    len(used) == 1 and _chapter_number(used[0]) and acc == t and len(words) < 90 and x[0] == "head"):
                break
            used.append(" ".join(words.split()))
            acc = acc + n if t.startswith(acc + n) else t
            i += 1
        if len(used) > 1 and acc == t and _chapter_number(used[0]):
            out += [("head", e[1], used[0]), ("head", e[1], " ".join(used[1:]))]
        else:
            out.append(("head", e[1], title))
        out += pics
    return out


def _epub_spine(z, files, opf, manifest, meta, s, log):
    names, gone, lost = files.names, 0, 0
    spine = [ir.get("idref") for ir in opf.find("{*}spine")
             if ir.get("linear", "yes") != "no"]
    events, images = [], {}
    first_doc, docs, hrefs = True, [], []
    for idref in spine:
        if idref not in manifest:
            continue
        href, mt, props = manifest[idref]
        if "nav" in props and s.get("skip_contents"):
            continue
        if href not in names:
            gone += 1
            continue
        doc_events = []
        if (mt or "").lower() in ("image/jpeg", "image/png", "image/gif", "image/webp", "image/bmp"):
            # (a picture as a page of its own, in comics and picture books: its bytes were read as text, hundreds of pages of it)
            doc_events.append(("image", posixpath.basename(href)))
        else:
            soup = _page(z.read(href))
            walk(soup.body or soup, doc_events, s.get("strip_gutenberg", True))
        if first_doc and s.get("skip_cover"):
            texty = [e for e in doc_events if e[0] != "image"]
            if not texty:
                first_doc = False
                continue
        first_doc = False
        docs.append(doc_events)
        hrefs.append(href)
    # an e-book without headings (its chapter titles are ordinary lines in big letters): its list of contents says where they are
    marks = _toc_marks(z, files, manifest) if s.get("split_mode", "Auto") == "Auto" else []
    real = [m for m in marks if m[0] in hrefs and not _TOC_FRONT.match(m[3])]
    heads = sum(1 for ev in docs for e in ev if e[0] == "head")
    lines = sum(1 for ev in docs for e in ev if e[0] == "para" and len(e[1]) < 80 and PARA_CHAPTER_RE.match(plain(e[1]).strip()) and
                _chapter_number(plain(e[1]), s))
    if len(real) >= 3 and heads < len(real) / 3 and lines * 0.8 <= len(real):
        first = min(hrefs.index(m[0]) for m in real)
        for k, href in enumerate(hrefs):
            mine = [m for m in marks if m[0] == href and (m in real or k > first)]
            if mine:
                soup, docs[k] = _page(z.read(href)), []
                _mark_chapters(soup, [m for m in mine if m[1]] + [m for m in reversed(mine) if not m[1]])
                walk(soup.body or soup, docs[k], s.get("strip_gutenberg", True))
                docs[k] = _toc_heads(docs[k])
    for doc_events, href in zip(_openings_first(docs), hrefs):
        ddir = posixpath.dirname(href)
        for e in doc_events:
            if e[0] == "image":
                src = files.find(ddir, e[1]) if not e[1].lower().startswith("data:") else f"{href}#{len(events)}"
                if s.get("include_images"):
                    if src in names:
                        images[src] = z.read(src)
                    elif e[1].lower().startswith("data:"):       # (3.1.0: a picture written into the page itself)
                        images[src] = html_picture(e[1], "")[0]
                    if not images.get(src):
                        lost += 1
                events.append(("image", src))
            else:
                events.append(e)
    extra = 0
    for ir in opf.find("{*}spine"):                     # (3.1.0: they were left out without a word)
        if ir.get("linear", "yes") == "no" and ir.get("idref") in manifest:
            href, _mt, props = manifest[ir.get("idref")]
            if href in names and "nav" not in props:
                sp = _page(z.read(href))
                if len((sp.body or sp).get_text(" ").split()) >= 60:
                    extra += 1
    if extra:
        log(f"{extra} part(s) of this e-book aren't in its reading order (often notes or extras), so they were left out.")
    if gone:
        log(f"WARNING: {gone} part(s) of this e-book are missing from its file, so they couldn't be read.")
    if lost:
        log(f"WARNING: {lost} picture(s) of this e-book are missing from its file.")
    return events_to_book(events, s, meta, images, log)


# --------------------------------------------------------------------------
# AO3 work pages saved from a browser ("Save Page As", BF-007)
# --------------------------------------------------------------------------
AO3_STATS_KEEP = ("published", "updated", "completed", "words", "chapters")   # as AO3's own download


def _ao3_text(node):
    return " ".join(node.get_text("").split())


def _ao3_meta(soup, dl):
    """The work's tag list (dl.work.meta) as AO3's download has it: one "Label: value" pair per line, tags joined
    with commas, the stats line without the site's counters (comments, kudos, bookmarks, hits)."""
    out = soup.new_tag("dl")
    out["class"] = "tags"
    for dt in dl.find_all("dt", recursive=False):
        dd = dt.find_next_sibling("dd")
        if dd is None:
            continue
        label = _ao3_text(dt)
        stats = dd.find("dl")
        if stats is not None:
            parts = []
            for sdt in stats.find_all("dt"):
                sdd = sdt.find_next_sibling("dd")
                if sdd is not None and any(k in (sdt.get("class") or []) for k in AO3_STATS_KEEP):
                    parts.append(f"{_ao3_text(sdt)} {_ao3_text(sdd)}")
            value = " ".join(parts)
        elif dd.find("li"):
            value = ", ".join(_ao3_text(li) for li in dd.find_all("li") if _ao3_text(li))
        else:
            value = _ao3_text(dd)
        if label and value:
            a, b = soup.new_tag("dt"), soup.new_tag("dd")
            a.string, b.string = label, value
            out.append(a)
            out.append(b)
    box = soup.new_tag("div")
    box["class"] = "meta"
    box.append(out)
    return box


def ao3_work_page(soup):
    """A work page saved from archiveofourown.org in a browser: keep only the work - its tag list and #workskin
    (title, author, summary, notes, chapters, end notes) - and leave out the site around it: navigation, the work's
    menus, Actions, kudos, comments and the comment box, bookmark controls and the footer. Nothing inside the work's
    own text (.userstuff) is touched. Returns {"title", "author"} or None when it isn't such a page."""
    ws = soup.find(id="workskin")
    if ws is None or soup.body is None:
        return None
    foot = soup.find(id="footer")
    site = (soup.select_one("dl.work.meta") or soup.select_one("#main.works-show, #main.chapters-show") or
            (soup.find(id="feedback") is not None and soup.find(id="kudos") is not None) or
            (foot is not None and "otwarchive" in foot.get_text(" ").lower()))
    if not site:
        return None
    meta_dl = soup.select_one("dl.work.meta")
    after = [n for n in soup.select("div.afterword, #work_endnotes")
             if ws not in n.parents and not any(p in n.parents for p in soup.select("div.afterword") if p is not n)]
    info = {"title": "", "author": ""}
    t = ws.select_one("div.preface h2.title")
    if t is not None:
        info["title"] = _ao3_text(t)
        h1 = soup.new_tag("h1")
        h1.string = info["title"]
        t.replace_with(h1)
    by = ws.select_one("div.preface h3.byline")
    if by is not None:
        names = [_ao3_text(a) for a in by.find_all("a", rel=lambda v: v and "author" in v)] or [_ao3_text(by)]
        info["author"] = ", ".join(n for n in names if n)
        d = soup.new_tag("div")
        d["class"] = "byline"
        d.string = "by " + info["author"]
        by.replace_with(d)
    for h in ws.select("h3.title"):                       # "<a>Chapter 1</a>: First Light" -> one plain line
        h.string = _ao3_text(h)
    chs = ws.find(id="chapters")
    if chs is not None and not chs.select("h3.title"):    # a one-shot: its text is one chapter, named as the work
        h = soup.new_tag("h3")
        h["class"] = "title"
        h.string = info["title"] or "Untitled"
        chs.insert(0, h)
    info["chapter_level"] = 3                              # every chapter title is an h3 (also just one)
    for junk in ws.select(".landmark, ul.actions, div.actions, ul.navigation, form, div.series ul.series, "
                          "#chapter_index, .chapter.navigation"):
        if not any("userstuff" in (p.get("class") or []) for p in junk.parents):
            junk.decompose()
    keep = soup.new_tag("div")
    keep["id"] = "bf-ao3-work"
    if meta_dl is not None:
        keep.append(_ao3_meta(soup, meta_dl))
    keep.append(ws.extract())
    for a in after:
        keep.append(a.extract())
    soup.body.clear()
    soup.body.append(keep)
    return info


def _page_css(soup, path, ao3):
    """The page's own styles. An AO3 work page: only its work skin (AO3 starts every work-skin rule with
    #workskin) - never the site's own skin, so site colours (light or dark) don't become printed text colours."""
    sheets = [st.get_text() for st in soup.find_all("style")]
    if ao3 is not None:
        return "\n".join(c for c in sheets if "#workskin" in c)
    css = "\n".join(sheets)
    for ln in soup.find_all("link", rel=lambda v: v and "stylesheet" in (v if isinstance(v, list) else [v])):
        href = (ln.get("href") or "").split("?")[0].split("#")[0]
        if re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I):
            continue                                       # (remote: never fetched)
        cp = os.path.normpath(os.path.join(os.path.dirname(path), _unquote(href)))
        if os.path.isfile(cp):
            css += "\n" + open(cp, encoding="utf-8", errors="ignore").read()
    return css


def _unquote(p):
    import urllib.parse
    return urllib.parse.unquote(p)


def html_picture(src, base_dir):
    """(bytes, name, problem) for an <img src>: a picture file next to the page (a relative path, URL-encoded
    or file://, like a browser's "Save Page As, complete" folder) or one embedded in the page (data:). Pictures
    on the internet are never downloaded: problem says so."""
    import base64
    import urllib.parse
    src = (src or "").strip()
    if not src:
        return None, "", "a picture without a source"
    if src.lower().startswith("data:"):
        m = re.match(r"data:([^;,]*)(;base64)?,(.*)$", src, re.S | re.I)
        if not m:
            return None, "", "an embedded picture that can't be read"
        try:
            data = base64.b64decode(m.group(3)) if m.group(2) else urllib.parse.unquote_to_bytes(m.group(3))
        except Exception:
            return None, "", "an embedded picture that can't be read"
        return data, "", ""
    low = src.lower()
    if low.startswith(("http://", "https://", "//", "ftp://")):
        return None, src, "on the internet (BookForge never downloads pictures by itself)"
    if low.startswith("file:"):
        p = urllib.parse.urlparse(src).path
        if re.match(r"^/[A-Za-z]:", p):
            p = p[1:]                                      # file:///C:/... on Windows
        p = _unquote(p)
    else:
        p = _unquote(src.split("?")[0].split("#")[0])
        if not os.path.isabs(p):
            p = os.path.join(base_dir, p)
    p = os.path.normpath(p)
    if not os.path.isfile(p):
        alt = os.path.normpath(os.path.join(base_dir, src))       # a file name with a real "%" in it
        if not os.path.isfile(alt):
            return None, os.path.basename(p) or src, "missing (not next to the page)"
        p = alt
    try:
        with open(p, "rb") as f:
            return f.read(), os.path.basename(p), ""
    except OSError as e:
        return None, os.path.basename(p), f"can't be read ({e.strerror or e})"


def parse_html_file(path, s, log=None):
    log = log or (lambda m: None)
    raw = open(path, "rb").read()
    soup = _page(raw)
    # (with "Remove Gutenberg / Standard Ebooks / AO3 boilerplate" unticked the page is read whole, as before)
    ao3 = ao3_work_page(soup) if s.get("strip_gutenberg", True) else None
    if ao3 is not None:
        log("AO3 work page: only the work was read (the site's menus, kudos, comments and footer were left out).")
    import bf_keepfmt
    css = _page_css(soup, path, ao3)
    rules = bf_keepfmt.css_rules(css)
    bf_keepfmt.set_layout(bf_keepfmt.Context(rules, bf_keepfmt.css_selectors(css, layout=True)))   # (BF-013)
    bf_keepfmt.set_emphasis(bf_keepfmt.Context(rules, bf_keepfmt.css_selectors(css)))
    if s.get("keep_format"):
        bf_keepfmt.set_current(bf_keepfmt.Context(rules, bf_keepfmt.css_selectors(css), inherit=True))
    events = []
    PICTURES_IN_PLACE[:] = [True] if s.get("include_images") else []
    try:
        walk(soup.body or soup, events, s.get("strip_gutenberg", True))
    finally:
        PICTURES_IN_PLACE[:] = []
        bf_keepfmt.set_emphasis(None)
        bf_keepfmt.set_current(None)
        bf_keepfmt.set_layout(None)
    meta = {"title": (soup.title.get_text().strip() if soup.title else "")}
    h1 = soup.find("h1")
    h1t = " ".join(h1.get_text(" ").split()) if h1 else ""
    if h1t and meta["title"].startswith(h1t) and len(h1t) < len(meta["title"]):
        meta["title"] = h1t           # e.g. AO3: "<Title> - <Author> - <Fandom>" -> "<Title>"
    pg = gutenberg_info((soup.body or soup).get_text("\n"))
    t = re.sub(r"\s*\|\s*Project Gutenberg\s*$", "", re.sub(r"^The Project Gutenberg e-?(book|text) of\s+", "", meta["title"], flags=re.I),
               flags=re.I)
    if pg[0] or t != meta["title"]:              # (a Project Gutenberg page is called "Peter Pan, by J. M. Barrie")
        m = re.match(r"(.+?),? by ([^,]+)$", t, re.S)
        meta["title"] = pg[0] or (m.group(1) if m else t)
        meta["author"] = pg[1] or (m.group(2) if m else "")
    if ao3 is not None:
        meta["title"] = ao3["title"] or meta["title"]
        meta["author"] = ao3["author"]
        meta["chapter_level"] = ao3["chapter_level"]
    images = {}
    base_dir = os.path.dirname(path)
    pics = [i for i, e in enumerate(events) if e[0] == "image"]
    if pics and not s.get("include_images"):
        log(f"This page has {len(pics)} picture(s). They aren't printed: tick \u201cInclude pictures from the "
            "source\u201d on the Import Book step to print them.")
    elif pics:
        import bf_pictures
        problems = []
        for k, i in enumerate(pics, 1):
            src = events[i][1]
            data, name, problem = html_picture(src, base_dir)
            if data is not None:
                try:
                    if bf_pictures.check(data)[0] == "part":
                        log(f"A picture ({name or f'picture {k}.png'}) is damaged: only the part of it that can be read is printed.")
                    data, name = bf_pictures.normalise(data, name or f"picture {k}.png")
                except ValueError as e:
                    data, problem = None, str(e)
            if data is None:
                problems.append(f"{name or src[:60]}: {problem}")
                events[i] = ("image", src)
                continue
            key = name if name not in images else f"{k} {name}"
            images[key] = data
            events[i] = ("image", key)
        if problems:
            log(f"WARNING: {len(problems)} picture(s) couldn't be included: " + "; ".join(problems[:5]) +
                ("..." if len(problems) > 5 else ""))
    return events_to_book(events, s, meta, images, log)


# Word's Insert > Symbol characters (w:sym): the Symbol font's codes as Unicode letters (BF-018). Wingdings has
# no full Unicode equivalent: only the common bullets, boxes, ticks and faces are converted (others are named in
# a warning instead of disappearing silently).
SYMBOL_FONT = dict(zip(range(0x20, 0x7F), (
    " !\u2200#\u2203%&\u220b()\u2217+,\u2212./0123456789:;<=>?\u2245\u0391\u0392\u03a7\u0394\u0395\u03a6\u0393"
    "\u0397\u0399\u03d1\u039a\u039b\u039c\u039d\u039f\u03a0\u0398\u03a1\u03a3\u03a4\u03a5\u03c2\u03a9"
    "\u039e\u03a8\u0396[\u2234]\u22a5_\u203e\u03b1\u03b2\u03c7\u03b4\u03b5\u03c6\u03b3\u03b7\u03b9\u03d5"
    "\u03ba\u03bb\u03bc\u03bd\u03bf\u03c0\u03b8\u03c1\u03c3\u03c4\u03c5\u03d6\u03c9\u03be\u03c8\u03b6{|}\u223c")))
SYMBOL_FONT.update(zip(range(0xA0, 0xFF), (
    "\u20ac\u03d2\u2032\u2264\u2044\u221e\u0192\u2663\u2666\u2665\u2660\u2194\u2190\u2191\u2192\u2193"
    "\u00b0\u00b1\u2033\u2265\u00d7\u221d\u2202\u2022\u00f7\u2260\u2261\u2248\u2026\u23d0\u23af\u21b5"
    "\u2135\u2111\u211c\u2118\u2297\u2295\u2205\u2229\u222a\u2283\u2287\u2284\u2282\u2286\u2208\u2209"
    "\u2220\u2207\u00ae\u00a9\u2122\u220f\u221a\u22c5\u00ac\u2227\u2228\u21d4\u21d0\u21d1\u21d2\u21d3"
    "\u25ca\u27e8\u00ae\u00a9\u2122\u2211\u239b\u239c\u239d\u23a1\u23a2\u23a3\u23a7\u23a8\u23a9\u23aa"
    "\u0000\u27e9\u222b\u2320\u23ae\u2321\u239e\u239f\u23a0\u23a4\u23a5\u23a6\u23ab\u23ac\u23ad")))
WINGDINGS = {0x4A: "\u263a", 0x4B: "\U0001f610", 0x4C: "\u2639", 0x6C: "\u25cf", 0x6E: "\u25a0", 0x6F: "\u25a1",
             0x71: "\u2751", 0x76: "\u2756", 0xA7: "\u25aa", 0xA8: "\u25fb", 0xD8: "\u27a2", 0xE8: "\u2794",
             0xFB: "\u2718", 0xFC: "\u2714", 0xFD: "\u2612", 0xFE: "\u2611"}


def word_symbol(font, code):
    """The Unicode letter for a Word symbol (w:sym font + code; codes are often given as F0xx), or ''."""
    c = code & 0xFF if 0xF000 <= code <= 0xF0FF else code
    f = (font or "").strip().lower()
    if f == "symbol":
        ch = SYMBOL_FONT.get(c, "")
        return "" if ch == "\u0000" else ch
    if f == "wingdings":
        return WINGDINGS.get(c, "")
    if not f.startswith(("wingdings", "webdings", "zapf", "marlett", "mt extra")) and code < 0xF000:
        return chr(code)                                  # an ordinary font: the code is the letter
    return ""


_STRICT_NS = (("http://purl.oclc.org/ooxml/officeDocument/relationships", "http://schemas.openxmlformats.org/officeDocument/2006/relationships"),
              ("http://purl.oclc.org/ooxml/officeDocument/", "http://schemas.openxmlformats.org/officeDocument/2006/"),
              ("http://purl.oclc.org/ooxml/wordprocessingml/main", "http://schemas.openxmlformats.org/wordprocessingml/2006/main"),
              ("http://purl.oclc.org/ooxml/drawingml/", "http://schemas.openxmlformats.org/drawingml/2006/"))


def _open_docx(path):
    """The Word document at path. python-docx only knows Word's usual kind of .docx: one saved as "Strict Open XML Document" (a choice
    in Word's Save As) is put into the usual words first, and so is one that has macros or is a template."""
    import docx
    try:
        return docx.Document(path)
    except (KeyError, ValueError):
        out = io.BytesIO()
        with zipfile.ZipFile(path) as z, zipfile.ZipFile(out, "w") as new:
            for n in z.namelist():
                data = z.read(n)
                if n.endswith((".xml", ".rels")):
                    t = data.decode("utf-8")
                    if n == "[Content_Types].xml":
                        t = re.sub(r"application/vnd\.(?:ms-word\.(?:document|template)\.macroEnabled|openxmlformats-officedocument\."
                                   r"wordprocessingml\.template)\.main\+xml",
                                   "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml", t)
                    strict = "http://purl.oclc.org/ooxml/" in t
                    for a, b in _STRICT_NS:
                        t = t.replace(a, b)
                    if strict:                  # (its own words for left and right)
                        t = re.sub(r'(<w:(?:jc|lvlJc)\b[^>]*w:val=")(start|end)"', lambda m: m.group(1) + dict(start="left", end="right")[m.group(2)] + '"', t)
                    data = t.encode("utf-8")
                new.writestr(n, data)
        out.seek(0)
        return docx.Document(out)


def parse_docx(path, s, log=None):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from collections import Counter
    log = log or (lambda m: None)
    try:
        d = _open_docx(path)
    except PermissionError:
        raise
    except Exception as e:
        raise ValueError(DOCX_PROBLEM) from e
    # python-docx looks through all the styles for every word that has a format: a document with Word's 370 styles took ten seconds
    # for thirty pages
    known, look_up = {}, d.part.get_style

    def get_style(style_id, style_type):
        if (style_id, style_type) not in known:
            known[style_id, style_type] = look_up(style_id, style_type)
        return known[style_id, style_type]
    d.part.get_style = get_style
    numbering = None
    try:
        numbering = d.part.numbering_part.element
    except Exception:
        pass

    def num_format(num_id, ilvl):
        if numbering is None:
            return None
        for num in numbering.findall(qn("w:num")):
            if num.get(qn("w:numId")) == str(num_id):
                an = num.find(qn("w:abstractNumId"))
                aid = an.get(qn("w:val")) if an is not None else None
                for ab in numbering.findall(qn("w:abstractNum")):
                    if ab.get(qn("w:abstractNumId")) == aid:
                        for lv in ab.findall(qn("w:lvl")):
                            if lv.get(qn("w:ilvl")) == str(ilvl):
                                nf = lv.find(qn("w:numFmt"))
                                return nf.get(qn("w:val")) if nf is not None else None
        return None

    def num_level(num_id, ilvl):
        """(first number, text) of a list's level: its start value (also one set for this list only) and its pattern, "%1)".
        (Every list started at 1 and was numbered "1.")"""
        start, text = 1, None
        if numbering is None:
            return start, text

        def val(el, tag):
            x = el.find(qn(tag)) if el is not None else None
            return x.get(qn("w:val")) if x is not None else None
        for num in numbering.findall(qn("w:num")):
            if num.get(qn("w:numId")) != str(num_id):
                continue
            aid = val(num, "w:abstractNumId")
            levels = [lv for ab in numbering.findall(qn("w:abstractNum")) if ab.get(qn("w:abstractNumId")) == aid
                      for lv in ab.findall(qn("w:lvl"))]
            over = [o for o in num.findall(qn("w:lvlOverride")) if o.get(qn("w:ilvl")) == str(ilvl)]
            levels += [lv for o in over for lv in o.findall(qn("w:lvl"))]
            for lv in levels:
                if lv.get(qn("w:ilvl")) == str(ilvl):
                    start, text = val(lv, "w:start") or start, val(lv, "w:lvlText") or text
            for o in over:
                start = val(o, "w:startOverride") or start
            break
        try:
            return int(start), text
        except ValueError:
            return 1, text

    def list_mark(num_id, ilvl, fmt, heading=False):
        """What Word shows in front of this list point, from the numbers counted so far: "3.", "(c)", "2.1"."""
        text = num_level(num_id, ilvl)[1]
        own = fmt_number(counters[(num_id, ilvl)], fmt)
        if not text or not re.search("%[1-9]", text):
            return own

        def one(m):
            k = int(m.group(1)) - 1
            if k == ilvl:
                return own[:-1]
            f = num_format(num_id, k)
            return fmt_number(counters.get((num_id, k), num_level(num_id, k)[0]), f if f not in (None, "bullet", "none") else "decimal")[:-1]
        mark = " ".join(clean_chars(re.sub("%([1-9])", one, text)).split())
        return mark if 0 < len(mark) <= (16 if not heading else 60) else own

    def num_of(p):
        """(list, level) of a paragraph's automatic number, its own or its style's; None without one."""
        found = level = None
        ppr, st = p._p.pPr, p.style
        try:
            for _ in range(12):
                np = ppr.find(qn("w:numPr")) if ppr is not None else None
                if np is not None:
                    i, lv = np.find(qn("w:numId")), np.find(qn("w:ilvl"))
                    if lv is not None and level is None:
                        level = int(lv.get(qn("w:val")))
                    if i is not None:
                        found = int(i.get(qn("w:val")))
                        break
                if st is None:
                    break
                ppr, sid, st = st.element.pPr, st.style_id, st.base_style
            if not found or numbering is None:
                return None
            if level is None:                       # (a style's number: the list says which level is the style's)
                level = 0
                if ppr is not p._p.pPr:
                    for num in numbering.findall(qn("w:num")):
                        if num.get(qn("w:numId")) == str(found):
                            aid = num.find(qn("w:abstractNumId")).get(qn("w:val"))
                            for ab in numbering.findall(qn("w:abstractNum")):
                                if ab.get(qn("w:abstractNumId")) == aid:
                                    for lv in ab.findall(qn("w:lvl")):
                                        ps = lv.find(qn("w:pStyle"))
                                        if ps is not None and ps.get(qn("w:val")) == sid:
                                            level = int(lv.get(qn("w:ilvl")))
            return found, level
        except (AttributeError, TypeError, ValueError):
            return None

    def next_mark(num_id, ilvl, fmt, heading=False):
        """The number of the next point of a list, counted."""
        key = (num_id, ilvl)
        counters[key] = counters.get(key, num_level(num_id, ilvl)[0] - 1) + 1
        for k2 in [k for k in counters if k[0] == num_id and k[1] > ilvl]:
            counters.pop(k2)
        return list_mark(num_id, ilvl, fmt, heading)

    def fmt_number(n, fmt):
        return list_number(n, fmt)

    from docx.text.run import Run
    from docx.text.paragraph import Paragraph
    from docx.table import Table
    W_R, W_HL = qn("w:r"), qn("w:hyperlink")
    W_NS = W_R[:-1]
    M_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
    # Wrappers whose runs are part of the text Word shows: tracked insertions and moves, smart tags,
    # custom XML, simple fields and content controls. Tracked deletions (w:del, w:moveFrom) are left out.
    W_INTO = {qn("w:ins"), qn("w:moveTo"), qn("w:smartTag"), qn("w:customXml"), qn("w:fldSimple"),
              qn("w:sdt"), qn("w:sdtContent"), W_NS + "dir", W_NS + "bdo"}      # (dir, bdo: words set right to left)
    R_EMBED, R_ID = qn("r:embed"), qn("r:id")
    pictures = {}

    def runs_of(p):
        """The paragraph's runs in order, including the words of links and tracked insertions
        (p.runs only has the runs directly in the paragraph)."""
        out = []

        def visit(el):
            for c in el:
                if c.tag == W_R:
                    out.append(Run(c, p))
                elif c.tag == W_HL or c.tag in W_INTO:
                    visit(c)
                elif c.tag in (M_NS + "oMath", M_NS + "oMathPara"):      # an equation: as text (it was left out)
                    r = OxmlElement("w:r")
                    t = OxmlElement("w:t")
                    t.text = omml_text(c)
                    r.append(t)
                    out.append(Run(r, p))
        visit(p._p)
        return out

    def omml_text(el):
        """A Word equation as text: x = a/b, with raised and lowered letters."""
        n = el.tag.rsplit("}", 1)[-1]

        def part(tag):
            x = el.find(M_NS + tag)
            return omml_text(x).strip() if x is not None else ""

        def one(x):
            return f"({x})" if re.search(r"[\s+\-\u2212=/]", x) else x
        if n in ("t", "instrText"):
            return el.text or ""
        if n in ("rPr", "ctrlPr") or n.endswith("Pr"):
            return ""
        if n == "f":
            return f"{one(part('num'))}/{one(part('den'))}"
        if n in ("sSup", "sSub", "sSubSup"):
            lo, hi = part("sub"), part("sup")
            return part("e") + (f"{SUB_ON}{lo}{SUB_OFF}" if lo else "") + (f"{SUP_ON}{hi}{SUP_OFF}" if hi else "")
        if n == "rad":
            deg = part("deg")
            return (f"{SUP_ON}{deg}{SUP_OFF}" if deg else "") + "\u221a" + one(part("e"))
        if n == "d":
            pr = el.find(M_NS + "dPr")

            def ch(tag, d):
                x = pr.find(M_NS + tag) if pr is not None else None
                return d if x is None else (x.get(M_NS + "val") or "")
            return ch("begChr", "(") + (ch("sepChr", "|") or "|").join(
                omml_text(x) for x in el.findall(M_NS + "e")) + ch("endChr", ")")
        if n == "nary":
            pr = el.find(M_NS + "naryPr")
            x = pr.find(M_NS + "chr") if pr is not None else None
            lo, hi = part("sub"), part("sup")
            return ((x.get(M_NS + "val") if x is not None else None) or "\u222b") + \
                (f"{SUB_ON}{lo}{SUB_OFF}" if lo else "") + (f"{SUP_ON}{hi}{SUP_OFF}" if hi else "") + " " + part("e")
        if n in ("m", "eqArr"):
            return "; ".join(omml_text(x) for x in el if x.tag in (M_NS + "mr", M_NS + "e"))
        if n == "mr":
            return ", ".join(omml_text(x) for x in el)
        return "".join(omml_text(x) for x in el)

    def run_pictures(r):
        """Pictures in a run, as event names (their bytes go in `pictures`)."""
        if not s.get("include_images"):
            return []
        names = []
        for el in r._r.iter():
            rid = el.get(R_EMBED) if el.tag == qn("a:blip") else el.get(R_ID) if el.tag.endswith("}imagedata") else None
            if not rid:
                continue
            above = []
            for a in el.iterancestors():
                if a is r._r:
                    break
                above.append(a)
            if any(str(a.tag).endswith("}txbxContent") for a in above):
                continue                                   # (a picture in a text box comes with the box's own paragraphs: it was printed twice)
            old = next((a for a in above if str(a.tag).endswith("}Fallback")), None)
            if old is not None and old.getparent() is not None and any(True for _x in old.getparent().iter(qn("a:blip"))):
                continue                                   # (the same picture again, for programs older than Word 2010)
            try:
                part = d.part.related_parts[rid]
            except KeyError:
                continue
            name, data = posixpath.basename(str(part.partname)) or "picture", part.blob
            how = picture_shown(el)
            if how:
                import bf_pictures
                stem, ext = posixpath.splitext(name)
                name = stem + "-" + "-".join(f"{x:g}" for x in how) + ext
                if name not in pictures:
                    data = bf_pictures.cut_and_turned(data, *how) or data
            pictures.setdefault(name, data)
            names.append(name)
        return names

    def picture_shown(blip):
        """How Word shows a picture: (cut off on the left, top, right, bottom in %, turned clockwise by, mirrored, upside down), or None
        when it shows the whole file as it is. (The parts cut off in Word were printed.)"""
        fill = blip.getparent()
        pic = fill.getparent() if fill is not None else None
        if pic is None or blip.tag != qn("a:blip"):
            return None

        def pct(v):
            try:
                return max(0.0, min(95.0, float(str(v).rstrip("%")) / (1 if str(v).endswith("%") else 1000)))
            except ValueError:
                return 0.0
        rect = fill.find(qn("a:srcRect"))
        cut = [pct(rect.get(k) or 0) for k in "ltrb"] if rect is not None else [0.0] * 4
        if cut[0] + cut[2] > 97 or cut[1] + cut[3] > 97:
            cut = [0.0] * 4
        turn = flip = over = 0
        xf = next(iter(pic.iter(qn("a:xfrm"))), None)
        if xf is not None:
            try:
                turn = round(int(xf.get("rot") or 0) / 60000, 1) % 360
            except ValueError:
                turn = 0
            flip, over = (int((xf.get(k) or "0") in ("1", "true")) for k in ("flipH", "flipV"))
        return (*cut, turn, flip, over) if max(cut) >= 0.5 or turn or flip or over else None

    keep = bool(s.get("keep_format"))

    def chain(style, get):
        """A style's own value, else the value of the style it is based on (and so on)."""
        for _ in range(12):
            if style is None:
                return None
            try:
                v = get(style)
            except Exception:
                v = None
            if v is not None:
                return v
            style = style.base_style
        return None

    def defaults():
        face, size = "", None
        try:
            rpr = d.styles.element.find(qn("w:docDefaults")).find(qn("w:rPrDefault")).find(qn("w:rPr"))
            rf, sz = rpr.find(qn("w:rFonts")), rpr.find(qn("w:sz"))
            face = (rf.get(qn("w:ascii")) or "") if rf is not None else ""
            size = int(sz.get(qn("w:val"))) / 2 if sz is not None else None
        except Exception:
            pass
        return face, size
    base_face, base_size = "", 11.0
    if keep:
        import bf_keepfmt
        try:
            normal = d.styles["Normal"]
        except KeyError:
            normal = None
        dface, dsize = defaults()
        base_face = chain(normal, lambda st: st.font.name) or dface or ""
        base_size = chain(normal, lambda st: st.font.size.pt if st.font.size else None) or dsize or 11.0

    def kept_font(r):
        """('<font ...>', '</font>') where this run looks different from the document's normal text."""
        try:
            para = r._parent if isinstance(getattr(r, "_parent", None), Paragraph) else None
            pstyle = para.style if para is not None else None
        except Exception:
            pstyle = None
        cstyle = None
        try:
            cstyle = r.style if r.style is not None and r.style.name != "Default Paragraph Font" else None
        except Exception:
            pass
        name = r.font.name or chain(cstyle, lambda st: st.font.name) or chain(pstyle, lambda st: st.font.name) \
            or base_face
        size = (r.font.size.pt if r.font.size else None) or chain(cstyle, lambda st: st.font.size.pt
                                                                  if st.font.size else None) or \
            chain(pstyle, lambda st: st.font.size.pt if st.font.size else None) or base_size
        col = ""
        try:
            if r.font.color is not None and r.font.color.type is not None and r.font.color.rgb is not None:
                col = bf_keepfmt.colour("#" + str(r.font.color.rgb))
        except Exception:
            col = ""
        face_kept = bf_keepfmt.usable_face(name) if name and name != base_face else ""
        return bf_keepfmt.font_open(face_kept, bf_keepfmt.pct(size, base_size), col)

    def para_fmt(p, item=False):
        """{'align', 'indent'} where this paragraph is laid out differently from normal text."""
        out = {}
        try:
            al = p.alignment if p.alignment is not None else chain(p.style, lambda st: st.paragraph_format.alignment)
            al = int(al) if al is not None else None
        except Exception:
            al = None
        if al == 1:
            out["align"] = "center"
        elif al == 2:
            out["align"] = "right"
        if not item:
            try:
                li = p.paragraph_format.left_indent
                if li is None:
                    li = chain(p.style, lambda st: st.paragraph_format.left_indent)
                n = bf_keepfmt.indent_steps(li.inches) if li is not None else 0
                if n:
                    out["indent"] = n
            except Exception:
                pass
        return out

    # ---- run text (BF-018): python-docx's r.text leaves out Insert > Symbol characters, footnote / endnote
    # references and page breaks; this reads them too. Footnote numbers come out as superscripts and the notes
    # follow their paragraph; endnotes go to the end of the book; a page break starts a new paragraph.
    W_T, W_TAB, W_PTAB, W_BR, W_CR = qn("w:t"), qn("w:tab"), qn("w:ptab"), qn("w:br"), qn("w:cr")
    W_NBH, W_SYM, W_FNREF, W_ENREF = qn("w:noBreakHyphen"), qn("w:sym"), qn("w:footnoteReference"), \
        qn("w:endnoteReference")
    PAGE, SUP_ON, SUP_OFF, SUB_ON, SUB_OFF = "\ue000", "\ue001", "\ue002", "\ue003", "\ue004"
    W_RUBY = W_NS + "ruby"
    lost_symbols = Counter()
    hidden_words = [0]
    notes_src = {"fn": {}, "en": {}}
    note_fmt = {"fn": "decimal", "en": "lowerRoman"}
    for kind, rel, tag in (("fn", "footnotes", "w:footnote"), ("en", "endnotes", "w:endnote")):
        try:
            part = next(pt for rid, pt in d.part.related_parts.items()
                        if d.part.rels[rid].reltype.endswith("/" + rel))
            from docx.oxml import parse_xml
            root = parse_xml(part.blob)
            for el in root.findall(qn(tag)):
                if el.get(qn("w:type")) in (None, "normal"):
                    notes_src[kind][el.get(qn("w:id"))] = el.findall(qn("w:p"))
        except (StopIteration, Exception):
            pass
    try:
        settings_el = d.settings.element
        for kind, tag in (("fn", "w:footnotePr"), ("en", "w:endnotePr")):
            pr = settings_el.find(qn(tag))
            nf = pr.find(qn("w:numFmt")) if pr is not None else None
            if nf is not None and nf.get(qn("w:val")):
                note_fmt[kind] = nf.get(qn("w:val"))
    except Exception:
        pass
    note_seq = {"fn": 0, "en": 0}
    refs_here = []                      # the notes referenced in the paragraph (or table) being read
    endnotes_out = []

    def note_number(n, fmt):
        if fmt == "chicago":
            return "*\u2020\u2021\u00a7"[(n - 1) % 4] * ((n - 1) // 4 + 1)
        return fmt_number(n, fmt).rstrip(".") if fmt != "decimal" else str(n)

    def run_caps(r):
        try:
            if r.font.all_caps:
                return True
            if r.font.all_caps is None and r.style is not None and r.style.name != "Default Paragraph Font":
                return bool(chain(r.style, lambda st: st.font.all_caps))
        except Exception:
            pass
        return False

    def vanished(r):
        try:
            if r.font.hidden is None and r.style is not None and r.style.name != "Default Paragraph Font":
                return bool(chain(r.style, lambda st: st.font.hidden))
            return bool(r.font.hidden)
        except Exception:
            return False

    def emphasis(r, what):
        """Is this run in italics / bold as Word shows it: set on the words themselves, else by its character style ("Emphasis",
        "Strong") and its paragraph's style - set in both, they cancel out. (Only the first was read: words set in Word's own
        Emphasis style lost their italics.) What the Normal style sets is the book's normal text: not counted."""
        direct = getattr(r.font, what)
        if direct is not None:
            return bool(direct)
        try:
            cst = r.style if r.style is not None and r.style.name != "Default Paragraph Font" else None
        except Exception:
            cst = None
        pst = getattr(getattr(r, "_parent", None), "style", None)
        key = (what, getattr(cst, "style_id", None), getattr(pst, "style_id", None))
        if key not in _emph:
            _emph[key] = bool(chain(cst, lambda st: getattr(st.font, what))) != \
                (bool(chain(pst, lambda st: getattr(st.font, what))) and not _usual(what))
        return _emph[key]
    _emph = {}

    def _usual(what):
        """Do the paragraph styles set most of the text so? Then it is the document's normal look, not emphasis."""
        if ("usual", what) not in _emph:
            total = n = 0
            for x in d.element.body.iter(W_P):
                k = sum(len(t.text or "") for t in x.iter(W_T))
                st = Paragraph(x, d._body).style
                total += k
                n += k if st is not None and chain(st, lambda s_: getattr(s_.font, what)) else 0
            _emph[("usual", what)] = n > 0.5 * total
        return _emph[("usual", what)]

    def run_text(r, marks=True):
        """The run's text as Word shows it (capitals applied); note references as SUP_ON n SUP_OFF."""
        if vanished(r):                            # (Word neither shows nor prints hidden text)
            hidden_words[0] += len("".join(t.text or "" for t in r._r.iter(W_T)).split())
            return ""
        caps = run_caps(r)
        out = []
        for el in r._r:
            tag = el.tag
            if tag == W_RUBY:                      # a word with its reading over it: as in web pages (it was left out)
                base, over = ("".join(t.text or "" for x in el.findall(W_NS + k) for t in x.iter(W_T)) for k in ("rubyBase", "rt"))
                out.append(base + (f"\uff08{over}\uff09" if re.search("[\u3040-\u30ff\u3400-\u9fff]", over) else f"({over})"
                                   if over.strip() else ""))
            elif tag == W_T:
                out.append((el.text or "").upper() if caps else (el.text or ""))
            elif tag in (W_TAB, W_PTAB):
                out.append("\t")
            elif tag == W_BR:
                typ = el.get(qn("w:type"))
                out.append("\n" if typ in (None, "textWrapping") else PAGE if typ == "page" else "")
            elif tag == W_CR:
                out.append("\n")
            elif tag == W_NBH:
                out.append("-")
            elif tag == W_SYM:
                try:
                    code = int(el.get(qn("w:char")) or "0", 16)
                except ValueError:
                    code = 0
                ch = word_symbol(el.get(qn("w:font")), code)
                if not ch:
                    lost_symbols[el.get(qn("w:font")) or "?"] += 1
                out.append(ch)
            elif tag in (W_FNREF, W_ENREF):
                kind = "fn" if tag == W_FNREF else "en"
                note_seq[kind] += 1
                mark = "" if el.get(qn("w:customMarkFollows")) in ("1", "true", "on") else \
                    note_number(note_seq[kind], note_fmt[kind])
                refs_here.append((kind, el.get(qn("w:id")), mark))
                if marks and mark:
                    out.append(SUP_ON + mark + SUP_OFF)
        return "".join(out)

    def plain_text(r):
        return re.sub(SUP_ON + ".*?" + SUP_OFF, "", run_text(r)).replace(PAGE, " ").replace(SUB_ON, "").replace(SUB_OFF, "")

    def styled(r):
        raw = run_text(r)
        t = esc(raw).replace("\n", "<br/>").replace(SUP_ON, "<super>").replace(SUP_OFF, "</super>") \
            .replace(SUB_ON, "<sub>").replace(SUB_OFF, "</sub>")
        if not t:
            return ""
        if keep:
            o, c = kept_font(r)
            t = o + t + c
        try:
            va = r.font.superscript, r.font.subscript
            if va == (None, None) and r.style is not None and r.style.name != "Default Paragraph Font":
                va = (chain(r.style, lambda st: st.font.superscript), chain(r.style, lambda st: st.font.subscript))
        except Exception:
            va = (None, None)
        if va[0] and SUP_ON not in raw and raw.strip():
            t = f"<super>{t}</super>"
        elif va[1] and raw.strip():
            t = f"<sub>{t}</sub>"
        if r.font.strike or r.font.double_strike:
            t = f"<strike>{t}</strike>"
        if r.underline:
            t = f"<u>{t}</u>"
        if emphasis(r, "italic"):
            t = f"<i>{t}</i>"
        if emphasis(r, "bold"):
            t = f"<b>{t}</b>"
        return t

    def inside(el, want):
        """(3.1.0) The paragraphs, tables, rows or cells right in this part of the document, in order - also those in a content
        control (a template's fields, a cover page), custom XML or a tracked insertion, which were left out. Word's own table
        of contents is one too: only read when "Skip the contents page" is off."""
        for c in el:
            if c.tag in want:
                yield c
            elif c.tag in W_INTO:
                pr = c.find(qn("w:sdtPr"))
                part = pr.find(qn("w:docPartObj")) if pr is not None else None
                kind = part.find(qn("w:docPartGallery")) if part is not None else None
                if s.get("skip_contents") and kind is not None and kind.get(qn("w:val")) == "Table of Contents":
                    continue
                yield from inside(c, want)
    W_P, W_TBL, W_TR, W_TC = qn("w:p"), qn("w:tbl"), qn("w:tr"), qn("w:tc")

    def cell_text(tc):
        """A table cell's text: its paragraphs (and any table inside it) joined with spaces."""
        bits = []
        for c in inside(tc, (W_P, W_TBL)):
            if c.tag == qn("w:p"):
                bits.append("".join(styled(r) for r in runs_of(Paragraph(c, None))))
            else:
                for tr in inside(c, (W_TR,)):
                    bits.extend(cell_text(x) for x in inside(tr, (W_TC,)))
        return norm_ws(" ".join(b for b in bits if b))

    def body_items():
        """Paragraphs and tables in document order (d.paragraphs leaves the tables out)."""
        for c in inside(d.element.body, (W_P, W_TBL)):
            yield Paragraph(c, d._body) if c.tag == W_P else Table(c, d._body)

    counters = {}
    events, titles = [], []
    W_TXBX, MC_FALLBACK = qn("w:txbxContent"), "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"

    def note_events():
        """The footnotes referenced since the last call, as paragraphs (their number as a superscript, then
        their text with its look); endnotes are kept for the end of the book."""
        out = []
        for kind, nid, mark in list(refs_here):
            paras = notes_src[kind].get(nid) or []
            texts = []
            for np_ in paras:
                bits = [styled(r) for r in runs_of(Paragraph(np_, None))
                        if r._r.find(qn("w:footnoteRef")) is None and r._r.find(qn("w:endnoteRef")) is None]
                bit = norm_ws("".join(bits))
                if bit:
                    texts.append(bit)
            if not texts:
                continue
            lead = f"<super>{esc(mark)}</super> " if mark else ""
            note = {"note": mark or "*"} if kind == "fn" else {}
            evs = [("para", lead + texts[0], note)] + [("para", x, note) for x in texts[1:]]
            (out if kind == "fn" else endnotes_out).extend(evs)
        refs_here.clear()
        return out

    def text_boxes(p_el):
        """The paragraphs of the text boxes anchored in a paragraph (the drawing's own text, not the copy Word
        keeps for older programs); boxes inside boxes are found from their own box."""
        out = []
        for box in p_el.iter(W_TXBX):
            up = box.getparent()
            nested = fallback = False
            while up is not None and up is not p_el:
                if up.tag == W_TXBX:
                    nested = True
                if up.tag == MC_FALLBACK:
                    fallback = True
                up = up.getparent()
            if not nested and not fallback:
                out.extend(c for c in inside(box, (W_P,)))
        return out

    def pictures_in(runs):
        return any(True for r in runs for _n in r._r.iter(qn("a:blip")))

    named_heads = any((p.style.name or "").lower().startswith("heading") for p in (Paragraph(x, d._body) for x in
                      d.element.body.iter(W_P)) if p.style is not None)

    def own_heading(p):
        """The level of a heading made with a style of the author's own that is based on Word's headings, or with an outline level
        (Word's navigation pane shows them as headings) - in a document without a single "Heading" paragraph, whose chapters
        were all lost. None for ordinary text."""
        def outline(ppr):
            x = ppr.find(qn("w:outlineLvl")) if ppr is not None else None
            return int(x.get(qn("w:val"))) if x is not None else None
        try:
            lv = outline(p._p.pPr)
            st = p.style
            for _ in range(12):
                if lv is not None or st is None:
                    break
                name = (st.name or "").lower()
                if name == "toc heading":
                    return None
                lv = outline(st.element.pPr)
                m = re.fullmatch(r"heading (\d)", name)
                if lv is None and m:
                    lv = int(m.group(1)) - 1
                st = st.base_style
        except Exception:
            return None
        if lv is None or not 0 <= lv <= 8 or len(p.text) > 120:
            return None
        return lv + 1
    if not named_heads:                         # (a third or deeper level with no first or second one: notes in a list, not chapters)
        deep = {own_heading(Paragraph(x, d._body)) for x in d.element.body.iter(W_P)} - {None}
        if deep and min(deep) > 2:
            named_heads = True

    def do_paragraph(p):
        runs = runs_of(p)
        sty = (p.style.name or "").lower() if p.style is not None else ""
        own = own_heading(p) if not named_heads else None
        if sty.startswith("heading") or sty == "title" or own:
            lvl = own or (1 if sty == "title" else int(re.sub(r"\D", "", sty) or 1))
            text = "".join(plain_text(r) for r in runs).strip()
            above = re.match(r"([^\n]{1,40})\n+(?=\s*\S)", text)              # "Chapter 1", a new line, "The Road"
            above = above.group(1).strip() if above and LABEL_RE.match(above.group(1)) else None
            text = norm_ws((text[text.index("\n"):] if above else text).replace("\n", " "))
            # its automatic number ("Chapter 1", "2.1"): Word shows it, but it isn't in the text. A chapter with nothing else in its
            # heading was lost
            num = num_of(p) if sty != "title" else None
            fmt = num_format(*num) if num else None
            if fmt not in (None, "bullet", "none") and (text or not pictures_in(runs)):
                mark = next_mark(*num, fmt, heading=True)
                bare = re.sub(r"[.:)\s\u2013\u2014-]+$", "", mark)
                if LABEL_RE.match(bare) and re.match(r"[^\W\d_]{2}", bare):        # "Chapter 1": the chapter's number line
                    events.append(("head", lvl, bare))
                else:
                    text = f"{mark} {text}".strip()
            if above:
                events.append(("head", lvl, above))
            if text:
                events.append(("head", lvl, text))
                if sty == "title":
                    titles.append(events[-1])
            for r in runs:
                events.extend(("image", n) for n in run_pictures(r))
            return
        parts, pics = [], []          # pics: (where in parts the picture sits, picture name)
        for r in runs:
            pics.extend((len(parts), n) for n in run_pictures(r))
            t = styled(r)
            if t:
                parts.append(t)
        m = norm_ws("".join(parts))
        ppr = p._p.pPr
        numpr = ppr.numPr if ppr is not None else None
        num = num_of(p)
        off = numpr is not None and numpr.numId is not None and numpr.numId.val == 0      # (its number was taken off)
        # ("List Paragraph" and "List Continue" have no mark in Word: after a list's point it is the point's next paragraph, else
        # ordinary text - every such paragraph got a bullet)
        more = num is None and "list" in sty and not re.match(r"list (bullet|number)", sty) and bool(events) and events[-1][0] == "item"
        is_item = num is not None or more or bool(re.match(r"list (bullet|number)", sty)) and not off
        if pics and not is_item:
            # Pictures in an ordinary paragraph: the text before each picture, the picture, the rest.
            cut = 0
            for pos, name in pics:
                seg = norm_ws("".join(parts[cut:pos]).replace(PAGE, " "))
                if seg:
                    events.append(("para", seg))
                events.append(("image", name))
                cut = pos
            seg = norm_ws("".join(parts[cut:]).replace(PAGE, " "))
            if seg:
                events.append(("para", seg))
            return
        if not m.replace(PAGE, "").strip():
            events.extend(("image", name) for _pos, name in pics)
            return
        if is_item:
            m = norm_ws(m.replace(PAGE, " "))
            num_id, ilvl = num or (sty, events[-1][3] if more else 0)
            fmt = num_format(num_id, ilvl) if num else "decimal" if "number" in sty else "bullet"
            if more or fmt == "none":
                bullet = ""
            elif fmt in (None, "bullet"):
                bullet = BULLETS[ilvl % 3]
            elif num:
                bullet = next_mark(num_id, ilvl, fmt)
            else:
                counters[(num_id, 0)] = counters.get((num_id, 0), 0) + 1
                bullet = fmt_number(counters[(num_id, 0)], fmt)
            pf = para_fmt(p, item=True) if keep else {}
            events.append(("item", m, bullet, int(ilvl), pf) if pf else ("item", m, bullet, int(ilvl)))
            events.extend(("image", name) for _pos, name in pics)
        else:
            pf = para_fmt(p) if keep else {}
            for seg in m.split(PAGE):              # a page break inside the paragraph: a new paragraph after it
                seg = norm_ws(seg)
                if seg:
                    events.append(("para", seg, pf) if pf else ("para", seg))

    boxes = 0
    for p in body_items():
        if isinstance(p, Table):
            # Like tables in web pages and EPUBs: each row becomes a line, cells separated by a wide space.
            for tr in inside(p._tbl, (W_TR,)):    # (rows of a table inside a cell go with that cell)
                cells = [x for x in (norm_ws(cell_text(tc).replace(PAGE, " ")) for tc in inside(tr, (W_TC,))) if x]
                if cells:
                    events.append(("para", "\u2003".join(cells)))
            if s.get("include_images"):
                for r in p._tbl.iter(W_R):
                    events.extend(("image", n) for n in run_pictures(Run(r, None)))
            events.extend(note_events())
            continue
        do_paragraph(p)
        events.extend(note_events())
        for bp in text_boxes(p._p):             # text in text boxes: after the paragraph they're anchored to
            boxes += 1
            do_paragraph(Paragraph(bp, d._body))
            events.extend(note_events())
    events.extend(endnotes_out)
    if lost_symbols:
        log("WARNING: " + ", ".join(f"{n} symbol(s) of the {f} font" for f, n in lost_symbols.most_common()) +
            " have no Unicode letter BookForge knows and were left out - check the text where Word showed them.")
    if hidden_words[0]:
        log(f"Word: about {hidden_words[0]} word(s) of hidden text were left out (Word doesn't print them either).")
    n_fn, n_en = note_seq["fn"], note_seq["en"]
    if n_fn or n_en:
        log(f"Word: {n_fn} footnote(s) follow the paragraph with their number" +
            (f"; {n_en} endnote(s) are at the end of the book" if n_en else "") + ".")
    cp = d.core_properties
    title = cp.title or ""
    if len(titles) == 1 and sum(1 for e in events if e[0] == "head") >= 3:
        # one line in Word's "Title" style is the book's title, not a chapter in the size of "Heading 1"
        title = title or titles[0][2]
        events = [("head", FRONT_LEVEL, e[2]) if e is titles[0] else e for e in events]
    return events_to_book(events, s, {"title": title, "author": cp.author or ""}, pictures, log)


# --------------------------------------------------------------------------
# Plain text / Markdown
# --------------------------------------------------------------------------
KEYWORD_RE = re.compile(r"^\s*(chapter|chap\.|part|book|vol(?:ume\s|\.\s?)(?=\s*(?:the\s+)?(?:[ivxlcdm]+|\d+|" + NUM_WORDS +
                        r")\b)|section|prologue|epilogue|preface|"
                        r"introduction|foreword|afterword|interlude|canto|stave|act)\b", re.I)
NUM_RE = re.compile(r"^\s*([IVXLCDM]+|\d+)\.?\s*$")
LETTER_RE = re.compile(r"^\s*letter\s+([ivxlcdm]+|\d+|" + NUM_WORDS + r")\.?\s*$", re.I)
HEAD_START_RE = re.compile(r"^\s*(chapter|chap\.|part|book|volume|vol\.|section|canto|act|scene|letter)\s+([ivxlcdm]+|\d+|" + NUM_WORDS +
                           r")\b", re.I)
DRESSED_NUM_RE = re.compile(r"^\s*[\[({\u2014\u2013-]+\s*([IVXLCDM]+|\d+)\.?\s*[\])}\u2014\u2013-]+\s*$")
SCENE_RE = re.compile(r"^\s*((\*\s*){3,}|#|~{3,}|-{3,}|_{3,}|(\u2022\s*){3,})\s*$")


MD_LIST_RE = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(\S.*)$")
TXT_LIST_RE = re.compile(r"^(\s*)([\u2022\u25e6\u25aa\u2023\u00b7])\s+(\S.*)$")


MD_TAGS = {"b": "b", "strong": "b", "i": "i", "em": "i", "u": "u", "s": "strike", "del": "strike",
           "strike": "strike", "sup": "super", "sub": "sub"}


def _md_inline(t):
    """Markdown inline markup (on text already escaped) -> BookForge markup (BF-018): code spans and backslash
    escapes stay as written, links keep their words, pictures inside a sentence their description, the simple
    HTML tags BookForge has (<br>, <sup>, <sub>, <b>, <i>, <em>, <strong>, <u>, <s>, <del>) work, entities
    (&eacute;) become letters; then strike, bold, italics (also ***both***)."""
    held = []

    def hold(s):
        held.append(s)
        return f"\ue010{len(held) - 1}\ue011"
    t = re.sub(r"(`+)(?!`)(.+?)(?<!`)\1(?!`)", lambda m: hold(m.group(2).strip()), t)
    t = re.sub(r"\\([\\`*_{}\[\]()#+\-.!|~])", lambda m: hold(m.group(1)), t)
    t = re.sub(r"\\(&(?:lt|gt|amp);)", lambda m: hold(m.group(1)), t)
    url = r"\((?:[^()\s]|\([^()\s]*\))*(?:\s+\"[^\"]*\")?\)"         # (an address may have brackets: .../Wool_(book))
    t = re.sub(r"!\[([^\]]*)\]" + url, r"\1", t)
    t = re.sub(r"\[([^\]]*)\]" + url, r"\1", t)
    t = re.sub(r"&lt;((?:https?|ftp)://[^\s&]+|mailto:[^\s&]+)&gt;", r"\1", t)
    t = re.sub(r"&lt;br\s*/?&gt;", "<br/>", t, flags=re.I)
    for tag, out in MD_TAGS.items():
        t = re.sub(rf"&lt;{tag}&gt;(.+?)&lt;/{tag}&gt;", rf"<{out}>\1</{out}>", t, flags=re.I)
    t = re.sub(r"&amp;(#\d{1,7}|#x[0-9a-fA-F]{1,6}|[A-Za-z][A-Za-z0-9]{1,31});",
               lambda m: html.escape(html.unescape("&" + m.group(1) + ";"), quote=False), t)
    t = re.sub(r"~~(.+?)~~", r"<strike>\1</strike>", t)
    t = re.sub(r"\*\*\*(?!\s)(.+?)(?<!\s)\*\*\*", r"<b><i>\1</i></b>", t)
    t = re.sub(r"(?<![\w_])___(?!\s)(.+?)(?<!\s)___(?![\w_])", r"<b><i>\1</i></b>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"__(.+?)__", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)
    t = re.sub(r"(?<![\w_])_(?!\s)(.+?)(?<!\s)_(?![\w_])", r"<i>\1</i>", t)
    for _ in range(3):
        t = re.sub("\ue010(\\d+)\ue011", lambda m: held[int(m.group(1))], t)
    return t


MD_FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
MD_QUOTE_RE = re.compile(r"^\s{0,3}>\s?(.*)$")
MD_TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?\s*$|^\s*\|\s*:?-{2,}:?\s*\|\s*$")
MD_IMAGE_LINE_RE = re.compile(r"^\s*!\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)\s*$")


# Web page tags in a Markdown file that only place or style the text (a browser never shows them), and its comments
_MD_WRAP = re.compile(r"</?(?:div|p|center|span|font|a|section|article|figure|figcaption|details|summary|big|small|mark|kbd|abbr)"
                      r"(?:\s+[\w:-]+(?:\s*=\s*(?:\"[^\"<>]*\"|'[^'<>]*'|[^\s\"'<>]+))?)*\s*/?>", re.I)
_MD_IMG = re.compile(r"^\s*(?:<p[^<>]*>|<center>|<div[^<>]*>)?\s*<img\s([^<>]*)>\s*(?:</p>|</center>|</div>)?\s*$", re.I)


_MD_BLOCK = re.compile(r"^\s{0,3}<(table|ul|ol|dl|blockquote|h[1-6]|hr|pre)\b[^<>]*>", re.I)


def _md_blocks(lines):
    """HTML headings, lists, tables, quotations and lines written into Markdown -> the Markdown for them (their tags were printed)."""
    if not any(_MD_BLOCK.match(l) for l in lines):
        return lines
    out, i, fence = [], 0, None
    while i < len(lines):
        l, fm = lines[i], MD_FENCE_RE.match(lines[i])
        if fm and fence in (None, fm.group(1)[0]):
            fence = fm.group(1)[0] if fence is None else None
        m = _MD_BLOCK.match(l) if fence is None and not fm else None
        name, j = m.group(1).lower() if m else "", i
        if name and name != "hr":               # (as far as its end tag)
            depth = 0
            for j in range(i, min(i + 5000, len(lines))):
                depth += len(re.findall(rf"<{name}\b", lines[j], re.I)) - len(re.findall(rf"</{name}\s*>", lines[j], re.I))
                if depth <= 0:
                    break
            else:
                name = ""
        if not name:
            out.append(l)
            i += 1
            continue
        events, page = [], _page("<body>" + "\n".join(lines[i:j + 1]) + "</body>")
        walk(page.body, events, False)

        def words(t):
            t = re.sub(r"</?(?:super|sub|strike|b|i|u)>|<br\s*/?>|<[^<>]*>", lambda m: m.group(0).replace("super", "sup") if re.match(
                r"</?(?:super|sub|strike|b|i|u|br)\b", m.group(0)) else "", t)
            return "".join(x if x.startswith("<") else re.sub(r"([\\`*_\[\]#~|])", r"\\\1", html.unescape(x)) for x in re.split(r"(<[^<>]*>)", t))
        out.append("")
        for e in events:
            if e[0] == "head":
                out += ["#" * max(1, min(6, e[1])) + " " + " ".join(html.unescape(e[2]).split()), ""]
            elif e[0] == "item":
                out.append("  " * e[3] + ("- " if not re.match(r"\d+[.)]", e[2] or "") else e[2] + " ") + words(e[1]))
            elif e[0] == "quote":
                out += ["> " + words(e[1]), ""]
            elif e[0] == "scene":
                out += ["---", ""]
            elif e[0] == "verse":
                out += ["```"] + [html.unescape(re.sub(r"<[^<>]*>", "", x)) for x in e[1]] + ["```", ""]
            elif e[0] in ("para", "subtitle"):
                out += [words(e[1]), ""]
        out.append("")
        i = j + 1
    return out


def _md_html(lines, code):
    """Markdown lines without their comments and page-layout tags (they were printed in the book); code blocks stay."""
    out, inside = [], False
    lines = list(lines)
    for i, l in enumerate(lines[:-1]):          # (a tag that goes on in the next line: "<img" / "src=...")
        m = None if i in code or "`" in l else re.search(r"<(?:img|a|div|span|p|table|td|tr|br|hr)(?:\s[^<>]*)?$", l, re.I)
        end = m and next((j for j in range(i + 1, min(i + 6, len(lines))) if j not in code and ">" in lines[j]), None)
        if end and not any(not lines[j].strip() or "<" in lines[j].partition(">")[0] for j in range(i + 1, end + 1)):
            whole, _gt, rest = " ".join(x.strip() for x in lines[i + 1:end + 1]).partition(">")
            tag, first = l[m.start():].rstrip() + " " + whole + ">", l[:m.start()]
            lines[i:end + 1] = ([first] if first.strip() else [tag]) + [""] * (end - i - 1) + [(tag if first.strip() else "") + rest]
    for i, l in enumerate(lines):
        if i in code:
            out.append(l)
            continue
        had = bool(l.strip())
        if inside:
            a, z, l = l.partition("-->")
            if not z:
                out.append("")
                continue
            inside = False
        ticks = "`" in l
        l = l if ticks else re.sub(r"<!--.*?-->", "", l)
        if not ticks and "<!--" in l:
            l, inside = l[:l.index("<!--")], True
        im = _MD_IMG.match(l)
        if im:
            at = {k.lower(): a or b for k, a, b in re.findall(r"([\w-]+)\s*=\s*(?:\"([^\"]*)\"|'([^']*)')", im.group(1))}
            if at.get("src"):
                l = f"![{at.get('alt', '').replace(']', '')}]({at['src'].replace(' ', '%20')})"
        elif not ticks and "<" in l:
            l = re.sub(r"<img\s([^<>]*)>", lambda m: "".join(a or b for a, b in re.findall(r"\balt\s*=\s*(?:\"([^\"]*)\"|'([^']*)')", m.group(1))[:1]),
                       _MD_WRAP.sub("", l), flags=re.I)
            l = re.sub(r"<q>(.*?)</q>", "\u201c\\1\u201d", re.sub(r"<rp>.*?</rp>|<rt>.*?</rt>|</?(?:cite|dfn|var|samp|ruby|rb|time|address|header|footer|main|"
                       r"nav|label|picture|source)(?:\s[^<>]*)?/?>", "", l, flags=re.I), flags=re.I)
        out.append(l if l.strip() or not had else "")
    return out


def _md_setext(lines):
    """Setext headings ("Title" over a line of === or ---) -> "# Title" / "## Title". A --- line under a
    sentence (or under a paragraph of several lines) stays a section break, as before."""
    out = list(lines)
    for i in range(1, len(out)):
        cur, prev = out[i], out[i - 1].strip()
        if not prev or prev.startswith(("#", ">", "|", "```", "~~~")) or MD_LIST_RE.match(out[i - 1]):
            continue
        single = i < 2 or not out[i - 2].strip()
        if re.fullmatch(r"\s{0,3}={3,}\s*", cur) and single:
            out[i - 1], out[i] = "# " + prev, ""
        elif re.fullmatch(r"\s{0,3}-{3,}\s*", cur) and single and len(prev) < 80 and \
                not prev.endswith((".", ",", ";", ":", "!", "?", '"', "\u201d", "'", "\u2019")):
            out[i - 1], out[i] = "## " + prev, ""
    return out


# A whole AO3 work page copied from the browser and pasted as plain text (BF-007): the site's own lines around the
# work. Only recognised when several of the site's fixed lines are there, and only cut at the site's own blocks.
AO3_PAGE_SIGNS = (r"Post Comment", r"[\d,]+ characters left", r"Footer", r"Kudos ♥|Kudos from .+", r"About the Archive",
                  r"otwarchive v.*", r"Archive of Our Own( beta)?", r"Entire Work|Chapter Index", r"Work Search.*",
                  r"Skip to content|Main Content")
AO3_TAIL_CONTROLS = re.compile(r"^(↑ Top|Top|Bookmark|Kudos ♥|Kudos|Comments( \(\d[\d,]*\))?|Post Comment|"
                               r"Hide Comments.*|Share|Kudos from .*|.* left kudos on this work!)$")
AO3_HEAD_END = re.compile(r"^(Entire Work|Chapter Index|Next Chapter →|← Previous Chapter|HTML|Share|"
                          r"Download|Mark for Later|Bookmark|Comments)$")
AO3_STRUCT = re.compile(r"^(Summary:|Notes:|Chapter Text|Work Text:|Chapter Summary|Chapter Notes|End Notes|"
                        r"Chapter End Notes|Notes|Summary)$", re.I)
AO3_SITE_STATS = re.compile(r"^(comments|kudos|bookmarks|hits)\s*:", re.I)


def ao3_page_text(text):
    """Pasted text of a whole AO3 work page -> (the work's text, {"title", "author"}), or (text, None) when it isn't
    one. Leaves out what comes before the work's tag list (the site's menus) and from the site's "Actions" block on
    (kudos, comments, the comment box, the footer); puts AO3's own labels (Summary:, Notes:, Chapter Text) on lines
    of their own so chapters, summaries and notes are found as in AO3's downloads. The story is not searched or
    changed."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    norm = [l.strip() for l in lines]
    found = sum(1 for p in AO3_PAGE_SIGNS if any(re.fullmatch(p, l) for l in norm))
    if found < 3:
        return text, None
    end = len(lines)
    for i, l in enumerate(norm):
        if l == "Actions" and sum(1 for x in norm[i + 1:i + 14] if AO3_TAIL_CONTROLS.match(x)) >= 2:
            end = i
            break
    else:
        for i, l in enumerate(norm):
            if re.fullmatch(r"Post Comment|Footer", l) and i > len(norm) // 2:
                end = i
                break
    start = next((i for i, l in enumerate(norm[:end][:200]) if META_RE.match(l)), None)
    if start is None:
        heads = [i for i, l in enumerate(norm[:end][:120]) if AO3_HEAD_END.match(l)]
        start = heads[-1] + 1 if heads else 0
    body = lines[start:end]
    info = {"title": "", "author": ""}
    out, i, meta_done = [], 0, False
    while i < len(body):
        l = body[i].strip()
        if not meta_done and META_RE.match(l):
            if l.endswith(":"):                  # "Rating:" with its value on the next line
                j = i + 1
                while j < len(body) and not body[j].strip():
                    j += 1
                nxt = body[j].strip() if j < len(body) else ""
                if not nxt or META_RE.match(nxt):
                    i += 1                       # a label alone ("Stats:" before its own lines)
                    continue
                line, i = l + " " + nxt, j + 1
            else:
                line, i = l, i + 1
            if not AO3_SITE_STATS.match(line):  # (the site's counters: not in AO3's own downloads either)
                out += [line, ""]
            continue
        if not meta_done and out and l:
            meta_done = True                    # the work's title and author follow its tag list
            rest = [x.strip() for x in body[i:i + 3]]
            if rest and rest[0] and not AO3_STRUCT.match(rest[0]):
                info["title"] = rest[0]
                if len(rest) > 1 and rest[1] and not AO3_STRUCT.match(rest[1]) and len(rest[1]) < 120:
                    info["author"] = rest[1]
                    out += ["", rest[0], "", "by " + rest[1], ""]
                    i += 2
                    continue
                out += ["", rest[0], ""]
                i += 1
                continue
        meta_done = meta_done or (bool(out) and bool(l))
        if AO3_STRUCT.match(l):
            out += ["", l, ""]
        else:
            out.append(body[i])
        i += 1
    return "\n".join(out), info


# A line of its own that is a sentence, not a heading: "Chapter two was short, she said." - the keyword and a
# number, then a word in small letters, and the line ends like a sentence (2.0, at Robert's request).
SENTENCE_LINE_RE = re.compile(r"^\s*(?i:chapter|part|book|section)\s+(?i:\d+|[ivxlcdm]+|" + NUM_WORDS +
                              r")\s+[a-z](?:[^\n]*[.!?,;\u2026][\"'\u201d\u2019)]*\s*|[^\n]*,\s+[a-z][^\n]*)$")
_KEYWORD_WORD = re.compile(r"^\s*(?:chapter|chap\.|part|book|section|prologue|epilogue|preface|introduction|foreword|afterword|"
                           r"interlude|canto|stave|act)\b\s*", re.I)
_SENTENCE_END = re.compile(r"[.!?,;:\u2026][\"'\u201d\u2019)]*\s*$")


def keyword_sentence(line):
    """A short paragraph of the story that only starts with such a word: "Part of me wanted to run.", "Act natural, he said.",
    "Book it!" (each became a part or a chapter of its own). A number, a title with a capital letter, or a mark after the word
    is a heading, as before."""
    m = _KEYWORD_WORD.match(line)
    if not m:
        return False
    if SENTENCE_LINE_RE.match(line):
        return True
    rest = line[m.end():].strip()
    if not rest or not rest[0].islower() or not _SENTENCE_END.search(rest):
        return False
    return not re.match(rf"(?:the\s+)?(?:{NUM_WORDS}|[ivxlcdm]+|\d+)\b(?!\s+[a-z])|(?:to|by|for|from)\s", rest)


CHAPTER_LINE_RE = re.compile(r"^\s*(chapter|part)\s+([ivxlcdm]+|\d+|" + NUM_WORDS + r")\s*([:.\-\u2013\u2014](\s*\S.*)?)?$",
                             re.I)


def gutenberg_info(text):
    """(title, author) as a Project Gutenberg file says them at its start ("Title: ...", "Author: ..."), or ("", "")."""
    top = text[:15000]
    if not re.search(r"Project\s+Gutenberg", top[:5000], re.I):
        return "", ""

    old = re.match(r"\W*(?:the\s+)?Project\s+Gutenberg(?:'s)?\s+(?:Etext|E-?book)\s+(?:of\s+)?(\S[^\n]{1,120}?),?\s+by\s+"
                   r"([^\n]{2,80}?)\s*(?:#\d+[^\n]*)?$", top.lstrip("\ufeff \n\r\t"), re.I | re.M)     # (the files of the 1990s)

    def line(what):
        m = re.search(rf"^[ \t]*{what}:[ \t]*(\S.*?)[ \t]*$", top, re.M)
        return " ".join(m.group(1).split()) if m and len(m.group(1)) < 200 else ""
    title, author = line("Title"), line("Author")
    return (title, author) if title or not old else (old.group(1).strip(), author or old.group(2).strip().rstrip("."))


def _listed_heads(lines, standalone):
    """(chapters, list): the chapters of a plain text that has a list of them at its start ("Contents") - the lines that say the
    same as the list's entries, further on - and the lines the list itself takes. A book without "Chapter 1" lines was one single
    chapter; and an entry that takes two lines made the list the book's first chapters."""
    keys = [re.sub(r"[\W_]+", "", l).lower() for l in lines]
    at = next((i for i, l in enumerate(lines[:1500]) if CONTENTS_RE.match(l.strip()) and l.strip()), None)
    if at is None:                              # (a list without that word: "I. ...", "II. ...", "III. ..." line under line)
        nums = [(i, _number_of(m.group(1))) for i, m in ((i, re.match(r"\s*([ivxlc]+|\d+)\.\s+\S", l, re.I))
                                                         for i, l in enumerate(lines[:400])) if m]
        for x, (i, v) in enumerate(nums):
            row = [w for (j, w), n in zip(nums[x:], range(1, 6)) if w == n and j - i <= 2 * n]
            if v == 1 and len(row) == 5:
                at = i - 1
                break
    if at is None or at < 0:
        return [], []

    def entry(k):                               # what an entry says, with the number at its end (a page's, or its own) and without
        t = re.sub(r"[\s.\u00b7\u2026_-]*\d+$", "", lines[k].strip())
        bare = re.sub(r"^\s*([ivxlc]+|\d+)[.:)]\s+", "", t, flags=re.I)      # (and without the chapter's number before it)
        out = {re.sub(r"[\W_]+", "", x).lower() for x in ((t, bare) if len(bare) > 4 else (t,))}
        j = next((j for j in range(k + 1, min(k + (4 if LABEL_RE.match(lines[k]) else 2), len(lines))) if lines[j].strip()), None)
        if j:                                   # (and with the line under it, for one that takes two)
            more = re.sub(r"[\W_]+", "", re.sub(r"[\s.\u00b7\u2026_-]*\d+$", "", lines[j].strip())).lower()
            out |= {x + more for x in out if x and more}
        return (out | {keys[k]}) - {""}
    end, gap, i = at + 1, 0, at + 1             # (the list as far as it goes on in one piece)
    while i < len(lines) and i - at < 4000 and (gap < 3 or end == at + 1):
        t = lines[i].strip()
        gap = 0 if t else gap + 1
        if len(t) > 90 and t != t.upper():
            break
        if len(t) > 50 and i > at + 4 and i + 3 < len(lines) and all(len(l.strip()) > 50 and not re.search(r"\d$", l) for l in lines[i:i + 4]) and \
                sum(1 for l in lines[i:i + 4] if HEAD_START_RE.match(l)) < 2 and sum(1 for l in lines[i + 1:i + 4] if l.strip()[0].islower()) >= 2:
            break                               # (the text begins, one empty line after the list)
        if t:
            end = i + 1
        i += 1
    names = [(k, e) for k, e in ((k, entry(k)) for k in range(at + 1, end)) if e]
    if not names:
        return [], []
    # (the list ends where the text begins, which can start with its first entry)
    least = at + len({min(e) for _k, e in names}) // 2
    where = {}
    for k in range(at + 1, len(lines)):
        if keys[k] and standalone(k):
            where.setdefault(keys[k], []).append(k)
            m = re.match(r"\s*[^\W\d_]{4,12}\s+(?=[ivxlc\d]+[.:])", lines[k], re.I)
            if m:                               # ("I. A Scandal" in the list, "ADVENTURE I. A SCANDAL" in the text)
                where.setdefault(re.sub(r"[\W_]+", "", lines[k][m.end():]).lower(), []).append(k)
    first = next((min(ks) for ks in ([k for e in name for k in where.get(e, ()) if k > max(least, row)] for row, name in names[:3]) if ks),
                 None)
    if first is None or first - at > 5000:
        return [], []
    # (after a wide gap the list can go on - volume two - as far as there is no text)
    prose = next((k for k in range(end, first) if all(len(l.strip()) > 50 for l in lines[k:k + 4]) and
                  sum(1 for l in lines[k:k + 4] if HEAD_START_RE.match(l)) < 2), first)

    def before(k):                              # is the line above a number line ("Chapter 4"), whose title this one is?
        k = next((j for j in range(k - 1, max(k - 7, 0), -1) if lines[j].strip()), None)
        return k is not None and bool(LABEL_RE.match(lines[k]))
    for a in ([first, end] if first < end else [first]):
        rows = [k for k in range(at + 1, min(a, max(end, prose))) if entry(k)]
        labels = sum(1 for k in rows if LABEL_RE.match(lines[k]))
        titled = labels >= 3 and labels >= 0.2 * len(rows)
        # the entries found, in their order (the longest row of them)
        pairs = [(r, k) for r, row in enumerate(rows)
                 for k in sorted({x for e in entry(row) for x in where.get(e, ()) if x >= a}, reverse=True)[-400:]]
        tails, ends, back = [], [], []
        for r, k in pairs:
            n = bisect.bisect_left(ends, k)
            back.append(tails[n - 1] if n else None)
            tails[n:n + 1], ends[n:n + 1] = [len(back) - 1], [k]
        hit, t = {}, tails[-1] if tails else None
        while t is not None:
            hit[pairs[t][0]] = pairs[t][1]
            t = back[t]
        if 0 < sum(1 for r in hit if rows[r] >= end) < 3:            # (only the book's title, say)
            hit = {r: k for r, k in hit.items() if rows[r] < end}
        titled = titled and any(LABEL_RE.match(lines[rows[r]]) for r in hit)
        since, asked = 9, 0                     # (a title under its number isn't asked for: the text can cut it otherwise)
        for r, row in enumerate(rows):
            since = 0 if LABEL_RE.match(lines[row]) else since + 1
            two = r - 1 in hit and row - rows[r - 1] <= 3 and len(keys[hit[r - 1]]) > len(keys[rows[r - 1]]) and keys[hit[r - 1]] != keys[rows[r - 1]]       # (its second line)
            asked += r in hit or row < end and not two and not (titled and 0 < since <= 3)
        under = {r for r, row in enumerate(rows) if titled and before(row)}       # (in the list, the title under a number)
        out = sorted(k for r, k in hit.items() if LABEL_RE.match(lines[k]) or
                     not (titled and before(k) or r in under and labels >= 0.4 * len(rows)))
        if len(hit) < 3 or len(hit) < 0.6 * asked or not out:
            continue
        stop, known = min(end, a), {rows[r] for r in hit}
        for k in range(stop, a):                # (the list goes on after a bigger gap: no text between)
            if k in known:
                stop = k + 1
                while stop < a and lines[stop].strip():
                    stop += 1
        lead = re.compile(r"\s*(?:chapter\s+)?([ivxlc]+|\d+)[.:)]\s+\S", re.I)
        for x, y in list(zip(out, out[1:])):    # ("10. The Guardian of the Gates" in the list, "... of the Gate" in the text)
            m1, m2 = lead.match(lines[x]), lead.match(lines[y])
            v = _number_of(m1.group(1)) + 1 if m1 and m2 else 0
            for k in range(x + 1, y) if v and _number_of(m2.group(1)) > v else ():
                m = lead.match(lines[k])
                if m and _number_of(m.group(1)) == v and len(lines[k].strip()) < 80 and standalone(k):
                    out.append(k)
                    v += 1
        out.sort()
        if before(out[0]) and not LABEL_RE.match(lines[out[0]]):      # (the number line over the first chapter's title is the text's)
            stop = min(stop, next(j for j in range(out[0] - 1, 0, -1) if lines[j].strip()))
        return out, list(range(at, stop))
    return [], []


def _heads_apart(lines, standalone, but=()):
    """The titles of a plain text whose chapters begin with a short line after a wider gap ("The Storm", with two or more empty lines
    over it, in a text that has one between its paragraphs), or nothing."""
    rows = [i for i, l in enumerate(lines) if l.strip()]
    wide = [b for a, b in zip([-3] + rows, rows) if b - a >= 3]
    near = sum(1 for a, b in zip(rows, rows[1:]) if b - a <= 2)
    heads = [i for i in wide if standalone(i) and i not in but and 2 < len(lines[i].strip()) <= 60 and
             re.match(r"[\"'\u201c\u2018\u00ab(\u00bf\u00a1]*[^\W_a-z]", lines[i].strip()) and not re.search(r"[.,;:\u2014-]$", lines[i].strip()) and
             not SCENE_RE.match(lines[i]) and not SYMBOLS_ONLY.match(lines[i].strip()) and not BYLINE_RE.match(lines[i])]
    size = {}

    def sizes(heads):
        for i, j in zip(heads, heads[1:] + [len(lines)]):
            size[i] = sum(len(l.strip()) for l in lines[i + 1:j])
    # "1 The Winter", "2. The House": numbers that go on, with a chapter's text after each
    numbered, v = [], 1
    for i in rows:
        m = re.match(r"\s*([ivxlcdm]+|[IVXLCDM]+|\d+)[.:)]?\s+(?=[\"'\u201c\u2018]?[^\W_a-z\d])", lines[i])
        if m and _number_of(m.group(1)) == v and standalone(i) and len(lines[i].strip()) <= 80 and i not in but and \
                not re.search(r"[.,;:]$", lines[i].strip()):
            numbered.append(i)
            v += 1
    if len(numbered) >= 2:
        sizes(numbered)
        if sum(1 for i in numbered if size[i] >= 300) >= 0.8 * len(numbered):
            return numbered
    # of two such lines one right after the other, the one that ends like a sentence is the first line of the text
    row = {b: a for a, b in zip(rows, rows[1:])}
    heads = [i for i in heads if not (row.get(i) in heads and re.search(r"[.!?\"\u201d\u2019']$", lines[i].strip()))]
    sizes(heads)
    good = [i for i in heads if size[i] >= 300]
    after = {b for a, b in zip(rows, rows[1:]) if a in good}           # (the first paragraph, after a gap like the one over the title)
    others = [i for i in wide if i not in good and i not in after]
    if len(good) < 3 or len(others) > 0.6 * len(good) or near < 2 * len(good):
        return []
    return [i for i in heads if i in good or i > good[0] and size[i] and not re.search(r"[.!?\"\u201d\u2019']$", lines[i].strip())]


def _head_lists(lines, heads):
    """The lines of every list of chapters among a plain text's chapter lines: five or more of them with nothing but their titles
    between, most of which come again further on."""
    key = {i: re.sub(r"[\W_]+", "", lines[i]).lower() for i in heads}
    out, run = [], []

    def entry(l):                               # "  IV. Works Corresponding to Words"
        return bool(re.match(r"\s*([ivxlc]+|\d+)[.)]\s+\S.{0,80}$", l, re.I))

    def titles(a, b):                           # is there nothing but titles between two chapter lines?
        rows = [l.strip() for l in lines[a + 1:b] if l.strip()]
        return len(rows) <= 4 and sum(map(len, rows)) <= 300 or \
            len(rows) <= 80 and max(map(len, rows)) <= 90 and sum(map(entry, rows)) >= 0.6 * len(rows)

    def done():
        after, limit = [i for i in heads if i > run[-1]], len(lines)
        later = {key[i] for i in after}
        while run and key[run[-1]] not in later:                      # (what comes after the list is the book's)
            limit = run.pop()
        if len(run) >= 5:
            if sum(key[i] in later for i in run) >= 0.7 * len(run):
                end = run[-1] + 1
                while end < limit and end - run[-1] <= 4 and lines[end].strip():
                    end += 1
                nxt = next((k for k in range(end, limit) if lines[k].strip()), limit)
                while nxt < limit and (entry(lines[nxt]) or end - run[-1] > 1 and lines[nxt - 1].strip() and lines[nxt].strip()):
                    end = nxt = nxt + 1         # (and the last one's own entries)
                out.append(range(run[0], end))
    for i in heads:
        if run:
            if not titles(run[-1], i) or key[i] in [key[j] for j in run]:           # (the text can start right after it)
                done()
                run = []
        run.append(i)
    if run:
        done()
    return out


def _open_heads(lines, s):
    """The lines of a plain text with its chapter lines on lines of their own: "Chapter 3" with its title or its text right under
    it (a book written that way was one single chapter), and headings that take two or three lines ("CHAPTER VI -- CONCERNING NEW
    PRINCIPALITIES WHICH ARE / ACQUIRED BY ONE'S OWN ARMS")."""
    def number_line(l):                         # "Chapter 3", "PART TWO.": not a number alone
        return len(l) < 60 and not NUM_RE.match(l) and is_label(l.strip(), s) and not AO3_LABEL_RE.match(l)

    def blank(k):
        return not 0 <= k < len(lines) or not lines[k].strip()

    def caps(t):
        return t == t.upper() and sum(c.isalpha() for c in t) > 3

    def run(k):                                 # the lines from k to the next empty one (three at most, or nothing)
        e = k
        while not blank(e) and e - k < 4:
            e += 1
        return e if 1 <= e - k <= 3 and sum(len(lines[x].strip()) for x in range(k, e)) <= 220 else None
    mark = {i for i, l in enumerate(lines) if l.strip() and number_line(l)}
    mark = {i for i in mark if i - 1 not in mark and i + 1 not in mark}      # (a list of them isn't the chapters)
    nums = [(i, _number_of(l)) for i, l in enumerate(lines) if NUM_RE.match(l) and blank(i - 1) and not blank(i + 1) and
            run(i + 1) and (blank(i + 2) and len(lines[i + 1].strip()) < 80)]
    if len(nums) >= 2 and all(b == a + 1 for (_i, a), (_j, b) in zip(nums, nums[1:])):
        mark |= {i for i, _v in nums}           # ("1" / "The Night", "2" / "The Promise", ...)
    if len(mark) < 2:
        mark = set()
    titled = re.compile(HEAD_START_RE.pattern + r"\s*(?:[.:\u2014\u2013]|--)\s*\S", re.I)          # "CHAPTER 56. Of the ..."
    many = sum(1 for i, l in enumerate(lines) if len(l) < 90 and titled.match(l) and blank(i - 1) and blank(i + 1)) >= 4
    out, skip = [], 0
    for i, l in enumerate(lines):
        if i < skip:
            continue
        if i in mark:
            if out and out[-1].strip():
                out.append("")
            out += [l, ""]
            j = i + 1
            while j < len(lines) and blank(j) and j - i < 6:
                j += 1
            e = run(j) if not blank(j) and j not in mark else None
            if e and e - j > 1 and caps(" ".join(lines[j:e])) and e < len(lines) and \
                    not any(HEAD_START_RE.match(x) for x in lines[j:e]):    # a title of two or three lines
                out += [""] * (j - i - 1) + [" ".join(x.strip() for x in lines[j:e]), ""]
                skip = e
            continue
        if blank(i - 1) and not blank(i + 1) and HEAD_START_RE.match(l):
            e = run(i)
            if e and (caps(" ".join(lines[i:e])) or many and titled.match(l) and e < len(lines) and blank(e)) and not any(HEAD_START_RE.match(x) for x in lines[i + 1:e]):
                out += [" ".join(x.strip() for x in lines[i:e])]
                skip = e
                continue
        out.append(l)
    return out


def _is_poem(para, base):
    """Are these lines of a plain text a poem's? Every line is set in, and the lines end where the poet ended them: the next word
    would have had room. (They were run together like the lines of a paragraph.)"""
    raw = [p.expandtabs(4).rstrip() for p in para]
    ins = [len(p) - len(p.lstrip(" ")) for p in raw]
    if len(raw) < 2 or min(ins) < base[0] + 2:
        return False
    size = [len(p) for p in raw]
    room = sum(1 for a, b in zip(raw, raw[1:]) if len(a) + 1 + len(b.split()[0]) <= max(size))
    return max(size) <= 0.8 * base[1] or room >= 0.3 * (len(raw) - 1)


def _number_of(line):
    """The number a line with only a number says ("12", "IV."), or 0."""
    t = line.strip().rstrip(".").upper()
    if t.isdigit():
        return int(t)
    v = [dict(I=1, V=5, X=10, L=50, C=100, D=500, M=1000).get(c, 0) for c in t]
    return sum(-a if a < b else a for a, b in zip(v, v[1:] + [0]))


_GUT_ITALICS = re.compile(r"(?<!\w)_(?=[^\s_])([^_]{1,1500}?)(?<=[^\s_])_(?!\w)")


def _gut_italics(m):
    """"_words_" of a Project Gutenberg text -> italics (each line of a poem by itself)."""
    return _GUT_ITALICS.sub(lambda f: "<i>" + re.sub(r"\s*(\n|<br/>)\s*", r"</i>\1<i>", f.group(1)) + "</i>", m)


def _indented_starts(lines):
    """The lines that begin a paragraph only by being set in, in a text without empty lines between its paragraphs: the lines at the
    usual indent, right under another line that ends a sentence. (All the paragraphs of a chapter ran together.)"""
    def indent(l):
        l = l.replace("\u3000", "    ").expandtabs(4)
        return len(l) - len(l.lstrip(" "))
    ends = re.compile(r"[.!?:;\u2026\u2014\u3002\uff01\uff1f\"'\u201d\u2019\u00bb)\]*_]\s*$|[-\u2013]\s*$")
    pairs = [(i, indent(lines[i])) for i in range(1, len(lines)) if lines[i].strip() and lines[i - 1].strip()]
    set_in = [(i, n) for i, n in pairs if n >= 2]
    if len(set_in) < 3:
        return set()
    usual = Counter(n for _i, n in set_in).most_common(1)[0][0]
    set_in = [i for i, n in set_in if n == usual]
    if len(set_in) < 3 or sum(1 for i in set_in if ends.search(lines[i - 1])) < 0.85 * len(set_in):
        return set()
    long_ = sum(1 for i in set_in if len(lines[i].strip()) > 45)
    return set(set_in) if long_ >= 0.4 * len(set_in) else set()       # (short lines set in: a poem)


SENTENCE_END_RE = re.compile(r"[.!?\u2026:][\"'\u201d\u2019\u00bb)\]*_]*\s*$")


def _short_line_ends(lines):
    """The lines that begin a paragraph only because the line before them ended early, in a text cut at a width with no empty lines and
    nothing set in: a sentence ended there, and the next word still had room. (The whole book became one paragraph.)"""
    if sum(1 for l in lines if not l.strip()) > 0.08 * len(lines) or not _is_wrapped(lines):
        return set()
    width = sorted(len(l.rstrip()) for l in lines if l.strip())
    width = width[int(len(width) * 0.98)]
    early = [i for i in range(1, len(lines)) if lines[i - 1].strip() and lines[i].strip() and
             len(lines[i - 1].rstrip()) + 1 + len(lines[i].split()[0]) <= width]
    ends = [i for i in early if SENTENCE_END_RE.search(lines[i - 1])]
    return set(ends) if len(ends) >= 0.8 * len(early) else set()


def _line_is_paragraph(lines, s, is_md):
    """Is every line a paragraph? A text saved or copied from Word has each paragraph in one long line, also when there are empty lines
    around its headings: paragraphs that stood under each other were all joined."""
    lp = s.get("line_paragraphs", "Auto")
    if lp != "Auto":
        return lp == "Each line is a paragraph"
    nonblank = sum(1 for l in lines if l.strip())
    if nonblank > 20 and len(lines) - nonblank < nonblank * 0.08:
        return not _is_wrapped(lines)
    sizes = [(len(a.strip()), len(b.strip())) for a, b in zip(lines, lines[1:]) if a.strip() and b.strip()]
    long_ones = sum(max(p) > 160 for p in sizes)
    return not is_md and long_ones > 0 and (long_ones >= 0.5 * len(sizes) or nonblank > 20 and long_ones >= 0.15 * nonblank) and \
        not _is_wrapped(lines)


def _is_wrapped(lines):
    """Were the lines of a plain text cut at a width (about seventy letters)? Then the next line's first word had no room in most
    of them. (A book of long paragraphs has few empty lines too: every line of Walden became a paragraph.)"""
    text = [l.rstrip() for l in lines if l.strip()]
    if len(text) < 20:
        return False
    width = sorted(map(len, text))[int(len(text) * 0.98)]
    pairs = [(a, len(a.rstrip()) + 1 + len(b.split()[0]) > width) for a, b in zip(lines, lines[1:]) if a.strip() and b.strip()]
    if width > 120:
        return False
    # (many short paragraphs right under each other: only the lines that stop in the middle of a sentence are full)
    inside = [full for a, full in pairs if not SENTENCE_END_RE.search(a)]
    return sum(full for _a, full in pairs) >= 0.6 * len(pairs) or len(inside) >= 0.25 * len(pairs) and sum(inside) >= 0.9 * len(inside)


def _line_ends(raw, width):
    """What stands between the lines of a plain text's paragraph: " ", or "<br/>" where the line ended on purpose - the speaker's
    name in a play, and the lines of a verse that isn't set in (each begins with a capital, and the next word had room)."""
    raw = [r.strip() for r in raw]
    out = [" "] * len(raw)

    def room(k, w):
        return len(raw[k]) + 1 + len(raw[k + 1].split()[0]) <= w
    if len(raw) > 1 and width and len(raw[0]) <= 0.6 * width and re.match(r"[^\W\d_a-z][^a-z\d]*[.:]?$", raw[0]) and \
            sum(c.isalpha() for c in raw[0]) >= 2 and room(0, width):
        out[0] = "<br/>"
    rest = raw[1:] if out[0] != " " else raw
    if len(rest) >= (2 if out[0] != " " else 3):
        caps = sum(1 for r in rest if re.match(r"[\W_]*[^\W\d_]", r) and re.search(r"[^\W\d_]", r).group(0).isupper())
        wide = sum(1 for k in range(len(raw) - len(rest), len(raw) - 1) if room(k, max(map(len, rest))))
        short = max(map(len, rest)) <= (0.9 if out[0] != " " else 0.8) * width
        goes_on = sum(1 for r in rest[:-1] if not re.search(r"[.!?\u2026][\"'\u201d\u2019)\]_]*$", r))     # (not a sentence a line)
        if (out[0] != " " or goes_on * 3 >= len(rest) - 1) and (
                caps == len(rest) and short or len(rest) >= 3 and caps >= 0.85 * len(rest) and wide >= 0.5 * (len(rest) - 1)):
            out[-len(rest):] = ["<br/>"] * len(rest)
    return out


def parse_text(text, s, is_md=False, meta=None, base_dir=None, log=None):
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\ufeff", "")
    pg_title, pg_author = gutenberg_info(text)
    if pg_title:                            # (the file's name was the book's title: "11-0")
        meta = dict(meta or {}, title=pg_title, author=(meta or {}).get("author") or pg_author)
    text = re.sub("[\x00-\x08\x0e-\x1f\x7f]", "", text)
    s = with_language(s, text, meta, log)       # the book's content language and its chapter words (BF-002)
    lines = text.split("\n")
    marks = False                               # (Project Gutenberg's texts write words in italics as _italics_)
    if s.get("strip_gutenberg"):
        st = next((i for i, l in enumerate(lines) if START_RE.search(l)), -1)
        marks = st >= 0 and not is_md
        if is_md and sum(bool(MD_FENCE_RE.match(l)) for l in lines[:st + 1]) % 2:
            # (the line stands in a code block: without its beginning the whole book was read as code)
            end = next((i for i in range(st + 1, len(lines)) if MD_FENCE_RE.match(lines[i])), None)
            if end is not None:
                lines[end] = ""
        lines = lines[st + 1:]
        en = next((i for i, l in enumerate(lines) if END_RE.search(l)), len(lines))
        lines = lines[:en]
    # "Rating:" on one line and its value on the next (copied AO3 work info) -> one line
    for i, l in enumerate(lines):
        if META_RE.match(l.strip()) and l.strip().endswith(":"):
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines) and lines[j].strip() and not META_RE.match(lines[j].strip()):
                lines[i] = l.rstrip() + " " + lines[j].strip()
                lines[j] = ""
    wide = set()
    each_line = _line_is_paragraph(lines, s, is_md)
    tight = set()                               # (lines with another right above or below them, in such a text)
    if each_line and not is_md:
        blank = [not l.strip() for l in lines]
        tight = {2 * i for i in range(len(lines)) if not (i == 0 or blank[i - 1]) or not (i + 1 >= len(lines) or blank[i + 1])}
        lines = [x for l in lines for x in (l, "")]
    elif not is_md and s.get("split_mode", "Auto") in ("Auto", "Chapter / Part lines"):
        long_ = {l for l in lines if len(l) >= 80}
        lines = _open_heads(lines, s)
        wide = {i for i, l in enumerate(lines) if 80 <= len(l) <= 220 and l not in long_}       # (joined from two or three lines)
    code_lines, table_lines, table_seps = set(), set(), set()
    if is_md:                                   # Markdown blocks (BF-018): code, tables, setext headings
        lines = _md_setext(_md_blocks(lines))
        fence = None
        for i, l in enumerate(lines):
            fm = MD_FENCE_RE.match(l)
            if fence is None and fm:
                fence = fm.group(1)[0]
                code_lines.add(i)
            elif fence is not None:
                code_lines.add(i)
                if fm and fm.group(1)[0] == fence:
                    fence = None
        lines = _md_html(lines, code_lines)
        for i, l in enumerate(lines):
            if i in code_lines or not MD_TABLE_SEP_RE.match(l) or i == 0 or "|" not in lines[i - 1]:
                continue
            table_seps.add(i)
            table_lines.add(i - 1)
            j = i + 1
            while j < len(lines) and lines[j].strip() and "|" in lines[j] and j not in code_lines:
                table_lines.add(j)
                j += 1
    n = len(lines)

    def standalone(i):
        prev_blank = i == 0 or not lines[i - 1].strip()
        next_blank = i == n - 1 or not lines[i + 1].strip()
        return prev_blank and next_blank

    kw_parts = []
    mode = s.get("split_mode", "Auto")
    md_heads = [i for i, l in enumerate(lines) if re.match(r"^#{1,6}\s+\S", l) and i not in code_lines]
    # (a heading of two or three lines is one line here)
    kw_heads = [i for i, l in enumerate(lines) if (len(l.strip()) < 80 or len(l.strip()) <= 220 and HEAD_START_RE.match(l) and
                                                   (l == l.upper() or i in wide)) and
                (KEYWORD_RE.match(l) or NUM_RE.match(l) and i not in tight) and standalone(i) and not AO3_LABEL_RE.match(l)
                and not keyword_sentence(l)]
    user_kind = {}                              # your own chapter / part words (BF-001), any language
    if any(_all_words(s)):
        user_kind = {i: k for i, k in ((i, user_heading(l, s)) for i, l in enumerate(lines)
                                       if i not in code_lines and standalone(i)) if k}
    # When the chapter lines are numbered ("Chapter 12: ..."), an un-numbered "Chapter ..." line
    # (e.g. "Chapter triggers!" in an author's note) is ordinary text, not a chapter.
    chap_lines = [i for i in kw_heads if re.match(r"^\s*chapter\b", lines[i], re.I)]
    numbered = [i for i in chap_lines if re.match(r"^\s*chapter\s+([ivxlcdm]+\b|\d+|" + NUM_WORDS + r"\b)",
                                                 lines[i], re.I)]
    if len(numbered) >= 2 and len(numbered) > len(chap_lines) / 2:
        kw_heads = [i for i in kw_heads if i not in chap_lines or i in numbered or i in user_kind]
    if user_kind:
        kw_heads = sorted(set(kw_heads) | set(user_kind))
    caps_heads = [i for i, l in enumerate(lines) if 3 < len(l.strip()) <= 60 and standalone(i) and i not in tight
                  and l.strip() == l.strip().upper() and re.search(r"[A-Z]{3}", l)
                  and not l.strip().endswith(("!", "?", ",")) and not SCENE_RE.match(l)]
    custom = []
    if mode == "Custom pattern" and s.get("custom_regex"):
        rx = custom_pattern(s["custom_regex"])
        custom = [i for i, l in enumerate(lines) if rx.search(l)]

    if not is_md:                               # "Letter 1", "Letter 2": a novel's letters
        letters = [i for i, l in enumerate(lines) if LETTER_RE.match(l) and standalone(i) and i not in tight]
        if len(letters) >= 2 and len(kw_heads) >= 2:
            kw_heads = sorted(set(kw_heads) | set(letters))
    # a line with only a number is a chapter's when the numbers go on ("1", "2", "3"): not a letter's "M." or a lone "I."
    nums = [(i, _number_of(lines[i])) for i in kw_heads if NUM_RE.match(lines[i])]
    odd = {i for k, (i, v) in enumerate(nums) if not any(w in (v - 1, v + 1) for _i, w in nums[max(0, k - 1):k + 2])}
    kw_heads = [i for i in kw_heads if i not in odd or i in user_kind]
    dressed = {}                                # (these: is it a part's, with the first chapter's number right under it?)
    if len(kw_heads) < 2:                       # "[ 1 ]", "- II -": numbers of chapters, not of pages (a page isn't that long)
        nums = [(i, _number_of(m.group(1))) for i, m in ((i, DRESSED_NUM_RE.match(l)) for i, l in enumerate(lines)) if m and standalone(i) and i not in tight]
        long_ = [i for k, (i, v) in enumerate(nums) if (nums[k + 1][0] if k + 1 < len(nums) else n) - i > 120]
        if len(nums) >= 2 and nums[0][1] == 1 and len(long_) >= 0.6 * len(nums) and \
                sum(1 for (_i, v), (_j, w) in zip(nums, nums[1:]) if w in (v + 1, 1)) >= 0.7 * (len(nums) - 1):
            kw_heads = [i for i, v in nums]
            for i in kw_heads:
                j = next((j for j in range(i + 1, n) if lines[j].strip()), None)
                dressed[i] = j in kw_heads
    listed, contents = _listed_heads(lines, standalone) if mode == "Auto" and not is_md else ([], [])
    if listed and not user_kind:
        gone = set(contents)
        kw_heads, caps_heads = [i for i in kw_heads if i not in gone], [i for i in caps_heads if i not in gone]
        if len([i for i in listed if i in kw_heads]) * 2 < len(listed) and len(kw_heads) * 2 < len(listed):
            kw_heads, caps_heads = listed, []
        else:
            bare = [i for i in kw_heads if NUM_RE.match(lines[i])]
            named = sum(1 for i in bare if next((j for j in range(i + 1, n) if lines[j].strip()), None) in listed)
            if len(listed) >= 5 and named * 2 < len(bare) and not any(i in listed for i in bare):
                kw_heads = [i for i in kw_heads if i not in bare]                    # ("I." inside a story that is in the list)
            over = {}                           # ("Letter 2" before "Chapter 1" is in the list, so a chapter; a title under its
            for i in listed:                    # number is that chapter's title)
                j = next((j for j in range(i - 1, max(i - 5, -1), -1) if lines[j].strip()), None)
                if j in kw_heads and is_label(lines[j].strip(), s) and i not in kw_heads:
                    over[i] = bool(re.match(r"^\s*(part|book|vol)", lines[j], re.I))
            most = len(over) * 2 >= len(listed)
            kw_heads = sorted(set(kw_heads) | {i for i in listed if i not in over or over[i] and not most})
        if s.get("skip_contents", True):
            for i in contents:
                lines[i] = ""
    if not is_md and mode in ("Auto", "Chapter / Part lines"):
        for block in _head_lists(lines, kw_heads):                    # (a list without its own title, or volume two's)
            kw_heads = [i for i in kw_heads if i not in block]
            if s.get("skip_contents", True):
                for i in block:
                    lines[i] = ""
    apart = set()
    only_parts = sum(1 for i in kw_heads if not re.match(r"^\s*(part|book|volume)\b", lines[i], re.I)) < 2
    capitals = [i for i in caps_heads if i not in kw_heads]
    if mode == "Auto" and not is_md and not listed and only_parts and kw_heads and len(capitals) >= max(3, len(kw_heads)):
        apart = set(capitals)                   # ("Part One" over "THE HILL", "THE ROAD": these are the chapters)
        kw_heads = sorted(set(kw_heads) | apart)
    elif mode == "Auto" and not is_md and not listed and not custom and only_parts:
        apart = set(_heads_apart(lines, standalone, code_lines))      # (no "Chapter", no capitals: only wider gaps over the titles)
        if len(caps_heads) >= 2 and (kw_heads or len(apart) <= 2 * len(caps_heads)):
            apart = set()                       # (two lines in capitals somewhere aren't the chapters of a book with 25 such titles)
        kw_heads = sorted(set(kw_heads) | apart)
    if mode == "Markdown # headings" or (mode == "Auto" and md_heads and (is_md or len(md_heads) >= 2)):
        head_idx, kind = md_heads, "md"
    elif mode in ("Chapter / Part lines",) or (mode == "Auto" and len(kw_heads) >= 2):
        head_idx, kind = kw_heads, "kw"
    elif mode == "ALL-CAPS lines" or (mode == "Auto" and len(caps_heads) >= 2):
        head_idx, kind = caps_heads, "caps"
    elif mode == "Custom pattern":
        head_idx, kind = custom, "custom"
    else:
        head_idx, kind = [], "none"

    starts = set()
    if not is_md and not each_line and s.get("line_paragraphs", "Auto") == "Auto":
        starts = _indented_starts(lines) or _short_line_ends(lines)
    # where the lines of the text begin and end (for poems, which are set in)
    filled = [l.expandtabs(4).rstrip() for l in lines if len(l.strip()) > 30]
    base = (Counter(len(l) - len(l.lstrip(" ")) for l in filled).most_common(1)[0][0] if filled else 0,
            min(100, sorted(map(len, filled))[int(len(filled) * 0.9)]) if filled else 0)

    def title_under(i):
        """The line under a chapter's number line, when it is its title: (its place, its words), or None."""
        j = i + 1
        while j < n and not lines[j].strip():
            j += 1
        k2 = j + 1
        while k2 < n and not lines[k2].strip():
            k2 += 1
        if not (k2 < n and k2 not in head_set and j not in head_set):              # text must follow, or it isn't a title
            return None
        cand = _GUT_ITALICS.sub(r"\1", lines[j].strip()) if marks else lines[j].strip()
        after_blank = j + 1 >= n or not lines[j + 1].strip()
        if AO3_LABEL_RE.match(cand):
            return None                       # "Notes:" / "Summary:" under a chapter line: not its title
        if len(cand) < 70 and after_blank and not cand.endswith((".", ",", ";", ":", "\u2014", "--")) or \
                cand.isupper() and len(cand) <= 220 and after_blank:
            return j, cand
        return None

    events = []
    markers = scene_markers(s)
    head_set = set(head_idx)
    under = {}
    if kind == "kw":
        numbers = [i for i in head_idx if is_label(lines[i].strip(), s)]
        under = {i: t for i, t in ((i, title_under(i)) for i in numbers) if t}
        if len(under) < 0.5 * len(numbers):   # ("Nobody answered!" is the first line of the one chapter, not its title)
            under = {i: t for i, t in under.items() if not re.search(r"[!?\"'\u201d\u2019)]$", t[1])}
    skip_next = set()
    para, para_at, stanza = [], [], {"at": None, "end": -9}     # (para_at: the numbers of para's lines)

    def flush():
        item["at"] = None
        if para and not is_md and not each_line and base[1] and _is_poem([lines[k] for k in para_at], base):
            poem = [norm_ws(p) for p in para]
            if marks:
                poem = _gut_italics("\n".join(poem)).split("\n")
            if events and events[-1][0] == "verse" and stanza["at"] == len(events) - 1 and para_at[0] - stanza["end"] == 2:
                events[-1] = ("verse", events[-1][1] + [""] + poem)          # (one empty line between them: the next stanza)
            else:
                events.append(("verse", poem))
            stanza["at"], stanza["end"] = len(events) - 1, para_at[-1]
            para.clear()
        at_ = list(para_at)
        para_at.clear()
        if para:
            if s.get("preserve_breaks"):
                m = "<br/>".join(p.strip() for p in para)
            elif not is_md and len(at_) == len(para) > 1:
                m = "".join(p.strip() + (sep if k < len(para) - 1 else "") for k, (p, sep) in
                            enumerate(zip(para, _line_ends([lines[k] for k in at_], base[1]))))
            else:
                m = " ".join(p.strip() for p in para)
            if is_md:                              # (the paragraph as a whole: *words in italics* can go on in the next line)
                m = _md_inline(m)
            elif marks:
                m = _gut_italics(m)
            m = norm_ws(m)
            if m:
                events.append(("para", m))
            para.clear()

    has_ct = any(l.strip().lower() == "chapter text" for l in lines)
    note = {"open": False, "left": None}
    item = {"at": None, "raw": []}             # the list point just read: a line right under it goes on with it

    def close_note():
        if note["open"]:
            flush()
            events.append(("note_close",))
            note["open"], note["left"] = False, None

    seen_head = False
    md = {"code": None, "quote": [], "pics": [], "fence": None}
    hard_break = False

    def flush_quote():
        if md["quote"]:
            q = re.sub(r"(<br/>)+$", "", norm_ws(_md_inline(" ".join(md["quote"]))))
            if q:
                events.append(("quote", q))
            md["quote"] = []
        if md["fence"]:
            events.append(("quote", "<br/>".join(md["fence"])))
        md["fence"] = None
    for i, raw in enumerate(lines):
        if i in skip_next:
            continue
        l = raw.rstrip()
        st = l.strip()
        if is_md:                                  # Markdown blocks (BF-018)
            if i in code_lines:                    # a fenced code block: its lines exactly as written
                if MD_FENCE_RE.match(l) and (md["code"] is None or MD_FENCE_RE.match(l).group(1)[0] == md["code"][0]):
                    if md["code"] is None:
                        flush()
                        flush_quote()
                        md["code"] = (MD_FENCE_RE.match(l).group(1)[0], [])
                    else:
                        code = md["code"][1]
                        md["code"] = None
                        if code:
                            events.append(("verse", code))
                    continue
                if md["code"] is not None:
                    lead = len(l) - len(l.lstrip(" "))
                    md["code"][1].append("&#160;" * lead + esc(l.lstrip(" ")) if l.strip() else "")
                    continue
            qm = MD_QUOTE_RE.match(l)
            if qm and i not in head_set:           # a quoted block ("> ..."): a quotation
                flush()
                inner = qm.group(1)
                while md["fence"] is None and MD_QUOTE_RE.match(inner):         # (a quotation in a quotation)
                    inner = MD_QUOTE_RE.match(inner).group(1)
                fm, hm = MD_FENCE_RE.match(inner), re.match(r"\s*#{1,6}\s+(\S.*?)(\s+#+)?\s*$", inner)
                lm = MD_LIST_RE.match(inner)
                if md["fence"] is not None or fm:                # code in it: its lines as written
                    if fm:
                        start = md["fence"] is None
                        flush_quote()
                        md["fence"] = [] if start else None
                    else:
                        md["fence"].append("&#160;" * (len(inner) - len(inner.lstrip(" "))) + esc(inner.strip()))
                elif not inner.strip():
                    flush_quote()
                elif hm:                                         # a heading in it: a line in bold letters
                    flush_quote()
                    md["quote"].append("**" + esc(hm.group(1)) + "**")
                    flush_quote()
                else:
                    if lm:                                       # a list in it: every point on its own
                        flush_quote()
                        inner = (BULLETS[0] if not lm.group(2)[0].isdigit() else lm.group(2)) + " " + lm.group(3)
                    brk = inner.endswith("  ") or raw.rstrip("\r\n").endswith("  ") or inner.endswith("\\")
                    md["quote"].append(esc(inner.strip().rstrip("\\") if inner.endswith("\\") else inner.strip()) + ("<br/>" if brk else ""))
                continue
            flush_quote()
            if i in table_seps:
                continue
            if i in table_lines:                   # a table row: its cells on one line, apart
                flush()
                cells = [c.strip() for c in re.split(r"(?<!\\)\|", st.strip().strip("|"))]
                row = "\u2003".join(norm_ws(_md_inline(esc(c))) for c in cells if c)
                if row:
                    events.append(("para", row))
                continue
            im = MD_IMAGE_LINE_RE.match(l)
            if im:                                 # a picture on a line of its own
                flush()
                md["pics"].append(len(events))
                events.append(("image", im.group(2), im.group(1)))
                continue
            hard_break = bool(st) and (raw.endswith("  ") or (l.endswith("\\") and not l.endswith("\\\\")))
            if hard_break and l.endswith("\\"):
                l = l[:-1].rstrip()                # (a line ending in two spaces or a backslash: a line break)
                st = l.strip()
        if st and standalone(i) and AO3_LABEL_RE.match(st) and kind != "md":
            close_note()
            flush()
            if st.lower() == "chapter text":
                continue                      # AO3 landmark: the story starts here
            lab = st.rstrip(":").strip()
            events.append(("note_open", "summary" if "summary" in lab.lower() else "notes"))
            events.append(("notelabel", lab))
            note["open"] = True
            starts_chapter = seen_head and not re.search(r"end", lab, re.I)
            note["left"] = 1 if (starts_chapter and not has_ct) else None
            continue
        if note["open"] and note["left"] is not None and not st and para:
            flush()
            note["left"] -= 1
            if note["left"] <= 0:
                close_note()
            continue
        if i in head_set and note["open"] and kind == "kw" and not CHAPTER_LINE_RE.match(st) and \
                i not in user_kind and (st.endswith((".", "!", "?", ",", ";")) or len(st.split()) > 8):
            pass        # a sentence in an author's note that starts with "Chapter one ...": text, not a chapter
        elif i in head_set:
            close_note()
            seen_head = seen_head or not FIC_FRONT_RE.match(st)
            flush()
            if kind == "md":
                mm = re.match(r"^(#{1,6})\s+(.*)$", l)
                words = re.sub(r"\s+#+\s*$", "", mm.group(2).strip())       # ("## Title ##": the marks at its end are marks too)
                events.append(("head", len(mm.group(1)), plain(_md_inline(esc(words))).replace("\n", " ").strip()))
            else:
                lvl = 1
                if kind == "kw" and re.match(r"^\s*(part|book|volume|vol\.)(?!\w)", l, re.I) and i not in user_kind and \
                        any(re.match(r"^\s*chapter\b", lines[j], re.I) or NUM_RE.match(lines[j]) or j in listed or j in apart or
                            user_kind.get(j) == "chapter" for j in head_idx):
                    lvl = 0
                elif kind == "kw" and user_kind.get(i) == "part" and \
                        any(user_kind.get(j) == "chapter" or re.match(r"^\s*chapter\b", lines[j], re.I)
                            for j in head_idx):
                    lvl = 0
                if lvl == 0:
                    kw_parts.append(i)            # (a part line: kept as a part even when it's the only one)
                if kind == "kw" and dressed.get(i):
                    lvl = 0
                    kw_parts.append(i)
                title = _GUT_ITALICS.sub(r"\1", l.strip()) if marks else l.strip()
                # "Chapter 1" + short title line underneath -> one heading
                if i in under:
                    j, cand = under[i]
                    events.append(("head", 2 if lvl == 1 else 1, title))
                    events.append(("head", 2 if lvl == 1 else 1, cand))
                    skip_next.add(j)
                    continue
                events.append(("head", 2 if lvl == 1 else 1, title))
            continue
        if not l.strip():
            flush()
            continue
        if (SCENE_RE.match(l) or is_scene(l, s, markers)) and not (
                len(st) <= 3 and len(para) > 1 and st[0] in "\u2014\u2013-.!?\u2026\"'\u201d\u2019)"):          # (the last marks of a cut line)
            flush()
            events.append(("scene", esc(l.strip())))
            continue
        lm = (MD_LIST_RE if is_md else TXT_LIST_RE).match(l)
        if lm:
            flush()
            ind = len(lm.group(1).expandtabs(4))
            depth = 0 if ind < 2 else (1 if ind < 6 else 2)
            mark = lm.group(2)
            bullet = BULLETS[depth % 3] if not mark[0].isdigit() else mark
            body = esc(lm.group(3))
            events.append(("item", norm_ws(_md_inline(body) if is_md else body), bullet, depth))
            item.update(at=None if each_line else len(events) - 1, raw=[body + ("<br/>" if hard_break else "")])
            continue
        t = esc(l)
        if is_md and hard_break:
            t += "<br/>"
        if item["at"] is not None and item["at"] == len(events) - 1 and not para:
            item["raw"].append(t.strip())      # (it became a paragraph of its own, half a sentence)
            body = " ".join(item["raw"])
            ev = events[item["at"]]
            events[item["at"]] = ("item", norm_ws(_md_inline(body) if is_md else body)) + ev[2:]
            continue
        if each_line:
            flush()
            para.append(t)
            flush()
        else:
            if para and i in starts:
                flush()
            para.append(t)
            para_at.append(i)
    close_note()
    flush()
    if is_md:
        flush_quote()
        if md["code"] is not None and md["code"][1]:
            events.append(("verse", md["code"][1]))          # a code block left open at the end
    images = {}
    if md["pics"]:                                            # Markdown pictures: like a web page's (BF-011)
        log = log or (lambda m: None)
        if not s.get("include_images"):
            log(f"This file has {len(md['pics'])} picture(s). They aren't printed: tick \u201cInclude pictures "
                "from the source\u201d on the Import Book step to print them.")
            events = [e for k, e in enumerate(events) if k not in set(md["pics"])]
        else:
            import bf_pictures
            problems = []
            for k in md["pics"]:
                src, alt = events[k][1], events[k][2]
                data, name, problem = html_picture(src, base_dir or "")
                if data is not None:
                    try:
                        if bf_pictures.check(data)[0] == "part":
                            log(f"A picture ({name or f'picture {k}.png'}) is damaged: only the part of it that can be read is printed.")
                        data, name = bf_pictures.normalise(data, name or f"picture {k}.png")
                    except ValueError as e:
                        data, problem = None, str(e)
                if data is None:
                    problems.append(f"{name or src[:60]}: {problem}")
                    events[k] = ("para", esc(alt)) if alt.strip() else None     # (its description stays)
                    continue
                key = name if name not in images else f"{k} {name}"
                images[key] = data
                events[k] = ("image", key)
            events = [e for e in events if e is not None]
            if problems:
                log(f"WARNING: {len(problems)} picture(s) couldn't be included: " + "; ".join(problems[:5]) +
                    ("..." if len(problems) > 5 else ""))
    s2 = dict(s)
    s2["_gut_cut_done"] = True
    if kw_parts:
        s2["_kw_parts"] = True
    if kind in ("kw", "caps", "custom"):
        s2["split_mode"] = "Auto"
    if kind == "none":
        s2["split_mode"] = "No chapters"
    return events_to_book(events, s2, meta or {}, images or None)


# --------------------------------------------------------------------------
# Dispatcher
# --------------------------------------------------------------------------
def load_book(s, paste_text="", log=None):
    import os
    log = log or (lambda m: None)
    if s.get("source_mode") == "paste":
        if not paste_text.strip():
            raise ValueError("The paste box is empty.")
        is_md = bool(re.search(r"^#{1,6}\s", paste_text, re.M))
        work, info = ao3_page_text(paste_text) if s.get("strip_gutenberg", True) else (paste_text, None)
        if info is not None:
            log("AO3 work page: only the work was read (the site's menus, kudos, comments and footer were left out).")
        book = parse_text(work, s, is_md=is_md and info is None, meta=info, log=log)
    else:
        p = s.get("source_path", "")
        if not p or not os.path.isfile(p):
            raise ValueError("Choose a source file first.")
        ext = os.path.splitext(p)[1].lower()
        if ext == ".epub":
            book = parse_epub(p, s, log)
        elif ext in (".html", ".htm", ".xhtml"):
            book = parse_html_file(p, s, log)
        elif ext == ".docx":
            book = parse_docx(p, s, log)
        elif ext == ".pdf":
            import bf_pdfin
            if s.get("pdf_mode", PDF_MODES[0]) != PDF_MODES[1]:
                meta = bf_pdfin.pdf_meta(p)          # the pages are printed as they are
                book = Book(title=meta["title"], author=meta["author"], fixed_pdf=os.path.abspath(p),
                            fixed_pages=meta["pages"])
            else:
                events, meta, images = bf_pdfin.pdf_events(p, s, log)
                book = events_to_book(events, s, meta, images, log)
        else:
            raw = open(p, "rb").read()
            if raw[:4] in (b"PK\x03\x04", b"%PDF") or raw[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" or raw[:5] == b"{\\rtf" or \
                    raw[60:68] in (b"BOOKMOBI", b"TEXtREAd"):    # (.doc, .rtf, .odt, .mobi: pages of rubbish were made of them)
                raise ValueError(KIND_PROBLEM)
            txt, enc = decode_text(raw)
            if enc:
                log(f"This text file isn't saved as UTF-8: it was read as {enc}. If letters look wrong, save it "
                    "as UTF-8 (\u201cSave As\u201d > Encoding: UTF-8 in most editors) and read it again.")
            book = parse_text(txt, s, is_md=ext in (".md", ".markdown"),
                              meta={"title": os.path.splitext(os.path.basename(p))[0], "title_is_file": os.path.splitext(os.path.basename(p))[0]},
                              base_dir=os.path.dirname(os.path.abspath(p)), log=log)
    return book


# 8-bit text files that aren't Western European (BF-018): the code page whose letters make the most sense.
# Each with the letters most used in its language (lowercase).
LEGACY_TEXT = (("cp1251", "Windows Cyrillic (cp1251)", "оеаинтсрвлкмдпуяыьгзбчйхж"),
               ("koi8_r", "KOI8-R Cyrillic", "оеаинтсрвлкмдпуяыьгзбчйхж"),
               ("cp1253", "Windows Greek (cp1253)", "αοειτνσρηυπκμλωδγςάέήίόύώχθ"))


def _accent_heavy(text):
    """True when words with accented letters are mostly made of them - Cyrillic or Greek read with the
    Western code page ("Ãëàâà") - instead of a few accents in Latin words ("café")."""
    words = [w for w in re.findall(r"\w+", text) if any(ord(c) > 127 for c in w)]
    letters = sum(len(w) for w in words)
    if len(words) < 3 or not letters:
        return False
    return sum(1 for w in words for c in w if ord(c) > 127) / letters > 0.6


def _damaged_utf8(raw):
    """A UTF-8 file with a few bytes that aren't (a line pasted in from an old file, a cut-off end) -> its text, those bytes read as
    Windows Western; None when it isn't mostly UTF-8. (One such byte turned every accent and curly quote of the book into two
    or three wrong letters.)"""
    bad = []

    def fix(e):
        bad.append(e.end - e.start)
        b = e.object[e.start:e.end]
        return b.decode("cp1252", "replace"), e.end
    import codecs
    codecs.register_error("bf_damaged", fix)
    txt = raw.decode("utf-8", "bf_damaged")
    good = len(re.findall(rb"[\xc2-\xf4][\x80-\xbf]+", raw)) - len(bad)
    return txt if good >= 3 and good >= 10 * len(bad) else None


# Chinese, Japanese and Korean text files from before UTF-8: (encoding, name, the letters its books are made of)
CJK_TEXT = (("euc_kr", "Korean (EUC-KR)", "[\uac00-\ud7a3]"), ("cp932", "Japanese (Shift JIS)", "[\u3040-\u30ff\u4e00-\u9fff]"),
            ("euc_jp", "Japanese (EUC-JP)", "[\u3040-\u30ff\u4e00-\u9fff]"), ("gb18030", "Chinese (GB18030)", None),
            ("big5", "Chinese (Big5)", None))


def _cjk_text(raw):
    """(text, name) for a text file in one of those encodings, else None. They were read as Russian or as accented letters."""
    for enc, label, letters in CJK_TEXT:
        try:
            txt = raw.decode(enc)
        except UnicodeDecodeError:
            continue
        wide = [c for c in txt if ord(c) > 127 and not unicodedata.category(c).startswith("P") and c != "\u3000"]
        if len(wide) < 8:
            continue
        if enc == "euc_kr":
            good = sum(1 for c in wide if re.match(letters, c)) / len(wide)
            ok = good >= 0.97
        elif letters:                                      # (Japanese always has kana)
            kana = sum(1 for c in wide if "\u3040" <= c <= "\u30ff") / len(wide)
            good = sum(1 for c in wide if re.match(letters, c)) / len(wide)
            ok = kana >= 0.2 and good >= 0.95
        else:                                              # the everyday characters are in the first half of the code
            lead = [c.encode(enc)[0] for c in wide if "\u4e00" <= c <= "\u9fff"]
            lo, hi = (0xB0, 0xD7) if enc == "gb18030" else (0xA4, 0xC6)
            ok = len(lead) >= 0.95 * len(wide) and sum(1 for b in lead if lo <= b <= hi) >= 0.85 * len(lead)
        if ok:
            return txt, label
    return None


def _language_score(text, common):
    letters = [c for c in text if c.isalpha() and ord(c) > 127]
    if len(letters) < 5:
        return 0.0
    usual = sum(1 for c in letters if c.lower() in common) / len(letters)
    lower = sum(1 for c in letters if c.islower()) / len(letters)
    return usual * (1.0 if lower >= 0.6 else 0.5)


def decode_text(raw):
    """A text file's bytes -> (text, what it was read as - None for UTF-8). UTF-8 (with or without its mark) as
    before; UTF-16 / UTF-32 (Notepad's "Unicode"), also without the mark; other files with the Western code page
    as before, unless their letters only make sense as Cyrillic or Greek (cp1251, KOI8-R, cp1253)."""
    import codecs
    if raw.startswith((codecs.BOM_UTF32_LE, codecs.BOM_UTF32_BE)):
        try:
            return raw.decode("utf-32"), "UTF-32"
        except UnicodeDecodeError:
            pass
    if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        try:
            return raw.decode("utf-16"), "UTF-16"
        except UnicodeDecodeError:
            pass
    if len(raw) >= 4 and raw.count(b"\x00") > len(raw) * 0.2:
        enc = "utf-16-le" if raw[1::2].count(0) > raw[0::2].count(0) else "utf-16-be"
        try:
            return raw.decode(enc), "UTF-16"
        except UnicodeDecodeError:
            pass
    for enc in ("utf-8-sig", "utf-8"):
        try:
            return raw.decode(enc), None
        except UnicodeDecodeError:
            continue
    txt = _damaged_utf8(raw)
    if txt is not None:
        return txt, "UTF-8, with some letters damaged"
    try:
        western = raw.decode("cp1252")
    except UnicodeDecodeError:
        western = None
    if western is None or _accent_heavy(western):
        cjk = _cjk_text(raw)
        if cjk is not None:
            return cjk
        best = None
        for enc, label, common in LEGACY_TEXT:
            try:
                txt = raw.decode(enc)
            except UnicodeDecodeError:
                continue
            sc = _language_score(txt, common)
            if best is None or sc > best[0]:
                best = (sc, txt, label)
        if best is not None and best[0] >= 0.5:
            return best[1], best[2]
    if western is not None:
        return western, "Windows Western (cp1252)"
    return raw.decode("latin-1"), "Latin-1"


def apply_info(book, s):
    """User-entered book info overrides what the source said."""
    for k in ("title", "subtitle", "author", "credit"):
        v = (s.get(k) or "").strip()
        if v:
            setattr(book, k, v)
    if not book.title:
        book.title = "Untitled"
    return book


def safe_name(t):
    """A title as the name of a file or folder. Windows can't use a folder whose name ends in a space or a dot (a title cut at 80
    letters right after a word, "What If . . ."), nor one called CON, NUL, COM1...: the files couldn't be saved."""
    t = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", t).strip()[:80].rstrip(". ")
    if re.fullmatch(r"(con|prn|aux|nul|com\d|lpt\d)(\..*)?", t, re.I):
        t = "Book " + t
    return t or "Book"


def source_file(s):
    """The file the book is read from ('' for pasted text or a source that isn't there)."""
    if s.get("source_mode", "file") != "file":
        return ""
    p = (s.get("source_path") or "").strip()
    return p if p and os.path.isfile(p) else ""


def _same_file(a, b):
    try:
        if os.path.exists(a) and os.path.exists(b):
            return os.path.samefile(a, b)
    except OSError:
        pass
    return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))


def not_the_source(path, s):
    """Where to write a file BookForge makes: path itself, or - when path is the book's own source file (the
    source kept in the book's output folder under the name BookForge gives that file, e.g. "My Book.txt", or
    BookForge's "My Book - Print.pdf" used again as a source) - the same name with " (BookForge)" added, so
    making the book never overwrites the file it was read from."""
    src = source_file(s)
    if not src or not _same_file(path, src):
        return path
    root, ext = os.path.splitext(path)
    alt, n = f"{root} (BookForge){ext}", 2
    while _same_file(alt, src):                      # (only if the source itself has that name)
        alt, n = f"{root} (BookForge {n}){ext}", n + 1
    return alt
