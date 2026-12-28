"""BookForge page designs (2.2.0): a title page or a contents page laid out freely, instead of the automatic one.

A design is kept with the book (book.designs, saved in projects; never in settings or presets):

    book.designs["title"]    = {"use": bool, "bg": "#RRGGBB" or "", "items": [item, ...]}
    book.designs["contents"] = the same

"use" is the choice on Book Structure ("Designed"); off, the automatic page prints exactly as before and the design is
kept for later. Items are drawn in order (the last on top). Every item has a kind, a box on the page (x, y, w, h as
fractions of the finished page, from its top left corner, so a design follows a change of page size) and its own look.

    text      words (with {title} {subtitle} {author} {credit} filled in from Book Details), font, size, bold, italic,
              colour, alignment, vertical alignment, line spacing
    picture   a picture (kept in the design), fitted in its box, filling it (cropped) or stretched to it
    line      from the box's top left corner to its bottom right one (a flat box: a straight rule), colour, width
    box       a rectangle: outline colour and width, fill colour
    list      (contents only) the contents entries - the same entries as the automatic contents, with Edit contents'
              changes - with their page numbers, in its own font, sizes, spacing, indent, leader and numbers
    entry     (contents only) one contents entry: its words, its page number or both
    number    (2.5.0, page designs only) the page number: its point is the middle of its box; its own font, size,
              colour, alignment, words before / after it ("\u2014 " ... " \u2014", "Page "), a line above it; the
              numerals and numbering come from Page numbers & headers (pictures too, fitted to the box)

2.5.0 (GitHub issue #11): every odd and every even page of the book can have its own design too, drawn with the page:

    book.designs["page_odd"]  = {"use": bool, "bg": ..., "items": [...]}   # "use": odd AND even pages are designed
    book.designs["page_even"] = {"bg": ..., "items": [...]}                 # ("use" comes from page_odd)

    book.designs["chapter"]   = {"use": bool, "bg": ..., "items": [...], "text_top": 0.36, "mirror_even": True}
                                # the page each chapter starts on (New page / Right-hand page, a chapter with a number
                                # line or a title): its heading boxes ({chapter_label} {chapter_title}
                                # {chapter_subtitle} {chapter_number}), its number and decorations; its text starts at
                                # "text_top" (a fraction of the page height, from the top) instead of under an
                                # automatic heading; mirrored on even pages when "mirror_even"

Their items have two more keys (read with defaults, so older designs are unchanged): "layer" ("front": printed over
the page's text, the standard; "behind": under it) and "on" (the kinds of page the item shows on besides ordinary
text pages: the title page, pages before the first chapter, blank pages, pages with a placed picture, chapter opening
pages - SHOW_ON). Text boxes there can also hold {chapter} (what the running header prints), {part} and {page}.

2.5.0 Single pages: any one page can have changes of its own on top of its design, kept in the same place:

    book.designs["changes"] = [{"id", "scope": "page" | "chapter", "anchor": {...}, "items": {item id: {...}},
                                "added": [item, ...], "order": [ids] (only when restacked), "bg": None | colour,
                                "nothing": bool, "lines": 0, "spread_lines": 0, "was": {"page": n, "label": "n"}}, ...]

"lines" and "spread_lines" are flow fixes: the page's text area one or two body lines longer (+) or shorter (-); a
spread fix is kept on the spread's left (even) page and is for its right page too, so the two stay level.

A change keeps only what was changed (so a later change to the design still reaches the page). Its page is found
again while the book is typeset, by what the page holds, never by its number (anchor_words, anchor_sig): the 8
words after the page's first word (the nth page of the book starting with them), a chapter's own first page by its
chapter, a
page without words as the nth page after one with words. A chapter-wide change ("scope": "chapter") is for the odd or
the even pages of one chapter. with_changes() makes the page's design, change_of() the change between two designs.

The PDF draws a design with this module (DesignedPage); the designer window draws the same page through the same code
(page_pdf), so it shows exactly what prints. The contents' page numbers come from the typesetting pass before
(DesignIndex, which makes the PDF typeset again until they settle, like the automatic contents).
"""
import bf_script  # noqa: F401  (first: shaping and right-to-left text for ReportLab - see bf_script)
import copy
import html
import io
import re
import uuid

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import Flowable, Paragraph
from reportlab.platypus.tableofcontents import IndexingFlowable

KINDS = ("text", "picture", "line", "box", "list", "entry", "number")
PAGES = ("title", "contents")                   # designs that take a whole page
SIDES = ("page_odd", "page_even")               # (2.5.0) designs drawn on every odd / even page of the book
LAYERS = ("front", "behind")                    # (2.5.0) over the page's text (standard) / under it
# (2.5.0) the kinds of page an odd / even page item can also show on ("Shows on"); an ordinary text page shows every
# item. A page of several kinds (a blank page before the first chapter) shows the items ticked for all of them.
SHOW_ON = ("title", "front", "blank", "pictures", "openers")
SHOW_ON_STANDARD = {"title": False, "front": True, "blank": False, "pictures": True, "openers": True}
TEXT_MODES = ("around", "through_top", "through_behind")   # (2.5.0) the text and a number inside the text area
ALIGNS = ("left", "center", "right", "justify")
VALIGNS = ("top", "middle", "bottom")
FITS = ("fit", "fill", "stretch")
LEADERS = ("dots", "line", "none")             # or "char:X" (a character of your own)
NUMBERS = ("right", "after", "none")
SHOWS = ("both", "text", "number")              # an entry box: its words and number, the words only, the number only
OVERFLOWS = ("continue", "shrink")              # a list longer than its box: more pages with the same design / smaller
FIELDS = ("title", "subtitle", "author", "credit")
PAGE_FIELDS = ("chapter", "part", "page")      # (2.5.0) odd / even page designs: the page's own words
CHAPTER_FIELDS = ("chapter_label", "chapter_title", "chapter_subtitle", "chapter_number")   # (2.5.0) chapter pages
TEXT_TOP_STANDARD = 0.36
SAME_BODY = ""                                  # an item's font: "" = the book's body font
HEADINGS = "(headings)"                         # ... or the book's heading font
BUILTIN_FONTS = ("Times-Roman", "Times-Bold", "Times-Italic", "Times-BoldItalic")   # (when nothing else can be used)
MIN_SIZE = 4.0
MAX_SIZE = 400.0
_TA = {"left": TA_LEFT, "center": TA_CENTER, "right": TA_RIGHT, "justify": TA_JUSTIFY}


def new_id():
    return uuid.uuid4().hex[:10]


def empty():
    return {"use": False, "bg": "", "items": []}


def new_item(kind, **kw):
    """An item with its standard look (anything in kw replaces it)."""
    base = {"id": new_id(), "kind": kind, "x": 0.15, "y": 0.4, "w": 0.7, "h": 0.12, "first_only": False}
    if kind == "text":
        base.update(text="", font=SAME_BODY, size=18.0, bold=False, italic=False, color="#000000", align="center",
                    valign="top", spacing=1.2)
    elif kind == "picture":
        base.update(data=None, name="", fit="fit", x=0.0, y=0.0, w=1.0, h=1.0)
    elif kind == "line":
        base.update(h=0.0, color="#000000", width=1.0)
    elif kind == "box":
        base.update(color="#000000", width=1.0, fill="")
    elif kind in ("list", "entry"):
        base.update(font=SAME_BODY, size=11.0, bold=False, italic=False, color="#000000", leading=1.25, spacing=4.0,
                    indent=0.3, leader="dots", numbers="right", num_font="", num_size=0.0, num_bold=False,
                    part_bold=True, overflow="continue", uid="", show="both")
        if kind == "list":
            base.update(x=0.12, y=0.22, w=0.76, h=0.66)
        else:
            base.update(h=0.05)
    elif kind == "number":
        base.update(font=SAME_BODY, size=10.0, bold=False, italic=False, color="#000000", align="center",
                    before="", after="", rule=0.0, pic_place="middle", text_mode="around", clear=6.0, min_w=1.5,
                    x=0.4, y=0.92, w=0.2, h=0.05)
    base.update(kw)
    return base


def get(book, key):
    """book.designs[key], made if missing (the book's designs survive older projects that had none)."""
    d = getattr(book, "designs", None)
    if not isinstance(d, dict):
        d = {}
        try:
            book.designs = d
        except AttributeError:
            pass
    if not isinstance(d.get(key), dict):
        d[key] = empty()
    des = d[key]
    des.setdefault("use", False)
    des.setdefault("bg", "")
    if not isinstance(des.get("items"), list):
        des["items"] = []
    return des


def in_use(book, key):
    """The design that prints instead of the automatic page, or None (not chosen, or nothing in it)."""
    d = getattr(book, "designs", None)
    des = d.get(key) if isinstance(d, dict) else None
    if not isinstance(des, dict) or not des.get("use"):
        return None
    return des


def used_any(book):
    d = getattr(book, "designs", None)
    return isinstance(d, dict) and any(isinstance(v, dict) and (v.get("use") or v.get("items")) for v in d.values())


def project_format(book):
    """(2.5.0) The project file format a book needs: 4 with a picture that uses 3.0's types or looks, 3 with odd / even
    page designs (or 2.5.0's later page designs
    and changes), 2 with only a title or contents design, 1 with none - so a BookForge too old to print the designs
    says the project is from a newer BookForge instead of opening it and printing automatic pages."""
    import bf_pictures
    kept = [ch.blocks for ch in getattr(book, "chapters", None) or []]
    kept += [v.get("blocks") if isinstance(v, dict) else v for v in (getattr(book, "matter", None) or {}).values()]
    if any(bf_pictures.new_kind(b) for bl in kept if isinstance(bl, list) for b in bl if hasattr(b, "img_place")):
        return 4                                     # (3.0, GitHub issue #12)
    d = getattr(book, "designs", None)
    if not isinstance(d, dict):
        d = {}
    for key in SIDES + ("chapter",):
        v = d.get(key)
        if isinstance(v, dict) and (v.get("use") or v.get("items")):
            return 3
    if isinstance(d.get("changes"), list) and d["changes"]:
        return 3
    if any(getattr(b, "page_before", False) for ch in getattr(book, "chapters", None) or [] for b in ch.blocks):
        return 3                                     # (a paragraph that starts a new page: 2.5.0's flow fixes)
    return 2 if used_any(book) else 1


def page_designs(book):
    """(2.5.0) (odd design, even design) when the book's odd and even pages are designed, else None (automatic).
    Never changes the book."""
    d = getattr(book, "designs", None)
    odd = d.get("page_odd") if isinstance(d, dict) else None
    if not isinstance(odd, dict) or not odd.get("use"):
        return None
    even = d.get("page_even")
    if not isinstance(even, dict):
        even = empty()
    for des in (odd, even):
        if not isinstance(des.get("items"), list):
            des["items"] = []
    return odd, even


def chapter_design(book):
    """(2.5.0) The chapter title page design when chapters start on designed pages, else None. Never changes the
    book."""
    d = getattr(book, "designs", None)
    des = d.get("chapter") if isinstance(d, dict) else None
    if not isinstance(des, dict) or not des.get("use"):
        return None
    if not isinstance(des.get("items"), list):
        des["items"] = []
    return des


def text_top(design, ph, mt, mb, lead):
    """(2.5.0) Where a chapter page's text starts, in points from the top of the page: the design's "Text starts
    here" line, never above the top margin and leaving at least two lines above the bottom margin."""
    top = num(design.get("text_top"), 0.0, 1.0, TEXT_TOP_STANDARD) * ph
    return max(mt, min(top, ph - mb - 2 * lead))


def layer_of(item):
    """(2.5.0) "behind" (printed under the page's text) or "front" (over it, the standard). A number whose text
    goes through it "behind" is always behind."""
    if item.get("kind") == "number" and item.get("text_mode") == "through_behind":
        return "behind"
    return "behind" if item.get("layer") == "behind" else "front"


def shows_on(item):
    """(2.5.0) The item's "Shows on" ticks, each read with its standard."""
    on = item.get("on") if isinstance(item.get("on"), dict) else {}
    return {k: bool(on.get(k, SHOW_ON_STANDARD[k])) for k in SHOW_ON}


def shows_here(item, kinds):
    """(2.5.0) Does the item print on a page of these kinds (a set from SHOW_ON; empty = an ordinary text page)?"""
    on = shows_on(item)
    return all(on.get(k, True) for k in kinds)


def has_behind(design):
    """(2.5.0) Does the design print anything under the page's text (a background colour or a behind item)?"""
    return bool(design) and (color(design.get("bg")) is not None or
                             any(layer_of(i) == "behind" for i in design.get("items") or []))


def mirrored(design, twins=True):
    """(2.5.0) A copy of a design flipped left to right across the page (each box at x -> 1 - x - w, a line's ends
    swapped, left and right alignment swapped), for a left-hand page. Its items get new ids; twins=True keeps the
    id each was made from ("twin")."""
    out = clone(design)
    for item in out.get("items") or []:
        mirror_item(item)
        if twins:
            item["twin"] = item.get("id")
        item["id"] = new_id()
    return out


def mirror_item(item):
    """(2.5.0) Flip one item left to right across the page, in place (see mirrored)."""
    x = num(item.get("x"), -1.0, 2.0, 0.0)
    w = num(item.get("w"), -2.0, 3.0, 0.0)
    if item.get("kind") == "line":
        item["x"], item["w"] = 1.0 - x, -w
    else:
        item["x"] = 1.0 - x - w
    a = item.get("align")
    if a in ("left", "right"):
        item["align"] = "right" if a == "left" else "left"
    return item


def chapter_side(design, even):
    """(2.5.0) The chapter title page design as a chapter starting on an odd or an even page gets it: on an even page
    mirrored (unless "mirror_even" is off). The mirrored items keep their ids, so a single page's change to one of
    them finds it on either side."""
    if not even or not design.get("mirror_even", True):
        return design
    out = mirrored(design, twins=False)
    for a, b in zip(design.get("items") or [], out.get("items") or []):
        b["id"] = a.get("id")
    return out


# ---------------------------------------------------------------- (2.5.0) Single pages: one page's own changes
CHANGE_FIXED = ("id", "kind", "hidden")          # never changed by a page's change


def changes_of(book):
    """The book's single-page and chapter-wide changes (a list; never changes the book)."""
    d = getattr(book, "designs", None)
    ch = d.get("changes") if isinstance(d, dict) else None
    return [c for c in ch if isinstance(c, dict) and c.get("id")] if isinstance(ch, list) else []


def with_changes(design, changes):
    """The design one page prints: the design with its changes on top, in order (a chapter-wide change before the
    page's own). A change keeps only what it changed: an item's new values, an item hidden, items added for this page,
    the order when restacked, its own background, or nothing at all on the page."""
    if not changes:
        return design
    out = clone(design)
    for ch in changes:
        if ch.get("nothing"):
            out["items"], out["bg"] = [], ""
            continue
        ov = ch.get("items") if isinstance(ch.get("items"), dict) else {}
        items = []
        for it in out.get("items") or []:
            o = ov.get(it.get("id"))
            if o is None:
                items.append(it)
            elif not o.get("hidden"):
                items.append(dict(it, **{k: clone(v) for k, v in o.items() if k not in CHANGE_FIXED}))
        items += [clone(a) for a in ch.get("added") or [] if isinstance(a, dict)]
        order = ch.get("order")
        if isinstance(order, list) and order:
            rank = {i: n for n, i in enumerate(order)}
            items.sort(key=lambda it: rank.get(it.get("id"), len(rank)))
        out["items"] = items
        if ch.get("bg") is not None:
            out["bg"] = ch.get("bg") or ""
    return out


def change_of(base, work):
    """What makes the design base look like work (both of one page), as a change's parts: {"items", "added",
    "order", "bg"} (see with_changes)."""
    bi = {it.get("id"): it for it in base.get("items") or []}
    items, added, kept = {}, [], []
    for it in work.get("items") or []:
        b = bi.get(it.get("id"))
        if b is None:
            added.append(clone(it))
            continue
        kept.append(it.get("id"))
        d = {k: clone(v) for k, v in it.items() if k not in CHANGE_FIXED and b.get(k) != v}
        if d:
            items[it.get("id")] = d
    for i in bi:
        if i not in kept:
            items[i] = {"hidden": True}
    out = {"items": items, "added": added, "bg": None}
    natural = [i for i in bi if i in kept] + [a.get("id") for a in added]
    order = [it.get("id") for it in work.get("items") or []]
    if order != natural:
        out["order"] = order
    if (work.get("bg") or "") != (base.get("bg") or ""):
        out["bg"] = work.get("bg") or ""
    return out


def change_empty(ch):
    """A change that changes nothing (kept out of the book)."""
    return not (ch.get("items") or ch.get("added") or ch.get("order") or ch.get("bg") is not None
                or ch.get("nothing") or ch.get("lines") or ch.get("spread_lines"))


def carry_change(change, from_base, to_base, mirror):
    """(Apply mirrored / Apply as it is) A page's change made on a page with design from_base, for a page with design
    to_base (the other side): the page as it was changed, flipped left to right when mirror, its items matched to
    to_base's by id or by the id the even page's copy was made from ("twin"). Returns the change's new parts."""
    work = with_changes(from_base, [change])
    src_ids = {it.get("id") for it in from_base.get("items") or []}
    to_items = to_base.get("items") or []

    def counterpart(i):
        for t in to_items:
            if t.get("id") == i or (i and t.get("twin") == i):
                return t
        f = next((it for it in from_base.get("items") or [] if it.get("id") == i), None)
        tw = (f or {}).get("twin")
        t = next((t for t in to_items if tw and t.get("id") == tw), None)
        if t is None and f is not None:        # (the only item of its kind on both pages: the number, say)
            same = [t for t in to_items if t.get("kind") == f.get("kind")]
            if len(same) == 1 and sum(1 for it in from_base.get("items") or [] if it.get("kind") == f.get("kind")) == 1:
                t = same[0]
        return t

    moved, matched = [], set()
    for it in work.get("items") or []:
        it = clone(it)
        if mirror:
            mirror_item(it)
        t = counterpart(it.get("id")) if it.get("id") in src_ids else None
        if t is not None:
            it["id"] = t.get("id")
            for k in ("twin",):
                if k in t:
                    it[k] = t[k]
                else:
                    it.pop(k, None)
            matched.add(t.get("id"))
        elif it.get("id") in src_ids:
            it["id"] = new_id()
        moved.append(it)
    hidden = {counterpart(i).get("id") for i in src_ids if counterpart(i) is not None} - matched
    for t in to_items:                     # (to_base's items the other page doesn't have: as they are)
        if t.get("id") not in matched and t.get("id") not in hidden:
            moved.append(clone(t))
    return change_of(to_base, dict(work, items=moved))


def norm_text(text):
    """Letters and digits only, in lower case: words compared this way don't change with spacing, hyphens put in at
    a line's end or punctuation."""
    return "".join(ch for ch in text.lower() if ch.isalnum())


def anchor_words(text):
    """(the words shown, the key) of a page that starts with text: the first word is left out (it may be the end of
    a word hyphenated on the page before), then 8 words are shown and 40 letters kept. Writing without spaces gives
    letters instead of words."""
    t = " ".join((text or "").replace("\u00ad", "").split())
    i = t.find(" ")
    rest = t[i + 1:] if 0 <= i <= 30 else t[1:]
    key = norm_text(rest[:400])[:40]
    words = " ".join(rest.split()[:8])
    if len(words) > 80:
        words = words[:79] + "\u2026"
    return words, key


def anchor_sig(a):
    """What a page's anchor is compared by: ("c", chapter) for a chapter's first page, ("w", key, nth) for the nth
    page of the book starting with these words, ("a", <its page with words>, n) for the nth page after one. (Not the
    chapter a page with words is in: reading the source again gives the chapters new ids.)"""
    if not isinstance(a, dict):
        return None
    k = a.get("kind")
    if k == "chapter":
        return ("c", a.get("uid"))
    if k == "words":
        return ("w", a.get("key"), int(a.get("nth") or 0))
    if k == "after":
        return ("a", anchor_sig(a.get("base")), int(a.get("offset") or 0))
    return None


# ---------------------------------------------------------------- reading an item safely
def num(v, lo, hi, default):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return default
    if x != x:
        return default
    return max(lo, min(hi, x))


def color(v, default=None):
    v = (v or "").strip() if isinstance(v, str) else ""
    m = re.fullmatch(r"#?([0-9A-Fa-f]{6})", v)
    return colors.HexColor("#" + m.group(1)) if m else default


def box(item, pw, ph):
    """(left, bottom, width, height) of an item's box in points (PDF coordinates: y from the bottom)."""
    x = num(item.get("x"), -1.0, 2.0, 0.0) * pw
    y = num(item.get("y"), -1.0, 2.0, 0.0) * ph
    w = num(item.get("w"), -2.0, 3.0, 0.0) * pw
    h = num(item.get("h"), -2.0, 3.0, 0.0) * ph
    return x, ph - y - h, w, h


def fill_fields(text, fields):
    """{title}, {subtitle}, {author}, {credit} -> the book's words; (2.5.0) on odd / even pages also {chapter}, {part}
    and {page} (the fields the page has: anything else in braces stays as typed)."""
    return re.sub(r"\{(title|subtitle|author|credit|chapter|part|page|chapter_label|chapter_title|chapter_subtitle"
                  r"|chapter_number)\}",
                  lambda m: (fields.get(m.group(1)) or "") if m.group(1) in fields else m.group(0), text or "")


def fields_of(book):
    return {f: (getattr(book, f, "") or "") for f in FIELDS}


# ---------------------------------------------------------------- fonts
class Fonts:
    """The PDF font names for the families an item asks for ("" = the book's body font, "(headings)" = its heading
    font), each resolved once (bf_fonts.resolve registers them)."""

    def __init__(self, s, body, head, log=lambda m: None):
        self.s, self.body, self.head, self.log = s, body, head, log
        self.cache = {}
        self.numbers = {}
        self.cov_for = None                     # (the book's own, when it is typeset: bf_pdf)

    def letters(self, markup, font, size):
        """The words with the letters that font hasn't got in one that has them, as in the book. (A contents list, the page shown in
        the designer and the title page's picture in the e-book had black boxes for them: Russian, Polish, Greek, Chinese...)"""
        if markup.isascii():
            return markup
        try:
            if self.cov_for is None:
                from bf_pdf import Coverage, fallback_setup
                names, covs = fallback_setup(None, self.s, self.body[0], lambda m: None)[0], {}

                def cov_for(f):
                    if f not in covs:
                        covs[f] = Coverage(f, names)
                    return covs[f]
                self.cov_for = cov_for
            return self.cov_for(font).apply(markup, size)
        except Exception:
            return markup

    def family(self, name):
        if not name:
            return self.body
        if name == HEADINGS:
            return self.head
        if name not in self.cache:
            import bf_fonts
            try:
                self.cache[name] = bf_fonts.resolve(name, self.s, self.log)
            except Exception:
                self.log(f"Page design: the font {name} couldn't be used; the book's font is used instead.")
                self.cache[name] = self.body
        return self.cache[name]

    def pick(self, name, bold=False, italic=False):
        fam = self.family(name)
        return fam[(1 if bold else 0) + (2 if italic else 0)]

    def digits(self, name, bold=False, italic=False):
        """(3.1.0) pick, for a number: a font that has digits (one for another script may have none)."""
        font = self.pick(name, bold, italic)
        if font not in self.numbers:
            from bf_pdf import Coverage
            self.numbers[font] = Coverage(font).whole("0123456789")
        return self.numbers[font]


# ---------------------------------------------------------------- text items
def _markup(text):
    lines = (text or "").replace("\r\n", "\n").split("\n")
    return "<br/>".join(html.escape(x, quote=False) for x in lines) or " "


def text_para(item, fonts, fields, cov_for=None, k=1.0):
    size = num(item.get("size"), MIN_SIZE, MAX_SIZE, 18.0) * k
    fname = fonts.pick(item.get("font", ""), bool(item.get("bold")), bool(item.get("italic")))
    st = ParagraphStyle("design", fontName=fname, fontSize=size,
                        leading=size * num(item.get("spacing"), 0.5, 5.0, 1.2),
                        alignment=_TA.get(item.get("align"), TA_CENTER),
                        textColor=color(item.get("color"), colors.black))
    markup = _markup(fill_fields(item.get("text", ""), fields))
    if cov_for is not None:                    # (letters the font hasn't got: from the fallback fonts, as in the book)
        try:
            markup = cov_for(fname).apply(markup, size)
        except Exception:
            pass
    else:
        markup = fonts.letters(markup, fname, size)
    return Paragraph(markup, st)


def text_height(item, pw, ph, fonts, fields, cov_for=None):
    """(height the words need at their own size, height of the box) in points - the designer makes the box taller
    to fit them, and says when they are printed smaller (a box made smaller than its words)."""
    x, y, w, h = box(item, pw, ph)
    p = text_para(item, fonts, fields, cov_for)
    return p.wrap(max(1.0, abs(w)), 10 ** 6)[1], abs(h)


def fitted_text(item, w, h, fonts, fields, cov_for=None):
    """(2.2.0) The words of a text box and their height, made smaller (never under MIN_SIZE) when they would be
    taller than the box, so nothing runs past its edge: (paragraph, height, scale)."""
    p = text_para(item, fonts, fields, cov_for)
    need = p.wrap(max(1.0, w), 10 ** 6)[1]
    if need <= h + 0.5:
        return p, need, 1.0
    size = num(item.get("size"), MIN_SIZE, MAX_SIZE, 18.0)
    k = 1.0
    while size * k > MIN_SIZE:
        k = max(MIN_SIZE / size, k * 0.95)
        p = text_para(item, fonts, fields, cov_for, k)
        need = p.wrap(max(1.0, w), 10 ** 6)[1]
        if need <= h + 0.5:
            break
    return p, need, k


def _draw_text(c, item, pw, ph, ctx):
    x, y, w, h = box(item, pw, ph)
    x, w = min(x, x + w), abs(w)
    y, h = min(y, y + h), abs(h)
    p, ph_, _k = fitted_text(item, w, h, ctx["fonts"], ctx["fields"], ctx.get("cov_for"))
    if _k < 0.999 and ctx.get("on_shrink") is not None:     # (2.5.0: a chapter title made smaller to fit its box)
        ctx["on_shrink"](item)
    va = item.get("valign", "top")
    yy = y + h - ph_ if va == "top" else (y + (h - ph_) / 2 if va == "middle" else y)
    p.drawOn(c, x, yy)


# ---------------------------------------------------------------- pictures, lines and boxes
def _draw_picture(c, item, pw, ph, ctx):
    data = item.get("data")
    if not data:
        return
    from reportlab.lib.utils import ImageReader
    from bf_pictures import fit_box, print_still
    try:
        img = ImageReader(io.BytesIO(print_still(bytes(data))))
        iw, ih = img.getSize()
    except Exception:
        log = ctx["log"]
        log(f"Page design: the picture {item.get('name') or ''} can't be read, so it isn't printed.")
        return
    x, y, w, h = box(item, pw, ph)
    x, w = min(x, x + w), abs(w)
    y, h = min(y, y + h), abs(h)
    if w < 1 or h < 1:
        return
    fit = item.get("fit", "fit")
    c.saveState()
    if fit == "stretch":
        bx, by, bw, bh = x, y, w, h
    else:
        bx, by, bw, bh = fit_box(iw, ih, x, y, w, h, fill=fit == "fill")
        if fit == "fill":
            path = c.beginPath()
            path.rect(x, y, w, h)
            c.clipPath(path, stroke=0, fill=0)
    c.drawImage(img, bx, by, bw, bh, mask="auto")
    c.restoreState()


def _draw_line(c, item, pw, ph, ctx):
    x, y, w, h = box(item, pw, ph)
    width = num(item.get("width"), 0.0, 72.0, 1.0)
    col = color(item.get("color"))
    if col is None or width <= 0:
        return
    c.saveState()
    c.setStrokeColor(col)
    c.setLineWidth(width)
    if item.get("diamond") and abs(h) < 0.01:     # (2.5.0) a flat line with a diamond in its middle (the ornament)
        g = 4
        x0, x1 = min(x, x + w), max(x, x + w)
        cx = (x0 + x1) / 2
        c.line(x0, y, cx - g * 2, y)
        c.line(cx + g * 2, y, x1, y)
        p = c.beginPath()
        p.moveTo(cx, y + g)
        p.lineTo(cx + g, y)
        p.lineTo(cx, y - g)
        p.lineTo(cx - g, y)
        p.close()
        c.setFillColor(col)
        c.drawPath(p, fill=1, stroke=0)
    else:
        c.line(x, y + h, x + w, y)                 # (top left -> bottom right, in PDF coordinates)
    c.restoreState()


def _draw_box(c, item, pw, ph, ctx):
    x, y, w, h = box(item, pw, ph)
    fill, stroke = color(item.get("fill")), color(item.get("color"))
    width = num(item.get("width"), 0.0, 72.0, 1.0)
    if fill is None and (stroke is None or width <= 0):
        return
    c.saveState()
    if fill is not None:
        c.setFillColor(fill)
    if stroke is not None and width > 0:
        c.setStrokeColor(stroke)
        c.setLineWidth(width)
    c.rect(x, y, w, h, stroke=1 if stroke is not None and width > 0 else 0, fill=1 if fill is not None else 0)
    c.restoreState()


# ---------------------------------------------------------------- the page number (2.5.0, page designs)
def number_look(item, fonts):
    """(font name, size) of a number item."""
    return (fonts.digits(item.get("font", ""), bool(item.get("bold")), bool(item.get("italic"))),
            num(item.get("size"), MIN_SIZE, MAX_SIZE, 10.0))


def number_item(design):
    """(2.5.0) A design's page number item, or None."""
    return next((it for it in (design or {}).get("items") or [] if it.get("kind") == "number"), None)


def number_rect(item, ctx, pw, ph):
    """(2.5.0) The number as _draw_number draws it on this page (ctx["number"], ctx["folio"], ctx["fonts"]): its
    middle and size (cx, cy, w, h) in points - the box the text flows around - or None when it draws nothing. Words
    before / after it count (as the automatic number's dashes do)."""
    got = ctx.get("number")
    if not got or not got[0]:
        return None
    label, value = got[0], got[1] if len(got) > 1 else None
    x, y, w, h = box(item, pw, ph)
    x, w = min(x, x + w), abs(w)
    y, h = min(y, y + h), abs(h)
    font, size = number_look(item, ctx["fonts"])
    align = item.get("align") if item.get("align") in ("left", "right") else "center"
    ax = x if align == "left" else (x + w if align == "right" else x + w / 2)
    cy = y + h / 2
    before, after = str(item.get("before") or ""), str(item.get("after") or "")
    folio = ctx.get("folio")
    parts = folio.parts(value[0]) if folio is not None and folio.pictures and value and not value[1] else None
    if parts:
        import bf_folio
        wb, wa = stringWidth(before, font, size), stringWidth(after, font, size)
        hgt = folio.fit(parts, folio.auto_height(size), max_w=max(1.0, w - wb - wa), max_h=max(1.0, h))
        yb = cy - size * 0.35 if item.get("pic_place") == "baseline" and folio.mode == bf_folio.DIGIT_IMAGES \
            else cy - hgt / 2
        yb = min(max(yb, y), y + h - hgt)
        sz = folio.sizes(parts, hgt)
        gap = folio.gap if folio.mode == bf_folio.DIGIT_IMAGES else 0
        total = wb + sum(a for a, _b in sz) + gap * (len(sz) - 1) + wa
        mid_y, tall = yb + hgt / 2, max(hgt, size if (before or after) else 0)
    else:
        total = stringWidth(before + label + after, font, size)
        mid_y, tall = cy, size
    left = ax if align == "left" else (ax - total if align == "right" else ax - total / 2)
    return left + total / 2, mid_y, total, tall


def _draw_number(c, item, pw, ph, ctx):
    """The page's number (ctx["number"] = (label, value) - nothing when the page has none), its words before and
    after it, in the item's look, its middle at the middle of the item's box. Pictures (Numerals: digit / whole-number
    pictures, ctx["folio"]) are fitted to the box, whole-number pictures centred there, digit pictures standing on
    the text's line when pic_place is "baseline" (as the automatic top / bottom numbers do) or centred; words before /
    after them sit level with their middle. rule > 0: a line that long, 2 pt above the number, centred on its point
    of alignment (Rule above)."""
    got = ctx.get("number")
    if not got or not got[0]:
        return
    label, value = got[0], got[1] if len(got) > 1 else None
    x, y, w, h = box(item, pw, ph)
    x, w = min(x, x + w), abs(w)
    y, h = min(y, y + h), abs(h)
    font, size = number_look(item, ctx["fonts"])
    align = item.get("align") if item.get("align") in ("left", "right") else "center"
    ax = x if align == "left" else (x + w if align == "right" else x + w / 2)
    cy = y + h / 2
    base = cy - size * 0.35
    before, after = str(item.get("before") or ""), str(item.get("after") or "")
    col = color(item.get("color"), colors.black)
    folio = ctx.get("folio")
    parts = folio.parts(value[0]) if folio is not None and folio.pictures and value and not value[1] else None
    c.saveState()
    c.setFillColor(col)
    if parts:
        import bf_folio
        wb, wa = stringWidth(before, font, size), stringWidth(after, font, size)
        hgt = folio.fit(parts, folio.auto_height(size), max_w=max(1.0, w - wb - wa), max_h=max(1.0, h))
        yb = base if item.get("pic_place") == "baseline" and folio.mode == bf_folio.DIGIT_IMAGES else cy - hgt / 2
        yb = min(max(yb, y), y + h - hgt)
        sz = folio.sizes(parts, hgt)
        gap = folio.gap if folio.mode == bf_folio.DIGIT_IMAGES else 0
        wp = sum(a for a, _b in sz) + gap * (len(sz) - 1)
        total = wb + wp + wa
        left = ax if align == "left" else (ax - total if align == "right" else ax - total / 2)
        wy = yb + hgt / 2 - size * 0.35
        c.setFont(font, size)
        if before:
            c.drawString(left, wy, before)
        px = left + wb
        for (reader, _pw, _ph), (a, b) in zip(parts, sz):
            c.drawImage(reader, px, yb, a, b, mask="auto")
            px += a + gap
        if after:
            c.drawString(left + wb + wp, wy, after)
        top = yb + hgt
    else:
        txt = before + label + after
        c.setFont(font, size)
        if align == "center":
            c.drawCentredString(ax, base, txt)
        elif align == "right":
            c.drawRightString(ax, base, txt)
        else:
            c.drawString(ax, base, txt)
        top = base + size
    rule = num(item.get("rule"), 0.0, 2000.0, 0.0)
    if rule > 0:
        c.setStrokeColor(col)
        c.setLineWidth(0.5)
        c.line(ax - rule / 2, top + 2, ax + rule / 2, top + 2)
    c.restoreState()


# ---------------------------------------------------------------- the contents list
def entries_for(book, s):
    """The contents entries a designed contents page shows: the automatic entries with Edit contents' changes
    ({"uid", "level", "text", "page" (typed), ...}), as the automatic contents page prints them."""
    from bf_pdf import apply_contents_edits, contents_entries
    try:
        return apply_contents_edits(contents_entries(book, s), getattr(book, "toc", []) or [])
    except Exception:
        return []


def _num_text(e, labels):
    if e.get("page"):
        return str(e["page"])
    if e.get("uid") and labels.get(e["uid"]):
        return str(labels[e["uid"]])
    return ""


class _Row:
    __slots__ = ("e", "para", "h", "indent", "size", "leading", "lines", "above", "nonum", "color", "room", "rtl")


ENTRY_OWN = ("size", "bold", "italic", "color", "space", "indent", "nonum")


def own_look(item, uid):
    """A list's entry's own look (set in the designer: "One entry's own look"), {} when it has none."""
    over = item.get("over") if isinstance(item.get("over"), dict) else {}
    o = over.get(uid) if uid else None
    return o if isinstance(o, dict) else {}


def _list_rows(item, entries, w, fonts, k=1.0):
    """Each entry as a paragraph wrapped in the room it has (the number column is always kept free, wide enough for
    a five-digit number, so the rows - and the pages - don't change when the numbers do)."""
    has_parts = any(e.get("level") == 0 for e in entries) and any(e.get("level", 0) > 0 for e in entries)
    size = num(item.get("size"), MIN_SIZE, MAX_SIZE, 11.0) * k
    nfont, nsize = _num_font(item, fonts, k)
    numbers = item.get("numbers", "right")
    numw = 0.0 if numbers == "none" else max([stringWidth("00000", nfont, nsize)] +
                                             [stringWidth(str(e.get("page") or ""), nfont, nsize) for e in entries])
    rows = []
    for e in entries:
        lvl = int(e.get("level") or 0)
        depth = max(0, lvl - 1) if has_parts else lvl
        o = own_look(item, e.get("uid"))
        bold = bool(item.get("bold")) or (has_parts and lvl == 0 and item.get("part_bold", True))
        bold = bool(o["bold"]) if "bold" in o else bold
        italic = bool(o["italic"]) if "italic" in o else bool(item.get("italic"))
        esize = num(o.get("size"), 0.0, MAX_SIZE, 0.0) * k or size
        eleading = esize * num(item.get("leading"), 0.5, 5.0, 1.25)
        fname = fonts.pick(item.get("font", ""), bold, italic)
        col = color(o.get("color")) or color(item.get("color"), colors.black)
        st = ParagraphStyle("designlist", fontName=fname, fontSize=esize, leading=eleading, alignment=TA_LEFT,
                            textColor=col)
        indent = num(item.get("indent"), 0.0, 4.0, 0.3) * inch * depth + num(o.get("indent"), -4.0, 4.0, 0.0) * inch
        indent = max(0.0, indent)
        room = max(20.0, w - indent - (numw + size * 0.8 if numbers != "none" else 0))
        r = _Row()
        r.e, r.indent, r.size, r.leading = e, indent, esize, eleading
        r.above, r.nonum, r.color = num(o.get("space"), 0.0, 144.0, 0.0) * k, bool(o.get("nonum")), col
        r.para = Paragraph(fonts.letters(html.escape(e.get("text") or "", quote=False) or " ", fname, esize), st)
        r.h = r.para.wrap(room, 10 ** 6)[1]
        r.room = room
        r.rtl = getattr(r.para.style, "_bf_dir", "") == "R"            # (Arabic, Hebrew: the row is mirrored, as on the automatic page)
        try:
            r.lines = r.para.getActualLineWidths0()
        except Exception:
            r.lines = [room]
        rows.append(r)
    return rows


def _num_font(item, fonts, k=1.0):
    size = num(item.get("size"), MIN_SIZE, MAX_SIZE, 11.0) * k
    nsize = num(item.get("num_size"), 0.0, MAX_SIZE, 0.0) * k or size
    return fonts.digits(item.get("num_font") or item.get("font", ""), bool(item.get("num_bold")), False), nsize


def list_pages(item, entries, pw, ph, fonts):
    """How a list item's entries go on pages: (scale of the type, [[row, ...] per page]). "continue": as many pages
    as the box needs at the chosen size; "shrink": one page, the type made smaller (never under 4 pt) until all fit -
    if they don't fit even then, they continue on more pages at that size (an entry is never left out)."""
    _x, _y, w, h = box(item, pw, ph)
    w, h = abs(w), abs(h)
    gap = num(item.get("spacing"), 0.0, 144.0, 4.0)
    if not entries or w < 10 or h < 10:
        return 1.0, [[]]

    def pages_at(k):
        rows = _list_rows(item, entries, w, fonts, k)
        pages, cur, used = [], [], 0.0
        for r in rows:
            need = r.h + ((gap * k + r.above) if cur else 0)
            if cur and used + need > h + 0.01:
                pages.append(cur)
                cur, used = [], 0.0
                need = r.h
            cur.append(r)
            used += need
        pages.append(cur)
        return pages

    if item.get("overflow") == "shrink":
        size = num(item.get("size"), MIN_SIZE, MAX_SIZE, 11.0)
        k = 1.0
        while True:
            pages = pages_at(k)
            if len(pages) <= 1 or size * k <= MIN_SIZE:
                return k, pages            # (still too many at the smallest size: they continue - none is lost)
            k = max(MIN_SIZE / size, k * 0.95)
    return 1.0, pages_at(1.0)


def _draw_rows(c, item, rows, x, top, w, fonts, labels, k, links=True):
    gap = num(item.get("spacing"), 0.0, 144.0, 4.0) * k
    numbers = item.get("numbers", "right")
    show = item.get("show", "both") if item.get("kind") == "entry" else "both"
    nfont, nsize = _num_font(item, fonts, k)
    col = color(item.get("color"), colors.black)
    leader = item.get("leader", "dots")
    y = top
    for i, r in enumerate(rows):
        if i:
            y -= gap + r.above
        bottom = y - r.h
        base = bottom + r.leading - r.size                  # the last line's baseline
        if show != "number":
            r.para.drawOn(c, x + w - r.indent - r.room if r.rtl else x + r.indent, bottom)
        label = "" if r.nonum else _num_text(r.e, labels)
        if numbers != "none" and show != "text" and label:
            lw = stringWidth(label, nfont, nsize)
            end_text = x + r.indent + (r.lines[-1] if r.lines else 0)
            rtl = r.rtl and show == "both"
            if rtl:
                end_text = x + w - r.indent - (r.lines[-1] if r.lines else 0)           # (where the words end, on the left)
                nx = x if numbers == "right" else end_text - r.size * 0.5 - lw
            elif show == "number":
                nx = x + w - lw if numbers == "right" else x
            elif numbers == "right":
                nx = x + w - lw
            else:
                nx = end_text + r.size * 0.5
            c.saveState()
            c.setFillColor(r.color or col)
            c.setFont(nfont, nsize)
            c.drawString(nx, base, label)
            if numbers == "right" and show == "both" and leader != "none":
                a, b = (nx + lw + r.size * 0.4, end_text - r.size * 0.4) if rtl else (end_text + r.size * 0.4, nx - r.size * 0.4)
                if b - a > r.size:
                    if leader == "line":
                        c.setStrokeColor(r.color or col)
                        c.setLineWidth(max(0.3, r.size / 24))
                        c.line(a, base + r.size * 0.05, b, base + r.size * 0.05)
                    else:
                        ch = "." if leader == "dots" else (leader[5:6] if leader.startswith("char:") else ".")
                        efont = fonts.pick(item.get("font", ""), False, False)
                        step = max(stringWidth(ch, efont, r.size) * 2.2, r.size * 0.45)
                        c.setFont(efont, r.size)
                        xx = (int(a / step) + 1) * step              # (on a grid: the dots line up row to row)
                        while xx + stringWidth(ch, efont, r.size) <= b:
                            c.drawString(xx, base, ch)
                            xx += step
            c.restoreState()
        key = labels.get(("key", r.e.get("uid"))) if links else None
        if key:
            c.linkRect("", key, (x, bottom, x + w, y))
        y = bottom
    return y


# ---------------------------------------------------------------- drawing a page
def draw(c, design, pw, ph, ctx, page_i=0, layer=None, kinds=None):
    """Draw a design on a canvas page of pw x ph points. ctx: {"fonts": Fonts, "fields", "log", "cov" (optional),
    "labels": {uid: page label, ("key", uid): link key} (contents), "entries": [...] (contents),
    "layout": {item id: (scale, pages)} (contents lists), "number": (label, value) and "folio" (2.5.0: the page's
    number, page designs)}. page_i: which page of a contents list (0 = the first). (2.5.0) layer: "front" / "behind"
    = only that layer's items (the background colour is behind), None = everything; kinds: the page's kinds
    (SHOW_ON) = only the items that show on it, None = every item."""
    c.saveState()
    bg = color(design.get("bg"))
    if bg is not None and layer != "front":
        c.setFillColor(bg)
        c.rect(0, 0, pw, ph, stroke=0, fill=1)
    for item in design.get("items") or []:
        if page_i and item.get("first_only"):
            continue
        if layer is not None and layer_of(item) != layer:
            continue
        if kinds is not None and not shows_here(item, kinds):
            continue
        kind = item.get("kind")
        try:
            if kind == "number":
                _draw_number(c, item, pw, ph, ctx)
            elif kind == "text":
                _draw_text(c, item, pw, ph, ctx)
            elif kind == "picture":
                _draw_picture(c, item, pw, ph, ctx)
            elif kind == "line":
                _draw_line(c, item, pw, ph, ctx)
            elif kind == "box":
                _draw_box(c, item, pw, ph, ctx)
            elif kind in ("list", "entry"):
                _draw_list(c, item, pw, ph, ctx, page_i)
        except Exception as e:                       # (one item that can't be drawn never stops the book)
            log = ctx["log"]
            log(f"Page design: a {kind} item couldn't be drawn ({type(e).__name__}).")
    c.restoreState()


def _draw_list(c, item, pw, ph, ctx, page_i):
    entries = ctx.get("entries") or []
    x, y, w, h = box(item, pw, ph)
    x, w = min(x, x + w), abs(w)
    top = max(y, y + h)
    if item.get("kind") == "entry":
        e = next((e for e in entries if e.get("uid") and e.get("uid") == item.get("uid")), None)
        if e is None or page_i:
            return
        rows = _list_rows(item, [e], w, ctx["fonts"])
        _draw_rows(c, item, rows, x, top, w, ctx["fonts"], ctx.get("labels") or {}, 1.0)
        return
    lay = (ctx.get("layout") or {}).get(item.get("id"))
    if lay is None:
        lay = list_pages(item, entries, pw, ph, ctx["fonts"])
    k, pages = lay
    if page_i < len(pages):
        _draw_rows(c, item, pages[page_i], x, top, w, ctx["fonts"], ctx.get("labels") or {}, k)


def page_count(design, entries, pw, ph, fonts):
    """How many pages a design takes: 1, or more for a contents list that continues on further pages."""
    n = 1
    for item in design.get("items") or []:
        if item.get("kind") == "list":
            n = max(n, len(list_pages(item, entries, pw, ph, fonts)[1]))
    return n


def layouts(design, entries, pw, ph, fonts):
    return {it.get("id"): list_pages(it, entries, pw, ph, fonts) for it in design.get("items") or []
            if it.get("kind") == "list"}


# ---------------------------------------------------------------- in the book PDF
class DesignIndex(IndexingFlowable):
    """Takes nothing on the page. Keeps each chapter's page label (and link) as the chapters are typeset, so the
    designed contents pages - typeset before them - print the numbers of the pass before; the PDF is typeset again
    until they no longer change (as with the automatic contents)."""

    def __init__(self):
        IndexingFlowable.__init__(self)
        self._now, self.last = {}, {}

    def notify(self, kind, stuff):
        if kind == "TOCEntry" and len(stuff) >= 5:
            _level, _text, label, key, uid = stuff[:5]
            if uid:
                self._now[uid] = str(label)
                if key:
                    self._now[("key", uid)] = key

    def beforeBuild(self):
        self.last, self._now = self._now, {}

    def isSatisfied(self):
        return self._now == self.last

    def wrap(self, aw, ah):
        return 0, 0

    def drawOn(self, canvas, x, y, _sW=0):
        pass


class DesignedPage(Flowable):
    """A designed page: it takes the whole page, nothing else is printed on it (no page number or running head - a
    full page, like a picture edge to edge), and whatever follows starts on the next page."""

    def __init__(self, design, ctx, page_i=0, index=None):
        Flowable.__init__(self)
        self.design, self.ctx, self.page_i, self.index = design, ctx, page_i, index

    def wrap(self, aw, ah):
        return aw, max(0, ah - 0.5)

    def split(self, aw, ah):
        return []

    def drawOn(self, canvas, x, y, _sW=0):
        doc = canvas._doctemplate
        p = canvas.getPageNumber()
        doc.bf.setdefault("fullpage", {})[p] = True
        pw, ph = doc.pagesize
        ctx = dict(self.ctx)
        if self.index is not None:
            ctx["labels"] = self.index.last
        draw(canvas, self.design, pw, ph, ctx, self.page_i)


# ---------------------------------------------------------------- the designer's picture of the page
def sample_frames(design, ctx, pw, ph):
    """(2.5.0) The designer's text frames around the design's number when "the text flows around it" and it is
    inside the text area (the same zone as the book: bf_folio.wrap_zone, the item's clearance and narrowest text):
    [(x, y, w, h), ...] above, beside and below it - or None (one frame: the text area)."""
    sample = ctx.get("sample")
    it = number_item(design)
    if sample is None or it is None or it.get("text_mode", "around") != "around":
        return None
    r = number_rect(it, ctx, pw, ph)
    if r is None:
        return None
    import bf_folio
    x, y, w, h = sample["area"]
    z = bf_folio.wrap_zone(r[0], r[1], r[2], r[3], (x, y, x + w, y + h), num(it.get("clear"), 0.0, 144.0, 6.0),
                           sample["leading"], num(it.get("min_w"), 0.0, 20.0, 1.5) * inch)
    if z is None:
        return None
    zx0, zy0, zx1, zy1 = z["zone"]
    out = []
    if y + h - zy1 >= 1:
        out.append((x, zy1, w, y + h - zy1))
    if z["side"] is not None:
        out.append((z["side"][0], zy0, z["side"][1] - z["side"][0], zy1 - zy0))
    if zy0 - y >= 1:
        out.append((x, y, w, zy0 - y))
    return out


def draw_sample(c, sample, frames=None, letters=None):
    """(2.5.0) The designer's page of real text: sample = {"area": (x, y, w, h) in points (the text area),
    "paras": [plain words, ...], "font", "size", "leading", "align" ("justify" / "left"), "indent", "space"} -
    the book's own paragraphs typeset in its body font, size, line spacing, alignment, first-line indent and space
    between paragraphs, as many as fill the text area. (Hyphenation and drop caps: Preview book.)"""
    from reportlab.platypus import Frame
    x, y, w, h = sample["area"]
    if w < 2 or h < 2:
        return
    frames = frames or [(x, y, w, h)]
    st = ParagraphStyle("sample", fontName=sample["font"], fontSize=sample["size"], leading=sample["leading"],
                        alignment=TA_JUSTIFY if sample.get("align") == "justify" else TA_LEFT,
                        firstLineIndent=sample.get("indent", 0.0), spaceAfter=sample.get("space", 0.0))
    letters = letters or (lambda m, font, size: m)
    story = [Paragraph(letters(html.escape(p, quote=False), sample["font"], sample["size"]), st) for p in sample.get("paras") or [] if p.strip()]
    try:
        for fx, fy, fw_, fh_ in frames:          # (2.5.0: above, beside and below a number the text flows around)
            fr = Frame(fx, fy, fw_, fh_, 0, 0, 0, 0)
            while story:
                if fr.add(story[0], c, trySplit=0):
                    story.pop(0)
                    continue
                parts = fr.split(story[0], c)   # (the paragraph that reaches the frame's foot: what fits)
                if parts and fr.add(parts[0], c):
                    story[0:1] = parts[1:]
                break
    except Exception:                    # (a sample that can't be typeset never stops the designer)
        pass


def page_pdf(design, pw, ph, ctx, page_i=0):
    """The design as a one-page PDF (bytes): what the designer window shows (the same drawing as the book).
    (2.5.0) With ctx["sample"] (odd / even page designs): what is behind the text, a page of the book's text, then
    what is in front of it - as the page prints."""
    from reportlab.pdfgen import canvas as rl_canvas
    buf = io.BytesIO()
    c = rl_canvas.Canvas(buf, pagesize=(pw, ph))
    c.setFillColor(colors.white)
    c.rect(0, 0, pw, ph, stroke=0, fill=1)
    if ctx.get("sample") is not None:
        draw(c, design, pw, ph, ctx, page_i, layer="behind")
        draw_sample(c, ctx["sample"], sample_frames(design, ctx, pw, ph), getattr(ctx.get("fonts"), "letters", None))
        draw(c, design, pw, ph, ctx, page_i, layer="front")
    else:
        draw(c, design, pw, ph, ctx, page_i)
    c.showPage()
    c.save()
    return buf.getvalue()


def bare_page(pdf_path, page_no):
    """(2.5.0) Single pages: page page_no of a book's PDF as printed, without its page design (the PDF draws each
    page's design in forms of its own, bfdf<page> and bfbg<page>, which are left out), as one-page PDF bytes."""
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import ContentStream
    r = PdfReader(pdf_path)
    w = PdfWriter()
    page = w.add_page(r.pages[page_no - 1])
    drop = {f"/FormXob.bfdf{page_no}", f"/FormXob.bfbg{page_no}"}
    cs = ContentStream(page.get_contents(), w)
    cs.operations = [(ops, op) for ops, op in cs.operations
                     if not (op == b"Do" and ops and str(ops[0]) in drop)]
    page.replace_contents(cs)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def page_over_pdf(design, pw, ph, ctx, bare, kinds=None):
    """(2.5.0) Single pages: the design drawn over a page of the book as printed (bare: bare_page's bytes) - what is
    behind the text, the page, then what is in front of it - as one-page PDF bytes."""
    from pypdf import PdfReader, PdfWriter
    from reportlab.pdfgen import canvas as rl_canvas

    def layer(name, white):
        buf = io.BytesIO()
        c = rl_canvas.Canvas(buf, pagesize=(pw, ph))
        if white:
            c.setFillColor(colors.white)
            c.rect(0, 0, pw, ph, stroke=0, fill=1)
        draw(c, design, pw, ph, ctx, layer=name, kinds=kinds)
        c.showPage()
        c.save()
        return PdfReader(io.BytesIO(buf.getvalue())).pages[0]
    w = PdfWriter()
    base = w.add_page(layer("behind", True))
    base.merge_page(PdfReader(io.BytesIO(bare)).pages[0])
    base.merge_page(layer("front", False))
    out = io.BytesIO()
    w.write(out)
    return out.getvalue()


def pdf_image(data, height_px, page_h):
    """A one-page PDF (bytes) drawn as a PIL image height_px tall."""
    import pypdfium2 as pdfium
    from bf_pdfin import PDFIUM_LOCK
    with PDFIUM_LOCK:
        doc = pdfium.PdfDocument(data)
        try:
            page = doc[0]
            try:
                bm = page.render(scale=max(0.05, height_px / page_h))
                img = bm.to_pil().convert("RGB").copy()
                del bm
            finally:
                page.close()
        finally:
            doc.close()
    return img


def page_image(design, pw, ph, ctx, height_px, page_i=0):
    """The design drawn as a PIL image height_px tall (for the designer, and for the e-book, Word file and web page,
    which get a designed title page as a picture)."""
    import pypdfium2 as pdfium
    from bf_pdfin import PDFIUM_LOCK
    data = page_pdf(design, pw, ph, ctx, page_i)
    with PDFIUM_LOCK:
        doc = pdfium.PdfDocument(data)
        try:
            page = doc[0]
            try:
                bm = page.render(scale=max(0.05, height_px / ph))
                img = bm.to_pil().convert("RGB").copy()
                del bm
            finally:
                page.close()
        finally:
            doc.close()
    return img


def page_png(design, pw, ph, ctx, height_px=1600):
    buf = io.BytesIO()
    page_image(design, pw, ph, ctx, height_px).save(buf, "PNG", optimize=True)
    return buf.getvalue()


# ---------------------------------------------------------------- starting points
def from_automatic(kind, book, s, pw, ph):
    """A design that looks like the automatic page, to change from there: the title page's lines as text boxes
    (their words as fields, so they follow Book Details), or the contents' title and a list of its entries."""
    import bf_core
    items = []
    if kind == "title":
        tl_pos = num(s.get("tp_pos"), 0.0, 90.0, 20.0) / 100
        mt, mb = num(s.get("margin_top"), 0, 5, 0.75) * inch, num(s.get("margin_bottom"), 0, 5, 0.75) * inch
        mi, mo = num(s.get("margin_inner"), 0, 5, 0.75) * inch, num(s.get("margin_outer"), 0, 5, 0.75) * inch
        left, width = mi / pw, (pw - mi - mo) / pw
        y = (mt + (ph - mt - mb) * tl_pos) / ph
        ts = num(s.get("title_size"), 8, 120, 26.0)
        lines = [("{title}", ts * 1.25, True), ("{subtitle}", ts * 0.7, False), ("{author}", ts * 0.75, False),
                 ("{credit}", ts * 0.5, False)]
        for text, size, bold in lines:
            if text == "{subtitle}" and not getattr(book, "subtitle", ""):
                continue
            if text == "{credit}" and not getattr(book, "credit", ""):
                continue
            h = size * 1.6 / ph
            items.append(new_item("text", text=text, font=HEADINGS if bold else SAME_BODY, size=round(size, 1),
                                  bold=bold, x=left, y=y, w=width, h=h))
            y += h + (size * (1.2 if bold else 0.6)) / ph
    else:
        mt, mb = num(s.get("margin_top"), 0, 5, 0.75) * inch, num(s.get("margin_bottom"), 0, 5, 0.75) * inch
        mi, mo = num(s.get("margin_inner"), 0, 5, 0.75) * inch, num(s.get("margin_outer"), 0, 5, 0.75) * inch
        left, width = mi / pw, (pw - mi - mo) / pw
        ts = num(s.get("title_size"), 8, 120, 26.0)
        th = ts * 1.6 / ph
        items.append(new_item("text", text=bf_core.setting_word(s, "toc_title") or "CONTENTS", font=HEADINGS,
                              size=ts, bold=True, x=left, y=mt / ph, w=width, h=th))
        body = num(s.get("body_size"), 6, 40, 11.0)
        items.append(new_item("list", size=round(body * 0.92, 1), leader="dots" if s.get("toc_dots") else "none",
                              x=left, y=mt / ph + th + 20 / ph, w=width, h=(ph - mb) / ph - (mt / ph + th + 20 / ph)))
    return {"use": True, "bg": "", "items": items}


def auto_sides(book, s, pw, ph):
    """(2.5.0) "Start from my current settings": the odd and even page designs that print what the automatic pages
    print now (Page numbers & headers): the number where Position puts it, in the same font and size, Rule above /
    Dashes / Plain as its line and words, its hide ticks as "Shows on", and with Running headers the same headers
    as text boxes ({chapter} on odd pages, {title} on even ones) on the pages that have them. Worked out from the
    values the automatic page furniture uses (bf_pdf.build_pdf, bf_folio.anchor), so the two print the same."""
    import bf_folio
    mt, mb = float(s["margin_top"]) * inch, float(s["margin_bottom"]) * inch
    mi, mo = float(s["margin_inner"]) * inch, float(s["margin_outer"]) * inch
    fw, fh = pw - mi - mo, ph - mt - mb
    size = float(s["body_size"])
    nsize = max(9.0, size * 0.8)
    hs = max(8.5, size * 0.75)
    pos = bf_folio.printed_position(s)
    custom = None
    if pos == bf_folio.CUSTOM:
        try:
            custom = bf_folio.custom_values(s)
        except ValueError:
            custom = (50.0, 96.0, True)
    out = []
    for odd in (True, False):
        items = []
        if pos != "None":
            x, y, how = bf_folio.anchor(pos, odd, pw, ph, mi, mo, mt, mb, fw, fh, nsize, custom)
            cy = y + nsize * 0.35
            centred = how == "center" and pos not in (bf_folio.MIDDLE, bf_folio.CUSTOM)
            rule = s.get("pn_style") == "Rule above" and centred
            if pos == bf_folio.CUSTOM:
                half_w, half_h = min(x, pw - x, 54.0), min(cy, ph - cy, 1.5 * nsize)
                left, width = x - half_w, 2 * half_w
                mode = "around" if s.get("pn_custom_wrap") or not s.get("pn_custom_over_text") else "through_top"
                place = "middle"
            elif pos == bf_folio.MIDDLE:
                width = max(1.0, mo - 4)
                left, half_h = x - width / 2, min(fh / 2, 2 * nsize)
                mode, place = "around", "middle"
            else:
                if pos.startswith("Top"):
                    lo, hi = ph - mt + 2, ph - mt * 0.1
                else:
                    lo, hi = mb * 0.1, mb - 2 - (3 if rule else 0)
                half_h = max(0.5, min(cy - lo, hi - cy))
                left = x if how == "left" else (x - fw if how == "right" else x - fw / 2)
                width = fw
                mode, place = "around", "baseline"
            on = {"title": not s.get("pn_hide_title"), "front": True, "blank": not s.get("pn_hide_blank", True),
                  "pictures": True, "openers": not s.get("pn_hide_openers")}
            dashes = s.get("pn_style") == "Dashes"
            items.append(new_item("number", font=SAME_BODY, size=round(nsize, 3), italic=bool(rule), align=how,
                                  before="\u2014 " if dashes else "", after=" \u2014" if dashes else "",
                                  rule=80.0 if rule else 0.0, pic_place=place, text_mode=mode,
                                  clear=float(s.get("pn_wrap_clear") or 6.0), min_w=float(s.get("pn_wrap_min") or 1.5),
                                  x=left / pw, y=(ph - cy - half_h) / ph, w=width / pw, h=2 * half_h / ph, on=on))
        if s.get("running_heads"):
            bottom = ph - mt * 0.55 - hs * 0.25
            h = max(hs * 1.2, min(ph - bottom - 2, hs * 3.6))
            items.append(new_item("text", text="{chapter}" if odd else "{title}", font=SAME_BODY, size=round(hs, 3),
                                  italic=True, align="center", valign="bottom", spacing=1.2,
                                  x=(mi if odd else mo) / pw, y=(ph - bottom - h) / ph, w=fw / pw, h=h / ph,
                                  on={k: False for k in SHOW_ON}))
        out.append({"use": True, "bg": "", "items": items})
    odd_d, even_d = out
    even_d.pop("use", None)
    for a, b in zip(odd_d["items"], even_d["items"]):      # (each even item is its odd item's twin: Single pages
        b["twin"] = a["id"]                                #  carries a page's change across by them)
    return odd_d, even_d


def auto_chapter(book, s, pw, ph, fonts, words):
    """(2.5.0) "Start from my current settings" for chapter title pages: the heading boxes where the automatic
    heading prints them (Chapter number line, title and sub-heading in their fonts, sizes and alignment, the
    ornament, "Drop chapter start down"), sized for this chapter's words (words: {"chapter_label", "chapter_title",
    "chapter_subtitle"}), "Text starts here" where its text starts today, and the number of the odd pages' automatic
    design on chapter openings (none with "Hide number on chapter opening pages"). The spacing is ReportLab's: the
    space between two paragraphs is the larger of the first one's space after and the next one's space before."""
    mt, mb = float(s["margin_top"]) * inch, float(s["margin_bottom"]) * inch
    mi, mo = float(s["margin_inner"]) * inch, float(s["margin_outer"]) * inch
    fw = pw - mi - mo
    size = float(s["body_size"])
    lead = size * float(s["line_spacing"])
    ts, ss = float(s["title_size"]), float(s["sub_size"])
    al = {"Left": "left", "Right": "right"}.get((s.get("ch_align") or "Centered").split()[0], "center")
    sink = num(s.get("chapter_sink"), 0.0, 12.0, 0.0) * inch
    bold = bool(s.get("heading_bold", True))
    y = mt + sink
    prev_after = None
    items = []

    def add(text, font, sz, spacing, bold_, italic, before, after, x0, w, sample):
        nonlocal y, prev_after
        it = new_item("text", text=text, font=font, size=round(sz, 3), bold=bold_, italic=italic, align=al,
                      valign="top", spacing=spacing, x=x0 / pw, w=w / pw)
        para = text_para(dict(it, text=sample or " "), fonts, {})
        h = para.wrap(max(1.0, w), 10 ** 6)[1]
        if prev_after is not None:
            y += max(prev_after, before)
        it.update(y=y / ph, h=(h + 0.01) / ph)
        items.append(it)
        y += h
        prev_after = after
    if words.get("chapter_label"):
        add("{chapter_label}", HEADINGS, ss, 1.3, False, False, 0.0, 4.0, mi, fw, words["chapter_label"])
    if words.get("chapter_title"):
        add("{chapter_title}", HEADINGS, ts, 1.25, bold, False, 6.0, 16.0, mi, fw, words["chapter_title"])
    if words.get("chapter_subtitle"):
        ind_l = 0.0 if al == "left" else 0.3 * inch
        ind_r = 0.0 if al == "right" else 0.3 * inch
        add("{chapter_subtitle}", SAME_BODY, size, lead / size, False, True, 0.0, 18.0, mi + ind_l,
            fw - ind_l - ind_r, words["chapter_subtitle"])
    if s.get("ornament"):
        y += prev_after or 0.0
        w = 1.4 * inch
        x0 = mi if al == "left" else (mi + fw - w if al == "right" else mi + (fw - w) / 2)
        items.append(new_item("line", x=x0 / pw, w=w / pw, y=(y + 6) / ph, h=0.0, width=0.8, diamond=True))
        y += 12 + 10
        prev_after = 0.0
    top = y + (prev_after or 0.0)
    if not s.get("pn_hide_openers"):
        odd, _even = auto_sides(book, s, pw, ph)
        items += [dict(i, on={k: True for k in SHOW_ON}) for i in odd["items"] if i.get("kind") == "number"]
    return {"use": True, "bg": "", "items": items, "text_top": round(top / ph, 6), "mirror_even": True}


def clone(design):
    return copy.deepcopy(design)


# ---------------------------------------------------------------- (2.5.0) a design file (.bfdesign)
DESIGN_FILE = "BookForge page designs"
DESIGN_KEYS = ("page_odd", "page_even", "chapter")


def _enc(o):
    import base64
    if isinstance(o, (bytes, bytearray)):
        return {"__b64__": base64.b64encode(bytes(o)).decode("ascii")}
    if isinstance(o, (list, tuple)):
        return [_enc(x) for x in o]
    if isinstance(o, dict):
        return {str(k): _enc(v) for k, v in o.items()}
    return o


def _dec(o):
    import base64
    if isinstance(o, list):
        return [_dec(x) for x in o]
    if isinstance(o, dict):
        if set(o) == {"__b64__"}:
            return base64.b64decode(o["__b64__"])
        return {k: _dec(v) for k, v in o.items()}
    return o


def design_file(designs, margins=None, version=""):
    """Save design...: the odd, even and chapter title page designs (their pictures inside) and the margins they
    were made with, as a .bfdesign file's bytes (JSON) - to use the same look in another book."""
    import json
    out = {"kind": DESIGN_FILE, "version": version, "designs": {k: _enc(clone(designs[k])) for k in DESIGN_KEYS
                                                               if isinstance(designs.get(k), dict)}}
    if margins:
        out["margins"] = {k: float(v) for k, v in margins.items()}
    return json.dumps(out, ensure_ascii=False, indent=1).encode("utf-8")


def read_design_file(data):
    """Use a saved design...: (designs {"page_odd", "page_even", "chapter"}, margins or None) from a .bfdesign file's
    bytes. ValueError when it isn't one."""
    import json
    try:
        d = json.loads(data.decode("utf-8") if isinstance(data, (bytes, bytearray)) else data)
    except (ValueError, UnicodeDecodeError) as e:
        raise ValueError("it isn't a BookForge design file") from e
    if not isinstance(d, dict) or d.get("kind") != DESIGN_FILE or not isinstance(d.get("designs"), dict):
        raise ValueError("it isn't a BookForge design file")
    designs = {}
    for k in DESIGN_KEYS:
        v = d["designs"].get(k)
        if isinstance(v, dict):
            v = _dec(v)
            v["items"] = [it for it in v.get("items") or [] if isinstance(it, dict) and it.get("kind") in KINDS]
            designs[k] = v
    if not designs:
        raise ValueError("it has no page designs")
    m = d.get("margins")
    margins = {k: float(v) for k, v in m.items() if k in ("margin_inner", "margin_outer", "margin_top",
                                                          "margin_bottom")} if isinstance(m, dict) else None
    return designs, margins or None
