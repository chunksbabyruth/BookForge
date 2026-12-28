"""Writing systems that need more than letters drawn one after another (BF-002, Phase 9): the print PDF's text in
Hindi, Bengali and other Indic scripts, Arabic, Shahmukhi / Urdu, Persian and Hebrew, Chinese and Japanese.

ReportLab (the PDF engine) already knows how to do this when two small libraries are there:
- uharfbuzz (HarfBuzz) shapes the text: conjuncts, vowel signs and marks in place, Arabic letters joined;
- python-bidi puts right-to-left text in the order it is read (ReportLab's own "rlbidi" isn't on PyPI, so
  log2vis below gives ReportLab the same thing from python-bidi's Unicode bidi algorithm).
Without them BookForge works as before.

What is changed is kept to paragraphs that need it, so a book in a Latin, Cyrillic or Greek script prints exactly
as before:
- a paragraph with letters of such a script gets a copy of its style with shaping on, hyphenation off (a hyphen
  must never cut a letter cluster), and - with right-to-left letters - ReportLab's bidi ordering (a paragraph that
  starts right-to-left is set right-to-left: left aligned becomes right aligned);
- a paragraph with Chinese or Japanese characters is broken between characters, with the line-breaking rules
  for punctuation (kinsoku: no closing mark at the start of a line, no opening mark at the end) and without
  cutting Latin words or numbers in it (ReportLab's own CJK breaking did both);
- only the words in such scripts are shaped, so Latin words keep their exact spacing.

Import this module before ReportLab's text drawing is imported (bf_pdf, bf_impose, bf_folio and BookForge do).
"""
import html as _html
import re
import sys
import types
import unicodedata
import weakref

# ---------------------------------------------------------------- right-to-left order for ReportLab (before import)
_BIDI_CONTROLS = set("‎‏‪‫‬‭‮⁦⁧⁨⁩")


def log2vis(text, base_direction=None, clean=True, positions_V_to_L=None, **_kw):
    """rlbidi.log2vis for ReportLab: text in the order it is shown (base_direction "RTL" / "LTR"), and in
    positions_V_to_L the logical index of each shown character."""
    from bidi import algorithm as A
    storage = A.get_empty_storage()
    level = 1 if base_direction in ("RTL", "R") else 0 if base_direction in ("LTR", "L") else \
        A.get_base_level(text, False)
    storage["base_level"] = level
    storage["base_dir"] = ("L", "R")[level]
    A.get_embedding_levels(text, storage, False, False)
    for i, ch in enumerate(storage["chars"]):
        ch["_bf_i"] = i
    A.explicit_embed_and_overrides(storage, False)
    A.resolve_weak_types(storage, False)
    A.resolve_neutral_types(storage, False)
    A.resolve_implicit_levels(storage, False)
    A.reorder_resolved_levels(storage, False)
    A.apply_mirroring(storage, False)
    chars = storage["chars"]
    if clean:
        chars = [c for c in chars if c["ch"] not in _BIDI_CONTROLS]
    if positions_V_to_L is not None:
        positions_V_to_L[:] = [c["_bf_i"] for c in chars]
    return "".join(c["ch"] for c in chars)


def _install_bidi():
    if "rlbidi" in sys.modules or "reportlab.pdfgen.textobject" in sys.modules:
        return
    try:
        import rlbidi  # noqa: F401  (ReportLab's own, when it is installed)
        return
    except ImportError:
        pass
    try:
        from bidi import algorithm  # noqa: F401
    except ImportError:
        return
    mod = types.ModuleType("rlbidi")
    mod.log2vis = log2vis
    mod.__doc__ = "log2vis from python-bidi (bf_script)"
    sys.modules["rlbidi"] = mod


_install_bidi()

from reportlab.lib.enums import TA_LEFT, TA_RIGHT                                   # noqa: E402
from reportlab.lib.styles import ParagraphStyle                                     # noqa: E402
from reportlab.lib.textsplit import ALL_CANNOT_END, ALL_CANNOT_START               # noqa: E402
from reportlab.pdfbase import pdfmetrics                                            # noqa: E402
from reportlab.pdfbase import ttfonts as _rlttf                                     # noqa: E402
from reportlab.pdfgen import textobject as _rltext                                  # noqa: E402
from reportlab.platypus import paragraph as _rlp                                    # noqa: E402

BIDI = bool(_rltext.rtlSupport)                       # right-to-left order available
SHAPING = getattr(_rlttf, "uharfbuzz", None) is not None   # HarfBuzz shaping available

# letters of scripts that are shaped (joined, reordered, marks placed); Hebrew and Arabic also run right to left
COMPLEX = re.compile("[֐-ࣿऀ-෿฀-࿿က-႟ក-᢯ᤀ-᪯"
                     "ᬀ-ᱏꠀ-ꣿꦀ-꧟ꨀ-꫟יִ-﷿ﹰ-﻿"
                     "\U00010a00-\U00010a5f\U00011000-\U0001133f]")
RTL_STRONG = re.compile("[֐-ࣿיִ-﷿ﹰ-﻿\U00010800-\U00010fff\U0001e800-\U0001efff]")
RTL_ALONE = re.compile("[\u05d0-\u05ea]")               # (3.1.0) Hebrew letters: never joined, so one can stand alone
CJK = re.compile("[぀-ヿㇰ-ㇿ㐀-䶿一-鿿豈-﫿\U00020000-\U0003134f]")
_TAG = re.compile(r"<[^>]*>")


def text_of(markup):
    """The characters of a paragraph's markup (no tags, entities as characters)."""
    return _html.unescape(_TAG.sub("", markup or ""))


def needs(markup):
    """(complex, rtl_first, has_rtl, cjk) for a paragraph's markup."""
    if not markup or markup.isascii():
        return False, False, False, False
    t = text_of(markup)
    complex_ = bool(COMPLEX.search(t))
    has_rtl = bool(RTL_STRONG.search(t))
    first = False
    if has_rtl:
        for ch in t:
            d = unicodedata.bidirectional(ch)
            if d in ("R", "AL"):
                first = True
                break
            if d == "L":
                break
    return complex_, first, has_rtl, bool(CJK.search(t))


_VARIANTS = weakref.WeakKeyDictionary()


def style_for(style, markup):
    """The paragraph style to set this markup with: the same style, or a copy for shaped / right-to-left /
    CJK text (see the module's description)."""
    if style is None or not isinstance(markup, str) or markup.isascii():
        return style
    complex_, rtl_first, has_rtl, cjk = needs(markup)
    flags = ("shape" if (complex_ or has_rtl) and SHAPING else "",
             ("RTL" if rtl_first else "LTR") if has_rtl else "",
             "CJK" if cjk and not has_rtl and not getattr(style, "wordWrap", None) else "")
    if not any(flags):
        return style
    try:
        bucket = _VARIANTS.setdefault(style, {})
    except TypeError:
        bucket = {}
    if flags in bucket:
        return bucket[flags]
    kw = {}
    if flags[0]:
        kw.update(shaping=1)
        font = pdfmetrics.getFont(style.fontName)
        if not getattr(font, "shapable", False) and not isinstance(font, _rlttf.TTFont):
            # A PDF font (Times...) can't be shaped, and ReportLab then shapes nothing in the paragraph - not even
            # the words drawn in a font for missing characters. Words in a PDF font are left as they are anyway.
            font.shapable = True
    if flags[0] or flags[2]:
        kw.update(hyphenationLang=None, embeddedHyphenation=0)
    if flags[1] == "RTL":
        # ReportLab's right-to-left alignment (a right-aligned last line, the bullet on the right); the words of
        # each line are put in reading order when it is drawn (_draw_para)
        # (set in where it starts: on the right; a contents entry's page number goes to the left, see BookTOC)
        kw.update(wordWrap="RTL", leftIndent=style.rightIndent, rightIndent=style.leftIndent)
        if style.alignment == TA_LEFT:
            kw.update(alignment=TA_RIGHT)
    elif flags[2]:
        kw.update(wordWrap="CJK")
    v = ParagraphStyle(f"{style.name}_s{''.join(f[:1] for f in flags if f)}", parent=style, **kw)
    v._bf_dir = "R" if flags[1] == "RTL" else "L" if flags[1] else ""
    bucket[flags] = v
    return v


# ---------------------------------------------------------------- the hooks into ReportLab
_orig_init = _rlp.Paragraph.__init__


def _paragraph_init(self, text, style=None, *args, **kwargs):
    if style is not None and isinstance(text, str) and not text.isascii():
        style = style_for(style, text)
    _orig_init(self, text, style, *args, **kwargs)


_orig_shape_word = _rlp.shapeFragWord


def _width(f, s):
    cb = getattr(f, "cbDefn", None)
    if cb is not None:
        return getattr(cb, "width", 0) or 0
    return pdfmetrics.stringWidth(s, f.fontName, f.fontSize)


def _no_joiner_gaps(w):
    """A shaped word without the empty glyphs HarfBuzz leaves for U+200C / U+200D: ReportLab holds them as spaces of no width, and
    a right-to-left word was cut in two there, its halves changing places. (3.2.0) A space that is left was a no-break space (many
    fonts, also Windows' own, have one glyph for both): it becomes one again, or the two words it holds changed places."""
    for i in range(1, len(w)):
        f, s = w[i]
        if isinstance(s, _rlttf.ShapedStr) and " " in s:
            data = s.__shapeData__
            keep = [k for k, c in enumerate(s) if c != " " or abs(data[k].x_advance) > 1e-6]
            w[i] = (f, _rlttf.ShapedStr("".join(s[k] for k in keep).replace(" ", "\u00a0"), [data[k] for k in keep]))
    return w


def _shape_word(w, *args, **kwargs):
    """Shape only the words in a script that needs it (Latin words keep ReportLab's unshaped spacing), each run of
    one font with that font. (ReportLab shapes a whole word with its first font: a full stop or a bracket in
    another font right after Hindi or Arabic letters came out as a wrong letter.)"""
    try:
        frags = list(w[1:])
        if not any(isinstance(s, str) and COMPLEX.search(s) for _f, s in frags):
            return w
        if not any(unicodedata.category(c)[0] == "L" for _f, s in frags if isinstance(s, str) for c in s):
            return w                      # (a number - ۲۰۲۶ - is read left to right, so it isn't shaped)
        groups = []
        for f, s in frags:
            key = None if hasattr(f, "cbDefn") else f.fontName
            if groups and groups[-1][0] == key and key is not None:
                groups[-1][1].append((f, s))
            else:
                groups.append((key, [(f, s)]))
        if len(groups) == 1:
            return _note_shapes(_no_joiner_gaps(_orig_shape_word(w, *args, **kwargs)), "".join(s for _f, s in frags if isinstance(s, str)))
        out, total, changed = [], 0.0, False
        for key, g in groups:
            gw = sum(_width(f, s) for f, s in g)
            if key is not None and any(isinstance(s, str) and COMPLEX.search(s) for _f, s in g):
                piece = w.__class__([gw] + g)
                sh = _note_shapes(_no_joiner_gaps(_orig_shape_word(piece, *args, **kwargs)), "".join(s for _f, s in g if isinstance(s, str)))
                if sh is not piece:
                    changed = True
                    out.extend(sh[1:])
                    total += sh[0]
                    continue
            out.extend(g)
            total += gw
        if not changed:
            return w
        return _rlttf.makeShapedFragWord(w)([total] + out)
    except Exception:
        return w


HANG = set("、。，．,.")          # may hang in the margin at the end of a line (、。，．)
NO_START = set(ALL_CANNOT_START) | set(")]}>,.;:!?%’”»›…‐–ー")
NO_END = set(ALL_CANNOT_END) | set("([{<‘“«‹")


def _space(c):
    """A space character (a picture or a line break in a CJK line is held as an empty text: not one)."""
    return len(c) == 1 and unicodedata.category(c) == "Zs"


def _breakable(prev, cur):
    """Whether a line may break between the characters prev and cur in CJK text."""
    if cur in NO_START or prev in NO_END:
        return False
    if len(cur) != 1 or len(prev) != 1:
        return True                                    # (next to a picture or a line break: a line may break)
    if unicodedata.category(cur) == "Zs":
        return False                                   # (break after the space, not before it)
    if unicodedata.category(prev) == "Zs":
        return True
    if unicodedata.combining(cur) or cur in "‍‌️︎":
        return False
    wide = lambda c: ord(c) >= 0x2e80 and unicodedata.east_asian_width(c) in "WF"   # noqa: E731
    return wide(prev) or wide(cur)                     # (never inside a Latin word or a number)


def cjkFragSplit(frags, maxWidths, calcBounds, encoding="utf8"):
    """ReportLab's CJK line splitting with the punctuation rules and whole Latin words (replaces its own)."""
    U = []
    for f in frags:
        text = f.text
        if isinstance(text, bytes):
            text = text.decode(encoding)
        if text:
            U.extend([_rlp.cjkU(t, f, encoding) for t in text])
        else:
            U.append(_rlp.cjkU(text, f, encoding))
    lines = []
    n = len(U)
    start = 0
    li = 0
    while start < n:
        try:
            maxWidth = maxWidths[li]
        except IndexError:
            maxWidth = maxWidths[-1]
        used, i, last_ok, forced = 0.0, start, None, False
        while i < n:
            u = U[i]
            w = u.width
            if hasattr(w, "normalizedValue"):
                w._normalizer = maxWidth
                w = w.normalizedValue(maxWidth)
            if hasattr(u.frag, "lineBreak"):
                used += w
                i += 1
                forced = True
                break
            if i > start and _breakable(U[i - 1], u):
                last_ok = i
            if used + w > maxWidth + _rlp._FUZZ and i > start:
                if u in HANG and used <= maxWidth + _rlp._FUZZ and (i + 1 >= n or _breakable(u, U[i + 1])):
                    used += w                          # (a comma or full stop hangs in the margin - unless the
                    i += 1                             # next character can't start a line either: “，。！？”)
                    break
                if last_ok is not None and last_ok > start:
                    used -= sum(x.width for x in U[last_ok:i])
                    i = last_ok
                break
            used += w
            i += 1
        end = i
        line = U[start:end]
        while line and _space(line[-1]) and not forced:
            used -= line[-1].width
            line = line[:-1]
        ln = _rlp.makeCJKParaLine(line, maxWidth, used, maxWidth - used, forced, calcBounds)
        ln._bf_cjk = True
        lines.append(ln)
        li += 1
        start = end
        while start < n and _space(U[start]) and not hasattr(U[start].frag, "lineBreak"):
            start += 1                                 # (no space at the start of the next line)
    return _rlp.ParaLines(kind=1, lines=lines)


# Letter shapes a font has no Unicode sign for get one of their own (U+E000...) when a word is shaped, and Unicode counts those as
# left-to-right: Arabic words that start with such a shape changed places with their neighbours. (font, sign) -> "R" / "AL" / "L"
_SHAPES = {}


def _own_sign(c):
    return "\ue000" <= c <= "\uf8ff" or c >= "\U000f0000"


def _note_shapes(word, text):
    """Remember what kind of letters (Unicode's R, AL or L) the shapes of this word come from."""
    way = next((d for d in (unicodedata.bidirectional(c) for c in text if not _own_sign(c)) if d in ("R", "AL", "L")), None)
    if way:
        for f, s in word[1:]:
            if isinstance(s, str):
                for c in s:
                    if _own_sign(c):
                        _SHAPES[(getattr(f, "fontName", ""), c)] = way
    return word


def _stands_for(frag, part):
    """The letter a shaped Hebrew or Arabic word counts as when a line is put in order (numbers go differently after the two), or None
    for a word of another script, which is still in the order it is written."""
    font = getattr(frag, "fontName", "")
    for c in part:
        d = _SHAPES.get((font, c)) if _own_sign(c) else unicodedata.bidirectional(c)
        if d in ("R", "AL"):
            return "\u05d0" if d == "R" else "\u0627"
    return None


def visual_words(words, rtl):
    """A line's frags (ReportLab FragLine.words, in reading order) as frags in the order they are seen: Unicode's rules for
    right-to-left text (python-bidi, as in log2vis), with each shaped Hebrew or Arabic word as one letter - HarfBuzz has put its shapes
    in the order they are seen already."""
    cells = []                                     # (its letter, its frag, where its text stands in the frag's)
    for f in words:
        t = getattr(f, "text", "")
        if hasattr(f, "cbDefn") or not isinstance(t, str) or not t:
            cells.append(("\ufffc", f, None, 0))
            continue
        shaped, i = isinstance(t, _rlttf.ShapedStr), 0
        while i < len(t):
            j = i + 1
            if shaped and t[i] != " ":
                j = t.find(" ", i) if " " in t[i:] else len(t)
                one = _stands_for(f, t[i:j])
                if one:
                    cells.append((one, f, i, j))
                    i = j
                    continue
                j = i + 1
            while not shaped and j < len(t) and unicodedata.category(t[j]) in ("Mn", "Me"):
                j += 1
            cells.append(("a" if _own_sign(t[i]) else t[i], f, i, j))
            i = j
    if not any(unicodedata.bidirectional(c[0]) in ("R", "AL", "AN") for c in cells) and not rtl:
        return words
    order, out, last = [], [], None
    seen = log2vis("".join(c[0] for c in cells), "RTL" if rtl else "LTR", clean=False, positions_V_to_L=order)
    for shown, k in zip(seen, order):
        letter, f, i, j = cells[k]
        if i is None:
            out.append(f)
            last = None
            continue
        if letter in _BIDI_CONTROLS:
            continue
        same = shown == letter or letter in ("a", "\u05d0", "\u0627")
        if last and last[0] is f and last[2] == i and same and last[3] and " " not in (f.text[i], f.text[last[2] - 1]):
            out[-1].text = f.text[last[1]:j]                       # (the next letters of the same piece)
            last = (f, last[1], j, True)
        else:
            out.append(f.clone(text=f.text[i:j] if same else shown + str(f.text[i + 1:j])))
            last = (f, i, j, same)
    return out


def _break_lines_cjk(self, maxWidths):
    """ReportLab's breakLinesCJK, with one text run (a paragraph in one font) broken by cjkFragSplit above too
    (ReportLab used a simpler splitter there, without the punctuation rules)."""
    if not isinstance(maxWidths, (list, tuple)):
        maxWidths = [maxWidths]
    style = self.style
    self.height = 0
    _rlp._handleBulletWidth(self.bulletText, style, maxWidths)
    frags = self.frags
    if len(frags) <= 0:
        return _rlp.ParaLines(kind=0, fontSize=style.fontSize, fontName=style.fontName, textColor=style.textColor,
                              lines=[], ascent=style.fontSize, descent=-0.2 * style.fontSize)
    if hasattr(self, "blPara") and getattr(self, "_splitpara", 0) and getattr(self.blPara, "kind", 0) == 1:
        return self.blPara
    autoLeading = getattr(self, "autoLeading", getattr(style, "autoLeading", ""))
    return cjkFragSplit(frags, maxWidths, autoLeading not in ("", "off"))


_orig_justify_x = _rlp._justifyDrawParaLineX


def _justify_line_x(tx, offset, line, last=0):
    """A justified line of Chinese or Japanese is filled by spacing all its characters a little (it has few or no
    spaces: ReportLab stretched only those, leaving big gaps around a Latin word)."""
    if getattr(line, "_bf_cjk", False) and not last and not getattr(line, "lineBreak", False) \
            and line.extraSpace > 1e-6:
        n = sum(len(getattr(w, "text", "") or "") for w in line.words if not hasattr(w, "cbDefn")) - 1
        if n > 0:
            tx._x_offset = offset
            _rlp.setXPos(tx, offset)
            tx.setCharSpace(line.extraSpace / n)
            _rlp._putFragLine(offset, tx, line, last, "justify")
            tx.setCharSpace(0)
            _rlp.setXPos(tx, -offset)
            return
    return _orig_justify_x(tx, offset, line, last)


def _from_its_place(orig):
    """ReportLab's centred / right-aligned line, when it has to be squeezed to fit, forgets to move to where the line starts - and
    moves back from there afterwards: every following line of the paragraph was too far left by the first-line indent, off the
    paper with a big one."""
    def draw(tx, offset, line, last=0):
        if abs(offset) > 1e-6 and line.extraSpace <= -1e-8 and not getattr(line, "preformatted", False):
            gaps = line.wordCount + sum(_rlp._nbspCount(w.text) for w in line.words if not hasattr(w, "cbDefn")) - 1
            if gaps > 0:
                _rlp.setXPos(tx, offset)
        return orig(tx, offset, line, last)
    return draw


_center_line_x = _from_its_place(_rlp._centerDrawParaLineX)
_right_line_x = _from_its_place(_rlp._rightDrawParaLineX)
_orig_draw_para = _rlp.Paragraph.drawPara


def _draw_para(self, debug=0):
    """Paragraphs with right-to-left text: each line's words in the order they are seen (ReportLab 5 leaves
    them in reading order when they are shaped or in more than one font)."""
    d = getattr(self.style, "_bf_dir", "")
    bl = getattr(self, "blPara", None)
    first = self.style.firstLineIndent
    if d == "R" and first and bl is not None and not self.bulletText and not getattr(self, "_bf_placed", False):
        # the first line is set in on the right, where it starts (ReportLab leaves the space at its end)
        was, n = getattr(self, "_offsets", None), len(bl.lines)
        off = list(was or [0])
        off += [off[-1]] * (n - len(off))
        self._offsets, self._bf_placed = [off[0] - first] + off[1:], True
        try:
            return _draw_para(self, debug)
        finally:
            self._bf_placed = False
            if was is None:
                del self._offsets
            else:
                self._offsets = was
    if not d or bl is None or getattr(bl, "kind", 0) != 1:
        return _orig_draw_para(self, debug)
    saved = [(ln, ln.words) for ln in bl.lines]
    try:
        for ln in bl.lines:
            vis = visual_words(ln.words, d == "R")
            ln.words = vis[::-1] if self.style.wordWrap == "RTL" else vis   # (ReportLab turns RTL lines round)
        return _orig_draw_para(self, debug)
    finally:
        for ln, w in saved:
            ln.words = w


def _set_rise(tx, rise):
    """ReportLab's setRise fails when a word starts with a raised sign and nothing has been written before it in its font (an Arabic
    title in the running head stopped the whole book), and loses count of the height when it replaces its own last move."""
    from reportlab.pdfgen.textobject import fp_str
    if tx._code and tx._code[-1].endswith(" Ts"):
        tx._y += tx._rise
        tx._code.pop()
    tx._rise = rise
    tx._y -= rise
    tx._code.append(f"{fp_str(rise)} Ts")


def install():
    """Put the hooks in place (once)."""
    if getattr(_rlp.Paragraph.__init__, "_bf_script", False):
        return
    _paragraph_init._bf_script = True
    _rlp.Paragraph.__init__ = _paragraph_init
    _rlp.shapeFragWord = _shape_word
    _rlp.cjkFragSplit = cjkFragSplit
    _rlp.Paragraph.drawPara = _draw_para
    _rlp._justifyDrawParaLineX = _justify_line_x
    _rlp._centerDrawParaLineX = _center_line_x
    _rlp._rightDrawParaLineX = _right_line_x
    _rlp.Paragraph.breakLinesCJK = _break_lines_cjk
    from reportlab.pdfgen.textobject import PDFTextObject
    PDFTextObject.setRise = _set_rise


install()
