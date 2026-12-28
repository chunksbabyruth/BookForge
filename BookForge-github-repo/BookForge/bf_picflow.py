"""BookForge picture types on the printed page (3.0, GitHub issue #12): half pages, pictures across two pages, at the top
or the end of a chapter, facing a chapter, beside the text, in front of it or behind it, and frames round every page.

Which type a picture is, is Block.img_place; what the type needs is Block.look (see bf_pictures.TYPES). Pictures "in the
text", "on a page of its own" and "full page" are still made by bf_pdf.picture_flowables, exactly as before 3.0.

How the text goes on while a picture waits for its place: a picture that needs a left-hand page, the top of a page or
more room than this page has left doesn't push the text away (that left a gap). It waits (doc.bf["pics_wait"]), the text
goes on, and it is put in at the start of the next page that suits it. PicFlush at the end of each chapter (or section)
places whatever still waits, so a picture never moves into another chapter and is never lost. No window code here.
"""
import io

from reportlab.lib.colors import Color, HexColor
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Image, PageBreak, Paragraph, Spacer
from reportlab.platypus.flowables import Flowable, ImageAndFlowables

import bf_pictures
from bf_pictures import look, natural_box

GAP = 12                       # points kept free between a placed picture and the text
FLOATING = ("half", "beside", "shape", "spread", "front", "behind")       # placed by BookDoc while the pages are made
NOT_BESIDE = ("scene", "sub", "label", "plabel", "ctitle", "part", "csub", "gsub")     # these never go beside a picture


class BookPicture(Image):
    """ReportLab's picture, without keeping every picture of the book unpacked in memory until the last page is made (a book with 450
    pictures took almost 2 GB): beyond KEEP bytes a picture is unpacked again when it is drawn again."""
    KEEP = 256 * 1024 * 1024
    kept = 0

    def __init__(self, data, width, height):
        self._bytes = data
        Image.__init__(self, io.BytesIO(data), width=width, height=height)

    def draw(self):
        known = getattr(self.__dict__.get("_img"), "_data", None) is not None
        Image.draw(self)
        img = self.__dict__.get("_img")
        size = 2 * len(getattr(img, "_data", None) or b"")           # (unpacked by Pillow, and again for the PDF)
        if known or not size:
            return
        if BookPicture.kept + size <= self.KEEP:
            BookPicture.kept += size
        else:
            self.__dict__.pop("_img", None)
            bf_pictures.let_go(img)
            self._file = io.BytesIO(self._bytes)


def uses_types(chapters):
    """Does a chapter have a picture of one of 3.0's types? (Otherwise nothing here takes part in the making.)"""
    return any(b.kind == "image" and b.image and b.img_place in bf_pictures.NEW_TYPES for c in chapters for b in c.blocks)


def pixels(b):
    return ImageReader(io.BytesIO(bf_pictures.print_still(b.image))).getSize()


def draw_words(canv, doc, b, x, y, w, h):
    """The words printed on a picture, inside its box; made smaller when they don't fit it."""
    text = str(look(b, "words") or "").strip()
    make = getattr(doc, "pic_words", None)
    if not text or make is None:
        return
    size = look(b, "words_size")
    while True:
        p = make(text, size, look(b, "words_color"))
        _w, ph = p.wrap(w * 0.84, h)
        if ph <= h * 0.84 or size <= 6:
            break
        size = max(6, size * 0.92)
    pad = max(8, h * 0.07)
    by = {"top": y + h - pad - ph, "middle": y + (h - ph) / 2}.get(look(b, "words_at"), y + pad)
    back = look(b, "words_back")
    canv.saveState()
    path = canv.beginPath()
    path.rect(x, y, w, h)
    canv.clipPath(path, stroke=0, fill=0)
    if back in ("dark", "light"):
        canv.setFillColor(Color(0, 0, 0, alpha=0.5) if back == "dark" else Color(1, 1, 1, alpha=0.65))
        canv.rect(x, by - 8, w, ph + 16, stroke=0, fill=1)
    p.drawOn(canv, x + w * 0.08, by)
    canv.restoreState()


def draw_cropped(canv, b, iw, ih, x, y, w, h, inches=None):
    """The picture filling the box, its edges trimmed."""
    bx, by, bw, bh = bf_pictures.fit_box(iw, ih, x, y, w, h, fill=True)
    canv.saveState()
    path = canv.beginPath()
    path.rect(x, y, w, h)
    canv.clipPath(path, stroke=0, fill=0)
    bf_pictures.draw(canv, bf_pictures.finish(b, inches or max(bw, bh) / 72), bx, by, bw, bh)
    canv.restoreState()


class SpreadHalf(Flowable):
    """One half of a picture across two pages. Like PagePicture it takes the whole page. fold (inches): the strip next
    to the fold that a glued spine hides; each page then goes on with the picture into that strip, so what is hidden is
    printed twice and nothing of the picture is lost."""

    def __init__(self, b, left):
        Flowable.__init__(self)
        self.b, self.left = b, left

    def wrap(self, aw, ah):
        self.aw, self.ah = aw, ah
        return aw, ah - 0.5 if ah > 20 else 1e5              # (never on the last half point of the other half's page)

    def split(self, aw, ah):
        return []

    def drawOn(self, canv, x, y, _sW=0):
        doc, p = canv._doctemplate, canv.getPageNumber()
        W, H = doc.pagesize
        iw, ih = pixels(self.b)
        fold = look(self.b, "fold") * 72
        see = W - fold                                       # what shows of each page
        w, h = natural_box(self.b, iw, ih, W, H, W, H)
        x0 = (see - w / 2) if self.left else (fold - w / 2)  # the picture's middle is where the visible parts meet
        canv.saveState()
        path = canv.beginPath()
        path.rect(0, 0, W, H)
        canv.clipPath(path, stroke=0, fill=0)
        bf_pictures.draw(canv, bf_pictures.finish(self.b, max(w, h) / 72), x0, (H - h) / 2, w, h)
        canv.restoreState()
        if doc.places is not None:                           # (3.1.0, the live page: what shows of it on this page)
            a, z, lo, hi = max(0.0, x0), min(W, x0 + w), max(0.0, (H - h) / 2), min(H, (H + h) / 2)
            doc.places.append((p, a, lo, z - a, hi - lo, ("pic", self.b)))
        if not self.left:
            draw_words(canv, doc, self.b, fold, 0, see, H)
        doc.bf.setdefault("fullpage", {})[p] = True
        doc.bf["content"][p] = True
        if doc.zone_fn is not None:                          # (as PagePicture: see EndPicturePage)
            doc._zone_drop_number(p)
            doc._bf_pic_page = p
        if self.left:
            doc.bf.setdefault("spreads", []).append(p)


class PlacedPicture(Flowable):
    """A picture at the top of a page (half page), in the text's flow: it takes the room it needs, the text goes on
    below it. edge: to the page's edges (it reaches above the text area, so it takes less room inside it)."""

    def __init__(self, b, w, h, room, edge):
        Flowable.__init__(self)
        self.b, self.w, self.h, self.room, self.edge = b, w, h, room, edge

    def wrap(self, aw, ah):
        self.aw = aw
        return aw, self.room

    def drawOn(self, canv, x, y, _sW=0):
        doc, p = canv._doctemplate, canv.getPageNumber()
        W, H = doc.pagesize
        iw, ih = pixels(self.b)
        if self.edge:
            box = (0, H - self.h, W, self.h)
            doc.bf.setdefault("top_pic", {})[p] = True
        else:
            bx = {"left": x, "right": x + self.aw - self.w}.get(self.b.align, x + (self.aw - self.w) / 2)
            box = (bx, y + self.room - self.h, self.w, self.h)
        draw_cropped(canv, self.b, iw, ih, *box)
        draw_words(canv, doc, self.b, *box)
        band(doc, p, box, self.b)


class OpeningPicture(Flowable):
    """A picture at the top of a chapter's first page, to the page's edges, under everything else on the page; the
    chapter's title starts below it (room = how far down the text area that is)."""

    def __init__(self, b, room):
        Flowable.__init__(self)
        self.b, self.room = b, room

    def wrap(self, aw, ah):
        return aw, min(self.room, ah)

    def split(self, aw, ah):
        return []

    def drawOn(self, canv, x, y, _sW=0):
        doc, p = canv._doctemplate, canv.getPageNumber()
        doc.bf.setdefault("pics_behind", {}).setdefault(p, []).append(("opening", self.b))
        doc.bf.setdefault("top_pic", {})[p] = True
        doc.bf["content"][p] = True


class TailPicture(Flowable):
    """A picture at the end of a chapter, below its last line: smaller when only that keeps it on the page (never below
    half its size), otherwise on the next page."""

    def __init__(self, b, w, h):
        Flowable.__init__(self)
        self.b, self.w, self.h = b, w, h

    def wrap(self, aw, ah):
        self.aw, room = aw, ah - 18
        self.k = 1.0 if room >= self.h or room < self.h * 0.5 else room / self.h
        return aw, self.h * self.k + 18

    def split(self, aw, ah):
        return []

    def drawOn(self, canv, x, y, _sW=0):
        doc, p = canv._doctemplate, canv.getPageNumber()
        w, h = self.w * self.k, self.h * self.k
        bx = {"left": x, "right": x + self.aw - w}.get(self.b.align, x + (self.aw - w) / 2)
        bf_pictures.draw(canv, bf_pictures.finish(self.b, max(w, h) / 72), bx, y, w, h)
        band(doc, p, (bx, y, w, h), self.b)


class PicHere(Flowable):
    """Where a picture that BookDoc places stands in the text (see FLOATING). It never prints anything itself: place()
    takes it out of the story before it gets that far."""

    def __init__(self, b):
        Flowable.__init__(self)
        self.b, self.kind = b, b.img_place

    def wrap(self, aw, ah):
        return 0, 0

    def draw(self):
        lost = self.canv._doctemplate.bf.setdefault("pics_lost", [])      # (can't happen; said if it ever did)
        lost.append(self.b.image_name)


class PicFlush(Flowable):
    """The end of a chapter: pictures still waiting are placed here."""

    def wrap(self, aw, ah):
        return 0, 0

    def draw(self):
        pass


def band(doc, p, box, b=None):
    """This page has a picture here (Book flow: "Number on a picture"; and the page isn't empty)."""
    x, y, w, h = box
    if doc.places is not None and b is not None:         # (the live page)
        doc.places.append((p, x, y, w, h, ("pic", b)))
    doc.bf["content"][p] = True
    doc.bf.setdefault("flow_pics", {}).setdefault(p, []).append((x, y, x + w, y + h, "picture"))


def ornament(b, fw, fh):
    """A small picture on a line of its own, like a section break's mark."""
    iw, ih = pixels(b)
    w, h = natural_box(b, iw, ih, fw, fh, fw, fh)
    img = BookPicture(bf_pictures.finish(b, max(w, h) / 72), w, h)
    img.hAlign = {"left": "LEFT", "right": "RIGHT"}.get(b.align, "CENTER")
    img.spaceBefore, img.spaceAfter = 9, 11
    img._bf_b = b
    return img


def plain(b, fw, fh, W, H):
    """The picture as an ordinary one in the text (where its own type can't be used)."""
    iw, ih = pixels(b)
    w, h = natural_box(b, iw, ih, fw, fh, W, H)
    k = min(1.0, fw / w, (fh - GAP * 2) / h)
    img = BookPicture(bf_pictures.finish(b, max(w, h) * k / 72), w * k, h * k)
    side = look(b, "side") if b.img_place in ("beside", "shape") else b.align
    img.hAlign = {"left": "LEFT", "right": "RIGHT"}.get(side, "CENTER")
    from bf_pdf import Gap, noted
    noted(img, ("pic", b))                               # (3.1.0: the live page knows this one too)
    return [Spacer(1, 6), img, Gap(1, 8)]


# ---- placed while the pages are made: BookDoc calls these (only when the book uses the types: doc.pics_on)

def page_starts(doc, p, story):
    """Page p is about to begin: a waiting picture that suits it is put first in the story."""
    waiting = doc.bf.get("pics_wait")
    from bf_pdf import PagePicture
    if not waiting or not story or isinstance(story[0], (SpreadHalf, PagePicture)):
        return                                               # (the page is already another picture's)
    first = waiting[0]
    for f in story[:4]:
        not_yet_tried(doc, f)
    if first.kind == "spread":
        if p % 2 == 0:
            waiting.pop(0)
            story[0:0] = spread(doc, first.b)
            return
        first = next((w for w in waiting if w.kind != "spread"), None)     # (the others needn't wait for it)
        if first is None:
            return
    waiting.remove(first)
    story.insert(0, first)


def not_yet_tried(doc, f):
    """f was moved to this page because it didn't fit the last one, but a picture goes on the page first: it may have to
    move once more (ReportLab stops with an error when something is moved twice)."""
    if "_postponed" in getattr(f, "__dict__", {}):
        del f._postponed
        edits = getattr(getattr(doc, "_multiBuildEdits", None), "__self__", None)
        for i in range(len(edits or ()) - 1, -1, -1):
            if edits[i][0] is delattr and edits[i][1] is f:
                del edits[i]
                break


def spread(doc, b):
    out = [SpreadHalf(b, True), SpreadHalf(b, False)]
    if doc.zone_fn is not None:                              # (text flowing around numbers: as for PagePicture)
        from bf_pdf import EndPicturePage
        out = [out[0], EndPicturePage(), out[1], EndPicturePage()]
    return out


def place(doc, flowables):
    """The next flowables are about to be placed: deal with a picture among them that BookDoc places itself (the next
    one, or the one a heading is kept with). True = something was done; look again at what comes next now."""
    fr = getattr(doc, "frame", None)
    if fr is None or not flowables:
        return False
    k = 0
    while k < min(6, len(flowables)) and isinstance(flowables[k], Flowable) and \
            not isinstance(flowables[k], (PicHere, PicFlush)) and flowables[k].getKeepWithNext():
        k += 1
    if k >= len(flowables):
        return False
    f = flowables[k]
    p = doc.page
    if isinstance(f, PicFlush):
        if k:
            return False
        waiting = doc.bf.get("pics_wait")
        if not waiting:
            del flowables[0]
            return True
        w = next((x for x in waiting if x.kind != "spread"), None)
        if w is not None and room_for(doc, w.b, 0)[0]:
            waiting.remove(w)
            flowables.insert(0, w)
        elif w is None and not doc.bf["content"].get(p) and p % 2:
            doc.bf.setdefault("planned", {})[p] = "spread"   # the text ended on a left-hand page: this one is blank
            flowables.insert(0, PageBreak())
        else:
            flowables.insert(0, PageBreak())
        return True
    if not isinstance(f, PicHere):
        return False
    b = f.b
    if f.kind in ("front", "behind"):
        if not k and fr._y - fr._y1p < doc.pic_lead and not fr._atTop:
            doc.handle_frameEnd()                            # (no line fits here any more: it belongs to the next page)
            return True
        del flowables[k]
        doc.bf.setdefault("pics_" + f.kind, {}).setdefault(p, []).append((f.kind, b))
        doc.bf["content"][p] = True
        return True
    if doc.zone_fn is not None and f.kind in ("beside", "shape", "half"):       # (the text already flows around the numbers)
        flowables[k:k + 1] = plain(b, *doc.pic_area, *doc.pagesize)
        return True
    waiting = doc.bf.setdefault("pics_wait", [])
    if f.kind == "spread":
        del flowables[k]
        if not k and p % 2 == 0 and fr._atTop and not doc.bf["content"].get(p):
            flowables[0:0] = spread(doc, b)
        else:
            waiting.append(f)
        return True
    above = 0
    if k:
        from bf_pdf import _block_height
        above = _block_height(flowables[:k], fr._aW, fr._aH) + (flowables[0].getSpaceBefore() or 0)
    if f.kind == "half":
        ok, w, h, need = room_for(doc, b, above)
        if not ok:
            del flowables[k]
            waiting.append(f)
            return True
        del flowables[k]
        edge = bool(look(b, "edge"))
        if look(b, "at") == "bottom":
            bottom = fr._y1p
            if not hasattr(fr, "_bf_fn_geom"):               # (put back when the next page begins, as for footnotes)
                fr._bf_fn_geom = (fr._y1, fr._height)
            fr._y1, fr._height = fr._y1 + need, fr._height - need
            fr._geom()
            W, _H = doc.pagesize
            x = fr._x1 + fr._leftPadding
            box = (0, 0, W, h) if edge else \
                ({"left": x, "right": x + fr._aW - w}.get(b.align, x + (fr._aW - w) / 2), bottom, w, h)
            iw, ih = pixels(b)
            draw_cropped(doc.canv, b, iw, ih, *box)
            draw_words(doc.canv, doc, b, *box)
            band(doc, p, box, b)
            if edge:
                doc.bf.setdefault("bottom_pic", {})[p] = True
        else:
            flowables.insert(0, PlacedPicture(b, w, h, need, edge))
        return True
    # ---- text beside it
    nxt = flowables[k + 1] if k + 1 < len(flowables) else None
    if isinstance(nxt, ImageAndFlowables):                   # (a drop cap's paragraph first: it has its own picture)
        flowables[k], flowables[k + 1] = nxt, f
        return True
    ok, w, h, _need = room_for(doc, b, above)
    if not ok:
        del flowables[k]
        waiting.append(f)
        return True
    side = look(b, "side")
    if side in ("outside", "inside"):
        side = "right" if (p % 2 == 1) == (side == "outside") else "left"
    gap = look(b, "gap")
    narrow = fr._aW - w - gap
    took, kept, tall, j = [], [], 0.0, k + 1
    from bf_pdf import FootnoteRef, Gap, TextBeside
    while j < len(flowables) and tall < h + 4:
        g = flowables[j]
        if isinstance(g, FootnoteRef):
            kept.append(g)                                   # (its notes: after the text they belong to)
        elif isinstance(g, (Gap, Spacer)) and took:
            took.append(g)
            tall += g.height
        elif isinstance(g, Paragraph) and not g.getKeepWithNext() and g.style.name.split("_")[0] not in NOT_BESIDE:
            took.append(g)
            tall += g.wrap(narrow, 1e6)[1] + (g.getSpaceAfter() or 0)
        else:
            break
        j += 1
    while took and not isinstance(took[-1], Paragraph):
        took.pop()
        j -= 1
    if not took:
        flowables[k:k + 1] = plain(b, fr._aW, doc.pic_area[1], *doc.pagesize)
        return True
    if f.kind == "shape":
        got = round_shape(doc, b, took, w, h, side, gap)
        if got is not None:
            flowables[k:j] = got + kept
            doc.bf.setdefault("beside", []).append(p)
            return False
    img = BookPicture(bf_pictures.finish(b, max(w, h) / 72), w, h)
    if doc.places is not None:
        from bf_pdf import noted
        noted(img, ("pic", b))
    flowables[k:j] = [TextBeside(img, took, imageSide=side, imageTopPadding=doc.pic_lead * 0.2,
                                        imageBottomPadding=2, imageLeftPadding=gap if side == "right" else 0,
                                        imageRightPadding=gap if side == "left" else 0)] + kept
    doc.bf.setdefault("beside", []).append(p)
    return False


class ShapeText(Flowable):
    """(3.0) A picture with the words beside it set line by line along its own shape. lines: [(paragraph of one line, x, y from
    the top, width)], worked out by round_shape."""

    def __init__(self, b, w, h, right, lines, height, lead):
        Flowable.__init__(self)
        self.b, self.w, self.h, self.right, self.lines, self.height, self.lead = b, w, h, right, lines, height, lead

    def wrap(self, aw, ah):
        self.aw = aw
        return aw, self.height

    def drawOn(self, canv, x, y, _sW=0):
        doc, p = canv._doctemplate, canv.getPageNumber()
        top = y + self.height
        px = x + self.aw - self.w if self.right else x
        py = top - self.lead * 0.2 - self.h
        bf_pictures.draw(canv, bf_pictures.finish(self.b, max(self.w, self.h) / 72), px, py, self.w, self.h)
        band(doc, p, (px, py, self.w, self.h), self.b)
        for q, lx, ly, lw in self.lines:
            h = q.wrap(lw, 1e6)[1]
            q.drawOn(canv, x + lx, top - ly - h)


def round_shape(doc, b, took, w, h, side, gap):
    """The paragraphs `took` set round the picture's shape: [ShapeText, what goes on below it], or None (writing that is set
    another way - Chinese, Japanese, right to left, lines of different heights -: beside its box instead)."""
    from bf_pdf import BookParagraph, _break_word
    from copy import deepcopy
    fr = doc.frame
    aw, right, up = fr._aW, side == "right", doc.pic_lead * 0.2
    rows = 80
    shape = bf_pictures.outline(b, rows)
    if not any(shape):
        return None

    def free(y0, y1):
        """(x, width) of the line between these heights (from the top)."""
        a, z = int((y0 - up - gap * 0.5) / h * rows), int((y1 - up + gap * 0.5) / h * rows) + 1
        seen = [r for r in shape[max(0, a):max(0, min(rows, z))] if r]
        if y0 >= up + h + gap * 0.5 or not seen:
            return 0.0, aw
        if right:
            x = aw - w + w * min(r[0] for r in seen) - gap
            return 0.0, max(x, 0.0)
        x = w * max(r[1] for r in seen) + gap
        return x, max(0.0, aw - x)
    lines, y, below, after = [], 0.0, [], 0.0
    end = up + h + gap * 0.5
    for g in took:
        if below or y >= end:
            below.append(g)
            continue
        if not isinstance(g, Paragraph):
            after = max(after, g.height)
            continue
        st = g.style
        if st.wordWrap in ("CJK", "RTL", "LTR") or getattr(g, "autoLeading", getattr(st, "autoLeading", "")) not in ("", "off", None) \
                or g.bulletText:
            return None
        if lines:
            y += max(after, g.getSpaceBefore() or 0)
        lead = st.leading
        n = max(1, int((end - y) / lead) + 1)
        spots = [free(y + i * lead, y + (i + 1) * lead) for i in range(n)]
        least = 60.0
        widths = [z[1] - st.leftIndent - st.rightIndent - (st.firstLineIndent if not i else 0) for i, z in enumerate(spots)]
        if min(widths) < least:                                  # (3.1.0: a wide first-line indent counts too - an empty line stopped the book)
            return None                                          # (hardly a word fits there: beside its box)
        widths.append(aw - st.leftIndent - st.rightIndent)
        bl = g.breakLines(widths)
        func = g._get_split_blParaFunc()
        total = len(bl.lines)
        if any(not (ln[1] if isinstance(ln, tuple) else ln.words) for ln in bl.lines):
            return None                                          # (a line without a word: it can't be a paragraph of its own)
        flat = {}

        def one(a, z, rest=False):
            """Lines a to z as a paragraph of their own (rest: the ones that go on below the picture)."""
            key = (not a, rest)
            if key not in flat:
                s2 = deepcopy(st)
                s2.spaceBefore, s2.spaceAfter = 0, st.spaceAfter if rest else 0
                s2.firstLineIndent = st.firstLineIndent if not a else 0
                flat[key] = s2
            frags = func(bl, a, z)
            if frags and _break_word(frags[0]):
                frags = frags[1:]
            q = BookParagraph(None, flat[key], bulletText=None, frags=frags)
            if not rest:
                q.allowWidows = q.allowOrphans = 1
            if z < total:
                ln = bl.lines[z - 1]
                q._JustifyLast = not getattr(ln, "lineBreak", False)
            if g._bf_at is not None:
                q._bf_at = g._bf_at
            return q
        used = min(total, n)
        for i in range(used):
            q = one(i, i + 1)
            x, wide = spots[i]
            lines.append((q, x, y, wide + 0.01))
            y += lead
        after = g.getSpaceAfter() or 0
        if total > used:
            below.append(one(used, total, True))
            after = 0.0
    if not lines:
        return None
    block = ShapeText(b, w, h, right, lines, max(up + h, y), doc.pic_lead)
    block.spaceAfter = after                                     # (0: the last paragraph goes on below)
    return [block] + below


def room_for(doc, b, above):
    """(does it go on this page here, width, height, room it takes) for a half page or a picture beside text."""
    fr = doc.frame
    fw, fh = doc.pic_area
    W, H = doc.pagesize
    iw, ih = pixels(b)
    w, h = natural_box(b, iw, ih, fw, fh, W, H)
    left = fr._y - fr._y1p - above
    if b.img_place in ("beside", "shape"):
        need = h + doc.pic_lead * (0.2 if b.img_place == "beside" else 1.2) + 3
        return (fr._atTop and not above) or need <= left, w, h, need
    if look(b, "edge"):
        h = H / 2
        need = h + GAP - (fr._y1p if look(b, "at") == "bottom" else H - (fr._y1p + fr._aH))
    else:
        need = h + GAP
    if fr._atTop and not above:
        return True, w, h, need
    if look(b, "at") == "bottom":
        return need + 3 * doc.pic_lead <= left, w, h, need
    return False, w, h, need                                 # (the top half: only at the top of a page)


def draw_layer(canv, doc, p, layer):
    """The pictures of page p behind its text (layer "behind") or in front of it ("front")."""
    W, H = doc.pagesize
    if layer == "behind" and not doc.bf.get("top_pic", {}).get(p):
        fb = page_frame(doc, p)
        if fb is not None:
            draw_frame(canv, fb, W, H)
            d = look(fb, "inset") * 72
            if doc.places is not None and W - 2 * d > 0 and H - 2 * d > 0:       # (3.1.0, the live page)
                doc.places.append((p, d, d, W - 2 * d, H - 2 * d, ("pic", fb)))
    for kind, b in doc.bf.get("pics_" + layer, {}).get(p, []):
        iw, ih = pixels(b)
        w, h = natural_box(b, iw, ih, *doc.pic_area, W, H)
        if kind == "opening":
            h = H * look(b, "height") / 100
            draw_cropped(canv, b, iw, ih, 0, H - h, W, h)
            draw_words(canv, doc, b, 0, H - h, W, h)
            if doc.places is not None:
                doc.places.append((p, 0, H - h, W, h, ("pic", b)))
            continue
        x, top = W * look(b, "x") / 100, H - H * look(b, "y") / 100
        bf_pictures.draw(canv, bf_pictures.finish(b, max(w, h) / 72), x, top - h, w, h)
        if doc.places is not None:
            doc.places.append((p, x, top - h, w, h, ("pic", b)))
        if kind == "front":
            pg = doc.bf.get("flow_pg", {}).get(p)
            if pg and x < pg[2] + pg[3] and x + w > pg[2] and top - h < pg[0] and top > pg[1] + 1:
                items = doc.bf.setdefault("flow_items", {}).setdefault(p, [])
                if ("over_text", "picture") not in items:
                    items.append(("over_text", "picture"))
                doc.bf.setdefault("front_over", set()).add(p)


def page_frame(doc, p):
    """The frame picture for page p, or None: the pages of the chapters that have something printed on them, not the
    ones a picture has to itself."""
    if not doc.pic_frames or not doc.bf["content"].get(p) or doc.bf.get("fullpage", {}).get(p) or \
            doc.bf.get("plate", {}).get(p) or doc.bf["userblank"].get(p):
        return None
    bs = doc.bf.get("body_start")
    if not bs or p < bs:
        return None
    uid = doc.bf.get("cur_uid")
    own = [b for u, b in doc.pic_frames if u == uid and look(b, "scope") == "chapter"]
    every = [b for _u, b in doc.pic_frames if look(b, "scope") != "chapter"]
    return (own or every or [None])[-1]


def draw_frame(canv, b, W, H):
    d = look(b, "inset") * 72
    w, h = W - 2 * d, H - 2 * d
    if w < 36 or h < 36:
        return
    art = look(b, "art")
    if not art:                                              # the picture itself, stretched to the page's shape
        bf_pictures.draw(canv, bf_pictures.finish(b, max(w, h) / 72), d, d, w, h)
        return
    canv.saveState()
    canv.setStrokeColor(HexColor(look(b, "line_color")))
    if look(b, "pale"):
        canv.setStrokeAlpha(1 - look(b, "pale") / 100)
    for it in bf_pictures.frame_art(art, w, h):
        canv.setLineWidth(it[-1])
        if it[0] == "line":
            canv.line(d + it[1], d + it[2], d + it[3], d + it[4])
        else:
            canv.arc(d + it[1], d + it[2], d + it[3], d + it[4], it[5], it[6])
    canv.restoreState()


def report(doc, chapters, log):
    """Says what the last pass did with the pictures, in plain words."""
    bf = doc.bf
    ps = sorted(bf.get("spreads", ()))
    if ps:
        shown = ", ".join(f"{p}-{p + 1}" for p in ps[:12]) + (", \u2026" if len(ps) > 12 else "")
        log(f"Pictures: {len(ps)} across two pages (pages: {shown}).")
        if any(b.img_place == "spread" and not look(b, "fold") for c in chapters for b in c.blocks if b.kind == "image"):
            log("Pictures: a glued spine hides a strip in the middle of a picture across two pages. If yours does, open "
                "the picture's settings and leave room at the fold.")
    over = sorted(bf.get("front_over", ()))
    if over:
        shown = ", ".join(map(str, over[:12])) + (", \u2026" if len(over) > 12 else "")
        log(f"WARNING: a picture in front of the text may cover words (pages: {shown}). Check these pages in the "
            f"preview.")
    if bf.get("pics_lost") or bf.get("pics_wait"):
        log("WARNING: a picture couldn't be placed on its page and was left out. Give it another place in its settings "
            "(Book Editor).")
