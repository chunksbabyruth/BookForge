"""BookForge PDF typesetter (reportlab)."""
import bf_script  # noqa: F401  (first: shaping and right-to-left text for ReportLab - see bf_script)
import io
import os
import re
import html
import functools
import threading
import unicodedata

from reportlab.lib.colors import black, HexColor
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.fonts import ps2tt
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader
from reportlab import rl_config
from reportlab.pdfbase import pdfdoc, pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
                                Spacer, PageBreak, Flowable, Image, CondPageBreak)
from reportlab.platypus.flowables import DocIf, ImageAndFlowables, KeepTogether, PageBreakIfNotEmpty
from reportlab.platypus.doctemplate import ActionFlowable, LayoutError
from reportlab.platypus.tableofcontents import TableOfContents, drawPageNumbers
from reportlab.platypus import TableStyle, Table

from bf_core import page_size_inches, plain, esc, blank_pages
import bf_core
import bf_design
import bf_fonts
import bf_i18n
import bf_matter
import bf_folio

GREY = HexColor("#555555")

# --------------------------------------------------------------------------
# Fonts
# --------------------------------------------------------------------------
from bf_fonts import BUILTIN_NAMES, SAME_BODY, SAME_HEAD, resolve, migrate
import bf_emoji


def _font_index():
    # Keep PDF fallback glyph discovery aligned with the font picker on each OS.
    # Modern Linux systems commonly use ~/.local/share/fonts; macOS has system,
    # shared, and per-user font directories.
    dirs = []
    win = os.environ.get("WINDIR") or os.environ.get("SystemRoot") or r"C:\Windows"
    dirs.append(os.path.join(win, "Fonts"))
    la = os.environ.get("LOCALAPPDATA")
    if la:
        dirs.append(os.path.join(la, "Microsoft", "Windows", "Fonts"))
    if os.name != "nt":
        import sys
        if sys.platform == "darwin":
            dirs += [
                "/System/Library/Fonts",
                "/Library/Fonts",
                os.path.expanduser("~/Library/Fonts"),
            ]
        else:
            dirs += [
                "/usr/share/fonts",
                "/usr/local/share/fonts",
                os.path.expanduser("~/.local/share/fonts"),
                os.path.expanduser("~/.fonts"),
            ]
    idx = {}
    for d in dirs:
        if not os.path.isdir(d):
            continue
        for root, _sub, files in os.walk(d):
            for f in files:
                idx.setdefault(f.lower(), os.path.join(root, f))
    return idx

_FONT_INDEX = None


def font_index():
    global _FONT_INDEX
    if _FONT_INDEX is None:
        _FONT_INDEX = _font_index()
    return _FONT_INDEX


def _ttf(name, path):
    if name in pdfmetrics.getRegisteredFontNames():
        return name
    kw = {"subfontIndex": 0} if path.lower().endswith(".ttc") else {}
    pdfmetrics.registerFont(TTFont(name, path, **kw))
    return name


def font_roles(s, log=print):
    """(body, headings, drop cap) font families as reportlab (R, B, I, BI) name tuples."""
    migrate(s)
    body = resolve(s.get("font_family") or "Times (built-in)", s, log)
    hf = s.get("heading_font") or SAME_BODY
    head = body if hf == SAME_BODY else resolve(hf, s, log)
    dc = s.get("dropcap_font") or SAME_HEAD
    drop = head if dc == SAME_HEAD else body if dc == SAME_BODY else resolve(dc, s, log)
    return body, head, drop


def register_fonts(s, log=lambda m: None):
    return font_roles(s, log)[0]


# --------------------------------------------------------------------------
# Hyphenation (pyphen dictionaries + the user's own word list)
# --------------------------------------------------------------------------
HYPH_LANGS = {"Off": None, "English (US)": "en_US", "English (UK)": "en_GB", "French": "fr",
              "German": "de_DE", "Spanish": "es", "Italian": "it_IT", "Portuguese (Brazil)": "pt_BR",
              "Portuguese (Portugal)": "pt_PT", "Dutch": "nl_NL", "Swedish": "sv", "Danish": "da_DK",
              "Norwegian": "nb_NO", "Finnish": "fi_FI", "Polish": "pl_PL", "Czech": "cs_CZ",
              "Hungarian": "hu_HU", "Russian": "ru_RU", "Ukrainian": "uk_UA", "Greek": "el_GR",
              "Latin": "la"}


def parse_hyph_words(text):
    """'Ka-la-din' -> {'kaladin': [2, 4]}; a word with no hyphens is never split."""
    out = {}
    for tok in re.split(r"[,;\s]+", text or ""):
        tok = tok.strip()
        if not tok:
            continue
        parts = re.split(r"[-\u00ad\u00b7=]", tok)
        word, pos, n = "".join(parts), [], 0
        for part in parts[:-1]:
            n += len(part)
            pos.append(n)
        out[word.lower()] = pos
    return out


def make_hyphenator(s):
    lang = HYPH_LANGS.get(s.get("hyph_lang", "English (US)"))
    if not lang:
        return None
    try:
        import pyphen
        dic = pyphen.Pyphen(lang=lang if lang in pyphen.LANGUAGES else "en_US", left=2, right=3)
    except Exception:
        dic = None
    custom = parse_hyph_words(s.get("hyph_words", ""))

    def hyphenate(word):
        if "\xa0" in word:              # words tied by a no-break space: only split the first one
            first, rest = word.split("\xa0", 1)
            return [(a, b + "\xa0" + rest) for a, b in hyphenate(first)]
        m = re.match(r"^(\W*)(.*?)(\W*)$", word, re.S)
        pre, core, post = m.groups()
        key = core.lower()
        if key in custom:
            pos = custom[key]
        elif dic is not None and core.isalpha():
            pos = [int(x) for x in dic.positions(core)]
        else:
            pos = []
        return [(pre + core[:p], core[p:] + post) for p in sorted(pos, reverse=True) if 1 < p < len(core) - 1]
    return hyphenate


def no_runt(markup):
    """Tie the last two words together so a paragraph never ends with one short word alone."""
    depth, i = 0, len(markup) - 1
    while i > 0:
        ch = markup[i]
        if ch == ">":
            depth += 1
        elif ch == "<":
            depth -= 1
        elif ch == " " and depth == 0:
            tail = plain(markup[i + 1:]).strip()
            if 0 < len(tail) <= 7:
                return markup[:i] + "&#160;" + markup[i + 1:]
            return markup
        i -= 1
    return markup


# --------------------------------------------------------------------------
# Missing-character fallback: any character the chosen font can't draw is
# switched to an installed font that can (Greek, accents, symbols, CJK...).
# --------------------------------------------------------------------------
FALLBACKS = [
    ("Times New Roman", "times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf"),
    # (3.1.0) the same font as a Mac names its files: Russian or Greek letters came from Arial Unicode there, which has no
    # bold or italic
    ("Times New Roman", "times new roman.ttf", "times new roman bold.ttf", "times new roman italic.ttf",
     "times new roman bold italic.ttf"),
    ("Palatino Linotype", "pala.ttf", "palab.ttf", "palai.ttf", "palabi.ttf"),
    ("Cambria", "cambria.ttc", "cambriab.ttf", "cambriai.ttf", "cambriaz.ttf"),
    ("Segoe UI", "segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", "segoeuiz.ttf"),
    ("Segoe UI Symbol", "seguisym.ttf", "", "", ""),
    ("Segoe UI Emoji", "seguiemj.ttf", "", "", ""),       # emoji drawn as plain (one-colour) shapes
    ("Segoe UI Historic", "seguihis.ttf", "", "", ""),
    ("Nirmala UI", "nirmala.ttf", "nirmalab.ttf", "", ""),
    ("Ebrima", "ebrima.ttf", "ebrimabd.ttf", "", ""),
    ("Microsoft YaHei", "msyh.ttc", "msyhbd.ttc", "", ""),
    ("Yu Gothic", "yugothr.ttc", "yugothb.ttc", "", ""),
    ("Malgun Gothic", "malgun.ttf", "malgunbd.ttf", "", ""),
    ("Arial Unicode MS", "arialuni.ttf", "", "", ""),
    ("FreeSerif", "freeserif.ttf", "freeserifbold.ttf", "freeserifitalic.ttf", "freeserifbolditalic.ttf"),
    ("DejaVu Serif", "dejavuserif.ttf", "dejavuserif-bold.ttf", "dejavuserif-italic.ttf",
     "dejavuserif-bolditalic.ttf"),
    ("DejaVu Sans", "dejavusans.ttf", "dejavusans-bold.ttf", "dejavusans-oblique.ttf",
     "dejavusans-boldoblique.ttf"),
    # Phase 9: fonts for Indic, Arabic-script, Hebrew, Chinese and Japanese text on Windows, macOS and Linux
    # (TrueType outlines only: ReportLab can't embed the other kind, so e.g. Noto Sans CJK isn't listed)
    ("Microsoft Sans Serif", "micross.ttf", "", "", ""),
    ("Urdu Typesetting", "urdtype.ttf", "urdtypeb.ttf", "", ""),
    ("Mangal", "mangal.ttf", "mangalb.ttf", "", ""),
    ("Vrinda", "vrinda.ttf", "vrindab.ttf", "", ""),
    ("Meiryo", "meiryo.ttc", "meiryob.ttc", "", ""),
    ("MS Mincho", "msmincho.ttc", "", "", ""),
    ("SimSun", "simsun.ttc", "", "", ""),
    ("Microsoft JhengHei", "msjh.ttc", "msjhbd.ttc", "", ""),
    ("Leelawadee UI", "leelawui.ttf", "leelauib.ttf", "", ""),
    ("Arial Unicode MS (Mac)", "arial unicode.ttf", "", "", ""),
    ("Devanagari Sangam MN", "devanagari sangam mn.ttc", "", "", ""),
    ("Bangla Sangam MN", "bangla sangam mn.ttc", "", "", ""),
    ("Geeza Pro", "geezapro.ttc", "", "", ""),
    ("Noto Serif Devanagari", "notoserifdevanagari-regular.ttf", "notoserifdevanagari-bold.ttf", "", ""),
    ("Noto Sans Devanagari", "notosansdevanagari-regular.ttf", "notosansdevanagari-bold.ttf", "", ""),
    ("Noto Serif Bengali", "notoserifbengali-regular.ttf", "notoserifbengali-bold.ttf", "", ""),
    ("Noto Sans Bengali", "notosansbengali-regular.ttf", "notosansbengali-bold.ttf", "", ""),
    ("Noto Nastaliq Urdu", "notonastaliqurdu-regular.ttf", "notonastaliqurdu-bold.ttf", "", ""),
    ("Noto Naskh Arabic", "notonaskharabic-regular.ttf", "notonaskharabic-bold.ttf", "", ""),
    ("Noto Sans Arabic", "notosansarabic-regular.ttf", "notosansarabic-bold.ttf", "", ""),
    ("Noto Serif Hebrew", "notoserifhebrew-regular.ttf", "notoserifhebrew-bold.ttf", "", ""),
    ("Lohit Devanagari", "lohit-devanagari.ttf", "", "", ""),
    ("Lohit Bengali", "lohit-bengali.ttf", "", "", ""),
    ("WenQuanYi Zen Hei", "wqy-zenhei.ttc", "", "", ""),
    ("WenQuanYi Micro Hei", "wqy-microhei.ttc", "", "", ""),
    ("AR PL UMing", "uming.ttc", "", "", ""),
    ("Droid Sans Fallback", "droidsansfallbackfull.ttf", "", "", ""),
    ("Droid Sans Japanese", "droidsansjapanese.ttf", "", "", ""),
]
# Which of those suit a book's language best (they go first for that language: Japanese text in a Japanese font,
# Urdu-style Shahmukhi in a Nastaliq or Naskh font...)
FALLBACK_PREFER = {
    "ja": ("Yu Gothic", "Meiryo", "MS Mincho", "Droid Sans Japanese"),
    "zh-Hans": ("Microsoft YaHei", "SimSun", "WenQuanYi Zen Hei", "WenQuanYi Micro Hei", "AR PL UMing"),
    "hi": ("Nirmala UI", "Noto Serif Devanagari", "Noto Sans Devanagari", "Devanagari Sangam MN", "Mangal"),
    "bn": ("Nirmala UI", "Noto Serif Bengali", "Noto Sans Bengali", "Bangla Sangam MN", "Vrinda"),
    "pa-Arab-PK": ("Noto Nastaliq Urdu", "Urdu Typesetting", "Noto Naskh Arabic", "Segoe UI", "Geeza Pro"),
}
_CMAPS = {}
RTL_RUN = re.compile(r"[\u0590-\u05ff\ufb1d-\ufb4f](?:[\u0590-\u05ff\ufb1d-\ufb4f\s'\"\u05f3\u05f4]*"
                     r"[\u0590-\u05ff\ufb1d-\ufb4f])?")


def _cmap(fontname):
    if fontname not in _CMAPS:
        try:
            face = pdfmetrics.getFont(fontname).face
            have = set(face.charToGlyph.keys())
            at = getattr(face, "glyphPos", None)
            if at:
                # (3.1.0) a letter with an empty shape isn't there: a few fonts for one script (Greek, symbols) have the
                # others' letters so, and a book in them printed blank pages
                have -= {c for c, g in face.charToGlyph.items() if c < 0x2000 and g + 1 < len(at) and at[g] == at[g + 1] and
                         chr(c).isalnum()}
            _CMAPS[fontname] = have
        except Exception:
            _CMAPS[fontname] = set()
    return _CMAPS[fontname]


FALLBACK_NAMES = {}      # registered font name -> the name shown in the log ("Segoe UI Symbol", your fonts)
FALLBACK_STYLES = {}     # (3.1.0) registered name of a font for missing characters -> its (regular, bold, italic, bold italic)
FALLBACK_NOTES = {}      # registered name of one of your fonts for missing characters -> its notes (missing styles)
_BOLD_ITALIC_RE = re.compile(r"<(/?)(b|strong|i|em)\b[^>]*>", re.I)
_FONT_SIZE_RE = re.compile(r'<font\b[^>]*\bsize="([\d.]+)"')


def font_list(text):
    """"Noto Sans CJK SC, Segoe UI Symbol" -> the names, in order (commas, semicolons or new lines)."""
    out = []
    for w in re.split(r"[,;\n]+", text or ""):
        w = " ".join(w.split())
        if w and w not in out:
            out.append(w)
    return out


def user_fallbacks(s, log=print):
    """Your "Fonts for missing characters" (BF-009), in order, as registered regular font names. A font that
    can't be used is skipped with a WARNING (nothing is replaced by Times); a colour emoji font is kept for emoji
    pictures. Returns (names, colour fonts as (path, index, name))."""
    names, colour = [], []
    for fam in font_list(s.get("fallback_fonts")):
        notes = []
        files = bf_fonts.family_files(fam, s)
        if bf_fonts.colour_only(files.get("R")):
            colour.append((files["R"][0], int(files["R"][1]) if len(files["R"]) > 1 else 0, fam))
            continue
        r = resolve(fam, s, lambda m: (log if m.startswith(("WARNING", "Prepared")) else notes.append)(m),
                    or_times=False)
        if r is None:
            continue
        if files.get("R") and bf_emoji.colour_font(files["R"][0], files["R"][1] if len(files["R"]) > 1 else 0,
                                                   fam) is not None:
            colour.append((files["R"][0], int(files["R"][1]) if len(files["R"]) > 1 else 0, fam))
        FALLBACK_NAMES[r[0]] = fam
        FALLBACK_STYLES[r[0]] = tuple(r)
        FALLBACK_NOTES[r[0]] = notes
        if r[0] not in names:
            names.append(r[0])
    return names, colour


def fallback_setup(book, s, regular, log=print):
    """(your fonts for missing characters, the emoji Plan or None) for one PDF."""
    Coverage.lang = (getattr(book, "language", "") if book is not None else "") or bf_core.content_language(s) or ""
    fb_names, colour = user_fallbacks(s, log)
    plan = None
    mode = s.get("emoji_mode") or "Automatic"
    if not mode.startswith("One colour") and book is not None and any(
            bf_emoji.is_emoji(c) for t in bf_emoji.book_texts(book, s) if not t.isascii()
            for _a, _b, c in bf_emoji.clusters(t)):
        font = bf_emoji.find_colour_font(font_index(), colour)
        if font is None:
            log("Emoji: no colour emoji font was found on this computer, so emoji are drawn from fonts in one "
                "colour (joined emoji as their parts).")
        else:
            plan = bf_emoji.plan_for(book, s, font, Coverage(regular, fb_names).covered)
    return fb_names, plan


class DrawnWords:
    """(3.1.0) A line of words drawn straight on a page (the cover's title, subtitle, author and spine), every character in a
    font that has it, in the order it is read - as the book's own text. (They were drawn in the chosen font alone: a title in
    Russian, Chinese or Polish was a row of black boxes with the standard font.) A line that the chosen font has every
    letter of is drawn exactly as before."""

    def __init__(self, book, s, regular):
        self.fonts, self.emoji = fallback_setup(book, s, regular, lambda m: None)
        self.covs = {}

    def markup(self, text, font, size):
        """The words (markup) with the characters the font hasn't got in one that has them."""
        if font not in self.covs:
            self.covs[font] = Coverage(font, self.fonts, self.emoji)
        return self.covs[font].apply(text, size)

    def _simple(self, text, font):
        return self.markup(esc(text), font, 10) == esc(text) and not any(bf_script.needs(text))

    def para(self, text, font, size, align=TA_CENTER, leading=1.2):
        text = re.sub(" {2,}", lambda m: "\u00a0" * len(m.group(0)), text)      # (the space between title and author on the spine)
        return Paragraph(self.markup(esc(text), font, size),
                         ParagraphStyle("drawn", fontName=font, fontSize=size, leading=size * leading, alignment=align))

    def width(self, text, font, size):
        if self._simple(text, font):
            return pdfmetrics.stringWidth(text, font, size)
        p = self.para(text, font, size, TA_LEFT)
        p.wrap(1e5, 1e5)
        return max(p.getActualLineWidths0() or [0])

    def draw(self, canv, text, font, size, x, y, align="center", wide=0.0):
        """The words at x, y (their baseline). wide: the room they have; longer ones go on on lines below. Gives the baseline
        of the last line."""
        w = self.width(text, font, size)
        if self._simple(text, font) and (not wide or w <= wide):
            canv.setFont(font, size)
            {"left": canv.drawString, "right": canv.drawRightString}.get(align, canv.drawCentredString)(x, y, text)
            return y
        if not wide or w <= wide:
            wide = w + 1
        p = self.para(text, font, size, {"left": TA_LEFT, "right": TA_RIGHT}.get(align, TA_CENTER))
        _w, h = p.wrap(wide, 1e5)
        lines = p.blPara.lines
        up = getattr(lines[0] if getattr(p.blPara, "kind", 0) else p.blPara, "ascent", size)
        left = {"left": x, "right": x - wide}.get(align, x - wide / 2)
        p.drawOn(canv, left, y + up - h)
        return y - (len(lines) - 1) * p.style.leading


def fallback_report(covs, plan, fb_names, log=print):
    """The log lines about fonts for missing characters and emoji, after a PDF is made."""
    used = sorted({f for c in covs.values() for f in c.choice.values() if f})
    missing = set().union(*[c.missing for c in covs.values()]) if covs else set()
    if used:
        log("Some characters aren't in the chosen font, so they were drawn with: " +
            ", ".join(sorted({FALLBACK_NAMES.get(u) or u.split("_", 1)[1].rsplit("-", 1)[0] for u in used})))
        for u in used:
            if u in fb_names:
                for note in FALLBACK_NOTES.get(u, []):
                    log(note)
    if plan is not None and plan.used:
        if plan.pictures_all or plan.mode == "Colour pictures":      # (whole sentences - BF-002)
            log(f"Emoji: {len(plan.used)} different emoji drawn as colour pictures from {plan.font.name} (all of this "
                "book's emoji).")
        else:
            log(f"Emoji: {len(plan.used)} different emoji drawn as colour pictures from {plan.font.name} (some).")
    split = set().union(*[c.split for c in covs.values()]) if covs else set()
    if split:
        if plan is None:                  # (whole sentences, so each can be translated - BF-002)
            log(f"Note: {len(split)} joined emoji (e.g. {sorted(split)[0]}) are drawn as their separate parts.")
        else:
            log(f"Note: {len(split)} joined emoji (e.g. {sorted(split)[0]}) are drawn as their separate parts - the "
                "colour emoji font has no picture for them.")
    if missing:
        log(f"WARNING: {len(missing)} character(s) aren't in any installed font and may show as "
            "boxes: " + " ".join(sorted(missing))[:120])


class Coverage:
    """Which font draws each character: the chosen font when it has it, else your fonts for missing characters
    (in your order), else the computer's own fallback fonts; emoji may be drawn as pictures (bf_emoji)."""

    def __init__(self, regular, extra=(), emoji=None):
        self.regular = regular
        self.builtin = regular in BUILTIN_NAMES
        self.extra = list(extra)
        self.emoji = emoji
        self.choice = {}
        self.missing = set()
        self.split = set()          # joined emoji drawn as their parts
        self._fbs = None

    def _base_has(self, ch):
        if self.builtin:
            try:
                ch.encode("cp1252")
                return True
            except UnicodeEncodeError:
                return False
        return ord(ch) in _cmap(self.regular)

    def latin(self):
        """(3.1.0) Has the chosen font the plain letters and digits? (A font for one other script may not: then they are
        taken from a font that has them, like any other missing character.)"""
        if "_latin" not in self.__dict__:
            self._latin = self.builtin or all(self._base_has(c) for c in "aeinostrAEINOST0123456789")
        return self._latin

    lang = ""                    # the book's language (build_pdf): its best fonts are tried first

    def _fallbacks(self):
        if self._fbs is None:
            self._fbs = [f for f in self.extra if f != self.regular]
            idx = font_index()
            pref = FALLBACK_PREFER.get(Coverage.lang or "", ())
            for fam, *files in sorted(FALLBACKS, key=lambda e: e[0] not in pref):
                if files[0] not in idx:
                    continue
                tag = "BFfb_" + re.sub(r"\W", "", fam)
                try:
                    names = [_ttf(f"{tag}-{suf}", idx[f]) if f and f in idx else None
                             for f, suf in zip(files, ("R", "B", "I", "BI"))]
                except Exception:
                    continue
                r = names[0]
                if not r:
                    continue
                registerFontFamily(r, normal=r, bold=names[1] or r, italic=names[2] or r,
                                   boldItalic=names[3] or names[2] or names[1] or r)
                FALLBACK_STYLES[r] = (r, names[1] or r, names[2] or r, names[3] or names[2] or names[1] or r)
                FALLBACK_NAMES.setdefault(r, fam)
                if r not in self._fbs:
                    self._fbs.append(r)
        return self._fbs

    def font_for(self, ch):
        """None = base font is fine; otherwise the name of a fallback font."""
        if ch in self.choice:
            return self.choice[ch]
        res = None
        if not (ch.isspace() or self._base_has(ch)):
            res = next((f for f in self._fallbacks() if ord(ch) in _cmap(f)), None)
            if res is None:
                self.missing.add(ch)
        self.choice[ch] = res
        return res

    def _own_look(self):
        """(3.1.0) Is the chosen font itself bold, italic? (a chapter title's, a quotation's)"""
        if "_look" not in self.__dict__:
            try:
                self._look = tuple(bool(v) for v in ps2tt(self.regular)[1:3])
            except Exception:                       # (a font of no family)
                self._look = (False, False)
        return self._look

    def _styled(self, font, text, bold=False, italic=False):
        """(3.1.0) The bold / italic of a font for missing characters, for words that are bold or italic: they were always
        printed upright and light (a Russian or Polish book in the standard font lost its italics)."""
        b, i = self._own_look()
        v = FALLBACK_STYLES.get(font, (font,) * 4)[(1 if b or bold else 0) + (2 if i or italic else 0)]
        return v if v == font or all(ch.isspace() or ord(ch) in _cmap(v) for ch in text) else font

    def whole(self, text):
        """(3.1.0) One font for a few letters drawn straight on the page (a drop cap, a page number): the chosen font when it
        has them all, else the first one that does. The big letter was a black box, or nothing, in a font without it."""
        need = [ch for ch in text if not ch.isspace()]
        if all(self._base_has(ch) for ch in need):
            return self.regular
        for f in self._fallbacks():
            if all(ord(ch) in _cmap(f) for ch in need):
                return self._styled(f, text)
        try:
            text.encode("cp1252")
            return "Times-Roman"
        except UnicodeEncodeError:
            return self.regular

    def covered(self, ch):
        """Whether some font can draw ch (without noting it as missing)."""
        return ch.isspace() or self._base_has(ch) or any(ord(ch) in _cmap(f) for f in self._fallbacks())

    @staticmethod
    def _rtl(part):
        """PDF text is drawn left to right, so Hebrew runs are reversed (keeping vowel points) - only without
        right-to-left support (bf_script: with it, each paragraph is put in reading order as a whole)."""
        if bf_script.BIDI:
            return part

        def flip(m):
            clusters = []
            for ch in m.group(0):
                if clusters and unicodedata.combining(ch):
                    clusters[-1] += ch
                else:
                    clusters.append(ch)
            return "".join(reversed(clusters))
        return RTL_RUN.sub(flip, part)

    def _runs(self, part, out, bold=0, italic=0):
        runs, cur, buf = [], None, []
        prev = ""
        for ch in part:
            if ch in "\u200c\u200d" and prev and bf_script.COMPLEX.match(prev):
                buf.append(ch)              # (a joiner / non-joiner in Indic or Arabic text: it changes the shapes)
                continue
            if ch in bf_emoji.JOINERS or "\U000e0020" <= ch <= "\U000e007f":
                continue                    # (a joiner or emoji mark outside an emoji: nothing to draw)
            prev = ch
            if ch == " " or (cur is not None and unicodedata.category(ch)[0] in "MPN" and ord(ch) in _cmap(cur)):
                # a vowel sign or mark stays in its letter's font (for shaping), and so do the punctuation and
                # digits right after letters drawn with a font for missing characters (Hindi, Arabic...)
                f = cur
            else:
                f = self.font_for(ch)
            if f != cur:
                if buf:
                    runs.append((cur, "".join(buf)))
                cur, buf = f, []
            buf.append(ch)
        if buf:
            runs.append((cur, "".join(buf)))
        for f, txt in runs:
            out.append(f'<font face="{self._styled(f, txt, bold, italic)}">{txt}</font>' if f else txt)

    def apply(self, markup, size=None):
        """Markup with every character in a font that has it. size: the paragraph's font size, for emoji
        pictures (none without it)."""
        if markup.isascii() and self.latin():
            return markup
        out = []
        sizes = [size]
        look = {"b": 0, "i": 0}                             # (3.1.0: inside how many <b> / <i>)
        for part in re.split(r"(<[^>]+>|&#?\w+;)", markup):
            if not part or part[0] in "<&" or part.isascii() and self.latin():
                if part.startswith("<font"):
                    m = _FONT_SIZE_RE.match(part)
                    sizes.append(float(m.group(1)) if m else sizes[-1])
                elif part.startswith("</font") and len(sizes) > 1:
                    sizes.pop()
                elif part[:1] == "<" and (m := _BOLD_ITALIC_RE.match(part)):
                    k = "b" if m.group(2).lower() in ("b", "strong") else "i"
                    look[k] = max(0, look[k] + (-1 if m.group(1) else 1))
                out.append(part)
                continue
            part = self._rtl(part)
            last = 0
            for a, b, cl in bf_emoji.clusters(part):
                pic = None
                if self.emoji is not None and sizes[-1]:
                    pic = self.emoji.markup(cl, sizes[-1], self.covered)
                if pic is None and not any(ch in bf_emoji.JOINERS or bf_emoji.TAG_RE.match(ch) for ch in cl):
                    continue                            # (an ordinary character, drawn below with its text)
                self._runs(part[last:a], out, look["b"], look["i"])
                if pic is not None:
                    out.append(pic)
                else:                                   # drawn from a font: without joiners, emoji marks or tags
                    if bf_emoji.is_sequence(cl) and bf_emoji.is_emoji(cl):
                        self.split.add(cl)
                    self._runs(bf_emoji.glyph_text(cl), out, look["b"], look["i"])
                last = b
            self._runs(part[last:], out, look["b"], look["i"])
        return "".join(out)


# --------------------------------------------------------------------------
# Text helpers
# --------------------------------------------------------------------------
SMALL = {"a", "an", "the", "and", "but", "or", "nor", "for", "of", "in", "on",
         "at", "to", "by", "with", "from", "as", "into", "over", "upon"}
ONES = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
        "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
        "Seventeen", "Eighteen", "Nineteen"]
TENS = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]


def words(n):
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("-" + ONES[n % 10] if n % 10 else "")
    if n < 1000:
        return ONES[n // 100] + " Hundred" + (" " + words(n % 100) if n % 100 else "")
    return str(n)


def roman(n):
    vals = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
            (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    out = ""
    for v, r in vals:
        while n >= v:
            out += r
            n -= v
    return out


ROMAN_RE = re.compile(r"M{0,4}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})")
# Words in front of a chapter / part number ("Chapter iii" -> "Chapter III"); after them a Roman numeral is
# written in capitals, also one that is a word ("Chapter LI" = 51) - but not (2.2.0) a word of ROMAN_WORDS worth
# 500 or more, which is no likely chapter number ("Chapter Mix", "Part Di"); written in capitals in a title that
# isn't all capitals it is kept as written ("Book MIX").
NUMBER_WORDS = {"chapter", "chap", "part", "book", "volume", "vol", "section", "canto", "stave", "letter", "act",
                "scene", "appendix", "no"}
# Capital words that are also valid Roman numerals but are more often words or names ("THE MIX" -> "The Mix"):
# kept as words unless a number word stands in front of them.
ROMAN_WORDS = {"MIX", "MI", "DI", "LI", "DIX", "LIV", "DIV", "CIV"}


def roman_value(up):
    """The number a valid Roman numeral in capitals stands for ("MIX" -> 1009)."""
    vals = {"M": 1000, "D": 500, "C": 100, "L": 50, "X": 10, "V": 5, "I": 1}
    total = 0
    for i, ch in enumerate(up):
        v = vals[ch]
        total += -v if i + 1 < len(up) and vals[up[i + 1]] > v else v
    return total


def _roman_word(word, prev):
    """Whether a run of letters from the original title is a Roman numeral to keep in capitals: a valid numeral
    of two or more letters ("III", "XIV"; one letter comes out a capital anyway) that is in capitals in the
    title or follows a number word ("chapter iii"); see ROMAN_WORDS."""
    up = word.upper()
    if len(word) < 2 or not ROMAN_RE.fullmatch(up):
        return False
    if prev in NUMBER_WORDS:
        return up not in ROMAN_WORDS or roman_value(up) < 500     # (2.2.0: "Chapter Mix", not "Chapter MIX")
    return word.isupper() and up not in ROMAN_WORDS


def _cap_first(p):
    """One word (lower case) with its first letter in capitals, in any alphabet ("Ángel", "Глава", not "áNgel",
    "глава"). A word that starts with a digit as before ("1A", "3D") - except an ordinal: "1st", "22nd" (not "1St")."""
    if re.match(r"\W*\d", p):
        if re.fullmatch(r"\W*\d+(?:st|nd|rd|th)\W*", p):
            return p
        return re.sub(r"^([^A-Za-z]*)([a-z])", lambda m: m.group(1) + m.group(2).upper(), p)
    return re.sub(r"^(\W*)([^\W\d_])", lambda m: m.group(1) + m.group(2).upper(), p)


# Words with a full stop that never end a part of a title ("Mr. and Mrs. Smith", "St. of the City").
ABBREVIATIONS = {"mr", "mrs", "ms", "dr", "st", "jr", "sr", "mt", "vs", "no", "vol", "ch", "pt", "ft", "co", "etc",
                 "prof", "rev", "gen", "capt", "lt", "sgt", "fr", "messrs", "mme", "mlle"}
_DASHES = ("\u2014", "\u2013", "-")


def _segments_start(words_):
    """For each word of a title: whether it starts a new part of it, after ":", "?", "!", a dash standing alone or
    ending the word before ("Part II \u2014 the House", "III\u2014the"), or a full stop after a number or a word
    that isn't an abbreviation ("III. the Stair", "12. the sea"; not "Mr. and Mrs.")."""
    starts, prev = [], ""
    for w in words_:
        start = False
        p = prev.rstrip(")]\"'\u2019\u201d")
        if p.endswith((":", "?", "!")) or p in _DASHES or (len(p) > 1 and p.endswith(_DASHES[:2])):
            start = True
        elif p.endswith("."):
            core = re.sub(r"[^\w]", "", p).lower()
            if core.isdigit() or ROMAN_RE.fullmatch(core.upper() or "-") or \
                    (len(core) >= 2 and core not in ABBREVIATIONS and not core.isdigit()):
                start = True
        starts.append(start)
        if w:
            prev = w
    return starts


def _keep_as_written(w):
    """A word written with capitals inside it or all in capitals, in a title that isn't all in capitals:
    an acronym or a name to keep as it is ("NASA", "FBI", "McDonald's", "O'Neill", "iPhone")."""
    letters = [c for c in w if c.isalpha()]
    if len(letters) < 2:
        return False
    return any(c.isupper() for c in letters[1:])


def title_case(t):
    """Title Case: every word capitalised except the small words (SMALL) inside a part of the title; Roman
    numerals stay in capitals. (2.2.0) The first word after ":", a dash, "?", "!" or a numbered full stop starts
    a new part and is capitalised ("Chapter 1: The Keeper's Bargain", not "the"); in a title that isn't all in
    capitals, words already written with capitals inside them are kept ("NASA", "McDonald's", "iPhone")."""
    ws = t.split(" ")
    starts = _segments_start(ws)
    seg, segs = 0, []
    for i in range(len(ws)):
        seg += 1 if starts[i] else 0
        segs.append(seg)
    mixed_seg = {g: any(c.islower() for i, w in enumerate(ws) if segs[i] == g for c in w) for g in set(segs)}
    out = []
    prev = ""
    first = True                                       # (the first word with letters in the title or a part)
    for i, w in enumerate(ws):
        lw = w.lower()
        if starts[i]:
            first = True
        if mixed_seg[segs[i]] and _keep_as_written(w):
            out.append(w)
            prev = lw.strip("([\"'\u2018\u201c.,:;!?)]\u2019\u201d")
            first = first and not any(c.isalpha() for c in w)
            continue
        if not first and lw.strip("([\"'\u2018\u201c") in SMALL:
            out.append(lw)
            prev = lw.strip("([\"'\u2018\u201c.,:;!?)]\u2019\u201d")
            continue
        parts = lw.split("-")
        parts = [_cap_first(p) for p in parts]
        res = "-".join(parts)
        # Roman numerals stay in capitals ("CHAPTER III" -> "Chapter III", not "Chapter Iii")
        orig = re.findall(r"[A-Za-z]+", w)
        found = list(re.finditer(r"[A-Za-z]+", res))
        if len(orig) == len(found):
            for k in range(len(found) - 1, -1, -1):
                if _roman_word(orig[k], prev if k == 0 else orig[k - 1].lower()):
                    m = found[k]
                    res = res[:m.start()] + m.group(0).upper() + res[m.end():]
        # a dash inside the word starts a new part too ("III\u2014The Storm")
        res = re.sub(r"([\u2014\u2013])(\W*)([^\W\d_])", lambda m: m.group(1) + m.group(2) + m.group(3).upper(), res)
        out.append(res)
        prev = lw.strip("([\"'\u2018\u201c.,:;!?)]\u2019\u201d")
        if any(c.isalpha() for c in w):
            first = False
    return " ".join(out)


def apply_case(t, mode):
    if mode == "Title Case":
        return title_case(t)
    if mode == "UPPERCASE":
        return t.upper()
    return t


LABELISH = re.compile(r"^\s*(chapter|chap\.|part|book|section|canto|stave|letter|act|"
                      r"prologue|epilogue|[ivxlcdm]+\.?\s|\d+\.?\s)", re.I)


def auto_label(style, n, lang=None):
    """The chapter number line. lang: the book's chosen non-English language (bf_core.label_language) - its own
    word ("Глава 1", "第1章"); "Chapter One" is then written with the language's own numerals (第一章, अध्याय १) or,
    where BookForge has none (Spanish, Russian...), with digits."""
    if lang in bf_core.CHAPTER_LABELS:
        fmt = bf_core.CHAPTER_LABELS[lang]
        if style == "Chapter 1":
            return fmt.format(n=n)
        if style == "Chapter One":
            return fmt.format(n=bf_core.native_number(n, lang))
        if style == "CHAPTER I":
            return fmt.format(n=roman(n)).upper()
    return {"Chapter 1": f"Chapter {n}", "Chapter One": f"Chapter {words(n)}",
            "CHAPTER I": f"CHAPTER {roman(n)}", "1": str(n), "I": roman(n)}.get(style, "")


# --------------------------------------------------------------------------
# Flowables
# --------------------------------------------------------------------------
class Marker(Flowable):
    """Zero-size flowable that runs a callback while the page is laid out."""

    def __init__(self, fn):
        Flowable.__init__(self)
        self.fn = fn
        self.width = self.height = 0

    def wrap(self, aw, ah):
        return 0, 0

    def draw(self):
        self.fn(self.canv, self.canv._doctemplate)


class FootnoteRef(Flowable):
    """Footnotes at the bottom of the page (Phase 9): the notes of the paragraph before it (Word and PDF sources -
    Block.note), printed at the foot of the page that paragraph ends on. It takes no room in the text: it raises
    the bottom of the page's text area by the notes' height, and BookDoc draws them there when the page is done.
    When the page has no room left for them, they go to the foot of the next page."""
    _ZEROSIZE = True

    def __init__(self, notes):
        Flowable.__init__(self)
        self.notes = list(notes)
        self.width = self.height = 0

    def wrap(self, aw, ah):
        return 0, 0

    def frameAction(self, frame):
        self.canv._doctemplate.place_notes(frame, self.notes)

    def draw(self):
        pass


FN_SEP = 9.0                           # the space for the short rule above a page's footnotes (pt)
FN_PLACES = ("Bottom of the page", "After their paragraph")


class FootnoteFlush(Flowable):
    """Footnotes still waiting for room (FootnoteRef) are printed before what follows: at the end of a chapter that
    starts a new page, and after the last chapter - on one more page when the last one has no room for them."""
    _ZEROSIZE = True

    def __init__(self):
        Flowable.__init__(self)
        self.width = self.height = 0

    def wrap(self, aw, ah):
        doc = getattr(getattr(self, "canv", None), "_doctemplate", None)
        top = getattr(getattr(self, "_frame", None), "_atTop", 0)      # (an empty page: the notes go on as they are)
        if doc is not None and doc.bf.get("fn_next") and doc.zone_fn is None and not top:
            return 0, ah + 1                   # (doesn't fit: the next page begins, with the notes at its foot)
        # (2.5.0) Nothing to print: it always fits. The space after a chapter's last paragraph can end a little
        # below the text area's bottom (a paragraph ending within its space after of the bottom); ReportLab then
        # finds no room even for nothing, and the chapter's page break came after an empty page. Its height takes
        # back what the space went past, so it stays on the page.
        return 0, min(0.0, ah)

    def draw(self):
        pass


class Anchor(Marker):
    def __init__(self, key, outline, olevel, toc_text=None, toc_level=0, title="", opener=False,
                 body_start=False, uid=None, part=False):
        Marker.__init__(self, self._run)
        self.key, self.outline, self.olevel = key, outline, olevel
        self.toc_text, self.toc_level, self.title = toc_text, toc_level, title
        self.opener, self.body_start, self.uid = opener, body_start, uid
        self.part = part                    # (2.5.0) a part's heading: its title is the pages' {part}

    def _run(self, canv, doc):
        p = canv.getPageNumber()
        if self.body_start and doc.bf.get("body_start") is None:
            doc.bf["body_start"] = p
        if self.opener:
            doc.bf["opener"][p] = True
            doc.bf["cur"] = self.title
        if self.part:
            doc.bf["part"] = self.title             # (2.5.0) {part} in the page designs
        doc.bf.setdefault("anchors", {})[self.key] = p      # where each chapter starts (for the preview)
        doc.bf["cur_uid"] = self.uid or "#" + self.key      # (2.5.0) Single pages: the section the next pages are in
        canv.bookmarkPage(self.key)
        canv.addOutlineEntry(bf_core.no_halves(self.outline or ""), self.key, level=self.olevel, closed=True)


class Rule(Flowable):
    def __init__(self, width, thickness=0.6, space=6, diamond=False, align=TA_CENTER):
        Flowable.__init__(self)
        self.w, self.t, self.space, self.diamond, self.align = width, thickness, space, diamond, align

    def wrap(self, aw, ah):
        self.aw = aw
        return aw, self.space * 2

    def draw(self):
        c = self.canv
        w = self.w
        x0 = 0 if self.align == TA_LEFT else (self.aw - w) if self.align == TA_RIGHT else (self.aw - w) / 2
        cx = x0 + w / 2                 # the diamond sits in the middle of the line
        y = self.space
        c.setStrokeColor(black)
        c.setLineWidth(self.t)
        if self.diamond:
            g = 4
            c.line(x0, y, cx - g * 2, y)
            c.line(cx + g * 2, y, x0 + w, y)
            p = c.beginPath()
            p.moveTo(cx, y + g)
            p.lineTo(cx + g, y)
            p.lineTo(cx, y - g)
            p.lineTo(cx - g, y)
            p.close()
            c.setFillColor(black)
            c.drawPath(p, fill=1, stroke=0)
        else:
            c.line(x0, y, x0 + w, y)


class Gap(Flowable):
    """Space after something (a picture, a dedication line, a block of notes). At the bottom of a page it takes
    only the room that is left there, and none at the top of a page. A plain Spacer that doesn't fit below the
    last line moves to the top of the next page on its own; when a new page follows (the next chapter, the
    contents, an own-page picture...) that page is left with nothing on it - an unwanted blank page in the book
    and on the printing sheets. Where it fits, it takes exactly the room a Spacer takes."""

    def __init__(self, width, height):
        Flowable.__init__(self)
        self.width, self.height = width, height

    def wrap(self, aw, ah):                 # (only used when something measures it)
        return self.width, max(0.0, min(self.height, ah))

    def draw(self):                         # (beside a picture it is drawn like any other part: nothing to draw. It
        pass                                # stopped the whole book: an author's note after "Text beside it")

    def frameAction(self, frame):           # placed by the frame itself: it can never move to another page
        if not frame._atTop:
            frame._y -= min(self.height, max(0.0, frame._y - frame._y1p))
            if frame._oASpace:
                frame._prevASpace = 0      # (as after a Spacer)


class KeepTop(Spacer):
    """Space above a chapter title. It takes exactly the room a Spacer takes, but it remembers whether it
    started a page, so AtTopAgain (right after it) can keep the page counted as "at the top": a title kept
    with a long first paragraph is then not pushed on to the next page, which used to leave an empty page."""

    def wrap(self, aw, ah):
        f = getattr(self, "_frame", None)
        self.was_top = bool(f is not None and getattr(f, "_atTop", 0))
        return Spacer.wrap(self, aw, ah)


class AtTopAgain(Flowable):
    """Follows a KeepTop. When the space started a page, the page still counts as "at the top", and the space
    above the next line (which ReportLab leaves out at the top of a page) is added here, so every line stays
    exactly where it was."""

    def __init__(self, space):
        Flowable.__init__(self)
        self.space, self.extra = space, 0.0

    def frameAction(self, frame):
        if getattr(self.space, "was_top", False) and not frame._atTop:
            frame._y -= min(self.extra, max(0.0, frame._y - frame._y1p))
            frame._atTop = 1


TITLE_ALIGN = {"Centered": TA_CENTER, "Left": TA_LEFT, "Right": TA_RIGHT}


def _num(v, default, lo, hi):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return default
    if x != x or x in (float("inf"), float("-inf")):
        return default
    return max(lo, min(hi, x))


def title_layout(s):
    """The title alignment and position settings, checked: an unknown or unusable value means its default
    (the defaults print every title where versions before 1.8.0 did)."""
    al = lambda k: TITLE_ALIGN.get(s.get(k), TA_CENTER)        # noqa: E731
    size = lambda k: (lambda v: 0.0 if v < 6 else v)(_num(s.get(k), 0.0, 0.0, 144.0))   # noqa: E731
    return {"tp_align": al("tp_align"), "tp_pos": _num(s.get("tp_pos"), 20.0, 0.0, 90.0),
            "tp_title_size": size("tp_title_size"), "ch_align": al("ch_align"), "part_align": al("part_align"),
            "part_pos": _num(s.get("part_pos"), 30.0, 0.0, 90.0), "part_size": size("part_size"),
            "sink": _num(s.get("chapter_sink"), 0.0, 0.0, 12.0)}


def _block_height(flowables, width, height):
    """How tall a run of flowables is on the page (their own spacing included)."""
    total = 0.0
    for i, f in enumerate(flowables):
        _w, h = f.wrap(width, height)
        total += h + (f.getSpaceBefore() if i else 0) + f.getSpaceAfter()
    return total


DROP_RE = re.compile(r"^((?:<[^>]+>)*)((?:&\w+;|['\"\u2018\u201c\u201e\u00ab(\u00bf\u00a1])*)(\w)")

# How far the letters that reach below their baseline go, in thousandths of the type size, for the PDF's own
# fonts (from their Adobe metrics; letters going less than 40 below are left out: their round overshoot stays
# inside the drop cap's space). Fonts from files are measured from the file itself (_glyph_bottom).
_STD_BELOW = {
    "Times-Roman": "Q178 g218 j218 p217 q217 y218 \u00c7215 \u00e7215 \u00d880 \u00f8112 \u00fd218 \u00fe217 \u00ff218 \u0192189",
    "Times-Bold": "Q176 J96 g206 j203 p205 q205 y205 \u00c7218 \u00e7218 \u00d874 \u00f892 \u00fd205 \u00fe205 \u00ff205 \u0192155",
    "Times-Italic": "Q182 f207 g206 j207 p205 q209 y206 z81 \u00c7217 \u00e7217 \u00d8105 \u00f8135 \u00df207 \u00fd206 "
                    "\u00fe205 \u00ff206 \u017e81 \u0192182",
    "Times-BoldItalic": "Q208 J99 f205 g203 j207 p205 q205 y205 z78 \u00c7218 \u00e7218 \u00d8125 \u00f8119 \u00df200 "
                        "\u00fd205 \u00fe205 \u00ff205 \u017e78 \u0192156",
    "Helvetica": "Q56 g220 j210 p207 q207 y214 \u00c7225 \u00e7225 \u00fd214 \u00fe207 \u00ff214 \u0192207",
    "Helvetica-Bold": "Q52 g217 j214 p207 q207 y214 \u00c7228 \u00e7228 \u00fd214 \u00fe208 \u00ff214 \u0192210",
    "Courier": "Q138 g157 j157 p157 q157 y157 \u00c7151 \u00e7151 \u00d880 \u00f880 \u00fd157 \u00fe157 \u00ff157 "
               "\u015e151 \u015f151 \u0192143",
    "Courier-Bold": "Q138 g146 j146 p142 q142 y142 \u00c7206 \u00e7206 \u00fd142 \u00fe142 \u00ff142 \u015e206 "
                    "\u015f206 \u0192131",
}
for _k, _v in (("Helvetica-Oblique", "Helvetica"), ("Helvetica-BoldOblique", "Helvetica-Bold"),
               ("Courier-Oblique", "Courier"), ("Courier-BoldOblique", "Courier-Bold")):
    _STD_BELOW[_k] = _STD_BELOW[_v]
_STD_BELOW = {k: {w[0]: int(w[1:]) / 1000.0 for w in v.split()} for k, v in _STD_BELOW.items()}
_GLYPH_BOTTOMS = {}


def _glyph_bottom(font_name, ch):
    """How far the letter ch reaches below its baseline in font_name, as a fraction of the type size (0 when it
    doesn't, or when the font can't be measured)."""
    key = (font_name, ch)
    if key in _GLYPH_BOTTOMS:
        return _GLYPH_BOTTOMS[key]
    out = 0.0
    try:
        if font_name in _STD_BELOW:
            out = _STD_BELOW[font_name].get(ch, 0.0)
        else:
            face = pdfmetrics.getFont(font_name).face
            path = getattr(face, "filename", None)
            if path and os.path.isfile(path):
                from fontTools.ttLib import TTFont as _FT, TTCollection
                from fontTools.pens.boundsPen import BoundsPen
                if getattr(face, "numSubfonts", 0):
                    full = getattr(face, "fullName", b"")
                    full = full.decode("utf-8", "replace") if isinstance(full, bytes) else str(full or "")
                    fonts = TTCollection(path, lazy=True).fonts
                    ft = next((f for f in fonts if f["name"].getDebugName(4) == full), fonts[0])
                else:
                    ft = _FT(path, lazy=True)
                g = ft.getBestCmap().get(ord(ch))
                if g:
                    gs = ft.getGlyphSet()
                    pen = BoundsPen(gs)
                    gs[g].draw(pen)
                    if pen.bounds:
                        out = max(0.0, -pen.bounds[1] / float(ft["head"].unitsPerEm))
    except Exception:
        out = 0.0
    _GLYPH_BOTTOMS[key] = out
    return out



class TextBeside(ImageAndFlowables):
    """A drop cap or a picture with text beside it. When such text goes on to the next page, ReportLab works out again which lines
    are beside the letter: with taller lines among them (a bigger word) it could find room for one more, the part was then higher
    than the page had room for, and the whole book stopped. The part on this page keeps the lines it was measured with."""
    _kept = None

    def split(self, availWidth, availHeight):
        parts = ImageAndFlowables.split(self, availWidth, availHeight)
        if parts and isinstance(parts[0], ImageAndFlowables) and len(parts) > 1:
            first, beside = parts[0], len(self._C0)
            first.__class__ = TextBeside
            first._kept = (availWidth, first._content[:beside], first._content[beside:], self._aH)
        return parts

    def wrap(self, availWidth, availHeight):
        w, h = ImageAndFlowables.wrap(self, availWidth, availHeight)
        if self._kept is not None and abs(self._kept[0] - availWidth) < 1e-6 and self._iW > 1e-6:
            from reportlab.platypus.flowables import _listWrapOn
            _w, self._C0, self._C1, self._aH = self._kept
            for f in self._C0:
                f.wrapOn(self.canv, self._iW, 0xfffffff)
            self.height = h = self._aH + (_listWrapOn(self._C1, availWidth, self.canv)[1] if self._C1 else 0)
        return w, h


class DropLetter(Flowable):
    """A big initial spanning `lines` lines of text (used with ImageAndFlowables).

    quote_mode: how an opening quotation mark is handled
      "hang"  - quote hangs in the margin so the letter lines up with the text
      "small" - quote at text size just before the big letter
      "big"   - quote is drawn as large as the letter
    """

    def __init__(self, letter, font, body_size, lead, lines=2, quote="", quote_mode="hang", qfont=None):
        Flowable.__init__(self)
        from reportlab.pdfbase.pdfmetrics import stringWidth
        cap = 0.86 if bf_script.CJK.match(letter) else 0.7      # (3.1.0: a Chinese or Japanese character is taller)
        lines = max(2, int(lines))
        self.size = (lead * (lines - 1) + body_size * cap) / cap
        self.letter, self.font, self.lead, self.body, self.lines = letter, font, lead, body_size, lines
        self.quote, self.mode, self.qfont = quote, quote_mode, qfont or font
        if quote and quote_mode == "big":
            self.letter = quote + letter
            self.quote = ""
        self.lw = stringWidth(self.letter, font, self.size)
        self.qsize = body_size if quote_mode == "small" else self.size * 0.6
        self.qw = stringWidth(self.quote, self.qfont, self.qsize) if self.quote else 0
        self.width = self.lw + (self.qw + 1 if self.quote and quote_mode == "small" else 0)
        self.height = lead * lines - (lead - body_size) * 0.5
        # A letter with a tail below its baseline (Q, J, g, Ç... in many fonts) reached into the line under the
        # drop cap - or into the next paragraph when the paragraph is shorter than the drop cap. Its space now
        # goes down to the bottom of the tail (with a little air), so the text goes round it. A letter that
        # stays on its baseline (the round overshoot of O, C, S included) keeps exactly the old space.
        base = self.height - body_size * 0.95 - lead * (lines - 1)
        below = max(_glyph_bottom(font, c) for c in self.letter) * self.size
        if below - base > body_size * 0.1:
            self.height += below - base + body_size * 0.2

    def wrap(self, aw, ah):
        return self.width, self.height

    def _restrictSize(self, aw, ah):
        return self.width, self.height

    def _unRestrictSize(self):
        # ImageAndFlowables calls this when the paragraph is laid out again (e.g. moved to the next page);
        # the letter never shrinks, so there is nothing to undo. Without it those books failed to build.
        pass

    def draw(self):
        c = self.canv
        c.setFillColor(black)
        base = self.height - self.body * 0.95 - self.lead * (self.lines - 1)
        x = 0
        if self.quote:
            top = base + self.size * 0.7
            c.setFont(self.qfont, self.qsize)
            if self.mode == "small":
                c.drawString(0, self.height - self.body * 0.95, self.quote)
                x = self.qw + 1
            else:                           # hang in the margin, top-aligned with the letter
                room = c.absolutePosition(0, 0)[0] - 4         # (a narrow margin: smaller, or it is cut off at the paper's edge)
                k = min(1.0, max(0.2, room / (self.qw + 1)))
                if k < 1:
                    c.setFont(self.qfont, self.qsize * k)
                c.drawString(-(self.qw + 1) * k, top - self.qsize * k * 0.7, self.quote)
        c.setFont(self.font, self.size)
        c.drawString(x, base, self.letter)


def _bigger_text(markup, size):
    """True if the markup sets some words bigger than `size` points (font size="14" or size="130%")."""
    for v in re.findall(r'<font\b[^>]*\bsize="([^"]+)"', markup):
        try:
            n = size * float(v[:-1]) / 100 if v.endswith("%") else float(v)
        except ValueError:
            continue
        if n > size * 1.05:
            return True
    return False


class PagePicture(Flowable):
    """A picture on a page of its own, centred in the text area - or, with full=True, covering the
    whole page edge to edge (no page number or running head is printed on that page).
    It takes the whole frame, so whatever follows starts on the next page."""

    def __init__(self, data, pct=0, align="", full=False, words=None):
        Flowable.__init__(self)
        self.words = words                     # (3.0) the picture's block, when words are printed on it
        self.data, self.pct, self.align, self.full = data, int(pct or 0), align or "center", full
        self.iw, self.ih = ImageReader(io.BytesIO(data)).getSize()

    def wrap(self, aw, ah):
        self.aw, self.ah = aw, ah
        return aw, ah - 0.5 if ah > 20 else 1e5      # (3.0: never in the last half point of a full page)

    def split(self, aw, ah):
        return []

    def drawOn(self, canvas, x, y, _sW=0):
        import bf_pictures
        from bf_pictures import fit_box
        doc = canvas._doctemplate
        p = canvas.getPageNumber()
        if getattr(self, "_bf_b", None) is not None:
            note_place(canvas, x, y, self.aw, self.ah, ("pic", self._bf_b))
        canvas.saveState()
        if self.full:
            pw, ph = doc.pagesize
            bx, by, bw, bh = fit_box(self.iw, self.ih, 0, 0, pw, ph, fill=True)
            path = canvas.beginPath()
            path.rect(0, 0, pw, ph)
            canvas.clipPath(path, stroke=0, fill=0)
            doc.bf.setdefault("fullpage", {})[p] = True
        else:
            area = getattr(doc, "_bf_text_area", None)
            if area is not None and getattr(doc.frame, "role", "full") != "full":
                # BF-004: a picture on a page of its own takes the whole text area, so that page has no number
                # (and no number zone); what follows starts on the next page (EndPicturePage)
                doc._zone_drop_number(p)
                x, y, self.aw, self.ah = area(p)
            doc._bf_pic_page = p
            top = y + self.ah
            bx, by, bw, bh = fit_box(self.iw, self.ih, x, top - self.ah, self.aw, self.ah - 1, fill=False)
            if self.pct:
                k = min(self.aw * self.pct / 100 / self.iw, (self.ah - 1) / self.ih)
                bw, bh = self.iw * k, self.ih * k
                by = top - self.ah + (self.ah - bh) / 2
            bx = {"left": x, "right": x + self.aw - bw}.get(self.align, x + (self.aw - bw) / 2)
            doc.bf.setdefault("plate", {})[p] = True
        bf_pictures.draw(canvas, self.data, bx, by, bw, bh)
        if self.words is not None:             # (3.0)
            import bf_picflow
            bf_picflow.draw_words(canvas, doc, self.words, *((0, 0) + doc.pagesize if self.full else (bx, by, bw, bh)))
        canvas.restoreState()


class NewPageBefore(ActionFlowable):
    """(2.5.0) "Start a new page before this paragraph" (Block.page_before): a new page, unless nothing has been
    printed on this page yet (as PageForPicture)."""

    def __init__(self):
        ActionFlowable.__init__(self, ("pageBreak",))

    def apply(self, doc):
        if doc.bf["content"].get(doc.page):
            doc.bf.setdefault("page_before", []).append(doc.page + 1)
            doc.handle_pageBreak()


class PageForPicture(ActionFlowable):
    """Before a picture on a page of its own: a new page - unless nothing has been printed on this page yet
    (a chapter that starts with the picture), then the picture takes this page, from its top. ReportLab's
    PageBreakIfNotEmpty counted a chapter's invisible marks (its contents link, the space of "Drop chapter start
    down") as something on the page and broke anyway, which left an empty page before the picture."""

    def __init__(self):
        ActionFlowable.__init__(self, ("pageBreak",))

    def apply(self, doc):
        if doc.bf["content"].get(doc.page):
            doc.handle_pageBreak()
        else:
            doc.frame._reset()


def picture_flowables(b, fw, fh):
    """The flowables for a picture block (see Block.img_width / img_place / align)."""
    from bf_pictures import finish, look, picture_scale
    data = finish(b)                       # (an animated picture prints one frame that shows something; 3.0: its looks)
    if b.img_place in ("page", "full"):
        pic = PagePicture(data, b.img_width, b.align, full=b.img_place == "full", words=b if look(b, "words") else None)
        pic._bf_b = b
        return [PageForPicture(), pic]
    if b.img_place:                        # (3.0: one of the new types where it can't be used)
        import bf_picflow
        return bf_picflow.plain(b, fw, fh, fw, fh)
    ir = ImageReader(io.BytesIO(data))
    iw, ih = ir.getSize()
    k = picture_scale(iw, ih, int(b.img_width or 0), "", fw, fh, fw, fh)
    import bf_picflow
    img = bf_picflow.BookPicture(data, iw * k, ih * k)
    img.hAlign = {"left": "LEFT", "right": "RIGHT"}.get(b.align, "CENTER")
    img._bf_b = b                          # (3.0: for the live page)
    return [Spacer(1, 6), img, Gap(1, 8)]


class WriteLines(Flowable):
    def __init__(self, gap):
        Flowable.__init__(self)
        self.gap = gap

    def wrap(self, aw, ah):
        self.aw, self.ah = aw, ah - 2
        return aw, self.ah

    def draw(self):
        c = self.canv
        c.setStrokeColor(HexColor("#999999"))
        c.setLineWidth(0.4)
        y = self.ah - self.gap
        while y > 0:
            c.line(0, y, self.aw, y)
            y -= self.gap


# --------------------------------------------------------------------------
# Very long paragraphs (BF-017). ReportLab works out the lines of the WHOLE rest of a paragraph again every time
# the paragraph goes on to a new page, so a paragraph of thousands of lines (a chat log or a poem joined with line
# breaks, a rebuilt PDF chapter that became one paragraph) took time and memory that grew with the square of its
# length - many minutes for a long one, which looked as if BookForge had hung. When such a paragraph goes on to a
# new page, LongParagraph hands its rest on in pieces of LONG_PIECE lines, made by ReportLab's own split code from
# the lines it has just worked out, so each page only works out one piece again. The lines, the pages and
# everything drawn stay the same: a piece from the middle of a paragraph has no space above or below it, no
# widow / orphan rule where pieces meet, and its last line justified like any line in the middle of a paragraph.
# --------------------------------------------------------------------------
LONG_PARA_CHARS = 3000      # paragraphs with more markup than this are made LongParagraphs
MIN_TEXT_WIDTH = 1.0 * inch  # indents never leave a paragraph's text narrower than this (see build_pdf roomy)
LINK_RE = re.compile(r"[a-z][a-z0-9.+-]*://\S+", re.I)
LONG_PIECE = 80             # lines per piece


def _break_word(w):
    """A processed word (ReportLab's [width, (frag, text), ...]) that is only a line break."""
    from reportlab.platypus.paragraph import _FK_BREAK
    try:
        return isinstance(w, list) and len(w) == 2 and w[1][0]._fkind == _FK_BREAK
    except Exception:
        return False


def _empty_line(line):
    """A line that is only a line break (an empty line). ReportLab keeps such a line's break with the text after it,
    so a piece ending with one would lose that empty line (the next piece leaves out the line break it starts with,
    see BookParagraph): pieces end only after a line with text."""
    from reportlab.platypus.paragraph import _FK_BREAK
    words = getattr(line, "words", None)
    if words is None:                        # (a simple paragraph's line: (space, [text]) - never empty this way)
        return False
    for w in words:
        if getattr(w, "_fkind", None) != _FK_BREAK and (getattr(w, "text", "") or "").strip():
            return False
    return True


def note_place(canv, x, y, w, h, what):
    """(3.0, the live page) Where something of the book was printed: (page, x, y, w, h, what), in points from the page's
    lower left corner. Only for the window's live page (s["_places"], a list); a book is made exactly the same."""
    places = getattr(canv._doctemplate, "places", None)
    if places is not None:
        x, y = canv.absolutePosition(x, y)
        places.append((canv.getPageNumber(), x, y, w, h, what))


class _At(tuple):
    """What a paragraph is (note_place); ReportLab copies paragraphs beside a picture, and this must stay the same."""

    def __deepcopy__(self, memo):
        return self


def noted(f, what):
    """This part of the page notes its place when it is drawn."""
    draw_on = f.drawOn

    def drawOn(canv, x, y, _sW=0):
        w, h = getattr(f, "drawWidth", 0) or getattr(f, "width", 0), getattr(f, "drawHeight", 0) or getattr(f, "height", 0)
        a = {"LEFT": 0.0, "RIGHT": 1.0}.get(getattr(f, "hAlign", ""), 0.5)
        note_place(canv, x + a * max(0.0, _sW), y, w, h, what)
        draw_on(canv, x, y, _sW)
    f.drawOn = drawOn
    return f


def _too_wide(bl):
    """A word alone on its line that is wider than the line (lines worked out by ReportLab)."""
    for ln in getattr(bl, "lines", None) or []:
        extra, n = (ln[0], len(ln[1])) if isinstance(ln, tuple) else (getattr(ln, "extraSpace", 0), getattr(ln, "wordCount", 0))
        if extra < -0.5 and n <= 1:
            return True
    return False


class BookParagraph(Paragraph):
    """The paragraphs of the book (bf_pdf P()). When ReportLab continues a paragraph on the next page after a line
    that ended with a line break (poems, chat logs, <br/>), it starts the rest with that line break, which printed
    an empty line at the top of the next page. BookParagraph leaves that line break out (the line it ended is on
    the page before)."""
    _bf_at = None               # (3.0) what it is, for the live page: ("text", style, block, chapter); its parts too

    def drawOn(self, canvas, x, y, _sW=0):
        if self._bf_at is not None:
            note_place(canvas, x, y, self.width, self.height, self._bf_at)
        Paragraph.drawOn(self, canvas, x, y, _sW)

    def breakLines(self, width):
        """(3.1.0) ReportLab doesn't break what is left of a word it has hyphenated once: with no hyphen that fits after that,
        the rest of a word longer than the line ran off the page (beside a drop cap, a picture or a number, or an endless
        word). Such a paragraph is broken without hyphens, where the lines end."""
        lines = Paragraph.breakLines(self, width)
        if (getattr(self.style, "hyphenationLang", None) or getattr(self.style, "uriWasteReduce", 0)) and _too_wide(lines):
            style = self.style
            self.style = ParagraphStyle(style.name, parent=style, hyphenationLang=None, uriWasteReduce=0, embeddedHyphenation=0)
            try:
                lines = Paragraph.breakLines(self, width)
            finally:
                self.style = style
        if getattr(lines, "kind", 0) == 1:
            # ReportLab doesn't count a picture (an emoji) that stands alone between two spaces as a word: a justified line was
            # spread over too few spaces, and its end ran past the margin
            for ln in lines.lines:
                if any(getattr(getattr(w, "cbDefn", None), "kind", "") == "img" for w in ln.words):
                    texts = ["x" if hasattr(w, "cbDefn") else w.text for w in ln.words]
                    ln.wordCount = "".join(texts).rstrip(" ").count(" ") + 1
        return lines

    def _drawn_lines(self):
        """In a paragraph with bigger words (autoLeading "max") ReportLab draws the lines further apart than it counts them, when
        the line spacing is tight or the font's letters are tall: the paragraph was higher than its place, and its last lines
        were printed over the next paragraph. [(line, ascent, descent) as drawn], or [] for any other paragraph - and for one
        that is less than 2 pt higher (it prints exactly as it always did)."""
        lines = getattr(self, "blPara", None)
        if getattr(lines, "kind", 0) != 1 or getattr(self, "autoLeading", getattr(self.style, "autoLeading", "")) != "max":
            return []
        lead = self.style.leading
        rows = [(ln, max(lead * 5 / 6, ln.ascent), min(-lead / 6, ln.descent)) for ln in lines.lines]
        return rows if sum(a - d - max(lead, ln.ascent - ln.descent) for ln, a, d in rows) >= 2 else []

    def wrap(self, availWidth, availHeight):
        w, h = Paragraph.wrap(self, availWidth, availHeight)
        tall = sum(a - d for _ln, a, d in self._drawn_lines())
        if tall > h:
            h = self.height = tall
        return w, h

    def _split_as_drawn(self, availWidth, availHeight):
        """Paragraph.split, counting the lines as high as they are drawn."""
        if not hasattr(self, "blPara"):
            self.wrap(availWidth, availHeight)
        rows = self._drawn_lines()
        was = [(ln.ascent, ln.descent) for ln, _a, _d in rows]
        for ln, a, d in rows:
            ln.ascent, ln.descent = a, d
        try:
            return Paragraph.split(self, availWidth, availHeight)
        finally:
            for (ln, _a, _d), (a, d) in zip(rows, was):
                ln.ascent, ln.descent = a, d

    _beside = False

    def splitOn(self, canv, availWidth, availHeight):
        """(3.1.0) Split beside a drop cap or a picture (ReportLab's containers call this): the text goes on below it on the
        same page, so the widow and orphan rules don't count. They left an empty line beside the letter when the paragraph
        had one line more than the letter is tall."""
        self._beside = True
        try:
            return Paragraph.splitOn(self, canv, availWidth, availHeight)
        finally:
            self._beside = False

    def split(self, availWidth, availHeight):
        fr = getattr(self, "_frame", None)
        if getattr(fr, "more", False) or self._beside:
            # BF-004: the text goes on beside / below the page number on the same page: the widow and orphan
            # rules are for page breaks, and here they would only leave empty lines next to the number
            saved = {k: self.__dict__[k] for k in ("allowWidows", "allowOrphans") if k in self.__dict__}
            self.allowWidows = self.allowOrphans = 1
            try:
                parts = self._split_as_drawn(availWidth, availHeight)
            finally:
                for k in ("allowWidows", "allowOrphans"):
                    if k in saved:
                        setattr(self, k, saved[k])
                    else:
                        self.__dict__.pop(k, None)
            if len(parts) == 2 and not self._beside:
                # the paragraph goes on in the next frame of this page: no paragraph space between its parts
                parts[0].getSpaceAfter = lambda: 0.0
        else:
            parts = self._split_as_drawn(availWidth, availHeight)
            # (3.1.0) a word longer than a line (a web address) is broken again when the first part is laid out on its own,
            # and can take a line more than there was: ReportLab stopped the whole book there ("Splitting error"). A line
            # less then goes on this page, or the paragraph goes to the next one.
            room = availHeight
            while len(parts) == 2 and parts[0] is not self and parts[0].wrap(availWidth, 1e6)[1] > availHeight + 1e-4:
                room -= max(1.0, self.style.leading)
                parts = self._split_as_drawn(availWidth, room) if room > 0 else []
            if not parts and getattr(fr, "_atTop", 0) and self.style.leading <= availHeight:
                # (type so big that only a line fits on a page: the rule against single lines would never let it be printed)
                saved = self.style
                self.style = ParagraphStyle(saved.name, parent=saved, allowWidows=1, allowOrphans=1)
                try:
                    parts = self._split_as_drawn(availWidth, availHeight)
                finally:
                    self.style = saved
        if len(parts) == 2 and parts[1].frags and _break_word(parts[1].frags[0]):
            rest = parts[1]
            rest.frags = rest.frags[1:]
            if hasattr(rest, "blPara"):
                del rest.blPara
        if self._bf_at is not None:
            for p in parts:
                p._bf_at = self._bf_at
        return parts


class LongParagraph(BookParagraph):
    """A BookParagraph whose rest, when it goes on to a new page, is handed on in pieces (see above). Only split at
    the width of the page's text frame (_bf_width) - the width the pieces are later laid out at."""
    _bf_width = None            # the text frame's width (set by build_pdf)
    _bf_mid = False             # True: a piece from the middle of a paragraph (it doesn't end the paragraph)

    def split(self, availWidth, availHeight):
        parts = BookParagraph.split(self, availWidth, availHeight)
        if len(parts) != 2:
            return parts
        p1, rest = parts
        for p in parts:
            p._bf_width = self._bf_width
        if self._bf_mid:                     # the rest of a piece from the middle still doesn't end the paragraph
            rest._bf_mid, rest.allowWidows = True, 1
            rest._JustifyLast = getattr(self, "_JustifyLast", False)
        blp = getattr(self, "blPara", None)
        s = len(getattr(getattr(p1, "blPara", None), "lines", None) or [])
        n = len(getattr(blp, "lines", None) or [])
        auto = getattr(self, "autoLeading", getattr(self.style, "autoLeading", ""))
        if (blp is None or not s or n - s < 2 * LONG_PIECE or self._bf_width is None
                or abs(availWidth - self._bf_width) > 0.01 or self.style.wordWrap in ("CJK", "RTL", "LTR")
                or auto not in ("", "off", None)):
            # (lines of different heights - words set bigger than the text - place a paragraph's first line by
            # its own height, so pieces would move lines slightly: such a paragraph is continued the usual way)
            return parts
        from copy import deepcopy
        from reportlab.platypus.paragraph import FragLine
        func = self._get_split_blParaFunc()
        mid_style = deepcopy(rest.style)     # (ReportLab's style for the rest: no first-line indent)
        mid_style.spaceBefore = mid_style.spaceAfter = 0
        end_style = deepcopy(rest.style)
        end_style.spaceBefore = 0
        pieces, a = [], s
        while a < n:
            b = a + LONG_PIECE
            while b < n and _empty_line(blp.lines[b - 1]):
                b += 1                       # (a piece never ends with an empty line: see _empty_line)
            if n - b < LONG_PIECE // 2:
                b = n                        # the last piece is never a short one
            last = b == n
            frags = func(blp, a, b)
            if frags and _break_word(frags[0]):
                frags = frags[1:]            # (the line break that ended the line before: see BookParagraph)
            q = self.__class__(None, end_style if last else mid_style, bulletText=None, frags=frags)
            q._bf_width = self._bf_width
            if self._bf_at is not None:
                q._bf_at = self._bf_at
            q.allowOrphans = 1               # (a piece never starts the paragraph)
            if not last or self._bf_mid:
                q._bf_mid, q.allowWidows = True, 1
            if not last:
                ln = blp.lines[b - 1]
                q._JustifyLast = not (isinstance(ln, FragLine) and getattr(ln, "lineBreak", False))
            elif self._bf_mid:
                q._JustifyLast = getattr(self, "_JustifyLast", False)
            if hasattr(self, "autoLeading"):
                q.autoLeading = self.autoLeading
            pieces.append(q)
            a = b
        return [p1] + pieces


class Cancelled(Exception):
    """The preview or the book was stopped with Cancel before it was finished."""


class Progress:
    """Typesetting progress for the window (ReportLab's progress events): report(text) is called at most every
    `every` seconds with what is happening ("page 120", ...); stop() returning True stops the typesetting
    (Cancelled) at the next page or paragraph. Both are called from the typesetting thread. lock() is called once
    the files are being saved: from then on nothing stops them (so Cancel never leaves a folder with some new files
    and some older ones), and on_lock() tells the window so."""

    def __init__(self, report=None, stop=None, on_lock=None, every=0.25):
        import time
        self._time = time.monotonic
        self.report, self.stop, self.on_lock, self.every = report, stop, on_lock, every
        self.passes, self.page, self.last_pages, self._next = 0, 0, 0, 0.0
        self.locked = False

    def check(self):
        if not self.locked and self.stop is not None and self.stop():
            raise Cancelled()

    def lock(self):
        if not self.locked:
            self.locked = True
            if self.on_lock is not None:
                self.on_lock()

    def text(self):
        if self.passes <= 1:
            return f"page {self.page}"
        return bf_i18n.N_(f"page {self.page} of {self.last_pages} (pass {self.passes}: putting the page numbers in "
                          "the contents)")

    def __call__(self, kind, value):
        if kind == "PASS":
            if self.passes:
                self.last_pages = self.page
            self.passes, self.page = int(value), 0
        elif kind == "PAGE":
            self.page = int(value)
        self.check()
        if self.report is not None and self.page:       # (from the first page on)
            now = self._time()
            if now >= self._next:
                self._next = now + self.every
                self.report(self.text())


# --------------------------------------------------------------------------
# Document
# --------------------------------------------------------------------------
# ---------------------------------------------------------------- BF-004: text flowing around the page number
# With "Text flows around the number" (off as standard), a page whose number sits inside the text area gets up to
# three text frames instead of one, in reading order: above the number's zone (full width), beside it (the width
# that is left) and below it (full width) - see bf_folio.wrap_zone. ReportLab breaks each paragraph at the width of
# the frame it is in and carries the rest on to the next frame, so the text runs beside the number and then at full
# width again, nothing lost or reordered. Only running text goes beside a number; pictures, tables, drop caps,
# notes lines and the like keep their size and go below it. With the option off none of this is used.
class ZoneFrame(Frame):
    """One of the frames of a page with a number zone. role: "above", "beside" or "below"; follows: a frame
    comes before it on the page (then the space before a paragraph at its top is kept: it isn't a page top);
    more: another frame follows on the page."""
    role, follows, more, first = "full", False, False, False

    def _reset(self):
        Frame._reset(self)
        if self.follows:
            self._atTop = 0


def _text_like(f):
    """Running text and space (what may go beside a page number): paragraphs, spacers, invisible marks, and
    groups made only of these."""
    if isinstance(f, (ImageAndFlowables, Table, Image)):
        return False
    if isinstance(f, (Paragraph, Spacer, Marker, AtTopAgain, Gap)):
        return True
    content = getattr(f, "_content", None)
    if isinstance(content, (list, tuple)) and content:
        return all(_text_like(x) for x in content)
    return False


class ZoneCondBreak(CondPageBreak):
    """CondPageBreak counting the whole page that is left (every frame after this one too), not just the frame:
    "start on a new page when less than this is left" keeps meaning the page."""

    def wrap(self, availWidth, availHeight):
        f = self._doctemplateAttr("frame")
        pt = self._doctemplateAttr("pageTemplate")
        room = availHeight
        if f is not None and pt is not None and f in pt.frames:
            room += sum(x._aH for x in pt.frames[pt.frames.index(f) + 1:] if getattr(x, "role", "") != "beside")
        if room < self.height and f is not None:
            f.add_generated_content(PageBreak())
        return 0, 0


class ZoneSettle(Flowable):
    """Makes multiBuild do another pass while the pages without a number (chapter openings, the title page, picture
    pages) still change: whether a page gets a number zone is decided when the page starts, from the pass before."""

    def __init__(self, doc):
        Flowable.__init__(self)
        self.doc, self.width, self.height = doc, 0, 0

    def isIndexing(self):
        return 1

    def beforeBuild(self):
        pass

    def afterBuild(self):
        pass

    def notify(self, kind, stuff):
        pass

    def isSatisfied(self):
        d = self.doc
        d._zone_passes += 1
        same = d._zone_hidden_prev is not None and d._zone_hidden_now == d._zone_hidden_prev and \
            d._zone_dropped_now == d._zone_dropped_prev and d.bf.get("body_start") == d._body_start_prev
        if same or d._zone_union_done:
            return True
        if d._zone_passes >= 5:                   # never settled: zones on every numbered page from now on
            d._zone_union = True
            d._zone_union_done = d._zone_passes > 5
        return False

    def wrap(self, aw, ah):
        return 0, 0

    def draw(self):
        pass


class EndPicturePage(ActionFlowable):
    """After a picture on a page of its own, with number zones: what follows starts on the next page (the picture
    took the first frame only; the other frames of that page stay empty)."""

    def __init__(self):
        ActionFlowable.__init__(self, ("pageBreak",))

    def apply(self, doc):
        if doc.page == getattr(doc, "_bf_pic_page", None):
            doc.handle_pageBreak()


class ChapterPageStart(ActionFlowable):
    """(2.5.0, GitHub issue #11) A chapter starts on a designed chapter title page: run at the top of the page the
    chapter starts on (after its page break), before its Anchor. It marks the page as that chapter's page (its
    words for the design's fields) and makes the page's text start at the design's "Text starts here" line
    (top: points from the page's top), instead of under the automatic heading (which isn't printed)."""

    def __init__(self, fields, top):
        ActionFlowable.__init__(self)
        self.fields, self.top = fields, top

    def apply(self, doc):
        doc._chapter_page(self.fields, self.top)


def _para_text(f):
    """A paragraph's words as plain text - also the rest of a paragraph split across pages, which has no text of its
    own, only the pieces of its lines."""
    frags = getattr(f, "frags", None)
    if frags:
        out = []
        for fr in frags:
            if isinstance(fr, (list, tuple)):          # (a split paragraph's word: [width, (frag, text), ...])
                out.extend(x[1] for x in fr[1:] if isinstance(x, tuple) and len(x) > 1 and isinstance(x[1], str))
                out.append(" ")
                continue
            t = getattr(fr, "text", None)
            if isinstance(t, str):
                out.append(t)
                continue
            words = getattr(fr, "words", None)        # (a split paragraph's words: plain words)
            if isinstance(words, list):
                out.append(" " + " ".join(w for w in words if isinstance(w, str)) + " ")
        return "".join(out)
    t = getattr(f, "text", "")
    return t if isinstance(t, str) else ""


def story_start(story, page, need=160, cap=80):
    """(2.5.0) Single pages: what page `page` starts with, read from the story waiting to be typeset when it begins
    (the flowables that will be placed first): ("chapter", section id, designed) when a chapter or another section
    starts the page (designed: on a designed chapter title page), or ("words", text) with about need characters of
    the page's first words (text may be ""). It stops at a page break, a picture on a page of its own and the next
    section; a choice made by the page number (DocIf: the blank page before a right-hand start) is made for this
    page."""
    out, have = [], [0]

    class Done(Exception):
        pass

    class _Doc:
        pass

    def walk(fl, depth):
        for f in fl:
            if isinstance(f, ChapterPageStart):
                if not have[0]:
                    raise Done(("chapter", f.fields.get("uid"), True))
                raise Done(None)
            if isinstance(f, Anchor):
                if not have[0]:
                    raise Done(("chapter", f.uid or "#" + f.key, False))
                raise Done(None)
            if isinstance(f, DocIf):
                d = _Doc()
                d.page = page
                try:
                    take = bool(eval(f.expr, {"__builtins__": {}}, {"doc": d}))     # (BookForge's own: page % 2)
                except Exception:
                    raise Done(None)
                block = f.blocks[int(take)]
                walk(block if isinstance(block, (list, tuple)) else [block], depth + 1)
                continue
            if isinstance(f, PageBreak):
                if isinstance(f, PageBreakIfNotEmpty) and not have[0]:
                    continue                    # (nothing on the page yet: it doesn't break)
                raise Done(None)
            if isinstance(f, PagePicture) or f.__class__.__name__ == "SpreadHalf":
                raise Done(None)
            if isinstance(f, Paragraph):
                t = _para_text(f)
                if t.strip():
                    out.append(t)
                    have[0] += len(t)
                    if have[0] >= need:
                        raise Done(None)
                continue
            sub = getattr(f, "_content", None)
            if isinstance(sub, list) and depth < 4:
                walk(sub, depth + 1)
    try:
        walk(story[:cap], 0)
    except Done as d:
        if d.args[0] is not None:
            return d.args[0]
    return ("words", " ".join(out))


class BookDoc(BaseDocTemplate):
    folio = bf_folio.Folio()           # how the numbers are written (build_pdf sets the book's own)
    _anchors_on = False                # (2.5.0) Single pages: each page's anchor (build_pdf: with page designs)
    _sides_matter = True               # ... a change made on an odd page is for odd pages (not for flow fixes alone)
    _windows_on = False                # ... and each page's first words, to find a change's words again
    _chg_index = None                  # ... the single-page changes by their anchor: {anchor_sig: change}
    _chg_chapter = None                # ... the chapter-wide ones: {(chapter id, "odd" / "even"): [change, ...]}
    _sec_titles = {}                   # ... each chapter's title by its id (shown in the designer's list)

    def __init__(self, filename, s, book, **kw):
        BaseDocTemplate.__init__(self, filename, **kw)
        self.s, self.book = s, book
        self.beforeDocument()

    pics_on = False                    # (3.0) the book uses the new picture types (bf_picflow): build_pdf sets these
    pic_lead, pic_area, pic_frames, pic_words = 0.0, (0.0, 0.0), (), None

    zone_fn = None                     # BF-004: (doc, page) -> the page's frames, or None (build_pdf sets it)

    def build(self, flowables, *a, **kw):
        self._bf_story = flowables     # (2.5.0) the story being typeset (multiBuild: this pass's copy)
        try:
            return BaseDocTemplate.build(self, flowables, *a, **kw)
        except LayoutError as e:       # (3.1.0: in plain words - it was a page of ReportLab's own terms)
            what = next((" ".join(f.getPlainText().split())[:80] for f in flowables[:3] if hasattr(f, "getPlainText")
                         and f.getPlainText().strip()), "")
            raise ValueError(f"Page {self.page}: something is too big for the page, even on a page of its own. Try smaller text, "
                             "titles or numbers, smaller margins or a bigger page." +
                             (f" It comes before: {what}" if what else "")) from e

    def _page_anchor(self, p):
        """(2.5.0) Single pages: page p's anchor, worked out as it begins (from the pages before it, never from its
        own changes), and the changes that are for it (bf["page_chg"][p], a chapter-wide one first)."""
        got = story_start(getattr(self, "_bf_story", None) or [], p, 3200 if self._windows_on else 160,
                          400 if self._windows_on else 80)
        cur = self.bf.get("cur_uid")
        a = None
        if got[0] == "chapter":
            a = {"kind": "chapter", "uid": got[1], "title": self._sec_titles.get(got[1], "")}
            if got[2]:
                a["designed"] = True
        else:
            words, key = bf_design.anchor_words(got[1])
            if key:
                n = self._anc_seen.get(key, 0)
                self._anc_seen[key] = n + 1
                a = {"kind": "words", "uid": cur, "key": key, "words": words, "nth": n}
            if self._windows_on:
                self.bf.setdefault("page_window", {})[p] = bf_design.norm_text(got[1])
        if a is None:
            self._anc_after += 1
            a = {"kind": "after", "base": self._anc_last, "offset": self._anc_after, "uid": cur}
        else:
            self._anc_last, self._anc_after = a, 0
        self.bf.setdefault("page_anchor", {})[p] = a
        self.bf.setdefault("uids_seen", set()).add(a.get("uid"))
        side = "odd" if p % 2 else "even"
        chg = []
        if self._chg_chapter and not a.get("designed"):
            for c in self._chg_chapter.get((a.get("uid"), side), ()):
                chg.append(c)
                self.bf.setdefault("chg_pages", {}).setdefault(c["id"], []).append(p)
        c = (self._chg_index or {}).get(bf_design.anchor_sig(a))
        if c is not None and c["id"] in self.bf.get("chg_found", {}):
            c = None                                # (never on two pages)
        if c is not None:
            self.bf.setdefault("chg_found", {})[c["id"]] = p
            if not self._sides_matter or (c.get("anchor") or {}).get("side", side) == side:
                chg.append(c)
        if chg:
            self.bf.setdefault("page_chg", {})[p] = chg

    places, page_add = None, 0         # (3.0) the live page: a list for note_place; numbers on from the chapter before

    def beforeDocument(self):
        # Reset every pass; the body start is only trusted once reached in THIS pass.
        self._body_start_prev = getattr(self, "bf", {}).get("body_start")   # (BF-004: see zone_frames)
        self.bf = {"body_start": None, "opener": {}, "content": {}, "nonum": {}, "cur": "", "userblank": {}}
        self.folio.text_pages.clear()                # (numbers printed as text instead: this pass's pages only)
        if self.places is not None:                  # (3.0, the live page: this pass's places only)
            self.places.clear()
        self._anc_seen, self._anc_last, self._anc_after = {}, None, 0     # (2.5.0) Single pages, this pass
        if self.zone_fn is not None:                 # BF-004: what the last pass found decides this pass's zones
            self._zone_hidden_prev = getattr(self, "_zone_hidden_now", None)
            self._zone_dropped_prev = getattr(self, "_zone_dropped_now", set())
            self._zone_hidden_now, self._zone_dropped_now = set(), set()

    def _peekNextFrame(self):
        """(3.0) The next page's frame as it will be. One a picture or a footnote took room from still has that until its next
        page begins (even from the pass before): what is kept together was then put on this page in one pass and on the
        next page in the other, and the contents' page numbers never settled."""
        f = BaseDocTemplate._peekNextFrame(self)
        g = getattr(f, "_bf_fn_geom", None)
        if self.pics_on and g is not None:
            import copy as _copy
            f = _copy.copy(f)
            f._y1, f._height = g
        return f

    def handle_pageBegin(self):
        # Odd (right-hand) pages use the "odd" frame, even pages the "even" one, so the inside margin is
        # always on the spine side. (ReportLab's autoNextPageTemplate alone kept each template for two
        # pages in a row, putting the wide inside margin on the outside of every other pair of pages.)
        for t_, frames in getattr(self, "_bf_frames_back", None) or ():
            t_.frames = frames                      # (2.5.0) after a chapter title page: the template's own frames
        self._bf_frames_back = []
        for f, geom in getattr(self, "_bf_lines_back", None) or ():
            f._y1, f._height = geom                 # (2.5.0) a flow fix's longer / shorter page: as it was
            f.__dict__.pop("_bf_fn_geom", None)
            if hasattr(f, "zarea_bottom") and hasattr(f, "_bf_lines_zab"):
                f.zarea_bottom = f.__dict__.pop("_bf_lines_zab")
            f._geom()
        self._bf_lines_back = []
        if self.pics_on:                            # (3.0) a picture that was waiting for a page like this one
            import bf_picflow
            bf_picflow.page_starts(self, self.page + 1, getattr(self, "_bf_story", None))
        if self._anchors_on:                        # (2.5.0) Single pages: the page's anchor and changes
            self._page_anchor(self.page + 1)
        if len(self.pageTemplates) == 2:
            self.pageTemplate = self.pageTemplates[0 if (self.page + 1) % 2 else 1]
        if self.zone_fn is not None:                 # BF-004: the page's frames around its number
            self.pageTemplate.frames = self.zone_fn(self, self.page + 1) or [self.pageTemplate._bf_full]
        for t in self.pageTemplates:                 # footnotes (Phase 9): the text area as it was before them
            for f in t.frames:
                if hasattr(f, "_bf_fn_geom"):
                    f._y1, f._height = f.__dict__.pop("_bf_fn_geom")
                    f._geom()
        if self._anchors_on:                         # (2.5.0) flow fixes: this page a line or two longer / shorter
            self._page_lines(self.page + 1, self.pageTemplate.frames)
        BaseDocTemplate.handle_pageBegin(self)

    def _page_lines(self, p, frames):
        """(2.5.0) A flow fix: page p's text area ends lines x one body line lower (more lines) or higher (fewer),
        at most two either way: its last frame's bottom moves (and back when the next page begins)."""
        chg = self.bf.get("page_chg", {}).get(p, ())
        n = sum(int(c.get("lines") or 0) + int(c.get("spread_lines") or 0) for c in chg)
        n += self.bf.get("spread_next", {}).get(p, 0)              # (the left page's spread fix: this page too)
        for c in chg:
            if c.get("spread_lines"):
                self.bf.setdefault("spread_next", {})[p + 1] = int(c["spread_lines"])
        n = max(-2, min(2, n))
        if not n or not frames or not self._lines_lead:
            return
        f = frames[-1]
        if any(f is g for g, _geom in self._bf_lines_back):
            return
        d = n * self._lines_lead
        if f._height - (-d if d < 0 else 0) < 2 * self._lines_lead or f._y1 - d < 0:
            return                                   # (no room: the page stays as it is)
        self._bf_lines_back.append((f, (f._y1, f._height)))
        if hasattr(f, "zarea_bottom"):
            f._bf_lines_zab = f.zarea_bottom
            f.zarea_bottom -= d
        f._y1, f._height = f._y1 - d, f._height + d
        f._geom()
        self.bf.setdefault("lines_pages", {})[p] = n

    _lines_lead = 0.0                  # (2.5.0) the body's line height (build_pdf sets it with page designs)

    def _zone_drop(self, why="item"):
        """BF-004: this page gets one full text frame and no number (something that can't be split or moved
        needs the whole text area: a picture on a page of its own, a picture or table row taller than the room
        above and below the number). Only at the top of a page, before anything is on it."""
        p = self.page
        full = self.pageTemplate._bf_full
        old = self.frame
        self.pageTemplate.frames = [full]
        self.frame = full
        full._reset()
        full._frameBGs = list(getattr(old, "_frameBGs", None) or [])
        full._debug = getattr(old, "_debug", 0)
        self.bf["nonum"][p] = True
        self._zone_dropped_now.add(p)

    def _chapter_page(self, fields, top):
        """(2.5.0) See ChapterPageStart: page p is the chapter's title page; its text frame starts top pt from the
        page's top, the sides and bottom as the text area's. Only at the top of a page, before anything is on it
        (it always is: the chapter's page break comes first); otherwise the page is left as it is."""
        p = self.page
        self.bf.setdefault("chapter_page", {})[p] = fields
        fr = self.frame
        if not getattr(fr, "_atTop", 0):
            self.bf.setdefault("chapter_late", set()).add(p)
            return
        tmpl = self.pageTemplate
        full = getattr(tmpl, "_bf_full", None) or tmpl.frames[0]
        H = self.pagesize[1]
        newf = Frame(full._x1, full._y1, full._width, max(1.0, H - top - full._y1), 0, 0, 0, 0, id=f"chapter{p}")
        for k in ("zone_pages", "zone_clear"):        # (BF-004: no automatic number zone on this page)
            self.bf.get(k, set()).discard(p)
        self.bf.get("zone_rects", {}).pop(p, None)
        self.bf.setdefault("chapter_top", {})[p] = top
        zf = getattr(self, "_chapter_zone", None)     # (the text flows around the chapter design's number)
        frames = (zf(self, p, top, p if fields.get("first") else None) if zf is not None else None) or [newf]
        if not hasattr(self, "_bf_frames_back"):
            self._bf_frames_back = []
        self._bf_frames_back.append((tmpl, tmpl.frames))
        tmpl.frames = frames
        if self._anchors_on and frames[0] is not newf:      # (a flow fix on the chapter's page: its frame made
            self._page_lines(p, frames)                     #  from the text area has it already)
        frames[0]._frameBGs = list(getattr(fr, "_frameBGs", None) or [])
        frames[0]._debug = getattr(fr, "_debug", 0)
        self.frame = frames[0]

    def _zone_drop_number(self, p):
        self.bf["nonum"][p] = True
        self._zone_dropped_now.add(p)

    def _zone_fits(self, f):
        """BF-004: can f go on this page with its number zone (in a frame it may use, whole or split)?
        True too when it wouldn't fit the whole text area either (then nothing changes: as without zones)."""
        if isinstance(f, Paragraph):
            return True
        canv = self.canv
        for fr in self.pageTemplate.frames:
            if fr.role == "beside" and not _text_like(f):
                continue
            try:
                _w, h = f.wrapOn(canv, fr._aW, fr._aH)
                if h <= fr._aH + 1e-6 or f.splitOn(canv, fr._aW, fr._aH):
                    return True
            except Exception:
                return True
        full = self.pageTemplate._bf_full
        try:
            _w, h = f.wrapOn(canv, full._aW, full._aH)
        except Exception:
            return True
        return h > full._aH + 1e-6

    def handle_frameEnd(self, resume=0):
        fr = getattr(self, "frame", None)
        if (self.zone_fn is not None and isinstance(fr, ZoneFrame) and fr.role == "above" and fr.more
                and not fr._atTop and fr in self.pageTemplate.frames):
            # BF-004: the text above the number ended at fr._y. The frame beside the number starts right there
            # (so no gap opens in the middle of a paragraph) and ends on the first line below the number's zone,
            # counted in whole lines from there; the frame below starts where it ends. (Both stay clear of the
            # number: the frame beside it never reaches across it, the frame below starts under it.)
            import math
            frames = self.pageTemplate.frames
            rest = frames[frames.index(fr) + 1:]
            top = fr._y
            n = max(1, math.ceil((top - fr.zbottom) / fr.zlead - 1e-9))
            bottom = max(fr.zarea_bottom, top - n * fr.zlead - 0.01)     # (0.01: n whole lines always fit)
            if rest and rest[0].role == "beside":
                b = rest.pop(0)
                b._y1, b._height = bottom, top - bottom
                b._geom()
                b._reset()                         # (frames are set up at the start of the page)
            if rest and rest[0].role == "below":
                w = rest[0]
                if bottom - w._y1 >= 1:
                    w._height = bottom - w._y1
                    w._geom()
                    w._reset()
                else:                              # (no room left below the number on this page)
                    frames.remove(w)
                    frames[-1].more = False
        BaseDocTemplate.handle_frameEnd(self, resume)

    def place_notes(self, frame, notes, carried=False):
        """Footnotes (Phase 9): keep room for these notes at the foot of this page's text area (raising its bottom)
        and remember them for handle_pageEnd; when there is no room left, they go to the next page."""
        if notes and isinstance(notes[0], tuple):                  # (carried over: already measured)
            notes = [n for n, _h in notes]
        w = frame._getAvailableWidth()
        hs = [n.wrap(w, 1e6)[1] + n.getSpaceAfter() for n in notes]
        page = self.bf.setdefault("fn", {}).setdefault(self.page, {"notes": [], "frame": None})
        need = sum(hs) + (0 if page["notes"] else FN_SEP)
        stats = self.bf.setdefault("fn_stats", {"bottom": 0, "next": 0})
        if need <= frame._y - frame._y1p - 0.5:
            if page["frame"] is None:
                page["frame"] = (frame._x1 + frame._leftPadding, frame._y1p, w)
            if not hasattr(frame, "_bf_fn_geom"):              # (restored when the next page begins)
                frame._bf_fn_geom = (frame._y1, frame._height)
            frame._y1, frame._height = frame._y1 + need, frame._height - need
            frame._geom()
            page["notes"].extend(zip(notes, hs))
            stats["next" if carried else "bottom"] += len(notes)
        else:
            self.bf.setdefault("fn_next", []).extend(notes)

    def handle_frameBegin(self, resume=0, pageTopFlowables=None):
        BaseDocTemplate.handle_frameBegin(self, resume, pageTopFlowables)
        carry = self.bf.get("fn_next") if hasattr(self, "bf") else None
        if carry and getattr(self, "frame", None) is not None and self.zone_fn is None:
            # footnotes that found no room on the page before: at the foot of this one (as many as fit; the rest
            # go on). A note can't be taller than 2/5 of the text area (build_pdf), so some always fit.
            self.bf["fn_next"] = []
            for i, n in enumerate(carry):
                before = len(self.bf["fn_next"])
                self.place_notes(self.frame, [n], carried=True)
                if len(self.bf["fn_next"]) > before:
                    self.bf["fn_next"].extend(carry[i + 1:])
                    break

    def handle_pageEnd(self):
        if hasattr(self, "bf"):                     # (2.5.0) Book flow: where the page's text starts and ends
            fr, frames = getattr(self, "frame", None), getattr(self.pageTemplate, "frames", None)
            if fr is not None and frames:
                f0 = frames[0]
                self.bf.setdefault("flow_pg", {})[self.page] = (f0._y1 + f0._height, fr._y, f0._x1, f0._width,
                                                                getattr(f0, "_atTop", 0) and fr is f0)
        page = (self.bf.get("fn") or {}).get(self.page) if hasattr(self, "bf") else None
        if page and page["notes"] and page["frame"] is not None:
            x, bottom, w = page["frame"]
            canv = self.canv
            top = bottom + sum(h for _n, h in page["notes"]) + FN_SEP
            canv.saveState()
            canv.setLineWidth(0.4)
            canv.line(x, top - FN_SEP * 0.45, x + min(w, 1.5 * inch), top - FN_SEP * 0.45)
            canv.restoreState()
            y = top - FN_SEP
            for n, h in page["notes"]:
                n.drawOn(canv, x, y - (h - n.getSpaceAfter()))
                y -= h
        BaseDocTemplate.handle_pageEnd(self)

    def handle_keepWithNext(self, flowables):
        """(3.1.0) ReportLab never keeps a heading together with a group (a paragraph with a drop cap): it makes a group of the
        heading alone, and one taller than the page was then taken up again and again - the book was never finished. A
        heading on its own is placed like any paragraph: on a new page if it has to be, over two pages if it must."""
        BaseDocTemplate.handle_keepWithNext(self, flowables)
        group = getattr(flowables[0], "_content", None)
        if isinstance(flowables[0], KeepTogether) and len(group) == 1 and group[0].getKeepWithNext():
            f, edits = group[0], getattr(self, "_multiBuildEdits", None)
            if edits:                               # (put back for the next pass, as ReportLab does)
                edits((setattr, f, "keepWithNext", f.keepWithNext) if "keepWithNext" in f.__dict__ else (delattr, f, "keepWithNext"))
            f.__dict__["keepWithNext"] = 0

    _at, _least, _turns = None, 0, 0

    def _in_circles(self, flowables):
        """(3.1.0) The same place on the same page again and again, with nothing placed: stop with a message (the window
        would show "Making the pages" for ever)."""
        fr = getattr(self, "frame", None)
        at, n = (self.page, id(fr), getattr(fr, "_y", 0)), len(flowables)
        if at != self._at or n < self._least:
            self._at, self._least, self._turns = at, n, 0
            return
        self._turns += 1
        if self._turns > 3000:
            what = next((" ".join(f.getPlainText().split())[:80] for f in flowables[:6] if hasattr(f, "getPlainText")
                         and f.getPlainText().strip()), "")
            raise ValueError(f"Page {self.page} can't be laid out with these settings (it never got finished). Try smaller text "
                             f"or titles, or a bigger page. It stopped at: {what or 'a picture or a table'}")

    def handle_flowable(self, flowables):
        self._in_circles(flowables)
        if self.pics_on:                            # (3.0) pictures placed while the pages are made
            import bf_picflow
            if bf_picflow.place(self, flowables):
                return
        fr = getattr(self, "frame", None)
        if self.zone_fn is None or not flowables or fr is None:
            return BaseDocTemplate.handle_flowable(self, flowables)
        role = getattr(fr, "role", "full")
        if role == "beside":                      # only running text goes beside the number
            self.handle_keepWithNext(flowables)
            f = flowables[0]
            if (f is not None and not isinstance(f, (ActionFlowable, PageBreak)) and not _text_like(f)
                    and not (isinstance(f, Rule) and f.w <= fr._aW)):     # (a short rule fits beside it)
                self.bf["zone_skips"] = self.bf.get("zone_skips", 0) + 1
                self.handle_frameEnd()
                return
        f0 = flowables[0]
        if (role != "full" and fr.first and fr._y >= fr._y2 - 0.01 and f0 is not None
                and not isinstance(f0, (ActionFlowable, PageBreak)) and not self._zone_fits(f0)):
            self._zone_drop()
        was = getattr(f0, "_postponed", None)
        BaseDocTemplate.handle_flowable(self, flowables)
        if (getattr(fr, "more", False) and not was and flowables and flowables[0] is f0
                and getattr(f0, "_postponed", None)):
            # moved on to the next frame of the SAME page: not a real postponement (ReportLab would stop with a
            # LayoutError if it didn't fit the next frame either, though the next page would take it)
            del f0._postponed
            edits = getattr(getattr(self, "_multiBuildEdits", None), "__self__", None)
            if edits and edits[-1][0] is delattr and edits[-1][1] is f0:
                edits.pop()

    def page_value(self, p, body_start=None):
        """Page p's number: (n, front) - front = True for the front matter's own i, ii, iii ("Roman front
        matter, 1 on first chapter") - or None when the page has no number. Blank pages added before the book
        ("Blank pages at beginning") are not counted: the book's own numbering starts after them. body_start:
        the page the first chapter starts on, when this pass hasn't reached it yet (BF-004's number zones)."""
        mode = self.s.get("pn_mode", "")
        fb = int(self.s.get("blank_pages_start") or 0)
        if p <= fb:
            return None
        if mode.startswith("Every"):
            return p - fb, False
        bs = self.bf.get("body_start") or body_start
        if bs is None or p < bs:
            return (p - fb, True) if mode.startswith("Roman") else None
        return p - bs + 1, False

    def page_label(self, p, body_start=None):
        """The number printed on page p as text (in the chosen numerals; the Roman front matter keeps i, ii,
        iii), or "" for a page without a number. With number pictures this is the Arabic number (the contents
        and Edit contents use it; the page itself gets the pictures). body_start: as for page_value."""
        v = self.page_value(p, body_start)
        if v is None:
            return ""
        n, front = v
        return roman(n).lower() if front else self.folio.text(n + self.page_add)

    def afterFlowable(self, f):
        if isinstance(f, Anchor):
            if f.toc_text is not None:
                # the contents shows the number printed on that page (1, 2... or i, ii...)
                lab = self.page_label(self.page)
                self.notify("TOCEntry", (f.toc_level, f.toc_text, lab, f.key, f.uid))
                if f.uid:
                    self.bf.setdefault("toc_labels", {})[f.uid] = lab
            return
        # Table: the contents page splits into tables when it runs over a page; those pages are not blank
        # (their page numbers were hidden as if they were).
        if isinstance(f, (Paragraph, Image, TableOfContents, Table, Rule, WriteLines, ImageAndFlowables,
                          PagePicture, bf_design.DesignedPage)):
            self.bf["content"][self.page] = True
        self._flow_note(f)

    def _flow_note(self, f):
        """(2.5.0) Book flow: the band of a picture, table or drop cap placed on this page (for "Number on a
        picture or table"), and the longest run of lines ending with a hyphen in a paragraph (a hyphen ladder)."""
        fr = getattr(self, "frame", None)
        if fr is None:
            return
        if isinstance(f, (Image, Table, ImageAndFlowables, PagePicture)):
            h = getattr(f, "drawHeight", None) or getattr(f, "_height", None) or getattr(f, "height", 0) or 0
            if isinstance(f, PagePicture):
                band = (fr._x1, fr._y1, fr._x1 + fr._width, fr._y1 + fr._height)
            else:
                y0 = fr._y + (f.getSpaceAfter() or 0)
                band = (fr._x1, y0, fr._x1 + fr._width, y0 + h)
            kind = "dropcap" if isinstance(f, ImageAndFlowables) else ("table" if isinstance(f, Table) else "picture")
            self.bf.setdefault("flow_pics", {}).setdefault(self.page, []).append(band + (kind,))
        elif isinstance(f, Paragraph):
            bl = getattr(f, "blPara", None)
            lines = getattr(bl, "lines", None) or []
            run = best = 0
            for ln in lines[:-1]:
                words = ln[1] if isinstance(ln, tuple) else getattr(ln, "words", [])
                last = words[-1] if words else ""
                last = last if isinstance(last, str) else getattr(last, "text", "")
                if last.rstrip().endswith(("-", "\u2010", "\u00ad")) and not last.rstrip().endswith("--"):
                    run += 1
                    best = max(best, run)
                else:
                    run = 0
            if best:
                lad = self.bf.setdefault("flow_ladders", {})
                lad[self.page] = max(lad.get(self.page, 0), best)


def change_status(doc, changes):
    """(2.5.0) Single pages: what the last pass did with each change, {change id: {"state", ...}}:
        "on"     its page is where it was made ("page")
        "moved"  its words start another page now, on the same side ("page"): used there
        "side"   its words start a page on the other side now ("page"): not used (its boxes were placed for the other
                 side; the designer offers Apply mirrored / Apply as it is / Remove)
        "lost"   no page starts with its words now: not used; "suggest" is the page that holds them, if one does
        "chapter" a chapter-wide change: used on "pages" (none: its chapter isn't in the book now -> "lost")"""
    bf = doc.bf
    found, pages, windows = bf.get("chg_found", {}), bf.get("chg_pages", {}), bf.get("page_window", {})
    out = {}
    for c in changes:
        a = c.get("anchor") or {}
        if c.get("scope") == "chapter":
            got = sorted(pages.get(c["id"], ()))
            uid = (getattr(doc, "_chg_uid", None) or {}).get(c["id"], a.get("uid"))
            out[c["id"]] = {"state": "chapter", "pages": got} if got or uid in bf.get("uids_seen", ()) \
                else {"state": "lost"}
            continue
        p = found.get(c["id"])
        if p is not None:
            side = "odd" if p % 2 else "even"
            if getattr(doc, "_sides_matter", True) and a.get("side", side) != side:
                out[c["id"]] = {"state": "side", "page": p}
            else:
                was = (c.get("was") or {}).get("page")
                out[c["id"]] = {"state": "on" if was in (None, p) else "moved", "page": p}
            continue
        st = {"state": "lost"}
        key = a.get("key") or ""
        if a.get("kind") == "words" and key:
            hold = [q for q, w in windows.items() if key in w]
            if hold:
                st["suggest"] = max(hold)        # (the last page whose first words reach them: the page they are on)
        out[c["id"]] = st
    return out


def empty_pages(doc):
    """Pages of the finished book with nothing printed on them that nobody asked for: not "Blank pages at
    beginning/end", not the left-hand page before a right-hand start, not the back of the front cover picture.
    (Checked after every book is typeset, so an unwanted blank page is reported instead of printed unnoticed.)"""
    bf = doc.bf
    return [p for p in range(1, doc.page + 1) if not bf["content"].get(p) and not bf["userblank"].get(p)
            and not bf.get("planned", {}).get(p) and not bf.get("fullpage", {}).get(p)]


def empty_pages_note(pages):
    # (whole sentences for one page and for several, so each can be translated - BF-002)
    shown = ", ".join(map(str, pages[:12]))
    if len(pages) > 12:
        shown = f"{shown}, \u2026"
    if len(pages) > 1:
        return (f"pages {shown} of the book (counting every page of the print PDF) have nothing printed on them, "
                "and no setting asked for a blank page there. Check the print PDF and the imposed files before "
                "printing; an empty chapter, or a chapter or page with only space in it, can cause this.")
    return (f"page {shown} of the book (counting every page of the print PDF) has nothing printed on it, "
            "and no setting asked for a blank page there. Check the print PDF and the imposed files before "
            "printing; an empty chapter, or a chapter or page with only space in it, can cause this.")


# --------------------------------------------------------------------------
# Contents page
# --------------------------------------------------------------------------
def contents_entries(book, s):
    """The automatic contents: one entry per included part/chapter, in book order.
    [{"uid", "level", "text"}] - text is plain (not markup), exactly as the contents page prints it."""
    chapters = book.active()
    has_parts = any(c.level == 0 for c in chapters)
    out, chap_no, seen_part = [], 0, False
    up = str.upper if s.get("toc_case") == "UPPERCASE" else str
    for ch in chapters:
        if ch.level == 0:
            seen_part = True
            title = apply_case(ch.title, s["title_case"])
            lbl = ch.label
            disp = f"{lbl} \u2014 {title}" if lbl and title else (title or lbl)
            out.append({"uid": ch.uid, "level": 0, "text": apply_case(disp, s["toc_case"])})
            continue
        chap_no += 1
        tn = s.get("toc_numbers", "None")
        tt = apply_case(ch.title, s["toc_case"])
        # The "Chapter N:" prefix and a chapter's own label follow UPPERCASE too (Title Case
        # leaves them as they are, so labels such as "CHAPTER IV" keep their numerals).
        if ch.label:
            text = f"{up(ch.label)} \u2014 {tt}" if tt else up(ch.label)
        elif tn == "Number (1.)":
            text = f"{chap_no}. {tt}"
        elif tn == "Chapter N:":
            # (in the book's chosen language, like the chapter number lines: it stayed English)
            text = f"{up(auto_label('Chapter 1', chap_no, bf_core.label_language(s)))}: {tt}"
        else:
            text = tt
        out.append({"uid": ch.uid, "level": 1 if (has_parts and seen_part) else 0, "text": text})
    if bf_matter.notes_appendix(book, s) is not None:      # author's notes collected at the end (BF-008)
        out.append({"uid": bf_matter.NOTES_APPENDIX_UID, "level": 0,
                    "text": apply_case(bf_core.book_word(s, bf_matter.NOTES_APPENDIX_TITLE), s["toc_case"])})
    return out


def contents_rows(auto, edits):
    """Every entry for the "Edit contents" window, hidden ones included, in display order:
    [{"uid", "custom", "auto", "title", "page", "show", "level", "auto_level", "markup", "space"}].
    "markup" (fonts, bold... set in Specific Text Edit) and "space" (points above) are None/0 unless set.

    auto: contents_entries(); edits: the book's saved changes (see Book.toc). "title"/"page" are None/""
    unless the user typed them. Chapters added since the contents was edited appear after the chapter
    before them; edits for chapters that no longer exist are dropped."""
    def fresh(a):
        return {"uid": a["uid"], "custom": False, "auto": a["text"], "title": None, "page": "",
                "show": True, "level": a["level"], "auto_level": a["level"], "markup": None, "space": 0}

    def look(r, ed):
        r["markup"] = ed.get("markup") or None
        try:
            r["space"] = max(0, min(int(ed.get("space") or 0), 72))
        except (TypeError, ValueError):
            r["space"] = 0
        return r
    if not edits:
        return [fresh(a) for a in auto]
    by_uid = {a["uid"]: a for a in auto}
    rows, seen = [], set()
    for ed in edits:
        if ed.get("custom"):
            if (ed.get("title") or "").strip():
                lvl = int(ed.get("level") or 0)
                rows.append(look({"uid": None, "custom": True, "auto": "", "title": ed["title"].strip(),
                                  "page": (ed.get("page") or "").strip(), "show": bool(ed.get("show", True)),
                                  "level": lvl, "auto_level": lvl}, ed))
            continue
        a = by_uid.get(ed.get("uid"))
        if a is None or a["uid"] in seen:
            continue                                   # that chapter was deleted or left out
        seen.add(a["uid"])
        r = fresh(a)
        title = ed.get("title")
        r["title"] = title.strip() if isinstance(title, str) and title.strip() else None
        r["page"] = (ed.get("page") or "").strip()
        r["show"] = bool(ed.get("show", True))
        if ed.get("level") is not None:
            r["level"] = int(ed["level"])
        rows.append(look(r, ed))
    for i, a in enumerate(auto):                       # chapters the edits don't know about yet
        if a["uid"] in seen:
            continue
        at = 0
        for prev in reversed(auto[:i]):
            pos = next((k for k, r in enumerate(rows) if r["uid"] == prev["uid"]), None)
            if pos is not None:
                at = pos + 1
                break
        rows.insert(at, fresh(a))
        seen.add(a["uid"])
    return rows


def rows_to_edits(rows, auto):
    """The rows of the "Edit contents" window -> what is saved in the book ([] = automatic contents)."""
    key = lambda r: (r["uid"], r["custom"], r["title"], r["page"], r["show"], r["level"],   # noqa: E731
                     r.get("markup") or None, r.get("space") or 0)
    if [key(r) for r in rows] == [key(r) for r in contents_rows(auto, [])]:
        return []
    out = []
    for r in rows:
        if r["custom"]:
            e = {"custom": True, "title": r["title"], "page": r["page"], "level": r["level"], "show": r["show"]}
        else:
            e = {"uid": r["uid"], "title": r["title"], "page": r["page"], "show": r["show"],
                 "level": None if r["level"] == r["auto_level"] else r["level"]}
        if r.get("markup"):
            e["markup"] = r["markup"]
        if r.get("space"):
            e["space"] = r["space"]
        out.append(e)
    return out


def merged_contents_page(p_keep, p_gone, choice=None):
    """The page number typed for the surviving chapter's contents entry after another chapter is merged into
    it (p_keep / p_gone: the numbers typed for the two entries, '' = none). Only the absorbed chapter had one:
    it is kept (moved to the surviving entry). Both had different ones: choice, the one the user picked.
    Otherwise None: the surviving entry stays as it is."""
    if p_gone and p_keep and p_gone != p_keep:
        return choice
    if p_gone and not p_keep:
        return p_gone
    return None


def merge_contents_edits(edits, keep_uid, gone_uid, page=None):
    """Book.toc after the chapter gone_uid is merged into the chapter keep_uid ("Merge into previous").
    The absorbed chapter's entry goes: its typed text, formatting and hidden setting belonged to a heading
    that is no longer a chapter. page (see merged_contents_page), when given, becomes the surviving entry's
    typed page number. The surviving chapter keeps its uid, so its entry stays attached to it when it is
    renamed or moved. A typed number is only what the contents page prints beside the entry - it never
    moves the chapter. Returns a new list; the one given is not changed."""
    out, at = [], None
    for e in edits or []:
        if not e.get("custom") and e.get("uid") == gone_uid:
            at = len(out)
            continue
        out.append(dict(e))
    if page:
        k = next((n for n, e in enumerate(out) if not e.get("custom") and e.get("uid") == keep_uid), None)
        if k is None:            # the surviving chapter had no saved entry: one where the absorbed entry was
            out.insert(len(out) if at is None else at,
                       {"uid": keep_uid, "title": None, "page": page, "show": True, "level": None})
        else:
            out[k]["page"] = page
    return out


def swap_contents_entries(edits, uid_a, uid_b):
    """Book.toc after two chapters swapped places on the Chapters step (Move up / Move down): their contents
    entries swap places too, so an edited contents keeps following the chapter order. Entries added in Edit
    contents stay where they are. Returns a new list."""
    out = [dict(e) for e in edits or []]
    at = {e.get("uid"): n for n, e in enumerate(out) if not e.get("custom")}
    if uid_a in at and uid_b in at:
        a, b = at[uid_a], at[uid_b]
        out[a], out[b] = out[b], out[a]
    return out


def keep_left_out(new, old, book):
    """Contents edits written again from the entries shown (Edit contents, or the contents page in Specific Text
    Edit), plus the saved entries of chapters that are left out for now (unticked on the Chapters step): those
    aren't shown, so they used to be dropped, and a chapter put back lost its typed page number and words.
    Each goes back after the entry it followed. Returns a new list."""
    out_uids = {c.uid for c in getattr(book, "chapters", []) if not c.include}
    old = list(old or [])
    kept = [(n, e) for n, e in enumerate(old) if not e.get("custom") and e.get("uid") in out_uids]
    if not kept:
        return new
    out = [dict(e) for e in new or []]
    for n, e in kept:
        if any(not x.get("custom") and x.get("uid") == e["uid"] for x in out):
            continue
        at = 0
        for prev in reversed(old[:n]):
            pos = next((k for k, x in enumerate(out) if not prev.get("custom") and not x.get("custom")
                        and x.get("uid") == prev.get("uid")), None)
            if pos is not None:
                at = pos + 1
                break
        out.insert(at, dict(e))
    return out


def apply_contents_edits(auto, edits):
    """The entries the contents page prints: auto entries ({"uid", "level", "text", ...}) with the edits
    applied. Typed titles get "edited": True, typed page numbers replace the automatic ones."""
    by_uid = {a["uid"]: a for a in auto}
    out = []
    for r in contents_rows(auto, edits):
        if not r["show"]:
            continue
        if r["custom"]:
            e = {"uid": None, "level": r["level"], "text": r["title"], "page": r["page"], "custom": True,
                 "typed_page": True}
        else:
            e = dict(by_uid[r["uid"]])
            e["level"] = r["level"]
            if r["title"]:
                e["text"], e["edited"] = r["title"], True
            if r["page"]:
                e["page"] = r["page"]
                e["typed_page"] = True      # (printed as typed, never as a page-number picture)
        if r.get("markup"):                 # formatted in Specific Text Edit: that look, with the entry's words
            e["markup"] = bf_matter.restyle(r["markup"], e["text"])
        if r.get("space"):
            e["space"] = r["space"]
        out.append(e)
    return out


class BookTOC(TableOfContents):
    """The contents page: the automatic entries (reported while the chapters are typeset) with the
    changes from "Edit contents" applied. Page numbers are printed as the page shows them (1, 2... or
    i, ii...); a number typed in "Edit contents" replaces the automatic one."""

    folio = None                                       # number pictures, when the page numbers are pictures
    num_size = 0.0                                     # "Page number size" (pt; 0 = the entries' size)
    num_font = None                                    # (2.2.0) the page numbers' own font (None: the entries')
    leader = None                                      # (2.2.0) "line" / "char:X" (None: dots)
    num_after = False                                  # (2.2.0) the number right after the title
    digits = staticmethod(lambda font: font)           # (3.1.0) the font itself, or one that has digits (build_pdf)

    def __init__(self, edits=None, **kw):
        TableOfContents.__init__(self, **kw)
        self.edits = edits or []

    def addEntry(self, level, text, page, key=None, uid=None):
        self._entries.append((level, text, page, key, uid))

    def final_entries(self):
        auto = [{"uid": u, "level": lv, "text": tx, "page": str(pg), "key": k}
                for lv, tx, pg, k, u in self._lastEntries]
        out = apply_contents_edits(auto, self.edits)
        for e in out:
            if e.get("markup"):                          # formatted in Specific Text Edit
                e["text"] = self.markup(self.fix(e["markup"]), e.get("level", 0))
            elif e.get("custom") or e.get("edited"):     # typed in "Edit contents": plain text
                e["text"] = self.markup(esc(e["text"]), e.get("level", 0))
        return out

    pages = 1                                          # pages the contents took in the last pass

    def beforeBuild(self):
        TableOfContents.beforeBuild(self)
        self.pages = 1

    def split(self, availWidth, availHeight):
        parts = TableOfContents.split(self, availWidth, availHeight)
        if len(parts) > 1:
            self.pages += 1
        return parts

    markup = staticmethod(lambda m, level=0: m)        # replaced by the font-coverage helper in build_pdf
    fix = staticmethod(lambda m: m)                    # replaced by build_pdf's font-name helper
    max_entry_h = None                                 # the tallest an entry may be (build_pdf: a third of the page)
    shortened = ()                                     # entries printed shortened (their plain text)

    def _not_too_tall(self, para, e, i, style, width):
        """An entry taller than max_entry_h (a "title" that is really a paragraph or more) can't go into the contents
        table - ReportLab stopped the whole book with a LayoutError. Such an entry is shortened to the words that fit,
        with "..." (the chapter itself keeps its whole title)."""
        if not self.max_entry_h or para.wrap(width, 1e9)[1] <= self.max_entry_h:
            return para
        words = plain(e["text"]).split()
        lo, hi, best = 1, len(words), None
        while lo <= hi:
            mid = (lo + hi) // 2
            cand = esc(" ".join(words[:mid])) + "\u2026"
            if e.get("key"):
                cand = '<a href="#%s">%s</a>' % (e["key"], cand)
            p = Paragraph('%s<onDraw name="drawTOCEntryEnd" label="%d"/>' % (self.markup(cand, e.get("level", 0)), i),
                          style)
            if p.wrap(width, 1e9)[1] <= self.max_entry_h:
                best, lo = p, mid + 1
            else:
                hi = mid - 1
        if best is None:
            return para
        if not isinstance(self.shortened, list):
            self.shortened = []
        if plain(e["text"]) not in self.shortened:
            self.shortened.append(plain(e["text"]))
        return best

    def wrap(self, availWidth, availHeight):
        entries = self.final_entries()
        if not self._lastEntries and not entries:
            entries = [{"level": 0, "text": "Contents", "page": "", "key": None}]

        paras = {}

        def text_left(i):
            """Where the last line of a right-to-left entry ends, on the left; None for other entries."""
            q = paras.get(i)
            if q is None or getattr(q.style, "_bf_dir", "") != "R" or not getattr(getattr(q, "blPara", None), "lines", None):
                return None
            ln = q.blPara.lines[-1]
            free = ln.extraSpace if hasattr(ln, "extraSpace") else ln[0]
            return q.style.leftIndent + max(0.0, free)

        def drawTOCEntryEnd(canvas, kind, label):
            e = entries[int(label)]
            if not e.get("page"):
                return
            left = text_left(int(label))
            style = self.getLevelStyle(e["level"])
            nf = self.digits(self.num_font or style.fontName)
            if nf != (self.num_font or style.fontName):
                style = ParagraphStyle(style.name + "_n", parent=style, fontName=nf)
            dot = " . " if (self.dotsMinLevel >= 0 and e["level"] >= self.dotsMinLevel) else ""
            f = self.folio
            if f is not None and f.pictures and not e.get("typed_page") and str(e["page"]).isdigit() and \
                    bf_folio.draw_contents_number(f, canvas, style, int(e["page"]), availWidth,
                                                  (f" {self.leader[5:6]} " if dot and (self.leader or "").startswith(
                                                      "char:") else dot), e.get("key"), self.num_size, left):
                return                                   # the page's number pictures, as on the page itself
            if self.num_size or self.num_font or self.leader or self.num_after or left is not None:
                draw_contents_text_number(canvas, style, str(e["page"]), availWidth, dot, e.get("key"),
                                          self.num_size or style.fontSize,
                                          font=nf if self.num_font else None, leader=self.leader,
                                          after=self.num_after, left=left)
                return
            drawPageNumbers(canvas, style, [(e["page"], e.get("key"))], availWidth, availHeight, dot)
        self.canv.setNamedCB("drawTOCEntryEnd", drawTOCEntryEnd)
        data = []
        for i, e in enumerate(entries):
            style = self.getLevelStyle(e["level"])
            text = e["text"]
            if e.get("key"):
                text = '<a href="#%s">%s</a>' % (e["key"], text)
            try:
                para = Paragraph('%s<onDraw name="drawTOCEntryEnd" label="%d"/>' % (text, i), style)
            except Exception:
                para = Paragraph('%s<onDraw name="drawTOCEntryEnd" label="%d"/>' % (esc(plain(text)), i), style)
            para = paras[i] = self._not_too_tall(para, e, i, style, availWidth)
            if style.spaceBefore:
                data.append([Spacer(1, style.spaceBefore)])
            if e.get("space"):                           # space above this entry (Specific Text Edit)
                data.append([Spacer(1, float(e["space"]))])
            data.append([para])
        if not data:
            data = [[Spacer(1, 1)]]
        self._table = Table(data, colWidths=(availWidth,), style=self.tableStyle)
        self.width, self.height = self._table.wrapOn(self.canv, availWidth, availHeight)
        return self.width, self.height


def _dots_right_of(canvas, style, dot, a, b, y):
    """The leader of a right-to-left contents entry: from its number to its words."""
    n = max(0, int((b - a) / pdfmetrics.stringWidth(dot, style.fontName, style.fontSize)))
    if n:
        tx = canvas.beginText(a, y)
        tx.setFont(style.fontName, style.fontSize)
        tx.setFillColor(style.textColor)
        tx.textLine(n * dot)
        canvas.drawText(tx)


def draw_contents_text_number(canvas, style, page, availWidth, dot, key, size, font=None, leader=None, after=False, left=None):
    """A contents entry's page number as text at "Page number size" (size pt, on the entry's baseline), right-
    aligned in the number column, the dot leaders before it at the entries' size (as drawPageNumbers does).
    (2.2.0) font: the numbers' own font; leader: "line" or "char:X" instead of dots; after: the number right after
    the title (no leader). left: a right-to-left entry, whose words end there: the number stands at the left edge."""
    x, y = canvas._curr_tx_info["cur_x"], canvas._curr_tx_info["cur_y"]
    fname = font or style.fontName
    w = pdfmetrics.stringWidth(page, fname, size)
    if left is not None:
        while w > left - 2 and size > 1.0:
            size *= 0.9
            w = pdfmetrics.stringWidth(page, fname, size)
        nx = left - style.fontSize * 0.5 - w if after else 0
        dot = f" {leader[5:6]} " if dot and (leader or "").startswith("char:") else dot
        if dot and leader == "line" and not after:
            a, b = w + style.fontSize * 0.4, left - style.fontSize * 0.4
            if b - a > style.fontSize:
                canvas.saveState()
                canvas.setStrokeColor(style.textColor)
                canvas.setLineWidth(max(0.3, style.fontSize / 24))
                canvas.line(a, y + style.fontSize * 0.05, b, y + style.fontSize * 0.05)
                canvas.restoreState()
        elif dot and not after:
            _dots_right_of(canvas, style, dot, w, left, y)
        tx = canvas.beginText(nx, y)
        tx.setFont(fname, size)
        tx.setFillColor(style.textColor)
        tx.textLine(page)
        canvas.drawText(tx)
        if key:
            canvas.linkRect("", key, (nx, y, nx + w, y + size), relative=1)
        return
    if after:
        nx = x + style.fontSize * 0.5
        tx = canvas.beginText(nx, y)
        tx.setFont(fname, size)
        tx.setFillColor(style.textColor)
        tx.textLine(page)
        canvas.drawText(tx)
        if key:
            canvas.linkRect("", key, (nx, y, nx + w, y + size), relative=1)
        return
    while w > availWidth - x and size > 1.0:               # (too wide: smaller, as drawPageNumbers does)
        size *= 0.9
        w = pdfmetrics.stringWidth(page, fname, size)
    if dot and leader == "line":
        a, b = x + style.fontSize * 0.4, availWidth - w - style.fontSize * 0.4
        if b - a > style.fontSize:
            canvas.saveState()
            canvas.setStrokeColor(style.textColor)
            canvas.setLineWidth(max(0.3, style.fontSize / 24))
            canvas.line(a, y + style.fontSize * 0.05, b, y + style.fontSize * 0.05)
            canvas.restoreState()
        dot = ""
    elif dot and (leader or "").startswith("char:"):
        dot = f" {leader[5:6]} "
    if dot:
        dotw = pdfmetrics.stringWidth(dot, style.fontName, style.fontSize)
        n = max(0, int((availWidth - x - w) / dotw))
        if n:
            tx = canvas.beginText(availWidth - w - n * dotw, y)
            tx.setFont(style.fontName, style.fontSize)
            tx.setFillColor(style.textColor)
            tx.textLine(n * dot)
            canvas.drawText(tx)
    tx = canvas.beginText(availWidth - w, y)
    tx.setFont(fname, size)
    tx.setFillColor(style.textColor)
    tx.textLine(page)
    canvas.drawText(tx)
    if key:
        canvas.linkRect("", key, (availWidth - w, y, availWidth, y + size), relative=1)


TOC_SPACING = ["Automatic (avoid a nearly empty last page)", "Normal", "Compact"]
# (2.2.0) the automatic contents page's own look (Book Structure > Contents page; PDF): choices and their "as before"
TOC_SAME_ENTRIES = "Same as the entries"
TOC_LEADERS = ["Dots", "Line", "My own character"]
TOC_NUM_POS = ["At the right edge", "After the title"]


def _pt_setting(s, key, hi):
    try:
        v = float(s.get(key) or 0)
    except (TypeError, ValueError):
        return 0.0
    return min(v, hi) if v == v and v > 0 else 0.0


def contents_look(s, log=lambda m: None):
    """(2.2.0) The contents page's own look from its settings: {"font": (R, B), "num_font", "gap" (pt between
    entries), "indent" (pt for each level), "leader" ("line" / "char:X"), "after" (number after the title)} - only
    what isn't automatic, so {} is the look as before."""
    look = {}
    f = s.get("toc_font") or SAME_BODY
    if f != SAME_BODY:
        try:
            fam = resolve(f, s, log)
            look["font"] = (fam[0], fam[1])
        except Exception:
            pass
    nf = s.get("toc_num_font") or TOC_SAME_ENTRIES
    if nf != TOC_SAME_ENTRIES:
        try:
            look["num_font"] = resolve(nf, s, log)[0]
        except Exception:
            pass
    gap = _pt_setting(s, "toc_entry_gap", 72.0)
    if gap:
        look["gap"] = gap
    ind = _pt_setting(s, "toc_indent", 3.0)
    if ind:
        look["indent"] = ind * inch
    leader = s.get("toc_leader") or TOC_LEADERS[0]
    if leader == "Line":
        look["leader"] = "line"
    elif leader == "My own character":
        ch = (s.get("toc_leader_char") or "").strip()[:1]
        if ch and ch != ".":
            look["leader"] = "char:" + ch
    if s.get("toc_num_pos") == TOC_NUM_POS[1]:
        look["after"] = True
    return look


def contents_title_look(s, HT, ts, log=lambda m: None):
    """(2.2.0) The contents heading's (font, size, space under it): its own, or as before (headings font, chapter
    title size, 20 pt)."""
    f = s.get("toc_title_font") or SAME_HEAD
    font = HT
    if f == SAME_BODY:
        font = font_roles(s, log)[0][0]
    elif f != SAME_HEAD:
        try:
            fam = resolve(f, s, log)
            font = fam[1] if s.get("heading_bold", True) else fam[0]
        except Exception:
            pass
    return font, _pt_setting(s, "toc_title_size", 120.0) or ts, _pt_setting(s, "toc_title_gap", 144.0) or 20.0


def _own_look(styles, look, num=None):
    """Contents styles with the contents page's own spacing and indent (contents_look); unchanged without them."""
    if not look or ("gap" not in look and "indent" not in look):
        return styles
    ts0, tsP, ts1, table, fs = styles
    if "gap" in look:
        g = look["gap"]
        leading, right = _number_room(fs, fs * 1.2, num)
        ts0 = ParagraphStyle("toc0", parent=ts0, leading=leading, spaceBefore=g, rightIndent=right)
        tsP = ParagraphStyle("tocP", parent=ts0, fontName=tsP.fontName, spaceBefore=g + 6)
        ts1 = ParagraphStyle("toc1", parent=ts0, leftIndent=ts1.leftIndent)
        table = TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("LEFTPADDING", (0, 0), (-1, -1), 0),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                            ("TOPPADDING", (0, 0), (-1, -1), 0),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 0)])
    if "indent" in look:
        ts1 = ParagraphStyle("toc1", parent=ts1, leftIndent=look["indent"])
    return ts0, tsP, ts1, table, fs


def contents_number(s, folio, R):
    """"Page number size" of the contents page: None when it is 0 (the numbers at the entries' size, as before),
    else {"size": pt, "folio": the page numbers' pictures, "font": the contents' font}."""
    try:
        size = float(s.get("toc_num_size") or 0)
    except (TypeError, ValueError):
        size = 0.0
    if not size == size or size <= 0:
        return None
    return {"size": min(size, TOC_NUM_SIZE_MAX), "folio": folio, "font": R}


TOC_NUM_SIZE_MAX = 72.0           # pt: the biggest contents page number
TOC_ENTRY_SIZE_RANGE = (6.0, 36.0)  # pt: the contents' entries with "Entry text size"


def contents_size(s, size):
    """The size the contents page's look is worked out from (contents_styles: entries at 0.92 x this): the body
    text's size, or - with "Entry text size" (pt, 0 = automatic) - the size that puts the entries at that size.
    Returns (that size, whether the entries' size was chosen)."""
    try:
        e = float(s.get("toc_entry_size") or 0)
    except (TypeError, ValueError):
        e = 0.0
    if not e == e or e <= 0:
        return size, False
    e = max(TOC_ENTRY_SIZE_RANGE[0], min(TOC_ENTRY_SIZE_RANGE[1], e))
    return e / 0.92, True


def _number_room(fs, leading, num):
    """(line spacing, page-number column) of the contents' entries: as given, or - with a "Page number size" -
    taller lines and a wider column where the numbers need them (so a big number never reaches another entry or
    the title beside it)."""
    right = 0.45 * inch
    if num:
        w, h = bf_folio.contents_number_box(num["folio"], num["size"], num["font"], fs)
        leading = max(leading, h + fs * 0.25)
        right = max(right, w + 6)
    return leading, right


def contents_styles(R, B, size, variant, num=None, look=None):
    """Paragraph and table styles of the contents page. variant 0 = normal; higher = tighter (less space
    between entries first, then slightly smaller type - never below 8 pt). num: contents_number (bigger page
    numbers: taller lines and a wider number column, see _number_room). look: contents_look (2.2.0)."""
    if look and look.get("font"):
        R, B = look["font"]
    fs = size * (0.92 if variant < 4 else 0.85)
    leading = {0: size * 1.45, 1: size * 1.45, 2: size * 1.3, 3: size * 1.2, 4: fs * 1.2}[variant]
    leading, right = _number_room(fs, leading, num)
    gap = 1 if variant == 0 else 0
    ts0 = ParagraphStyle("toc0", fontName=R, fontSize=fs, leading=leading,
                         leftIndent=0, firstLineIndent=0, spaceBefore=gap, rightIndent=right)
    tsP = ParagraphStyle("tocP", parent=ts0, fontName=B, spaceBefore=8 if variant == 0 else 5)
    ts1 = ParagraphStyle("toc1", parent=ts0, leftIndent=0.3 * inch)
    table = TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 0),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                        ("TOPPADDING", (0, 0), (-1, -1), gap),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), gap)])
    return _own_look((ts0, tsP, ts1, table, fs), look, num)


def contents_styles_sized(R, B, fs, leading, gap, part_gap, num=None, look=None):
    """Contents styles with the given type size, line spacing, space between entries and space above part
    entries (used by "Fit contents on one page"; the same structure as contents_styles)."""
    if look and look.get("font"):
        R, B = look["font"]
    leading, right = _number_room(fs, leading, num)
    ts0 = ParagraphStyle("toc0", fontName=R, fontSize=fs, leading=leading,
                         leftIndent=0, firstLineIndent=0, spaceBefore=gap, rightIndent=right)
    tsP = ParagraphStyle("tocP", parent=ts0, fontName=B, spaceBefore=part_gap)
    ts1 = ParagraphStyle("toc1", parent=ts0, leftIndent=0.3 * inch)
    table = TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 0),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                        ("TOPPADDING", (0, 0), (-1, -1), gap),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), gap)])
    return _own_look((ts0, tsP, ts1, table, fs), look, num)


def contents_height(entries, styles, has_parts, width):
    """The height of the contents list (without its heading) laid out exactly as the contents page draws it
    (BookTOC.wrap): the same paragraphs, styles, space above entries and table."""
    ts0, tsP, ts1, table_style, _fs = styles
    data = []
    for e in entries:
        st = ts1 if e["level"] >= 1 else (tsP if has_parts else ts0)
        try:
            para = Paragraph(e["text"], st)
        except Exception:
            para = Paragraph(esc(plain(e["text"])), st)
        if st.spaceBefore:
            data.append([Spacer(1, st.spaceBefore)])
        if e.get("space"):
            data.append([Spacer(1, float(e["space"]))])
        data.append([para])
    if not data:
        return 0.0
    tbl = Table(data, colWidths=(width,), style=table_style)
    return tbl.wrap(width, 1e9)[1]


# "Fit contents on one page": how far the contents page may be tightened before it counts as not fitting.
TOC_FIT_MIN_SIZE = 8.0            # pt, never smaller than this ...
TOC_FIT_MIN_SCALE = 0.7           # ... nor than this x the body text size
TOC_FIT_MIN_LEADING = 1.15        # line spacing (x the contents type size): lines never touch
TOC_FIT_TITLE_GAP = 6.0           # pt below the contents heading at the most (normally 20)


def fit_contents(entries, R, B, size, variant, has_parts, width, room, title_gap, num=None, look=None):
    """"Fit contents on one page": the least change to the contents page's look that puts every entry on one
    page. room = the height below the contents heading on its page; title_gap = the space under the heading;
    variant = the look the contents have without the option (Normal, Compact, or what Automatic chose).
    Tried in this order, the first that fits is used:
      0. that look (contents_styles(variant)): nothing changes if it already fits;
      1. less space between entries (and above part entries);
      2. tighter line spacing, down to 1.15 x the type size;
      3. smaller type, in 0.25 pt steps, down to max(8 pt, 0.7 x the body text size);
      4. less space under the contents heading (20 -> 6 pt), with the largest type that then fits.
    Entries are never left out, cut or overlapped (the same table as the contents page; titles wrap) and the
    body text, chapter titles and margins are not touched. Returns a dict: fits, styles (None when it doesn't
    fit), title_gap, step (0-4), size, leading, room, need (the height at the most compact readable look)."""
    base = contents_styles(R, B, size, variant, num, look)
    h0 = contents_height(entries, base, has_parts, width)
    out = {"fits": True, "styles": base, "title_gap": title_gap, "step": 0, "size": base[0].fontSize,
           "leading": base[0].leading, "room": room, "need": h0, "normal": h0}
    if h0 <= room - 0.5:
        return out
    fs0, lead0 = base[0].fontSize, base[0].leading
    part0 = base[1].spaceBefore
    floor = max(TOC_FIT_MIN_SIZE, TOC_FIT_MIN_SCALE * size)
    cands = []                                         # (step, fs, leading, gap, part_gap) in order
    for pg in sorted({min(part0, 4.0), 2.0}, reverse=True):
        cands.append((1, fs0, lead0, 0, pg))
    lead = lead0
    while lead * 0.95 >= fs0 * TOC_FIT_MIN_LEADING:
        lead *= 0.95
        cands.append((2, fs0, lead, 0, 2.0))
    cands.append((2, fs0, fs0 * TOC_FIT_MIN_LEADING, 0, 2.0))
    fs = fs0
    while fs - 0.25 >= floor - 1e-6:
        fs -= 0.25
        cands.append((3, fs, fs * TOC_FIT_MIN_LEADING, 0, 2.0))
    if floor < fs0 and abs(fs - floor) > 1e-6:
        cands.append((3, floor, floor * TOC_FIT_MIN_LEADING, 0, 2.0))
    for gap_now, extra, step4 in ((title_gap, 0.0, False), (min(title_gap, TOC_FIT_TITLE_GAP),
                                                          title_gap - min(title_gap, TOC_FIT_TITLE_GAP), True)):
        if step4 and extra <= 0:
            continue
        # (the heights only grow with the type size, so the largest size that fits is found by halving)
        ok = lambda c: contents_height(entries, contents_styles_sized(R, B, c[1], c[2], c[3], c[4], num, look),  # noqa
                                       has_parts, width) <= room + extra - 0.5
        lo, hi = 0, len(cands) - 1
        if not ok(cands[hi]):
            last = cands[hi]
            out.update(need=contents_height(entries, contents_styles_sized(R, B, *last[1:], num, look), has_parts,
                                            width))
            continue
        while lo < hi:                                 # the first (least changed) candidate that fits
            mid = (lo + hi) // 2
            if ok(cands[mid]):
                hi = mid
            else:
                lo = mid + 1
        step, fs, lead, gap, pg = cands[lo]
        out.update(fits=True, styles=contents_styles_sized(R, B, fs, lead, gap, pg, num, look), title_gap=gap_now,
                   step=4 if step4 else step, size=fs, leading=lead)
        return out
    out.update(fits=False, styles=None, floor=min(floor, fs0))
    return out


def contents_fit_note(fit, ahead=False):
    """What "Fit contents on one page" did, in words (the log, the printing notes and the preview; ahead=True:
    what it will do, for the Front & back step)."""
    if fit.get("fits"):
        bits = []
        if fit["step"] >= 1:
            bits.append("less space between entries")
        if fit["step"] >= 2:
            bits.append(f"line spacing {fit['leading']:.3g} pt")
        if fit["step"] >= 3:
            bits.append(f"type {fit['size']:.3g} pt")
        if fit["step"] >= 4:
            bits.append("less space under the heading")
        return ", ".join(bits) or "it fits as it is"
    pages = fit.get("pages")
    floor, need = f"{fit.get('floor', TOC_FIT_MIN_SIZE):.3g}", f"{fit['need'] / max(1.0, fit['room']):.1f}"
    # (whole sentences for each case, so each can be translated - BF-002)
    if ahead and pages:
        so = f"so it will keep its normal look over {pages} pages"
    elif ahead:
        so = "so it will keep its normal look over more than one page"
    elif pages:
        so = f"so it keeps its normal look over {pages} pages"
    else:
        so = "so it keeps its normal look over more than one page"
    return ("Fit contents on one page: the contents list is too long for one page. Even at its most compact "
            f"readable look (tighter spacing, type down to {floor} pt) it would need about {need} pages, "
            + so + ", as without this option (nothing is "
            "left out). To get it onto one page: shorten long chapter titles, hide entries you don't need there "
            "(Edit contents), or choose a bigger book page or smaller margins. Or untick \u201cFit contents on "
            "one page\u201d if more contents pages are fine.")


def number_band(s, R="Times-Roman", book=None):
    """BF-004: the height (pt) of the band a page number takes out of the text area when the text flows around it
    (for "Fit contents on one page": the contents page has its number too). 0 when the option is off or the number
    is in a margin. Worked out for a three-digit number on a right-hand page (the height doesn't depend on the
    digits; the band is the same on left-hand pages). (2.5.0) With odd / even page designs: the odd pages' number."""
    pdes = bf_design.page_designs(book) if book is not None else None
    if pdes is not None:
        it = bf_design.number_item(pdes[0])
        if it is None or it.get("text_mode", "around") != "around":
            return 0.0
        try:
            pw, ph = page_size_inches(s)
            W, H = pw * inch, ph * inch
            mt, mb = float(s["margin_top"]) * inch, float(s["margin_bottom"]) * inch
            mi, mo = float(s["margin_inner"]) * inch, float(s["margin_outer"]) * inch
            lead = float(s["body_size"]) * float(s["line_spacing"])
        except (ValueError, KeyError, TypeError):
            return 0.0
        x, y, w, h = bf_design.box(it, W, H)
        size = bf_design.num(it.get("size"), bf_design.MIN_SIZE, bf_design.MAX_SIZE, 10.0)
        bw = pdfmetrics.stringWidth(str(it.get("before") or "") + "000" + str(it.get("after") or ""), R, size)
        z = bf_folio.wrap_zone(x + w / 2, y + h / 2, bw, size, (mi, mb, W - mo, H - mt),
                               bf_design.num(it.get("clear"), 0.0, 144.0, 6.0), lead,
                               bf_design.num(it.get("min_w"), 0.0, 20.0, 1.5) * inch)
        return 0.0 if z is None else z["zone"][3] - z["zone"][1]
    if s.get("pn_position") != bf_folio.CUSTOM or not s.get("pn_custom_wrap"):
        return 0.0
    try:
        pw, ph = page_size_inches(s)
        W, H = pw * inch, ph * inch
        mt, mb = float(s["margin_top"]) * inch, float(s["margin_bottom"]) * inch
        mi, mo = float(s["margin_inner"]) * inch, float(s["margin_outer"]) * inch
        custom = bf_folio.custom_values(s)
        size = float(s["body_size"])
        lead = size * float(s["line_spacing"])
    except (ValueError, KeyError, TypeError):
        return 0.0
    nsize = max(9.0, size * 0.8)
    clear, min_w = bf_folio.wrap_settings(s)
    px, py = bf_folio.custom_point(custom, True, W, H)
    z = bf_folio.wrap_zone(px, py, pdfmetrics.stringWidth("000", R, nsize), nsize, (mi, mb, W - mo, H - mt), clear,
                           lead, min_w)
    return 0.0 if z is None else z["zone"][3] - z["zone"][1]


_FIT_SEEN = {}                    # (3.1.0) contents_fit_estimate's last answers


def contents_fit_estimate(book, s, log=lambda m: None):
    """Whether the contents would fit on one page, worked out the way build_pdf does it but without typesetting
    the book (for the Front & back step, before a preview): None when there is no contents page, else a dict
    like fit_contents' plus "pages" (how many pages the contents take with the option off) and "asked"."""
    if book is None or not s.get("toc") or getattr(book, "fixed_pdf", "") or bf_design.in_use(book, "contents"):
        return None
    pw, ph = page_size_inches(s)
    fw = (pw - float(s["margin_inner"]) - float(s["margin_outer"])) * inch
    fh = (ph - float(s["margin_top"]) - float(s["margin_bottom"])) * inch
    if fw < 1.5 * inch or fh < 2 * inch:
        return None
    (R, B, _i, _bi), (HR, HB, _hi, _hbi), _d = font_roles(s, log)
    HT = HB if s.get("heading_bold", True) else HR
    size, ts = float(s["body_size"]), float(s["title_size"])
    look = contents_look(s, log)                                     # (2.2.0: the contents' own look)
    t_font, t_size, gap = contents_title_look(s, HT, ts, log)
    title = Paragraph(esc(bf_core.setting_word(s, "toc_title")), ParagraphStyle("toct", fontName=t_font,
                                                                               fontSize=t_size, leading=t_size * 1.3))
    room = fh - title.wrap(fw, fh)[1] - gap - number_band(s, R, book)   # (BF-004: the number's band is taken)
    fb_names, emoji_plan = fallback_setup(book, s, R, lambda m: None)
    cov = Coverage(look.get("font", (R,))[0], fb_names, emoji_plan)

    def fonts(m):                                      # editor fonts by name -> fonts the PDF can use
        return re.sub(r'<font face="([^"]+)"', lambda x: '<font face="%s"' % (
            html.unescape(x.group(1)) if html.unescape(x.group(1)) in pdfmetrics.getRegisteredFontNames() else R), m)
    shown = [dict(e, text=fonts(e["markup"]) if e.get("markup") else esc(e["text"]))
             for e in apply_contents_edits(contents_entries(book, s), book.toc)]
    if not shown:
        return None
    has_parts = any(c.level == 0 for c in book.active())
    spacing = s.get("toc_spacing", TOC_SPACING[0])
    variant = 2 if spacing == "Compact" else 0
    # (3.1.0) asked for again and again while nothing about the contents has changed (the Front & back step, Forgemaster): with
    # very many chapters the window stood still for seconds each time
    key = repr((shown, room, fw, fh, R, B, size, variant, gap, look, has_parts, emoji_plan is not None, fb_names,
                sorted((k, v) for k, v in s.items() if k.startswith(("toc", "pn_")))))
    old = _FIT_SEEN.get(key)
    if old is not None:
        return dict(old)
    num = contents_number(s, bf_folio.Folio(s, book), R)            # ("Page number size")
    size, chosen = contents_size(s, size)                           # ("Entry text size")
    if spacing.startswith("Automatic") and len(shown) > 1:          # (the look without the option)
        v, _base = automatic_contents_variant(shown, R, B, size, has_parts, fw, room, fh, num, chosen, look)
        variant = variant if v is None else v
    fit = fit_contents([dict(e, text=cov.apply(e["text"], size)) for e in shown], R, B, size, variant, has_parts, fw,
                       room, gap, num, look)
    fit["pages"] = len(contents_pages(shown, contents_styles(R, B, size, variant, num, look), has_parts, fw, room,
                                      fh))
    fit["asked"] = bool(s.get("toc_one_page"))
    fit["styles"] = None
    while len(_FIT_SEEN) > 5:
        _FIT_SEEN.pop(next(iter(_FIT_SEEN)), None)
    _FIT_SEEN[key] = dict(fit)
    return fit


def automatic_contents_variant(entries, R, B, size, has_parts, width, first_h, h, num=None, chosen=False, look=None):
    """"Contents spacing: Automatic": the tighter look (contents_styles variant 1-4, type never below 8 pt) that
    keeps the last few entries from sitting alone on a page, or None for the normal look; and the entries per
    page with the normal look. chosen: the entries' size was chosen ("Entry text size"): only the spacing is
    tightened, never the type (variant 4)."""
    base = contents_pages(entries, contents_styles(R, B, size, 0, num, look), has_parts, width, first_h, h)
    cap = max(base)
    if len(base) > 1 and base[-1] <= max(3, -(-cap // 4)):
        for v in ((1, 2, 3) if chosen else (1, 2, 3, 4)):
            sty = contents_styles(R, B, size, v, num, look)
            if sty[4] < 8:
                break
            if len(contents_pages(entries, sty, has_parts, width, first_h, h)) < len(base):
                return v, base
    return None, base


def contents_pages(entries, styles, has_parts, width, first_h, h):
    """How the contents table splits over pages: [entries on page 1, entries on page 2, ...]."""
    ts0, tsP, ts1, table_style, _fs = styles
    data, rows_entry = [], []
    for e in entries:
        st = ts1 if e["level"] >= 1 else (tsP if has_parts else ts0)
        if st.spaceBefore:
            data.append([Spacer(1, st.spaceBefore)])
            rows_entry.append(False)
        if e.get("space"):
            data.append([Spacer(1, float(e["space"]))])
            rows_entry.append(False)
        data.append([Paragraph(e["text"] + " 000", st)])
        rows_entry.append(True)
    if not data:
        return [0]
    tbl = Table(data, colWidths=(width,), style=table_style)
    counts, avail, start = [], first_h, 0
    for _ in range(500):
        _w, ht = tbl.wrap(width, avail)
        n_rows = len(tbl._cellvalues)
        if ht <= avail + 0.1:
            counts.append(sum(rows_entry[start:start + n_rows]))
            break
        parts = tbl.split(width, avail)
        if len(parts) < 2:
            counts.append(sum(rows_entry[start:start + n_rows]))
            break
        k = len(parts[0]._cellvalues)
        counts.append(sum(rows_entry[start:start + k]))
        start += k
        tbl, avail = parts[1], h
    return counts


_ONE_AT_A_TIME = threading.RLock()        # (3.0) the live page, a picture's sample and a preview each have a thread: in turn


_SCREEN = threading.local()               # (3.1.0) .on: this thread is making pages that are only looked at


class _PdfConfig:
    """(3.1.0) ReportLab's settings for its PDF writer. Pages made for the screen only (s["_screen"]: the live page, a picture's
    sample) leave out the step that writes everything in letters (ASCII 85): with a big photo it took seconds, and the window
    stood still meanwhile. Every file you get is written exactly as before."""

    def __getattr__(self, name):
        return getattr(rl_config, name)

    @property
    def useA85(self):                                            # noqa: N802  (ReportLab's name)
        return 0 if getattr(_SCREEN, "on", False) else rl_config.useA85


pdfdoc.rl_config = _PdfConfig()


def _in_turn(fn):
    @functools.wraps(fn)
    def run(book, s, *a, **k):
        with _ONE_AT_A_TIME:
            _SCREEN.on = bool(s.get("_screen"))
            try:
                return fn(book, s, *a, **k)
            finally:
                _SCREEN.on = False
    return run


# Type sizes and spacings a page can be made with (far wider than anything readable): 0 pt stopped with "float division by
# zero", and a slip of the finger such as 0.13 for 13 took all of the computer's memory.
SIZE_RANGES = {"body_size": (2, 200), "line_spacing": (0.5, 10), "title_size": (2, 400), "sub_size": (2, 400),
               "para_space": (0, 400), "indent": (0, 20), "notes_pages": (0, 500),
               "margin_inner": (0, 40), "margin_outer": (0, 40), "margin_top": (0, 40), "margin_bottom": (0, 40)}


@_in_turn
def build_pdf(book, s, out_path, log=print, progress=None):
    """Typeset the book into out_path; returns the page count. progress: a Progress (the window's page
    count and Cancel), or None."""
    pw, ph = page_size_inches(s)
    W, H = pw * inch, ph * inch
    mt, mb = float(s["margin_top"]) * inch, float(s["margin_bottom"]) * inch
    mi, mo = float(s["margin_inner"]) * inch, float(s["margin_outer"]) * inch
    fw, fh = W - mi - mo, H - mt - mb
    if fw < 1.5 * inch or fh < 2 * inch:
        raise ValueError(f"Margins are too large for this book page size: they leave {max(0.0, fw) / inch:.2f} \u00d7 "
                         f"{max(0.0, fh) / inch:.2f} inches for the text, and at least 1.5 \u00d7 2 inches is needed. "
                         "Make the margins smaller (Page Design step).")
    bf_core.check_ranges(s, SIZE_RANGES)
    (R, B, I, BI), (HR, HB, HI, HBI), (DR, _db, _di, _dbi) = font_roles(s, log)
    HT = HB if s.get("heading_bold", True) else HR      # font for titles and headings
    label_lang = bf_core.label_language(s)             # the book's chosen language names chapter lines (BF-002)
    s_lang = dict(s, _lang_words=bf_core.CHAPTER_WORD_PRESETS.get(label_lang, ("", ""))) if label_lang else s
    hyph = make_hyphenator(s)
    hy = {"hyphenationLang": hyph, "embeddedHyphenation": 0, "uriWasteReduce": 0.3,
          "hyphenationMinWordLength": int(s.get("hyph_min") or 6)} if hyph else {}
    size = float(s["body_size"])
    lead = size * float(s["line_spacing"])
    ts, ss = float(s["title_size"]), float(s["sub_size"])
    align = TA_JUSTIFY if s["align"] == "Justified" else TA_LEFT
    tl = title_layout(s)
    cha, pta, tpa = tl["ch_align"], tl["part_align"], tl["tp_align"]

    st = {}
    st["body"] = ParagraphStyle("body", fontName=R, fontSize=size, leading=lead, alignment=align,
                                firstLineIndent=float(s["indent"]) * inch,
                                spaceAfter=float(s["para_space"]), allowWidows=0, allowOrphans=0,
                                textColor=black, **hy)
    st["flush"] = ParagraphStyle("flush", parent=st["body"], firstLineIndent=0)
    if s["verse_style"] == "Centered italic":
        st["verse"] = ParagraphStyle("verse", parent=st["body"], fontName=I, alignment=TA_CENTER,
                                     firstLineIndent=0, spaceBefore=6, spaceAfter=10)
    else:
        st["verse"] = ParagraphStyle("verse", parent=st["body"], alignment=TA_LEFT,
                                     firstLineIndent=0, leftIndent=0.5 * inch,
                                     spaceBefore=6, spaceAfter=10)
    st["quote"] = ParagraphStyle("quote", parent=st["body"], fontSize=size * 0.94,
                                 leading=lead * 0.94, firstLineIndent=0, leftIndent=0.4 * inch,
                                 rightIndent=0.4 * inch)
    st["item"] = ParagraphStyle("item", parent=st["body"], firstLineIndent=0, spaceAfter=max(2.0, float(
        s["para_space"]) * 0.5))
    st["anote"] = ParagraphStyle("anote", parent=st["body"], fontSize=size * 0.88, leading=lead * 0.88,
                                 firstLineIndent=0, leftIndent=0.35 * inch, rightIndent=0.35 * inch,
                                 spaceAfter=3, alignment=TA_LEFT)
    st["fnote"] = ParagraphStyle("fnote", parent=st["body"], fontSize=size * 0.8, leading=size * 0.8 * 1.25,
                                 firstLineIndent=0, leftIndent=0, rightIndent=0, spaceBefore=0, spaceAfter=2)
    st["anlabel"] = ParagraphStyle("anlabel", fontName=HT, fontSize=size * 0.82, leading=size * 1.1,
                                   leftIndent=0.35 * inch, spaceBefore=8, spaceAfter=2, keepWithNext=1)
    st["meta"] = ParagraphStyle("meta", fontName=R, fontSize=size * 0.9, leading=lead * 0.9,
                                alignment=TA_LEFT, spaceAfter=4, leftIndent=0.25 * inch,
                                firstLineIndent=-0.25 * inch)
    st["sub"] = ParagraphStyle("sub", fontName=HT, fontSize=ss, leading=ss * 1.25,
                               alignment=TA_CENTER, spaceBefore=12, spaceAfter=8, keepWithNext=1)
    # Generated titles and headings (their alignment and position come from the Layout tab's "Titles" settings;
    # headings inside the text keep their own alignment from Specific Text Edit).
    st["sub_poem"] = ParagraphStyle("sub_poem", parent=st["sub"], keepWithNext=0)              # (a heading over a long poem, see below)
    st["gsub"] = ParagraphStyle("gsub", parent=st["sub"], alignment=cha)      # Contents, Work info, Notes...
    st["label"] = ParagraphStyle("label", fontName=HR, fontSize=ss, leading=ss * 1.3,
                                 alignment=cha, spaceAfter=4, keepWithNext=1)
    st["plabel"] = ParagraphStyle("plabel", parent=st["label"], alignment=pta)
    st["ctitle"] = ParagraphStyle("ctitle", fontName=HT, fontSize=ts, leading=ts * 1.25,
                                  alignment=cha, spaceBefore=6, spaceAfter=16, keepWithNext=1)
    st["csub"] = ParagraphStyle("csub", fontName=I, fontSize=size, leading=lead, alignment=cha,
                                leftIndent=0 if cha == TA_LEFT else 0.3 * inch,
                                rightIndent=0 if cha == TA_RIGHT else 0.3 * inch, spaceBefore=0,
                                spaceAfter=18, keepWithNext=1)
    ps = tl["part_size"] or ts * 1.2
    st["part"] = ParagraphStyle("part", fontName=HT, fontSize=ps, leading=ps * 1.25,
                                alignment=pta)
    st["scene"] = ParagraphStyle("scene", fontName=R, fontSize=size, leading=lead,
                                 alignment=TA_CENTER, spaceBefore=6, spaceAfter=12)
    bt = tl["tp_title_size"] or max(30.0, ts * 1.5)
    st["btitle"] = ParagraphStyle("btitle", fontName=HT, fontSize=bt, leading=bt * 1.2,
                                  alignment=tpa)
    st["bsub"] = ParagraphStyle("bsub", fontName=HI if HI != HR else I, fontSize=ss + 1, leading=(ss + 1) * 1.35,
                                alignment=tpa, spaceBefore=14)
    st["bauth"] = ParagraphStyle("bauth", fontName=R, fontSize=ss, leading=ss * 1.4,
                                 alignment=tpa, spaceBefore=36)
    st["bcred"] = ParagraphStyle("bcred", fontName=R, fontSize=size * 0.9, leading=size * 1.3,
                                 alignment=tpa, spaceBefore=12)
    st["plate"] = ParagraphStyle("plate", fontName=I, fontSize=ss + 0.5, leading=(ss + 0.5) * 1.3,
                                 alignment=TA_CENTER)
    st["head"] = ParagraphStyle("head", fontName=I, fontSize=max(8.5, size * 0.75),
                                leading=max(8.5, size * 0.75) * 1.2, alignment=TA_CENTER)
    st["ded"] = ParagraphStyle("ded", fontName=I, fontSize=size, leading=lead, alignment=TA_CENTER)
    toc_look = contents_look(s, log)                    # (2.2.0) the contents page's own look ({} = as before)
    t_font, t_size, t_gap = contents_title_look(s, HT, ts, log)
    st["toct"] = ParagraphStyle("toct", fontName=t_font, fontSize=t_size, leading=t_size * 1.3,
                                alignment=cha, spaceAfter=t_gap)

    covs = {}
    fb_names, emoji_plan = fallback_setup(book, s, R, log)

    def cov_for(fontname):
        if fontname not in covs:
            covs[fontname] = Coverage(fontname, fb_names, emoji_plan)
        return covs[fontname]
    cov = cov_for(R)
    # (2.2.0) designed title / contents pages (bf_design): their fonts, Book Details words and glyph fallbacks
    dctx = {"fonts": bf_design.Fonts(s, (R, B, I, BI), (HR, HB, HI, HBI), log), "fields": bf_design.fields_of(book),
            "log": log, "cov_for": cov_for}
    dctx["fonts"].cov_for = cov_for
    # (2.5.0, GitHub issue #11) the odd and even page designs, or None: the automatic page furniture as before
    pdes = bf_design.page_designs(book)
    cdes = bf_design.chapter_design(book)              # (2.5.0) the chapter title page design, or None
    ctop = bf_design.text_top(cdes, H, mt, mb, lead) if cdes is not None else 0.0     # its "Text starts here"
    runts = bool(s.get("avoid_runts", True))
    body_styles = ("body", "flush", "quote", "item", "anote")

    inline_fonts = {}
    fmt_now = [None]                      # the block being typeset (its editor formatting)
    places, now_uid = s.get("_places"), [None]       # (3.0) the live page: where everything is printed (note_place)
    styled = {}

    def fix_fonts(markup):
        """Fonts chosen in the editor are stored by name ("EB Garamond"); turn them into PDF fonts."""
        if '<font face="' not in markup:
            return markup

        def rep(m):
            fam = html.unescape(m.group(1))
            if fam not in inline_fonts:
                if fam in pdfmetrics.getRegisteredFontNames():
                    inline_fonts[fam] = fam
                else:
                    try:
                        inline_fonts[fam] = resolve(fam, s, log)[0]
                    except Exception:
                        inline_fonts[fam] = R
            return f'<font face="{inline_fonts[fam]}"'
        return re.sub(r'<font face="([^"]+)"', rep, markup)

    def with_format(style):
        b = fmt_now[0]
        if b is None or not (b.align or b.indent or b.space):
            return style
        key = (style.name, b.align, b.indent, b.space)
        if key not in styled:
            al = {"left": TA_LEFT, "center": TA_CENTER, "right": TA_RIGHT, "justify": TA_JUSTIFY}
            kw = {}
            if b.align in al:
                kw["alignment"] = al[b.align]
            if b.align == "center" and style.firstLineIndent > 0:
                kw["firstLineIndent"] = 0            # (the first line was centred in what the indent leaves: off centre)
            if b.indent:
                kw["leftIndent"] = style.leftIndent + 0.25 * inch * max(0, min(int(b.indent), 8))
                if b.kind == "item":                 # (its mark moves with it)
                    kw["bulletIndent"] = (style.bulletIndent or 0) + kw["leftIndent"] - style.leftIndent
            if b.space:
                kw["spaceBefore"] = style.spaceBefore + max(0, min(int(b.space), 72))
            styled[key] = ParagraphStyle(f"{style.name}_f{len(styled)}", parent=style, **kw)
        return styled[key]

    min_text = min(fw, MIN_TEXT_WIDTH)
    narrowed, unbroken = [], []

    def roomy(style):
        """Indents (the style's, plus an editor or source indent) that leave the text less than MIN_TEXT_WIDTH put
        one word or letter per line - a few short paragraphs made hundreds of pages. Such indents are made smaller
        (left and right in proportion, the bullet with them) so the text keeps MIN_TEXT_WIDTH; others are as set."""
        room = fw - style.leftIndent - style.rightIndent - max(0.0, style.firstLineIndent)
        if room >= min_text - 0.01:
            return style
        key = (style.name, "room")
        if key not in styled:
            ind = style.leftIndent + style.rightIndent
            k = max(0.0, (ind - (min_text - room)) / ind) if ind > 0 else 1.0
            styled[key] = ParagraphStyle(f"{style.name}_w", parent=style, leftIndent=style.leftIndent * k,
                                         rightIndent=style.rightIndent * k,
                                         bulletIndent=(style.bulletIndent or 0) * k)
            narrowed.append(style.name)
        return styled[key]

    def long_link(markup, style):
        """A link (scheme://...) wider than a line: with hyphenation on, ReportLab breaks it once at a "/" and then
        leaves the rest on one line, running off the page (cut off in print)."""
        width = fw - style.leftIndent - style.rightIndent
        return any(pdfmetrics.stringWidth(m.group(0), style.fontName, style.fontSize) > width * 0.95
                   for m in LINK_RE.finditer(plain(markup)))

    def no_hyphenation(style):
        """The style without hyphenation, so a long link is broken at the end of each line like any long word."""
        key = (style.name, "nohy")
        if key not in styled:
            styled[key] = ParagraphStyle(f"{style.name}_u", parent=style, hyphenationLang=None, uriWasteReduce=0,
                                         embeddedHyphenation=0)
        if style.name not in unbroken:
            unbroken.append(style.name)
        return styled[key]

    def P(markup, style, **kw):
        markup = fix_fonts(markup)
        if "\u2003" in markup:          # the gap between the cells of a table's row (it printed like the space between two words)
            markup = markup.replace("\u2003", "\u00a0\u00a0 ")
        style = with_format(style)
        if '%"' in markup:          # sizes kept from the source are relative to the paragraph's own size
            markup = re.sub(r'(<font\b[^>]*\bsize=")([\d.]+)%"',
                            lambda m: f'{m.group(1)}{style.fontSize * float(m.group(2)) / 100:.1f}"', markup)
        if 'size="' in markup and _bigger_text(markup, style.fontSize):
            # words set bigger than the paragraph (kept from the source, or chosen in the editor) get room
            key = (style.name, "auto")
            if key not in styled:
                styled[key] = ParagraphStyle(f"{style.name}_a", parent=style, autoLeading="max")
            style = styled[key]
        if runts and style.name.split("_f")[0] in body_styles and len(markup) > 60:
            markup = no_runt(markup)
        style = roomy(style)
        if "://" in markup and long_link(markup, style):
            style = no_hyphenation(style)
        c = cov_for(style.fontName)
        cls = LongParagraph if len(markup) > LONG_PARA_CHARS else BookParagraph
        try:
            para = cls(c.apply(markup, style.fontSize), style, **kw)
        except Exception:
            para = cls(c.apply(esc(plain(markup)), style.fontSize), style, **kw)
        if cls is LongParagraph:
            para._bf_width = fw             # (pieces are only made at the text frame's width)
        if places is not None:
            para._bf_at = _At(("text", style.name, fmt_now[0], now_uid[0]))
        return para

    def scene_mark(b):
        sb = s["scene_break"]
        if sb == "Blank space":
            return "&#160;"
        if sb == "Keep the source's own":
            return b.text or "*&#160;&#160;*&#160;&#160;*"
        return esc(sb)

    def item_style(depth):
        d = max(0, min(int(depth), 4))
        key = f"item{d}"
        if key not in st:
            st[key] = ParagraphStyle(key, parent=st["item"], leftIndent=(d + 1) * 0.3 * inch,
                                     bulletIndent=d * 0.3 * inch + 0.04 * inch, bulletFontName=R,
                                     bulletFontSize=size)
        return st[key]

    lost_pictures = []

    def lost_picture(b):                         # (a book with 300 drawings in SVG had 300 lines about them)
        lost_pictures.append(b)
        if len(lost_pictures) <= 5:
            log(f"A picture ({b.image_name or 'unnamed'}) couldn't be used and was left out.")

    MATTER_STYLE = {"flush": "flush", "meta": "meta", "head": "sub", "subtitle": "csub", "quote": "quote",
                    "btitle": "btitle", "bsub": "bsub", "bauth": "bauth", "bcred": "bcred", "plate": "plate",
                    "endline": "scene", "tocentry": "flush"}

    def matter_flowables(blocks, base="body"):
        """The flowables for an edited front or back page: the chapter styles plus the title-page and
        front-page ones, with the alignment, indent and space set in Specific Text Edit."""
        out, prev_label = [], None
        for b in blocks:
            fmt_now[0] = b
            k = b.kind
            if k != "anote":
                prev_label = None
            if k == "image":
                if b.image:
                    try:
                        out.extend(picture_flowables(b, fw, fh))
                    except Exception:
                        lost_picture(b)
            elif k == "verse":
                out.append(P("<br/>".join(x if x else "&#160;" for x in b.lines), st["verse"]))
            elif k == "scene":
                out.append(P(scene_mark(b), st["scene"]))
            elif k == "item":
                out.append(P(b.text or "&#160;", item_style(b.depth), bulletText=b.bullet or None))
            elif k == "anote":
                if b.label and b.label != prev_label:
                    out.append(P(esc(b.label), st["anlabel"]))
                out.append(P(b.text, st["anote"]))
                prev_label = b.label
            elif k == "ded":
                out.append(P(b.text or "&#160;", st["ded"]))
                out.append(Gap(1, 8))
            elif plain(b.text or "").strip():
                out.append(P(b.text, st[MATTER_STYLE.get(k, base)]))
        fmt_now[0] = None
        return out

    def section(key):
        """(edited?, blocks) of a front/back page (bf_matter)."""
        if bf_matter.is_edited(book, key) and bf_matter.override(book, key) is not None:
            return True, bf_matter.section_blocks(book, s, key)
        return False, None

    story = []
    recto = s["chapter_start"] == "Right-hand page"
    # Pages left blank on purpose by the layout (the left-hand page before a right-hand start, the back of the
    # front cover picture): any other page with nothing printed on it is reported after typesetting.
    # (doc.bf["planned"]: page -> why; the printing notes list them apart from signature padding)
    def mark_planned(why):
        return lambda canv, doc: doc.bf.setdefault("planned", {}).__setitem__(canv.getPageNumber(), why)

    def verso_blank():
        return DocIf("doc.page % 2 == 0", [Marker(mark_planned("verso")), PageBreak()])

    def new_page():
        story.append(PageBreak())
        if recto:
            story.append(verso_blank())

    # ---- Blank pages before the book ("Blank pages at beginning"): real pages of the book, before
    # everything else, with nothing printed on them (no number, no running head). Signature padding and
    # flyleafs are added later by the imposition and are separate from these.
    n_front, n_back = blank_pages(s, "start"), blank_pages(s, "end")
    mark_blank = lambda canv, doc: doc.bf["userblank"].__setitem__(canv.getPageNumber(), True)   # noqa: E731
    for _ in range(n_front):
        story.append(Marker(mark_blank))
        story.append(PageBreak())

    # ---- Front cover picture as the first page (optional)
    started_art = False
    if s.get("cover_art_in_book"):
        from bf_pictures import cover_art
        try:
            art = cover_art(book, s, "front")
        except ValueError as e:
            art = None
            log(f"Front cover picture: {e}.")
        if art:
            try:
                story.append(PagePicture(art, full=True))
                story.append(PageBreak())                  # the back of the picture stays blank
                started_art = True
            except Exception:
                log("The front cover picture couldn't be used inside the book.")

    def plate_lines():
        edited, pblocks = section("bookplate")
        return matter_flowables(pblocks) if edited else [P(esc(bf_core.setting_word(s, "bookplate_text")), st["plate"])]

    # ---- Title page
    if started_art:
        story.append(Marker(mark_planned("cover")))
        story.append(PageBreak())                      # the back of the cover picture stays blank
    des_title = bf_design.in_use(book, "title") if s["title_page"] else None
    if des_title is not None:
        # (2.2.0) a designed title page: the whole page as designed, instead of the automatic one and its settings
        story.append(bf_design.DesignedPage(des_title, dctx))
        if s["bookplate"] == "On title page":
            log("Title page: designed - the bookplate (\u201cOn title page\u201d) isn't printed on it. Put its words "
                "in the design, or choose \u201cSeparate page\u201d for the bookplate.")
    elif s["title_page"]:
        # The title block (title, subtitle, author, credit) shares one alignment and starts tp_pos % down the
        # text area (20 % = where it always was); it is never pushed so low that it spills onto another page.
        edited, tblocks = section("title")
        if edited:                                     # edited in Specific Text Edit (words = Book info)
            block = matter_flowables(tblocks) or [Spacer(1, 1)]
        else:
            block = [P(esc(book.title), st["btitle"])]
            if book.subtitle:
                block.append(P(esc(book.subtitle), st["bsub"]))
            if book.author:
                block.append(P(esc(book.author), st["bauth"]))
            if book.credit:
                block.append(P(esc(book.credit), st["bcred"]))
        plate = []
        if s["bookplate"] == "On title page":           # the bookplate stays centred under the title block
            plate = [Spacer(1, 0.9 * inch)] + plate_lines() + [Spacer(1, 0.35 * inch),
                                                              Rule(min(4.2 * inch, fw * 0.85), 0.8, 2)]
        top = fh * tl["tp_pos"] / 100
        room = fh - _block_height(block + plate, fw, fh) - 2
        story.append(Spacer(1, top if top <= room else max(0.0, room)))
        story.extend(block)
        if pdes is not None:            # (2.5.0) designed pages: the items' "Shows on: the title page" decide
            story.append(Marker(lambda c, d: d.bf.setdefault("titlepage", {}).__setitem__(c.getPageNumber(), True)))
        elif s.get("pn_hide_title"):
            story.append(Marker(lambda c, d: d.bf["nonum"].__setitem__(c.getPageNumber(), True)))
        story.extend(plate)
    started = bool(s["title_page"])
    if s["bookplate"] == "Separate page":
        if started:
            story.append(PageBreak())
        story.append(Spacer(1, fh * 0.35))
        story.extend(plate_lines())
        story.append(Spacer(1, 0.4 * inch))
        story.append(Rule(min(4.2 * inch, fw * 0.85), 0.8, 2))
        started = True
    ded_edited, ded_blocks = section("dedication")
    if bf_matter.has_text(ded_blocks) if ded_edited else (s.get("dedication") or "").strip():
        if started:
            new_page()
        story.append(Spacer(1, fh * 0.25))
        if ded_edited:
            story.extend(matter_flowables(ded_blocks))
        else:
            for para in re.split(r"\n\s*\n", s["dedication"].strip()):
                story.append(P(esc(para.strip()).replace("\n", "<br/>"), st["ded"]))
                story.append(Gap(1, 8))
        started = True

    def note_page():
        nonlocal started
        edited, nblocks = section("note")
        if edited:
            if not (s.get("note_title", "").strip() or bf_matter.has_text(nblocks)):
                return
        elif not (s.get("note_title") or s.get("note_text") or "").strip():
            return
        if started:
            new_page()
        if s.get("note_title", "").strip():
            story.append(Anchor("note", s["note_title"].strip(), 0))
            story.append(P(esc(s["note_title"].strip()), st["gsub"]))
            story.append(Rule(fw, 0.6, 3))
            story.append(Spacer(1, 8))
        if edited:
            story.extend(matter_flowables(nblocks))
        else:
            for para in re.split(r"\n\s*\n", (s.get("note_text") or "").strip()):
                if para.strip():
                    story.append(P(esc(" ".join(para.split())), st["body"]))
        started = True

    an_mode = s.get("an_mode", "Set apart (smaller, indented)")
    # Footnotes (Phase 9): at the foot of the page - unless the text flows around a page number inside the text
    # area (BF-004's frames), then after their paragraph as before
    foot_notes = s.get("fn_place", FN_PLACES[0]) == FN_PLACES[0] and not (
        s.get("pn_position") == bf_folio.CUSTOM and s.get("pn_custom_wrap"))
    fn_inline = [0, 0]                       # notes kept after their paragraph: too long / because of the setting

    def fic_pages():
        nonlocal started
        wi_edited, wi_blocks = section("work_info")
        has_info = bf_matter.has_text(wi_blocks) if wi_edited else bool(book.fic_meta)
        if has_info and s.get("fic_info", "Leave out") != "Leave out":
            if started:
                new_page()
            story.append(Anchor("workinfo", "Work info", 0))
            head = bf_matter.section_heading(book, s, "work_info")
            if head:
                story.append(P(esc(head), st["gsub"]))
            story.append(Spacer(1, 8))
            if wi_edited:
                story.extend(matter_flowables(wi_blocks))
            else:
                for m in book.fic_meta:
                    story.append(P(m, st["meta"]))
            started = True
        groups = []
        for key, on in (("summary", s.get("fic_summary", "Add a summary page") != "Leave out"),
                        ("work_notes", not an_mode.startswith("Leave"))):
            edited, blocks = section(key)
            orig = book.fic_summary if key == "summary" else book.fic_notes
            if on and (bf_matter.has_text(blocks) if edited else orig):
                groups.append((key, edited, blocks if edited else orig))
        if groups:
            if started:
                new_page()
            story.append(Anchor("summary", bf_core.book_word(s, "Summary" if groups[0][0] == "summary" else "Notes"), 0))
            for key, edited, group in groups:
                head = bf_matter.section_heading(book, s, key)
                if head:
                    story.append(P(esc(head), st["gsub"]))
                story.append(Spacer(1, 6))
                if edited:
                    story.extend(matter_flowables(group, "flush"))
                else:
                    for b in group:
                        story.append(P(b.text, st["flush"]))
                story.append(Gap(1, 14))
            started = True

    fic_pages()
    if s.get("note_place") == "Before contents":
        note_page()

    chapters = book.active()
    has_parts = any(c.level == 0 for c in chapters)
    book._contents_fit = None                       # "Fit contents on one page": what was done (see below)
    folio = bf_folio.Folio(s, book)                 # page numbers: numerals / pictures (bf_folio)
    auto_toc = contents_entries(book, s)
    toc_by_uid = {e["uid"]: e for e in auto_toc}
    toc = None

    def toc_apply(markup, level=0):
        """A contents entry's markup with every character in a font that has it - and its emoji as pictures at the
        size of the entry's own type (Phase 9: they were left to the fonts, which have no colour emoji)."""
        sizes = toc.levelStyles if toc is not None else ()
        return cov_for(toc_look.get("font", (R,))[0]).apply(markup, sizes[min(level, len(sizes) - 1)].fontSize
                                                             if sizes else size)

    des_toc = bf_design.in_use(book, "contents") if s["toc"] else None
    if des_toc is not None:
        # (2.2.0) a designed contents page: as designed, its list's page numbers from the pass before (DesignIndex)
        if started:
            new_page()
        story.append(Anchor("toc", bf_core.book_word(s, "Contents"), 0))
        d_entries = bf_design.entries_for(book, s)
        d_index = bf_design.DesignIndex()
        story.append(d_index)
        d_lay = bf_design.layouts(des_toc, d_entries, W, H, dctx["fonts"])
        d_ctx = dict(dctx, entries=d_entries, layout=d_lay)
        d_pages = max([1] + [len(pages) for _k, pages in d_lay.values()])
        for i in range(d_pages):
            if i:
                story.append(PageBreak())
            story.append(bf_design.DesignedPage(des_toc, d_ctx, i, d_index))
        for k, pages in d_lay.values():
            if k < 0.999:
                log(f"Contents: designed - the list's type is made smaller ({k * 100:.0f} %) so it fits its box.")
        if d_pages > 1:
            log(f"Contents: designed - the list continues on {d_pages} pages with the same design.")
        started = True
    elif s["toc"]:
        if started:
            new_page()
        story.append(Anchor("toc", bf_core.book_word(s, "Contents"), 0))
        title_p = P(esc(bf_core.setting_word(s, "toc_title")), st["toct"])
        story.append(title_p)
        # Spacing: normal, unless the last contents page would hold only a few entries - then tighten the
        # spacing (and at most make the type a little smaller) so they fit on the pages before.
        shown = [dict(e, text=fix_fonts(e["markup"]) if e.get("markup") else esc(e["text"]))
                 for e in apply_contents_edits(auto_toc, book.toc)]
        spacing = s.get("toc_spacing", TOC_SPACING[0])
        variant = 2 if spacing == "Compact" else 0
        tightened = None
        num = contents_number(s, folio, R)          # ("Page number size": bigger numbers, taller lines)
        tsize, chosen = contents_size(s, size)      # ("Entry text size": the entries' own size)
        if spacing.startswith("Automatic") and len(shown) > 1:
            first_h = fh - title_p.wrap(fw, fh)[1] - st["toct"].spaceAfter
            v, base = automatic_contents_variant(shown, R, B, tsize, has_parts, fw, first_h, fh, num, chosen, toc_look)
            if v is not None:
                variant = v
                tightened = ("Contents: spacing tightened so the last entry doesn't sit alone on a page."
                             if base[-1] == 1 else
                             f"Contents: spacing tightened so the last {base[-1]} entries don't sit alone on a page.")
        styles = None
        if s.get("toc_one_page") and shown:
            # "Fit contents on one page": starting from the look the contents would have without it (so a list
            # that already takes one page doesn't change), the least change that puts the whole list on one page
            # (fit_contents), measured with the same paragraphs the contents page draws. The height doesn't
            # depend on the page numbers (they sit in a column of their own), so the choice made here holds
            # through every typesetting pass. Not possible at a readable size: the normal contents (as with the
            # option off) and a warning.
            gap = st["toct"].spaceAfter
            room = fh - title_p.wrap(fw, fh)[1] - gap - number_band(s, R, book)    # (BF-004)
            tcov = cov_for(toc_look.get("font", (R,))[0])
            fit_entries = [dict(e, text=tcov.apply(fix_fonts(e["markup"]), tsize) if e.get("markup")
                                else tcov.apply(esc(e["text"]), tsize)) for e in shown]
            fit = fit_contents(fit_entries, R, B, tsize, variant, has_parts, fw, room, gap, num, toc_look)
            book._contents_fit = dict(fit, styles=None, entries=len(shown))
            if fit["fits"] and fit["step"]:
                styles = fit["styles"]
                tightened = None
                if fit["title_gap"] != gap:
                    story.pop()
                    title_p = P(esc(bf_core.setting_word(s, "toc_title")), ParagraphStyle("toct1", parent=st["toct"],
                                                                     spaceAfter=fit["title_gap"]))
                    story.append(title_p)
                log(f"Contents: fitted on one page ({contents_fit_note(fit)}).")
        if tightened:
            log(tightened)
        if book._contents_fit is not None and not book._contents_fit["fits"]:
            # (printed as with the option off; how many pages that takes, for the warning)
            first_h = fh - title_p.wrap(fw, fh)[1] - st["toct"].spaceAfter
            book._contents_fit["pages"] = len(contents_pages(shown, contents_styles(R, B, tsize, variant, num, toc_look),
                                                             has_parts, fw, first_h, fh))
            log("WARNING: " + contents_fit_note(book._contents_fit))
        ts0, tsP, ts1, toc_table, _fs = styles or contents_styles(R, B, tsize, variant, num, toc_look)
        toc = BookTOC(edits=book.toc)
        toc.digits = lambda font: cov_for(font).whole("0123456789")
        toc.num_font = toc_look.get("num_font")             # (2.2.0: the page numbers' font, leader and place)
        toc.leader = toc_look.get("leader")
        toc.num_after = bool(toc_look.get("after"))
        toc.folio = folio
        toc.num_size = num["size"] if num else 0.0
        toc.markup = toc_apply
        toc.fix = fix_fonts
        toc.levelStyles = [tsP if has_parts else ts0, ts1]
        toc.dotsMinLevel = 0 if s["toc_dots"] else 99
        toc.rightColumnWidth = 0.6 * inch
        toc.tableStyle = toc_table
        toc.max_entry_h = fh / 3
        story.append(toc)
        started = True

    if s.get("note_place") != "Before contents":
        note_page()

    ft_edited, ft_blocks = section("front_text")
    if bf_matter.has_text(ft_blocks) if ft_edited else book.front_blocks:
        if started:
            new_page()
        if ft_edited:
            story.extend(matter_flowables(ft_blocks))
        else:
            for b in book.front_blocks:
                if b.kind == "para":
                    story.append(P(b.text, st["body"]))
        started = True

    # ---- Chapters
    chap_no, part_no = s.get("_counted") or (0, 0)       # (the live page of a later chapter: its real number)
    first = True
    cont = s["chapter_start"] == "Continuous"
    def settle(att, at):
        """AtTopAgain (story[at - 1]) adds the space above the first line that follows it (see AtTopAgain)."""
        for f in story[at:]:
            if isinstance(f, (CondPageBreak, Anchor, KeepTop, AtTopAgain)):
                continue
            att.extra = float(f.getSpaceBefore() or 0)
            break

    # (3.0, GitHub issue #12) the picture types a chapter's pages are made around (see bf_picflow)
    import bf_picflow
    import bf_pictures
    pics_on = bf_picflow.uses_types(chapters)
    bad_pics, parts = set(), 0
    for b in (b for ch in chapters for b in ch.blocks if b.kind == "image" and b.image):
        state = bf_pictures.check(b.image)[0]
        if state == "bad":
            bad_pics.add(id(b))
        elif state == "part":
            parts += 1
            if parts <= 5:
                log(f"A picture ({b.image_name or 'unnamed'}) is damaged: only the part of it that can be read is printed.")
    ornament = next((b for ch in chapters for b in ch.blocks if b.kind == "image" and b.image and id(b) not in bad_pics and
                     b.img_place == "ornament" and bf_pictures.look(b, "every")), None) if pics_on else None

    def of_type(blocks, *places):
        return [b for b in blocks if b.kind == "image" and b.image and b.img_place in places and id(b) not in bad_pics]

    for ci, ch in enumerate(chapters):
        now_uid[0] = ch.uid
        fmt_now[0] = None              # titles never take the formatting of the last paragraph before them
        top_space, top_at = None, 0
        before, opening_pic, tails = [], None, []
        if pics_on:
            before = of_type(ch.blocks, "facing")
            if ch.level != 0 and (not cont or first and not s.get("_later")):
                # (3.1.0: the first chapter of a book whose chapters run on starts at the top of a page as well)
                opening_pic = (of_type(ch.blocks, "opening") or [None])[0]
            tails = of_type(ch.blocks, "tail")
        if before:
            # a full page before the chapter: on the left-hand page facing its first page
            if story and not (cont and isinstance(story[-1], PageBreak)):      # (after a part: it ends with one already)
                story.append(PageBreak())
            for b in before:
                story.append(DocIf("doc.page % 2 == 1", [Marker(mark_planned("facing")), PageBreak()]))
                edge = bool(bf_pictures.look(b, "edge"))
                story.append(PagePicture(bf_pictures.finish(b, max(W, H) / 72), 0, b.align, full=edge,
                                         words=b if bf_pictures.look(b, "words") else None))
                story[-1]._bf_b = b
                story.append(PageBreakIfNotEmpty())      # (not twice, with the text flowing around the numbers)
        elif first:
            if started:
                new_page()
            elif recto and (n_front or started_art):
                # nothing before the first chapter but blank pages: it still opens on a right-hand page
                story.append(verso_blank())
        elif ch.level == 0 or not cont:
            if not (cont and story and isinstance(story[-1], PageBreak)):
                new_page()             # (in Continuous mode a part already ends with a page break: no empty page)
        else:
            gap = KeepTop(1, 28)
            top_space = AtTopAgain(gap)
            story.extend([gap, top_space])
            top_at = len(story)
            story.append(CondPageBreak(fh * 0.28))
        title = apply_case(ch.title, s["title_case"])
        if ch.level == 0:
            part_no += 1
            lbl = ch.label
            disp = f"{lbl} \u2014 {title}" if lbl and title else (title or lbl)
            ce = toc_by_uid[ch.uid]
            story.append(Anchor(f"ch{ci}", plain(disp), 0, toc_text=toc_apply(esc(ce["text"]), ce["level"]),
                                toc_level=ce["level"], title=plain(title or lbl), opener=True, body_start=first,
                                uid=ch.uid, part=True))
            # the part's title block starts part_pos % down the text area (30 % = where it always was)
            head = ([P(esc(lbl), st["plabel"])] if lbl else []) + ([P(esc(title), st["part"])] if title else []) + \
                ([Rule(1.4 * inch, 0.8, 8, diamond=True, align=pta)] if s["ornament"] else [])
            top = fh * tl["part_pos"] / 100
            room = fh - _block_height(head, fw, fh) - 2
            story.append(Spacer(1, top if top <= room else max(0.0, room)))
            story.extend(head)
            first = False
            if not ch.blocks:
                if cont and ci < len(chapters) - 1:
                    story.append(PageBreak())
                continue
            # The part's own text (an epigraph, an introduction...) is printed under its title.
            story.append(Spacer(1, 14))
            blocks = list(ch.blocks)
            fresh, cap_pending = True, False
        else:
            chap_no += 1
            lbl = ch.label
            if not lbl and s["chapter_label"] not in ("None", "") and not LABELISH.match(ch.title + " ") and \
                    not (label_lang and bf_core.user_heading(ch.title, s_lang)):
                lbl = auto_label(s["chapter_label"], chap_no, label_lang)
            ce = toc_by_uid[ch.uid]            # contents text: see contents_entries
            toc_text, lvl = ce["text"], ce["level"]
            if not (lbl or title) and ch.blocks and ch.blocks[0].kind == "image" and \
                    ch.blocks[0].img_place in ("page", "full"):
                # no title, and the chapter opens with a picture on a page of its own: the chapter starts on that
                # page (in Continuous mode its contents entry used to point at the page before)
                story.append(PageForPicture())
            anchor = Anchor(f"ch{ci}", plain(toc_text), lvl, toc_text=toc_apply(esc(toc_text), lvl), toc_level=lvl,
                            title=plain(ch.title), opener=True, body_start=first, uid=ch.uid)
            if cont and (lbl or title):
                # Continuous: the title is kept with the chapter's first paragraph, and when they don't fit in
                # the rest of the page ReportLab moves them to the next page together. The chapter's contents
                # link (its page number, opening page and running head) goes with them; it used to stay
                # behind, so the contents gave the page before the one the chapter starts on.
                anchor.keepWithNext = 1
            # (2.5.0, GitHub issue #11) a designed chapter title page: the design prints the chapter's words; its
            # text starts at the design's "Text starts here" line (the automatic heading isn't printed)
            cpage = cdes is not None and not cont and bool(lbl or title)
            if cpage:
                blocks = list(ch.blocks)
                subs = []
                while blocks and blocks[0].kind == "subtitle":
                    subs.append(plain(blocks.pop(0).text))
                story.append(ChapterPageStart({"chapter_label": plain(lbl), "chapter_title": plain(title),
                                               "chapter_subtitle": "\n".join(subs), "chapter_number": str(chap_no),
                                               "uid": ch.uid, "first": first}, ctop))
            story.append(anchor)
            first = False
            sink = None
            if opening_pic is not None:              # (3.0) a picture at the top of the chapter's first page
                high = H * bf_pictures.look(opening_pic, "height") / 100
                fades = bf_pictures.look(opening_pic, "fade") in ("bottom", "both")
                below = high * (1 - (bf_pictures.look(opening_pic, "fade_len") / 100 * 0.35 if fades else 0))
                room = 0.0 if cpage else min(fh * 0.7, max(0.0, below - mt + (0 if fades else 14)))
                story.append(bf_picflow.OpeningPicture(opening_pic, room))
            if not cpage:
                if tl["sink"] > 0 and not cont and opening_pic is None:      # "Drop chapter start down": the title block starts lower
                    sink = KeepTop(1, tl["sink"] * inch)
                    top_space = AtTopAgain(sink)
                    story.extend([sink, top_space])
                    top_at = len(story)
                if lbl:
                    story.append(P(esc(lbl), st["label"]))
                if title:
                    story.append(P(esc(title), st["ctitle"]))
                blocks = list(ch.blocks)
                while blocks and blocks[0].kind == "subtitle":
                    story.append(P(blocks.pop(0).text, st["csub"]))
                if s["ornament"]:
                    story.append(Rule(1.4 * inch, 0.8, 6, diamond=True, align=cha))
                    story.append(Spacer(1, 10))
            fresh = True
            cap_pending = bool(s["drop_cap"])
            if sink is not None:
                # Never dropped so low that the title block and what the chapter starts with (two lines of text -
                # as many as a drop cap spans -, a heading and two lines, or its opening picture) can't follow on
                # the page, as for title and part pages. A bigger drop than the page has room for left a page with
                # nothing on it but the drop space (when not even the number line or the opening picture fitted
                # below it), or the number line alone at the bottom with the title on the next page. Where it
                # fits, the drop is exactly as set.
                head = story[top_at:]
                need = (head[0].getSpaceBefore() or 0) + _block_height(head, fw, fh) if head else 0.0
                b0 = blocks[0] if blocks else None
                opening = None
                if b0 is not None and b0.kind == "image" and b0.image and b0.img_place not in ("page", "full"):
                    try:
                        opening = _block_height(picture_flowables(b0, fw, fh)[:2], fw, fh)   # space + picture
                    except Exception:
                        opening = None
                if opening is None and b0 is not None and b0.kind == "head":     # a heading, kept with its text
                    hp = P(b0.text, st["sub"])
                    opening = (hp.getSpaceBefore() or 0) + _block_height([hp], fw, fh) + 2 * lead
                if opening is None:
                    lines = int(_num(s.get("drop_cap_lines"), 2, 2, 5)) if (cap_pending and b0 is not None and
                                                                              b0.kind == "para") else 2
                    opening = lines * lead
                sink.height = min(sink.height, max(0.0, fh - need - opening - 2))
        if top_space is not None:
            settle(top_space, top_at)
        prev_label, in_note = None, False
        if pics_on:                    # (3.0: these are placed at the chapter's start and end)
            put = {id(b) for b in before + tails + ([] if opening_pic is None else [opening_pic])}
            blocks = [b for b in blocks if id(b) not in put]
            for b in of_type(ch.blocks, "frame"):
                blocks = [x for x in blocks if x is not b]
        for b in blocks:
            fmt_now[0] = b
            if getattr(b, "page_before", False):         # (2.5.0) a new page before this paragraph
                story.append(NewPageBefore())
            if b.kind != "anote" and in_note:
                in_note, prev_label = False, None
                if not an_mode.startswith("Keep"):
                    story.append(Gap(1, 8))
            if b.kind == "para" and getattr(b, "note", ""):
                if foot_notes:
                    fp = P(b.text, st["fnote"])
                    if _block_height([fp], fw, fh) <= fh * 0.4:
                        if story and isinstance(story[-1], FootnoteRef):
                            story[-1].notes.append(fp)
                        else:
                            story.append(FootnoteRef([fp]))
                        continue
                    fn_inline[0] += 1            # (longer than 2/5 of a page: after its paragraph)
                else:
                    fn_inline[1] += 1
            if b.kind == "para":
                txt = b.text
                sty = st["flush"] if (fresh and not s["first_para_indent"]) else st["body"]
                m = DROP_RE.match(txt) if (cap_pending and txt) else None
                cap_pending = False
                qmode = s.get("drop_cap_quote", "Hang the quote in the margin")
                if m and m.group(2) and qmode.startswith("No drop cap"):
                    m = None
                if m and bf_script.COMPLEX.match(m.group(3)) and not bf_script.RTL_ALONE.match(m.group(3)):
                    m = None                 # (3.1.0: a letter joined to the next one - Arabic, Hindi - can't stand alone)
                if m and m.group(2) and bf_script.RTL_STRONG.match(m.group(3)):
                    m = None                 # (an opening quote is on the letter's other side there)
                if m:
                    quote = html.unescape(m.group(2))
                    big_letter, z = m.group(3), m.end()
                    while z < len(txt) and unicodedata.combining(txt[z]):       # (3.1.0: its accent, when it is a sign of its own)
                        z += 1
                    if z > m.end():
                        big_letter = unicodedata.normalize("NFC", big_letter + txt[m.end():z])
                    rest = m.group(1) + txt[z:]
                    mode = "small" if qmode.startswith("Quote at text") else "big" if qmode.startswith(
                        "Make") else "hang"
                    big = cov_for(DR).whole(big_letter + (quote if mode == "big" else ""))
                    rtl = bool(bf_script.RTL_STRONG.match(m.group(3)))      # (Hebrew: the paragraph starts on the right)
                    try:
                        story.append(TextBeside(
                            DropLetter(big_letter, big, size, lead, int(s.get("drop_cap_lines") or 2),
                                       quote, mode, cov_for(DR).whole(quote) if quote else DR),
                            [P(rest, st["flush"])], imageSide="right" if rtl else "left", imageRightPadding=0 if rtl else 3,
                            imageBottomPadding=0, imageTopPadding=0, imageLeftPadding=3 if rtl else 0))
                    except Exception:
                        story.append(P(txt, sty))
                else:
                    story.append(P(txt, sty))
                fresh = False
            elif b.kind == "anote":
                if an_mode.startswith(("Leave", "Collect")):    # (collected: printed at the end, see below)
                    continue
                keep = an_mode.startswith("Keep")
                if not in_note and not keep:
                    # a Gap, not a Spacer: when the page above is full (a picture on a page of its own, text
                    # ending at the bottom) a Spacer moved to the next page, and a long note kept with its label
                    # was then pushed past it, leaving that page empty
                    story.append(Gap(1, 4))
                if b.label and b.label != prev_label:
                    story.append(P(esc(b.label), st["flush"] if keep else st["anlabel"]))
                story.append(P(b.text, st["quote"] if keep else st["anote"]))
                prev_label, in_note = b.label, True
            elif b.kind == "item":
                d = max(0, min(int(b.depth), 4))
                key = f"item{d}"
                if key not in st:
                    st[key] = ParagraphStyle(key, parent=st["item"], leftIndent=(d + 1) * 0.3 * inch,
                                             bulletIndent=d * 0.3 * inch + 0.04 * inch, bulletFontName=R,
                                             bulletFontSize=size)
                story.append(P(b.text or "&#160;", st[key], bulletText=b.bullet or None))
                fresh = False
            elif b.kind == "quote":
                story.append(P(b.text, st["quote"]))
            elif b.kind == "subtitle":
                story.append(P(b.text, st["csub"]))
                fresh = True
            elif b.kind == "verse":
                story.append(P("<br/>".join(l if l else "&#160;" for l in b.lines), st["verse"]))
            elif b.kind == "head":
                below = next((x for x, a in zip(blocks[1:], blocks) if a is b), None)
                if below is not None and below.kind == "verse" and len(below.lines) > 6:
                    # kept with the whole poem, the heading took it to the next page and left this one half empty: with its first lines
                    hp = P(b.text, st["sub_poem"])
                    story.append(CondPageBreak((hp.getSpaceBefore() or 0) + _block_height([hp], fw, fh) + (hp.getSpaceAfter() or 0) + 4 * lead))
                    story.append(hp)
                else:
                    story.append(P(b.text, st["sub"]))
                fresh = True
            elif b.kind == "scene":
                sb = s["scene_break"]
                if sb == "Blank space":
                    mark = "&#160;"
                elif sb == "Keep the source's own":
                    mark = b.text or "*&#160;&#160;*&#160;&#160;*"
                else:
                    mark = esc(sb)
                art = None
                if ornament is not None:             # (3.0) "Use it for every section break"
                    try:
                        art = bf_picflow.ornament(ornament, fw, fh)
                    except Exception:
                        log(f"A picture ({ornament.image_name or 'unnamed'}) couldn't be used and was left out.")
                        ornament = None
                story.append(P(mark, st["scene"]) if art is None else art)
                fresh = True
            elif b.kind == "image" and id(b) in bad_pics:
                lost_picture(b)
            elif b.kind == "image" and b.image:
                try:
                    if b.img_place in bf_picflow.FLOATING:
                        bf_pictures.finish(b)                # (a picture that can't be read is found out here)
                        story.append(bf_picflow.PicHere(b))
                    elif b.img_place == "ornament":
                        story.append(bf_picflow.ornament(b, fw, fh))
                    elif b.img_place == "opening":           # (chapters that run on, a part's page, a second one: in the text)
                        story.extend(bf_picflow.plain(b, fw, fh, W, H))
                    else:
                        story.extend(picture_flowables(b, fw, fh))
                except Exception:
                    lost_picture(b)
            elif b.kind in MATTER_STYLE or b.kind == "ded":      # a front-page style used in a chapter
                story.extend(matter_flowables([b]))
                fmt_now[0] = b
        if not ch.blocks:
            story.append(Gap(1, 1))
        for b in tails:                              # (3.0) a picture at the end of the chapter
            try:
                iw, ih = bf_picflow.pixels(b)
                story.append(bf_picflow.TailPicture(b, *bf_pictures.natural_box(b, iw, ih, fw, fh, W, H)))
            except Exception:
                lost_picture(b)
        if pics_on:
            story.append(bf_picflow.PicFlush())
        if foot_notes and not cont:
            story.append(FootnoteFlush())
        if ch.level == 0 and cont and ci < len(chapters) - 1:     # (a part at the end of the book: a blank last page)
            story.append(PageBreak())          # chapters after a part's text still start on a new page
    fmt_now[0] = None
    if foot_notes:
        story.append(FootnoteFlush())
    edited, eblocks = section("the_end")
    # THE END emptied in Specific Text Edit prints nothing, like the other formats (its 24 pt of space alone
    # could move to a page of its own after a chapter ending at the bottom of a page)
    if s["the_end"] and (bf_matter.has_text(eblocks) if edited else True):
        story.append(Spacer(1, 24))
        if edited:
            story.extend(matter_flowables(eblocks))
        else:
            story.append(P(bf_core.book_word(s, "THE END"), st["scene"]))
    appendix = bf_matter.notes_appendix(book, s)      # author's notes collected at the end (BF-008)
    if appendix is not None:
        ahead, ablocks = appendix
        story.append(PageBreak())
        story.append(Marker(lambda canv, doc, h=ahead: doc.bf.__setitem__("cur", h)))
        ae = toc_by_uid.get(bf_matter.NOTES_APPENDIX_UID, {"text": ahead, "level": 0})
        story.append(Anchor("notesappendix", plain(ahead), 0, toc_text=toc_apply(esc(ae["text"]), ae["level"]),
                            toc_level=ae["level"], title=ahead, uid=bf_matter.NOTES_APPENDIX_UID))
        story.append(P(esc(ahead), st["gsub"]))
        story.append(Spacer(1, 8))
        story.extend(matter_flowables(ablocks))
    edited, xblocks = section("end_matter")          # end pages: afterword, notes... (only when written)
    xhead = bf_matter.section_heading(book, s, "end_matter")
    if edited and (bf_matter.has_text(xblocks) or xhead):
        story.append(PageBreak())
        story.append(Marker(lambda canv, doc, h=plain(xhead): doc.bf.__setitem__("cur", h)))
        if xhead:
            story.append(Anchor("endpages", plain(xhead), 0))
            story.append(P(esc(xhead), st["gsub"]))
            story.append(Spacer(1, 8))
        story.extend(matter_flowables(xblocks))
    nhead = bf_matter.section_heading(book, s, "notes_page")
    edited, nblocks = section("notes_page")
    for i in range(int(s.get("notes_pages") or 0)):
        story.append(PageBreak())
        # running heads on these pages say "Notes" (or the heading chosen), not the last chapter's title
        story.append(Marker(lambda canv, doc, h=plain(nhead) or bf_core.book_word(s, "Notes"): doc.bf.__setitem__("cur", h)))
        if nhead:
            story.append(P(esc(nhead), st["gsub"]))
        if i == 0 and edited:
            story.extend(matter_flowables(nblocks, "flush"))
        story.append(WriteLines(0.34 * inch))
    # ---- Blank pages after the book ("Blank pages at end")
    for _ in range(n_back):
        story.append(PageBreak())
        story.append(Marker(mark_blank))

    # ---- Page furniture
    pn_custom = None                    # "Custom position" (BF-003): % of the finished page, see bf_folio
    pn_wrap = False                     # BF-004
    if pdes is None and s.get("pn_position") == bf_folio.CUSTOM:     # (2.5.0: designed pages have their own number)
        pn_custom = bf_folio.custom_values(s)            # (a plain ValueError when the values can't be used)
        if bf_folio.custom_in_text(pn_custom, W, H, mi, mo, mt, mb):
            if s.get("pn_custom_wrap"):
                pn_wrap = True                     # BF-004: the text flows around the numbers (see ZoneFrame)
            elif not s.get("pn_custom_over_text"):
                raise ValueError("The custom page-number position is inside the text area, so the numbers would "
                                 "print over the text. Move it into a margin, or choose how the text meets it under "
                                 "\u201cWhen the number is inside the text area\u201d (Page Design step, Page "
                                 "numbers & headers): it goes through the number, or flows around it.")
            else:
                folio.note_once("over", "Page numbers: the custom position is inside the text area, so the numbers "
                                        "print over the text there (you allowed it; the text is not moved out of "
                                        "their way).", info=True)
    # (2.5.0, GitHub issue #11) a designed page number the text flows around: the BF-004 zones, around that number
    wrap_items = []                     # (design, its number item, text area (x0, y0, x1, y1) of an odd page)

    def around(des, top):
        it = bf_design.number_item(des)
        if it is None or it.get("text_mode", "around") != "around":
            return None
        bx, by, bw_, bh_ = bf_design.box(it, W, H)
        x0_, x1_ = min(bx, bx + bw_), max(bx, bx + bw_)
        y0_, y1_ = min(by, by + bh_), max(by, by + bh_)
        for left in (mi, mo):                          # (either side: an odd and an even page)
            if x0_ < left + fw and x1_ > left and y0_ < H - top and y1_ > mb:
                return it
        return None
    if pdes is not None:
        wrap_items += [it for it in (around(pdes[0], mt), around(pdes[1], mt)) if it is not None]
    cwrap = cdes is not None and not cont and around(cdes, ctop) is not None
    dwrap = bool(wrap_items) or cwrap
    pn_wrap = pn_wrap or dwrap

    # (3.1.0) the page numbers' fonts: the book's, or one that has digits (a font for one other script may have none)
    NR, NI = (cov_for(f).whole("0123456789ivxlcdmIVXLCDM") for f in (R, I))

    def draw_number_pictures(canv, parts, pos, x, y, how, rule, dashes, nsize):
        """A page number drawn as pictures (bf_folio.Folio), kept inside the margin it sits in: digit pictures
        stand on the number text's baseline, whole-number pictures are centred where the text would be; made
        smaller (and said once) if they don't fit."""
        h0 = folio.auto_height(nsize)
        dash = R if dashes else None
        dw = pdfmetrics.stringWidth("\u2014  \u2014", R, nsize) if dashes else 0
        if pos == bf_folio.CUSTOM:               # centred on the chosen point, kept on the page
            cy = y + nsize * 0.35
            h = folio.fit(parts, h0, max_w=max(1.0, 2 * min(x, W - x) - dw), max_h=max(1.0, 2 * min(cy, H - cy)))
            yb = cy - h / 2
        elif pos == bf_folio.MIDDLE:
            h = folio.fit(parts, h0, max_w=max(1.0, mo - 4 - dw), max_h=fh)
            yb = mb + fh / 2 - h / 2
        else:
            if pos.startswith("Top"):
                lo, hi = H - mt + 2, H - mt * 0.1
            else:
                lo, hi = mb * 0.1, mb - 2 - (3 if rule else 0)
            h = folio.fit(parts, h0, max_w=max(1.0, fw - dw), max_h=max(1.0, hi - lo))
            yb = y if folio.mode == bf_folio.DIGIT_IMAGES else y + nsize * 0.35 - h / 2
            yb = min(max(yb, lo), hi - h)
        folio.draw(canv, parts, x, yb, h, how, dash, nsize, yb + h / 2 - nsize * 0.35)
        if rule:
            canv.setLineWidth(0.5)
            canv.line(x - 40, yb + h + 2, x + 40, yb + h + 2)

    designs_on = pdes is not None or cdes is not None
    # (2.5.0) Single pages: the changes of single pages (and the odd or even pages of one chapter) on their designs
    page_changes = bf_design.changes_of(book) if designs_on else []
    # (2.5.0, Robert asked: Forgemaster) flow fixes on a book without page designs: only the single pages' changes that
    # make a page a line or two longer or shorter are used (there is no design for the rest), and every page's anchor
    # is worked out for them - and for a preview (s["_anchors"]), so Forgemaster can make them. Nothing else changes:
    # without such changes the pages are typeset exactly as before.
    flow_changes = [] if designs_on else [c for c in bf_design.changes_of(book) if c.get("scope") != "chapter"
                                          and (c.get("lines") or c.get("spread_lines"))]
    anchors_on = designs_on or bool(flow_changes) or bool(s.get("_anchors"))
    behind = any(bf_design.has_behind(d) for d in (list(pdes or ()) + ([cdes] if cdes is not None else []))) or \
        bool(page_changes)
    # (2.5.0) a chapter title page on an even page (New page): the design mirrored, unless it shouldn't be (its items
    # keep their ids: a single page's change finds them on either side)
    cdes_even = bf_design.chapter_side(cdes, True) if cdes is not None else None
    shrunk_titles = []                                 # chapters whose title was made smaller to fit its box

    def changed(doc, p, design):
        """(2.5.0) Single pages: page p's design with the page's own changes (see BookDoc._page_anchor)."""
        return bf_design.with_changes(design, doc.bf.get("page_chg", {}).get(p))

    def page_kinds(doc, p):
        """(2.5.0) What kind of page p is, for the design items' "Shows on" (bf_design.SHOW_ON); none = an
        ordinary text page. The same facts the automatic furniture goes by."""
        kinds = set()
        if doc.bf.get("titlepage", {}).get(p):
            kinds.add("title")
        bs = doc.bf.get("body_start")
        if not bs or p < bs:
            kinds.add("front")
        if not doc.bf["content"].get(p):
            kinds.add("blank")
        if doc.bf.get("plate", {}).get(p):
            kinds.add("pictures")
        if doc.bf["opener"].get(p):
            kinds.add("openers")
        return kinds

    def page_design_ctx(doc, p, cp):
        """(2.5.0, GitHub issue #11) Page p's design and what it prints: (design, ctx, kinds). A chapter title page
        (cp: its chapter's words) gets the chapter design, mirrored on even pages; any other page its side's odd /
        even design, with the items that show on its kind of page (kinds; None = all of them)."""
        label = doc.page_label(p)
        head = plain(doc.bf.get("cur") or book.title)            # {chapter}: what the running header prints
        if len(head) > 70:
            head = head[:67] + "..."
        fields = dict(dctx["fields"], chapter=head, part=doc.bf.get("part", ""), page=label or "")
        number = (label, doc.page_value(p)) if label and not doc.bf["nonum"].get(p) else None
        ctx = dict(dctx, fields=fields, number=number, folio=folio)
        if cp is not None:
            fields.update({k: cp.get(k, "") for k in bf_design.CHAPTER_FIELDS})

            def shrink(item, title=cp.get("chapter_title") or cp.get("chapter_label") or ""):
                if any("{" + f + "}" in (item.get("text") or "") for f in bf_design.CHAPTER_FIELDS):
                    if title not in shrunk_titles:
                        shrunk_titles.append(title)
                    flow_item(doc, p, "title_shrunk", title)
            ctx["on_shrink"] = shrink
            return changed(doc, p, cdes if p % 2 == 1 else cdes_even), ctx, None
        return changed(doc, p, pdes[0 if p % 2 == 1 else 1]), ctx, page_kinds(doc, p)

    def flow_item(doc, p, kind, what):
        """(2.5.0) Book flow: something worth checking on page p (see bf_flow)."""
        items = doc.bf.setdefault("flow_items", {}).setdefault(p, [])
        if (kind, what) not in items:
            items.append((kind, what))

    def design_findings(doc, p, design, ctx, kinds):
        """(2.5.0) Book flow: a design item in front of the page's text, the number over a picture, a table or a
        drop cap, a header cut, a field with nothing to print."""
        pg = doc.bf.get("flow_pg", {}).get(p)
        pics = doc.bf.get("flow_pics", {}).get(p, [])
        for it in design.get("items") or []:
            if kinds is not None and not bf_design.shows_here(it, kinds):
                continue
            if it.get("kind") == "number":
                r = bf_design.number_rect(it, ctx, W, H)
                if r is not None:
                    x0_, y0_, x1_, y1_ = r[0] - r[2] / 2, r[1] - r[3] / 2, r[0] + r[2] / 2, r[1] + r[3] / 2
                    for bx0, by0, bx1, by1, what in pics:
                        if x0_ < bx1 and x1_ > bx0 and y0_ < by1 and y1_ > by0:
                            flow_item(doc, p, "over_pic", what)
                continue
            if it.get("kind") == "text":
                txt = it.get("text") or ""
                for f_ in ("chapter", "part", "chapter_subtitle", "chapter_label"):
                    if "{" + f_ + "}" in txt and not (ctx["fields"].get(f_) or "").strip():
                        flow_item(doc, p, "field_empty", f_)
                if "{chapter}" in txt and (ctx["fields"].get("chapter") or "").endswith("...") and \
                        len(plain(doc.bf.get("cur") or book.title)) > 70:
                    flow_item(doc, p, "head_cut", ctx["fields"]["chapter"])
            if pg is None or bf_design.layer_of(it) != "front" or not doc.bf["content"].get(p):
                continue
            bx, by, bw_, bh_ = bf_design.box(it, W, H)
            top_, end_, tx, tw = pg[0], pg[1], pg[2], pg[3]
            if min(bx, bx + bw_) < tx + tw and max(bx, bx + bw_) > tx and min(by, by + bh_) < top_ and \
                    max(by, by + bh_) > end_ + 1:
                flow_item(doc, p, "over_text", it.get("kind"))

    def furniture(canv, doc):
        """(2.5.0, GitHub issue #11) With page designs: each page's design instead of the automatic page number
        and running header (the parts that are Automatic run the automatic furniture, unchanged). Full-page
        pictures, designed pages and the blank pages added at the start or end get nothing, as before. The behind
        layer (a background colour, behind items) goes in the form the page drew first (behind_start), so it
        prints under the page's text; that form is defined on every page."""
        p = canv.getPageNumber()
        cp = (doc.bf.get("chapter_page") or {}).get(p) if cdes is not None else None
        design = ctx = kinds = None
        if cp is None and pdes is None:
            auto_furniture(canv, doc)                  # (odd and even pages Automatic: as before)
        elif not (doc.bf.get("fullpage", {}).get(p) or doc.bf["userblank"].get(p)):
            design, ctx, kinds = page_design_ctx(doc, p, cp)
            # (Single pages: what the designer needs to draw this page's design over the page as printed)
            doc.bf.setdefault("pg_info", {})[p] = {
                "number": list(ctx["number"]) if ctx["number"] else None,
                "fields": {k: ctx["fields"].get(k, "") for k in bf_design.PAGE_FIELDS + bf_design.CHAPTER_FIELDS},
                "kinds": sorted(kinds) if kinds is not None else None, "chapter_page": cp is not None}
            canv.beginForm(f"bfdf{p}")     # (Single pages: the page's design apart from its text, in a form)
            bf_design.draw(canv, design, W, H, ctx, layer="front", kinds=kinds)
            canv.endForm()
            canv.doForm(f"bfdf{p}")
            design_findings(doc, p, design, ctx, kinds)
            if pn_wrap:                                # (BF-004: no number printed here, so no zone next pass)
                it = bf_design.number_item(design)
                if it is None or ctx["number"] is None or (kinds is not None and not bf_design.shows_here(it, kinds)):
                    doc._zone_hidden_now.add(p)
        elif pn_wrap and doc.bf.get("fullpage", {}).get(p):
            doc._zone_hidden_now.add(p)
        if behind:
            canv.beginForm(f"bfbg{p}")     # (always defined: a form used and never defined can't be saved)
            if design is not None:
                bf_design.draw(canv, design, W, H, ctx, layer="behind", kinds=kinds)
            canv.endForm()

    def behind_start(canv, doc):
        canv.doForm(f"bfbg{canv.getPageNumber()}")     # (2.5.0) the page's behind layer, under everything on it

    def auto_furniture(canv, doc):
        p = canv.getPageNumber()
        if doc.bf.get("fullpage", {}).get(p) or doc.bf["userblank"].get(p):
            if pn_wrap and doc.bf.get("fullpage", {}).get(p):
                doc._zone_hidden_now.add(p)     # (BF-004: no number there, so no zone next pass)
            return                              # a full-page picture or an added blank page: nothing on it
        blank = not doc.bf["content"].get(p)
        if blank and s["pn_hide_blank"]:
            return
        opener = doc.bf["opener"].get(p)
        odd = p % 2 == 1
        canv.saveState()
        label = doc.page_label(p)
        pos = bf_folio.printed_position(s)
        show = label and pos != "None" and not doc.bf["nonum"].get(p) and \
            not (opener and s["pn_hide_openers"]) and \
            not doc.bf.get("top_pic" if pos.startswith("Top") else "bottom_pic", {}).get(p)       # (3.0: a picture there)
        nsize = max(9.0, size * 0.8)
        if pn_wrap and label and pos != "None" and not show:
            doc._zone_hidden_now.add(p)          # (BF-004: no number on this page, so no zone there next pass)
        if show:
            # Where (bf_folio.anchor: the four positions of earlier versions exactly as before, plus top/bottom
            # left/right and the middle of the outside margin - left / right-hand = the page's place in the book)
            rule, dashes = s["pn_style"] == "Rule above", s["pn_style"] == "Dashes"
            x, y, how = bf_folio.anchor(pos, odd, W, H, mi, mo, mt, mb, fw, fh, nsize, pn_custom)
            if pos.startswith("Top"):                # (a small top margin and big type: its top was cut off)
                y = min(y, H - 3 - nsize * 0.72)
            # top / bottom centre: italic, rule above (not the middle of the edge or a custom position)
            centred = how == "center" and pos not in (bf_folio.MIDDLE, bf_folio.CUSTOM)
            v = doc.page_value(p)
            parts = folio.parts(v[0]) if folio.pictures and v and not v[1] else None
            if parts:
                draw_number_pictures(canv, parts, pos, x, y, how, centred and rule, dashes, nsize)
            else:
                txt = f"\u2014 {label} \u2014" if dashes else label
                canv.setFont(NI if centred and rule else NR, nsize)
                if how == "center":
                    canv.drawCentredString(x, y, txt)
                elif how == "right":
                    canv.drawRightString(x, y, txt)
                else:
                    canv.drawString(x, y, txt)
                if centred and rule:
                    canv.setLineWidth(0.5)
                    canv.line(x - 40, y + nsize + 2, x + 40, y + nsize + 2)
                if pos == bf_folio.MIDDLE and pdfmetrics.stringWidth(txt, NR, nsize) > mo - 4:
                    folio.note_once("wide", "Page numbers: some numbers are wider than the outside margin, so they "
                                            "reach into the text or the page edge (make the outside margin bigger "
                                            "or choose another position).")
        bs = doc.bf.get("body_start")
        if s["running_heads"] and not opener and not blank and bs and p >= bs and \
                not doc.bf.get("plate", {}).get(p) and not doc.bf.get("top_pic", {}).get(p):
            head = book.title if not odd else (doc.bf.get("cur") or book.title)
            head = plain(head)
            if len(head) > 70:
                head = head[:67] + "..."
                doc.bf.setdefault("flow_items", {}).setdefault(p, []).append(("head_cut", head))   # (2.5.0)
            hp = Paragraph(cov.apply(esc(head), st["head"].fontSize), st["head"])
            hy, full = H - mt * 0.55 - st["head"].fontSize * 0.25, head
            high = hp.wrapOn(canv, fw, H)[1]
            while high > st["head"].leading * 1.5 and hy + high > H - 4 and len(full) > 4:
                full = full[:-1]             # (3.1.0: its lines go up from the text - the first ones left the paper)
                hp = Paragraph(cov.apply(esc(full.rstrip(" .,;:") + "..."), st["head"].fontSize), st["head"])
                high = hp.wrapOn(canv, fw, H)[1]
            if full != head:
                doc.bf.setdefault("flow_items", {}).setdefault(p, []).append(("head_cut", head))
            if hy + high > H - 3:                # (a top margin too small for the head: as big as there is room for)
                fs = max(5.0, min(st["head"].fontSize, (mt - 4) / 1.2))
                text = full if full == head else full.rstrip(" .,;:") + "..."
                hp = Paragraph(cov.apply(esc(text), fs), ParagraphStyle("head_s", parent=st["head"], fontSize=fs, leading=fs * 1.2))
                high = hp.wrapOn(canv, fw, H)[1]
                hy = min(H - mt * 0.55 - fs * 0.25, H - 3 - high)
            hp.drawOn(canv, mi if odd else mo, hy)
        canv.restoreState()

    odd_f = Frame(mi, mb, fw, fh, 0, 0, 0, 0, id="odd")
    even_f = Frame(mo, mb, fw, fh, 0, 0, 0, 0, id="even")
    doc = BookDoc(out_path, s, book, pagesize=(W, H), leftMargin=mi, rightMargin=mo,
                  topMargin=mt, bottomMargin=mb, title=bf_core.no_halves(book.title or ""), author=bf_core.no_halves(book.author or ""),
                  creator="BookForge by ChunksBabyRuth")
    doc.folio = folio
    if places is not None:
        doc.places, doc.page_add = places, int(s.get("_page_add") or 0)
        for f in story:
            if getattr(f, "_bf_b", None) is not None and not isinstance(f, PagePicture):
                noted(f, ("pic", f._bf_b))
    if anchors_on:                               # (2.5.0) Single pages: every page's anchor, the changes found
        doc._anchors_on = True
        doc._sides_matter = designs_on           # (a flow fix alone is for its words' page, on either side)
        doc._lines_lead = st["body"].leading
        doc._windows_on = bool(page_changes or flow_changes)
        doc._chg_index, doc._chg_chapter, doc._chg_uid = {}, {}, {}
        doc._sec_titles = {ch.uid: plain(ch.title or ch.label or "") for ch in chapters}
        by_title = {}
        for u, t in doc._sec_titles.items():
            by_title.setdefault(t, u)

        def now_uid(a):
            """A chapter's id, or (the source read again: new ids) the id of the chapter with the same title."""
            u = a.get("uid")
            if u in doc._sec_titles or (u or "").startswith("#"):
                return u
            return by_title.get(a.get("title") or "\0", u)
        for c in page_changes or flow_changes:
            a = c.get("anchor") or {}
            if c.get("scope") == "chapter":
                doc._chg_chapter.setdefault((now_uid(a), a.get("side", "odd")), []).append(c)
                doc._chg_uid[c["id"]] = now_uid(a)
            else:
                if a.get("kind") == "chapter":
                    a = dict(a, uid=now_uid(a))
                sig = bf_design.anchor_sig(a)
                if sig is not None:
                    doc._chg_index.setdefault(sig, c)
    if behind:                                   # (2.5.0) the designs' behind layer
        templates = [PageTemplate("odd", [odd_f], onPage=behind_start, onPageEnd=furniture,
                                  autoNextPageTemplate="even"),
                     PageTemplate("even", [even_f], onPage=behind_start, onPageEnd=furniture,
                                  autoNextPageTemplate="odd")]
    elif designs_on:
        templates = [PageTemplate("odd", [odd_f], onPageEnd=furniture, autoNextPageTemplate="even"),
                     PageTemplate("even", [even_f], onPageEnd=furniture, autoNextPageTemplate="odd")]
    else:
        templates = [PageTemplate("odd", [odd_f], onPageEnd=auto_furniture, autoNextPageTemplate="even"),
                     PageTemplate("even", [even_f], onPageEnd=auto_furniture, autoNextPageTemplate="odd")]
    if pics_on:                                  # (3.0) pictures behind and in front of the text, frames
        doc.pics_on, doc.pic_lead, doc.pic_area = True, st["body"].leading, (fw, fh)
        doc.pic_frames = [(ch.uid, b) for ch in chapters for b in of_type(ch.blocks, "frame")]

        def under(canv, doc_, was):
            if was is not None:
                was(canv, doc_)
            canv.doForm(f"bfpb{canv.getPageNumber()}")

        def over(canv, doc_, was):
            was(canv, doc_)
            p = canv.getPageNumber()
            bf_picflow.draw_layer(canv, doc_, p, "front")
            canv.beginForm(f"bfpb{p}")               # (its pictures are known now; it printed under the page's text)
            bf_picflow.draw_layer(canv, doc_, p, "behind")
            canv.endForm()
        for t_ in templates:
            t_.onPage = functools.partial(under, was=behind_start if behind else None)
            t_.onPageEnd = functools.partial(over, was=t_.onPageEnd)
    pic_words = {}

    def words_on(text, size_, color):
        """(3.0) Words printed on a picture: in the book's title font, centred."""
        key = f"picw{size_:g}{color}"
        if key not in pic_words:
            pic_words[key] = ParagraphStyle(key, fontName=HT, fontSize=size_, leading=size_ * 1.25, alignment=TA_CENTER,
                                            textColor=HexColor(color))
        m = "<br/>".join(esc(x) for x in text.splitlines())
        return Paragraph(cov_for(HT).apply(m, size_), pic_words[key])
    doc.pic_words = words_on
    doc.addPageTemplates(templates)
    if pn_wrap:                                  # BF-004: frames around the number on the pages that have one
        wrap_clear, wrap_min = bf_folio.wrap_settings(s)
        note_clear, note_min = wrap_clear, wrap_min      # (what the notes say)
        if pdes is not None and wrap_items or pn_custom is None and cwrap:
            it0 = (wrap_items or [bf_design.number_item(cdes)])[0]       # (2.5.0) the designed number's own
            note_clear = bf_design.num(it0.get("clear"), 0.0, 144.0, 6.0)
            note_min = bf_design.num(it0.get("min_w"), 0.0, 20.0, 1.5) * inch
        templates[0]._bf_full, templates[1]._bf_full = odd_f, even_f

        def text_area(pg):
            ct = doc.bf.get("chapter_top", {}).get(pg)     # (2.5.0: a designed chapter page's text starts lower)
            if ct is not None:
                return (mi if pg % 2 else mo), mb, fw, H - ct - mb
            return (mi if pg % 2 else mo), mb, fw, fh
        doc._bf_text_area = text_area
        doc._zone_union = doc._zone_union_done = False
        doc._zone_passes = 0
        lead_body = st["body"].leading

        def number_box(d, pg, label, odd, body_start=None):
            """The size (w, h) in pt of the number as furniture draws it on page pg at the custom point."""
            nsize = max(9.0, size * 0.8)
            dashes = s["pn_style"] == "Dashes"
            v = d.page_value(pg, body_start)
            parts = folio.parts(v[0]) if folio.pictures and v and not v[1] else None
            px, py = bf_folio.custom_point(pn_custom, odd, W, H)
            if parts:
                dw = pdfmetrics.stringWidth("\u2014  \u2014", R, nsize) if dashes else 0
                cy = py
                h = folio.fit(parts, folio.auto_height(nsize), max_w=max(1.0, 2 * min(px, W - px) - dw),
                              max_h=max(1.0, 2 * min(cy, H - cy)))
                sz = folio.sizes(parts, h)
                gaps = (folio.gap if folio.mode == bf_folio.DIGIT_IMAGES else 0) * (len(sz) - 1)
                return sum(a for a, _b in sz) + gaps + dw, max(h, nsize if dashes else 0)
            txt = f"\u2014 {label} \u2014" if dashes else label
            return pdfmetrics.stringWidth(txt, NR, nsize), nsize

        def design_zone(d, pg, des, label, bs):
            """(2.5.0) The page design's number the text flows around on page pg: (cx, cy, w, h, clear, narrowest)
            or None (no number there, or its text goes through it)."""
            it = bf_design.number_item(des)
            if it is None or it.get("text_mode", "around") != "around":
                return None
            ctx = dict(dctx, number=(label, d.page_value(pg, bs)), folio=folio)
            r = bf_design.number_rect(it, ctx, W, H)
            if r is None:
                return None
            return r + (bf_design.num(it.get("clear"), 0.0, 144.0, 6.0),
                        bf_design.num(it.get("min_w"), 0.0, 20.0, 1.5) * inch)

        def zone_parts(d, pg, px, py, bw, bh, clear, min_w, area):
            """The frames of page pg around a number of bw x bh pt centred on (px, py), in the text area
            area = (x0, y0, width, height): above it, beside it, below it (BF-004)."""
            x0, y0, aw, ah = area
            z = bf_folio.wrap_zone(px, py, bw, bh, (x0, y0, x0 + aw, y0 + ah), clear, lead_body, min_w)
            if z is None:
                return None
            zx0, zy0, zx1, zy1 = z["zone"]
            parts_ = []
            if y0 + ah - zy1 >= 1:
                parts_.append(("above", x0, zy1, aw, y0 + ah - zy1))
            if z["side"] is not None:
                parts_.append(("beside", z["side"][0], zy0, z["side"][1] - z["side"][0], zy1 - zy0))
            else:
                d.bf.setdefault("zone_clear", set()).add(pg)
            if zy0 - y0 >= 1:
                parts_.append(("below", x0, y0, aw, zy0 - y0))
            frames = []
            for i, (role, fx, fy, w_, h_) in enumerate(parts_):
                f = ZoneFrame(fx, fy, w_, h_, 0, 0, 0, 0, id=f"{role}{pg}")
                f.role, f.follows, f.more, f.first = role, i > 0, i < len(parts_) - 1, i == 0
                f.zlead, f.zbottom, f.zarea_bottom = lead_body, py - bh / 2 - clear, y0
                frames.append(f)
            if frames:
                d.bf.setdefault("zone_pages", set()).add(pg)
                # what is kept free for sure: the number's box + the clearance, across to the side of the text
                # area (the frames move by whole lines around it, see handle_frameEnd)
                d.bf.setdefault("zone_rects", {})[pg] = (
                    (zx0, max(y0, py - bh / 2 - clear), zx1, min(y0 + ah, py + bh / 2 + clear)), z["side"])
            return frames or None

        def chapter_zone(d, pg, top, bs):
            """(2.5.0) A designed chapter page's frames around its number (its text from top pt down), or None."""
            if not cwrap or pg in (d._zone_dropped_prev or ()):
                return None
            label = d.page_label(pg, bs)
            if not label:
                return None
            got = design_zone(d, pg, changed(d, pg, cdes if pg % 2 == 1 else cdes_even), label, bs)
            if got is None:
                return None
            px, py, bw, bh, clear, min_w = got
            return zone_parts(d, pg, px, py, bw, bh, clear, min_w, ((mi if pg % 2 else mo), mb, fw, H - top - mb))
        doc._chapter_zone = chapter_zone

        def zone_frames(d, pg):
            if pg in (d._zone_dropped_prev or ()):
                d._zone_drop_number(pg)            # (decided last pass: the page needs its whole text area)
                return None
            if not d._zone_union and d._zone_hidden_prev is not None and pg in d._zone_hidden_prev:
                return None                        # no number on this page (last pass): no zone
            label, bs = d.page_label(pg), None
            if not label and d.bf.get("body_start") is None and pg == d._body_start_prev:
                # "Start at 1 on first chapter": the zone is made when the page begins, but this pass only learns
                # the numbering starts here when the chapter's heading is placed - on this page, after it began.
                # The pass before found where the first chapter starts: that page gets its zone (issue #9: its
                # number printed over the text). ZoneSettle makes another pass if that page changes.
                bs = d._body_start_prev
                label = d.page_label(pg, bs)
            if not label:
                return None
            odd = pg % 2 == 1
            if pdes is not None:                   # (2.5.0) the odd / even design's number
                got = design_zone(d, pg, changed(d, pg, pdes[0 if odd else 1]), label, bs)
                if got is None:
                    return None
                px, py, bw, bh, clear, min_w = got
            elif pn_custom is not None:
                bw, bh = number_box(d, pg, label, odd, bs)
                px, py = bf_folio.custom_point(pn_custom, odd, W, H)
                clear, min_w = wrap_clear, wrap_min
            else:
                return None                        # (2.5.0: only designed chapter pages have zones - their own)
            x0 = mi if odd else mo
            return zone_parts(d, pg, px, py, bw, bh, clear, min_w, (x0, mb, fw, fh))

        doc.zone_fn = zone_frames
        for i in range(len(story) - 1, -1, -1):
            f = story[i]
            if isinstance(f, PagePicture):
                story.insert(i + 1, EndPicturePage())
            elif type(f) is CondPageBreak:
                story[i] = ZoneCondBreak(f.height)
        story.insert(0, ZoneSettle(doc))
    if len(lost_pictures) > 5:
        log(f"{len(lost_pictures) - 5} more pictures couldn't be used and were left out.")
    bf_picflow.BookPicture.kept = 0
    log("Typesetting pages (this can take a while for long books)...")
    if progress is not None:
        progress.check()
        doc.setProgressCallBack(progress)
    if toc is not None or pn_wrap or des_toc is not None:      # (2.2.0: a designed contents page needs passes too)
        doc.multiBuild(story, maxPasses=12)
    else:
        doc.build(story)
    if cdes is not None:                         # (2.5.0) chapter title pages, in plain words
        if cont:
            folio.note_once("ccont", "Chapter title pages: chapters run on in Continuous mode, so they have no title "
                                     "page of their own - their headings are automatic.", info=True)
        elif shrunk_titles:
            folio.note_once("cshrink", f"Chapter title pages: {len(shrunk_titles)} chapter title(s) were printed "
                                       f"smaller to fit their boxes ({', '.join(shrunk_titles[:5])}). Make the boxes "
                                       f"bigger in the page designer to print them at their size.")
    if pn_wrap:                                  # BF-004: what the last pass did, in plain words
        zp = sorted(doc.bf.get("zone_pages", ()))
        folio.note_once("wrap", f"Page numbers: the text flows around the numbers inside the text area on "
                                f"{len(zp)} page(s), {note_clear:g} pt clear of them. The Word file, e-book, web "
                                f"page and text file have no fixed pages, so this is in the print PDF and the "
                                f"printing sheets only.", info=True)
        clear_pages = sorted(doc.bf.get("zone_clear", ()))
        if clear_pages:
            folio.note_once("wrap_clear", f"Page numbers: on {len(clear_pages)} page(s) there was less than "
                                          f"{note_min / 72:g} in of room beside the number, so the text "
                                          f"continues below it there (no text beside the number).", info=True)
        if doc.bf.get("zone_skips"):
            folio.note_once("wrap_skip", "Page numbers: pictures, tables, drop capitals and other parts that "
                                         "aren't running text never go beside a number; where one came next to "
                                         "it, it went below the number and the space beside it stayed empty.",
                            info=True)
        dropped = sorted(doc._zone_dropped_now)
        if dropped:
            shown = ", ".join(map(str, dropped[:12])) + (", \u2026" if len(dropped) > 12 else "")
            folio.note_once("wrap_drop", f"Page numbers: these pages have no number (pages: {shown}): a picture "
                                         f"on a page of its own, or something that can't be split or moved (a "
                                         f"tall picture or table row), needed the whole text area there.")
        if doc._zone_union:
            folio.note_once("wrap_union", "Page numbers: the pages without a number (chapter openings, the title "
                                          "page) kept changing while the text was flowed around the numbers, so "
                                          "every page that can have a number keeps room for it.")
    fs = doc.bf.get("fn_stats") or {}
    if fs.get("next"):                          # (whole sentences, so they can be translated - BF-002)
        log(f"Footnotes: {fs.get('bottom', 0)} at the foot of the page their paragraph ends on, {fs['next']} at the "
            f"foot of the next page (there was no room left). The e-book, Word file and web page keep them after "
            f"their paragraph.")
    elif fs.get("bottom"):
        log(f"Footnotes: {fs['bottom']} at the foot of the page their paragraph ends on. The e-book, Word file and "
            f"web page keep them after their paragraph.")
    if fn_inline[0]:
        log(f"Footnotes: {fn_inline[0]} note(s) longer than two fifths of a page follow their paragraph instead.")
    if fn_inline[1] and s.get("fn_place", FN_PLACES[0]) == FN_PLACES[0]:
        log(f"Footnotes: the text flows around the page numbers inside the text area, so the {fn_inline[1]} "
            "footnote(s) follow their paragraph.")
    if pics_on:
        bf_picflow.report(doc, chapters, log)
    moving = sum(1 for ch in chapters for b in ch.blocks if b.kind == "image" and b.image and
                 bf_pictures.is_animated(b.image))
    if moving:
        log(f"{moving} animated picture(s) (GIF) are printed as one still frame - the first one that shows "
            "something. The e-book and the web page keep the animation.")
    if narrowed:
        log(f"Some paragraphs' indents were wider than the page leaves room for, so they were made smaller: the text "
            f"keeps at least {min_text / inch:.2g} in of width.")
    if unbroken:
        log("Links longer than a line are broken at the end of each line (their paragraphs aren't hyphenated), so "
            "they stay on the page.")
    if toc is not None and toc.shortened:
        log(f"Contents: {len(toc.shortened)} very long title(s) are shortened on the contents page (\u201c"
            f"{toc.shortened[0][:40]}...\u201d); the chapter itself keeps the whole title.")
    fallback_report(covs, emoji_plan, fb_names, log)
    if hyph is not None:
        log(f"Hyphenation: {s.get('hyph_lang')}" + (" + your word list" if (s.get("hyph_words") or "").strip()
                                                    else ""))
    anchors = doc.bf.get("anchors", {})
    book._chapter_pages = [(id(ch), anchors.get(f"ch{ci}")) for ci, ch in enumerate(chapters)]
    book._toc_labels = dict(doc.bf.get("toc_labels", {}))      # chapter uid -> page number (for Edit contents)
    book._empty_pages = empty_pages(doc)
    book._number_zones = dict(doc.bf.get("zone_rects", {})) if pn_wrap else {}    # BF-004 (for the checks)
    # (2.5.0) Single pages: each page's anchor (the designer's navigator) and what became of each change
    book._page_anchors = dict(doc.bf.get("page_anchor", {})) if anchors_on else {}
    book._change_status = change_status(doc, page_changes or flow_changes) if anchors_on else {}
    book._page_info = dict(doc.bf.get("pg_info", {})) if designs_on else {}
    for state in ("side", "lost"):              # (whole sentences, so they can be translated - BF-002)
        made = [str((c.get("was") or {}).get("label") or (c.get("was") or {}).get("page") or "?")
                for c in page_changes or flow_changes
                if (book._change_status.get(c["id"]) or {}).get("state") == state and c.get("scope") != "chapter"]
        if not made:
            continue
        shown = ", ".join(made[:12]) + (", \u2026" if len(made) > 12 else "")
        if not designs_on:                      # (flow fixes on a book without page designs)
            folio.note_once("chg_lost", f"Flow fixes: {len(made)} flow fix(es) aren't used, because no page starts "
                                        f"with their words now (made on pages: {shown}). Forgemaster can make them "
                                        f"again.")
        elif state == "side":
            folio.note_once("chg_side", f"Single pages: {len(made)} page change(s) aren't used, because their words "
                                        f"now start a page on the other side (made on pages: {shown}). Page designs "
                                        f"→ Single pages: Apply mirrored, Apply as it is, or Remove.")
        else:
            folio.note_once("chg_lost", f"Single pages: {len(made)} page change(s) aren't used, because no page starts "
                                        f"with their words now (made on pages: {shown}). Page designs → Single "
                                        f"pages shows the page that holds them.")
    # (2.5.0) Book flow: what the last pass found on each page (bf_flow turns it into the checks)
    import bf_flow
    book._flow_rec = bf_flow.record(doc, s, (W, H), st["body"].leading, book._chapter_pages,
                                    sorted(getattr(doc, "_zone_dropped_now", ()) or ()))
    book._folio_notes = folio.report()             # page-number pictures missing, Roman range, too big...
    for note in book._folio_notes:
        log("WARNING: " + note)
    book._folio_infos = list(folio.infos)          # what was done as asked (not warnings)
    for note in book._folio_infos:
        log("Note: " + note)
    # the pages left blank on purpose by the layout (not the "Blank pages at beginning/end" ones): page -> why
    book._planned_blanks = {p: why for p, why in sorted(doc.bf.get("planned", {}).items())
                            if not doc.bf["content"].get(p)}
    if book._empty_pages:
        log("WARNING: " + empty_pages_note(book._empty_pages))
    fitted = getattr(book, "_contents_fit", None)
    if fitted is not None and toc is not None:
        fitted["split"] = toc.pages > 1             # did the contents run onto a second page (last pass)?
        if fitted["fits"] and fitted["split"]:      # (measured to fit, so this should never happen)
            fitted["fits"] = False
            log("WARNING: " + contents_fit_note(fitted))
    if s.get("toc") and book.toc:
        # A number typed in "Edit contents" is always printed as typed - but say so when it isn't the page
        # the chapter really starts on, so a stale correction is noticed instead of silently printed.
        names = {e["uid"]: e["text"] for e in contents_entries(book, s)}
        for ed in book.toc:
            real = book._toc_labels.get(ed.get("uid"))
            typed = (ed.get("page") or "").strip()
            if typed and real and typed != real and ed.get("show", True):
                log(f"Contents: you typed page {typed} for \u201c{ed.get('title') or names.get(ed['uid'], '')}\u201d "
                    f"- it starts on page {real}. (Edit contents > Page number, empty = automatic.)")
    return doc.page
