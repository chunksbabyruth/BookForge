"""BookForge pictures: reading picture files, sizes, thumbnails and cover art. No window code here.

Pictures are kept in the book as PNG, JPEG or GIF bytes, because every output (PDF, EPUB, Word, web page)
can use those. Other formats (BMP, TIFF, WebP...) are converted when they are added, and phone photos are
turned the right way up (their EXIF rotation is applied), so they never print sideways.
"""
import functools
import hashlib
import io
import os

PICTURE_FILES = [("Pictures", "*.png *.jpg *.jpeg *.gif *.bmp *.tif *.tiff *.webp"), ("All files", "*.*")]

# Where a picture goes (Block.img_place) and what the editor calls it
PLACES = [("", "In the text"), ("page", "On a page of its own"), ("full", "Full page, edge to edge")]
PLACE_NAMES = dict(PLACES)
ALIGNS = [("left", "Left"), ("center", "Centre"), ("right", "Right")]

# (3.0, GitHub issue #12) The picture types. Block.img_place says which one; Block.look (a dict, None = nothing set)
# holds what that type needs and the edges and looks (see LOOK). The first three are the placements above, as before.
TYPES = [
    ("", "In the text"),
    ("beside", "Text beside it"),
    ("shape", "Text round its shape"),
    ("half", "Half page"),
    ("page", "On a page of its own"),
    ("full", "Full page, edge to edge"),
    ("spread", "Across two pages"),
    ("opening", "Top of the chapter"),
    ("facing", "Full page before the chapter"),
    ("tail", "End of the chapter"),
    ("ornament", "Small decoration"),
    ("frame", "Frame round every page"),
    ("behind", "Behind the text"),
    ("front", "In front of the text"),
]
TYPE_NAMES = dict(TYPES)
NEW_TYPES = {k for k, _n in TYPES} - {"", "page", "full"}
WHOLE_PAGE = ("page", "full", "spread", "facing")            # (nothing else is printed on their pages)
WORDS_ON = ("page", "full", "spread", "half", "opening", "facing")   # can have words printed on them
SECTION_TYPES = ("", "page", "full")                         # what the front and back pages can use

# Block.look, by key. Edges and looks: fade "bottom" / "top" / "both" and fade_len (% of the height), soft (% of the
# shorter side the edges fade over), corner (% of the shorter side the corners are rounded by), oval, line "thin" /
# "medium" / "thick" and line_color, pale (% paler), bw, clear (white becomes paper). The types' own: at "top" /
# "bottom" (half), edge (half, facing: to the page's edges), side "left" / "right" / "outside" / "inside" and gap in
# points (beside, shape), fold in inches (spread), height as % of the page (opening), x / y / w as % of the page (behind,
# front), every (ornament: also prints as every section break), art, inset in inches and scope "book" / "chapter"
# (frame), words with words_at, words_size, words_color and words_back (words printed on the picture).
FADES = [("", "None"), ("bottom", "Bottom"), ("top", "Top"), ("both", "Top and bottom")]
LINES = {"thin": 0.004, "medium": 0.009, "thick": 0.018}     # of the shorter side
FRAMES = [("", "This picture"), ("double", "Two lines"), ("corners", "Corners"), ("rounded", "Rounded"),
          ("deco", "Stepped corners")]
DEFAULTS = {"fade": "", "fade_len": 40, "soft": 0, "corner": 0, "oval": False, "line": "", "line_color": "#000000",
            "pale": 0, "bw": False, "clear": False, "at": "top", "edge": False, "side": "left", "gap": 10, "fold": 0.0,
            "height": 42, "x": 25.0, "y": 25.0, "w": 50.0, "every": False, "art": "", "inset": 0.3, "scope": "book",
            "words": "", "words_at": "bottom", "words_size": 20, "words_color": "#FFFFFF", "words_back": ""}
EFFECTS = ("fade", "soft", "corner", "oval", "line", "pale", "bw", "clear")
LIMITS = {"fade_len": (5, 100), "soft": (0, 50), "corner": (0, 50), "pale": (0, 95), "gap": (0, 72), "fold": (0, 1.0),
          "height": (10, 90), "x": (-50, 100), "y": (-50, 100), "w": (2, 200), "inset": (0, 3.0), "words_size": (6, 144)}


def look(b, key):
    """A picture's setting (Block.look), checked: a number inside its limits, or the default."""
    v = (getattr(b, "look", None) or {}).get(key, DEFAULTS[key])
    if key in LIMITS:
        lo, hi = LIMITS[key]
        try:
            v = float(v)
        except (TypeError, ValueError):
            return DEFAULTS[key]
        return min(hi, max(lo, v)) if v == v else DEFAULTS[key]
    if key in ("line_color", "words_color"):
        v = str(v or "").strip()
        return v if len(v) == 7 and v[0] == "#" and all(c in "0123456789abcdefABCDEF" for c in v[1:]) else DEFAULTS[key]
    return v


def clean_look(d, place=""):
    """Only what is set and different from the default, for the type it is for: what a book keeps (None: nothing)."""
    own = {"half": ("at", "edge"), "facing": ("edge",), "beside": ("side", "gap"), "shape": ("side", "gap"), "spread": ("fold",),
           "opening": ("height",), "behind": ("x", "y", "w"), "front": ("x", "y", "w"), "ornament": ("every",),
           "frame": ("art", "inset", "scope")}.get(place, ())
    keep = set(EFFECTS) | {"fade_len", "line_color"} | set(own)
    if place in WORDS_ON:
        keep |= {k for k in DEFAULTS if k.startswith("words")}
    out = {k: v for k, v in (d or {}).items() if k in keep and v != DEFAULTS[k]}
    if not out.get("fade"):
        out.pop("fade_len", None)
    if not out.get("line"):
        out.pop("line_color", None)
    if not str(out.get("words") or "").strip():
        for k in [k for k in out if k.startswith("words")]:
            del out[k]
    return out or None


def new_kind(b):
    """A picture that uses something BookForge 3.0 added (an older BookForge can't print it)."""
    return b.kind == "image" and (b.img_place in NEW_TYPES or bool(getattr(b, "look", None)))


def has_effects(b):
    return any(look(b, k) for k in EFFECTS)
COVER_FITS = ["Fill the panel (edges may be trimmed)", "Fit inside the panel (whole picture shows)"]

_KEEP = {"PNG", "JPEG", "GIF"}


def _pil():
    from PIL import Image, ImageOps
    return Image, ImageOps


def kind(data):
    """'png' / 'jpg' / 'gif' for bytes BookForge keeps as they are, else None."""
    if not data:
        return None
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:3] == b"\xff\xd8\xff":
        return "jpg"
    if data[:4] == b"GIF8":
        return "gif"
    return None


_checked = {}                  # a picture's sha1 -> ("ok" / "part" / "bad", what can be read of a damaged one)


def check(data):
    """Can the whole picture be read? ("ok" / "part" / "bad", the part of a damaged one as PNG or None). One picture that was cut off
    in a download stopped the whole book: only its first bytes were looked at before the pages were made."""
    if not data:
        return "bad", None
    key = hashlib.sha1(data).digest()
    if key not in _checked:
        Image, _ = _pil()
        try:
            im = Image.open(io.BytesIO(data))
            if im.format == "JPEG":
                im.draft("L", (1, 1))              # (read to its end, but unpacked small: several times faster)
            im.load()
            _checked[key] = "ok", None
        except Exception:
            _checked[key] = _rescued(data)
    return _checked[key]


def _rescued(data):
    from PIL import ImageFile
    Image, _ = _pil()
    was = ImageFile.LOAD_TRUNCATED_IMAGES
    ImageFile.LOAD_TRUNCATED_IMAGES = True
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
        out = io.BytesIO()
        if im.format == "JPEG":
            im.save(out, "JPEG", quality=95, subsampling=0)
        else:
            see = im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info
            box = im.getbbox()
            if box is None:                        # (nothing came of it but black)
                return "bad", None
            done = im.convert("RGBA" if see else "RGB")
            if box[3] < im.height:                 # (what is missing stays white, not a black block)
                done.paste((255, 255, 255) + (0,) * see, (0, box[3], im.width, im.height))
            done.save(out, "PNG")
        return "part", out.getvalue()
    except Exception:
        return "bad", None
    finally:
        ImageFile.LOAD_TRUNCATED_IMAGES = was


def whole(data):
    """The picture, or what can be read of a damaged one. Raises ValueError if nothing can."""
    state, part = check(data)
    if state == "bad":
        raise ValueError("not a picture that can be read")
    return data if part is None else part


def normalise(data, name="picture"):
    """Picture bytes -> (bytes BookForge can use everywhere, name). Raises ValueError with a plain message."""
    Image, ImageOps = _pil()
    if check(data)[0] == "part":
        data = check(data)[1]
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
    except Exception as e:
        raise ValueError(f"“{name}” isn't a picture BookForge can read ({type(e).__name__})") from e
    fmt = (im.format or "").upper()
    try:
        orient = im.getexif().get(0x0112, 1)
    except Exception:
        orient = 1
    if fmt in _KEEP and orient in (None, 1):
        return data, name
    if getattr(im, "n_frames", 1) > 1:
        im.seek(0)
    im = ImageOps.exif_transpose(im)
    alpha = im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info)
    icc = {"icc_profile": im.info["icc_profile"]} if im.info.get("icc_profile") else {}
    out = io.BytesIO()
    if alpha or fmt in ("PNG", "GIF", "BMP", "TIFF"):
        im = im.convert("RGBA" if alpha else "RGB")
        im.save(out, "PNG", optimize=True, **icc)
        ext = "png"
    else:                                   # photos (JPEG turned upright, WebP...)
        if im.mode not in ("RGB", "L", "CMYK"):
            im = im.convert("RGB")
        im.save(out, "JPEG", quality=92, subsampling=0, **icc)
        ext = "jpg"
    base = os.path.splitext(name)[0] or "picture"
    return out.getvalue(), f"{base}.{ext}"


def cut_and_turned(data, left, top, right, bottom, turn, mirrored, over):
    """The part of a picture that is shown (cut off: % of its width and height), turned clockwise and mirrored; None if it can't be."""
    Image, ImageOps = _pil()
    try:
        im = Image.open(io.BytesIO(whole(data)))
        jpeg = im.format == "JPEG"
        icc = {"icc_profile": im.info["icc_profile"]} if im.info.get("icc_profile") else {}
        if im.mode in ("P", "PA", "1", "I", "F", "I;16"):
            im = im.convert("RGBA" if "transparency" in im.info else "RGB")
        w, h = im.size
        box = (round(w * left / 100), round(h * top / 100), round(w * (100 - right) / 100), round(h * (100 - bottom) / 100))
        if box[2] - box[0] < 1 or box[3] - box[1] < 1:
            return None
        im = im.crop(box)
        if mirrored:
            im = ImageOps.mirror(im)
        if over:
            im = ImageOps.flip(im)
        if turn:
            if turn % 90 == 0:
                im = im.transpose({90: Image.Transpose.ROTATE_270, 180: Image.Transpose.ROTATE_180, 270: Image.Transpose.ROTATE_90}[int(turn)])
            else:                                          # (the corners stay paper)
                im, jpeg = im.convert("RGBA").rotate(-turn, expand=True, resample=Image.BICUBIC), False
        out = io.BytesIO()
        if jpeg:
            im.save(out, "JPEG", quality=95, subsampling=0, **icc)
        else:
            im.save(out, "PNG", **icc)
        return out.getvalue()
    except Exception:
        return None


def is_animated(data):
    """True for a picture with several frames (an animated GIF, WebP or PNG)."""
    if not data:
        return False
    Image, _ = _pil()
    try:
        im = Image.open(io.BytesIO(data))
        return getattr(im, "n_frames", 1) > 1
    except Exception:
        return False


def print_still(data):
    """The picture to print: an animated picture's first frame that shows something (the first frame of some GIFs
    is empty or a single colour), as PNG; any other picture as it is. E-books and web pages keep the animation."""
    data = whole(data)
    if not is_animated(data):
        return data
    Image, _ = _pil()
    im = Image.open(io.BytesIO(data))
    chosen = None
    for k in range(min(getattr(im, "n_frames", 1), 200)):
        im.seek(k)
        fr = im.convert("RGBA")
        if chosen is None:
            chosen = fr
        lo, hi = fr.convert("L").getextrema()
        if fr.getchannel("A").getextrema()[1] > 0 and hi - lo > 8:
            chosen = fr
            break
    out = io.BytesIO()
    chosen.save(out, "PNG")
    return out.getvalue()


def read_picture(path):
    """A picture file -> (bytes, file name). Raises ValueError with a plain message."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError as e:
        raise ValueError(f"the picture couldn't be opened ({e.strerror or e})") from e
    return normalise(data, os.path.basename(path))


def size(data):
    """(width, height) in pixels, or None."""
    try:
        Image, _ = _pil()
        with Image.open(io.BytesIO(data)) as im:
            return im.size
    except Exception:
        return None


def thumbnail(data, max_w, max_h):
    """A small RGB(A) PIL image of the picture, or None."""
    try:
        Image, _ = _pil()
        im = Image.open(io.BytesIO(whole(data)))
        if getattr(im, "n_frames", 1) > 1:
            im.seek(0)
        im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "PA", "P") else "RGB")
        im.thumbnail((max(1, int(max_w)), max(1, int(max_h))))
        return im
    except Exception:
        return None


def _ramp(n, a, b, invert=False):
    """A smooth 0-255 ramp n pixels long: 0 up to a, 255 from b on (positions 0-1)."""
    out = []
    for i in range(n):
        t = ((i + 0.5) / n - a) / max(1e-6, b - a)
        t = min(1.0, max(0.0, t))
        t = t * t * (3 - 2 * t)
        out.append(int(round(255 * (1 - t if invert else t))))
    return out


def _mask_v(size, values):
    Image, _ = _pil()
    m = Image.new("L", (1, len(values)))
    m.putdata(values)
    return m.resize(size, Image.BILINEAR)


def _mask_h(size, values):
    Image, _ = _pil()
    m = Image.new("L", (len(values), 1))
    m.putdata(values)
    return m.resize(size, Image.BILINEAR)


@functools.lru_cache(maxsize=48)
def _finished(key, data_ref, items, cap):
    from PIL import ImageChops, ImageDraw
    Image, _ = _pil()
    o = dict(items)
    im = Image.open(io.BytesIO(data_ref.data))
    if im.mode == "CMYK":
        im = im.convert("RGB")
    im = im.convert("RGBA")
    if max(im.size) > cap:
        k = cap / max(im.size)
        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    w, h = im.size
    short = min(w, h)
    alpha = im.getchannel("A")
    rgb = im.convert("RGB")
    if o.get("bw"):
        rgb = rgb.convert("L").convert("RGB")
    if o.get("clear"):                                    # white becomes paper: the lighter, the more see-through
        r, g, b = rgb.split()
        low = ImageChops.darker(ImageChops.darker(r, g), b)
        alpha = ImageChops.multiply(alpha, low.point([255 if v <= 205 else max(0, round(255 * (250 - v) / 45))
                                                      for v in range(256)]))
    shape = None
    corner, soft = float(o.get("corner") or 0), float(o.get("soft") or 0)
    lw = max(1, round(short * LINES.get(o.get("line"), 0))) if o.get("line") in LINES else 0
    if o.get("oval") or corner:
        big = Image.new("L", (w * 2, h * 2), 0)           # (twice the size, then half: smooth edges)
        dr = ImageDraw.Draw(big)
        box = (0, 0, w * 2 - 1, h * 2 - 1)
        if o.get("oval"):
            dr.ellipse(box, fill=255)
        else:
            dr.rounded_rectangle(box, radius=short * 2 * corner / 100, fill=255)
        shape = big.resize((w, h), Image.LANCZOS)
    if lw:                                                # a line round it, inside its edge
        ring = Image.new("L", (w * 2, h * 2), 0)
        dr = ImageDraw.Draw(ring)
        box = (0, 0, w * 2 - 1, h * 2 - 1)
        if o.get("oval"):
            dr.ellipse(box, outline=255, width=lw * 2)
        elif corner:
            dr.rounded_rectangle(box, radius=short * 2 * corner / 100, outline=255, width=lw * 2)
        else:
            dr.rectangle(box, outline=255, width=lw * 2)
        ring = ring.resize((w, h), Image.LANCZOS)
        rgb.paste(Image.new("RGB", (w, h), o.get("line_color") or "#000000"), (0, 0), ring)
        alpha = ImageChops.lighter(alpha, ring)
    if shape is not None:
        alpha = ImageChops.multiply(alpha, shape)
    if soft:
        r_ = short * soft / 100
        if shape is not None:
            from PIL import ImageFilter
            k = max(1, round(max(w, h) / 600))            # (blurred small: the same soft edge, much quicker)
            sm = Image.new("L", (max(1, w // k), max(1, h // k)), 0)
            dr = ImageDraw.Draw(sm)
            q = r_ / k * 0.75
            box = (q, q, sm.width - 1 - q, sm.height - 1 - q)
            if box[2] > box[0] and box[3] > box[1]:
                if o.get("oval"):
                    dr.ellipse(box, fill=255)
                else:
                    dr.rounded_rectangle(box, radius=max(1, min(sm.size) * corner / 100), fill=255)
            alpha = ImageChops.multiply(alpha, sm.filter(ImageFilter.GaussianBlur(max(0.5, r_ / k / 2.5)))
                                        .resize((w, h), Image.BICUBIC))
        else:
            fx, fy = r_ / w, r_ / h
            hx = [min(a, b) for a, b in zip(_ramp(w, 0, fx), _ramp(w, 1 - fx, 1, True))]
            hy = [min(a, b) for a, b in zip(_ramp(h, 0, fy), _ramp(h, 1 - fy, 1, True))]
            alpha = ImageChops.multiply(alpha, ImageChops.multiply(_mask_h((w, h), hx), _mask_v((w, h), hy)))
    if o.get("fade"):
        n = max(0.05, min(1.0, float(o.get("fade_len") or 40) / 100))
        if o["fade"] in ("bottom", "both"):
            alpha = ImageChops.multiply(alpha, _mask_v((w, h), _ramp(h, 1 - n, 1, True)))
        if o["fade"] in ("top", "both"):
            alpha = ImageChops.multiply(alpha, _mask_v((w, h), _ramp(h, 0, n)))
    if o.get("pale"):
        k = 1 - float(o["pale"]) / 100
        alpha = alpha.point([round(v * k) for v in range(256)])
    out = io.BytesIO()
    if alpha.getextrema()[0] == 255:
        rgb.save(out, "PNG", compress_level=3)
    else:
        rgb.putalpha(alpha)
        rgb.save(out, "PNG", compress_level=3)
    return out.getvalue()


class _Data:
    """Picture bytes that count as the same for the cache when the key beside them is."""
    __slots__ = ("data",)

    def __init__(self, data):
        self.data = data

    def __hash__(self):
        return 0

    def __eq__(self, other):
        return isinstance(other, _Data)


def finish(b, inches=None):
    """(3.0) The picture as it prints: an animated one as a still, with its edges and looks (Block.look). Without any
    it is the picture's own bytes, untouched. inches: how big its longer side prints - a picture with looks is kept
    at 300 dots per inch of that at most, so a big photo doesn't make a huge file."""
    data = print_still(b.image)
    if not has_effects(b):
        return data
    items = tuple((k, look(b, k)) for k in EFFECTS + ("fade_len", "line_color") if look(b, k))
    cap = 3600 if not inches else int(min(4800, max(600, 300 * inches)))
    cap = -(-cap // 100) * 100
    return _finished(hashlib.sha1(data).hexdigest(), _Data(data), items, cap)


@functools.lru_cache(maxsize=24)
def _outline(digest, data, rows):
    Image, _ = _pil()
    im = Image.open(io.BytesIO(data.data))
    im = im.convert("RGBA")
    k = 240 / max(im.size)
    if k < 1:
        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.BILINEAR)
    a = im.getchannel("A")
    if a.getextrema()[0] < 40:
        ink = a.point(lambda v: 255 if v > 40 else 0)                      # (what can be seen of it)
    else:
        lum = im.convert("RGB").convert("L")
        ink = lum.point(lambda v: 255 if v < 238 else 0)                   # (nearly white: it prints as paper)
    W, H = im.size
    out = []
    for r in range(rows):
        y0 = int(r * H / rows)
        box = ink.crop((0, y0, W, max(y0 + 1, int((r + 1) * H / rows)))).getbbox()
        out.append(None if box is None else (box[0] / W, box[2] / W))
    return tuple(out)


def outline(b, rows=60):
    """(3.0) A picture's own shape: for each of `rows` strips from the top, (left, right) of what can be seen of it as parts of
    its width, or None. See-through and nearly white edges are not part of it."""
    data = finish(b)
    return _outline(hashlib.sha1(data).hexdigest(), _Data(data), rows)


def frame_art(kind, w, h, color="#333333"):
    """(3.0) One of BookForge's own page frames as lines to draw in a w x h box: [("line", x0, y0, x1, y1, width) |
    ("arc", x0, y0, x1, y1, start, extent, width)], 0,0 = bottom left. All sizes in points."""
    out = []

    def rect(d, lw):
        out.extend([("line", d, d, w - d, d, lw), ("line", w - d, d, w - d, h - d, lw),
                    ("line", w - d, h - d, d, h - d, lw), ("line", d, h - d, d, d, lw)])

    def rounded(d, r, lw):
        out.extend([("line", d + r, d, w - d - r, d, lw), ("line", w - d, d + r, w - d, h - d - r, lw),
                    ("line", w - d - r, h - d, d + r, h - d, lw), ("line", d, h - d - r, d, d + r, lw),
                    ("arc", d, d, d + 2 * r, d + 2 * r, 180, 90, lw),
                    ("arc", w - d - 2 * r, d, w - d, d + 2 * r, 270, 90, lw),
                    ("arc", w - d - 2 * r, h - d - 2 * r, w - d, h - d, 0, 90, lw),
                    ("arc", d, h - d - 2 * r, d + 2 * r, h - d, 90, 90, lw)])
    if kind == "corners":
        n = min(w, h) * 0.16
        for d, lw, m in ((0.75, 1.5, n), (5, 0.6, n * 0.8)):
            for sx in (0, 1):
                for sy in (0, 1):
                    x, y = (d, w - d)[sx], (d, h - d)[sy]
                    out.append(("line", x, y, x + (m if not sx else -m), y, lw))
                    out.append(("line", x, y, x, y + (m if not sy else -m), lw))
    elif kind == "rounded":
        rounded(0.75, 16, 1.5)
        rounded(5, 12, 0.5)
    elif kind == "deco":
        rect(6, 0.5)
        n = 16
        for d, lw in ((0.75, 1.4),):
            pts = [(d + n, d), (w - d - n, d), (w - d - n, d + n / 2), (w - d - n / 2, d + n / 2),
                   (w - d - n / 2, d + n), (w - d, d + n), (w - d, h - d - n), (w - d - n / 2, h - d - n),
                   (w - d - n / 2, h - d - n / 2), (w - d - n, h - d - n / 2), (w - d - n, h - d), (d + n, h - d),
                   (d + n, h - d - n / 2), (d + n / 2, h - d - n / 2), (d + n / 2, h - d - n), (d, h - d - n),
                   (d, d + n), (d + n / 2, d + n), (d + n / 2, d + n / 2), (d + n, d + n / 2)]
            for a, b in zip(pts, pts[1:] + pts[:1]):
                out.append(("line", a[0], a[1], b[0], b[1], lw))
        out[:4] = [("line", n + 4, 5, w - n - 4, 5, 0.5), ("line", w - 5, n + 4, w - 5, h - n - 4, 0.5),
                   ("line", w - n - 4, h - 5, n + 4, h - 5, 0.5), ("line", 5, h - n - 4, 5, n + 4, 0.5)]
    else:                                                 # "double"
        rect(1, 1.6)
        rect(5.5, 0.5)
    return out


def natural_box(b, iw, ih, fw, fh, pw, ph, unit=72, gutter=0.0):
    """(3.0) How big this picture prints, (width, height) of the whole picture before anything is trimmed, by its type;
    sizes as for picture_scale. The PDF, the Picture window and Forgemaster's checks all go by it."""
    place, pct = b.img_place, int(b.img_width or 0)
    u = unit / 72

    def cover(w, h):
        k = max(w / iw, h / ih)
        return iw * k, ih * k

    def inside(w, h):
        k = min(w / iw, h / ih)
        return iw * k, ih * k
    if place == "spread":
        return cover(2 * (pw - look(b, "fold") * unit), ph)
    if place == "facing":
        return cover(pw, ph) if look(b, "edge") else inside(fw, fh)
    if place == "half":
        return cover(pw, ph / 2) if look(b, "edge") else inside(fw, fh * 0.5)
    if place == "opening":
        return cover(pw, ph * look(b, "height") / 100)
    if place in ("behind", "front"):
        w = pw * look(b, "w") / 100
        return w, w * ih / iw
    if place == "frame":
        d = 2 * look(b, "inset") * unit
        return max(1.0, pw - d), max(1.0, ph - d)
    if place in ("beside", "shape"):
        w = fw * min(70, max(10, pct or 40)) / 100
        return inside(w, fh * 0.85)
    if place == "tail":
        return inside(fw * min(100, max(5, pct or 35)) / 100, fh * 0.5)
    if place == "ornament":
        return inside(fw * min(100, max(3, pct or 20)) / 100, 86 * u if not pct else fh * 0.3)
    k = picture_scale(iw, ih, pct, place, fw, fh, pw, ph, unit)
    return iw * k, ih * k


def draw(canv, data, x, y, w, h):
    """Draw a picture (its file's bytes) on a page. ReportLab unpacks it to give it a name, and its reader refers to itself, so nothing
    would let go of the unpacked picture for long: a book with 450 pictures took almost 2 GB of memory."""
    from reportlab.lib.utils import ImageReader
    img = ImageReader(io.BytesIO(data))
    canv.drawImage(img, x, y, w, h, mask="auto")
    let_go(img)


def let_go(img):
    """Free what a ReportLab ImageReader has unpacked."""
    img._data = img._dataA = img._image = None


def fit_box(iw, ih, bx, by, bw, bh, fill):
    """Where to draw an iw x ih picture in the box (bx, by, bw, bh): (x, y, w, h).
    fill=True covers the whole box (edges are trimmed); fill=False shows the whole picture inside it."""
    k = (max if fill else min)(bw / iw, bh / ih)
    w, h = iw * k, ih * k
    return bx + (bw - w) / 2, by + (bh - h) / 2, w, h


def picture_scale(iw, ih, pct, place, fw, fh, pw, ph, unit=72):
    """How big one pixel of an iw x ih picture is on the page, in the units of the other sizes (points
    with unit=72, inches with unit=1). fw/fh = the text area, pw/ph = the page. The PDF uses these rules."""
    if place == "full":
        return max(pw / iw, ph / ih)
    if place == "page":
        return min(fw * pct / 100 / iw, fh / ih) if pct else min(fw / iw, fh / ih)
    k = fw * min(100, max(5, pct)) / 100 / iw if pct else min(fw / iw, fh * 0.65 / ih, 1.5 * unit / 72)
    return min(k, (fh - 16 * unit / 72) / ih)          # never taller than the text area


def cover_art(book, s, which):
    """Bytes of the front or back cover picture ('front' / 'back'), or None. Uses the file chosen in the
    settings; if that file is missing (e.g. a project opened on another computer), the copy saved inside
    the project. Raises ValueError if a chosen file exists but isn't a picture."""
    path = (s.get(f"cover_{which}_image") or "").strip()
    if not path:
        return None
    if os.path.isfile(path):
        return read_picture(path)[0]
    return getattr(book, f"cover_{which}", None) or None
