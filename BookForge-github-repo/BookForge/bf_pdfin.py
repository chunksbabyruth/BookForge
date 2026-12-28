"""BookForge PDF input. No window code here.

Two ways to use a PDF as the source of a book:

* "Keep the pages as they are": the PDF's own pages are printed and arranged for binding. copy_pages()
  makes a clean copy with every page the same size and the right way up (pages that are turned, cropped
  or a different size are fitted, never stretched), which the preview, imposition and cover all use.
* "Rebuild as an editable book": pdf_events() reads the text (with bold/italic, sizes, headings and
  pictures) into the same events the EPUB/Word readers produce, so the book can be edited, restyled and
  typeset like any other source. This is a best-effort reconstruction: PDFs store positioned lines, not
  paragraphs, so the result should be checked in the Chapters and Edit steps.
"""
import io
import os
import math
import re
import threading
from collections import Counter

class PdfProblem(ValueError):
    pass


# --------------------------------------------------------------------------- the PDF engine and threads
# pdfium must never be used by two threads at once: the preview window draws its pages in the window's thread
# while a PDF source may be read in the background, and two at once can crash BookForge. Every use of pdfium goes
# through this lock, a page at a time, so the window waits for one page at most. Pictures are copied out of
# pdfium's bitmaps and the bitmaps / pages closed while the lock is held, so nothing of pdfium is freed later in
# another thread.
PDFIUM_LOCK = threading.RLock()


def _one_at_a_time(n):
    """range(n), holding PDFIUM_LOCK while the loop body runs for each item (released between items)."""
    for i in range(n):
        with PDFIUM_LOCK:
            yield i


def open_pdf(path):
    """A pypdfium2 document for drawing pages (see render_page); close it with close_pdf."""
    import pypdfium2 as pdfium
    with PDFIUM_LOCK:
        return pdfium.PdfDocument(path)


def close_pdf(doc):
    with PDFIUM_LOCK:
        doc.close()


def page_count(doc):
    with PDFIUM_LOCK:
        return len(doc)


def render_page(doc, index, scale, **kw):
    """Page `index` drawn as a PIL image: (image, (width, height) in points as shown, rotation). `scale` is a
    number or a function of (width, height) giving one."""
    with PDFIUM_LOCK:
        page = doc[index]
        try:
            pw, ph = page.get_size()
            rotation = page.get_rotation()
            if rotation in (90, 270):
                pw, ph = ph, pw
            k = scale(pw, ph) if callable(scale) else scale
            bm = page.render(scale=k, **kw)
            img = bm.to_pil().copy()                  # (the copy owns its pixels: the bitmap is freed here)
            del bm
        finally:
            page.close()
        return img, (pw, ph), rotation


# --------------------------------------------------------------------------- opening
def _open(path):
    import pypdfium2 as pdfium
    try:
        with PDFIUM_LOCK:
            return pdfium.PdfDocument(path)
    except Exception as e:                                   # pdfium's own messages are technical
        msg = str(e).lower()
        if "password" in msg:
            raise PdfProblem("This PDF is password-protected. Open it in a PDF reader, save a copy without "
                             "the password, and use that copy.") from e
        raise PdfProblem(f"This PDF can't be read - it may be damaged or not really a PDF ({str(e).rstrip('.')}).") from e


def pdf_meta(path):
    """{"title", "author", "pages"} from the PDF (title falls back to the file name)."""
    doc = _open(path)
    with PDFIUM_LOCK:
        try:
            md = doc.get_metadata_dict(skip_empty=True)
            n = len(doc)
        finally:
            doc.close()
    title = (md.get("Title") or "").strip()
    if not title or title.lower() in ("untitled", "microsoft word") or title.lower().endswith((".doc", ".docx", ".pdf")):
        title = os.path.splitext(os.path.basename(path))[0]
        return {"title": title, "author": (md.get("Author") or "").strip(), "pages": n, "title_is_file": title}
    return {"title": title, "author": (md.get("Author") or "").strip(), "pages": n}


# --------------------------------------------------------------------------- keep the pages as they are
def _visible_box(page):
    """The part of the page a reader shows: the crop box inside the media box (in PDF units)."""
    mb, cb = page.mediabox, page.cropbox
    l, b = max(float(mb.left), float(cb.left)), max(float(mb.bottom), float(cb.bottom))
    r, t = min(float(mb.right), float(cb.right)), min(float(mb.top), float(cb.top))
    if r - l < 1 or t - b < 1:
        l, b, r, t = float(mb.left), float(mb.bottom), float(mb.right), float(mb.top)
    return l, b, r, t


def copy_pages(path, out_path, log=print):
    """Copy the PDF's pages into out_path, all one size and upright. Returns (pages, (width, height)) in
    points. The size is the one most pages have; other pages are scaled to fit it (keeping their shape)
    and centred. Nothing on the pages is changed."""
    from pypdf import PdfReader, PdfWriter, Transformation
    from pypdf.generic import RectangleObject
    try:
        reader = PdfReader(path)
        if reader.is_encrypted:
            try:
                if not reader.decrypt(""):
                    raise PdfProblem("This PDF is password-protected. Open it in a PDF reader, save a copy "
                                     "without the password, and use that copy.")
            except PdfProblem:
                raise
            except Exception as e:
                raise PdfProblem("This PDF is encrypted in a way BookForge can't open. Save a copy without "
                                 "protection from a PDF reader and use that.") from e
        pages = list(reader.pages)
    except PdfProblem:
        raise
    except Exception as e:
        raise PdfProblem(f"This PDF can't be read - it may be damaged ({type(e).__name__}).") from e
    if not pages:
        raise PdfProblem("This PDF has no pages.")
    shapes = []
    for p in pages:
        l, b, r, t = _visible_box(p)
        w, h = r - l, t - b
        if (p.rotation or 0) % 180:
            w, h = h, w
        shapes.append((w, h))
    W, H = Counter((round(w), round(h)) for w, h in shapes).most_common(1)[0][0]
    W, H = float(W), float(H)
    plain = all(abs(w - W) < 1 and abs(h - H) < 1 for w, h in shapes) and \
        all(not (p.rotation or 0) % 360 for p in pages) and \
        all(abs(_visible_box(p)[0]) < 0.01 and abs(_visible_box(p)[1]) < 0.01 and
            [round(float(v), 2) for v in p.mediabox] == [round(float(v), 2) for v in p.cropbox] for p in pages)
    writer = PdfWriter()
    refit = 0
    for i, p in enumerate(pages):
        if plain:
            writer.add_page(p)
            continue
        if (p.rotation or 0) % 360:
            # the page's turn becomes part of its content. pypdf 7 only changes the contents of a page that
            # belongs to a writer, so the turn is made on the page's copy in a writer of its own (the same
            # result with pypdf 6, where this used to be done on the read page itself)
            holder = PdfWriter()
            p = holder.add_page(p)
            p.transfer_rotation_to_content()
        l, b, r, t = _visible_box(p)
        p.trimbox = RectangleObject([l, b, r, t])              # merging clips to this, so cropped parts stay hidden
        w, h = r - l, t - b
        k = min(W / w, H / h)
        if abs(w - W) >= 1 or abs(h - H) >= 1:
            refit += 1
        new = writer.add_blank_page(W, H)
        tr = Transformation().translate(-l, -b).scale(k, k).translate((W - w * k) / 2, (H - h * k) / 2)
        new.merge_transformed_page(p, tr, expand=False)
        try:
            new.compress_content_streams()
        except Exception:
            pass
    with open(out_path, "wb") as f:
        writer.write(f)
    if refit:
        log(f"Note: {refit} page(s) were a different size or shape from the rest and were scaled to fit "
            f"{W / 72:.2f} x {H / 72:.2f} in (nothing was stretched).")
    return len(pages), (W, H)


# --------------------------------------------------------------------------- rebuild as an editable book
_TERMINAL = tuple(".!?:;”’\"')]…*")
_ROMAN = re.compile(r"^(?=[ivxlcdm]+$)m{0,3}(cm|cd|d?c{0,3})(xc|xl|l?x{0,3})(ix|iv|v?i{0,3})$", re.I)
_DOTS = "\u2022\u25cf\u25aa\u25a0\u2023\u25e6\u2043\uf0b7\uf0a7\uf076\uf0d8\u00b7"
_HYPHEN_END = re.compile("[-\u00ad\u2010\x02]((?:</[^>]+>)*)$")
_BULLET = re.compile(r"^([" + _DOTS + r"\-\u2013*]|\d{1,3}[.)]|[a-z][.)]|[ivx]{1,4}[.)])\s+\S")
_LEADER = re.compile(r"(\.{3,}|…|\s{2,}|\t)\s*(\d+|[ivxlcdm]+)\s*$", re.I)
# a footnote / endnote marker: a number, *, dagger, double dagger, section, pilcrow, or one small letter (BF-016)
_MARK = re.compile(r"^(\d{1,3}|[*†‡§¶#]{1,3}|[a-z])$")
_MARK_START = re.compile(r"^(\d{1,3}|[*†‡§¶]{1,3})[.)]?\s+(?=\S)")
_HIDDEN_MODES = (3, 7)          # text render modes that draw nothing: invisible (OCR layers), clip only


# --------------------------------------------------------------------------- where objects are on the page (BF-014)
def _compose(outer, inner):
    """The matrix that applies `inner`, then `outer` (PDF matrices as (a, b, c, d, e, f))."""
    a1, b1, c1, d1, e1, f1 = inner
    a2, b2, c2, d2, e2, f2 = outer
    return (a2 * a1 + c2 * b1, b2 * a1 + d2 * b1, a2 * c1 + c2 * d1, b2 * c1 + d2 * d1,
            a2 * e1 + c2 * f1 + e2, b2 * e1 + d2 * f1 + f2)


def _through(m, box):
    """A box (x0, y0, x1, y1) through matrix m: the box around its four corners."""
    a, b, c, d, e, f = m
    pts = [(a * x + c * y + e, b * x + d * y + f) for x in (box[0], box[2]) for y in (box[1], box[3])]
    return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))


def _meet(p, q):
    """The overlap of two boxes, or None."""
    if p is None or q is None:
        return None
    b = (max(p[0], q[0]), max(p[1], q[1]), min(p[2], q[2]), min(p[3], q[3]))
    return b if b[2] > b[0] and b[3] > b[1] else None


def _area(b):
    return 0.0 if b is None else max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])


def _clip_box(obj):
    """The box around an object's clipping path (in the object's own space), or None when it isn't clipped."""
    import ctypes
    import pypdfium2.raw as raw
    try:
        cp = raw.FPDFPageObj_GetClipPath(obj)
        if not cp:
            return None
        box = None
        for i in range(raw.FPDFClipPath_CountPaths(cp)):
            xs, ys = [], []
            for j in range(raw.FPDFClipPath_CountPathSegments(cp, i)):
                seg = raw.FPDFClipPath_GetPathSegment(cp, i, j)
                x, y = ctypes.c_float(), ctypes.c_float()
                if seg and raw.FPDFPathSegment_GetPoint(seg, x, y):
                    xs.append(x.value)
                    ys.append(y.value)
            if xs:
                b = (min(xs), min(ys), max(xs), max(ys))
                box = b if box is None else (_meet(box, b) or (b[0], b[1], b[0], b[1]))
        return box
    except Exception:
        return None


def _page_objects(page):
    """The page's pictures, text objects and drawings with their boxes on the PAGE (pictures inside form
    XObjects are moved by their forms' matrices) and their drawing order: pictures {"obj", "box" (the whole
    picture), "vis" (the part its clipping path lets show), "z"}, texts [(box, hidden, z)], and the number and
    the box of the drawings (lines and shapes) that are bigger than a rule."""
    import pypdfium2.raw as raw
    ident = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
    forms = {0: ident}                       # level -> the matrix from that level's space to the page
    imgs, texts, drawn, dbox = [], [], 0, None
    for z, obj in enumerate(page.get_objects(max_depth=3)):
        lvl = getattr(obj, "level", 0) or 0
        to_page = forms.get(lvl, ident)
        try:
            box = _through(to_page, obj.get_bounds())
        except Exception:
            continue
        if obj.type == 5:                                   # a form XObject: its children are in its space
            try:
                forms[lvl + 1] = _compose(to_page, tuple(obj.get_matrix().get()))
            except Exception:
                forms[lvl + 1] = to_page
        elif obj.type == 3:                                 # a picture
            clip = _clip_box(obj)
            vis = _meet(box, _through(to_page, clip)) if clip is not None else box
            imgs.append({"obj": obj, "box": box, "vis": vis, "z": z})
        elif obj.type == 1:                                 # text
            try:
                hidden = raw.FPDFTextObj_GetTextRenderMode(obj) in _HIDDEN_MODES
            except Exception:
                hidden = False
            texts.append((box, hidden, z))
        elif obj.type == 2 and max(box[2] - box[0], box[3] - box[1]) >= 20 and \
                min(box[2] - box[0], box[3] - box[1]) >= 3:
            drawn += 1
            dbox = box if dbox is None else (min(dbox[0], box[0]), min(dbox[1], box[1]),
                                             max(dbox[2], box[2]), max(dbox[3], box[3]))
    return imgs, texts, drawn, dbox


def _as_shown(page):
    """(matrix, turn, trim): the matrix from the PDF's own places to those on the page as it is shown (turned pages, and pages whose
    corner isn't 0, 0), how far it is turned clockwise, and the part of it that is left when the paper is cut (or None).
    The text of a turned page was read sideways: every line was a paragraph."""
    try:
        left, bottom, right, top = page.get_cropbox()
        turn = int(page.get_rotation() or 0) % 360
    except Exception:
        return (1.0, 0.0, 0.0, 1.0, 0.0, 0.0), 0, None
    m = {90: (0.0, -1.0, 1.0, 0.0, -bottom, right), 180: (-1.0, 0.0, 0.0, -1.0, right, top),
         270: (0.0, 1.0, -1.0, 0.0, top, -left)}.get(turn, (1.0, 0.0, 0.0, 1.0, -left, -bottom))
    trim = None
    try:
        box = page.get_trimbox(fallback_ok=False)
        if box and _area(box) > 0.4 * (right - left) * (top - bottom):
            trim = _through(m, box)
    except Exception:
        pass
    return m, turn, trim


def _merge_split_lines(lines):
    """pdfium ends a text line after a raised footnote marker (or any superscript) and starts the rest of the
    same printed line as a new one, which then looked like a new, indented paragraph (BF-016): join them."""
    out = []
    for ln in lines:
        prev = out[-1] if out else None
        if prev is not None and prev["page"] == ln["page"] and prev.get("sup") and \
                (len(prev["runs"]) - 1) in prev["sup"] and not prev.get("hyph") and \
                ln["x0"] >= prev["x1"] - 1 and ln["x0"] - prev["x1"] < 2 * prev["size"] and \
                min(prev["top"], ln["top"]) - max(prev["bot"], ln["bot"]) > 0.5 * min(prev["size"], ln["size"]):
            k = len(prev["runs"])
            prev["runs"] = prev["runs"] + ln["runs"]
            prev["sup"] = set(prev["sup"]) | {k + i for i in ln.get("sup", ())}
            prev["x1"] = max(prev["x1"], ln["x1"])
            prev["top"], prev["bot"] = max(prev["top"], ln["top"]), min(prev["bot"], ln["bot"])
            prev["sizes"] = prev["sizes"] + ln["sizes"]
            prev["hyph"] = ln.get("hyph", False)
            prev["text"] = "".join(t for t, _s in prev["runs"]).strip()
            continue
        out.append(ln)
    return out


def _superscripts(ln):
    """The runs of a line set smaller and raised above its baseline (footnote markers, ordinals, powers)."""
    size = ln["size"]
    bots = ln.get("rbot") or []
    base = [b for (t, st), b in zip(ln["runs"], bots) if st is not None and abs(st[4] - size) < 0.6 and b < 1e8]
    if not base:
        return set()
    floor = min(base)
    return {i for i, ((t, st), b) in enumerate(zip(ln["runs"], bots))
            if st is not None and t.strip() and st[4] <= size * 0.85 and b < 1e8 and b > floor + 0.25 * size}


def _read_lines(doc, log):
    """Every text line on every page: dicts with text runs, position and size (PDF points, y up)."""
    import ctypes
    import pypdfium2.raw as raw
    pages = []
    buf = ctypes.create_string_buffer(256)
    r_, g_, b_, a_ = (ctypes.c_uint() for _ in range(4))
    fl, mat, size = ctypes.c_int(), raw.FS_MATRIX(), 10.0
    l, rr, bb, t = (ctypes.c_double() for _ in range(4))
    with PDFIUM_LOCK:
        n_pages = len(doc)
    for pi in _one_at_a_time(n_pages):              # (pdfium is used a page at a time, see PDFIUM_LOCK)
        page = doc[pi]
        pw, ph = page.get_size()
        tp = page.get_textpage()
        n = tp.count_chars()
        lines, cur = [], None
        shown, turn, trim = _as_shown(page)
        plain_page = shown == (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
        last_font_key, last_style = None, (False, False, "")
        for i in range(n):
            u = raw.FPDFText_GetUnicode(tp, i)
            if u in (13, 10):
                if u == 10 and cur is not None:
                    lines.append(cur)
                    cur = None
                continue
            ch = chr(u) if u else ""
            if not ch:
                continue
            if u in (0xFFFE, 0x02) or raw.FPDFText_IsHyphen(tp, i):
                # a word broken over two lines: pdfium joins the lines and marks the break; keep the lines
                # apart (so page numbers and headers next to it stay separate) and join the word later
                if cur is not None:
                    cur["hyph"] = True
                    lines.append(cur)
                    cur = None
                continue
            raw.FPDFText_GetCharBox(tp, i, l, rr, bb, t)
            if not plain_page:
                l.value, bb.value, rr.value, t.value = _through(shown, (l.value, bb.value, rr.value, t.value))
            fkey = raw.FPDFText_GetTextObject(tp, i)
            fkey = ctypes.cast(fkey, ctypes.c_void_p).value if fkey else None
            if fkey != last_font_key:
                # (many programs write every letter in size 1 and make the text bigger: then all the book's text had one size, and
                # no heading was found)
                scale = math.hypot(mat.c, mat.d) if raw.FPDFText_GetMatrix(tp, i, mat) else 1.0
                scale = scale if 0.01 < scale < 1000 else 1.0
                k = raw.FPDFText_GetFontInfo(tp, i, buf, len(buf), ctypes.byref(fl))
                name = buf.raw[:max(0, min(k, len(buf)) - 1)].decode("utf-8", "ignore") if k else ""
                weight = raw.FPDFText_GetFontWeight(tp, i)
                low = name.lower()
                bold = weight >= 600 or "bold" in low or "black" in low or "heavy" in low or "semibold" in low
                italic = "italic" in low or "oblique" in low or bool(fl.value & 64)
                color = ""
                if raw.FPDFText_GetFillColor(tp, i, r_, g_, b_, a_):
                    rgb = (r_.value, g_.value, b_.value)
                    if max(rgb) > 60 and min(rgb) < 230:       # not black/near-black, not white
                        color = "#%02x%02x%02x" % rgb
                fam = re.sub(r"^[A-Z]{6}\+", "", name)
                size = raw.FPDFText_GetFontSize(tp, i) * scale
                last_style = (bold, italic, color, fam, round(size * 2) / 2)
                last_font_key = fkey
            gen = bool(raw.FPDFText_IsGenerated(tp, i))
            if cur is None:
                cur = {"runs": [], "x0": 1e9, "x1": -1e9, "top": -1e9, "bot": 1e9, "sizes": Counter(),
                       "page": pi, "pw": pw, "ph": ph, "hyph": False, "rbot": []}
            if ch.strip() and not gen:
                if cur.get("x2") is None and cur["runs"] and cur["x1"] > 0 and cur["runs"][-1][0][-1:].isspace():
                    cur["x2"] = l.value                    # (where the line's second word starts: a list item's text)
                cur["x0"], cur["x1"] = min(cur["x0"], l.value), max(cur["x1"], rr.value)
                cur["top"], cur["bot"] = max(cur["top"], t.value), min(cur["bot"], bb.value)
                cur["sizes"][round(size * 2) / 2] += 1
            low_edge = bb.value if ch.strip() and not gen else 1e9     # (each run's lowest glyph: BF-016)
            style = last_style if ch.strip() else None
            if cur["runs"] and (style is None or cur["runs"][-1][1] == style or cur["runs"][-1][1] is None):
                txt, st = cur["runs"][-1]
                cur["runs"][-1] = (txt + ch, st if st is not None else style)
                cur["rbot"][-1] = min(cur["rbot"][-1], low_edge)
            else:
                cur["runs"].append((ch, style))
                cur["rbot"].append(low_edge)
        if cur is not None:
            lines.append(cur)
        out = []
        for ln in lines:
            text = "".join(t for t, _s in ln["runs"])
            if not text.strip() or ln["x0"] > 1e8:
                continue
            x, y = (ln["x0"] + ln["x1"]) / 2, (ln["bot"] + ln["top"]) / 2
            if not (-1 <= x <= pw + 1 and -1 <= y <= ph + 1) or trim and not (trim[0] - 1 <= x <= trim[2] + 1 and trim[1] - 1 <= y <= trim[3] + 1):
                continue                        # (beside the page: crop marks, the printer's file name and date)
            ln["text"], ln["raw"] = text.strip(), text
            ln["size"] = ln["sizes"].most_common(1)[0][0] if ln["sizes"] else 10
            ln["sup"] = _superscripts(ln)
            out.append(ln)
        out = _merge_split_lines(out)
        imgs, texts, drawn, dbox = _page_objects(page)
        if not plain_page:
            for im in imgs:
                im["own"] = (im["box"], im["vis"], turn)
                im["box"], im["vis"] = (_through(shown, b) if b is not None else None for b in im["own"][:2])
            texts = [(_through(shown, b), hidden, z) for b, hidden, z in texts]
            dbox = _through(shown, dbox) if dbox is not None else None
        pages.append({"lines": out, "images": imgs, "texts": texts, "drawn": drawn, "drawn_box": dbox,
                      "w": pw, "h": ph, "page": page, "tp": tp})
    return pages


_DROP_CAP = re.compile("^([\"'\u2018\u201c\u201e\u00ab(\u00bf\u00a1]*)([^\\W\\d_])$")


def _join_drop_caps(pages, body):
    """(3.1.0) A drop cap goes back to the word it starts: a big letter alone, with a line of the text right beside it. It was
    read as a heading of its own (even as the book's chapters), and the word after it lost its first letter."""
    words, joined = None, 0

    def edge(lines, cap, but):
        """The left edge of the text under the letter (an opening quote may hang in the margin)."""
        under = [x for x in lines if x is not cap and x not in but and x["top"] <= cap["bot"] + x["size"]
                 and abs(x["x0"] - cap["x0"]) < 40]
        return max(under, key=lambda x: x["top"])["x0"] if under else cap["x0"]
    for pg in pages:
        lines = pg["lines"]
        for ln in lines:                     # (pdfium has put the letter and its line together already)
            k = next((i for i, (_t, st) in enumerate(ln["runs"]) if st is not None and st[4] < body * 1.4), 0)
            big = "".join(t for t, _s in ln["runs"][:k])
            if not k or not _DROP_CAP.match(big.strip()) or ln["size"] >= body * 1.4 or \
                    not any(st is not None for _t, st in ln["runs"][:k]):
                continue
            ln["runs"][:k + 1] = [(big + ln["runs"][k][0], ln["runs"][k][1])]
            ln["sup"] = {i - k for i in ln.get("sup", ()) if i > k}
            beside = [x for x in lines if x is not ln and x["x0"] > ln["x0"] + 4 and x["top"] < ln["top"]
                      and x["top"] - max(ln["bot"], x["bot"]) > 0.4 * (x["top"] - x["bot"])]
            left = edge(lines, ln, beside)
            for x in beside + [ln]:
                x["x0"] = min(x["x0"], left) if x is not ln else left
        for cap in [ln for ln in lines if ln["size"] >= body * 1.4 and _DROP_CAP.match(ln["text"])]:
            beside = [ln for ln in lines if ln is not cap and ln["size"] <= cap["size"] * 0.75
                      and -0.15 * cap["size"] <= ln["x0"] - cap["x1"] < 0.8 * cap["size"]
                      and min(cap["top"], ln["top"]) - max(cap["bot"], ln["bot"]) > 0.5 * (ln["top"] - ln["bot"])]
            if not beside:
                continue
            ln = max(beside, key=lambda x: x["top"])
            letter = cap["text"]
            k = next((i for i, (t, st) in enumerate(ln["runs"]) if t.strip()), None)
            if k is None:
                continue
            t, st = ln["runs"][k]
            t = t.lstrip()
            m = re.match(r"[^\W\d_]+", t)
            if m and letter[-1] in "AIOUEYaoey\u00c0\u00c9\u00d3\u0410\u0412\u0418\u041a\u041e\u0421\u0423\u042f":
                # a letter that can be a word by itself ("A lamp", "I was"): as the book writes it elsewhere
                if words is None:
                    words = Counter(w for p in pages for x in p["lines"] for w in re.findall(r"[^\W\d_]+", x["text"].lower()))
                if words[m.group(0).lower()] - 1 > words[(letter[-1] + m.group(0)).lower()]:
                    letter += " "
            ln["runs"][k] = (letter + t, st)
            ln["text"] = "".join(x for x, _s in ln["runs"]).strip()
            left = edge(lines, cap, beside)
            for x in beside:                             # the lines beside it aren't indented: they are one paragraph
                x["x0"] = min(x["x0"], left)
            pg["lines"] = lines = [x for x in lines if x is not cap]
            joined += 1
    return joined


def _markup(runs, base_size, keep, base_fam="", sup=()):
    """Markup for a line's runs; runs whose index is in `sup` are superscripts (footnote markers...)."""
    from bf_core import esc
    import bf_keepfmt
    out = []
    for k, (text, st) in enumerate(runs):
        if st is None:
            out.append(esc(text))
            continue
        bold, italic, color, fam, size = st
        if k in sup:                     # raised and smaller: a superscript (its own size isn't kept on top)
            lead = text[:len(text) - len(text.lstrip())]
            trail = text[len(text.rstrip()):]
            m = f"{esc(lead)}<super>{esc(text.strip())}</super>{esc(trail)}"
            if keep and color:
                o, c = bf_keepfmt.font_open("", None, color)
                m = o + m + c
            out.append(m)
            continue
        m = esc(text)
        if keep:
            kf = bf_keepfmt.usable_face(fam) if bf_keepfmt._key(fam) != bf_keepfmt._key(base_fam) else ""
            o, c = bf_keepfmt.font_open(kf, bf_keepfmt.pct(size, base_size), color)
            m = o + m + c
        if italic:
            m = f"<i>{m}</i>"
        if bold:
            m = f"<b>{m}</b>"
        out.append(m)
    m = "".join(out)
    for tag in ("b", "i"):                                       # <b>a</b> <b>b</b> -> <b>a b</b>
        m = re.sub(rf"</{tag}>(\s*)<{tag}>", r"\1", m)
    return m


def esc_(t):
    from bf_core import esc
    return esc(t)


def _norm(t):
    return re.sub(r"\d+", "#", re.sub(r"\s+", " ", t.strip().lower()))


class _Hyphens:
    """Whether the hyphen at the end of a line belongs to its word ("old-" / "fashioned") or only broke it ("commu-" / "nity").
    Every one was taken out: "oldfashioned", "mother-inlaw". The book itself says so when it has the word somewhere else; then
    the English word list; in other languages only a book that breaks no words keeps them."""
    _WORD = re.compile(r"[^\W_]+(?:['\u2019][^\W_]+)*(?:-[^\W_]+(?:['\u2019][^\W_]+)*)*")

    def __init__(self, pages, lang):
        import bf_spell
        self.known = bf_spell.known
        self.words, broken = Counter(), []
        for pg in pages:
            for ln, nxt in zip(pg["lines"], pg["lines"][1:] + [None]):
                found = [w.lower() for w in self._WORD.findall(ln["text"])]
                if ln.get("hyph") or ln["text"].endswith("-"):
                    if nxt is not None and found:
                        broken.append((found[-1], self._WORD.findall(nxt["text"])[:1]))
                    found = found[:-1]
                self.words.update(found)
        breaks = any(b and self.words[(a + b[0]).lower()] for a, b in broken)
        self.list = bf_spell.words("en") if bf_spell.available(lang or "en") else None
        self.breaks = breaks or len(broken) > 0.03 * sum(len(pg["lines"]) for pg in pages)

    def joined(self, before, after):
        """What goes between the two lines: "", "-" or "- " (a dash)."""
        m = re.search(r"(\S*?)[-\u00ad\u2010\x02]?$", before)
        a, b = self._WORD.findall(m.group(1) or ""), self._WORD.findall(after)[:1]
        if not m.group(1) or not a:
            return "- " if re.search(r"\s[-\u2010]?$", before) else "-"
        if not b or not after[:1].isalnum() or b[0][:1].isupper() and not a[-1].isupper() or b[0][:1].isdigit() or a[-1][-1:].isdigit():
            return "-"
        a, b = a[-1].lower(), b[0].lower()
        one, two = self.words[a + b], self.words[a + "-" + b]
        if one != two:
            return "-" if two > one else ""
        a, b = a.split("-")[-1], b.split("-")[0]
        if self.words[a + b]:
            return ""
        if self.list:
            return "-" if not self.known(a + b, self.list) and self.known(a, self.list) and self.known(b, self.list) else ""
        return "-" if not self.breaks and self.words[a] and self.words[b] else ""


def _small_heads(pages, body):
    """Heading sizes only a little bigger than the text (14 pt over 12 pt, Word's own): lines all in bold, few and short. Such a
    book had no chapters at all."""
    out = set()
    by = {}
    total = 0
    for pg in pages:
        for ln in pg["lines"]:
            total += len(ln["text"])
            if body * 1.05 <= ln["size"] < body * 1.25:
                by.setdefault(ln["size"], []).append(ln)
    for size, ls in by.items():
        if len(ls) >= 2 and sum(len(ln["text"]) for ln in ls) < 0.05 * total and all(
                len(ln["text"]) < 120 and re.search(r"[^\W_]", ln["text"]) and
                all(st is None or st[0] for _t, st in ln["runs"]) for ln in ls):
            out.add(size)
    return out


def _text_edges(pages, body):
    """(each page's left text edge, or None; the books's first-line indent, or 0). A page of short paragraphs has more lines that
    start at the indent than at the margin: the other pages on its side of the book say where the margin is."""
    lines = [[ln for ln in pg["lines"] if abs(ln["size"] - body) < 0.6] for pg in pages]
    lefts = [Counter(round(ln["x0"]) for ln in ls).most_common(1)[0][0] if ls else None for ls in lines]
    for side in (0, 1):
        xs = Counter(round(ln["x0"]) for ls in lines[side::2] for ln in ls)
        near = {x: sum(xs.get(x + d, 0) for d in (-1, 0, 1)) for x in xs}
        if not near:
            continue
        margin = min(x for x in near if near[x] >= 0.2 * max(near.values()) and xs[x] == max(xs.get(x + d, 0) for d in (-1, 0, 1)))
        steps = Counter(round(a["x0"]) - margin for ls in lines[side::2] for a, b in zip(ls, ls[1:])
                        if abs(b["x0"] - margin) < 2 and 0.8 * body < a["x0"] - margin < 5 * body)
        step = steps.most_common(1)[0][0] if steps else None
        for i in range(side, len(pages), 2):
            if lefts[i] is not None and 0.8 * body < lefts[i] - margin < 5 * body and (
                    any(abs(ln["x0"] - margin) < 2 for ln in lines[i]) or step and abs(lefts[i] - margin - step) <= 1):
                lefts[i] = margin
    ends = [max((ln["x1"] for ln in ls), default=0) for ls in lines]
    indents = Counter(round(a["x0"] - lefts[i]) for i, ls in enumerate(lines) for a, b in zip(ls, ls[1:])
                      if abs(b["x0"] - lefts[i]) < 2 and 0.8 * body < a["x0"] - lefts[i] < 5 * body and
                      a["x1"] > ends[i] - (ends[i] - lefts[i]) * 0.2)         # (its next line is at the margin, so it is full)
    top = indents.most_common(1)
    many = max(2, sum(map(len, lines)) * 0.02)            # (a few terms or quotations that are set in don't make a first-line indent)
    return lefts, (top[0][0] if top and top[0][1] >= many else 0)


def _edge_lines(pg):
    """Lines that sit apart at the very top or bottom of a page (where running heads, page numbers and
    footers go): the first/last line, when a clear gap separates it from the text block."""
    h = pg["h"]
    lines = sorted(pg["lines"], key=lambda ln: -ln["top"])
    if len(lines) <= 3:
        return [ln for ln in lines if ln["top"] > h * 0.88 or ln["bot"] < h * 0.12]
    gaps = sorted(a["bot"] - b["top"] for a, b in zip(lines, lines[1:]) if a["bot"] - b["top"] > 0)
    med = gaps[len(gaps) // 2] if gaps else 0
    med = min(med, sorted(ln["size"] for ln in lines)[len(lines) // 2])       # (two columns whose lines aren't level: no such gap)
    out = []
    first, second = lines[0], lines[1]
    if first["top"] > h * 0.85 and first["bot"] - second["top"] > max(med * 1.6, 3):
        out.append(first)
    last, before = lines[-1], lines[-2]
    if last["bot"] < h * 0.15 and before["bot"] - last["top"] > max(med * 1.6, 3):
        out.append(last)
    return out


def _edge_block(pg):
    """Up to three lines at the very top or bottom of a page with a clear gap between them and the text."""
    h, out = pg["h"], []
    lines = sorted(pg["lines"], key=lambda ln: -ln["top"])
    gaps = sorted(a["bot"] - b["top"] for a, b in zip(lines, lines[1:]) if a["bot"] - b["top"] > 0)
    clear = max(3, gaps[len(gaps) // 2] * 1.6) if len(lines) > 4 and gaps else None
    for ls in ((lines, lines[::-1]) if clear else ()):
        for k in (1, 2, 3):
            a, b = ls[k - 1], ls[k]
            if not (a["top"] > h * 0.88 or a["bot"] < h * 0.12):
                break
            if max(a["bot"], b["bot"]) - min(a["top"], b["top"]) > clear:
                out += ls[:k]
                break
    return out


_PAGE_NO = re.compile(r"^[\u2014\u2013\-\s]*(\d{1,4})[\u2014\u2013\-\s]*$")


# (a title whose line ends like this isn't at its end)
_OPEN_TITLE = re.compile(r"[,;:\u2014\u2013-]\s*$|\b(a|an|the|and|or|of|to|in|on|by|for|with|from|at|as|is|was|not|his|her|their|its|de|la|le|les|"
                         r"du|des|et|el|los|las|y|der|die|das|und|von|di|il|e|o|que|en)\s*$", re.I)
_QUOTE_END = re.compile("[.!?,\u2026\u2014][\"\u201d\u00bb]$")
_QUOTE_START = re.compile("[\"\u201c\u00ab]\\w")


def in_prose(lines, k):
    """Are the lines above and below, set in like this one, those of a text (some start with a small letter) and not of a poem?"""
    me = lines[k]
    for step in (-1, 1):
        j = k + step
        while 0 <= j < len(lines) and abs(lines[j]["x0"] - me["x0"]) < 1.5 and lines[j]["size"] == me["size"] and abs(j - k) < 12:
            if lines[j]["text"][:1].islower():
                return True
            j += step
    return False


def _poems(events, lines):
    """Three lines and more that are set in, end before the right side and stand under each other without space are a poem (or an
    address, a sum), not paragraphs of one line each."""
    out, k = [], 0
    while k < len(events):
        j = k + 1
        if id(events[k]) in lines and events[k][0] == "para":
            while j < len(events) and events[j][0] == "para" and lines.get(id(events[j])) == "follows":
                j += 1
        if j - k >= 3:
            out.append(("verse", [e[1] for e in events[k:j]]))
        else:
            out += events[k:j]
        k = j
    return out


def _work_info(events, set_in):
    """The PDF of a work from AO3: "Rating:" stands over what it is, set in, and the summary and the notes are set in under their
    names. They are put together the way they are in the e-book, so the work's own pages are known."""
    from bf_core import FIC_BOILER_RE, META_RE, NOTE_LABEL_RE, plain
    words = [plain(e[1]).strip() if e[0] == "para" else "" for e in events[:80]]
    if sum(bool(META_RE.match(w)) for w in words) < 4:
        return events
    out, k = [], 0
    while k < len(events):
        e = events[k]
        k += 1
        t = plain(e[1]).strip() if e[0] == "para" and id(e) not in set_in else ""
        below = k < len(events) and events[k][0] == "para" and id(events[k]) in set_in
        if below and t.endswith(":") and META_RE.match(t):
            out.append(("para", f"<b>{esc_(t)}</b> {events[k][1]}"))
            k += 1
        elif below and NOTE_LABEL_RE.match(t):
            out.append(e)
            while k < len(events) and events[k][0] == "para" and id(events[k]) in set_in and not FIC_BOILER_RE.match(plain(events[k][1])):
                out.append(("quote", events[k][1]))
                k += 1
        else:
            out.append(e)
    return out


def _inner_gaps(lines, body):
    """The space between lines that surely are one paragraph: the first doesn't end a sentence, the second starts with a small letter."""
    return [a["bot"] - b["top"] for a, b in zip(lines, lines[1:])
            if abs(a["size"] - body) < 0.6 and abs(b["size"] - body) < 0.6 and b["text"][:1].islower() and
            not a["text"].rstrip().endswith(_TERMINAL) and -body < a["bot"] - b["top"] < body * 3]


def _strip_furniture(pages):
    """Drop running heads, page numbers and repeated footers: lines set apart at the top or bottom of the
    page that are page numbers, or that repeat on many pages."""
    n = len(pages)
    sizes = Counter()
    for pg in pages:
        for ln in pg["lines"]:
            sizes[ln["size"]] += len(ln["text"])
    body = sizes.most_common(1)[0][0] if sizes else 10.0
    found = [_edge_lines(pg) for pg in pages]
    # numbers that go up with the pages are page numbers in any size
    steps = Counter(int(m.group(1)) - i for i, e in enumerate(found) for m in (_PAGE_NO.match(ln["text"]) for ln in e) if m)
    step = steps.most_common(1)[0] if steps else (0, 0)
    sure = {id(ln) for i, e in enumerate(found) for ln in e for m in [_PAGE_NO.match(ln["text"])]
            if m and step[1] >= 3 and int(m.group(1)) - i == step[0]}
    edges = [[ln for ln in e if ln["size"] <= body * 1.15 or id(ln) in sure] for e in found]   # headings are bigger
    counts = Counter()
    for e in edges:
        counts.update({_norm(ln["text"]) for ln in e})
    need = max(3, int(n * 0.25))
    removed = 0
    for pg, e in zip(pages, edges):
        drop = set()
        for ln in e:
            t = ln["text"].strip()
            if re.fullmatch(r"[\u2014\u2013\-\s]*(\d{1,4}|[ivxlcdm]{1,7})[\u2014\u2013\-\s]*", t, re.I) or \
                    (n >= 3 and counts[_norm(t)] >= need):
                drop.add(id(ln))
        if n >= 3:                  # the same header/footer on a page where it isn't set apart as clearly
            h = pg["h"]
            for ln in pg["lines"]:
                if (ln["top"] > h * 0.88 or ln["bot"] < h * 0.12) and ln["size"] <= body * 1.15 and \
                        counts[_norm(ln["text"])] >= need:
                    drop.add(id(ln))
        removed += len(drop)
        pg["lines"] = [ln for ln in pg["lines"] if id(ln) not in drop]
    for _again in range(2):         # a running head of two or three lines
        if n < 3:
            break
        found = [[ln for ln in _edge_block(pg) if ln["size"] <= body * 1.15] for pg in pages]
        counts = Counter(t for e in found for t in {_norm(ln["text"]) for ln in e})
        more = 0
        for pg, e in zip(pages, found):
            drop = {id(ln) for ln in e if counts[_norm(ln["text"])] >= need}
            more += len(drop)
            pg["lines"] = [ln for ln in pg["lines"] if id(ln) not in drop]
        removed += more
        if not more:
            break
    return removed


def _gutter(pg):
    """Where a page's two columns part, or None: no words there for most of its height, and lines of about the same length on both
    sides (a table, or a play with its speakers at the side, isn't a page of two columns)."""
    lines, w = pg["lines"], pg["w"]
    if len(lines) < 12:
        return None
    best = None
    for step in range(35, 66):
        x = w * step / 100
        left, right = [ln for ln in lines if ln["x1"] <= x], [ln for ln in lines if ln["x0"] >= x]
        if min(len(left), len(right)) < 5 or len(left) + len(right) < 0.8 * len(lines):
            continue
        clear = min(ln["x0"] for ln in right) - max(ln["x1"] for ln in left)
        if clear < 5 or best and best[0] >= (len(left) + len(right), clear):
            continue
        wide = [sorted(ln["x1"] - ln["x0"] for ln in side)[int(len(side) * 0.8)] for side in (left, right)]
        text = [sorted(len(ln["text"]) for ln in side)[len(side) // 2] for side in (left, right)]
        low, high = max(min(ln["bot"] for ln in s) for s in (left, right)), min(max(ln["top"] for ln in s) for s in (left, right))
        tall = min(max(ln["top"] for ln in s) - min(ln["bot"] for ln in s) for s in (left, right))
        if min(wide) >= 0.75 * max(wide) and min(wide) >= 0.2 * w and min(text) >= 12 and high - low >= 0.5 * tall:
            best = ((len(left) + len(right), clear), (max(ln["x1"] for ln in left) + min(ln["x0"] for ln in right)) / 2)
    return best[1] if best else None


def _columns(pages):
    """The pages, with every column of a page of two columns as a page of its own (its margin, its first lines and the paragraph that
    goes on at its top are read as a page's). Lines over both columns stay where they are, between them."""
    for i, pg in enumerate(pages):
        pg["no"] = i + 1
    full = [pg for pg in pages if len(pg["lines"]) >= 12]
    cuts = {id(pg): _gutter(pg) for pg in full}
    if sum(1 for x in cuts.values() if x) < max(1, 0.5 * len(full)):
        return pages
    out = []
    for pg in pages:
        x = cuts.get(id(pg))
        if not x:
            out.append(pg)
            continue
        over = sorted((ln for ln in pg["lines"] if ln["x0"] < x - 2 and ln["x1"] > x + 2), key=lambda ln: -ln["top"])
        parts, floor = [], pg["h"] * 2
        for ln in over + [None]:                # (from the top: the columns down to a line over both, that line, ...)
            low = ln["top"] - 1 if ln is not None else -pg["h"]
            for side in (0, 1):
                here = [o for o in pg["lines"] if o not in over and (o["x0"] + o["x1"] > 2 * x) == bool(side) and low <= o["bot"] < floor]
                if here:
                    parts.append(here)
            if ln is not None:
                if parts and parts[-1][-1] in over:
                    parts[-1].append(ln)
                else:
                    parts.append([ln])
                floor = ln["top"] - 1
        rest = list(pg["images"])
        for k, lines in enumerate(parts):
            new = dict(pg, lines=lines)
            if k:
                new["drawn"] = 0
            x0, x1 = (0, x) if max(ln["x1"] for ln in lines) <= x + 2 else (x, pg["w"]) if min(ln["x0"] for ln in lines) >= x - 2 else (0, pg["w"])
            top, bottom = max(ln["top"] for ln in lines), min(ln["bot"] for ln in lines)
            mine = [im for im in rest if k == len(parts) - 1 or
                    x0 <= (im["box"][0] + im["box"][2]) / 2 <= x1 and bottom - 1 <= im["box"][3] <= max(top, im["box"][3] if not k else top)]
            new["images"] = mine
            rest = [im for im in rest if not any(im is m for m in mine)]
            out.append(new)
    for i, pg in enumerate(out):
        for ln in pg["lines"]:
            ln["page"] = i
    return out


def _is_contents_page(pg):
    lines = pg["lines"]
    if len(lines) < 4:
        return False
    hits = sum(1 for ln in lines if _LEADER.search(ln["text"]) or re.search(r"\s\d{1,4}$", ln["text"]))
    has_title = any(re.fullmatch(r"(table of )?contents", ln["text"].strip(), re.I) for ln in lines[:3])
    return hits >= 0.6 * len(lines) or (has_title and hits >= 0.4 * len(lines))


def _page_picture(pg, dpi=150):
    """Render a page (one with no text: a scan or a drawing) as a JPEG."""
    with PDFIUM_LOCK:
        bm = pg["page"].render(scale=dpi / 72)
        im = bm.to_pil().convert("RGB")             # (a copy: the bitmap is freed here, under the lock)
        del bm
    out = io.BytesIO()
    im.save(out, "JPEG", quality=88)
    return out.getvalue()


def _image_bytes(obj, box=None, vis=None, turn=0):
    """An image object's picture as PNG/JPEG bytes, or None. With its box on the page and the part of it that
    shows (vis, from its clipping path), only that part: a picture cropped in the PDF stays cropped - before,
    the whole stored picture came in, words hidden around it and all (BF-014)."""
    with PDFIUM_LOCK:
        try:
            im = obj.get_bitmap(render=True).to_pil().copy()
        except Exception:
            try:
                im = obj.get_bitmap(render=False).to_pil().copy()
            except Exception:
                return None
    if box is not None and vis is not None and _area(vis) < _area(box) * 0.98:
        bw, bh = box[2] - box[0], box[3] - box[1]
        if bw > 0 and bh > 0:
            cut = (int(round((vis[0] - box[0]) / bw * im.width)), int(round((box[3] - vis[3]) / bh * im.height)),
                   int(round((vis[2] - box[0]) / bw * im.width)), int(round((box[3] - vis[1]) / bh * im.height)))
            cut = (max(0, cut[0]), max(0, cut[1]), min(im.width, cut[2]), min(im.height, cut[3]))
            if cut[2] - cut[0] >= 2 and cut[3] - cut[1] >= 2:
                im = im.crop(cut)
    if im.width < 24 or im.height < 24:
        return None
    if turn:                                    # (on a turned page)
        im = im.rotate(-turn, expand=True)
    out = io.BytesIO()
    if im.mode in ("RGBA", "LA", "P"):
        im.convert("RGBA").save(out, "PNG")
    else:
        im.convert("RGB").save(out, "JPEG", quality=90)
    return out.getvalue()


def _plain_picture(data):
    """True for an even, pale picture (a paper colour or texture behind the text), not a picture to print."""
    try:
        from PIL import Image, ImageStat
        im = Image.open(io.BytesIO(data)).convert("L")
        im.thumbnail((200, 200))
        st = ImageStat.Stat(im)
        return st.stddev[0] <= 12 and st.mean[0] >= 170
    except Exception:
        return False


def _covering_text(pg, im):
    """How the page's text objects sit on a picture's visible part: (hidden, over) - text that can't be seen
    (an OCR layer: invisible, or drawn before the picture and covered by it) and text drawn on top of it."""
    hidden = over = 0
    vis = im["vis"]
    for box, invisible, z in pg.get("texts", ()):
        if _area(_meet(box, vis)) < 0.5 * _area(box):
            continue
        if invisible or z < im["z"]:
            hidden += 1
        else:
            over += 1
    return hidden, over


def scanned_pages(pages):
    """The pages (0-based) that are scans: (almost) no text, and a picture over most of the page."""
    out = []
    for i, pg in enumerate(pages):
        if sum(len(ln["text"]) for ln in pg["lines"]) >= 10:
            continue
        area = pg["w"] * pg["h"]
        if any(_area(im.get("vis") or im["box"]) >= 0.4 * area for im in pg["images"]):
            out.append(i)
    return out


_CJK = "\u3000-\u303f\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff00-\uffef"
_CJK_GAP = re.compile(f"(?<=[{_CJK}]) +(?=[{_CJK}])")


def _join_cjk(pages, idxs):
    """OCR puts a space after every word it finds, also between Chinese and Japanese words, which are written
    without spaces, and before the Hindi and Bengali full stop (।): those spaces are taken out on the pages it
    read."""
    for i in idxs:
        if i >= len(pages):
            continue
        for ln in pages[i]["lines"]:
            runs = ln["runs"]
            for k, (txt, st) in enumerate(runs):
                txt = re.sub(" +(?=[\u0964\u0965])", "", _CJK_GAP.sub("", txt))
                nxt = next((r[0] for r in runs[k + 1:] if r[0]), "")
                if txt.endswith(" ") and nxt and _CJK_GAP.search(txt.rstrip(" ")[-1:] + " " + nxt[:1]):
                    txt = txt.rstrip(" ")
                runs[k] = (txt, st)
            ln["text"] = "".join(r[0] for r in runs).strip()


def _even_ocr_sizes(pages, idxs):
    """OCR gives each line a type size from the height of its letters, so lines of one paragraph (or two chapter
    titles) come out at different sizes - most of all in scripts with marks above and below the letters. On the
    pages it read: lines within a quarter of the text's size are the text's size, and heading sizes within a fifth
    of each other are one size."""
    lines = [ln for i in idxs if i < len(pages) for ln in pages[i]["lines"]]
    if not lines:
        return
    count = Counter()
    for ln in lines:
        count[ln["size"]] += len(ln["text"])
    body = max(count, key=lambda z: sum(n for y, n in count.items() if abs(y - z) <= z * 0.25))
    heads = sorted({ln["size"] for ln in lines if ln["size"] > body * 1.25}, reverse=True)
    snap, group = {}, []
    for z in heads + [None]:
        if group and (z is None or z < group[0] * 0.8):
            common = max(group, key=lambda y: count[y])
            snap.update({y: common for y in group})
            group = []
        if z is not None:
            group.append(z)
    # pages with text of their own (a PDF partly scanned): their sizes are the true ones - the OCR pages' text and
    # headings take the nearest of them, so a chapter title on a scanned page is the same heading as on the others
    ref = Counter()
    for i, pg in enumerate(pages):
        if i not in idxs:
            for ln in pg["lines"]:
                ref[ln["size"]] += len(ln["text"])
    rbody = ref.most_common(1)[0][0] if ref else body
    rheads = [z for z in ref if z > rbody * 1.25]
    for ln in lines:
        if abs(ln["size"] - body) <= body * 0.25:
            ln["size"] = rbody
        else:
            z = snap.get(ln["size"], ln["size"]) * rbody / body
            near = min(rheads, key=lambda y: abs(y - z), default=None)
            ln["size"] = near if near is not None and abs(near - z) <= near * 0.25 else z


def scanned_problem(s):
    """What to do with a PDF of scanned pages, which has no text to rebuild a book from (Phase 9: OCR)."""
    import bf_ocr
    from bf_i18n import N_
    if s.get("pdf_ocr"):
        return PdfProblem("This PDF looks like scanned pictures of pages, and OCR found no words on them. Choose "
                          "“Keep the pages as they are” to print it as it is.")
    if bf_ocr.find_tesseract(s) is not None:
        e = PdfProblem(N_("This PDF looks like scanned pictures of pages, so there is no text in it to edit. "
                          "Choose “Keep the pages as they are” to print it as it is, or tick “Recognize text in "
                          "scanned pages (OCR)” on the Import Book step: Tesseract is installed on this computer and can "
                          "read the words of the pages."))
        e.ocr_offer = True
        return e
    return PdfProblem(f"This PDF looks like scanned pictures of pages, so there is no text in it to edit. Choose "
                      f"“Keep the pages as they are” to print it as it is, or let BookForge read its words with "
                      f"Tesseract, a free OCR program. {bf_ocr.install_help()} Then tick “Recognize text in scanned "
                      f"pages (OCR)” on the Import Book step.")


def pdf_events(path, s, log=print):
    """Read a PDF's text into events (see bf_core events_to_book). Returns (events, meta, images)."""
    keep = bool(s.get("keep_format"))
    doc = _open(path)
    try:
        meta = pdf_meta(path)
        pages = _read_lines(doc, log)
        scans = scanned_pages(pages)
        if scans and s.get("pdf_ocr"):
            # Phase 9: the scanned pages' words, read by Tesseract into a copy of the PDF (bf_ocr) - read instead
            import bf_ocr
            ocr_path = bf_ocr.ocr_pdf(path, scans, s, log)
            close_pdf(doc)
            doc = None
            doc = _open(ocr_path)
            pages = _read_lines(doc, log)
            _join_cjk(pages, scans)
            _even_ocr_sizes(pages, scans)
        n = len(pages)
        total = sum(len(ln["text"]) for pg in pages for ln in pg["lines"])
        if n and total / n < 25:
            raise scanned_problem(s)
        removed = _strip_furniture(pages)
        if removed:
            log(f"PDF: left out {removed} running head / page number line(s).")
        pages = _columns(pages)
        read, n = n, len(pages)
        events, images = [], {}
        outline = {}
        try:
            with PDFIUM_LOCK:
                toc_items = list(doc.get_toc(max_depth=4))
            for item in toc_items:
                t = re.sub(r"\s+", " ", (item.title or "")).strip()
                if t:
                    outline.setdefault(_norm(t), item.level + 1)
        except Exception:
            outline = {}
        sizes = Counter()
        for pg in pages:
            for ln in pg["lines"]:
                sizes[ln["size"]] += len(ln["text"])
        body = sizes.most_common(1)[0][0] if sizes else 10.0
        if _join_drop_caps(pages, body):
            sizes = Counter()
            for pg in pages:
                for ln in pg["lines"]:
                    sizes[ln["size"]] += len(ln["text"])
        fams = Counter()
        for pg in pages:
            for ln in pg["lines"]:
                for t, st in ln["runs"]:
                    if st is not None:
                        fams[st[3]] += len(t)
        base_fam = fams.most_common(1)[0][0] if fams else ""
        head_sizes = sorted({sz for sz in sizes if sz >= body * 1.25} | _small_heads(pages, body), reverse=True)
        level_of = {sz: i + 1 for i, sz in enumerate(head_sizes)}
        # running heads that repeat a heading (a chapter's title at the top of its pages)
        titles = {_norm(ln["text"]) for pg in pages for ln in pg["lines"] if ln["size"] in level_of}
        titles |= set(outline) | {_norm(meta["title"])}
        dropped = 0
        for pg in pages:
            keep_lines = []
            for ln in pg["lines"]:
                if ln["top"] > pg["h"] * 0.90 and ln["size"] <= body * 1.15 and _norm(ln["text"]) in titles:
                    dropped += 1
                    continue
                keep_lines.append(ln)
            pg["lines"] = keep_lines
        if dropped:
            log(f"PDF: left out {dropped} running head(s) repeating a chapter title.")
        skip_contents = bool(s.get("skip_contents"))
        lefts, first_in = _text_edges(pages, body)
        near = max(1.0, body * 0.15)         # (a line that starts with a quotation mark starts a little further in)
        from bf_core import PARA_CHAPTER_RE, is_label, with_language
        s_words = with_language(s, " ".join(ln["text"] for pg in pages[:40] for ln in pg["lines"])[:200000], meta)
        hyphens = _Hyphens(pages, s_words.get("_lang") or meta.get("language"))
        para, para_fmt = None, {}
        pic_n = 0
        left_now = [0.0]                     # the text's left edge on the page being read (for flush)
        set_in = {}                          # paragraphs that stand in from the margin (by id)
        verse_lines = {}                     # those of one line that isn't full: does it follow the one before without a space?
        book_started = False
        prev = None                          # the line before (it may be on the page before)
        # footnotes (BF-016): the markers met in the text, each {"sym", "page", "ev" (its paragraph's event, once
        # written), "done"}; the notes {"sym", "page", "parts"}; notes to write after a paragraph's event
        marks, notes_after, last_note, note_total = [], {}, [None], [0]
        unmatched = []
        textless, ocr_pages, ocr_pics, backgrounds, overlaid = [], set(), 0, 0, 0
        drawing_pages = []
        include = bool(s.get("include_images"))

        def flush():
            nonlocal para
            if para is not None:
                text = para["text"]
                xs = para.get("x0s") or []
                if keep and not para.get("item") and "align" not in para_fmt and xs:
                    # the whole paragraph sits in from the margin (a letter, a block quote): keep that
                    shift = min(xs) - left_now[0]
                    if (len(xs) >= 2 and shift >= 18) or shift >= 43:
                        steps = __import__("bf_keepfmt").indent_steps(shift / 72)
                        if steps:
                            para_fmt["indent"] = steps
                written = False
                if text.strip() and para.get("item"):
                    events.append(("item", text) + para["item"])
                    written = True
                elif text.strip():
                    events.append(("para", text, para_fmt) if keep and para_fmt else ("para", text))
                    written = True
                    if xs and min(xs) - left_now[0] > body * 0.8:
                        set_in[id(events[-1])] = events[-1]
                        if len(xs) == 1 and para.get("one"):
                            verse_lines[id(events[-1])] = para["one"]
                if written:
                    for m in para.get("marks", ()):
                        m["ev"] = len(events) - 1
                    notes_after.setdefault(len(events) - 1, []).extend(para.get("notes", ()))
                else:
                    for nd in para.get("notes", ()):
                        events.append(("__note__", nd))
                para = None

        def note_line(ln, markup, pi):
            """A line of the notes at the page bottom: a new note when it starts with a marker, else the next
            line of the note before (also one going on from the page before)."""
            runs = ln["runs"]
            first = next((k for k, (tx, st) in enumerate(runs) if tx.strip()), None)
            sym, rest = None, markup
            if first is not None:
                tx, st = runs[first]
                small = st is not None and st[4] <= ln["size"] * 0.85
                if (first in ln.get("sup", ()) or small) and _MARK.match(tx.strip()):
                    sym = tx.strip()
                    rest = _markup(runs[first + 1:], body, keep, base_fam,
                                   {k - first - 1 for k in ln.get("sup", ()) if k > first}).strip()
            if sym is None:
                m = _MARK_START.match(ln["text"])
                if m:
                    sym = m.group(1)
                    rest = re.sub(r"^((?:<[^>]+>)*)\s*" + re.escape(esc_(sym)) + r"[.)]?\s*", r"\1", markup, count=1)
            if sym is None and last_note[0] is not None:
                nd = last_note[0]
                prev_t = nd["parts"][-1] if nd["parts"] else ""
                if nd.get("hyph") or re.search(r"[A-Za-zÀ-ɏ]-$", prev_t) and re.match(r"[a-zß-ÿ]", ln["text"]):
                    nd["parts"][-1] = _HYPHEN_END.sub(r"\1", prev_t) + hyphens.joined(re.sub(r"<[^>]*>", "", prev_t), ln["text"]) + rest
                else:
                    nd["parts"].append(rest)
                nd["hyph"] = ln.get("hyph")
                return
            nd = {"sym": sym, "page": pi, "parts": [rest], "hyph": ln.get("hyph")}
            page_notes.append(nd)
            note_total[0] += 1
            last_note[0] = nd

        def place_notes(pi):
            """Each of this page's notes goes right after the paragraph with its marker: the first marker with the
            same sign not yet used, on this page or (a note going on from there) the pages before. A note
            whose marker isn't found stays after this page's text (as before) and is counted in a warning."""
            for nd in page_notes:
                m = None
                if nd["sym"] is not None:
                    here = [x for x in marks if not x["done"] and x["sym"] == nd["sym"] and x["page"] == pi]
                    before = [x for x in marks if not x["done"] and x["sym"] == nd["sym"] and x["page"] < pi]
                    m = here[0] if here else (before[-1] if before else None)
                if m is not None:
                    m["done"] = True
                    if m["ev"] is not None:
                        notes_after.setdefault(m["ev"], []).append(nd)
                    else:
                        m["para"].setdefault("notes", []).append(nd)
                else:
                    unmatched.append(nd)
                    if para is not None:
                        para.setdefault("notes", []).append(nd)
                    else:
                        events.append(("__note__", nd))

        inner = [g for pg in pages for g in _inner_gaps(pg["lines"], body)]
        inner = sorted(inner)[len(inner) // 2] if len(inner) >= 5 else None

        for pi, pg in enumerate(pages):
            lines = pg["lines"]
            page_notes = []
            if skip_contents and pi < max(3, n // 6) and _is_contents_page(pg):
                log(f"PDF: page {pg['no']} looks like a contents page and was left out.")
                continue
            if not lines:
                if pg["images"] or pg.get("drawn"):
                    textless.append(pg["no"])
                    if include:
                        flush()
                        pic_n += 1
                        name = f"page{pg['no']:03d}.jpg"
                        images[name] = _page_picture(pg)
                        events.append(("image", name))
                continue
            if pg.get("drawn", 0) >= 3 and _area(pg.get("drawn_box")) >= 0.1 * pg["w"] * pg["h"]:
                drawing_pages.append(pg["no"])
            body_lines = [ln for ln in lines if abs(ln["size"] - body) < 0.6]
            left = lefts[pi] if lefts[pi] is not None else min(ln["x0"] for ln in lines)
            right = max((ln["x1"] for ln in body_lines), default=max(ln["x1"] for ln in lines))
            left_now[0] = left
            width = max(1.0, right - left)
            gaps = [a["bot"] - b["top"] for a, b in zip(body_lines, body_lines[1:]) if 0 < a["bot"] - b["top"] < body * 3]
            gap = sorted(gaps)[len(gaps) // 2] if gaps else body * 0.3
            if inner:                          # (a page of short paragraphs with space between them: most of its gaps are such spaces)
                own = _inner_gaps(lines, body)
                gap = min(gap, sorted(own)[len(own) // 2] if len(own) >= 3 else inner)
            pics = []
            page_area = pg["w"] * pg["h"]
            for im in pg["images"]:
                vis = im.get("vis") or im["box"]
                hidden, over = _covering_text(pg, im)
                if hidden >= 2 and hidden >= over:
                    # a picture of text with its words in the PDF as a hidden layer (a scan with OCR): the
                    # words are read as text, so the picture would only print them a second time (BF-014)
                    ocr_pages.add(pg["no"])
                    if include:
                        ocr_pics += 1
                    continue
                if not include:
                    continue
                if (vis[2] - vis[0]) < 20 or (vis[3] - vis[1]) < 20:
                    continue
                im["over"] = over
                pics.append((vis[3], im))
            pics.sort(key=lambda p: -p[0])

            def take(im):
                nonlocal pic_n, backgrounds, overlaid
                data = _image_bytes(im["obj"], *(im.get("own") or (im["box"], im.get("vis"))))
                if not data:
                    return
                vis = im.get("vis") or im["box"]
                if im.get("over") and _area(vis) >= 0.85 * page_area and _plain_picture(data):
                    backgrounds += 1             # the page's paper colour / texture under its text
                    return
                if im.get("over"):
                    overlaid += 1
                flush()
                pic_n += 1
                name = f"picture{pic_n:03d}.{'png' if data[:4] == b'\x89PNG' else 'jpg'}"
                images[name] = data
                events.append(("image", name))

            for li, ln in enumerate(lines):
                while pics and pics[0][0] > ln["top"]:
                    take(pics.pop(0)[1])
                text = ln["text"]
                size = ln["size"]
                sup = ln.get("sup", set())
                markup = _markup(ln["runs"], body, keep, base_fam, sup).strip()
                is_head = size in level_of or _norm(text) in outline
                note = size <= body * 0.85 and ln["bot"] < pg["h"] * 0.3 and len(text) > 2 and not any(
                    # (small lines with the text going on under them - a poem, a quotation - aren't footnotes)
                    o["top"] <= ln["bot"] + 1 and abs(o["size"] - body) < 0.6 and o["x0"] < ln["x1"] and o["x1"] > ln["x0"] for o in lines[li + 1:])
                below = lines[li + 1] if li + 1 < len(lines) else next(iter(pages[pi + 1]["lines"]), None) if pi + 1 < n else None
                centred = abs((ln["x0"] - left) - (right - ln["x1"])) < body * 1.2 and (ln["x1"] - ln["x0"]) < width * 0.8
                if centred and ln["x0"] - left > body * 0.8 and any(
                        o is not None and o["page"] == ln["page"] and abs(o["x0"] - ln["x0"]) < 1 and o["size"] == size and
                        0 <= max(o["bot"], ln["bot"]) - min(o["top"], ln["top"]) <= gap + body * 0.6 and abs(o["x1"] - ln["x1"]) > 1
                        for o in (prev, below)):
                    centred = False            # (a line of a quotation that is set in from both sides, not a centred one)
                if is_head and pi < 3 and not book_started and _norm(text) == _norm(meta["title"]):
                    flush()                        # the book's own title on its title page: front text
                    events.append(("para", markup))
                    prev = ln
                    continue
                if below is not None and size < below["size"] and below["size"] in level_of and \
                        is_label(text, s_words) and (below["page"] != ln["page"] or
                                                     0 <= ln["bot"] - below["top"] < 3 * below["size"]) and not (
                            prev is not None and prev["page"] == ln["page"] and prev["size"] == size and abs(prev["x0"] - ln["x0"]) < 2 and
                            prev["bot"] - ln["top"] <= gap + body * 0.6):          # ("1409." as the last line of a note)
                    # "Chapter 2" in small letters above the chapter's title: its number line (it became the last words of the
                    # chapter before it)
                    flush()
                    events.append(("head", level_of[below["size"]], text))
                    prev = ln
                    book_started = True
                    continue
                if is_head:
                    lvl = level_of.get(size) or outline.get(_norm(text), 1)
                    if events and events[-1][0] == "head" and events[-1][1] == lvl and para is None and \
                            prev is not None and prev.get("head") and (
                                prev["page"] == ln["page"] and prev["bot"] - ln["top"] < size * 1.2 or
                                # (a long title goes on at the top of the next page: its first half was left out as an empty chapter)
                                prev["page"] != ln["page"] and li == 0 and prev["size"] == size and len(prev["text"]) > 12 and
                                not prev["text"].rstrip().endswith(_TERMINAL) and not is_label(text, s_words) and
                                not PARA_CHAPTER_RE.match(text) and _OPEN_TITLE.search(prev["text"])):
                        events[-1] = ("head", lvl, events[-1][2] + " " + text)
                    else:
                        flush()
                        events.append(("head", lvl, text))
                    ln["head"] = True
                    prev = ln
                    book_started = True
                    continue
                if note:
                    note_line(ln, markup, pi)
                    continue
                bullet = _BULLET.match(text) if not re.fullmatch(r"[\s*•·~#=\-–—]+", text) else None
                new = para is None or bool(bullet)
                off, ended = ln["x0"] - left, False
                if prev is not None and prev["page"] == ln["page"]:
                    ended = prev["bot"] - ln["top"] > gap + body * 0.6
                full, edge = False, right
                if prev is not None:                       # (the line before is full when this one's first word had no room in it)
                    edge = prev.get("right", right)
                    word = (ln.get("x2") or ln["x1"]) - ln["x0"]
                    full = prev["x1"] >= edge - width * 0.15 or prev["x1"] + word > edge - max(0.0, off) - body * 0.5
                if not full and off > body * 0.8 and (text[:1].islower() or prev is not None and in_prose(lines, li) and
                                                       not prev["text"].rstrip().endswith(_TERMINAL)):
                    # (set in from the right too: its own widest line)
                    full = prev is not None and prev["x1"] - prev["x0"] >= 0.8 * max(
                        o["x1"] - o["x0"] for o in lines if abs(o["x0"] - ln["x0"]) < 1.5 and o["size"] == size)
                open_end = prev is not None and not prev["text"].rstrip().endswith(_TERMINAL)
                off_prev = prev["x0"] - prev.get("left", left) if prev is not None else 0.0
                if not new and prev is not None and prev.get("hyph"):
                    pass                                       # (a word goes on in this line)
                elif not new and prev is not None and para.get("item") and not centred and not ended and \
                        full and abs(size - prev["size"]) <= 0.6 and \
                        (abs(off - para["text_x"]) < body * 0.5 or prev is para["line"] and
                         (off > para["mark_x"] + body * 0.3 and abs(off - first_in) > near or abs(off) < 2)):
                    para["text_x"] = off                       # the next line of a list item
                elif not new and para.get("item"):             # (the text after a list was joined to its last item)
                    new = True
                elif not new and prev is not None and not centred and not prev.get("centred") and not ended and \
                        off > body * 0.8 and abs(size - prev["size"]) <= 0.6 and off_prev > body * 0.8 and \
                        off <= off_prev + body * 0.3 and (full and open_end or abs(off - first_in) > near and
                                                         (full or open_end and off < off_prev - body * 0.3)):
                    pass            # the next line of a paragraph that is set in as a whole (every line became a paragraph)
                elif not new and prev is not None and first_in and abs(off) < 2 and off_prev > body * 0.8 and \
                        abs(off_prev - first_in) > near and not prev.get("centred") and len(para.get("x0s", ())) > 1:
                    new = True                                 # (the text goes on at the margin after such a paragraph)
                elif not new and prev is not None:
                    gap_here = prev["bot"] - ln["top"] if prev["page"] == ln["page"] else None
                    indent = ln["x0"] - left > body * 0.8 and not centred
                    short_prev = not full and prev["text"].rstrip().endswith(_TERMINAL)
                    if gap_here is not None and gap_here > gap + body * 0.6:
                        new = True
                    elif indent or short_prev or abs(size - prev["size"]) > 0.6:
                        new = True
                    elif not first_in and not full and abs(off) < 2 and off_prev > body * 0.8 and prev["x1"] < left + width * 0.6:
                        new = True                     # (back at the margin after a short line that was set in: a list of terms)
                    elif prev.get("centred") != centred and not (prev["text"] and not prev.get("centred") and
                                                                  prev["x1"] >= right - body):
                        new = True                     # a centred line after normal text, or the other way round
                    elif prev.get("centred") and centred:
                        new = True
                    elif (gap_here is None or gap_here < 0) and not first_in and _QUOTE_END.search(prev["text"].rstrip()) and \
                            _QUOTE_START.match(text):
                        new = True                     # (someone else speaks at the top of the next page)
                    elif gap_here is None and prev["text"].rstrip().endswith(_TERMINAL) and \
                            ln["x0"] - left > body * 0.8:
                        new = True
                if new:
                    flush()
                    para = {"text": markup, "x0s": [ln["x0"]]}
                    if not centred and abs(off - first_in) > near and ln["x1"] < right - width * 0.1:
                        para["one"] = "follows" if prev is not None and not ended and not prev.get("head") and (
                            prev["page"] != ln["page"] or 0 < prev["top"] - ln["top"] <= gap + body * 1.9) else "starts"
                    para_fmt = {}
                    if bullet:
                        mark = bullet.group(1)
                        mark = "•" if mark in _DOTS else mark
                        depth = max(0, min(3, int((ln["x0"] - left) // (body * 1.8))))
                        para = {"text": re.sub(r"^((?:<[^>]+>)*)\s*" + re.escape(esc_(bullet.group(1))) + r"\s*", r"\1",
                                               markup, count=1), "item": (mark, depth), "line": ln,
                                "mark_x": ln["x0"] - left, "text_x": (ln.get("x2") or ln["x0"]) - left}
                    if keep:
                        if centred:
                            para_fmt["align"] = "center"
                        elif ln["x0"] - left > width * 0.3:
                            para_fmt["align"] = "right" if ln["x1"] > right - body else ""
                        if not para_fmt.get("align"):
                            para_fmt.pop("align", None)
                else:
                    t = para["text"]
                    para.setdefault("x0s", []).append(ln["x0"])
                    if prev is not None and (prev.get("hyph") or re.search(r"[A-Za-zÀ-ɏ]-$", prev["text"]) and
                                             re.match(r"[a-zß-ÿ]", text)):
                        between = hyphens.joined(prev["raw"], text)
                        para["text"] = _HYPHEN_END.sub(r"\1", t) + between + markup
                    elif _CJK_GAP.search(re.sub(r"<[^>]*>", "", t)[-1:] + " " + text[:1]):
                        para["text"] = t + markup          # (Chinese and Japanese lines join without a space)
                    else:
                        para["text"] = t + " " + markup
                for k in sorted(sup):                          # footnote markers in this line (BF-016)
                    mt = ln["runs"][k][0].strip()
                    if _MARK.match(mt):
                        mk = {"sym": mt, "page": pi, "ev": None, "done": False, "para": para}
                        marks.append(mk)
                        para.setdefault("marks", []).append(mk)
                ln["centred"], ln["left"], ln["right"] = centred, left, right
                prev = ln
            while pics:
                take(pics.pop(0)[1])
            place_notes(pi)
        flush()
        # the notes go after the paragraphs with their markers
        out = []
        for k, ev in enumerate(events):
            if ev[0] != "__note__":
                out.append(ev)
            for nd in ([ev[1]] if ev[0] == "__note__" else []) + notes_after.get(k, []):
                body_t = " ".join(p for p in nd["parts"] if p).strip()
                mark = f"<super>{esc_(nd['sym'])}</super> " if nd["sym"] else ""
                if body_t or mark:
                    out.append(("para", mark + body_t, {"note": nd["sym"] or "*"}))    # (a footnote: Block.note)
        events = _poems(_work_info(out, set_in), verse_lines)
        if note_total[0]:
            placed = sum(1 for m in marks if m["done"])
            msg = f"PDF: {placed} footnote(s) placed after the paragraph with their marker."
            if unmatched:                       # (one whole message, so it can be translated - BF-002)
                pages_u = sorted({pages[nd["page"]]["no"] for nd in unmatched})
                where = ", ".join(map(str, pages_u[:8])) + ("..." if len(pages_u) > 8 else "")
                msg = (f"PDF: {placed} footnote(s) placed after the paragraph with their marker. WARNING: "
                       f"{len(unmatched)} note(s) whose marker wasn't found in the text (page(s) {where}) stay after "
                       "that page's text - check them.")
            log(msg)
        if ocr_pages:
            log(f"PDF: the text of {len(ocr_pages)} page(s) comes from OCR (a hidden text layer over scanned "
                "pages). BookForge used that text" + (f" and left the {ocr_pics} page scan(s) out, so the words "
                "aren't printed twice" if ocr_pics else "") + ". OCR can misread letters - check the text. "
                "Pictures that are part of a scanned page can't be taken out of it: choose “Keep the pages "
                "as they are” to print such pages exactly as they look.")
        if backgrounds:
            log(f"PDF: {backgrounds} page background(s) (an even paper colour or texture under the text) left out.")
        if overlaid:
            log(f"PDF: {overlaid} picture(s) have words printed on them in the PDF; those words follow the "
                "picture as text - check them.")
        if textless:
            where = ", ".join(map(str, textless[:10])) + ("..." if len(textless) > 10 else "")
            if include:
                log(f"PDF: {len(textless)} page(s) had no text (scans or drawings) and were kept as pictures: "
                    f"page(s) {where}.")
            else:
                log(f"WARNING: {len(textless)} page(s) of this PDF have no text - scans or drawings - and are "
                    f"left out of the book: page(s) {where}. Tick “Include pictures from the source” "
                    "to keep them as pictures, run the PDF through an OCR program to get their words, or "
                    "choose “Keep the pages as they are”.")
        if drawing_pages:
            where = ", ".join(map(str, drawing_pages[:10])) + ("..." if len(drawing_pages) > 10 else "")
            log(f"PDF: drawings made of lines and shapes (charts, diagrams, table borders) on page(s) {where} "
                "aren't brought into the book - only their words are. Choose “Keep the pages as they "
                "are” to print such pages exactly.")
        log(f"PDF: read {read} pages{f', {pic_n} picture(s)' if pic_n else ''}. Check the chapters and text - "
            "PDFs don't store paragraphs, so BookForge rebuilt them from the line positions.")
        return events, meta, images
    finally:
        if doc is not None:
            close_pdf(doc)                      # (closes its pages and text too, under the lock)
