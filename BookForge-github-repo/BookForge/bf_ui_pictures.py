"""The Picture window (BookForge 3.0, GitHub issue #12): what kind of picture it is, its size and place, its edges and
looks, the words on it - with a sample of the real page, made by BookForge's own page maker, that follows every change.

    PictureWindow(editor, key, block)   the window for one picture of the Book Editor (one at a time)
    picture_menu(editor, line, event)   the menu of a right click on a picture

Both interface layouts use this window, so a picture set in one is the same picture in the other. What it sets is only
Block.img_place, img_width, align and look (bf_pictures); nothing here knows how a page is made.
"""
import dataclasses
import os
import queue
import shutil
import tempfile
import threading
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk

import bf_edit
import bf_i18n
import bf_pictures
import bf_theme as th
import bf_ui_kit as kit
import bf_ui_shell as shell
from bf_core import page_size_inches
from bf_i18n import N_, T
from bf_pictures import DEFAULTS, TYPES, look
from bf_ui_forge import buttons_row, place, wrapping

ABOUT = {
    "": N_("Where it stands in the text, on lines of its own."),
    "beside": N_("The text goes on beside it. On a page without room for it, the text runs on and the picture waits for "
                 "the next page."),
    "shape": N_("As beside it, but the words follow the picture's own outline. For a picture with a see-through or white "
                "background, or with an oval edge (Edges and looks)."),
    "half": N_("The top or the bottom half of a page, with the text on the other half."),
    "page": N_("Alone on a page, inside the margins."),
    "full": N_("Alone on a page, to the edges. The edges may be trimmed; home printers leave a thin white border."),
    "spread": N_("Half on a left-hand page, half on the right-hand page facing it. The text runs on until the next "
                 "left-hand page."),
    "opening": N_("Across the top of the chapter's first page, to the edges, with the chapter's title below it."),
    "facing": N_("On the left-hand page facing the chapter's first page."),
    "tail": N_("Below the chapter's last line. It gets a little smaller when that keeps it on the page."),
    "ornament": N_("Small, on a line of its own, like a section break."),
    "frame": N_("Round the text of every page, behind it. Use a picture that is empty in the middle, or one of BookForge's "
                "own frames below."),
    "behind": N_("On the page this place in the text is printed on, under its words. The text doesn't move."),
    "front": N_("On the page this place in the text is printed on, over its words. The text doesn't move, so make sure "
                "the picture covers nothing."),
}
SIDES = [("left", N_("Left")), ("right", N_("Right")), ("outside", N_("Outside edge")), ("inside", N_("At the fold"))]
AT = [("top", N_("Top of the page")), ("bottom", N_("Bottom of the page"))]
SCOPES = [("book", N_("The whole book")), ("chapter", N_("This chapter"))]
LINE_NAMES = [("", N_("No line")), ("thin", N_("Thin line")), ("medium", N_("Medium line")), ("thick", N_("Thick line"))]
WORDS_AT = [("top", N_("Top")), ("middle", N_("Middle")), ("bottom", N_("Bottom"))]
BACKS = [("", N_("Nothing")), ("dark", N_("A dark band")), ("light", N_("A light band"))]
# what a type starts with (taken off again when another type is chosen, unless it was changed)
STARTS = {"opening": {"fade": "bottom", "fade_len": 45}, "behind": {"pale": 70}}
SIZED = ("", "page", "beside", "shape", "tail", "ornament")             # types with a size of their own (% of the text width)
ALIGNED = ("", "page", "half", "tail", "ornament")
AUTO = {"beside": 40, "shape": 40, "tail": 35, "ornament": 20}              # what "Automatic" is, for the types where it is a width


def type_drawing(kind, w, h, scale=1.0):
    """A small drawing of a picture type: the page (or two), its lines of text, the picture in teal. A Pillow image."""
    from PIL import Image, ImageDraw
    k = 4
    W, H = int(w * scale) * k, int(h * scale) * k
    C = th.C
    im = Image.new("RGB", (W, H), C["bg.surface"])
    d = ImageDraw.Draw(im)
    line, page, edge, pic = C["text.muted"], C["bg.app"], C["border.strong"], C["accent.primary"]
    two = kind in ("spread", "facing")
    ph = H - 2 * k
    pw = int(ph * 0.72)
    x0 = (W - (2 * pw if two else pw)) // 2
    pages = [(x0, k, x0 + pw, k + ph)] + ([(x0 + pw, k, x0 + 2 * pw, k + ph)] if two else [])
    for p in pages:
        d.rectangle(p, fill=page, outline=edge, width=max(1, k // 2))
    m, n = pw * 0.14, 8

    def lines(p, y0=0.1, y1=0.92, x_from=0.0, x_to=1.0):
        px0, py0, px1, py1 = p
        a, b = px0 + m, px1 - m
        for i in range(n + 1):
            y = y0 + (0.92 - 0.1) * i / n
            if y > y1 + 1e-6:
                break
            yy = py0 + (py1 - py0) * y
            d.line([a + (b - a) * x_from, yy, a + (b - a) * x_to, yy], fill=line, width=max(1, int(k * 0.8)))

    def box(p, fx0, fy0, fx1, fy1):
        px0, py0, px1, py1 = p
        d.rectangle([px0 + (px1 - px0) * fx0, py0 + (py1 - py0) * fy0, px0 + (px1 - px0) * fx1,
                     py0 + (py1 - py0) * fy1], fill=pic)
    p = pages[-1]
    if kind == "spread":
        box((pages[0][0], pages[0][1], pages[1][2], pages[1][3]), 0.02, 0.02, 0.98, 0.98)
        d.line([pages[0][2], k, pages[0][2], k + ph], fill=page, width=max(1, k // 2))
    elif kind == "facing":
        box(pages[0], 0.05, 0.03, 0.95, 0.97)
        lines(p, 0.3)
        d.line([p[0] + pw * 0.3, p[1] + ph * 0.18, p[2] - pw * 0.3, p[1] + ph * 0.18], fill=C["text.primary"], width=k)
    elif kind == "full":
        box(p, 0.03, 0.02, 0.97, 0.98)
    elif kind == "page":
        box(p, 0.16, 0.2, 0.84, 0.8)
    elif kind == "half":
        box(p, 0.03, 0.02, 0.97, 0.5)
        lines(p, 0.6)
    elif kind == "opening":
        a, b = pic, page
        rgb = [int(a[i:i + 2], 16) for i in (1, 3, 5)], [int(b[i:i + 2], 16) for i in (1, 3, 5)]
        y0, y1 = p[1] + k // 2, p[1] + int(ph * 0.45)
        for y in range(y0, y1):
            t = max(0.0, (y - y0) / (y1 - y0) - 0.35) / 0.65
            d.line([p[0] + k // 2, y, p[2] - k // 2, y], fill=tuple(int(u + (v - u) * t) for u, v in zip(*rgb)))
        d.line([p[0] + pw * 0.3, p[1] + ph * 0.5, p[2] - pw * 0.3, p[1] + ph * 0.5], fill=C["text.primary"], width=k)
        lines(p, 0.62)
    elif kind == "tail":
        lines(p, 0.1, 0.55)
        box(p, 0.36, 0.66, 0.64, 0.82)
    elif kind == "ornament":
        lines(p, 0.1, 0.4)
        box(p, 0.42, 0.48, 0.58, 0.56)
        lines(p, 0.66)
    elif kind == "frame":
        d.rectangle([p[0] + pw * 0.07, p[1] + ph * 0.05, p[2] - pw * 0.07, p[3] - ph * 0.05], outline=pic, width=int(k * 1.6))
        lines(p, 0.2, 0.84, 0.08, 0.92)
    elif kind == "beside":
        lines(p, 0.1, 0.25)
        lines(p, 0.3, 0.6, 0, 0.45)
        box(p, 0.52, 0.3, 0.86, 0.6)
        lines(p, 0.7)
    elif kind == "shape":
        lines(p, 0.1, 0.25)
        for i, y in enumerate((0.3, 0.375, 0.45, 0.525, 0.6)):
            lines(p, y, y + 0.05, 0, (0.52, 0.42, 0.38, 0.42, 0.52)[i])
        d.ellipse([p[0] + pw * 0.46, p[1] + ph * 0.28, p[0] + pw * 0.88, p[1] + ph * 0.63], fill=pic)
        lines(p, 0.7)
    elif kind == "behind":
        box(p, 0.18, 0.28, 0.82, 0.72)
        lines(p)
    elif kind == "front":
        lines(p)
        box(p, 0.4, 0.42, 0.92, 0.8)
    else:
        lines(p, 0.1, 0.25)
        box(p, 0.22, 0.34, 0.78, 0.62)
        lines(p, 0.7)
    return im.resize((W // k, H // k), Image.LANCZOS)


def types_for(ed):
    """The types the picture can have where it is: chapters all of them, front and back pages the simple ones."""
    return [t for t in TYPES if ed.sec is None or t[0] in bf_pictures.SECTION_TYPES]


def picture_menu(ed, ln, event):
    """The menu of a right click on a picture: its settings, its type, replace, remove."""
    found = ed._picture_line(ln)
    if not found:
        return None
    key, block = found
    m = tk.Menu(ed.txt, tearoff=0)
    m.add_command(label="Picture settings...", command=lambda: ed.picture_settings(ln))
    m.add_separator()
    kinds = tk.Menu(m, tearoff=0)
    var = tk.StringVar(value=block.img_place)
    for code, name in types_for(ed):
        kinds.add_radiobutton(label=name, value=code, variable=var,
                              command=lambda c=code: set_type(ed, key, c))
    m.add_cascade(label="Picture type", menu=kinds)
    m.add_command(label="Replace picture...", command=lambda: replace_picture(ed, key))
    m.add_separator()
    m.add_command(label="Remove picture", command=lambda: ed.remove_picture(key))
    m._bf_var = var                                    # (kept as long as the menu)
    bf_i18n.translate_tree(m)
    ed.picture_popup = m
    try:
        m.tk_popup(event.x_root, event.y_root)
    finally:
        m.grab_release()
    return m


def in_the_text(ed):
    """(3.0.1) Chapters that run on: only the book's first one starts at the top of a page, so only it can have a picture there
    (bf_pdf); in the others "Top of the chapter" prints in the text."""
    app = ed.app
    if app.book is None or app.var("chapter_start").get() != "Continuous":
        return False
    first = next((c for c in app.book.chapters if c.include), None)
    return ed.sec is not None or ed.cur_obj is not first


def with_type(block, code):
    """The picture as another type: what the new type starts with; what only the old type used is left out."""
    d = dict(block.look or {})
    for k, v in STARTS.get(block.img_place, {}).items():
        if d.get(k) == v:
            del d[k]
    if not any(d.get(k) for k in bf_pictures.EFFECTS):
        d.update(STARTS.get(code, {}))
    return dataclasses.replace(block, img_place=code, look=bf_pictures.clean_look(d, code))


def set_type(ed, key, code):
    block = ed.images.get(key)
    if block is not None and block.img_place != code:
        ed.change_picture(key, with_type(block, code))


def pick_picture(parent):
    """(bytes, name) of a picture file the user picks, or None."""
    p = filedialog.askopenfilename(title="Replace picture", filetypes=bf_pictures.PICTURE_FILES, parent=parent)
    if not p:
        return None
    try:
        return bf_pictures.read_picture(p)
    except ValueError as e:
        messagebox.showerror("Replace picture", f"That picture can't be used: {e}.", parent=parent)
        return None


def replace_picture(ed, key):
    got = pick_picture(ed.txt.winfo_toplevel())
    block = ed.images.get(key)
    if got is not None and block is not None:
        ed.change_picture(key, dataclasses.replace(block, image=got[0], image_name=got[1]))


# ---------------------------------------------------------------- the sample
SAMPLE = "\0sample"


def sample_book(ed, key, block):
    """(book, settings) for the sample: this chapter's text round the picture, with the current settings - or None."""
    app = ed.app
    if app.book is None:
        return None
    paras = ed.read()
    at = None
    for i, p in enumerate(paras):
        if p.style == "image" and p.block is not None and p.block is ed.images.get(key):
            p.block, p.align = dataclasses.replace(block, image_name=SAMPLE), block.align
            at = i
            break
    if at is None:
        return None
    blocks = bf_edit.paras_to_blocks(paras)
    at = next((i for i, b in enumerate(blocks) if b.image_name == SAMPLE), None)
    if at is None:
        return None
    blocks = [b for i, b in enumerate(blocks) if i == at or b.kind != "image"]      # (only this picture)
    at = next(i for i, b in enumerate(blocks) if b.image_name == SAMPLE)
    if block.img_place in ("opening", "facing", "frame"):
        blocks = ([] if at < 24 else [blocks[at]]) + blocks[:24]
    elif block.img_place == "tail":
        blocks = blocks[-12:] + ([] if at >= len(blocks) - 12 else [blocks[at]])
    else:
        blocks = blocks[max(0, at - 14):at + 30]
    from bf_core import Chapter
    if ed.sec is None and ed.cur_obj is not None:
        ch = dataclasses.replace(ed.cur_obj, blocks=blocks, title=ed.title_var.get() or ed.cur_obj.title, level=1)
    else:
        ch = Chapter(title="", blocks=blocks)
    book = dataclasses.replace(app.book, chapters=[ch], toc=[], matter={}, front_blocks=[], fic_meta=[], fic_summary=[],
                               fic_notes=[])
    s = app.collect()
    s.update(toc=False, title_page=False, bookplate="None", dedication="", note_text="", note_title="", the_end=False,
             notes_pages=0, blank_pages_start=0, blank_pages_end=0, cover_art_in_book=False, include_front=False)
    s["_later"], s["_screen"] = in_the_text(ed), True
    return book, s


def sample_pages(book, s, folder, kind):
    """The sample typeset: [(Pillow image of a page, its page number)] - the page with the picture (both pages of a
    picture across two pages, or of one facing the chapter). Run in a thread of its own."""
    import bf_pdf
    import bf_pdfin
    import pypdfium2.raw as raw
    out = os.path.join(folder, "sample.pdf")
    n = bf_pdf.build_pdf(book, s, out, log=lambda *a: None)
    with open(out, "rb") as f:
        data = f.read()
    got = []
    with bf_pdfin.PDFIUM_LOCK:
        import pypdfium2 as pdfium
        doc = pdfium.PdfDocument(data)
        try:
            best = {}
            for i in range(min(n, 60)):
                page = doc[i]
                area = 0.0
                for o in page.get_objects(max_depth=4):
                    if o.type == raw.FPDF_PAGEOBJ_IMAGE:
                        a = (getattr(o, "get_bounds", None) or o.get_pos)()
                        area = max(area, abs(a[2] - a[0]) * abs(a[3] - a[1]))
                if area > 1:
                    best[i] = area
            first = min(best) if best else 0
            if kind == "frame" and not best:
                first = min(n - 1, 1)
            show = [first]
            if kind == "spread":
                show = sorted(best)[:2] or [first]
            elif kind == "facing":
                show = [first, min(first + 1, n - 1)]
            for i in show:
                W = doc[i].get_width()
                got.append((doc[i].render(scale=900 / max(W, doc[i].get_height())).to_pil().convert("RGB"), i + 1))
        finally:
            doc.close()
    return got


class PictureWindow:
    def __init__(self, ed, key, block):
        self.ed, self.app, self.key = ed, ed.app, key
        self.block = block
        self.look = {k: look(block, k) for k in DEFAULTS}
        app = self.app
        self.s = shell.scaling(app)
        self.w = w = tk.Toplevel(ed.txt)
        w.title("Picture")
        self.bg = bg = th.C["bg.surface"]
        w.configure(background=bg)
        w.transient(ed.txt.winfo_toplevel())
        self.q = queue.Queue()
        self.folder = tempfile.mkdtemp(prefix="bookforge-picture-")
        self.job = self.making = self.want = None
        self.shots, self.vars, self.kept = [], {}, []
        self.S = lambda n: f"edit.{n}"                                      # (the Book Editor's own styles)
        buttons_row(app, w, bg, [("Replace picture...", "secondary", self.replace),
                                 ("Remove picture", "secondary", self.remove), ("Cancel", "secondary", self.close),
                                 ("OK", "primary", self.ok)])
        body = tk.Frame(w, background=bg)
        body.pack(fill="both", expand=True, padx=int(16 * self.s), pady=(int(14 * self.s), 0))
        body.rowconfigure(0, weight=1)
        body.columnconfigure(2, weight=1)
        self._types(body)
        self.mid = shell.ScrollColumn(body, bg=bg)
        self.mid.grid(row=0, column=1, sticky="nsew", padx=int(16 * self.s))
        self.mid.canvas.configure(width=int(330 * self.s))
        self._sample(body)
        self._settings()
        place(app, w, 1120, 660)
        w.protocol("WM_DELETE_WINDOW", self.close)
        w.bind("<Escape>", lambda e: self.close())
        w.bind("<MouseWheel>", self._wheel, add="+")
        w.bind("<Button-4>", lambda e: self._wheel(e, 120), add="+")
        w.bind("<Button-5>", lambda e: self._wheel(e, -120), add="+")
        w.bind("<Destroy>", self._gone, add="+")
        bf_i18n.translate_tree(w)
        self.changed()

    # ------------------------------------------------------------ the parts of the window
    def _label(self, parent, text, hint=False, **grid):
        lb = ttk.Label(parent, text=text, style=self.S("CardHint.TLabel" if hint else "Card.TLabel"))
        if grid:
            lb.grid(**grid)
        return lb

    def _types(self, body):
        s = self.s
        col = shell.ScrollColumn(body, bg=self.bg)
        col.grid(row=0, column=0, sticky="nsew")
        self.type_col = col
        f = col.inner
        self.type_var = tk.StringVar(value=bf_pictures.TYPE_NAMES.get(self.block.img_place, TYPES[0][1]))
        self.type_imgs = []
        from PIL import ImageTk
        kinds = types_for(self.ed)
        for r, (code, name) in enumerate(kinds):
            img = ImageTk.PhotoImage(type_drawing(code, 46, 33, s))
            self.type_imgs.append(img)
            pic = tk.Label(f, image=img, background=self.bg, borderwidth=0)
            pic.grid(row=r, column=0, sticky="w", pady=int(2 * s), padx=(0, int(6 * s)))
            pic.bind("<Button-1>", lambda e, n=name: (self.type_var.set(n), self._type_changed()))
            ttk.Radiobutton(f, text=name, value=name, variable=self.type_var, style=self.S("Card.TRadiobutton"),
                            command=self._type_changed).grid(row=r, column=1, sticky="w")
        f.update_idletasks()
        col.canvas.configure(width=max(int(200 * s), f.winfo_reqwidth()))
        self.kind = self.block.img_place if self.block.img_place in dict(kinds) else ""

    def _sample(self, body):
        s = self.s
        f = tk.Frame(body, background=self.bg)
        f.grid(row=0, column=2, sticky="nsew")
        f.rowconfigure(0, weight=1)
        f.columnconfigure(0, weight=1)
        self.cv = cv = tk.Canvas(f, background=th.C["bg.app"], highlightthickness=0, width=int(330 * s), height=int(380 * s))
        cv.grid(row=0, column=0, sticky="nsew")
        cv.bind("<Configure>", lambda e: self.draw())
        cv.bind("<Button-1>", self._grab)
        cv.bind("<B1-Motion>", self._drag)
        cv.bind("<ButtonRelease-1>", self._drop)
        self.info = self._label(f, "", hint=True, row=1, column=0, sticky="we", pady=(int(8 * s), 0))
        wrapping(self.app, self.info, 300)

    def _var(self, key, kind=tk.StringVar):
        v = kind(value=self.look[key])
        self.vars[key] = v
        return v

    def _choice(self, parent, r, text, key, names, col=0):
        """A label and a dropdown for one of the look's settings: names = [(value, its name)]."""
        self._label(parent, text, row=r, column=col, sticky="w", pady=int(3 * self.s))
        var = tk.StringVar(value=dict(names).get(self.look[key], names[0][1]))
        cb = ttk.Combobox(parent, state="readonly", style=self.S("TCombobox"),
                          width=shell.chars_for([T(n) for _v, n in names], 10, 26))
        cb._bf_choices = bf_i18n.Choices(cb, var, [n for _v, n in names])
        cb.grid(row=r, column=col + 1, sticky="w", pady=int(3 * self.s), padx=(int(10 * self.s), 0))

        def picked(*_a):
            self.look[key] = next((v for v, n in names if n == var.get()), names[0][0])
            self.changed()
        var.trace_add("write", picked)
        self.vars[key] = var
        return cb

    def _number(self, parent, r, text, key, step=5, unit="%", digits=0):
        lo, hi = bf_pictures.LIMITS[key]
        self._label(parent, text, row=r, column=0, sticky="w", pady=int(3 * self.s))
        f = tk.Frame(parent, background=self.bg)
        f.grid(row=r, column=1, sticky="w", pady=int(3 * self.s), padx=(int(10 * self.s), 0))
        var = tk.StringVar(value=f"{self.look[key]:.{digits}f}")
        sp = ttk.Spinbox(f, from_=lo, to=hi, increment=step, textvariable=var, width=6, style=self.S("TSpinbox"),
                         format=f"%.{digits}f")
        sp.pack(side="left")
        ttk.Label(f, text=unit, style=self.S("CardHint.TLabel")).pack(side="left", padx=(int(5 * self.s), 0))

        def typed(*_a):
            try:
                v = float(var.get().replace(",", "."))
            except ValueError:
                return
            v = min(hi, max(lo, v))
            if v != self.look[key]:
                self.look[key] = v
                self.changed()
        var.trace_add("write", typed)
        self.vars[key] = var
        return sp

    def _tick(self, parent, r, text, key):
        var = tk.BooleanVar(value=bool(self.look[key]))

        def ticked():
            self.look[key] = bool(var.get())
            self.changed()
        cb = ttk.Checkbutton(parent, text=text, variable=var, style=self.S("Card.TCheckbutton"), command=ticked)
        cb.grid(row=r, column=0, columnspan=2, sticky="we", pady=int(3 * self.s))
        self.ed.app.wrap_button(cb)                              # (long words go on another line)
        self.vars[key] = var
        return cb

    def _colour(self, parent, r, text, key):
        self._label(parent, text, row=r, column=0, sticky="w", pady=int(3 * self.s))
        b = tk.Label(parent, background=self.look[key], width=6, relief="solid", borderwidth=1, cursor="hand2",
                     takefocus=1)
        b.grid(row=r, column=1, sticky="w", pady=int(3 * self.s), padx=(int(10 * self.s), 0))

        def choose(_e=None):
            got = colorchooser.askcolor(self.look[key], title=text, parent=self.w)[1]
            if got:
                self.look[key] = got.upper()
                b.configure(background=got)
                self.changed()
        b.bind("<Button-1>", choose)
        b.bind("<Return>", choose)
        b.bind("<space>", choose)
        return b

    def _settings(self):
        """The middle column for the chosen type."""
        f = self.mid.inner
        for c in f.winfo_children():
            c.destroy()
        self.kept.append((self.vars, self.__dict__.get("auto"), self.__dict__.get("width"), self.__dict__.get("align")))
        self.vars = {}                       # (the last type's: let go of with the window, not while a sample is made)
        s, k = self.s, self.kind
        self.about = self._label(f, ABOUT[k], hint=True, row=0, column=0, sticky="we", pady=(0, int(8 * s)))
        wrapping(self.app, self.about, 300)
        if k == "opening" and in_the_text(self.ed):              # (3.0.1: here, not in the small print under the sample)
            self.warn = self._label(f, "Your chapters run on (Continuous), so it prints in the text.", row=4, column=0, sticky="we",
                                    pady=(int(10 * s), 0))
            self.warn.configure(foreground=th.C["text.warm"])
            wrapping(self.app, self.warn, 300)
        g = tk.Frame(f, background=self.bg)
        g.grid(row=1, column=0, sticky="we")
        g.columnconfigure(1, weight=1)
        r = 0
        self.auto = tk.BooleanVar(value=not self.block.img_width)
        self.width = tk.StringVar(value=str(int(self.block.img_width or AUTO.get(k, 60))))
        self.size_box = None
        if k in SIZED:
            self._label(g, "Size", row=r, column=0, sticky="w", pady=int(3 * s))
            sz = tk.Frame(g, background=self.bg)
            sz.grid(row=r, column=1, sticky="w", pady=int(3 * s), padx=(int(10 * s), 0))
            ttk.Checkbutton(sz, text="Automatic", variable=self.auto, style=self.S("Card.TCheckbutton"),
                            command=self.changed).pack(side="left")
            self.size_box = ttk.Spinbox(sz, from_=5, to=100, increment=5, textvariable=self.width, width=5,
                                        style=self.S("TSpinbox"))
            self.size_box.pack(side="left", padx=(int(10 * s), int(4 * s)))
            self.width.trace_add("write", lambda *_a: self.changed())
            r += 1
            h = self._label(g, "% of the text width (the shape is always kept)", hint=True, row=r, column=0, columnspan=2,
                            sticky="we")
            wrapping(self.app, h, 290)
            r += 1
        self.align = tk.StringVar(value=dict(bf_pictures.ALIGNS).get(self.block.align or "center", "Centre"))
        if k in ALIGNED:
            self._label(g, "Alignment", row=r, column=0, sticky="w", pady=int(3 * s))
            cb = ttk.Combobox(g, state="readonly", width=shell.chars_for([T(n) for _k, n in bf_pictures.ALIGNS], 10, 22),
                              style=self.S("TCombobox"))
            cb._bf_choices = bf_i18n.Choices(cb, self.align, [n for _k, n in bf_pictures.ALIGNS])
            cb.grid(row=r, column=1, sticky="w", pady=int(3 * s), padx=(int(10 * s), 0))
            self.align.trace_add("write", lambda *_a: self.changed())
            r += 1
        if k in ("beside", "shape"):
            self._choice(g, r, "Side", "side", SIDES)
            self._number(g, r + 1, "Room between it and the text", "gap", 1, "pt")
        elif k == "half":
            self._choice(g, r, "Where", "at", AT)
            self._tick(g, r + 1, "To the edges of the page (its own edges may be trimmed)", "edge")
        elif k == "facing":
            self._tick(g, r, "To the edges of the page (its own edges may be trimmed)", "edge")
        elif k == "spread":
            self._number(g, r, "Room at the fold", "fold", 0.05, N_("in on each page"), 2)
            h = self._label(g, "Glued pages (perfect binding) don't open flat, so the fold hides a strip of each page. "
                               "Type how wide it is (try 0.2) and the picture goes on into it on both pages, so none of "
                               "it is lost.", hint=True, row=r + 1, column=0, columnspan=2, sticky="we")
            wrapping(self.app, h, 290)
        elif k == "opening":
            self._number(g, r, "Height", "height", 2, N_("% of the page"))
        elif k == "ornament":
            self._tick(g, r, "Use it for every section break in the book", "every")
        elif k == "frame":
            self._choice(g, r, "Frame", "art", bf_pictures.FRAMES)
            self._number(g, r + 1, "Distance from the page's edges", "inset", 0.05, "in", 2)
            self._choice(g, r + 2, "On the pages of", "scope", SCOPES)
            self._colour(g, r + 3, "Colour of BookForge's own frames", "line_color")
        elif k in ("behind", "front"):
            self._number(g, r, "From the left", "x", 1, N_("% of the page"))
            self._number(g, r + 1, "From the top", "y", 1, N_("% of the page"))
            self._number(g, r + 2, "Width", "w", 1, N_("% of the page"))
            h = self._label(g, "Or drag it on the sample.", hint=True, row=r + 3, column=0, columnspan=2, sticky="we")
            wrapping(self.app, h, 290)
        self._fold_out(f, 2, "Edges and looks", self._effects, any(self.look[x] for x in bf_pictures.EFFECTS))
        if k in bf_pictures.WORDS_ON:
            self._fold_out(f, 3, "Words on the picture", self._words, bool(str(self.look["words"]).strip()))

        f.after_idle(self._wide_enough)

    def _wide_enough(self):
        """The middle column as wide as its settings need (longer names in some languages)."""
        try:
            self.mid.inner.update_idletasks()
            self.mid.canvas.configure(width=max(int(330 * self.s), min(int(460 * self.s), max(
                [0] + [c.winfo_reqwidth() for c in self.mid.inner.winfo_children() if c.winfo_class() != "TLabel"]) + 4)))
        except tk.TclError:
            pass

    def _fold_out(self, f, row, title, fill, is_open):
        """A section that opens with a click; what is in it is made the first time it opens."""
        sec = kit.Section(f, title, open=False)
        sec.grid(row=row, column=0, sticky="we", pady=(int(10 * self.s), 0))
        sec.body.columnconfigure(0, weight=1)
        g = tk.Frame(sec.body, background=self.bg)
        g.grid(row=0, column=0, sticky="we")
        g.columnconfigure(1, weight=1)

        def toggle(old=sec.toggle):
            old()
            if sec.is_open and not g.winfo_children():
                fill(g)
                bf_i18n.translate_tree(g)
                g.after_idle(self._wide_enough)
        sec.toggle = toggle
        sec.header.configure(command=toggle)
        if is_open:
            toggle()
        return sec

    def _effects(self, g):
        self._choice(g, 0, "Fades into the page", "fade", bf_pictures.FADES)
        self._number(g, 1, "Length of the fade", "fade_len", 5, N_("% of its height"))
        self._number(g, 2, "Soft edges", "soft", 2)
        self._number(g, 3, "Rounded corners", "corner", 2)
        self._tick(g, 4, "Oval", "oval")
        self._choice(g, 5, "Line round it", "line", LINE_NAMES)
        self._colour(g, 6, "Colour of the line", "line_color")
        self._number(g, 7, "Paler", "pale", 5)
        self._tick(g, 8, "Black and white", "bw")
        self._tick(g, 9, "White becomes paper (for drawings)", "clear")

    def _words(self, g):
        t = tk.Text(g, height=3, width=28, wrap="word", font=(th.UI, 10), padx=6, pady=4)
        th.style_text(t, "edit")
        t.grid(row=0, column=0, columnspan=2, sticky="we", pady=int(3 * self.s))
        t.insert("1.0", self.look["words"])

        def typed(_e=None):
            self.look["words"] = t.get("1.0", "end-1c")
            self.changed()
        t.bind("<KeyRelease>", typed)
        self.words_box = t
        self._choice(g, 1, "Where", "words_at", WORDS_AT)
        self._number(g, 2, "Size", "words_size", 1, "pt")
        self._colour(g, 3, "Colour", "words_color")
        self._choice(g, 4, "Behind the words", "words_back", BACKS)

    # ------------------------------------------------------------ what is set
    def current(self):
        """The picture as the window has it now."""
        try:
            pct = max(5, min(100, int(float(self.width.get()))))
        except (tk.TclError, ValueError):
            pct = AUTO.get(self.kind, 60)
        al = next((k for k, n in bf_pictures.ALIGNS if n == self.align.get()), "center")
        sized = self.kind in SIZED
        return dataclasses.replace(
            self.block, img_place=self.kind,
            img_width=(0 if self.auto.get() else pct) if sized else self.block.img_width,
            align=(al if al != "center" else "") if self.kind in ALIGNED else self.block.align,
            look=bf_pictures.clean_look(self.look, self.kind))

    def _type_changed(self):
        code = next((k for k, n in TYPES if n == self.type_var.get()), "")
        if code == self.kind:
            return
        self.block = with_type(self.current(), code)
        self.look.update({k: look(self.block, k) for k in bf_pictures.EFFECTS + ("fade_len",)})
        self.kind = code
        self.w.after_idle(self._show_settings)
        self.changed()

    def _show_settings(self):
        """The new type's settings instead of the last one's (a moment later: the click is over then)."""
        try:
            self._settings()
            bf_i18n.translate_tree(self.mid.inner)
            self.mid.canvas.yview_moveto(0)
            self.changed()
        except tk.TclError:                                     # (the window was closed meanwhile)
            pass

    def changed(self):
        if self.size_box is not None:
            self.size_box.configure(state="disabled" if self.auto.get() else "normal")
        self._info()
        if self.job:
            self.w.after_cancel(self.job)
        self.job = self.w.after(220, self.make)

    def _info(self):
        b = self.current()
        px = bf_pictures.size(b.image) or (0, 0)
        txt = T(f"{px[0]} x {px[1]} pixels.")
        try:
            from bf_export import trim_size
            s = self.app.collect()
            pw, ph = page_size_inches(s)
            fw = pw - float(s["margin_inner"]) - float(s["margin_outer"])
            fh = ph - float(s["margin_top"]) - float(s["margin_bottom"])
            scale = trim_size(s)[0] / pw                        # pages are shrunk to fit the sheet when imposed
            if not (self.kind == "frame" and self.look["art"]):
                w, _h = bf_pictures.natural_box(b, px[0], px[1], fw, fh, pw, ph, unit=1)
                dpi = px[0] / (w * scale)
                shown = min(w, 2 * pw if self.kind == "spread" else pw) * scale
                txt += T(f" Printed about {shown:.1f} in wide ({dpi:.0f} dpi).")
                if dpi < 150:
                    txt += T(" It may look soft in print; a larger picture would be sharper.")
        except Exception:                                       # (an estimate: never in the way of the settings)
            pass
        self.info.configure(text=txt)

    # ------------------------------------------------------------ the sample
    def make(self):
        """Make the sample again: in a thread, one at a time; a change made meanwhile is made next."""
        self.job = None
        if self.making:
            self.want = True
            return
        if getattr(self.app, "busy", False):                    # (a preview or the printing files: after them)
            self.job = self.w.after(500, self.make)
            return
        try:
            got = sample_book(self.ed, self.key, self.current())
        except Exception as e:                                  # noqa: BLE001
            got = None
            self.error = str(e)
        if got is None:
            self.shots = []
            self.draw(T("No sample: that picture isn't in the text any more."))
            return
        self.making, self.want = True, False
        kind = self.kind

        def work():
            try:
                self.q.put(("ok", kind, sample_pages(got[0], got[1], self.folder, kind)))
            except Exception as e:                              # noqa: BLE001
                self.q.put(("error", kind, f"{type(e).__name__}: {e}"))
        threading.Thread(target=work, daemon=True).start()
        self.w.after(40, self._poll)

    def _poll(self):
        try:
            state, kind, got = self.q.get_nowait()
        except queue.Empty:
            self.w.after(40, self._poll)
            return
        self.making = False
        if state == "ok":
            self.shots, self.shot_kind = got, kind
            self.draw()
        else:
            self.shots = []
            self.draw(T("The sample couldn't be made:") + "\n" + str(got))
        if self.want:
            self.make()

    def draw(self, message=None):
        cv = self.cv
        try:
            cv.delete("all")
            W, H = cv.winfo_width(), cv.winfo_height()
        except tk.TclError:
            return
        if W < 20 or H < 20:
            return
        if message or not self.shots:
            cv.create_text(W / 2, H / 2, text=message or T("Making the sample..."), width=W - 40, justify="center",
                           fill=th.C["text.muted"], font=(th.UI, 10))
            return
        from PIL import Image, ImageTk
        pad, gap = 14, 0 if len(self.shots) == 2 else 0
        pw, ph = self.shots[0][0].size
        n = len(self.shots)
        k = min((W - 2 * pad) / (pw * n + gap), (H - 2 * pad) / ph)
        w, h = max(1, int(pw * k)), max(1, int(ph * k))
        x, y = (W - w * n) // 2, (H - h) // 2
        self.imgs, self.page_at = [], (x, y, w, h)
        for i, (im, _p) in enumerate(self.shots):
            ph_ = ImageTk.PhotoImage(im.resize((w, h), Image.LANCZOS))
            self.imgs.append(ph_)
            cv.create_image(x + i * w, y, image=ph_, anchor="nw")
        cv.create_rectangle(x, y, x + w * n, y + h, outline=th.C["border.strong"])
        if n == 2:
            cv.create_line(x + w, y, x + w, y + h, fill=th.C["border.strong"])

    # ---- dragging a picture that is behind or in front of the text
    def _pic_rect(self):
        x, y, w, h = self.page_at
        px = bf_pictures.size(self.block.image) or (1, 1)
        pw = w * self.look["w"] / 100
        return x + w * self.look["x"] / 100, y + h * self.look["y"] / 100, pw, pw * px[1] / px[0]

    def _grab(self, e):
        self.held = None
        if self.kind not in ("behind", "front") or not self.shots:
            return
        x, y, w, h = self._pic_rect()
        if x <= e.x <= x + w and y <= e.y <= y + h:
            self.held = (e.x - x, e.y - y, w, h)

    def _drag(self, e):
        if not getattr(self, "held", None):
            return
        dx, dy, w, h = self.held
        self.cv.delete("drag")
        self.cv.create_rectangle(e.x - dx, e.y - dy, e.x - dx + w, e.y - dy + h, outline=th.C["accent.primary"], width=2,
                                 tags="drag")

    def _drop(self, e):
        held, self.held = getattr(self, "held", None), None
        if not held or not self.cv.find_withtag("drag"):
            return
        x, y, w, h = self.page_at
        for key, v in (("x", (e.x - held[0] - x) / w * 100), ("y", (e.y - held[1] - y) / h * 100)):
            lo, hi = bf_pictures.LIMITS[key]
            self.vars[key].set(f"{min(hi, max(lo, v)):.0f}")

    # ------------------------------------------------------------ the buttons
    def _wheel(self, e, delta=None):
        col = self.type_col if e.widget is self.type_col.canvas or str(e.widget).startswith(str(self.type_col)) else self.mid
        if str(e.widget).startswith(str(col)):
            col.bf_wheel(delta if delta is not None else e.delta)

    def replace(self):
        got = pick_picture(self.w)
        if got is not None:
            self.block = dataclasses.replace(self.block, image=got[0], image_name=got[1])
            self.changed()

    def remove(self):
        self.close()
        self.ed.remove_picture(self.key)

    def ok(self):
        new = self.current()
        self.close()
        if not self.ed.change_picture(self.key, new):
            self.ed._status("That picture isn't in the text any more, so nothing was changed.")

    def close(self):
        try:
            self.w.destroy()
        except tk.TclError:
            pass

    def _gone(self, e):
        if e.widget is self.w:
            shutil.rmtree(self.folder, ignore_errors=True)

    def winfo_children(self):                                   # (used as a window by the checks)
        return self.w.winfo_children()
