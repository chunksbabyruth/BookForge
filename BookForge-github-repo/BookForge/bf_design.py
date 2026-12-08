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

KINDS = ("text", "picture", "line", "box", "list", "entry")
PAGES = ("title", "contents")
ALIGNS = ("left", "center", "right", "justify")
VALIGNS = ("top", "middle", "bottom")
FITS = ("fit", "fill", "stretch")
LEADERS = ("dots", "line", "none")             # or "char:X" (a character of your own)
NUMBERS = ("right", "after", "none")
SHOWS = ("both", "text", "number")              # an entry box: its words and number, the words only, the number only
OVERFLOWS = ("continue", "shrink")              # a list longer than its box: more pages with the same design / smaller
FIELDS = ("title", "subtitle", "author", "credit")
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
    """{title}, {subtitle}, {author}, {credit} -> the book's words (anything else in braces stays as typed)."""
    return re.sub(r"\{(title|subtitle|author|credit)\}", lambda m: fields.get(m.group(1), "") or "", text or "")


def fields_of(book):
    return {f: (getattr(book, f, "") or "") for f in FIELDS}


# ---------------------------------------------------------------- fonts
class Fonts:
    """The PDF font names for the families an item asks for ("" = the book's body font, "(headings)" = its heading
    font), each resolved once (bf_fonts.resolve registers them)."""

    def __init__(self, s, body, head, log=lambda m: None):
        self.s, self.body, self.head, self.log = s, body, head, log
        self.cache = {}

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
    c.line(x, y + h, x + w, y)                     # (top left -> bottom right, in PDF coordinates)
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
    __slots__ = ("e", "para", "h", "indent", "size", "leading", "lines", "above", "nonum", "color")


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
        r.para = Paragraph(html.escape(e.get("text") or "", quote=False) or " ", st)
        r.h = r.para.wrap(room, 10 ** 6)[1]
        try:
            r.lines = r.para.getActualLineWidths0()
        except Exception:
            r.lines = [room]
        rows.append(r)
    return rows


def _num_font(item, fonts, k=1.0):
    size = num(item.get("size"), MIN_SIZE, MAX_SIZE, 11.0) * k
    nsize = num(item.get("num_size"), 0.0, MAX_SIZE, 0.0) * k or size
    return fonts.pick(item.get("num_font") or item.get("font", ""), bool(item.get("num_bold")), False), nsize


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
            r.para.drawOn(c, x + r.indent, bottom)
        label = "" if r.nonum else _num_text(r.e, labels)
        if numbers != "none" and show != "text" and label:
            lw = stringWidth(label, nfont, nsize)
            end_text = x + r.indent + (r.lines[-1] if r.lines else 0)
            if show == "number":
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
                a, b = end_text + r.size * 0.4, nx - r.size * 0.4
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
def draw(c, design, pw, ph, ctx, page_i=0):
    """Draw a design on a canvas page of pw x ph points. ctx: {"fonts": Fonts, "fields", "log", "cov" (optional),
    "labels": {uid: page label, ("key", uid): link key} (contents), "entries": [...] (contents),
    "layout": {item id: (scale, pages)} (contents lists)}. page_i: which page of a contents list (0 = the first)."""
    c.saveState()
    bg = color(design.get("bg"))
    if bg is not None:
        c.setFillColor(bg)
        c.rect(0, 0, pw, ph, stroke=0, fill=1)
    for item in design.get("items") or []:
        if page_i and item.get("first_only"):
            continue
        kind = item.get("kind")
        try:
            if kind == "text":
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
def page_pdf(design, pw, ph, ctx, page_i=0):
    """The design as a one-page PDF (bytes): what the designer window shows (the same drawing as the book)."""
    from reportlab.pdfgen import canvas as rl_canvas
    buf = io.BytesIO()
    c = rl_canvas.Canvas(buf, pagesize=(pw, ph))
    c.setFillColor(colors.white)
    c.rect(0, 0, pw, ph, stroke=0, fill=1)
    draw(c, design, pw, ph, ctx, page_i)
    c.showPage()
    c.save()
    return buf.getvalue()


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


def clone(design):
    return copy.deepcopy(design)
