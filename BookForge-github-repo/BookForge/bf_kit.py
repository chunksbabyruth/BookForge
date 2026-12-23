"""The print kit (BookForge 3.0, Experimental layout): what goes in the book's folder beside the printing files.

    draw(kind, w, h, ink, paper, accent)   a small drawing: how a binding looks, or a step of making it (Pillow image)
    guide(book, s, info, path)             "How to fold and bind it": a printed guide with this book's own numbers
    test_sheet(path, size)                 "Check my printer": one sheet, printed on both sides
    printer_says(...)                      what the answers about the test sheet mean for the settings

The guide is an ordinary little book, typeset by BookForge's own page maker, so every interface language prints right."""
import io
import os

from bf_i18n import N_, T

PT = 72.0
BINDINGS = [("glued", N_("Perfect binding"), N_("Folded sheets in a stack, glued along the spine")),
            ("sewn", N_("Sewn signatures"), N_("Small bundles of sheets, folded and sewn through the fold")),
            ("booklet", N_("Stapled booklet"), N_("All the sheets in one bundle, stapled in the middle")),
            ("shop", N_("Print shop"), N_("Pages in order and a cover: they bind it for you"))]


# ---------------------------------------------------------------- drawings
def draw(kind, w, h, ink="#3A342C", paper="#FFFDF6", accent="#1F8A7C"):
    """A drawing on a clear background, w x h pixels (made larger and scaled down: smooth lines)."""
    from PIL import Image, ImageDraw
    k = 4
    im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    W, H = w * k, h * k
    u = min(W / 100, H / 70)                               # (drawn in a 100 x 70 space, in the middle)
    ox, oy = (W - 100 * u) / 2, (H - 70 * u) / 2
    lw = max(k, round(1.3 * u))

    def P(*pts):
        return [(ox + x * u, oy + y * u) for x, y in pts]

    def poly(pts, fill=paper, line=ink):
        d.polygon(P(*pts), fill=fill)
        d.line(P(*pts, pts[0]), fill=line, width=lw, joint="curve")

    def line(*pts, fill=ink, width=lw):
        d.line(P(*pts), fill=fill, width=width, joint="curve")

    def dash(a, b, fill=accent, n=9):
        for i in range(0, n, 2):
            line((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n),
                 (a[0] + (b[0] - a[0]) * (i + 1) / n, a[1] + (b[1] - a[1]) * (i + 1) / n), fill=fill)

    def arrow(a, b, fill=accent):
        import math
        line(a, b, fill=fill, width=round(lw * 1.5))
        t = math.atan2(b[1] - a[1], b[0] - a[0])
        tip = [b] + [(b[0] - 5 * math.cos(t + s), b[1] - 5 * math.sin(t + s)) for s in (0.5, -0.5)]
        d.polygon(P(*tip), fill=fill)
    if kind == "glued":
        for i in range(9):                                 # a block of separate folded sheets, seen from the spine's end
            y = 16 + i * 4.2
            line((24, y), (80, y))
            line((24, y + 2.1), (80, y + 2.1))
            d.arc([ox + 21.6 * u, oy + y * u, ox + 26.4 * u, oy + (y + 2.1) * u], 90, 270, fill=ink, width=lw)
        d.rounded_rectangle([ox + 15 * u, oy + 13 * u, ox + 21 * u, oy + 56 * u], radius=2.5 * u, fill=accent)
    elif kind == "sewn":
        for b in range(3):                                 # three bundles, sheets one inside the other
            top = 10 + b * 17
            for j in range(3):
                g = j * 2.2
                line((82, top + g), (30 - 0 + g, top + g))
                d.arc([ox + (24 + g) * u, oy + (top + g) * u, ox + (36 + g) * u, oy + (top + 13 - g) * u], 90, 270, fill=ink, width=lw)
                line((30 + g, top + 13 - g), (82, top + 13 - g))
        line((22, 16), (22, 51), fill=accent, width=round(lw * 1.6))
        for b in range(3):
            line((22, 16.5 + b * 17), (36, 16.5 + b * 17), fill=accent, width=round(lw * 1.6))
    elif kind == "booklet":
        for j in range(4):
            g = j * 2.0
            line((50, 14 + g), (14, 26 + g), (14, 58 + g * 0.2 - 2))
            line((50, 14 + g), (86, 26 + g), (86, 58 + g * 0.2 - 2))
        poly([(50, 20), (86, 32), (86, 62), (50, 50)])
        poly([(50, 20), (14, 32), (14, 62), (50, 50)])
        for y in (28, 40):
            line((50, y - 3), (50, y + 3), fill=accent, width=round(lw * 2.2))
    elif kind == "shop":
        for i in range(4):
            poly([(20 + i * 3, 12 + i * 3), (52 + i * 3, 12 + i * 3), (52 + i * 3, 52 + i * 3), (20 + i * 3, 52 + i * 3)])
        for y in (28, 33, 38, 43):
            line((34, y), (56, y), fill=accent)
        arrow((68, 36), (90, 36))
    elif kind == "print":
        poly([(16, 14), (66, 14), (66, 52), (16, 52)])
        dash((41, 14), (41, 52))
        for x in (21, 46):
            for y in (22, 28, 34, 40):
                line((x, y), (x + 15, y))
        d.arc([ox + 60 * u, oy + 18 * u, ox + 90 * u, oy + 48 * u], 200, 100, fill=accent, width=round(lw * 1.5))
        arrow((76, 48.2), (69, 47))
    elif kind == "fold":
        poly([(48, 16), (48, 56), (14, 60), (14, 20)])
        poly([(48, 16), (48, 56), (70, 46), (70, 8)], fill="#EFE9DA")
        dash((48, 16), (48, 56))
        d.arc([ox + 40 * u, oy + 0 * u, ox + 84 * u, oy + 34 * u], 250, 20, fill=accent, width=round(lw * 1.5))
        arrow((83, 14), (82, 22))
    elif kind == "stack":
        for i in range(5):
            y = 50 - i * 7
            poly([(20, y), (62, y), (80, y - 10), (38, y - 10)])
        arrow((90, 20), (90, 46))
    elif kind == "clamp":
        poly([(30, 12), (74, 12), (74, 58), (30, 58)], fill="#EFE9DA")
        for i in range(8):
            line((33 + i * 5.4, 6), (33 + i * 5.4, 64))
        poly([(20, 16), (30, 16), (30, 62), (20, 62)], fill=accent)
        poly([(74, 16), (84, 16), (84, 62), (74, 62)], fill=accent)
        arrow((6, 38), (18, 38))
        arrow((98, 38), (86, 38))
    elif kind == "glue":
        poly([(30, 26), (76, 26), (76, 62), (30, 62)], fill="#EFE9DA")
        for i in range(8):
            line((33 + i * 5.6, 26), (33 + i * 5.6, 62))
        d.rounded_rectangle([ox + 30 * u, oy + 21 * u, ox + 62 * u, oy + 27 * u], radius=2 * u, fill=accent)
        poly([(60, 20), (66, 8), (72, 11), (66, 23)])
        line((70, 9), (80, -2 + 4), width=round(lw * 2.4))
    elif kind == "sew":
        poly([(50, 12), (88, 20), (88, 60), (50, 52)])
        poly([(50, 12), (12, 20), (12, 60), (50, 52)])
        for y in (18, 28, 38, 47):
            d.ellipse([ox + 48.7 * u, oy + (y - 1.3) * u, ox + 51.3 * u, oy + (y + 1.3) * u], fill=ink)
        line((50, 18), (56, 23), (50, 28), (44, 33), (50, 38), (56, 42), (50, 47), fill=accent, width=round(lw * 1.5))
    elif kind == "cover":
        poly([(12, 18), (44, 18), (44, 58), (12, 58)])
        poly([(44, 18), (54, 18), (54, 58), (44, 58)], fill=accent)
        poly([(54, 18), (88, 18), (88, 58), (54, 58)])
        for y in (28, 34):
            line((62, y), (80, y))
    elif kind == "trim":
        poly([(26, 10), (74, 10), (74, 60), (26, 60)], fill="#EFE9DA")
        poly([(26, 10), (66, 10), (66, 54), (26, 54)])
        dash((66, 4), (66, 66))
        dash((20, 54), (80, 54))
    return im.resize((w, h), Image.LANCZOS)


def png(kind, w=520, h=300):
    from PIL import Image
    pic = draw(kind, w, h)
    base = Image.new("RGB", pic.size, "white")
    base.paste(pic, (0, 0), pic)
    b = io.BytesIO()
    base.save(b, "PNG")
    return b.getvalue()


# ---------------------------------------------------------------- what this book is
def binding_of(s):
    """"glued", "sewn", "booklet" or "shop", from the settings."""
    if not s.get("fmt_impose"):
        return "shop"
    f = str(s.get("sig_format", ""))
    return "glued" if f.startswith("Perfect") else "booklet" if f.startswith("Booklet") else "sewn"


SETUPS = {                                                 # what choosing a binding by its picture sets
    "glued": {"fmt_impose": True, "sig_format": "Perfect bound (every sheet separate)"},
    "sewn": {"fmt_impose": True, "sig_format": "Standard signatures"},
    "booklet": {"fmt_impose": True, "sig_format": "Booklet (one signature)"},
    "shop": {"fmt_impose": False, "fmt_pdf": True, "fmt_cover": True}}


def setup(kind, s):
    new = dict(SETUPS[kind])
    if kind == "sewn" and not 1 <= int(s.get("sig_sheets") or 0) <= 12:
        new["sig_sheets"] = 4
    return new


# ---------------------------------------------------------------- the guide
def steps(s, info, pages, spine=None):
    """[(drawing, heading, [sentences])] for this book: every number is this book's own."""
    kind = binding_of(s)
    out = []
    if kind == "shop":
        return [("shop", T("Send it to the print shop"), [
            T("Give them the print PDF and the cover PDF. Ask them to print at actual size (100%), without “fit to page”."),
            T("Ask for one printed copy first, and look at the inside margin, the page numbers and the cover's spine.")])]
    sheets, sigs, plan = info.get("sheets") or 0, info.get("signatures") or 0, info.get("plan") or []
    side = T("Print the fronts file, put the stack back in the printer, then print the backs file.") \
        if not info.get("duplex", True) else T("Print on both sides of the paper.")
    out.append(("print", T("1. Print the sheets"), [
        T("This book is {0} sheets of paper.").format(sheets),
        side + " " + T("Choose actual size (100%), not “fit to page”."),
        T("Print the first two sheets, fold them and check that the pages follow each other before you print the rest.")]))
    fold = " ".join(T(x) for x in str(info.get("instructions") or "").split("\n") if x.strip())
    if kind == "glued":
        out += [
            ("fold", T("2. Fold every sheet"), [fold or T("Fold each sheet in half, one at a time."),
                                                T("Press the fold flat with a ruler or a bone folder.")]),
            ("stack", T("3. Stack them in order"), [
                T("Put the folded sheets on top of each other, first pages on top, all the folds on the same side."),
                T("Tap the folds on the table until they are level.")]),
            ("clamp", T("4. Clamp the stack"), [
                T("Hold the stack between two boards or heavy books, with the folds just showing."),
                T("Rough up the folds with sandpaper so the glue can grip.")]),
            ("glue", T("5. Glue the spine"), [
                T("Brush on a thin coat of flexible PVA glue, let it dry, then do it twice more."),
                T("Leave it clamped until it is dry: overnight is best.")])]
    elif kind == "booklet":
        out += [
            ("stack", T("2. Put the sheets together"), [
                T("Stack the sheets flat and in order, the first sheet on the outside.")]),
            ("fold", T("3. Fold the stack in half"), [fold or T("Fold the whole stack once."),
                                                      T("Press the fold flat with a ruler or a bone folder.")]),
            ("booklet", T("4. Staple the fold"), [
                T("Open the booklet flat, face down, and staple twice through the fold from the outside (a long stapler), or "
                  "sew it through three holes.")])]
    else:
        same = len(set(plan)) == 1
        out += [
            ("fold", T("2. Fold the signatures"), [
                (T("This book has {0} signatures (bundles) of {1} sheets each.").format(sigs, plan[0]) if same and plan else
                 T("This book has {0} signatures (bundles) of these sizes: {1} sheets.").format(sigs, ", ".join(map(str, plan)))),
                fold or T("Fold each signature in half."), T("Press the fold flat with a ruler or a bone folder.")]),
            ("sew", T("3. Punch and sew"), [
                T("Open a signature in the middle and punch the holes through the fold, at the same places in each one."),
                T("Sew the signatures to each other through the holes, in order, pulling the thread snug."),
                T("Tie off with a kettle stitch at the top and the bottom.")]),
            ("glue", T("4. Glue the spine"), [
                T("Press the sewn book, brush a thin coat of PVA glue on the spine, and let it dry overnight.")])]
    n = len(out) + 1
    if s.get("fmt_cover"):
        line = [T("Print the cover PDF at actual size (100%) on thicker paper and fold it at the two spine lines.")]
        if spine:
            line.append(T("Its spine is {0} inches wide ({1} mm). Measure your finished book first: if it is thicker or thinner, "
                          "type the real width in Print & Export, Book cover, and make the cover again.").format(
                f"{spine:.2f}", f"{spine * 25.4:.1f}"))
        line.append(T("Glue the spine of the book into the cover and press it until it is dry."))
        out.append(("cover", T("{0}. Put on the cover").format(n), line))
        n += 1
    if s.get("cut_marks") or s.get("guillotine_marks") or kind != "sewn":
        out.append(("trim", T("{0}. Trim the edges").format(n), [
            T("Cut the open edges straight with a sharp knife and a steel ruler, or ask a print shop to do it: many cut a "
              "book for a small price."), T("Never cut the spine side.")]))
    return out


def guide(book, s, info, path, pages, spine=None, log=lambda *a: None):
    """The printed guide, on the printer's own paper (Letter or A4)."""
    import bf_pdf
    from bf_core import Block, Book, Chapter, DEFAULTS
    import html
    blocks = []
    for kind, head, lines in steps(s, info or {}, pages, spine):
        blocks.append(Block("head", text=html.escape(head)))
        blocks.append(Block("image", image=png(kind), image_name=kind, img_width=22))
        blocks += [Block("item", text=html.escape(x), bullet="\u2022") for x in lines]
    ch = Chapter(title=T("How to fold and bind it"), blocks=blocks)
    b = Book(title=T("How to fold and bind it"), author="", chapters=[ch])
    a4 = str(s.get("sheet_size", "")).startswith("A") or str(s.get("sheet_unit", "")).startswith("mm")
    g = dict(DEFAULTS)
    g.update(page_size="Custom", custom_w=8.27 if a4 else 8.5, custom_h=11.69 if a4 else 11.0, margin_top=0.8, margin_bottom=0.8,
             margin_inner=1.0, margin_outer=1.0, font_family="Literata", body_size=11.0, line_spacing=1.35, title_size=20.0,
             sub_size=13.0, title_page=False, toc=False, bookplate="None", hyph_lang="Off", align="Left", pn_style="Plain",
             first_para_indent=False, indent=0.0, title_case="As written", chapter_label="None", para_space=4.0)
    if (book.title or "").strip():
        blocks.insert(0, Block("para", text="<b>" + html.escape(book.title) + "</b>" + (
            "  \u00b7  " + html.escape(T("{0} pages").format(pages)) if pages else ""), align="center"))
    return bf_pdf.build_pdf(b, g, path, log=log)


# ---------------------------------------------------------------- check my printer
def test_sheet(path, size=(792.0, 612.0)):
    """One sheet, front and back, the way round this book's sheets are. Held against the light, the back's cross shows on the
    front's scale how far off the back is; the arrow on the back shows which way the printer turns the paper."""
    from reportlab.pdfgen import canvas
    import bf_fonts  # noqa: F401
    W, H = size
    mm = PT / 25.4
    c = canvas.Canvas(path, pagesize=size)
    c.setTitle("BookForge printer test")

    def words(y, text, fs, bold=False):
        try:
            c.setFont("Helvetica-Bold" if bold else "Helvetica", fs)
            c.drawCentredString(W / 2, y, text)
        except Exception:                                      # noqa: BLE001
            pass

    def up(y):
        c.setLineWidth(3)
        c.line(W / 2 - 150, y, W / 2 - 150, y + 60)
        p = c.beginPath()
        p.moveTo(W / 2 - 162, y + 56)
        p.lineTo(W / 2 - 150, y + 82)
        p.lineTo(W / 2 - 138, y + 56)
        p.close()
        c.drawPath(p, stroke=0, fill=1)
    # ---- the front: the arrow, and a scale in millimetres
    words(H - 90, "1", 60, True)
    up(H - 130)
    c.setLineWidth(0.5)
    x0, y0 = W / 2, H / 2
    for i in range(-10, 11):
        n = 16 if i % 5 == 0 else 8
        c.line(x0 + i * mm, y0 - n, x0 + i * mm, y0 + n)
        c.line(x0 - n, y0 + i * mm, x0 + n, y0 + i * mm)
        if i % 5 == 0 and i:
            c.setFont("Helvetica", 7)
            c.drawCentredString(x0 + i * mm, y0 + 20, str(abs(i)))
            c.drawString(x0 + 20, y0 + i * mm - 2.5, str(abs(i)))
    c.showPage()
    # ---- the back: the arrow, and a cross exactly behind the scale's middle
    words(H - 90, "2", 60, True)
    up(H - 130)
    c.setLineWidth(1.2)
    c.line(x0 - 90, y0, x0 + 90, y0)
    c.line(x0, y0 - 90, x0, y0 + 90)
    c.showPage()
    c.save()
    return path


def printer_says(landscape, upright, right=0.0, up=0.0):
    """The answers about the test sheet: upright = turned over like a page in a book, the arrow on the back points up.
    right, up: where the back's cross falls on the front's scale, seen from the front (mm). Returns what is remembered
    about the printer: {"flip": "long" or "short", "right": mm, "up": mm} ("flip": the edge its paper turns over on)."""
    long_edge = upright != bool(landscape)                 # (turned like a page: a portrait sheet's long edge)
    return {"flip": "long" if long_edge else "short", "right": round(float(right), 1), "up": round(float(up), 1)}


def rotate_back(printer, landscape):
    """Do this sheet's backs have to be printed upside down for this printer?"""
    return (printer.get("flip") == "long") == bool(landscape)


def back_shift(printer):
    """How far the backs are moved so they fall behind the fronts: (points right, points up) as printed on the back."""
    return (printer.get("right") or 0.0) * PT / 25.4, -(printer.get("up") or 0.0) * PT / 25.4
