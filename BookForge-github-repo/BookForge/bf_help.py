"""BookForge's help (UI Phase 10): the bookbinding terms (a glossary), the small "?" buttons beside the settings
that use them, the short explanation a "?" opens (click, Enter or Space - never only by hovering; Escape closes
it), F1 on a setting, and the Help window (topics, terms with diagrams, keyboard shortcuts, search).

Every explanation describes what BookForge itself does. The diagrams of pages on printer sheets are drawn by the
imposition engine (the same plan that makes the imposed PDF, through App._term_sheet); the other diagrams are
drawn from the current settings or from the engine's signature plan. Nothing here changes a setting."""
import re
import tkinter as tk
from tkinter import ttk

import bf_theme as th
import bf_ui_shell as shell
import bf_i18n
from bf_i18n import T, N_

# ------------------------------------------------------------------ the terms
# key: title, short (the popover), more (the Help window adds it), where (in BookForge), diagram, related terms
TERMS = [
    {"key": "imposition", "title": N_("Imposition"),
     "short": N_("Arranging the book's pages on the printer sheets so that, once both sides are printed and the "
                 "sheets are folded and put together, the pages read in order."),
     "more": N_("BookForge does this in the “Imposed for binding” PDF: choose the page layout (how many pages go "
                "on each side of a sheet) and how the folded sheets are grouped into signatures. The other PDFs "
                "keep the pages in reading order, one book page per PDF page."),
     "where": N_("Print & Export → Binding & imposition"), "diagram": "imposition",
     "related": ("signature", "folio", "duplex")},
    {"key": "signature", "title": N_("Signature"),
     "short": N_("A group of printed sheets folded together and nested one inside another, sewn or glued as one "
                 "unit. A book is a stack of signatures."),
     "more": N_("“Signature format” sets how BookForge groups the sheets: Standard signatures (no more sheets "
                "than “Sheets per signature”, shared out as evenly as possible), Perfect bound (every sheet on its "
                "own), Booklet (all the sheets in one signature) or Custom signature sizes."),
     "where": N_("Print & Export → Binding & imposition → Signature format"), "diagram": "signature",
     "related": ("custom_signatures", "imposition", "flyleaf")},
    {"key": "folio", "title": N_("Folio"),
     "short": N_("Each printer sheet is folded once, in half. Each side of the sheet carries 2 book pages, so one "
                 "sheet makes 4 pages."),
     "more": N_("BookForge uses the sheet in landscape, and each book page gets half of it. The folded sheets are "
                "nested into signatures."),
     "where": N_("Print & Export → Binding & imposition → Page layout"), "diagram": "layout:folio",
     "related": ("quarto", "octavo", "signature")},
    {"key": "quarto", "title": N_("Quarto"),
     "short": N_("Each sheet is folded twice: in half, then in half again. Each side carries 4 pages, so one "
                 "sheet makes 8 pages, each a quarter of the sheet."),
     "more": N_("BookForge uses the sheet in portrait. After binding, the folded edges at the top and outside are "
                "cut open."),
     "where": N_("Print & Export → Binding & imposition → Page layout"), "diagram": "layout:quarto",
     "related": ("folio", "octavo", "bleed_trim")},
    {"key": "octavo", "title": N_("Octavo"),
     "short": N_("Each sheet is folded three times. Each side carries 8 pages, so one sheet makes 16 small pages, "
                 "each an eighth of the sheet."),
     "more": N_("BookForge uses the sheet in landscape. After binding, the folded edges at the top and outside are "
                "cut open."),
     "where": N_("Print & Export → Binding & imposition → Page layout"), "diagram": "layout:octavo",
     "related": ("quarto", "sextodecimo", "signature")},
    {"key": "sextodecimo", "title": N_("Sextodecimo"),
     "short": N_("Each sheet is folded four times. Each side carries 16 pages, so one sheet makes 32 very small "
                 "pages."),
     "more": N_("BookForge uses the sheet in portrait. After binding, the folded edges at the top and outside are "
                "cut open."),
     "where": N_("Print & Export → Binding & imposition → Page layout"), "diagram": "layout:sextodecimo",
     "related": ("octavo", "signature")},
    {"key": "flyleaf", "title": N_("Flyleaf"),
     "short": N_("A blank leaf at the very front or back of a book, next to the cover."),
     "more": N_("“Flyleafs” adds that many blank leaves at each end of the imposed book (each leaf is 2 blank "
                "pages). They are printed as part of the sheets, so they count in the number of sheets and in the "
                "cover's spine width. The other PDFs don't get them."),
     "where": N_("Print & Export → Binding & imposition → Flyleafs"), "diagram": "flyleaf",
     "related": ("signature", "imposition")},
    {"key": "bookplate", "title": N_("Bookplate"),
     "short": N_("A label at the front of a book for the owner's name."),
     "more": N_("BookForge prints the Bookplate wording (standard: “This Book Belongs To”, printed in the book's "
                "language) on the title page or on a page of its own, or leaves it out."),
     "where": N_("Book Structure → Beginning of the book → Bookplate"), "diagram": None, "related": ()},
    {"key": "inside_margin", "title": N_("Inside (spine) margin"),
     "short": N_("The margin on the edge of the page nearest the binding, also called the gutter."),
     "more": N_("It is on the left of right-hand pages and on the right of left-hand pages, so it is always at the "
                "spine. Make it wider than the outside margin when the binding hides part of the page: glued and "
                "sewn books don't open flat."),
     "where": N_("Page Design → Margins & spacing"), "diagram": "margins", "related": ("recto_verso",)},
    {"key": "bleed_trim", "title": N_("Bleed and trim"),
     "short": N_("Trim size is the finished size of a page after cutting; in BookForge it is the book page size. "
                 "Bleed is extra picture area printed past the trim edge, so that cutting leaves no white line."),
     "more": N_("BookForge does not add bleed, to the pages or to the cover. Keep pictures and colour a little "
                "inside the edge, or expect a thin white line where the cut wanders. Cut lines and guillotine "
                "marks (Print & Export → Advanced output settings) show where to cut."),
     "where": N_("Page Design → Book size & pages"), "diagram": "trim", "related": ("quarto", "inside_margin")},
    {"key": "duplex", "title": N_("Duplex printing"),
     "short": N_("Printing on both sides of the sheet."),
     "more": N_("With a two-sided (duplex) printer BookForge makes one file, and the printing notes say whether to "
                "flip on the long or the short edge. With a single-sided printer it makes a fronts file and a backs "
                "file: print the fronts, put the stack back in the tray, then print the backs. If the backs come "
                "out upside down, tick “Rotate back sides 180°” and make the files again."),
     "where": N_("Print & Export → Printer & paper → Printer"), "diagram": "duplex", "related": ("imposition",)},
    {"key": "page_numbering", "title": N_("Page numbering"),
     "short": N_("How the pages are counted and where the numbers print."),
     "more": N_("“Numbering” counts every page from the title page as 1, starts at 1 on the first chapter, or "
                "numbers the pages before chapter 1 with Roman numerals (i, ii, iii). You can hide the number on "
                "chapter openings, blank pages and the title page, and choose the position and the numerals "
                "(Arabic, Roman or your own pictures)."),
     "where": N_("Page Design → Page numbers & headers"), "diagram": None, "related": ("recto_verso",)},
    {"key": "hyphenation", "title": N_("Hyphenation"),
     "short": N_("Breaking a long word at the end of a line with a hyphen, so justified lines have smaller gaps "
                 "between words."),
     "more": N_("BookForge splits words by the rules of the language chosen in “Hyphenate words”, for the whole "
                "book (Off: words are never split). Words shorter than “Shortest word to hyphenate” are never "
                "split, and your hyphenation dictionary says where your own words may break. The book's language "
                "on Chapters & Contents doesn't change it, so choose the language of your book."),
     "where": N_("Page Design → Hyphenation & line breaks"), "diagram": None, "related": ()},
    {"key": "recto_verso", "title": N_("Recto and verso"),
     "short": N_("A recto is a right-hand page; a verso is a left-hand page, the back of the recto before it."),
     "more": N_("Counting from the first page of the book, odd pages are rectos and even pages are versos (the "
                "printed page numbers can start later). The inside margin, “outside edge” page numbers and running "
                "headers follow this: the spine is on the left of a recto and on the right of a verso."),
     "where": N_("Page Design → Page numbers & headers → Position"), "diagram": "spread",
     "related": ("chapter_starts", "inside_margin")},
    {"key": "chapter_starts", "title": N_("Chapter starts"),
     "short": N_("Where each chapter begins: on a new page, on the next right-hand page, or straight after the "
                 "chapter before."),
     "more": N_("“New page”: every chapter starts on a fresh page. “Right-hand page”: every chapter starts on a "
                "recto; when the chapter before ends on a recto, BookForge leaves the next page blank (the printing "
                "notes list these pages). “Continuous”: a chapter follows the one before on the same page, after a "
                "gap (on a new page when little room is left); parts still start on a new page."),
     "where": N_("Page Design → Chapter styling → Each chapter starts on"), "diagram": "chapters",
     "related": ("recto_verso",)},
    {"key": "custom_signatures", "title": N_("Custom signature sizes"),
     "short": N_("Signatures of the sizes you type, in order: 4, 4, 6, 6 makes signatures of 4, 4, 6 and 6 sheets."),
     "more": N_("BookForge uses only as many as the book needs, and when the list runs out it uses the last size "
                "again. Type whole numbers from 1 to 200, separated by commas. Each signature keeps its size, so "
                "only the last one is completed with blank pages. Choose “Custom signature sizes” as the Signature "
                "format to use them."),
     "where": N_("Print & Export → Binding & imposition → More binding options"), "diagram": "custom",
     "related": ("signature",)},
]
TERM = {t["key"]: t for t in TERMS}
LAYOUT_KEYS = {"Folio - 2 pages per side": "folio", "Quarto - 4 pages per side": "quarto",
               "Octavo - 8 pages per side": "octavo", "Sextodecimo - 16 pages per side": "sextodecimo"}
LAYOUT_OF = {v: k for k, v in LAYOUT_KEYS.items()}
LAYOUT_PAGES = {"folio": 4, "quarto": 8, "octavo": 16, "sextodecimo": 32}


def layout_term(value):
    """The term for a Page layout choice (a folded layout's own name; the small layouts: imposition)."""
    return LAYOUT_KEYS.get(value, "imposition")


# ------------------------------------------------------------------ the "?" button
class HelpButton(tk.Canvas):
    """A small round "?" beside a setting. Click, Enter or Space opens a short explanation of the term (Escape
    closes it); it takes the keyboard focus like any button. term: the key in TERMS, or a function giving it."""

    def __init__(self, master, app, term, bg=None):
        s = shell.scaling(master)
        self.app, self._term = app, term
        self.d = int(18 * s)
        self.bgc = bg or shell.bg_of(master)
        super().__init__(master, width=self.d + 4, height=self.d + 4, highlightthickness=0, bd=0,
                         background=self.bgc, takefocus=1, cursor="hand2")
        self.hover = False
        self.bind("<Button-1>", lambda e: self.open())
        self.bind("<Return>", lambda e: self.open())
        self.bind("<space>", lambda e: self.open())
        self.bind("<Escape>", lambda e: "break" if close_popover() else None)
        self.bind("<Enter>", lambda e: self._hov(True))
        self.bind("<Leave>", lambda e: self._hov(False))
        self.bind("<FocusIn>", lambda e: self.draw())
        self.bind("<FocusOut>", lambda e: self.draw())
        self.bind("<Configure>", lambda e: self.draw())
        shell.Tip(self, lambda: T("Explain:") + " " + T(TERM[self.term()]["title"]))
        self.draw()

    def term(self):
        return self._term() if callable(self._term) else self._term

    @property
    def _bf_term(self):
        return self.term()

    def _hov(self, on):
        self.hover = on
        self.draw()

    def open(self):
        show_popover(self, self.app, self.term())

    def draw(self):
        C = th.C
        try:
            self.delete("all")
            focus = shell.has_focus(self)
        except (tk.TclError, KeyError):
            return
        d, o = self.d, 2
        edge = C["border.focus"] if focus else (C["accent.primary"] if self.hover else C["border.strong"])
        fill = C["bg.hover"] if self.hover or focus else self.bgc
        self.create_oval(o, o, o + d, o + d, outline=edge, width=2 if focus else 1, fill=fill)
        self.create_text(o + d / 2, o + d / 2 + 0.5, text="?", fill=C["text.accent"] if (self.hover or focus)
                         else C["text.muted"], font=shell.ui(10.5, True))


def attach(widget, term, button=None):
    """F1 on this widget (or on anything inside it) explains this term; button: the "?" the explanation sits at."""
    try:
        widget._bf_term = term
        if button is not None:
            widget._bf_help_btn = button
    except (AttributeError, tk.TclError):
        pass
    return widget


def term_at(widget):
    """(term, the widget to show the explanation at) for the focused widget: its own term or the nearest one of
    the widgets it is inside (a "?" button, a field, a card). (None, None) when there is none."""
    w = widget
    while w is not None:
        t = getattr(w, "_bf_term", None)
        if t:
            return (t() if callable(t) else t), getattr(w, "_bf_help_btn", None) or widget
        w = getattr(w, "master", None)
    return None, None


# ------------------------------------------------------------------ the explanation (a popover in the window)
_POP = {"frame": None, "anchor": None, "top": None}


def popover_open():
    f = _POP["frame"]
    try:
        return bool(f is not None and f.winfo_exists())
    except tk.TclError:
        return False


def close_popover(refocus=True):
    """Close the explanation; returns True when one was open. The keyboard focus goes back to its "?"."""
    f, a = _POP["frame"], _POP["anchor"]
    was = popover_open()
    _POP.update(frame=None, anchor=None)
    if f is not None:
        try:
            f.destroy()
        except tk.TclError:
            pass
    if was and refocus and a is not None:
        try:
            if a.winfo_exists() and a.winfo_viewable():
                a.focus_set()
        except tk.TclError:
            pass
    return was


def _outside_click(e):
    f = _POP["frame"]
    if f is None:
        return
    w = e.widget
    try:
        while w is not None:
            if w is f or w is _POP["anchor"]:
                return
            w = getattr(w, "master", None)
    except tk.TclError:
        pass
    close_popover(refocus=False)


def show_popover(anchor, app, key):
    """The short explanation of a term, under (or above) the widget it belongs to, inside that window. It has
    "More about this…" (the Help window at the term, with its diagram) and Close; Escape closes it."""
    t = TERM.get(key)
    if t is None:
        return None
    if popover_open() and _POP["anchor"] is anchor and getattr(_POP["frame"], "_bf_key", None) == key:
        close_popover()
        return None
    close_popover(refocus=False)
    top = anchor.winfo_toplevel()
    if not getattr(top, "_bf_pop_click", False):        # (one binding per window, kept: clicks elsewhere close it)
        top.bind("<ButtonPress-1>", _outside_click, add="+")
        top._bf_pop_click = True
    C, s = th.C, shell.scaling(anchor)
    bg, wrap = C["dialog.bg"], int(330 * s)
    outer = tk.Frame(top, background=C["border.strong"], bd=0, highlightthickness=0)
    outer._bf_key = key
    inner = tk.Frame(outer, background=bg, padx=int(14 * s), pady=int(12 * s))
    inner.pack(padx=1, pady=1)
    tk.Label(inner, text=T(t["title"]), font=shell.ui(13, True), background=bg, foreground=C["text.primary"],
             anchor="w", justify="left").pack(fill="x")
    tk.Label(inner, text=T(t["short"]), font=shell.ui(11.5), background=bg, foreground=C["text.primary"],
             wraplength=wrap, anchor="w", justify="left").pack(fill="x", pady=(int(6 * s), 0))
    tk.Label(inner, text=T("In BookForge:") + " " + T(t["where"]), font=shell.ui(10.5), background=bg,
             foreground=C["text.muted"], wraplength=wrap, anchor="w", justify="left").pack(fill="x",
                                                                                         pady=(int(6 * s), 0))
    row = tk.Frame(inner, background=bg)
    row.pack(fill="x", pady=(int(10 * s), 0))
    style = shell.button_style(anchor, "secondary", bg, small=True)
    more = ttk.Button(row, text=T("More about this…"), style=style,
                      command=lambda: (close_popover(refocus=False), open_help(app, term=key)))
    more.pack(side="left")
    close = ttk.Button(row, text=T("Close"), style=style, command=close_popover)
    close.pack(side="right")
    for w in (outer, inner, more, close):
        w.bind("<Escape>", lambda e: (close_popover(), "break")[1])
    _POP.update(frame=outer, anchor=anchor, top=top)
    # where: under the "?" (above it when there isn't room below), always inside the window
    top.update_idletasks()
    ax, ay = anchor.winfo_rootx() - top.winfo_rootx(), anchor.winfo_rooty() - top.winfo_rooty()
    w, h = outer.winfo_reqwidth(), outer.winfo_reqheight()
    W, H = max(top.winfo_width(), w + 16), max(top.winfo_height(), h + 16)
    x = max(8, min(ax - int(12 * s), W - w - 8))
    y = ay + anchor.winfo_height() + int(4 * s)
    if y + h > H - 8:
        y = max(8, ay - h - int(4 * s))
    outer.place(x=x, y=y)
    outer.lift()
    close.focus_set()
    return outer


# ------------------------------------------------------------------ diagrams
def _page(c, x, y, w, h, fill=None, edge=None):
    C = th.C
    c.create_rectangle(x + 2, y + 2, x + w + 2, y + h + 2, fill=th.mix(C["bg.page_edge"], C["bg.surface"], 0.4),
                       outline="")
    c.create_rectangle(x, y, x + w, y + h, fill=fill or C["bg.page"], outline=edge or C["bg.page_edge"])


def _lines(c, x0, y0, x1, y1, n=6):
    """A few grey lines standing for text, inside (x0, y0, x1, y1)."""
    C = th.C
    if x1 - x0 < 6 or y1 - y0 < 6:
        return
    gap = (y1 - y0) / (n + 1)
    for i in range(n):
        yy = y0 + gap * (i + 1)
        c.create_line(x0, yy, x1 - (0 if i < n - 1 else (x1 - x0) * 0.35), yy, fill=C["page.cell"], width=2)


def _caption(c, x, y, text, width, color=None, anchor="n", size=10.5):
    return c.create_text(x, y, text=text, fill=color or th.C["text.muted"], font=shell.ui(size), width=width,
                         anchor=anchor, justify="center")


def _folds(c, x, y, n, size, label):
    """One signature seen from the top edge: n folded sheets nested one inside another (folds at the bottom)."""
    C = th.C
    n_draw = min(n, 8)
    gap = max(3.0, size * 0.09)
    w = size * 0.42
    for j in range(n_draw):                   # j = 0: the outside sheet; each next one nested inside it
        d = j * gap
        c.create_line(x - w + d * 0.55, y + d * 0.2, x, y + size - d, x + w - d * 0.55, y + d * 0.2,
                      fill=C["accent.primary"] if j == 0 else C["text.muted"], width=2 if j == 0 else 1)
    _caption(c, x, y + size + 8, label, int(size * 1.8), size=10)


def draw_diagram(c, app, key):
    """Draw the term's diagram on canvas c (its width is used); returns a caption, or None when the term has no
    diagram or it can't be drawn now."""
    t = TERM.get(key) or {}
    kind = t.get("diagram")
    if not kind:
        return None
    C = th.C
    s = shell.scaling(c)
    W = c.winfo_width() if c.winfo_ismapped() and c.winfo_width() > 1 else int(c.cget("width") or 0)
    c.delete("all")
    try:
        if kind.startswith("layout:") or kind == "imposition":
            return app._term_sheet(c, kind, int(220 * s))
        if kind in ("signature", "custom"):
            plan = app._term_signatures(kind)
            if not plan:
                return None
            info, words = plan
            sizes = info["plan"][:4]
            c.configure(height=int(130 * s))
            step = W / (len(sizes) + 1)
            for i, n in enumerate(sizes):
                _folds(c, step * (i + 1), int(12 * s), n, int(70 * s),
                       T("Signature") + f" {i + 1}\n" + T(f"{n} sheet(s)"))
            return words
        if kind == "flyleaf":
            n = app._term_value("flyleafs", int) or 1
            leaves = min(n, 3)
            pages = [("b", "")] * (2 * leaves) + [("p", "1"), ("p", "2"), ("p", "3"), ("d", "…"), ("p", "n")] + \
                [("b", "")] * (2 * leaves)
            pw, gap = min(int(34 * s), (W - 20) / len(pages) - 4), 4
            x = (W - len(pages) * (pw + gap)) / 2
            c.configure(height=int(96 * s))
            for kind_, txt in pages:
                if kind_ == "d":
                    c.create_text(x + pw / 2, int(30 * s), text="…", fill=C["text.muted"], font=shell.ui(14, True))
                else:
                    _page(c, x, int(8 * s), pw, pw * 1.4,
                          fill=th.mix(C["bg.page_edge"], C["bg.page"], 0.45) if kind_ == "b" else None)
                    c.create_text(x + pw / 2, int(8 * s) + pw * 0.7, text=txt or T("blank"),
                                  fill=C["page.muted"] if kind_ == "b" else C["text.page_ink"],
                                  font=shell.ui(7.5 if kind_ == "b" else 10, kind_ != "b"),
                                  angle=90 if kind_ == "b" else 0)
                x += pw + gap
            return T(f"{n} flyleaf(s) at each end: {2 * n} blank pages before the first page and {2 * n} after "
                     f"the last.") if n == app._term_value("flyleafs", int) else \
                T("With 1 flyleaf: 2 blank pages before the first page and 2 after the last (you have none now).")
        if kind in ("margins", "spread"):
            pw_in, ph_in = app._term_page_size()
            m = app._term_margins() if kind == "margins" else (0.75, 0.75, 0.75, 0.75)
            ph = int(150 * s)
            pw = ph * pw_in / ph_in
            if 2 * pw > W - 20:
                pw = (W - 20) / 2
                ph = pw * ph_in / pw_in
            k = ph / ph_in
            x0, y0 = (W - 2 * pw) / 2, int(8 * s)
            c.configure(height=int(ph + 46 * s))
            for side in (0, 1):                       # 0 = verso (left), 1 = recto (right)
                x = x0 + side * pw
                _page(c, x, y0, pw, ph)
                inner, outer_, top_, bottom = (v * k for v in m)
                left = x + (outer_ if side == 0 else inner)
                right = x + pw - (inner if side == 0 else outer_)
                if kind == "margins":
                    gx0, gx1 = (x + pw - inner, x + pw) if side == 0 else (x, x + inner)
                    c.create_rectangle(gx0, y0 + 1, gx1, y0 + ph - 1, fill=th.mix(C["accent.primary"], C["bg.page"],
                                                                                 0.25), outline="")
                _lines(c, left, y0 + top_, right, y0 + ph - bottom, n=max(3, int((ph - top_ - bottom) / (9 * s))))
                if kind == "spread":
                    c.create_text(x + pw / 2, y0 + ph + int(14 * s),
                                  text=(T("verso") + " · 2") if side == 0 else (T("recto") + " · 3"),
                                  fill=C["text.primary"], font=shell.ui(11, True))
            c.create_line(x0 + pw, y0 - 2, x0 + pw, y0 + ph + 2, fill=C["accent.primary"], width=2)
            if kind == "margins":
                return T(f"Your margins on a spread (inside {m[0]:g} in, outside {m[1]:g} in): the inside margins, "
                         f"shaded, meet at the spine.")
            return T("An open book: the left-hand page is a verso (even), the right-hand page a recto (odd). The "
                     "line is the spine.")
        if kind == "trim":
            pw_in, ph_in = app._term_page_size()
            ph = int(140 * s)
            pw = ph * pw_in / ph_in
            x0, y0 = (W - pw) / 2, int(20 * s)
            b = int(12 * s)
            c.configure(height=int(ph + 70 * s))
            c.create_rectangle(x0 - b, y0 - b, x0 + pw + b, y0 + ph + b, outline=C["state.warning"], dash=(4, 3))
            _page(c, x0, y0, pw, ph)
            c.create_rectangle(x0 + pw * 0.18, y0 + ph * 0.16, x0 + pw * 0.82, y0 + ph * 0.5,
                               fill=th.mix(C["accent.primary"], C["bg.page"], 0.35), outline="")
            _lines(c, x0 + pw * 0.18, y0 + ph * 0.55, x0 + pw * 0.82, y0 + ph * 0.86, 4)
            return T(f"Solid edge: the trim (your book page size, {pw_in:g} × {ph_in:g} in). Dashed line: where "
                     f"bleed would go - BookForge doesn't add it.")
        if kind == "duplex":
            flip, duplex, landscape = app._term_printer()
            sw, sh = (int(96 * s), int(70 * s)) if landscape else (int(70 * s), int(96 * s))
            c.configure(height=int(sh + 60 * s))
            xs = (W / 2 - sw - int(24 * s), W / 2 + int(24 * s))
            for i, x in enumerate(xs):
                _page(c, x, int(10 * s), sw, sh)
                _lines(c, x + 8, int(18 * s), x + sw - 8, int(10 * s) + sh - 8, 4)
                c.create_text(x + sw / 2, int(10 * s) + sh + int(14 * s),
                              text=(T("First side") if i == 0 else T("Second side")) if duplex else
                              (T("Front (fronts file)") if i == 0 else T("Back (backs file)")),
                              fill=C["text.primary"], font=shell.ui(10.5, True))
            c.create_line(xs[0] + sw + 6, int(10 * s) + sh / 2, xs[1] - 6, int(10 * s) + sh / 2,
                          fill=C["accent.primary"], width=2, arrow="last")
            if duplex and flip:                   # the edge the paper turns over on, on both sides
                for x in xs:
                    y0 = int(10 * s)
                    long_is_w = sw >= sh
                    horiz = (flip == "long") == long_is_w      # the flip edge runs across (top edge) or down (left)
                    if horiz:
                        c.create_line(x, y0, x + sw, y0, fill=C["accent.warm"], width=4)
                    else:
                        c.create_line(x, y0, x, y0 + sh, fill=C["accent.warm"], width=4)
            if not duplex:
                return T("Single-sided: print the fronts file, put the printed stack back in the tray, then print "
                         "the backs file.")
            return T("Two-sided: flip on the long edge (marked in gold; the printing notes say so too).") \
                if flip == "long" else \
                T("Two-sided: flip on the short edge (marked in gold; the printing notes say so too).")
        if kind == "chapters":
            now = app._term_value("chapter_start", str) or "New page"
            pw, ph, gap = int(46 * s), int(64 * s), int(5 * s)
            c.configure(height=int(ph + 58 * s))
            ex = [("New page", [("end", "3"), ("start", "4")]),
                  ("Right-hand page", [("end", "3"), ("blank", "4"), ("start", "5")]),
                  ("Continuous", [("both", "3")])]
            col = W / 3
            for i, (name, pages) in enumerate(ex):
                total = len(pages) * pw + (len(pages) - 1) * gap
                x = col * i + (col - total) / 2
                on = name == now
                for kind_, num in pages:
                    _page(c, x, int(8 * s), pw, ph, edge=C["accent.primary"] if on else None,
                          fill=th.mix(C["bg.page_edge"], C["bg.page"], 0.45) if kind_ == "blank" else None)
                    y0 = int(8 * s)
                    if kind_ in ("end", "both"):
                        _lines(c, x + 5, y0 + 4, x + pw - 5, y0 + (ph * 0.45 if kind_ == "both" else ph * 0.55), 3)
                    if kind_ in ("start", "both"):
                        top_ = y0 + (ph * 0.52 if kind_ == "both" else ph * 0.3)
                        c.create_line(x + 9, top_, x + pw - 9, top_, fill=C["page.accent"], width=3)
                        _lines(c, x + 5, top_ + 3, x + pw - 5, y0 + ph - 3, 2 if kind_ == "both" else 4)
                    if kind_ == "blank":
                        c.create_text(x + pw / 2, y0 + ph / 2, text=T("blank"), fill=C["page.muted"],
                                      font=shell.ui(8))
                    c.create_text(x + pw / 2, y0 + ph - 7, text=num, fill=C["page.muted"], font=shell.ui(7.5))
                    x += pw + gap
                c.create_text(col * i + col / 2, int(8 * s) + ph + int(14 * s), text=T(name),
                              fill=C["text.accent"] if on else C["text.muted"], font=shell.ui(10.5, on))
            return T("A chapter ends on page 3 and the next one starts: the three choices. Yours is outlined.")
    except (tk.TclError, ValueError, KeyError, TypeError, ZeroDivisionError):
        c.delete("all")
        return None
    return None


# ------------------------------------------------------------------ keyboard shortcuts
SHORTCUTS = [
    (N_("Anywhere in BookForge"), [
        ("Ctrl+S", N_("Save the project")), ("Ctrl+P", N_("Preview the book")),
        ("Ctrl+G", N_("Generate the printing files")), ("Ctrl+1 … Ctrl+7", N_("Go to step 1 to 7")),
        ("Ctrl+0", N_("Go to Home: your book at a glance")),
        ("Ctrl+Tab", N_("Go to the next step")), ("F1", N_("Explain the setting that has the keyboard focus "
                                                         "(or open Help)")),
        ("Tab / Shift+Tab", N_("Move to the next / previous control")),
        ("Space", N_("Press the focused button, or tick or untick the focused box")),
        ("Enter / Space", N_("Open the explanation of the focused “?”")),
        ("Esc", N_("Close an explanation, the walkthrough or the Help window"))]),
    (N_("Preview window"), [("← → / Page Up, Page Down", N_("The page before / after (two pages side by side: the "
                                                             "two before / after)")),
                            ("Home / End", N_("The first / the last page")),
                            (N_("Ctrl + mouse wheel"), N_("Zoom: Fit page, Fit width, Actual size")),
                            ("Esc", N_("Close the preview"))]),
    (N_("Page designer"), [("← → ↑ ↓", N_("Move the chosen item by 1 pt (with Shift: 10 pt)")),
                           ("Ctrl+Z / Ctrl+Y", N_("Undo / redo")), ("Ctrl+D", N_("Duplicate the chosen item")),
                           ("Delete", N_("Delete the chosen item")),
                           (N_("Dragging"), N_("Items snap to the page's middle, margins and edges and to each "
                                               "other; a coloured line shows which"))]),
    (N_("Help window"), [("Ctrl+F", N_("Go to the search box")), ("Enter", N_("In the search box: the next match"))]),
    (N_("Book Editor"), [
        ("Ctrl+B / Ctrl+I / Ctrl+U", N_("Bold / italic / underline")), ("Ctrl+Z / Ctrl+Y", N_("Undo / redo")),
        ("Ctrl+F / Ctrl+H", N_("Find & replace"))]),
    (N_("Chapters & Contents"), [("F2 / Enter", N_("Rename the selected chapter"))]),
    (N_("Edit table of contents"), [
        ("F2 / F3", N_("Rename the entry / type its page number")), ("Space", N_("Show or hide the entry")),
        ("Alt+↑ / Alt+↓", N_("Move the entry up / down")), ("Alt+→ / Alt+←", N_("Indent / outdent")),
        ("Insert / Delete", N_("Add / remove an entry"))]),
    (N_("Adjust page placement"), [("← → ↑ ↓", N_("Move the selected page by 1 pt (with Shift: 10 pt)"))]),
]


# ------------------------------------------------------------------ the Help window
def reflow(block):
    """A help paragraph as one line (the text file wraps it at 80 characters); "- " lines inside it stay lines."""
    lines = block.split("\n")
    out = [lines[0].strip()]
    for ln in lines[1:]:
        if re.match(r"^\s*- ", ln):
            out.append("\n    • " + ln.strip()[2:].strip())
        else:
            out[-1] += " " + ln.strip()
            continue
    return "".join(out)


# the help's topics: (title, the start of the English paragraph that begins it, the step it explains)
TOPICS = [
    (N_("Getting started"), "HOW TO USE BOOKFORGE", None),
    (None, "1. IMPORT BOOK", "src"),
    (N_("Reading scanned PDFs (OCR)"), "READING SCANNED PDFS", None),
    (None, "2. BOOK DETAILS", "info"),
    (None, "3. BOOK STRUCTURE", "front"),
    (None, "4. CHAPTERS & CONTENTS", "chap"),
    (None, "5. PAGE DESIGN", "lay"),
    (None, "6. BOOK EDITOR", "edit"),
    (None, "7. PRINT & EXPORT", "out"),
    (N_("Cover paper and spine width"), "COVER PAPER", None),
    (N_("Presets"), "PRESETS", None),
    (N_("Author's notes"), "AUTHOR'S NOTES", None),
    (N_("Guided or Advanced"), "GUIDED OR ADVANCED", None),
    (N_("Preview and progress"), "PREVIEW BOOK", None),
    (N_("Text kept word for word"), "TEXT IS KEPT WORD FOR WORD", None),
    (N_("Printing the imposed PDF"), "PRINTING THE \"IMPOSED FOR BINDING\" PDF", None),
    (N_("Perfect binding"), "PERFECT BINDING", None),
    (N_("Pictures"), "PICTURES", None),                                                                # (3.0)
    (N_("The Experimental layout"), "THE EXPERIMENTAL LAYOUT", None),
    (N_("Page designs, Single pages and Book flow"), "PAGE DESIGNS, SINGLE PAGES AND BOOK FLOW", None),   # (2.5.0)
    (N_("Forgemaster"), "FORGEMASTER", None),                                                         # (2.5.0)
    (N_("Tips"), "TIPS", None),
]


IMPOSED_TOPIC = "PRINTING THE \"IMPOSED FOR BINDING\" PDF"


def help_topics(help_text, step_names):
    """[(title, step key or None, [English paragraphs], key)] - every paragraph of the help in exactly one topic;
    key: the start of the topic's first English paragraph (TOPICS), to ask for a topic by."""
    blocks = bf_i18n.help_blocks(help_text)
    out = []
    for b in blocks:
        hit = next((tp for tp in TOPICS if b.startswith(tp[1])), None)
        if hit is not None or not out:
            title, start, step = hit if hit else (N_("Getting started"), "", None)
            if title is None:
                n = b.split(".", 1)[0]
                title = f"{n}. " + T(step_names.get(step, step))
            else:
                title = T(title)
            out.append([title, step, [], start])
        out[-1][2].append(b)
    return [tuple(x) for x in out]


class HelpWindow:
    """Help: the topics of the guide, the bookbinding terms (with diagrams), the keyboard shortcuts and the first
    book walkthrough, with a search box. One window; opening it again brings it forward at what was asked."""

    def __init__(self, app, help_text):
        C, s = th.C, shell.scaling(app)
        self.app, self.help_text = app, help_text
        self.k = app.k
        S = self.S = lambda n: f"{self.k}.{n}"                       # noqa: E731
        w = self.w = tk.Toplevel(app)
        w.title(T("Help"))
        sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
        ww, wh = min(int(1040 * s), sw - 60), min(int(700 * s), sh - 90)
        w.geometry(f"{ww}x{wh}+{max(0, (sw - ww) // 2)}+{max(0, (sh - wh) // 3)}")
        w.minsize(min(int(620 * s), sw - 40), min(int(420 * s), sh - 60))
        w.configure(background=C["bg.app"])
        try:
            w.transient(app)
        except tk.TclError:
            pass
        fr = ttk.Frame(w, padding=(int(18 * s), int(14 * s)), style=S("Page.TFrame"))
        fr.pack(fill="both", expand=True)
        fr.columnconfigure(1, weight=1)
        fr.rowconfigure(1, weight=1)
        hd = ttk.Frame(fr, style=S("Page.TFrame"))
        hd.grid(row=0, column=0, columnspan=2, sticky="we", pady=(0, int(12 * s)))
        hd.columnconfigure(0, weight=1)
        ttk.Label(hd, text=T("Help"), style="Stage.Title.TLabel").grid(row=0, column=0, sticky="w")
        sub = ttk.Label(hd, style="Stage.Sub.TLabel", justify="left",
                        text=T("How to use BookForge, bookbinding terms explained, and keyboard shortcuts. Press F1 "
                               "on a setting to see what it means."))
        sub.grid(row=1, column=0, sticky="we", pady=(2, 0))
        app.wrap_to_width(sub)
        if hasattr(app, "start_walkthrough"):
            ttk.Button(hd, text=T("First book walkthrough"), style=shell.button_style(app, "secondary", C["bg.app"]),
                       image=shell.icon("sparkle", int(15 * s), C["accent.primary"]), compound="left",
                       command=lambda: app.start_walkthrough(restart=False)).grid(row=0, column=1, rowspan=2,
                                                                                    sticky="e", padx=(12, 0))
        # ---- left: search and the list
        left = shell.Card(app, fr, tight=True)
        left.stretch = True                     # (the card is as tall as the window gives it, not its contents)
        left.grid(row=1, column=0, sticky="nsew", padx=(0, int(12 * s)))
        left.body.rowconfigure(1, weight=1)
        lc = left.content
        lc.columnconfigure(0, weight=1)
        lc.columnconfigure(1, weight=0)
        lc.rowconfigure(2, weight=1)
        ttk.Label(lc, text=T("Search help"), style=S("CardHint.TLabel")).grid(row=0, column=0, sticky="w")
        self.q = tk.StringVar()
        self.search = ttk.Entry(lc, textvariable=self.q, style=S("TEntry"), width=24)
        self.search.grid(row=1, column=0, columnspan=2, sticky="we", pady=(int(4 * s), int(8 * s)))
        vsb = ttk.Scrollbar(lc, orient="vertical", style="Bf.Vertical.TScrollbar")
        self.list = shell.PageList(lc, C["bg.surface"], vsb=vsb, empty=T("No help found."))
        self.list.configure(width=int(250 * s))
        self.list.grid(row=2, column=0, sticky="nsew")
        vsb.configure(command=self.list.yview)
        vsb.grid(row=2, column=1, sticky="ns")
        # ---- right: what's chosen
        right = shell.Card(app, fr, tight=True)
        right.stretch = True
        right.grid(row=1, column=1, sticky="nsew")
        rc = right.content
        rc.columnconfigure(0, weight=1)
        rc.columnconfigure(1, weight=0)
        rc.rowconfigure(0, weight=1)
        right.body.rowconfigure(1, weight=1)
        self.txt = tk.Text(rc, wrap="word", font=shell.ui(12), padx=int(10 * s), pady=int(8 * s), relief="flat",
                           highlightthickness=0, background=C["bg.surface"], foreground=C["text.primary"],
                           selectbackground=C["selection.bg"], selectforeground=C["selection.fg"],
                           insertbackground=C["text.primary"], spacing1=2, spacing3=4, cursor="arrow", takefocus=1,
                           width=40, height=10)
        tvs = ttk.Scrollbar(rc, orient="vertical", command=self.txt.yview, style="Bf.Vertical.TScrollbar")
        self.txt.configure(yscrollcommand=tvs.set)
        self.txt.grid(row=0, column=0, sticky="nsew")
        tvs.grid(row=0, column=1, sticky="ns")
        self.txt.tag_configure("h1", font=shell.display(22), spacing1=0, spacing3=int(8 * s))
        self.txt.tag_configure("h2", font=shell.ui(13, True), spacing1=int(10 * s), spacing3=int(2 * s))
        self.txt.tag_configure("muted", foreground=C["text.muted"])
        self.txt.tag_configure("small", font=shell.ui(11))
        self.txt.tag_configure("key", font=shell.ui(11.5, True), foreground=C["text.accent"], lmargin1=int(6 * s))
        self.txt.tag_configure("match", background=C["state.warning_bg"], foreground=C["text.primary"])
        self.txt.tag_configure("cur", background=C["selection.bg"])
        self.items = self._items()
        self.shown, self.rows_items, self._extra, self._diag = [], [], [], None
        self.txt.bind("<Configure>", lambda e: self._fit_diagram(), add="+")
        self.list.bind("<<ListboxSelect>>", lambda e: self._picked())
        self.q.trace_add("write", lambda *a: self._filter())
        self.search.bind("<Down>", lambda e: (self.list.focus_set(), self.list._key(1))[1])
        self.search.bind("<Return>", lambda e: self._next_match())
        self.search.bind("<Escape>", lambda e: (self.q.set(""), "break")[1] if self.q.get() else self.close())
        w.bind("<Escape>", lambda e: self.close())
        w.bind("<Control-f>", lambda e: (self.search.focus_set(), "break")[1])
        w.protocol("WM_DELETE_WINDOW", self.close)
        self._filter()

    # ---- what the list holds
    def _items(self):
        names = {k: n for k, n, _c in th.TABS}
        items = [{"kind": "head", "title": T("How to use BookForge")}]
        for title, step, blocks, key in help_topics(self.help_text, names):
            items.append({"kind": "topic", "id": key, "title": title, "step": step, "blocks": blocks})
        items.append({"kind": "head", "title": T("Bookbinding terms")})
        for t in sorted(TERMS, key=lambda t: T(t["title"]).casefold()):
            items.append({"kind": "term", "id": t["key"], "title": T(t["title"])})
        items.append({"kind": "head", "title": T("More")})
        items.append({"kind": "keys", "id": "keys", "title": T("Keyboard shortcuts")})
        if hasattr(self.app, "start_walkthrough"):
            items.append({"kind": "walk", "id": "walk", "title": T("First book walkthrough")})
        for it in items:
            it["search"] = (it["title"] + "\n" + self._plain(it)).casefold()
        return items

    def _plain(self, it):
        if it["kind"] == "topic":
            return "\n".join(T(b) for b in it["blocks"])
        if it["kind"] == "term":
            t = TERM[it["id"]]
            return "\n".join(T(t[k]) for k in ("short", "more", "where"))
        if it["kind"] == "keys":
            return "\n".join(T(a) + " " + " ".join(T(k) + " " + T(d) for k, d in rows) for a, rows in SHORTCUTS)
        if it["kind"] == "walk":
            return T(WALK_ABOUT)
        return ""

    def _filter(self):
        q = self.q.get().strip().casefold()
        keep, head = [], None
        for it in self.items:
            if it["kind"] == "head":
                head = it
                continue
            if not q or q in it["search"]:
                if head is not None:
                    keep.append(head)
                    head = None
                keep.append(it)
        cur = self.shown[0] if self.shown else None
        self.rows_items = keep
        self.list.set_rows([{"text": it["title"].upper() if it["kind"] == "head" else it["title"],
                             "head": it["kind"] == "head"} for it in keep])
        pick = next((n for n, it in enumerate(keep) if it is cur), None)
        if pick is None:
            pick = next((n for n, it in enumerate(keep) if it["kind"] != "head"), None)
        if pick is None:
            self._render(None)
        else:
            self.list.selection_set(pick)
            self.list.see(pick)
            self._render(keep[pick])

    def _picked(self):
        sel = self.list.curselection()
        if sel and 0 <= sel[0] < len(self.rows_items):
            self._render(self.rows_items[sel[0]])

    def select(self, kind, ident):
        """Show one item (a term, a topic of a step, the shortcuts, the walkthrough): the search is cleared."""
        if self.q.get():
            self.q.set("")
        for n, it in enumerate(self.rows_items):
            if it["kind"] == kind and (ident is None or it.get("id") == ident or it.get("step") == ident):
                self.list.selection_set(n)
                self.list.see(n)
                self._render(it)
                return True
        return False

    def close(self):
        try:
            self.w.destroy()
        except tk.TclError:
            pass
        if getattr(self.app, "_help_win", None) is self:
            self.app._help_win = None
        return "break"

    # ---- showing one item
    def _button(self, text, cmd, primary=False):
        b = ttk.Button(self.txt, text=text, command=cmd, style=shell.button_style(
            self.app, "primary" if primary else "secondary", th.C["bg.surface"], small=True))
        self._extra.append(b)
        return b

    def _render(self, it):
        C, s = th.C, shell.scaling(self.app)
        t = self.txt
        t.configure(state="normal")
        t.delete("1.0", "end")
        for b in self._extra:
            try:
                b.destroy()
            except tk.TclError:
                pass
        self._extra, self._diag = [], None
        self.shown = [it] if it else []
        if it is None:
            t.insert("end", T("No help found."), "h2")
            t.insert("end", "\n" + T("Try another word, or clear the search box to see every topic."), "muted")
        elif it["kind"] == "topic":
            t.insert("end", it["title"] + "\n", "h1")
            for b in it["blocks"]:
                tr = T(b)
                if "\n" not in b and b.isupper():
                    if b is it["blocks"][0]:
                        continue                         # (the topic's own heading: the title above says it)
                    t.insert("end", tr + "\n", "h2")
                    continue
                txt = reflow(tr)
                if txt.startswith("- "):
                    txt = "•  " + txt[2:]
                t.insert("end", txt + "\n")
            if it.get("step"):
                i = next((n for n, (k, _nm, _c) in enumerate(th.TABS) if k == it["step"]), None)
                if i is not None:
                    t.insert("end", "\n")
                    t.window_create("end", window=self._button(T("Go to this step"), lambda i=i: self._go_step(i)))
                    t.insert("end", "\n")
        elif it["kind"] == "term":
            term = TERM[it["id"]]
            t.insert("end", T(term["title"]) + "\n", "h1")
            t.insert("end", T(term["short"]) + "\n")
            if term.get("more"):
                t.insert("end", T(term["more"]) + "\n")
            t.insert("end", T("In BookForge:") + " " + T(term["where"]) + "\n", ("muted", "small"))
            if term.get("diagram"):
                cw = self._diagram_width()
                cv = tk.Canvas(t, width=cw, height=int(160 * s), highlightthickness=0, bd=0,
                               background=C["bg.surface"])
                capl = tk.Label(t, background=C["bg.surface"], foreground=C["text.muted"], font=shell.ui(10.5),
                                justify="left", anchor="w", wraplength=cw)
                self._extra += [cv, capl]

                def redraw(e=None, cv=cv, capl=capl, key=it["id"]):
                    try:
                        capl.configure(text=draw_diagram(cv, self.app, key) or "")
                    except tk.TclError:
                        pass
                self._diag = (cv, capl, redraw)
                t.insert("end", "\n")
                t.window_create("end", window=cv)
                t.insert("end", "\n")
                t.window_create("end", window=capl)
                t.insert("end", "\n")
                cv.bind("<Configure>", lambda e, r=redraw: r())
                cv.after_idle(redraw)
            if term.get("related"):
                t.insert("end", "\n" + T("Related terms:") + "  ", "muted")
                for r in term["related"]:
                    t.window_create("end", window=self._button(T(TERM[r]["title"]),
                                                               lambda r=r: self.select("term", r)), padx=3)
                t.insert("end", "\n")
        elif it["kind"] == "keys":
            t.insert("end", T("Keyboard shortcuts") + "\n", "h1")
            for area, rows in SHORTCUTS:
                t.insert("end", T(area) + "\n", "h2")
                for k, d in rows:
                    t.insert("end", T(k), "key")
                    t.insert("end", "   " + T(d) + "\n")
        elif it["kind"] == "walk":
            t.insert("end", T("First book walkthrough") + "\n", "h1")
            t.insert("end", T(WALK_ABOUT) + "\n\n")
            t.window_create("end", window=self._button(T("Start the walkthrough"),
                                                       lambda: self.app.start_walkthrough(restart=False), True))
            if getattr(self.app, "_walk_stage", lambda: 0)():
                t.insert("end", "  ")
                t.window_create("end", window=self._button(T("Start again from the beginning"),
                                                           lambda: self.app.start_walkthrough(restart=True)))
            t.insert("end", "\n")
        self._mark()
        t.configure(state="disabled")
        t.yview_moveto(0)

    def _diagram_width(self):
        s = shell.scaling(self.app)
        return max(int(240 * s), min(int(560 * s), self.txt.winfo_width() - int(50 * s)))

    def _fit_diagram(self):
        """The window was resized: the diagram and its caption take the new width."""
        if not self._diag:
            return
        cv, capl, _redraw = self._diag
        try:
            w = self._diagram_width()
            if abs(int(cv.cget("width")) - w) > 4:
                cv.configure(width=w)                  # (its <Configure> draws it again)
                capl.configure(wraplength=w)
        except tk.TclError:
            pass

    def _go_step(self, i):
        try:
            self.app.show_tab(i)
            self.app.lift()
        except tk.TclError:
            pass

    def _mark(self):
        t = self.txt
        t.tag_remove("match", "1.0", "end")
        t.tag_remove("cur", "1.0", "end")
        q = self.q.get().strip()
        self._matches = []
        if not q:
            return
        at = "1.0"
        while True:
            at, end = shell.text_search(t, q, at, nocase=True)   # (Tk's own nocase search crashes on an emoji)
            if not at:
                break
            t.tag_add("match", at, end)
            self._matches.append(at)
            at = end
        self._mi = -1
        if self._matches:
            t.after_idle(lambda: t.see(self._matches[0]))

    def _next_match(self):
        m = getattr(self, "_matches", [])
        if not m:
            return "break"
        self._mi = (self._mi + 1) % len(m)
        q = self.q.get().strip()
        self.txt.tag_remove("cur", "1.0", "end")
        self.txt.tag_add("cur", m[self._mi], f"{m[self._mi]}+{len(q)}c")
        self.txt.see(m[self._mi])
        return "break"


WALK_ABOUT = N_("A short, optional tour of the eight things you do to make your first book: import a file, check "
                "the book's details, choose the front and back pages, check the chapters, choose the page size and "
                "typography, preview, choose how to print, and generate the files. It explains each step and shows "
                "you where things are; it never changes a setting by itself. You can leave it at any time and carry "
                "on later from where you stopped.")


def open_help(app, term=None, topic=None, kind=None):
    """The Help window (made once; brought forward), showing a term, a step's topic, the shortcuts ("keys") or
    the walkthrough ("walk") when asked."""
    hw = getattr(app, "_help_win", None)
    try:
        alive = hw is not None and hw.w.winfo_exists()
    except tk.TclError:
        alive = False
    if not alive:
        hw = app._help_win = HelpWindow(app, app.HELP_TEXT)
    else:
        try:
            hw.w.deiconify()
            hw.w.lift()
        except tk.TclError:
            pass
    if term:
        hw.select("term", term)
    elif topic:
        hw.select("topic", topic)
    elif kind:
        hw.select(kind, None)
    try:
        hw.w.focus_force()
        hw.search.focus_set() if not (term or topic or kind) else hw.list.focus_set()
    except tk.TclError:
        pass
    return hw
