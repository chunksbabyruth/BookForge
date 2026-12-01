"""Emoji in the print PDF (BF-010).

A PDF font can only draw an emoji as a plain one-colour shape, and only one character at a time: a joined emoji
(a family, a skin tone, a flag, a keycap) falls apart into its pieces. So BookForge can draw emoji as small
pictures instead, made from a colour emoji font on this computer (Segoe UI Emoji on Windows, Apple Color Emoji
on a Mac, Noto Color Emoji on Linux) or one you choose as a font for missing characters.

How a picture is made, without needing any extra program:
- the font's own joining rules (its OpenType ligatures) turn the emoji's characters into the one shape the font
  has for them - as a web browser or a word processor does;
- the font gets a private copy (in BookForge's font cache, made once) in which every shape can also be reached
  by a private-use character, so Pillow can draw that shape in colour;
- the picture is cropped, saved in BookForge's emoji cache and placed in the text at the size of the words
  around it, sitting on the line like a letter.
A picture is only used when the colour font has the emoji; otherwise the emoji is drawn from a font as before.
"""
import hashlib
import os
import re
import threading

from bf_core import EMOJI_SEQ_RE

PUA = 0xF0000                 # private copy: shape number n is the character PUA + n
EMOJI_MODES = ("Automatic", "Colour pictures", "One colour (from a font)")
# Colour emoji fonts, by file name, in the order they are tried
COLOUR_FONT_FILES = ("seguiemj.ttf", "applecoloremoji.ttc", "apple color emoji.ttc", "notocoloremoji.ttf",
                     "notocoloremoji-regular.ttf", "twemoji.mozilla.ttf", "twemojimozilla.ttf", "twemoji.ttf",
                     "joypixels.ttf", "openmoji-color-colrv0.ttf")
# Characters shown as emoji even without U+FE0F (Unicode's Emoji_Presentation; the rest, like (c) or a heart
# suit, are text unless U+FE0F follows them)
_PRES_BMP = set()
for _a, _b in ((0x231A, 0x231B), (0x23E9, 0x23EC), (0x23F0, 0x23F0), (0x23F3, 0x23F3), (0x25FD, 0x25FE),
               (0x2614, 0x2615), (0x2648, 0x2653), (0x267F, 0x267F), (0x2693, 0x2693), (0x26A1, 0x26A1),
               (0x26AA, 0x26AB), (0x26BD, 0x26BE), (0x26C4, 0x26C5), (0x26CE, 0x26CE), (0x26D4, 0x26D4),
               (0x26EA, 0x26EA), (0x26F2, 0x26F3), (0x26F5, 0x26F5), (0x26FA, 0x26FA), (0x26FD, 0x26FD),
               (0x2705, 0x2705), (0x270A, 0x270B), (0x2728, 0x2728), (0x274C, 0x274C), (0x274E, 0x274E),
               (0x2753, 0x2755), (0x2757, 0x2757), (0x2795, 0x2797), (0x27B0, 0x27B0), (0x27BF, 0x27BF),
               (0x2B1B, 0x2B1C), (0x2B50, 0x2B50), (0x2B55, 0x2B55)):
    _PRES_BMP.update(range(_a, _b + 1))
JOINERS = "‍️︎"
TAG_RE = re.compile("[\U000e0020-\U000e007f]")
_LOCK = threading.RLock()


def is_sequence(cluster):
    """A joined emoji: two or more emoji, a skin tone, a flag, a keycap or tags (not just an emoji mark)."""
    core = cluster.replace("️", "").replace("︎", "")
    return len(core) > 1


def is_emoji(cluster):
    """Whether a cluster found by EMOJI_SEQ_RE is shown as an emoji (rather than as a text symbol like (c))."""
    if "︎" in cluster:
        return False
    if is_sequence(cluster) or "️" in cluster:
        return True
    cp = ord(cluster[0])
    return cp in _PRES_BMP or 0x1F300 <= cp <= 0x1FAFF or cp in (0x1F004, 0x1F0CF, 0x1F18E) or \
        0x1F191 <= cp <= 0x1F251


def glyph_text(cluster):
    """The characters a plain font can draw for an emoji: without joiners, emoji marks and tags."""
    out = TAG_RE.sub("", "".join(ch for ch in cluster if ch not in JOINERS))
    return out or cluster[:1]


def clusters(text):
    """The emoji (and emoji-like symbols) in a text, as (start, end, cluster)."""
    return [(m.start(), m.end(), m.group(0)) for m in EMOJI_SEQ_RE.finditer(text)]


def appdata_dir():
    import bf_fonts
    return bf_fonts.appdata_dir()


class ColourFont:
    """A colour emoji font (COLR, CBDT or sbix) that can draw emoji pictures."""

    def __init__(self, path, index=0, name=""):
        from fontTools.ttLib import TTFont
        self.path, self.index = path, int(index or 0)
        self.name = name or os.path.splitext(os.path.basename(path))[0]
        ft = TTFont(path, fontNumber=self.index, lazy=True)
        if not any(t in ft for t in ("COLR", "CBDT", "sbix")):
            raise ValueError("not a colour font")
        self.kind = next(t for t in ("COLR", "CBDT", "sbix") if t in ft)
        self.cmap = ft.getBestCmap() or {}
        self.order = ft.getGlyphOrder()
        self.gid = {n: i for i, n in enumerate(self.order)}
        self.ligs = self._ligatures(ft)
        st = os.stat(path)
        self.key = hashlib.sha1(f"{path}|{self.index}|{st.st_mtime}|{st.st_size}".encode()).hexdigest()[:16]
        self._pil = None
        self._px = None
        self._made = {}
        self._ft = ft

    @staticmethod
    def _ligatures(ft):
        """The font's ligature rules (GSUB type 4, also inside extension lookups) used for ccmp / liga / rlig /
        clig, in lookup order: [{first glyph: [(other glyphs, ligature glyph), longest first]}]."""
        if "GSUB" not in ft:
            return []
        tbl = ft["GSUB"].table
        if not tbl.FeatureList or not tbl.LookupList:
            return []
        idx = sorted({li for fr in tbl.FeatureList.FeatureRecord if fr.FeatureTag in ("ccmp", "liga", "rlig", "clig")
                      for li in fr.Feature.LookupListIndex})
        out = []
        for li in idx:
            lk = tbl.LookupList.Lookup[li]
            m = {}
            for sub in lk.SubTable:
                typ = lk.LookupType
                if typ == 7:
                    typ, sub = sub.ExtensionLookupType, sub.ExtSubTable
                if typ != 4:
                    continue
                for first, ligs in sub.ligatures.items():
                    for lg in ligs:
                        m.setdefault(first, []).append((tuple(lg.Component), lg.LigGlyph))
            if m:
                for v in m.values():
                    v.sort(key=lambda x: -len(x[0]))
                out.append(m)
        return out

    def shape(self, cluster):
        """The glyph names the font draws a cluster with (one, when it has the joined emoji), or None when it
        lacks one of its characters."""
        names = []
        for ch in cluster:
            g = self.cmap.get(ord(ch))
            if g is None:
                if ch in JOINERS:
                    continue                    # (an emoji mark or joiner the font doesn't list is just left out)
                return None
            names.append(g)
        for m in self.ligs:
            out, i = [], 0
            while i < len(names):
                for comp, lig in m.get(names[i], ()):
                    if tuple(names[i + 1:i + 1 + len(comp)]) == comp:
                        out.append(lig)
                        i += 1 + len(comp)
                        break
                else:
                    out.append(names[i])
                    i += 1
            names = out
        return names

    def _prepared(self):
        """The font's private copy, where shape n is also the character PUA + n (made once, then cached)."""
        from fontTools.ttLib import TTFont
        from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
        cdir = os.path.join(appdata_dir(), "fontcache")
        os.makedirs(cdir, exist_ok=True)
        out = os.path.join(cdir, f"{self.key}-emoji.ttf")
        if os.path.exists(out):
            return out
        ft = TTFont(self.path, fontNumber=self.index, lazy=True)
        cm = ft["cmap"]
        t12 = next((t for t in cm.tables if t.platformID == 3 and t.platEncID == 10), None)
        if t12 is None:
            t12 = CmapSubtable.newSubtable(12)
            t12.platformID, t12.platEncID, t12.language = 3, 10, 0
            t12.cmap = dict(ft.getBestCmap() or {})
            cm.tables.append(t12)
        for n, name in enumerate(ft.getGlyphOrder()):
            t12.cmap[PUA + n] = name
        tmp = out + f".{os.getpid()}.tmp"
        ft.save(tmp)
        os.replace(tmp, out)
        return out

    def _font(self):
        if self._pil is None:
            from PIL import ImageFont
            path = self._prepared()
            for px in (109, 160, 136, 128, 96, 64, 48, 40, 32):    # (bitmap fonts only have some sizes)
                try:
                    self._pil = ImageFont.truetype(path, px, layout_engine=ImageFont.Layout.BASIC)
                    self._px = px
                    break
                except OSError:
                    continue
            if self._pil is None:
                raise OSError("no size of this font can be drawn")
        return self._pil

    def picture(self, cluster):
        """(png path, width, height, drop) for a cluster, in ems (drop: how far it reaches below the line), or
        None when the font can't draw it."""
        with _LOCK:
            if cluster in self._made:
                return self._made[cluster]
            res = None
            try:
                res = self._picture(cluster)
            except Exception:
                res = None
            self._made[cluster] = res
            return res

    def _picture(self, cluster):
        names = self.shape(cluster)
        if not names:
            return None
        text = "".join(chr(PUA + self.gid[n]) for n in names if n in self.gid)
        font = self._font()
        px = self._px
        key = hashlib.sha1(f"{self.key}|{px}|{text}".encode("utf-8", "surrogatepass")).hexdigest()[:20]
        cdir = os.path.join(appdata_dir(), "emoji_cache")
        os.makedirs(cdir, exist_ok=True)
        png = os.path.join(cdir, key + ".png")
        meta = png[:-4] + ".txt"
        if os.path.exists(png) and os.path.exists(meta):
            try:
                with open(meta, encoding="ascii") as f:
                    w, h, drop = (float(x) for x in f.read().split())
                return png, w, h, drop
            except (OSError, ValueError):
                pass
        from PIL import Image, ImageDraw
        adv = font.getlength(text)
        pad = px * 2
        im = Image.new("RGBA", (int(adv + 2 * pad), int(px * 4)), (0, 0, 0, 0))
        base = px * 3
        ImageDraw.Draw(im).text((pad, base), text, font=font, anchor="ls", embedded_color=True)
        box = im.getbbox()
        if box is None:
            return None                        # (nothing drawn: a shape this font keeps in a form Pillow can't draw)
        left = min(box[0], pad)
        right = max(box[2], int(round(pad + adv)))
        im = im.crop((left, box[1], right, box[3]))
        tmp = png + f".{os.getpid()}.tmp"
        im.save(tmp, "PNG", optimize=True)
        os.replace(tmp, png)
        w, h, drop = im.width / px, im.height / px, (box[3] - base) / px
        with open(meta, "w", encoding="ascii") as f:
            f.write(f"{w:.4f} {h:.4f} {drop:.4f}")
        return png, w, h, drop


_FONTS = {}


def colour_font(path, index=0, name=""):
    """The ColourFont for a file (kept for the session), or None when it isn't a colour font that works."""
    key = (path, int(index or 0))
    with _LOCK:
        if key not in _FONTS:
            try:
                _FONTS[key] = ColourFont(path, index, name)
            except Exception:
                _FONTS[key] = None
        return _FONTS[key]


def find_colour_font(index, preferred=()):
    """The first colour emoji font that works: preferred (path, index, name) first (e.g. one you listed as a font
    for missing characters), then the system's own, found by file name in a {lower-case name: path} index."""
    for path, i, name in preferred:
        cf = colour_font(path, i, name)
        if cf is not None:
            return cf
    names = {"seguiemj.ttf": "Segoe UI Emoji", "notocoloremoji.ttf": "Noto Color Emoji",
             "notocoloremoji-regular.ttf": "Noto Color Emoji", "applecoloremoji.ttc": "Apple Color Emoji",
             "apple color emoji.ttc": "Apple Color Emoji"}
    for fn in COLOUR_FONT_FILES:
        if fn in index:
            cf = colour_font(index[fn], 0, names.get(fn, ""))
            if cf is not None:
                return cf
    return None


SCALE = 0.92            # a picture's height in the text: 0.92 x its shape's size (so a face is about 1 em tall)


class Plan:
    """How the emoji of one book are drawn: mode (EMOJI_MODES), the colour font (or None) and, for Automatic,
    whether this book's emoji are all pictures (some of them can't be drawn as plain shapes)."""

    def __init__(self, mode, font, pictures_all=False):
        self.mode = mode if mode in EMOJI_MODES else "Automatic"
        self.font = font
        self.pictures_all = pictures_all
        self.used = set()           # clusters drawn as pictures

    def picture_for(self, cluster, covered):
        """(png, w, h, drop) when a cluster is drawn as a picture, else None. covered(ch): a font can draw ch."""
        if self.font is None or self.mode.startswith("One colour") or not is_emoji(cluster):
            return None
        if self.mode == "Automatic" and not self.pictures_all and not needs_picture(cluster, covered):
            return None
        pic = self.font.picture(cluster)
        if pic is not None:
            self.used.add(cluster)
        return pic

    def markup(self, cluster, size, covered):
        pic = self.picture_for(cluster, covered)
        if pic is None:
            return None
        png, w, h, drop = pic
        k = size * SCALE
        src = png.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")
        return f'<img src="{src}" width="{w * k:.2f}" height="{h * k:.2f}" valign="{-drop * k:.2f}"/>'


def needs_picture(cluster, covered):
    """Automatic: an emoji needs a picture when a plain font can't show it whole - a joined emoji, or one no
    font on this computer has."""
    return is_emoji(cluster) and (is_sequence(cluster) or not all(covered(ch) for ch in glyph_text(cluster)))


def book_texts(book, s):
    """Every text of a book that may be printed (for the Automatic emoji choice)."""
    out = [book.title, book.subtitle, book.author, book.credit] + list(book.fic_meta)
    for k in ("title", "subtitle", "author", "credit", "dedication", "note_title", "note_text", "blurb"):
        out.append(s.get(k) or "")

    def blocks(bl):
        for b in bl or []:
            out.append(getattr(b, "text", "") or "")
            out.extend(getattr(b, "lines", None) or [])
    blocks(book.front_blocks)
    blocks(book.fic_summary)
    blocks(book.fic_notes)
    for ch in book.chapters:
        if ch.include:
            out.extend([ch.title, ch.label])
            blocks(ch.blocks)
    for v in (book.matter or {}).values():
        if isinstance(v, dict):
            blocks(v.get("blocks"))
            out.append(v.get("title") or "")
    for e in book.toc or []:
        out.append(e.get("title") or "")
    return [t for t in out if isinstance(t, str) and t]


def plan_for(book, s, font, covered):
    """The Plan for a book: Automatic draws all of its emoji as pictures when any of them needs one (so they all
    look alike), and as before - from fonts - when none does."""
    mode = s.get("emoji_mode") or "Automatic"
    plan = Plan(mode, font)
    if plan.mode == "Automatic" and font is not None and book is not None:
        for t in book_texts(book, s):
            if t.isascii():
                continue
            if any(needs_picture(c, covered) and font.shape(c) for _a, _b, c in clusters(t)):
                plan.pictures_all = True
                break
    return plan
