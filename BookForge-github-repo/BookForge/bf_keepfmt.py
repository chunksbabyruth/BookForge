"""BookForge "Keep the source's own fonts, sizes, colours and alignment". No window code here.

The book's normal text always follows the Layout settings. What this keeps is where the SOURCE made text
look different from its own normal text: words in another font, bigger or smaller words (kept as a
percentage, so they still follow the book's text size), coloured words, and centred, right-aligned or
indented paragraphs. The readers (Word, EPUB/HTML, rebuilt PDF) call these helpers when the option is on.
"""
import re
import threading

GENERIC = {"serif", "sans-serif", "sans serif", "monospace", "cursive", "fantasy", "system-ui", "inherit",
           "initial", "default"}
NAMED = {"red": "#ff0000", "darkred": "#8b0000", "maroon": "#800000", "blue": "#0000ff", "navy": "#000080",
         "darkblue": "#00008b", "green": "#008000", "darkgreen": "#006400", "purple": "#800080",
         "gray": "#808080", "grey": "#808080", "dimgray": "#696969", "silver": "#c0c0c0", "orange": "#ffa500",
         "brown": "#a52a2a", "teal": "#008080", "olive": "#808000", "crimson": "#dc143c", "magenta": "#ff00ff",
         "darkorange": "#ff8c00", "gold": "#ffd700", "indigo": "#4b0082", "firebrick": "#b22222"}
SIZE_WORDS = {"xx-small": 60, "x-small": 75, "small": 89, "smaller": 83, "medium": 100, "large": 120,
              "larger": 120, "x-large": 150, "xx-large": 200}


# --------------------------------------------------------------------------- small helpers
def pct(size, base):
    """A size relative to the source's normal text, as a whole percentage - or None if about the same."""
    try:
        p = round(float(size) / float(base) * 100)
    except (TypeError, ValueError, ZeroDivisionError):
        return None
    if 90 <= p <= 111 or p <= 0:
        return None
    return max(40, min(p, 400))


def colour(c):
    """'#RRGGBB' for a colour worth keeping (not black, near-black or white), else ''."""
    if not c:
        return ""
    c = c.strip().lower()
    c = NAMED.get(c, c)
    m = re.fullmatch(r"#([0-9a-f]{3})", c)
    if m:
        c = "#" + "".join(x * 2 for x in m.group(1))
    m = re.match(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", c)
    if m:
        c = "#%02x%02x%02x" % tuple(min(255, int(x)) for x in m.groups())
    if not re.fullmatch(r"#[0-9a-f]{6}", c):
        return ""
    rgb = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    if max(rgb) <= 60 or min(rgb) >= 235:
        return ""
    return c


def face(name):
    """A font family worth keeping (not a generic family), else ''."""
    if not name:
        return ""
    n = name.split(",")[0].strip().strip("'\"").strip()
    n = re.sub(r"^[A-Z]{6}\+", "", n)                     # PDF subset prefix
    return "" if not n or n.lower() in GENERIC else n


_ALIASES = {"times": "Times (built-in)", "timesnewroman": "Times (built-in)", "timesroman": "Times (built-in)",
            "arial": "Helvetica (built-in)", "helvetica": "Helvetica (built-in)", "courier": "Courier (built-in)",
            "couriernew": "Courier (built-in)"}
_fams = {}


def _key(n):
    n = re.sub(r"[-,_ ](regular|bold|italic|oblique|semibold|demibold|light|medium|black|heavy|condensed|book)\b.*$",
               "", n, flags=re.I)
    k = re.sub(r"[^a-z0-9]", "", n.lower())
    return re.sub(r"(psmt|mt|ps)$", "", k)


def usable_face(name):
    """The font family BookForge can use for a source's font name (installed, included or built in), or ''
    - fonts that aren't available are left out, so that text simply uses the book's font."""
    n = face(name)
    if not n:
        return ""
    if not _fams:
        try:
            import bf_fonts
            for f in bf_fonts.list_families(installed=True):
                _fams.setdefault(_key(f.replace(" (built-in)", "")), f)
        except Exception:
            pass
    k = _key(n)
    return _fams.get(k) or _ALIASES.get(k, "")


def font_open(face_name="", size_pct=None, color=""):
    """('<font ...>', '</font>') for the kept look, or ('', '')."""
    from bf_core import esc
    a = ""
    if face_name:
        a += f' face="{esc(face_name)}"'
    if size_pct:
        a += f' size="{int(size_pct)}%"'
    if color:
        a += f' color="{color}"'
    return (f"<font{a}>", "</font>") if a else ("", "")


def indent_steps(inches):
    """A left indent in inches -> the editor's indent steps (0.25 in each), 0 for small ones."""
    try:
        n = round(float(inches) / 0.25)
    except (TypeError, ValueError):
        return 0
    return max(0, min(n, 8)) if float(inches) >= 0.2 else 0


# --------------------------------------------------------------------------- CSS (EPUB / HTML)
def _decls(text):
    out = {}
    for part in (text or "").split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            out[k.strip().lower()] = v.strip().replace("!important", "").strip()
    return out


def css_rules(css):
    """Simple class rules from a stylesheet: {'center': {'text-align': 'center'}, ...}. Only `.class` and
    `tag.class` selectors are used (that is how e-books mark styled text)."""
    rules = {}
    css = re.sub(r"/\*.*?\*/", "", css or "", flags=re.S)
    css = re.sub(r"@media[^{]*\{((?:[^{}]*\{[^{}]*\})*)[^{}]*\}", r"\1", css)
    for sel, body in re.findall(r"([^{}@]+)\{([^{}]*)\}", css):
        d = _decls(body)
        for one in sel.split(","):
            one = one.strip()
            m = re.fullmatch(r"[a-zA-Z0-9]*\.([\w-]+)", one)
            if m:
                rules.setdefault(m.group(1), {}).update(d)
    return rules


def css_size(v):
    """A CSS font-size -> % of the surrounding text, or None."""
    v = (v or "").strip().lower()
    if v in SIZE_WORDS:
        return SIZE_WORDS[v]
    m = re.fullmatch(r"([\d.]+)\s*(em|rem|%|pt|px)", v)
    if not m:
        return None
    n, unit = float(m.group(1)), m.group(2)
    return {"em": n * 100, "rem": n * 100, "%": n, "pt": n / 12 * 100, "px": n / 16 * 100}[unit]


def css_length_in(v):
    """A CSS length (em, pt, px, in, %) -> inches (roughly), or 0."""
    m = re.fullmatch(r"(-?[\d.]+)\s*(em|rem|pt|px|in|cm|mm|%)?", (v or "").strip().lower())
    if not m:
        return 0.0
    n, unit = float(m.group(1)), m.group(2) or "px"
    return {"em": n / 6, "rem": n / 6, "pt": n / 72, "px": n / 96, "in": n, "cm": n / 2.54, "mm": n / 25.4,
            "%": n / 100 * 4.5}[unit]


def _compound(s):
    """'div#a.b.c' -> (tag, id, classes); None for anything this reader doesn't understand (attribute selectors,
    pseudo-classes such as :hover or ::before)."""
    m = re.fullmatch(r"([a-zA-Z][\w-]*|\*)?((?:[#.][\w-]+)*)", s)
    if not m or not (m.group(1) or m.group(2)):
        return None
    ids = re.findall(r"#([\w-]+)", m.group(2))
    if len(ids) > 1:
        return None
    tag = (m.group(1) or "").lower()
    return ("" if tag == "*" else tag), (ids[0] if ids else ""), frozenset(re.findall(r"\.([\w-]+)", m.group(2)))


LAYOUT_PROPS = ("display", "float")


def css_selectors(css, layout=False):
    """The rules css_rules leaves out because their selector is more than one class: '#workskin .speaker',
    '.chat .name', 'div.thread p'... ([compound, ...], declarations) in stylesheet order. A child '>' counts as
    any descendant. Only rules whose last part has a class are kept, or - for an AO3 work skin, whose selectors
    all start with #workskin - any rule, so a site's own (e.g. dark-mode) colours for whole tags are never used.
    layout=True: any rule, but only its display / float (where text goes, never how it looks)."""
    out = []
    css = re.sub(r"/\*.*?\*/", "", css or "", flags=re.S)
    css = re.sub(r"@media[^{]*\{((?:[^{}]*\{[^{}]*\})*)[^{}]*\}", r"\1", css)
    for sel, body in re.findall(r"([^{}@]+)\{([^{}]*)\}", css):
        d = _decls(body)
        if layout:
            d = {k: v for k, v in d.items() if k in LAYOUT_PROPS}
        if not d:
            continue
        for one in sel.split(","):
            one = one.strip()
            if not one or re.fullmatch(r"[a-zA-Z0-9]*\.([\w-]+)", one):
                continue                                  # (a simple class: css_rules has it)
            parts = [_compound(x) for x in re.sub(r"\s*>\s*", " ", one).split()]
            if not parts or any(x is None for x in parts):
                continue
            if not layout and not parts[-1][2] and parts[0][1] != "workskin":
                continue
            out.append((parts, d))
    return out


def _fits(tag, part):
    t, i, cls = part
    if t and (tag.name or "").lower() != t:
        return False
    if i and tag.get("id") != i:
        return False
    return not cls or cls <= set(tag.get("class") or [])


def _matches(tag, parts):
    if not _fits(tag, parts[-1]):
        return False
    rest, node = parts[:-1], tag.parent
    while rest and node is not None and getattr(node, "name", None) not in (None, "[document]"):
        if _fits(node, rest[-1]):
            rest = rest[:-1]
        node = node.parent
    return not rest


BLOCK_DISPLAY = {"block", "flex", "grid", "list-item", "table", "table-row", "flow-root"}


class Context:
    """The styles of one source file (or one EPUB): turns tags into kept fonts and paragraph formatting."""

    def __init__(self, rules=None, selectors=None, inherit=False):
        self.rules = rules or {}
        self.selectors = selectors or []
        self.inherit = inherit          # (web pages) alignment and indents of enclosing boxes count too
        self._cache = {}
        self._wrap = {}

    def _style(self, tag):
        key = id(tag)
        if key in self._cache and self._cache[key][0] is tag:
            return self._cache[key][1]
        d = {}
        for c in tag.get("class") or []:
            d.update(self.rules.get(c, {}))
        for parts, decl in self.selectors:
            if _matches(tag, parts):
                d.update(decl)
        d.update(_decls(tag.get("style") or ""))
        self._cache[key] = (tag, d)
        return d

    WRAPPER_SHARE = 0.5     # a box holding more than this share of the page's text is the page's own frame

    def wrapper(self, node):
        """True for a box that holds most of the page's (or the EPUB file's) text - a site's or e-book's frame
        around everything. What it sets is the source's NORMAL look (which BookForge's own layout settings
        replace), never a look to keep: not its colour, font, alignment or indent (a dark-mode site's light grey,
        a sidebar's margin)."""
        key = id(node)
        hit = self._wrap.get(key)
        if hit is not None and hit[0] is node:
            return hit[1]
        root = node
        while root.parent is not None and getattr(root, "name", None) not in ("body", "[document]"):
            root = root.parent
        rk = id(root)
        if rk not in self._wrap or self._wrap[rk][0] is not root:
            self._wrap[rk] = (root, len(" ".join(root.get_text(" ").split())))
        total = self._wrap[rk][1]
        if node is root:
            big = True
        else:
            big = total > 0 and len(" ".join(node.get_text(" ").split())) > self.WRAPPER_SHARE * total
        self._wrap[key] = (node, big)
        return big

    def inherited(self, tag):
        """The colour and font a tag gets from the nearest enclosing tags that set them (CSS passes both on to
        what is inside), leaving out the page's frame (see wrapper): ('#rrggbb' or '', 'Face' or '')."""
        col = fam = None
        node = tag
        while node is not None and getattr(node, "name", None) not in (None, "[document]", "body", "html"):
            if self.wrapper(node):
                break                                    # (it and every box around it: the page's frame)
            d = self._style(node)
            if col is None and d.get("color"):
                col = colour(d["color"])
            if fam is None and d.get("font-family"):
                fam = usable_face(d["font-family"])
            if col is not None and fam is not None:
                break
            node = node.parent
        return col or "", fam or ""

    def span_font(self, tag):
        """('<font ...>', '</font>') for an inline tag's own font, size and colour, or ('', '')."""
        d = self._style(tag)
        if not d:
            return "", ""
        size = css_size(d.get("font-size", ""))
        size = None if size is None or 90 <= size <= 111 else max(40, min(round(size), 400))
        return font_open(usable_face(d.get("font-family", "")), size, colour(d.get("color", "")))

    def block_font(self, tag, box=False):
        """('<font ...>', '</font>') for a paragraph: its own font, size and colour, with the colour and font it
        gets from enclosing tags (a chat message's speaker colour set on the message box) where it sets none.
        box=True: for text sitting loose in the box `tag` (no size; nothing from the page's frame)."""
        d = {} if box else self._style(tag)
        col, fam = self.inherited(tag)
        size = css_size(d.get("font-size", ""))
        size = None if size is None or 90 <= size <= 111 else max(40, min(round(size), 400))
        return font_open(usable_face(d.get("font-family", "")) or fam, size, colour(d.get("color", "")) or col)

    def block_fmt(self, tag, box=False):
        """{'align', 'indent'} for a paragraph-level tag, only what differs from normal text. For a web page
        (inherit) the alignment comes from the nearest enclosing box that sets one (CSS passes it on) and the
        indents of enclosing boxes add up (a quoted e-mail inside an indented box); never from the page's frame
        (see wrapper). box=True: for text sitting loose in the box `tag` (a frame gives it nothing either)."""
        d = {} if box and self.wrapper(tag) else self._style(tag)
        out = {}
        al = (d.get("text-align") or "").lower()
        left = css_length_in(d.get("margin-left") or d.get("padding-left") or "")
        if self.inherit:
            node = tag.parent
            while node is not None and getattr(node, "name", None) not in (None, "[document]", "body", "html"):
                if self.wrapper(node):
                    break
                nd = self._style(node)
                if not al and nd.get("text-align"):
                    al = nd["text-align"].lower()
                left += max(0.0, css_length_in(nd.get("margin-left") or nd.get("padding-left") or ""))
                node = node.parent
        if al in ("center", "right"):
            out["align"] = al
        ind = indent_steps(left)
        if ind:
            out["indent"] = ind
        return out

    def is_block(self, tag):
        """True when the stylesheet shows an inline tag (a span...) on lines of its own: display block, flex...,
        or floated (chat names, time stamps, message boxes)."""
        d = self._style(tag)
        disp = (d.get("display") or "").lower().split()
        flt = (d.get("float") or "").lower()
        return bool(disp and disp[0] in BLOCK_DISPLAY) or flt in ("left", "right")


_local = threading.local()


def current():
    """The Context while a file is being read with "keep formatting" on, else None."""
    return getattr(_local, "ctx", None)


def set_current(ctx):
    _local.ctx = ctx


def layout():
    """The Context of the HTML file being read, for its LAYOUT only (which inline tags are shown on lines of
    their own) - used whether "keep formatting" is on or off; None when there is none."""
    return getattr(_local, "lay", None)


def set_layout(ctx):
    _local.lay = ctx


def emphasis():
    """The Context of the file being read, for its italics and bold only - used whether "keep formatting" is on or off."""
    return getattr(_local, "emph", None)


def set_emphasis(ctx):
    _local.emph = ctx
    _local.share = {}


def is_italic(d):
    return (d.get("font-style") or "").lower().startswith(("italic", "oblique"))


def is_bold(d):
    v = (d.get("font-weight") or "").lower()
    return v in ("bold", "bolder") or (v.isdigit() and int(v) >= 600)


def emph_share(root, look):
    """(italic, bold): how much of a page's text is in paragraphs its styles show in italics / bold (0 to 1)."""
    memo = getattr(_local, "share", None)
    if memo is None:
        memo = _local.share = {}
    hit = memo.get(id(root))
    if hit is not None and hit[0] is root:
        return hit[1]
    total, it, bo = 0, 0, 0
    for p in root.find_all(["p", "div"]):
        if p.name == "div" and p.find(["p", "div"]) is not None:
            continue
        n = len(p.get_text())
        a, b = look(p)
        total, it, bo = total + n, it + (n if a else 0), bo + (n if b else 0)
    share = (it / total, bo / total) if total else (0.0, 0.0)
    memo[id(root)] = (root, share)
    return share
