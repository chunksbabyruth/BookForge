"""The page designer (BookForge 2.2.0): lay out the title page or the contents page freely - text boxes, pictures,
lines, boxes and (contents) the list of entries or single entries - on a picture of the real page.

(2.6.0, GitHub issue #11) "pages": the book's odd and even pages, one design each (tabs), drawn over a page of the
book's own text: the page number as an item, words with {chapter} {part} {page}, "Shows on" and Layer for each item,
and the text area (the book's margins, mirrored on even pages for the binding) as a box whose edges can be dragged.

The page shown is drawn by the same code that prints it (bf_design.page_image), so what you see is what prints.
Drag a box to move it, drag its handles to resize it, or type exact values on the right. The window works on a copy:
Done gives it to the book (App.set_design), Cancel leaves the book as it was.

    App.design_page("title" | "contents" | "pages")   opens it (one designer at a time)

(2.6.0) The Single pages tab shows the book's real pages from the last preview, one at a time, without their design
(bf_design.bare_page), with the design drawn over them as items to change: a change is for this page only (kept in
book.designs["changes"], found again by the page's words - see bf_design), for every page of its kind (the design
itself) or for the odd or even pages of its chapter. The changed pages are listed with what the last preview did
with each.
"""
import os
import tkinter as tk
import tkinter.font as tkfont
from tkinter import colorchooser, filedialog, messagebox, ttk

from reportlab.lib.units import inch

import bf_core
import bf_design as bd
import bf_theme as th
import bf_ui_shell as shell
from bf_i18n import N_, T

HANDLES = ("nw", "n", "ne", "e", "se", "s", "sw", "w")
KIND_NAMES = {"text": N_("Text"), "picture": N_("Picture"), "line": N_("Line"), "box": N_("Box"),
              "list": N_("Contents list"), "entry": N_("Contents entry"), "number": N_("Page number")}
ALIGN_NAMES = [("left", N_("Left")), ("center", N_("Centre")), ("right", N_("Right")), ("justify", N_("Justified"))]
VALIGN_NAMES = [("top", N_("Top")), ("middle", N_("Middle")), ("bottom", N_("Bottom"))]
FIT_NAMES = [("fit", N_("Fit inside the box")), ("fill", N_("Fill the box (cropped)")),
             ("stretch", N_("Stretch to the box"))]
LEADER_NAMES = [("dots", N_("Dots")), ("line", N_("Line")), ("none", N_("None")), ("char", N_("My own character"))]
NUMBER_NAMES = [("right", N_("At the right edge")), ("after", N_("After the words")), ("none", N_("No numbers"))]
SHOW_NAMES = [("both", N_("Words and page number")), ("text", N_("Words only")), ("number", N_("Page number only"))]
OVERFLOW_NAMES = [("continue", N_("Continue on another page with this design")),
                  ("shrink", N_("Make the type smaller to fit"))]
TITLES = {"title": (N_("Design the title page"),
                    N_("Lay out the title page as you like: text, pictures, lines and boxes anywhere on the page. "
                       "Drag to move, drag the handles to resize, or type exact values on the right. The page "
                       "shown is drawn exactly as it prints.")),
          "contents": (N_("Design the contents page"),
                       N_("Lay out the contents page as you like: its list of entries (with their page numbers), "
                          "single entries, text, pictures, lines and boxes anywhere on the page. The page numbers "
                          "come from the last preview; the book always prints the right ones."))}
TITLES["pages"] = (N_("Design the book's pages"),
                   N_("Lay out the page each chapter starts on, every odd (right-hand) page and every even (left-hand) "
                      "page once: the page number anywhere, the chapter's title, words, pictures, lines and boxes. "
                      "Every page of the book uses its design. The dashed box is the text area: drag its edges to "
                      "change the margins. Single pages: go through the book's real pages and change any one."))
# (2.6.0) the page designs' tabs (their designs: book.designs["chapter" | "page_odd" | "page_even"]), and the choices
# of their items
PAGE_TABS = (("chapter", N_("Chapter title page")), ("odd", N_("Odd pages")), ("even", N_("Even pages")))
DESIGN_KEYS = {"chapter": "chapter", "odd": "page_odd", "even": "page_even"}
NUMBER_ALIGN_NAMES = [("left", N_("Left")), ("center", N_("Centre")), ("right", N_("Right"))]
TEXT_MODE_NAMES = [("around", N_("The text flows around it")),
                   ("through_top", N_("The text goes through it, the number on top")),
                   ("through_behind", N_("The text goes through it, the number behind the text"))]
LAYER_NAMES = [("front", N_("In front of the text")), ("behind", N_("Behind the text"))]
SHOW_ON_NAMES = [("title", N_("The title page")), ("front", N_("Pages before the first chapter")),
                 ("blank", N_("Blank pages")), ("pictures", N_("Pages with a placed picture")),
                 ("openers", N_("Chapter opening pages"))]
MARGIN_NAMES = (("margin_top", N_("Top")), ("margin_bottom", N_("Bottom")), ("margin_inner", N_("Inside (spine)")),
                ("margin_outer", N_("Outside")))
SAMPLE_PAGE = {"odd": 13, "even": 12, "chapter": 7}    # the page whose number the designer shows
SINGLE = "single"                                       # (2.6.0) the Single pages tab
SCOPE_NAMES = [("page", N_("This page only")), ("side", N_("Every page of its kind")),
               ("chapter", N_("The pages of this chapter on this side"))]
SHOW_ONLY_NAMES = [("all", N_("All pages")), ("changed", N_("Pages with their own changes")),
                   ("check", N_("Pages whose change needs checking")), ("flow", N_("Pages with a flow check")),
                   ("nonum", N_("Pages without a page number")), ("over", N_("Pages where a design item is on the "
                                                                          "text or a picture"))]
UNDO_MAX = 80


flow = shell.flow          # (2.3.1: rows of buttons that wrap instead of being cut off)


def foot_row(frame, left, right, gap=8, row_gap=6, first_gap=14):
    """(2.6.0) A window's bottom row: `left` widgets from the left edge and `right` ones (the window's buttons) to
    the right edge when all fit on one row; otherwise the left ones wrap from the left and the right ones go on a
    row of their own (or more), right-aligned - never cut off, in every language and window size."""
    def lay(_e=None):
        try:
            width = frame.winfo_width()
            if width <= 1:
                width = 10 ** 6
            lw = sum(w.winfo_reqwidth() for w in left) + gap * max(0, len(left) - 1) + \
                (first_gap - gap if len(left) > 1 else 0)
            rw = sum(w.winfo_reqwidth() for w in right) + gap * max(0, len(right) - 1)
            spots, y, row_h = [], 0, 0
            if lw + first_gap + rw <= width:
                x = 0
                for i, w in enumerate(left):
                    spots.append((w, x, 0))
                    x += w.winfo_reqwidth() + (first_gap if i == 0 else gap)
                x = width - rw
                for w in right:
                    spots.append((w, x, 0))
                    x += w.winfo_reqwidth() + gap
                y_end = max(w.winfo_reqheight() for w in left + right)
            else:
                x = 0
                for i, w in enumerate(left):          # (the left ones, wrapping)
                    if x and x + w.winfo_reqwidth() > width:
                        x, y, row_h = 0, y + row_h + row_gap, 0
                    spots.append((w, x, y))
                    x += w.winfo_reqwidth() + (first_gap if i == 0 else gap)
                    row_h = max(row_h, w.winfo_reqheight())
                y += row_h + row_gap
                rows, row, x, row_h = [], [], 0, 0  # (the right ones, right-aligned rows)
                for w in right:
                    if row and x + w.winfo_reqwidth() > width:
                        rows.append((row, x - gap, row_h))
                        row, x, row_h = [], 0, 0
                    row.append((w, x))
                    x += w.winfo_reqwidth() + gap
                    row_h = max(row_h, w.winfo_reqheight())
                rows.append((row, x - gap, row_h))
                for row, used, rh in rows:
                    shift = max(0, width - used) if width < 10 ** 6 else 0
                    for w, wx in row:
                        spots.append((w, wx + shift, y))
                    y += rh + row_gap
                y_end = y - row_gap
            for w, wx, wy in spots:
                w.place(x=wx, y=wy)
            if int(float(str(frame.cget("height")) or 0)) != y_end:
                frame.configure(height=y_end)
        except tk.TclError:
            pass
    frame.bind("<Configure>", lay, add="+")
    lay()
    return lay


class PageDesigner:
    def __init__(self, app, key, tab="odd", page=None):
        self.app, self.key = app, key
        self.s = shell.scaling(app)
        st = app.collect()
        self.settings = st
        pw, ph = bf_core.page_size_inches(st)
        self.W, self.H = pw * inch, ph * inch
        self.margins = tuple(bd.num(st.get(k), 0, 6, 0.75) * inch
                             for k in ("margin_inner", "margin_outer", "margin_top", "margin_bottom"))
        self.orig_margins = self.margins
        self.tab = tab if key == "pages" else None
        fresh = False
        if key == "pages":                    # (2.6.0) the chapter page, odd and even page designs, each on its tab
            self.orig = {k: bd.clone(bd.get(app.book, DESIGN_KEYS[k])) for k, _n in PAGE_TABS}
            self._tab_sel = {}
            self.sample_paras = self._sample_paras()
            self.fonts = self._fonts()
            auto = self._auto_designs(st)
            self.sides = {}
            for k, _n in PAGE_TABS:
                o = self.orig[k]
                made = bool(o["items"] or o.get("bg"))
                self.sides[k] = bd.clone(o) if made else auto[k]
                # a design made before keeps its choice; a new one is chosen when the designer opens on its tab
                self.sides[k]["use"] = bool(o.get("use")) if made else (
                    self.tab != SINGLE and self._use_key(k) == self._use_key(self.tab))
            self.sides["even"].pop("use", None)
            self.design = self.sides["odd" if self.tab == SINGLE else self.tab]
            self.start = {k: bd.clone(v) for k, v in self.sides.items()}       # (what each tab started with)
            # (2.6.0) Single pages: the book's page changes (a copy), the page shown and what it started as
            self.changes = bd.clone(bd.changes_of(app.book))
            self.orig_changes = bd.clone(self.changes)
            self.sp_page, self.sp_base, self.sp_start, self.sp_look = page, None, None, "odd"
            self.sp_scope, self.sp_filter, self._bare, self.sp_nothing = "page", "all", {}, False
        else:
            cur = bd.get(app.book, key)
            self.orig = bd.clone(cur)
            self.design = bd.clone(cur)
            fresh = not self.design["items"] and not self.design.get("bg")
            if fresh:
                self.design = bd.from_automatic(key, app.book, st, self.W, self.H)
        if key == "pages" and self.tab != SINGLE:
            self.sides[self._use_key(self.tab)]["use"] = True      # (opened to design these pages)
        else:
            self.design["use"] = True
        self.undo_stack, self.redo_stack = [], []
        self.sel = None
        self.page_i = 0
        self._edit_key = None
        self._render_job = None
        self._drag = None
        self._guides = []             # (2.4.0) the snap lines shown while a box is dragged: (axis, where, name)
        self.photo = None
        self.fonts = self._fonts()
        import bf_folio
        self.folio = bf_folio.Folio(st, app.book)        # (2.6.0) the page numbers as the book writes them
        if fresh:
            self.grow_all()
        self.entries = bd.entries_for(app.book, st) if key == "contents" else []
        # the page numbers of the last preview (the window keeps them: the preview typesets a copy of the book)
        self.labels = dict(getattr(app, "toc_labels", None) or getattr(app.book, "_toc_labels", {}) or {})
        self.win = tk.Toplevel(app)
        self.win.title(T(TITLES[key][0]))
        self.win.transient(app)
        self.win.protocol("WM_DELETE_WINDOW", self.cancel)
        self.build()
        self.fit_screen()
        if self.tab == SINGLE:
            self._sp_enter(self.sp_page or 1, commit=False)
        self.render()

    # ------------------------------------------------------------ state
    def alive(self):
        try:
            return bool(self.win.winfo_exists())
        except tk.TclError:
            return False

    def _fonts(self):
        import bf_pdf
        try:
            body, head, _d = bf_pdf.font_roles(self.settings, lambda m: None)
        except Exception:
            body = head = bd.BUILTIN_FONTS
        return bd.Fonts(self.settings, body, head)

    def fields(self):
        """Book Details' words over the source's, as the book is made (bf_core.apply_info)."""
        f = bd.fields_of(self.app.book)
        for k in bd.FIELDS:
            v = (self.settings.get(k) or "").strip()
            if v:
                f[k] = v
        if self.key == "pages" and self.tab == SINGLE:            # (2.6.0) the page's own words, as printed
            info = self._sp_info(self.__dict__.get("_sp_for") or self.sp_page)
            f.update({k: v for k, v in ((info or {}).get("fields") or {}).items()})
            return f
        if self.key == "pages" and "folio" in self.__dict__:    # (2.6.0) the sample page's own words
            ch, part = self._sample_heads()
            f.update(chapter=ch, part=part, page=self.folio.text(SAMPLE_PAGE[self.tab]))
            if self.tab == "chapter":
                f.update(self._chapter_words())
        return f

    def ctx(self):
        c = {"fonts": self.fonts, "fields": self.fields(), "log": lambda m: None,
             "entries": self.entries, "labels": self.labels}
        c["layout"] = bd.layouts(self.design, self.entries, self.W, self.H, self.fonts)
        if self.key == "pages" and self.tab == SINGLE:        # (2.6.0) the page as printed: its own number
            info = self._sp_info(self.__dict__.get("_sp_for") or self.sp_page) or {}
            num = info.get("number")
            c["number"] = (num[0], tuple(num[1]) if num[1] else None) if num else None
            c["folio"] = self.folio
            return c
        if self.key == "pages":               # (2.6.0) a page of the book: its number, chapter and text
            n = SAMPLE_PAGE[self.tab]
            label = self.folio.text(n)
            ch, part = self._sample_heads()
            c["fields"] = dict(c["fields"], chapter=ch, part=part, page=label)
            if self.tab == "chapter":
                c["fields"].update(self._chapter_words())
            c["number"] = (label, (n, False))
            c["folio"] = self.folio
            c["sample"] = self._sample()
        return c

    def text_area(self):
        """(2.6.0) The text area on the tab's page, in points from the top left: (left, top, right, bottom). The
        margins are the book's; on an even (left-hand) page the inside margin is on the right."""
        mi, mo, mt, mb = self.margins
        left = mo if self.even_page() else mi
        right = mi if self.even_page() else mo
        top = mt
        if self.look() == "chapter":          # (the chapter's text starts at "Text starts here")
            size = bd.num(self.settings.get("body_size"), 6, 40, 11.0)
            lead = size * bd.num(self.settings.get("line_spacing"), 0.8, 4.0, 1.3)
            top = bd.text_top(self.design, self.H, mt, mb, lead)
        return left, top, self.W - right, self.H - mb

    def _sample_paras(self):
        """(2.6.0) The words of the book's first chapter with text (plain), enough for a page."""
        out, n = [], 0
        for ch in (self.app.book.active() if hasattr(self.app.book, "active") else []):
            for b in ch.blocks:
                if b.kind in ("para", "quote") and b.text:
                    words = bf_core.plain(b.text)
                    out.append(words)
                    n += len(words)
                    if n > 9000:
                        return out
        return out or [T("Your book's text goes here.")] * 3

    def _auto_designs(self, st):
        """(2.6.0) Start from my current settings, for each tab (the margins as they are in the window)."""
        odd, even = bd.auto_sides(self.app.book, st, self.W, self.H)
        chapter = bd.auto_chapter(self.app.book, st, self.W, self.H, self.fonts, self._chapter_words())
        return {"chapter": chapter, "odd": odd, "even": even}

    def _chapter_words(self):
        """(2.6.0) The words of the book's first chapter as its title page prints them (number line, title in the
        chosen case, sub-heading lines) - the designer's sample chapter."""
        import bf_pdf
        st = self.settings
        n = 0
        for ch in (self.app.book.active() if hasattr(self.app.book, "active") else []):
            if ch.level == 0:
                continue
            n += 1
            title = bf_pdf.apply_case(ch.title, st.get("title_case", "As written"))
            lbl = ch.label
            if not lbl and st.get("chapter_label") not in (None, "None", "") and \
                    not bf_pdf.LABELISH.match(ch.title + " "):
                lbl = bf_pdf.auto_label(st["chapter_label"], n, bf_core.label_language(st))
            subs = [bf_core.plain(b.text) for b in ch.blocks[:3] if b.kind == "subtitle"]
            return {"chapter_label": bf_core.plain(lbl or ""), "chapter_title": bf_core.plain(title or ""),
                    "chapter_subtitle": "\n".join(subs), "chapter_number": str(n)}
        return {"chapter_label": T("Chapter 1"), "chapter_title": T("Chapter title"), "chapter_subtitle": "",
                "chapter_number": "1"}

    def _sample_heads(self):
        """(2.6.0) {chapter} and {part} on the designer's page: the first chapter's title and its part."""
        part, chapter = "", ""
        for ch in (self.app.book.active() if hasattr(self.app.book, "active") else []):
            if ch.level == 0:
                part = bf_core.plain(ch.title or ch.label)
                continue
            chapter = bf_core.plain(ch.title or ch.label)
            break
        return (chapter or bf_core.plain(self.app.book.title or ""))[:70], part

    def _sample(self):
        st = self.settings
        left, top, right, bottom = self.text_area()
        size = bd.num(st.get("body_size"), 6, 40, 11.0)
        return {"area": (left, self.H - bottom, right - left, bottom - top), "paras": self.sample_paras,
                "font": self.fonts.body[0], "size": size,
                "leading": size * bd.num(st.get("line_spacing"), 0.8, 4.0, 1.3),
                "align": "justify" if st.get("align") == "Justified" else "left",
                "indent": bd.num(st.get("indent"), 0, 3, 0.3) * inch,
                "space": bd.num(st.get("para_space"), 0, 72, 0.0)}

    def look(self):
        """(2.6.0) Which design's page is shown: "odd", "even" or "chapter" (on the Single pages tab: its page's)."""
        if self.tab != SINGLE:
            return self.tab
        return self.sp_look

    def even_page(self):
        """(2.6.0) Is the page shown a left-hand (even) page (its inside margin on the right)?"""
        if self.tab == SINGLE:
            return bool(self.sp_page) and self.sp_page % 2 == 0
        return self.tab == "even"

    def item(self, ident=None):
        ident = self.sel if ident is None else ident
        return next((it for it in self.design["items"] if it.get("id") == ident), None)

    def changed(self):
        if self.key == "pages":
            return self.sides != self.orig or self.margins != self.orig_margins or self.changes != self.orig_changes \
                or (self.tab == SINGLE and self.sp_start is not None and self.design != self.sp_start)
        return self.design != self.orig

    def _state(self):
        """What undo keeps: the design (2.6.0: the page designs, the margins and the tab shown)."""
        if self.key == "pages":
            st = {"sides": {k: bd.clone(v) for k, v in self.sides.items()}, "margins": self.margins,
                  "tab": self.tab, "changes": bd.clone(self.changes)}
            if self.tab == SINGLE:            # (2.6.0) the page shown and its design as changed so far
                st.update(page=self.sp_page, design=bd.clone(self.design), start=bd.clone(self.sp_start),
                          base=bd.clone(self.sp_base), look=self.sp_look)
            return st
        return bd.clone(self.design)

    def _set_state(self, st):
        if self.key == "pages":
            self.sides, self.margins, self.tab = st["sides"], st["margins"], st["tab"]
            self.changes = st.get("changes", self.changes)
            if self.tab == SINGLE:
                self.sp_page, self.design, self.sp_start = st["page"], st["design"], st["start"]
                self.sp_base, self.sp_look = st["base"], st["look"]
            else:
                self.design = self.sides[self.tab]
            self._draw_tabs()
        else:
            self.design = st

    def snapshot(self):
        self.undo_stack.append(self._state())
        del self.undo_stack[:-UNDO_MAX]
        self.redo_stack.clear()

    def _before_edit(self, key):
        """One undo step per field typed into (not one per key pressed)."""
        k = (self.sel, key)
        if self._edit_key != k:
            self.snapshot()
            self._edit_key = k

    def undo(self, _e=None):
        if not self.undo_stack:
            return "break"
        self.redo_stack.append(self._state())
        self._set_state(self.undo_stack.pop())
        self._after_history()
        return "break"

    def redo(self, _e=None):
        if not self.redo_stack:
            return "break"
        self.undo_stack.append(self._state())
        self._set_state(self.redo_stack.pop())
        self._after_history()
        return "break"

    def _after_history(self):
        self._edit_key = None
        if self.item() is None:
            self.sel = None
        self.use_var.set(self._use_value())
        self.show_props()
        self.render()

    @staticmethod
    def _use_key(tab):
        """(2.6.0) Whose "use" a tab's Automatic / Designed choice is: the odd design's for the odd AND even pages
        (and on the Single pages tab, which changes pages of those designs)."""
        return "chapter" if tab == "chapter" else "odd"

    def _use_value(self):
        """The Automatic / Designed choice (2.6.0: of the tab shown)."""
        return bool((self.sides[self._use_key(self.tab)] if self.key == "pages" else self.design).get("use"))

    def _use_text(self):
        if self.key == "pages":
            return (N_("Use this design for the page each chapter starts on") if self.tab == "chapter" else
                    N_("Use these designs for the book's odd and even pages"))
        return (N_("Print this design instead of the automatic title page") if self.key == "title" else
                N_("Print this design instead of the automatic contents page"))

    # ------------------------------------------------------------ building the window
    def build(self):
        C, s, app = th.C, self.s, self.app
        for w in list(self.win.winfo_children()):
            w.destroy()
        self.win.configure(background=C["bg.surface"])
        self.win.title(T(TITLES[self.key][0]))
        app._dialog_head(self.win, TITLES[self.key][0], TITLES[self.key][1])
        small = shell.button_style(app, "secondary", C["bg.surface"], small=True)

        bar = tk.Frame(self.win, background=C["bg.surface"])
        bar.pack(fill="x", padx=int(16 * s), pady=(int(2 * s), int(8 * s)))
        adds = [("Add text", self.add_text), ("Add picture...", self.add_picture), ("Add line", self.add_line),
                ("Add box", self.add_box)]
        if self.key == "pages":
            adds.insert(0, ("Add page number", self.add_number))
            tabs = tk.Frame(self.win, background=C["bg.surface"])
            tabs.pack(fill="x", padx=int(16 * s), pady=(int(2 * s), int(4 * s)))
            self.tab_tags = {}
            for k, name in PAGE_TABS + ((SINGLE, N_("Single pages")),):
                tg = shell.Tag(tabs, T(name), command=lambda k=k: self.set_tab(k), bg=C["bg.surface"])
                tg.pack(side="left", padx=(0, int(6 * s)))
                self.tab_tags[k] = tg
        if self.key == "contents":
            adds += [("Add contents list", self.add_list), ("Add one entry...", self.add_entry_menu)]
        buttons = []
        for text, cmd in adds:
            b = ttk.Button(bar, text=text, style=small, command=cmd)
            buttons.append(b)
            if cmd == self.add_entry_menu:
                self.entry_btn = b
        self.undo_btn = ttk.Button(bar, text="Undo", style=small, command=self.undo)
        self.redo_btn = ttk.Button(bar, text="Redo", style=small, command=self.redo)
        # (2.3.1) on a second row when the window is narrower than the buttons (Undo and Redo were cut off)
        self.bar = bar
        flow(bar, buttons + [(self.undo_btn, self.redo_btn)], gap=int(6 * s), row_gap=int(6 * s),
             before={self.undo_btn: int(14 * s)})

        # (2.6.0) the tick box (and Save design... / Use a saved design...) on the left and Cancel / Done on the right
        # when they fit on one row; in a narrower window or a longer language they go on to more rows instead of
        # being cut off (Cancel and Use a saved design... were)
        foot = tk.Frame(self.win, background=C["bg.surface"])
        foot.pack(side="bottom", fill="x", padx=int(16 * s), pady=int(12 * s))
        self.use_var = tk.BooleanVar(value=self._use_value())
        self.use_check = ttk.Checkbutton(foot, text=self._use_text(), variable=self.use_var,
                                         style=app.S("Card.TCheckbutton"), command=self._use_changed)
        left_ = [self.use_check]
        if self.key == "pages":               # (2.6.0) the same look in another book
            small_f = shell.button_style(app, "secondary", C["bg.surface"], small=True)
            left_ += [ttk.Button(foot, text="Save design...", style=small_f, command=self.save_design_file),
                      ttk.Button(foot, text="Use a saved design...", style=small_f, command=self.use_design_file)]
        right_ = [ttk.Button(foot, text="Cancel", style=shell.button_style(app, "secondary", C["bg.surface"]),
                             command=self.cancel),
                  ttk.Button(foot, text="Done", style=shell.button_style(app, "primary", C["bg.surface"]),
                             command=self.done)]
        self._foot_lay = foot_row(foot, left_, right_, gap=int(8 * s), row_gap=int(6 * s), first_gap=int(14 * s))

        # (2.3.1) the notes about the page across the whole window, above the buttons (under the page they had its
        # width only, and two or three notes - or a longer language - ran past their lines and were cut off)
        self.msg = tk.Label(self.win, background=C["bg.surface"], foreground=C["text.warm"], font=shell.ui(11),
                            anchor="nw", justify="left", wraplength=int(700 * s), height=2)
        self.msg.pack(side="bottom", fill="x", padx=int(16 * s), pady=(int(8 * s), 0))
        self.msg.bind("<Configure>", self._msg_width, add="+")

        body = tk.Frame(self.win, background=C["bg.surface"])
        body.pack(fill="both", expand=True, padx=int(16 * s))
        # (2.4.0) the page's column gets the room a bigger window gives (the settings column keeps its width), and
        # the page grows with it - it used to keep the size it opened at
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)
        left = tk.Frame(body, background=C["bg.surface"])
        left.grid(row=0, column=0, sticky="nsew")
        sh = self.app.winfo_screenheight()
        room = max(int(320 * s), min(int(760 * s), sh - int(390 * s)))
        room = min(room, self.__dict__.get("_room") or room)    # (2.3.1: made smaller to fit the screen, below)
        self.k = room / self.H                              # pixels per point on the canvas
        self.pad = int(14 * s)
        self.ox = self.oy = self.pad                        # (2.4.0) where the page's corner is on the canvas
        self.pw_px, self.ph_px = int(round(self.W * self.k)), int(round(self.H * self.k))
        self.cv = tk.Canvas(left, width=self.pw_px + 2 * self.pad, height=self.ph_px + 2 * self.pad,
                            background=C["bg.app"], highlightthickness=1, highlightbackground=C["border.card"],
                            takefocus=1, cursor="arrow")
        self.cv.pack(fill="both", expand=True)
        self.cv.bind("<Configure>", self._canvas_resized, add="+")
        self.shadow = self.cv.create_rectangle(self.pad + 3, self.pad + 3, self.pad + self.pw_px + 3,
                                               self.pad + self.ph_px + 3, fill="#000000", outline="", stipple="gray25")
        self.img_item = self.cv.create_image(self.pad, self.pad, anchor="nw")
        pager = tk.Frame(left, background=C["bg.surface"])
        pager.pack(fill="x", pady=(int(6 * s), 0))
        self.prev_btn = ttk.Button(pager, text="‹", width=3, style=small, command=lambda: self.go_page(-1))
        self.prev_btn.pack(side="left")
        self.page_lab = tk.Label(pager, background=C["bg.surface"], foreground=C["text.muted"], font=shell.ui(11))
        self.page_lab.pack(side="left", padx=int(8 * s))
        self.next_btn = ttk.Button(pager, text="›", width=3, style=small, command=lambda: self.go_page(1))
        self.next_btn.pack(side="left")
        if self.key == "pages":               # (2.6.0: one page each; the sample is a page of the book's text)
            self.page_lab.configure(text="")
            pager.pack_forget()
            self._sp_build(left, small)       # (the Single pages tab's way through the book, under the page)
            self._draw_tabs()

        self.props = shell.ScrollColumn(body, bg=C["bg.surface"])
        self.props.grid(row=0, column=1, sticky="nsew", padx=(int(16 * s), 0))
        self.props.canvas.configure(width=int(340 * s), height=self.ph_px + 2 * self.pad)

        cv = self.cv
        cv.bind("<Button-1>", self._press)
        cv.bind("<B1-Motion>", self._motion)
        cv.bind("<ButtonRelease-1>", self._release)
        cv.bind("<Double-Button-1>", self._double)
        cv.bind("<Motion>", self._hover)
        for keys, d in (("<Left>", (-1, 0)), ("<Right>", (1, 0)), ("<Up>", (0, -1)), ("<Down>", (0, 1))):
            cv.bind(keys, lambda e, d=d: self.nudge(d, 1))
            cv.bind("<Shift-" + keys[1:], lambda e, d=d: self.nudge(d, 10))
        for seq in ("<Delete>", "<BackSpace>"):
            cv.bind(seq, lambda e: self.delete_item())
        cv.bind("<Escape>", lambda e: self.select(None))
        for w in (self.win,):
            w.bind("<Control-z>", self.undo)
            w.bind("<Control-Z>", self.redo)
            w.bind("<Control-y>", self.redo)
            w.bind("<Control-d>", lambda e: (self.duplicate(), "break")[1])
        self.show_props()

    def fit_screen(self):
        app, win = self.app, self.win
        sw, sh = app.winfo_screenwidth(), app.winfo_screenheight()
        win.update_idletasks()
        want_w = self.pw_px + 2 * self.pad + int((340 + 3 * 16 + 30) * self.s)   # (the page, the panel, the gaps)
        nav = self.__dict__.get("sp_nav")
        if nav is not None:                   # (2.6.0) Single pages' row under the page: its widest part fits
            try:
                need = max((c.winfo_reqwidth() for c in nav.winfo_children()), default=0)
                want_w = max(want_w, need + int(16 * self.s) + int((340 + 3 * 16 + 30) * self.s))
            except tk.TclError:
                pass
        w = min(max(want_w, int(760 * self.s)), sw - 16)
        try:
            # (2.3.1) the width first, then the height its contents need at that width: the description at the
            # top and the buttons wrap onto more lines in a narrower window (the notes under the page were cut)
            win.geometry(f"{w}x{max(100, win.winfo_reqheight())}")
            for _i in range(3):
                win.update_idletasks()
        except tk.TclError:
            pass
        self._page_to_screen()
        h = min(win.winfo_reqheight(), sh - 60)
        x = max(0, min(app.winfo_rootx() + int(30 * self.s), sw - w - 8))
        y = max(0, min(app.winfo_rooty() + int(20 * self.s), sh - h - 52))
        try:
            win.geometry(f"{w}x{h}+{x}+{y}")
            win.minsize(min(w, int(760 * self.s)), min(h, int(520 * self.s)))
        except tk.TclError:
            pass

    def _page_to_screen(self):
        """(2.3.1) A smaller picture of the page when the window would be taller than the screen (two rows of buttons,
        a longer description at the top, notes on more lines - a 900 or 768 pixel high screen): the notes under the
        page stay in view. True when the page was made smaller."""
        win = self.win
        try:
            over = win.winfo_reqheight() - (self.app.winfo_screenheight() - 60)
            room = max(int(300 * self.s), self.ph_px - over)
            if over <= 0 or room >= self.ph_px:
                return False
            self._room = room
            self.k = room / self.H
            self.pw_px, self.ph_px = int(round(self.W * self.k)), int(round(self.H * self.k))
            self.ox = self.oy = self.pad
            self.cv.configure(width=self.pw_px + 2 * self.pad, height=self.ph_px + 2 * self.pad)
            self.cv.coords(self.shadow, self.pad + 3, self.pad + 3, self.pad + self.pw_px + 3,
                           self.pad + self.ph_px + 3)
            self.cv.coords(self.img_item, self.pad, self.pad)
            self.props.canvas.configure(height=self.ph_px + 2 * self.pad)
            self.render()
            for _i in range(3):
                win.update_idletasks()
            return True
        except tk.TclError:
            return False

    def _fit_height(self):
        """(2.3.1) Taller when the notes under the page (or a wrapped row of buttons) need more room than the window
        has, up to the screen's height; never smaller (a size you chose is kept)."""
        self._fit_job = None
        if not self.alive():
            return
        win = self.win
        try:
            sh = self.app.winfo_screenheight()
            if win.winfo_height() >= sh - 62:
                self._page_to_screen()
            need, have = win.winfo_reqheight(), win.winfo_height()
            if have > 1 and need > have + 2 and have < sh - 60:
                h = min(need, sh - 60)
                y = max(0, min(win.winfo_y(), sh - h - 52))
                win.geometry(f"{win.winfo_width()}x{h}+{win.winfo_x()}+{y}")
        except tk.TclError:
            pass

    def _fit_height_soon(self):
        if self.__dict__.get("_fit_job") or not self.alive():
            return
        try:
            self._fit_job = self.win.after(60, self._fit_height)
        except tk.TclError:
            self._fit_job = None

    def set_labels(self, labels):
        """A preview was made: its page numbers in the contents list."""
        labels = dict(labels or {})
        if self.alive() and labels != self.labels:
            self.labels = labels
            self.render_soon()
            self.update_msg()

    def refresh(self):
        """Draw the window again (the main window's colours or language changed), keeping the design and choice."""
        if self.alive():
            self.build()
            self.render()

    # ------------------------------------------------------------ the page picture
    def _canvas_resized(self, e):
        """(2.4.0) The page fills the room its canvas has: drag the window bigger (or maximise it) and the page is
        drawn bigger, centred; smaller, and it gets smaller. Only the picture's scale changes - the design is kept
        in fractions of the page, so nothing in it moves."""
        cw, ch = e.width, e.height
        if cw < 60 or ch < 60:
            return
        self._cv_size = (cw, ch)
        two = self._sp_two_on()               # (2.6.0) Single pages: the facing page beside it
        across = 2 * self.W + self.SP_GAP / max(self.k, 1e-6) if two else self.W
        k = min((cw - 2 * self.pad) / across, (ch - 2 * self.pad) / self.H)
        k = max(k, 120 / self.H)
        pw, ph = int(round(self.W * k)), int(round(self.H * k))
        left = max(self.pad, (cw - (2 * pw + self.SP_GAP if two else pw)) // 2)
        ox, oy = left + (pw + self.SP_GAP if two and self.sp_page % 2 == 1 else 0), self.pad
        self._img_x = left
        if (pw, ph, ox, oy) == (self.pw_px, self.ph_px, self.ox, self.oy):
            return
        self.k, self.pw_px, self.ph_px, self.ox, self.oy = k, pw, ph, ox, oy
        try:
            self.cv.coords(self.shadow, ox + 3, oy + 3, ox + pw + 3, oy + ph + 3)
            self.cv.coords(self.img_item, left, oy)
            self.draw_overlay()
        except tk.TclError:
            return
        self.render_soon(60)

    SP_GAP = 6                                # (2.6.0) pixels between two facing pages

    def _sp_two_on(self):
        v = self.__dict__.get("sp_two")
        try:
            return self.key == "pages" and self.tab == SINGLE and bool(v and v.get()) and bool(self.sp_page)
        except tk.TclError:
            return False

    def _sp_relayout(self):
        """Two facing pages turned on or off, or another page: the canvas laid out again."""
        size = self.__dict__.get("_cv_size")
        if size:
            class _E:
                width, height = size
            self.pw_px = -1                    # (forces the layout)
            self._canvas_resized(_E)
        self.render()

    def render_soon(self, delay=120):
        if self._render_job:
            try:
                self.win.after_cancel(self._render_job)
            except tk.TclError:
                pass
        try:
            self._render_job = self.win.after(delay, self.render)
        except tk.TclError:
            self._render_job = None

    def pages(self):
        return max([1] + [len(p) for _k, p in bd.layouts(self.design, self.entries, self.W, self.H,
                                                          self.fonts).values()])

    def render(self):
        self._render_job = None
        if not self.alive():
            return
        n = self.pages()
        self.page_i = max(0, min(self.page_i, n - 1))
        try:
            from PIL import ImageTk
            want = (self.pw_px, self.ph_px)
            if self.key == "pages" and self.tab == SINGLE:
                img = self._sp_image()
                if self._sp_two_on():
                    want = (2 * self.pw_px + self.SP_GAP, self.ph_px)
            else:
                img = bd.page_image(self.design, self.W, self.H, self.ctx(), self.ph_px, self.page_i)
            if img.size != want:
                img = img.resize(want)
            self.photo = ImageTk.PhotoImage(img)
            self.cv.itemconfigure(self.img_item, image=self.photo)
        except Exception as e:
            self.msg.configure(text=T("The page couldn't be drawn ({0}).").format(type(e).__name__))
        self.page_lab.configure(text=T("Page {0} of {1}").format(self.page_i + 1, n))
        for b, on in ((self.prev_btn, self.page_i > 0), (self.next_btn, self.page_i < n - 1)):
            b.state(["!disabled"] if on else ["disabled"])
        self.undo_btn.state(["!disabled"] if self.undo_stack else ["disabled"])
        self.redo_btn.state(["!disabled"] if self.redo_stack else ["disabled"])
        self.draw_overlay()
        self.update_msg()
        if self.key == "pages" and self.tab == SINGLE:
            self._sp_nav_update()

    def go_page(self, d):
        self.page_i += d
        self.render()

    def update_msg(self):
        notes = []
        it = self.item()
        if it is not None and it.get("kind") == "text":
            need, have = bd.text_height(it, self.W, self.H, self.fonts, self.fields())
            if need > have + 1:
                notes.append(T("The box is smaller than its words, so they print smaller to fit it: make the box "
                               "taller to print them at their size."))
        if it is not None and it.get("kind") == "entry" and not any(e.get("uid") == it.get("uid") for e in self.entries):
            notes.append(T("This entry isn't in the contents any more (left out or removed), so it isn't printed."))
        if self.key == "contents":
            for k, pages in bd.layouts(self.design, self.entries, self.W, self.H, self.fonts).values():
                if k < 0.999:
                    notes.append(T("The list's type is made {0} % smaller so it fits its box.").format(
                        round((1 - k) * 100)))
                elif len(pages) > 1:
                    notes.append(T("The list continues on {0} pages with this design.").format(len(pages)))
            if not self.labels:
                notes.append(T("Page numbers show after the first preview (Preview book); the book always prints "
                               "the right ones."))
        if self.key == "pages" and self.tab == SINGLE:      # (2.6.0) the page shown
            if self._sp_ex() is None:
                notes.append(T("Preview the book first (Preview book): Single pages shows the book's real pages."))
            elif not self._sp_fresh():
                notes.append(T("These pages are from the last preview: settings or the text were changed since. Update "
                               "the pages to see them as they print now."))
            if self.sp_nothing:
                notes.append(T("Nothing on this page: no page number, headers or decorations (untick it in the panel "
                               "to change the page)."))
            elif self._sp_ex() is not None and self.sp_base is None:
                notes.append(T("This page has nothing of the page designs, so nothing on it can be changed here."))
        if self.key == "pages":              # (2.6.0)
            if it is not None and it.get("kind") == "number" and self.number_in_text(it):
                notes.append(T("The number is inside the text area: {0}.").format(
                    T(dict(TEXT_MODE_NAMES).get(it.get("text_mode"), TEXT_MODE_NAMES[0][1])).lower()))
            over = [o for o in self.design["items"] if o.get("kind") != "number" and bd.layer_of(o) == "front"
                    and self.number_in_text(o)]
            if over:
                notes.append(T("{0} item(s) in front of the text area print over the text: choose Behind the text "
                               "for them (Layer), or move them into a margin.").format(len(over)))
        if not self.use_var.get():
            notes.append(T("Not used now: the automatic pages are printed. Tick the box below to use these designs."
                           if self.key == "pages" else
                           "Not used now: the automatic page is printed. Tick the box below to print this design."))
        text = "  ".join(notes)
        if text != self.msg.cget("text"):
            self.msg.configure(text=text)
            self._size_msg()

    def _size_msg(self):
        """(2.3.1) As many lines as the notes need (at least 2, so the window doesn't jump for a short one)."""
        try:
            import tkinter.font as tkfont
            self.msg.configure(height=0)
            line = max(1, tkfont.Font(font=self.msg.cget("font")).metrics("linespace"))
            lines = round((self.msg.winfo_reqheight() - 2) / line)
            self.msg.configure(height=max(2, lines))
        except (tk.TclError, ValueError):
            return
        self._fit_height_soon()

    def _msg_width(self, e):
        w = max(100, e.width - 4)
        try:
            if int(float(str(self.msg.cget("wraplength")))) != w:
                self.msg.configure(wraplength=w)
                self._size_msg()
        except (tk.TclError, ValueError):
            pass

    # ------------------------------------------------------------ the boxes over the page
    def to_px(self, fx, fy):
        return self.ox + fx * self.pw_px, self.oy + fy * self.ph_px

    def to_frac(self, px, py):
        return (px - self.ox) / max(1, self.pw_px), (py - self.oy) / max(1, self.ph_px)

    def shown_items(self):
        if self.key == "pages" and self.tab == SINGLE:      # (2.6.0) the items that print on this page
            kinds = (self._sp_info(self.sp_page) or {}).get("kinds")
            return [it for it in self.design["items"] if kinds is None or bd.shows_here(it, set(kinds))]
        return [it for it in self.design["items"] if not (self.page_i and it.get("first_only"))]

    def draw_overlay(self):
        C, cv = th.C, self.cv
        cv.delete("ov")
        if self.key == "pages":               # (2.6.0) the text area: its edges are the margins (dragged)
            left, top, right, bottom = self.text_area()
            x0, y0 = self.to_px(left / self.W, top / self.H)
            x1, y1 = self.to_px(right / self.W, bottom / self.H)
            cv.create_rectangle(x0, y0, x1, y1, outline="#4F7FA8", dash=(4, 3), width=1, tags="ov")
            hs = max(3, int(3 * self.s))
            for hx, hy in self.area_handles().values():
                cv.create_rectangle(hx - hs, hy - hs, hx + hs, hy + hs, fill="#FFFFFF", outline="#4F7FA8", tags="ov")
            if self.look() == "chapter":
                cv.create_text(x0 + 4, y0 - 3, text=T("Text starts here"), anchor="sw", fill="#4F7FA8",
                               font=shell.ui(9), tags="ov")
        else:
            mi, mo, mt, mb = self.margins
            x0, y0 = self.to_px(mi / self.W, mt / self.H)
            x1, y1 = self.to_px(1 - mo / self.W, 1 - mb / self.H)
            cv.create_rectangle(x0, y0, x1, y1, outline="#8FA3B8", dash=(1, 4), tags="ov")
        for it in self.shown_items():
            a, b, c, d = self.item_px(it)
            if it.get("id") == self.sel:
                continue
            if it.get("kind") == "line":
                cv.create_line(a, b, c, d, fill="#5FB0C8", dash=(3, 3), tags="ov")
            else:
                cv.create_rectangle(min(a, c), min(b, d), max(a, c), max(b, d), outline="#5FB0C8", dash=(3, 3),
                                    tags="ov")
        it = self.item()
        if it is None or (self.page_i and it.get("first_only")):
            self._draw_guides()
            return
        acc = C["accent.primary"]
        a, b, c, d = self.item_px(it)
        hs = max(4, int(4 * self.s))
        if it.get("kind") == "line":
            cv.create_line(a, b, c, d, fill=acc, width=2, tags="ov")
            for hx, hy in ((a, b), (c, d)):
                cv.create_rectangle(hx - hs, hy - hs, hx + hs, hy + hs, fill="#FFFFFF", outline=acc, tags="ov")
            self._draw_guides()
            return
        l, t, r, btm = min(a, c), min(b, d), max(a, c), max(b, d)
        cv.create_rectangle(l, t, r, btm, outline="#FFFFFF", width=3, tags="ov")
        cv.create_rectangle(l, t, r, btm, outline=acc, width=2, tags="ov")
        for name, (hx, hy) in self.handle_points(l, t, r, btm).items():
            cv.create_rectangle(hx - hs, hy - hs, hx + hs, hy + hs, fill="#FFFFFF", outline=acc, tags="ov")
        self._draw_guides()

    GUIDE_INK = "#E0337A"       # (2.4.0) the snap lines: one bright colour that shows on white, cream and dark pages

    def _draw_guides(self):
        """(2.4.0) The lines a box snaps to while it is dragged, drawn over everything: a line across the whole page
        (and a little past it) with its name at the end - Centre, Margin, Page edge or Lined up with another item.
        Before 2.4.0 the line was drawn and then wiped at once by the redraw of the selection, so it never showed."""
        cv = self.cv
        cv.delete("guide")
        if not self._guides:
            return
        ink, s = self.GUIDE_INK, self.s
        width = max(1, int(round(1.5 * s)))
        over = int(8 * s)
        done = set()
        for axis, where, name in self._guides:
            if (axis, round(where, 4)) in done:
                continue
            done.add((axis, round(where, 4)))
            if axis == "x":
                px, _ = self.to_px(where, 0)
                cv.create_line(px, self.oy - over, px, self.oy + self.ph_px + over, fill=ink, width=width,
                               dash=(6, 3), tags=("guide", "ov"))
                lx, ly, anchor = px + int(4 * s), self.oy + int(3 * s), "nw"
                if px > self.ox + self.pw_px * 0.7:
                    lx, anchor = px - int(4 * s), "ne"
            else:
                _, py = self.to_px(0, where)
                cv.create_line(self.ox - over, py, self.ox + self.pw_px + over, py, fill=ink, width=width,
                               dash=(6, 3), tags=("guide", "ov"))
                lx, ly, anchor = self.ox + int(4 * s), py - int(3 * s), "sw"
                if py < self.oy + self.ph_px * 0.15:
                    ly, anchor = py + int(3 * s), "nw"
            t = cv.create_text(lx, ly, text=T(name), anchor=anchor, fill="#FFFFFF", font=shell.ui(9, True),
                               tags=("guide", "ov"))
            bx = cv.bbox(t)
            if bx:
                pad = int(3 * s)
                r = cv.create_rectangle(bx[0] - pad, bx[1] - 1, bx[2] + pad, bx[3] + 1, fill=ink, outline="",
                                        tags=("guide", "ov"))
                cv.tag_lower(r, t)

    @staticmethod
    def handle_points(l, t, r, b):
        mx, my = (l + r) / 2, (t + b) / 2
        return {"nw": (l, t), "n": (mx, t), "ne": (r, t), "e": (r, my), "se": (r, b), "s": (mx, b), "sw": (l, b),
                "w": (l, my)}

    def item_px(self, it):
        x, y = bd.num(it.get("x"), -1, 2, 0), bd.num(it.get("y"), -1, 2, 0)
        w, h = bd.num(it.get("w"), -2, 3, 0), bd.num(it.get("h"), -2, 3, 0)
        a, b = self.to_px(x, y)
        c, d = self.to_px(x + w, y + h)
        return a, b, c, d

    def hit(self, px, py):
        """(item id, handle name or None) under a point: the chosen item's handles first, then the top item."""
        hs = max(6, int(7 * self.s))
        it = self.item()
        if it is not None and not (self.page_i and it.get("first_only")):
            a, b, c, d = self.item_px(it)
            if it.get("kind") == "line":
                pts = {"start": (a, b), "end": (c, d)}
            else:
                pts = self.handle_points(min(a, c), min(b, d), max(a, c), max(b, d))
            for name, (hx, hy) in pts.items():
                if abs(px - hx) <= hs and abs(py - hy) <= hs:
                    return it["id"], name
        for it in reversed(self.shown_items()):
            a, b, c, d = self.item_px(it)
            if it.get("kind") == "line":
                if _near_segment(px, py, a, b, c, d) <= hs:
                    return it["id"], None
            elif min(a, c) - 2 <= px <= max(a, c) + 2 and min(b, d) - 2 <= py <= max(b, d) + 2:
                return it["id"], None
        return None, None

    # ------------------------------------------------------------ mouse and keys
    def _hover(self, e):
        _i, handle = self.hit(e.x, e.y)
        if _i is None:
            edge = self.area_edge(e.x, e.y)
            if edge is not None:
                handle = "w" if edge in ("left", "right") else "n"
        cursor = {"n": "sb_v_double_arrow", "s": "sb_v_double_arrow", "e": "sb_h_double_arrow",
                  "w": "sb_h_double_arrow", "nw": "sizing", "se": "sizing", "ne": "sizing", "sw": "sizing",
                  "start": "crosshair", "end": "crosshair"}.get(handle, "fleur" if _i else "arrow")
        try:
            self.cv.configure(cursor=cursor)
        except tk.TclError:
            pass

    def area_handles(self):
        """(2.6.0) The text area's edge handles on the canvas: {"left" | "right" | "top" | "bottom": (x, y)} (the
        chapter page: "top" only, its "Text starts here" line)."""
        if self.tab == SINGLE:                # (the margins are the book's: changed on the other tabs)
            return {}
        left, top, right, bottom = self.text_area()
        x0, y0 = self.to_px(left / self.W, top / self.H)
        x1, y1 = self.to_px(right / self.W, bottom / self.H)
        if self.tab == "chapter":
            return {"top": ((x0 + x1) / 2, y0)}
        return {"left": (x0, (y0 + y1) / 2), "right": (x1, (y0 + y1) / 2), "top": ((x0 + x1) / 2, y0),
                "bottom": ((x0 + x1) / 2, y1)}

    def area_edge(self, px, py):
        """(2.6.0) The text area's edge under a point (on its line, a few pixels either side), or None."""
        if self.key != "pages" or self.tab == SINGLE:
            return None
        tol = max(5, int(6 * self.s))
        left, top, right, bottom = self.text_area()
        x0, y0 = self.to_px(left / self.W, top / self.H)
        x1, y1 = self.to_px(right / self.W, bottom / self.H)
        if self.tab == "chapter":             # (only "Text starts here": the sides and bottom are the margins)
            return "top" if x0 - tol <= px <= x1 + tol and abs(py - y0) <= tol else None
        if y0 - tol <= py <= y1 + tol:
            if abs(px - x0) <= tol:
                return "left"
            if abs(px - x1) <= tol:
                return "right"
        if x0 - tol <= px <= x1 + tol:
            if abs(py - y0) <= tol:
                return "top"
            if abs(py - y1) <= tol:
                return "bottom"
        return None

    def margin_of(self, edge):
        """(2.6.0) Which margin a text area edge is on this tab: the inside margin is on the right of an even page."""
        even = self.even_page()
        return {"left": 1 if even else 0, "right": 0 if even else 1, "top": 2, "bottom": 3}[edge]

    def set_margin(self, i, pts):
        """(2.6.0) One margin (0 inside, 1 outside, 2 top, 3 bottom) in points, kept where the book can be made:
        at least 0.2 in, and a text area of at least 1.5 x 2 in."""
        m = list(self.margins)
        other = m[1 - i] if i < 2 else m[5 - i]
        room = (self.W if i < 2 else self.H) - other - (1.5 if i < 2 else 2.0) * inch
        m[i] = round(max(0.2 * inch, min(pts, room)) / inch, 3) * inch
        if tuple(m) != self.margins:
            self.margins = tuple(m)
            return True
        return False

    def _press(self, e):
        self.cv.focus_set()
        if self._sp_two_on():                 # (2.6.0) a click on the facing page goes to it
            fx, fy = self.to_frac(e.x, e.y)
            if (fx < 0 or fx > 1) and 0 <= fy <= 1:
                q = self.sp_page - 1 if self.sp_page % 2 else self.sp_page + 1
                if 1 <= q <= self._sp_pages():
                    self.sp_go(q)
                return
        ident, handle = self.hit(e.x, e.y)
        # (2.6.0) the text area's edge, unless the pointer is on the chosen item's handle or on an item smaller
        # than a quarter of the page (the number sits close to the edge; a picture over the page doesn't count)
        edge = self.area_edge(e.x, e.y) if handle is None else None
        if edge is not None and ident is not None:
            o = self.item(ident)
            if abs(bd.num(o.get("w"), -2, 3, 0) * bd.num(o.get("h"), -2, 3, 0)) < 0.25:
                edge = None
        if edge is not None:                  # (2.6.0) dragging the text area's edge: a margin
            if self.sel is not None:
                self.select(None)
            self._drag = {"area": edge, "before": self._state(), "moved": False, "x0": e.x, "y0": e.y}
            return
        if ident != self.sel:
            self.select(ident)
        if ident is None:
            self._drag = None
            return
        it = self.item()
        self._drag = {"handle": handle, "x0": e.x, "y0": e.y, "geom": tuple(bd.num(it.get(k), -2, 3, 0)
                                                                            for k in ("x", "y", "w", "h")),
                      "before": self._state(), "moved": False}

    def _motion(self, e):
        dr = self._drag
        if dr and dr.get("area"):            # (2.6.0) a text area edge: the margin follows the pointer
            if not dr["moved"] and abs(e.x - dr["x0"]) + abs(e.y - dr["y0"]) < 3:
                return
            dr["moved"] = True
            fx, fy = self.to_frac(e.x, e.y)
            edge = dr["area"]
            if self.tab == "chapter":         # "Text starts here"
                v = round(max(0.0, min(1.0, fy)), 5)
                if v != self.design.get("text_top"):
                    self.design["text_top"] = v
                    self.draw_overlay()
                    self._margin_fields()
                    self.render_soon(150)
                return
            pts = {"left": fx * self.W, "right": (1 - fx) * self.W, "top": fy * self.H,
                   "bottom": (1 - fy) * self.H}[edge]
            if self.set_margin(self.margin_of(edge), pts):
                self.draw_overlay()
                self._margin_fields()
                self.render_soon(150)
            return
        it = self.item()
        if not dr or it is None:
            return
        dx, dy = (e.x - dr["x0"]) / max(1, self.pw_px), (e.y - dr["y0"]) / max(1, self.ph_px)
        if not dr["moved"] and abs(e.x - dr["x0"]) + abs(e.y - dr["y0"]) < 3:
            return
        dr["moved"] = True
        x, y, w, h = dr["geom"]
        hd = dr["handle"]
        self._guides = []
        if hd is None:
            x, y = x + dx, y + dy
            x, y = self.snap_move(it, x, y, w, h)
        elif hd == "start":
            x, y, w, h = x + dx, y + dy, w - dx, h - dy
            x, y, w, h = self.snap_edges(it, x, y, w, h, left=True, top=True)
        elif hd == "end":
            w, h = w + dx, h + dy
            x, y, w, h = self.snap_edges(it, x, y, w, h, right=True, bottom=True)
        else:
            if "w" in hd:
                x, w = x + dx, w - dx
            if "e" in hd:
                w = w + dx
            if "n" in hd:
                y, h = y + dy, h - dy
            if "s" in hd:
                h = h + dy
            # (2.4.0) a resized edge snaps to the same lines as a moved box
            x, y, w, h = self.snap_edges(it, x, y, w, h, left="w" in hd, right="e" in hd, top="n" in hd,
                                         bottom="s" in hd)
            mn = 4 / max(1, self.pw_px)
            if w < mn:
                if "w" in hd:
                    x -= mn - w
                w = mn
            if h < mn and it.get("kind") != "line":
                if "n" in hd:
                    y -= mn - h
                h = mn
        it.update(x=round(x, 5), y=round(y, 5), w=round(w, 5), h=round(h, 5))
        self.draw_overlay()
        self._geom_fields()

    def _release(self, _e):
        dr = self._drag
        self._drag = None
        self._guides = []
        self.cv.delete("guide")
        if dr and dr["moved"]:
            self.undo_stack.append(dr["before"])
            del self.undo_stack[:-UNDO_MAX]
            self.redo_stack.clear()
            self._edit_key = None
            self.render()

    def snap_targets(self, it):
        """The lines a box snaps to (fractions of the page): the page's edges, margins and middle first, then
        (2.4.0) the edges and middles of the other items on the page, so boxes line up with each other."""
        mi, mo, mt, mb = self.margins
        if self.even_page():                  # (2.6.0) a left-hand page: the inside margin is on the right
            mi, mo = mo, mi
        gx = [(0.0, N_("Page edge")), (mi / self.W, N_("Margin")), (0.5, N_("Centre")), (1 - mo / self.W, N_("Margin")),
              (1.0, N_("Page edge"))]
        gy = [(0.0, N_("Page edge")), (mt / self.H, N_("Margin")), (0.5, N_("Centre")), (1 - mb / self.H, N_("Margin")),
              (1.0, N_("Page edge"))]
        for o in self.shown_items():
            if o is it or o.get("id") == it.get("id"):
                continue
            ox, oy, ow, oh = (bd.num(o.get(k), -2, 3, 0) for k in ("x", "y", "w", "h"))
            gx += [(v, N_("Lined up with another item")) for v in (ox, ox + ow / 2, ox + ow)]
            gy += [(v, N_("Lined up with another item")) for v in (oy, oy + oh / 2, oy + oh)]
        return gx, gy

    @staticmethod
    def _nearest(points, targets, tol):
        """(distance to move, target, name) for the point closest to a target within tol (the page's own lines
        win a tie: they come first), or None."""
        best = None
        for p in points:
            for g, name in targets:
                d = g - p
                if abs(d) <= tol and (best is None or abs(d) < abs(best[0]) - 1e-9):
                    best = (d, g, name)
        return best

    def _lined_up(self, axis, points, targets, px):
        """Every line the box now touches gets shown (its middle on the Centre and its top on a Margin: both)."""
        for g, name in targets:
            if any(abs(g - p) * px < 0.6 for p in points):
                self._guides.append((axis, g, name))

    def snap_move(self, it, x, y, w, h):
        """Moving: the box's edges and middle snap to the page's middle, edges and margins and to the other items
        (a line shows which, with its name)."""
        gx, gy = self.snap_targets(it)
        tol_x, tol_y = 6 / max(1, self.pw_px), 6 / max(1, self.ph_px)
        best = self._nearest((x, x + w / 2, x + w), gx, tol_x)
        if best:
            x += best[0]
            self._lined_up("x", (x, x + w / 2, x + w), gx, self.pw_px)
        best = self._nearest((y, y + h / 2, y + h), gy, tol_y)
        if best:
            y += best[0]
            self._lined_up("y", (y, y + h / 2, y + h), gy, self.ph_px)
        return x, y

    def snap_edges(self, it, x, y, w, h, left=False, right=False, top=False, bottom=False):
        """(2.4.0) Resizing (or moving one end of a line): the edges being dragged snap to the same lines."""
        gx, gy = self.snap_targets(it)
        tol_x, tol_y = 6 / max(1, self.pw_px), 6 / max(1, self.ph_px)
        if left:
            best = self._nearest((x,), gx, tol_x)
            if best:
                x, w = x + best[0], w - best[0]
                self._guides.append(("x", best[1], best[2]))
        elif right:
            best = self._nearest((x + w,), gx, tol_x)
            if best:
                w += best[0]
                self._guides.append(("x", best[1], best[2]))
        if top:
            best = self._nearest((y,), gy, tol_y)
            if best:
                y, h = y + best[0], h - best[0]
                self._guides.append(("y", best[1], best[2]))
        elif bottom:
            best = self._nearest((y + h,), gy, tol_y)
            if best:
                h += best[0]
                self._guides.append(("y", best[1], best[2]))
        return x, y, w, h

    def _double(self, e):
        ident, _h = self.hit(e.x, e.y)
        if ident and self.item(ident).get("kind") == "text" and getattr(self, "text_box", None) is not None:
            self.text_box.focus_set()

    def nudge(self, d, pts):
        it = self.item()
        if it is None:
            return "break"
        self._before_edit("nudge")
        it["x"] = round(bd.num(it.get("x"), -2, 3, 0) + d[0] * pts / self.W, 5)
        it["y"] = round(bd.num(it.get("y"), -2, 3, 0) + d[1] * pts / self.H, 5)
        self._geom_fields()
        self.render_soon(60)
        return "break"

    # ------------------------------------------------------------ choosing and changing items
    def select(self, ident):
        self.sel = ident
        self._edit_key = None
        self.show_props()
        self.draw_overlay()
        self.update_msg()

    def add(self, item):
        if self.key == "pages" and self.tab == SINGLE and self.sp_base is None:
            self.msg.configure(text=T("This page has nothing of the page designs, so nothing can be added to it here."))
            return
        self.snapshot()
        self.design["items"].append(item)
        self.select(item["id"])
        self.render()

    def add_text(self):
        self.add(bd.new_item("text", text=T("Your text"), x=0.2, y=0.42, w=0.6, h=0.08, size=20.0))

    def add_picture(self):
        from bf_pictures import PICTURE_FILES, read_picture
        path = filedialog.askopenfilename(title=T("Add picture"), filetypes=PICTURE_FILES, parent=self.win)
        if not path:
            return
        try:
            data, name = read_picture(path)
        except ValueError as e:
            messagebox.showerror("Add picture", f"That picture can't be used: {e}.", parent=self.win)
            return
        self.add(bd.new_item("picture", data=data, name=name or os.path.basename(path), x=0.15, y=0.15, w=0.7,
                             h=0.45, fit="fit"))

    def set_tab(self, tab):
        """(2.6.0) Show another tab's design (the selection on each tab is kept)."""
        if self.key != "pages" or tab == self.tab or (tab not in self.sides and tab != SINGLE):
            return
        self._tab_sel[self.tab] = self.sel
        if self.tab == SINGLE:
            self._sp_commit()
        self.tab = tab
        if tab == SINGLE:
            self._sp_enter(self.sp_page or 1, commit=False)
        else:
            self.design = self.sides[tab]
        self._draw_tabs()
        self.use_var.set(self._use_value())
        try:
            self.use_check.configure(text=T(self._use_text()))
            self._foot_lay()                  # (2.6.0) its words changed: the row laid out again
        except (tk.TclError, AttributeError):
            pass
        self.sel = self._tab_sel.get(tab) if self.item(self._tab_sel.get(tab)) is not None else None
        self._edit_key = None
        self.show_props()
        self.render()

    def _draw_tabs(self):
        if "use_var" in self.__dict__:
            self.use_var.set(self._use_value())
            try:
                self.use_check.configure(text=T(self._use_text()))
                if "_foot_lay" in self.__dict__:
                    self._foot_lay()
            except (tk.TclError, AttributeError):
                pass
        for k, tg in (self.__dict__.get("tab_tags") or {}).items():
            try:
                tg.teal = k == self.tab
                tg.draw()
            except (tk.TclError, AttributeError):
                pass
        nav = self.__dict__.get("sp_nav")
        if nav is not None:                   # (2.6.0) the Single pages tab's way through the book
            try:
                if self.tab == SINGLE:
                    nav.pack(fill="x", pady=(int(6 * self.s), 0))
                    self.sp_strip.pack(fill="x", pady=(int(4 * self.s), 0))
                else:
                    nav.pack_forget()
                    self.sp_strip.pack_forget()
            except tk.TclError:
                pass

    def add_number(self):
        """(2.6.0) The page number on this tab (one each: chosen if it has one), in the automatic look, at the
        bottom of the page, centred under the text area."""
        have = next((it for it in self.design["items"] if it.get("kind") == "number"), None)
        if have is not None:
            self.select(have["id"])
            self.msg.configure(text=T("This page has its page number already (chosen now)."))
            return
        left, _top, right, _bottom = self.text_area()
        mb = self.margins[3]
        size = round(max(9.0, bd.num(self.settings.get("body_size"), 6, 40, 11.0) * 0.8), 2)
        h = min(mb * 0.8, 3 * size)
        self.add(bd.new_item("number", size=size, x=left / self.W, w=(right - left) / self.W,
                             y=(self.H - mb / 2 - h / 2) / self.H, h=h / self.H, text_mode="around"))

    def copy_odd(self, mirror=True):
        """(2.6.0) The even page as a copy of the odd page: mirrored (left and right swapped, for a left-hand page)
        or as it is."""
        if self.tab != "even":
            return
        if self.design["items"] and not messagebox.askyesno(
                "Copy the odd page", "Replace everything on the even page with a copy of the odd page?",
                parent=self.win):
            return
        self.snapshot()
        new = bd.mirrored(self.sides["odd"]) if mirror else bd.clone(self.sides["odd"])
        if not mirror:
            for it in new["items"]:
                it["twin"], it["id"] = it.get("id"), bd.new_id()
        new.pop("use", None)
        self.sides["even"] = self.design = new
        self.select(None)
        self.render()

    def add_line(self):
        self.add(bd.new_item("line", x=0.25, y=0.5, w=0.5, h=0.0))

    def add_box(self):
        self.add(bd.new_item("box", x=0.15, y=0.15, w=0.7, h=0.7))

    def add_list(self):
        have = next((it for it in self.design["items"] if it.get("kind") == "list"), None)
        if have is not None:
            self.select(have["id"])
            self.msg.configure(text=T("The page has its contents list already (chosen now)."))
            return
        st = self.settings
        mi, mo, mt, mb = self.margins
        self.add(bd.new_item("list", x=mi / self.W, y=0.22, w=1 - (mi + mo) / self.W, h=0.78 - mb / self.H,
                             size=round(bd.num(st.get("body_size"), 6, 40, 11.0) * 0.92, 1)))

    def add_entry_menu(self):
        if not self.entries:
            messagebox.showinfo("Add one entry", "The contents has no entries.", parent=self.win)
            return
        m = tk.Menu(self.win, tearoff=0)
        for e in self.entries[:200]:
            if not e.get("uid"):
                continue
            words = (e.get("text") or "")[:60] or T("(no title)")
            m.add_command(label=("    " * int(e.get("level") or 0)) + words,
                          command=lambda u=e["uid"]: self.add_entry(u))
        try:
            b = self.entry_btn
            m.tk_popup(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height())
        finally:
            m.grab_release()

    def add_entry(self, uid):
        mi, mo, _mt, _mb = self.margins
        self.add(bd.new_item("entry", uid=uid, x=mi / self.W, y=0.45, w=1 - (mi + mo) / self.W, h=0.05,
                             size=round(bd.num(self.settings.get("body_size"), 6, 40, 11.0), 1)))

    def delete_item(self):
        it = self.item()
        if it is None:
            return "break"
        self.snapshot()
        self.design["items"] = [x for x in self.design["items"] if x is not it]
        self.select(None)
        self.render()
        return "break"

    def duplicate(self):
        it = self.item()
        if it is None:
            return
        new = bd.clone(it)
        new["id"] = bd.new_id()
        new["x"] = bd.num(new.get("x"), -2, 3, 0) + 0.03
        new["y"] = bd.num(new.get("y"), -2, 3, 0) + 0.03
        self.add(new)

    def restack(self, where):
        it = self.item()
        if it is None:
            return
        items = self.design["items"]
        i = items.index(it)
        j = {"front": len(items) - 1, "back": 0, "up": min(len(items) - 1, i + 1), "down": max(0, i - 1)}[where]
        if i == j:
            return
        self.snapshot()
        items.insert(j, items.pop(i))
        self.render()

    def start_auto(self):
        if self.design["items"] and not messagebox.askyesno(
                "Start from the automatic page", "Replace everything on this page with the automatic page's "
                "lines, to change from there?", parent=self.win):
            return
        self.snapshot()
        use = self.design.get("use", True)
        if self.key == "pages":               # (2.6.0) what the settings print now
            st = dict(self.settings, **{k: self.margins[i] / inch for i, k in enumerate(
                ("margin_inner", "margin_outer", "margin_top", "margin_bottom"))})
            new = self._auto_designs(st)[self.tab]
            if self.tab == "even":
                new.pop("use", None)
            else:
                new["use"] = use
            self.sides[self.tab] = self.design = new
            self.select(None)
            self.render()
            return
        self.design = bd.from_automatic(self.key, self.app.book, self.settings, self.W, self.H)
        self.design["use"] = use
        self.grow_all()
        self.select(None)
        self.render()

    def clear_page(self):
        if self.design["items"] and not messagebox.askyesno(
                "Clear the page", "Take everything off this page? (Undo brings it back.)", parent=self.win):
            return
        self.snapshot()
        self.design["items"] = []
        self.design["bg"] = ""
        self.select(None)
        self.render()

    def _use_changed(self):
        self.snapshot()
        (self.sides[self._use_key(self.tab)] if self.key == "pages" else self.design)["use"] = \
            bool(self.use_var.get())
        if self.key == "pages" and self.tab == SINGLE:       # (2.6.0) the page shown prints with them now (or not)
            self._sp_enter(self.sp_page or 1, commit=False)
            self.render()
        self.update_msg()

    # ------------------------------------------------------------ the properties on the right
    def show_props(self):
        C, s = th.C, self.s
        inner = self.props.inner
        for w in list(inner.winfo_children()):
            w.destroy()
        self._keep_vars = []
        self.text_box = None
        self.geom_vars = {}
        it = self.item()
        box = tk.Frame(inner, background=C["bg.surface"])
        box.pack(fill="x", expand=True)
        box.columnconfigure(1, weight=1)
        self._r = 0
        self.margin_vars = {}
        if it is None and self.key == "pages" and self.tab == SINGLE:      # (2.6.0) the page, the changed pages
            self._single_props(box)
            self._finish(box)
            return
        if it is None and self.key == "pages":          # (2.6.0) the tab's page: its background, the text area
            self._page_props(box)
            self._finish(box)
            return
        if it is None:
            self._head(box, T("The page"))
            self._hint(box, T("Click something on the page to change it, or add text, a picture, a line or a box "
                              "with the buttons above. The dotted line shows the book's margins. Escape (or a "
                              "click beside the page) comes back here."))
            self._color(box, "Background colour", None, "bg", allow_none=True)
            self._hint(box, T("Page size: {0} × {1} in (the book's page size, Page Design).").format(
                f"{self.W / inch:.2f}", f"{self.H / inch:.2f}"))
            r = self._row(box, "Start again")
            small = shell.button_style(self.app, "secondary", C["bg.surface"], small=True)
            flow(r, [ttk.Button(r, text="Start from the automatic page", style=small, command=self.start_auto),
                     ttk.Button(r, text="Clear the page", style=small, command=self.clear_page)],
                 gap=int(6 * s), row_gap=int(4 * s))
            self._finish(box)
            return
        kind = it.get("kind")
        self._head(box, T(KIND_NAMES.get(kind, kind)))
        if kind == "number":                            # (2.6.0) the page number
            self._number_props(box, it)
        elif kind == "text":
            self._text(box, it)
            self._font(box, it, "font")
            self._num(box, it, "Size (pt)", "size", bd.MIN_SIZE, bd.MAX_SIZE, 1)
            self._bools(box, it, [("Bold", "bold"), ("Italic", "italic")])
            self._color(box, "Colour", it, "color")
            self._choice(box, it, "Alignment", "align", ALIGN_NAMES)
            self._choice(box, it, "Up and down in its box", "valign", VALIGN_NAMES)
            self._num(box, it, "Line spacing", "spacing", 0.5, 5.0, 0.05)
        elif kind == "picture":
            r = self._row(box, "")
            ttk.Button(r, text="Choose another picture...", style=self.app.S("TButton"),
                       command=self.replace_picture).pack(side="left")
            self._hint(box, it.get("name") or "")
            self._choice(box, it, "How it fits", "fit", FIT_NAMES)
            r = self._row(box, "")
            ttk.Button(r, text="Fill the whole page", style=self.app.S("TButton"),
                       command=self.fill_page).pack(side="left")
            self._hint(box, T("The whole page, edge to edge: the picture fills it and its edges are trimmed with "
                              "the page."))
        elif kind == "line":
            self._color(box, "Colour", it, "color")
            self._num(box, it, "Width (pt)", "width", 0.1, 72, 0.25)
            if self.key == "pages":            # (2.6.0) the chapter ornament's diamond
                self._bools(box, it, [("A diamond in its middle (a flat line)", "diamond")])
        elif kind == "box":
            self._color(box, "Outline colour", it, "color", allow_none=True)
            self._num(box, it, "Outline width (pt)", "width", 0, 72, 0.25)
            self._color(box, "Fill colour", it, "fill", allow_none=True)
        elif kind in ("list", "entry"):
            if kind == "entry":
                names = [(e["uid"], (e.get("text") or "")[:50] or T("(no title)")) for e in self.entries if e.get("uid")]
                if not any(u == it.get("uid") for u, _n in names):
                    names.append((it.get("uid"), T("(not in the contents now)")))
                self._choice(box, it, "Entry", "uid", names, translate=False)
                self._choice(box, it, "Shows", "show", SHOW_NAMES)
            self._font(box, it, "font")
            self._num(box, it, "Size (pt)", "size", bd.MIN_SIZE, bd.MAX_SIZE, 0.5)
            self._bools(box, it, [("Bold", "bold"), ("Italic", "italic")] +
                        ([("Parts in bold", "part_bold")] if kind == "list" else []))
            self._color(box, "Colour", it, "color")
            self._num(box, it, "Line spacing", "leading", 0.5, 5.0, 0.05)
            if kind == "list":
                self._num(box, it, "Space between entries (pt)", "spacing", 0, 144, 1)
                self._num(box, it, "Indent for each level (in)", "indent", 0, 4, 0.05)
            self._choice(box, it, "Page numbers", "numbers", NUMBER_NAMES)
            self._leader(box, it)
            self._font(box, it, "num_font", label="Page number font", same=True)
            self._num(box, it, "Page number size (pt, 0 = the same)", "num_size", 0, bd.MAX_SIZE, 0.5)
            self._bools(box, it, [("Page numbers in bold", "num_bold")])
            if kind == "list":
                self._choice(box, it, "When the list is longer than its box", "overflow", OVERFLOW_NAMES)
                self._hint(box, T("The entries are the contents' own: Edit contents renames, hides, adds and "
                                  "numbers them, for this list too."))
                self._own_look(box, it)
        if self.key == "pages":
            if kind != "number":
                self._choice(box, it, "Layer", "layer", LAYER_NAMES)
            if self.look() != "chapter":
                self._shows_on(box, it)
        self._geom(box, it)
        if self.key == "contents":
            self._bools(box, it, [("Only on the first page", "first_only")])
        r = self._row(box, "")
        small = shell.button_style(self.app, "secondary", C["bg.surface"], small=True)
        # (2.3.1: "Delete" marked as a text to translate - it was left in English; the rows wrap instead of being cut)
        flow(r, [ttk.Button(r, text=text, style=small, command=cmd)
                 for text, cmd in ((N_("Duplicate"), self.duplicate), (N_("Delete"), self.delete_item))
                 if not (kind == "number" and cmd == self.duplicate)],
             gap=int(6 * s), row_gap=int(4 * s))
        r = self._row(box, "Order")
        flow(r, [ttk.Button(r, text=text, style=small, command=lambda w=where: self.restack(w))
                 for text, where in ((N_("To front"), "front"), (N_("Forward"), "up"), (N_("Backward"), "down"),
                                     (N_("To back"), "back"))],
             gap=int(4 * s), row_gap=int(4 * s))
        self._finish(box)

    def _finish(self, box):
        self.props._fit()

    # -- (2.6.0) the page designs' panels
    def _page_props(self, box):
        C, s = th.C, self.s
        self._head(box, T(dict(PAGE_TABS)[self.tab]))
        if self.tab == "chapter":
            self._chapter_props(box)
            return
        self._hint(box, T("Every odd (right-hand) page of the book is printed with this design." if self.tab == "odd"
                          else "Every even (left-hand) page of the book is printed with this design.") + " " +
                   T("Click something on the page to change it, or add a page number, text, a picture, a line or a "
                     "box with the buttons above."))
        self._color(box, "Background colour", None, "bg", allow_none=True)
        r = self._row(box, "Text area: the book's margins (in)")
        for i, (key, label) in enumerate(MARGIN_NAMES):
            row, col = i // 2, (i % 2) * 2
            tk.Label(r, text=T(label), background=C["bg.surface"], foreground=C["text.muted"], font=shell.ui(10.5),
                     anchor="w").grid(row=row, column=col, sticky="w", pady=1,
                                      padx=(int(10 * s) if col else 0, int(4 * s)))
            idx = {"margin_inner": 0, "margin_outer": 1, "margin_top": 2, "margin_bottom": 3}[key]
            v = tk.StringVar(value=f"{self.margins[idx] / inch:.2f}")
            ttk.Spinbox(r, textvariable=v, from_=0.2, to=6, increment=0.05, width=6,
                        style=self.app.S("TSpinbox")).grid(row=row, column=col + 1, sticky="w", pady=1)

            def typed(*_a, idx=idx, v=v):
                if getattr(self, "_geom_updating", False):
                    return
                try:
                    x = float(v.get().replace(",", ".")) * inch
                except ValueError:
                    return
                if abs(x - self.margins[idx]) < 0.001:
                    return
                self._before_edit(("margin", idx))
                if self.set_margin(idx, x):
                    self.draw_overlay()
                    self.render_soon()
            v.trace_add("write", typed)
            self.margin_vars[idx] = v
        self._hint(box, T("The same margins on every page, mirrored on even pages so the inside margin is always "
                          "at the spine. Drag the dashed box's edges, or type them here (Page Design → Margins & "
                          "spacing changes with them when you press Done)."))
        small = shell.button_style(self.app, "secondary", C["bg.surface"], small=True)
        if self.tab == "even":
            r = self._row(box, "Copy the odd page")
            flow(r, [ttk.Button(r, text="Mirrored", style=small, command=lambda: self.copy_odd(True)),
                     ttk.Button(r, text="As it is", style=small, command=lambda: self.copy_odd(False))],
                 gap=int(6 * s), row_gap=int(4 * s))
        r = self._row(box, "Start again")
        flow(r, [ttk.Button(r, text="Start from my current settings", style=small, command=self.start_auto),
                 ttk.Button(r, text="Clear the page", style=small, command=self.clear_page)],
             gap=int(6 * s), row_gap=int(4 * s))
        self._hint(box, T("Start from my current settings: the page number and running headers as Page numbers & "
                          "headers prints them now, to change from there."))

    def _chapter_props(self, box):
        """(2.6.0) The Chapter title page tab's page: where its text starts, mirrored on even pages, start again."""
        C, s = th.C, self.s
        self._hint(box, T("Every chapter's first page is printed with this design: its number line, title and "
                          "sub-heading go in the boxes with {chapter_label}, {chapter_title} and {chapter_subtitle}. "
                          "Click something on the page to change it, or add a page number, text, a picture, a line or "
                          "a box with the buttons above."))
        if self.settings.get("chapter_start") == "Continuous":
            self._hint(box, T("Chapters run on in Continuous mode, so they have no title page of their own: their "
                              "headings are automatic (Chapter styling → Each chapter starts on)."))
        self._color(box, "Background colour", None, "bg", allow_none=True)
        r = self._row(box, "Text starts here (in, from the top of the page)")
        v = tk.StringVar(value=f"{self.text_area()[1] / inch:.2f}")
        ttk.Spinbox(r, textvariable=v, from_=0, to=self.H / inch, increment=0.05, width=6,
                    style=self.app.S("TSpinbox")).pack(side="left")

        def typed(*_a):
            if getattr(self, "_geom_updating", False):
                return
            try:
                x = float(v.get().replace(",", ".")) * inch / self.H
            except ValueError:
                return
            if 0 <= x <= 1 and abs(x - bd.num(self.design.get("text_top"), 0, 1, bd.TEXT_TOP_STANDARD)) > 1e-6:
                self._set(None, "text_top", round(x, 5))
                self.draw_overlay()
        v.trace_add("write", typed)
        self.margin_vars["text_top"] = v
        self._hint(box, T("Drag the dashed line on the page, or type it here. The text's sides and bottom are the "
                          "book's margins."))
        mv = tk.BooleanVar(value=bool(self.design.get("mirror_even", True)))
        ttk.Checkbutton(self._row(box, ""), text=T("Mirror it on even pages"), variable=mv,
                        style=self.app.S("Card.TCheckbutton"),
                        command=lambda: self._set(None, "mirror_even", bool(mv.get()))).pack(side="left")
        self._keep_vars.append(mv)
        self._hint(box, T("With chapters starting on a new page, a chapter that starts on an even (left-hand) page "
                          "gets this design flipped left to right, so a number in the outer corner stays there."))
        small = shell.button_style(self.app, "secondary", C["bg.surface"], small=True)
        r = self._row(box, "Start again")
        flow(r, [ttk.Button(r, text="Start from my current settings", style=small, command=self.start_auto),
                 ttk.Button(r, text="Clear the page", style=small, command=self.clear_page)],
             gap=int(6 * s), row_gap=int(4 * s))
        self._hint(box, T("Start from my current settings: the chapter heading as Chapter styling and Title alignment "
                          "& position print it now, to change from there."))

    def _margin_fields(self):
        self._geom_updating = True
        try:
            for idx, v in (self.__dict__.get("margin_vars") or {}).items():
                v.set(f"{(self.text_area()[1] if idx == 'text_top' else self.margins[idx]) / inch:.2f}")
        except tk.TclError:
            pass
        finally:
            self._geom_updating = False

    def _number_props(self, box, it):
        self._font(box, it, "font")
        self._num(box, it, "Size (pt)", "size", bd.MIN_SIZE, bd.MAX_SIZE, 0.5)
        self._bools(box, it, [("Bold", "bold"), ("Italic", "italic")])
        self._color(box, "Colour", it, "color")
        self._choice(box, it, "Alignment", "align", NUMBER_ALIGN_NAMES)
        self._words(box, it, "Words before it", "before")
        self._words(box, it, "Words after it", "after")
        self._hint(box, T("For example \u201c\u2014 \u201d and \u201c \u2014\u201d, or \u201cPage \u201d. "
                          "The numerals and the numbering come from Page numbers & headers (pictures too)."))
        self._num(box, it, "Line above it (pt long, 0 = none)", "rule", 0, 2000, 10)
        self._choice(box, it, "When the number is inside the text area", "text_mode", TEXT_MODE_NAMES)
        if not self.number_in_text(it):
            self._hint(box, T("The number is in the margin: the text isn't near it."))
        else:
            self._num(box, it, "Space around it (pt)", "clear", 0, 72, 1)
            self._num(box, it, "Narrowest text beside it (in)", "min_w", 0.25, 6, 0.25)
            self._hint(box, T("Flows around: the text runs beside the number on its wider side, with this much "
                              "space around it; where the text beside it would be narrower than this, it goes "
                              "below the number instead."))

    def number_in_text(self, it):
        """(2.6.0) Does the number's box reach into the text area?"""
        left, top, right, bottom = self.text_area()
        x, y, w, h = bd.box(it, self.W, self.H)
        x0, x1 = min(x, x + w), max(x, x + w)
        y0, y1 = self.H - max(y, y + h), self.H - min(y, y + h)          # (from the top)
        return x0 < right and x1 > left and y0 < bottom and y1 > top

    def _words(self, box, it, label, key):
        r = self._row(box, label)
        v = tk.StringVar(value=str(it.get(key) or ""))
        ttk.Entry(r, textvariable=v, width=16, style=self.app.S("TEntry")).pack(side="left")
        v.trace_add("write", lambda *_a: self._set(it, key, v.get()))
        self._keep_vars.append(v)

    def _shows_on(self, box, it):
        r = self._row(box, "Shows on these pages too")
        on = bd.shows_on(it)
        for i, (key, label) in enumerate(SHOW_ON_NAMES):
            v = tk.BooleanVar(value=on[key])

            def ticked(v=v, key=key):
                new = dict(bd.shows_on(it))
                new[key] = bool(v.get())
                self._set(it, "on", new)
            ttk.Checkbutton(r, text=label, variable=v, style=self.app.S("Card.TCheckbutton"),
                            command=ticked).grid(row=i, column=0, sticky="w")
            self._keep_vars.append(v)
        self._hint(box, T("Every item shows on the book's ordinary text pages; these are the other kinds of page."))

    # -- rows
    def _row(self, box, label):
        C, s = th.C, self.s
        if label:
            # (2.3.1: wraps - a long label in some languages was cut off)
            tk.Label(box, text=T(label), background=C["bg.surface"], foreground=C["text.muted"], font=shell.ui(11),
                     anchor="w", justify="left", wraplength=int(320 * s)).grid(
                row=self._r, column=0, columnspan=2, sticky="w", pady=(int(8 * s), int(2 * s)))
            self._r += 1
        f = tk.Frame(box, background=C["bg.surface"])
        f.grid(row=self._r, column=0, columnspan=2, sticky="we", pady=(0 if label else int(8 * s), 0))
        self._r += 1
        return f

    def _head(self, box, text):
        tk.Label(box, text=text, background=th.C["bg.surface"], foreground=th.C["text.primary"],
                 font=shell.ui(13, True), anchor="w").grid(row=self._r, column=0, columnspan=2, sticky="w")
        self._r += 1

    def _hint(self, box, text):
        if not text:
            return
        tk.Label(box, text=text, background=th.C["bg.surface"], foreground=th.C["text.muted"], font=shell.ui(10.5),
                 anchor="w", justify="left", wraplength=int(320 * self.s)).grid(
            row=self._r, column=0, columnspan=2, sticky="we", pady=(int(4 * self.s), 0))
        self._r += 1

    # (2.2.0) a text box grows to fit its words when they change (the words, font, size, bold / italic, line
    # spacing, or a narrower box); a box you make smaller yourself keeps its size and its words print smaller
    GROW_KEYS = ("text", "font", "size", "bold", "italic", "spacing", "w")

    def grow_to_fit(self, it):
        """Make a text box taller (downwards; upwards at the foot of the page) so its words fit at their size.
        True when it changed."""
        if it is None or it.get("kind") != "text":
            return False
        need, have = bd.text_height(it, self.W, self.H, self.fonts, self.fields())
        if need <= have + 0.5:
            return False
        y, h = bd.num(it.get("y"), -2, 3, 0), bd.num(it.get("h"), -3, 3, 0)
        if h < 0:
            y, h = y + h, -h
        want = min(1.0, (need + 2.0) / self.H)
        it["y"] = round(max(0.0, min(y, 1.0 - want)), 5)
        it["h"] = round(want, 5)
        return True

    def grow_all(self):
        """A design just made from the automatic page: each text box big enough for its lines (a long title on two
        lines), and the boxes below it moved down by as much, so none lands on another."""
        items = sorted(self.design["items"], key=lambda it: bd.num(it.get("y"), -2, 3, 0))
        for i, it in enumerate(items):
            bottom = bd.num(it.get("y"), -2, 3, 0) + abs(bd.num(it.get("h"), -3, 3, 0))
            if self.grow_to_fit(it):
                grew = it["y"] + it["h"] - bottom
                for below in items[i + 1:]:
                    if grew > 0 and bd.num(below.get("y"), -2, 3, 0) >= bottom - 1e-6:
                        below["y"] = round(below["y"] + grew, 5)

    def _set(self, it, key, value, render=True):
        target = self.design if it is None else it
        if target.get(key) == value:
            return
        self._before_edit(key)
        target[key] = value
        if it is not None and key in self.GROW_KEYS and self.grow_to_fit(it):
            try:
                self._geom_fields()
                self.draw_overlay()
            except (tk.TclError, AttributeError):
                pass
        if render:
            self.render_soon()

    def _text(self, box, it):
        r = self._row(box, "What it says")
        t = tk.Text(r, height=4, width=30, wrap="word", font=shell.ui(12), relief="flat", padx=6, pady=4,
                    background=th.C["bg.input"], foreground=th.C["text.primary"],
                    insertbackground=th.C["text.primary"], highlightthickness=1,
                    highlightbackground=th.C["border.card"], highlightcolor=th.C["accent.primary"])
        t.pack(fill="x")
        t.insert("1.0", it.get("text", ""))
        t.edit_modified(False)

        def typed(_e=None):
            if t.edit_modified():
                t.edit_modified(False)
                self._set(it, "text", t.get("1.0", "end-1c"))
        t.bind("<<Modified>>", typed)
        self.text_box = t
        r = self._row(box, "")
        put = tk.Label(r, text=T("Put in:"), background=th.C["bg.surface"], foreground=th.C["text.muted"],
                       font=shell.ui(10.5))
        small = shell.button_style(self.app, "ghost", th.C["bg.surface"], small=True)
        names = bd.FIELDS + (bd.PAGE_FIELDS if self.key == "pages" else ()) + \
            (bd.CHAPTER_FIELDS if self.look() == "chapter" else ())
        fields = [ttk.Button(r, text="{" + f + "}", style=small,
                             command=lambda f=f: (t.insert("insert", "{" + f + "}"), typed())) for f in names]
        flow(r, [put] + fields, before={fields[0]: 4})      # (2.3.1: {credit} was cut off)
        self._hint(box, T("{title}, {subtitle}, {author} and {credit} print the words from Book Details, so the page "
                          "follows them when they change."))
        if self.key == "pages":
            self._hint(box, T("{chapter} prints the chapter's title (as the running header does: \u201cNotes\u201d "
                              "on notes pages), {part} the part's title, {page} the page's number."))
        if self.look() == "chapter":
            self._hint(box, T("{chapter_label} prints the chapter's number line, {chapter_title} its title, "
                              "{chapter_subtitle} its sub-heading lines, {chapter_number} its number (1, 2, 3...)."))

    def _num(self, box, it, label, key, lo, hi, step):
        r = self._row(box, label)
        v = tk.StringVar(value=_fmt(bd.num(it.get(key), lo, hi, lo)))
        sp = ttk.Spinbox(r, textvariable=v, from_=lo, to=hi, increment=step, width=8, style=self.app.S("TSpinbox"))
        sp.pack(side="left")

        def typed(*_a):
            try:
                x = float(v.get().replace(",", "."))
            except ValueError:
                return
            if lo <= x <= hi:
                self._set(it, key, x)
        v.trace_add("write", typed)
        self._keep_vars.append(v)

    def _bools(self, box, it, pairs):
        r = self._row(box, "")
        for label, key in pairs:
            v = tk.BooleanVar(value=bool(it.get(key)))
            ttk.Checkbutton(r, text=label, variable=v, style=self.app.S("Card.TCheckbutton"),
                            command=lambda v=v, k=key: self._set(it, k, bool(v.get()))).pack(
                side="left", padx=(0, int(12 * self.s)))
            self._keep_vars.append(v)

    def _choice(self, box, it, label, key, pairs, translate=True):
        r = self._row(box, label)
        names = [T(n) if translate else n for _v, n in pairs]
        cur = next((i for i, (val, _n) in enumerate(pairs) if val == it.get(key)), 0)
        v = tk.StringVar(value=names[cur] if names else "")
        try:                    # (2.6.0) a few choices too long for a dropdown in the panel: one under the other
            f = tkfont.nametofont("TkDefaultFont")
            long_ = len(names) <= 4 and max((f.measure(n) for n in names), default=0) > int(290 * self.s)
        except tk.TclError:
            long_ = False
        if long_:
            for n in names:
                rb = ttk.Radiobutton(r, text=n, value=n, variable=v, style=self.app.S("Card.TRadiobutton"),
                                     command=lambda: chosen())
                rb.pack(fill="x", anchor="w")
                self.app.wrap_button(rb)
        else:
            cb = ttk.Combobox(r, textvariable=v, values=names, state="readonly", width=34,
                              style=self.app.S("TCombobox"))
            cb.pack(side="left", fill="x", expand=True)
            cb.bind("<<ComboboxSelected>>", lambda e: chosen())

        def chosen(_e=None):
            try:
                val = pairs[names.index(v.get())][0]
            except ValueError:
                return
            self._set(it, key, val)
            if key in ("uid", "numbers", "show"):
                self.update_msg()
        self._keep_vars.append(v)

    def _font(self, box, it, key, label="Font", same=False):
        r = self._row(box, label)
        own = [("", T("The same as the entries") if same else T("The book's text font"))]
        if not same:
            own.append((bd.HEADINGS, T("The book's heading font")))
        fams = [(f, T(f)) for f in (getattr(self.app, "fonts", None) or [])]   # (2.3.1: "Times (built-in)" translated)
        pairs = own + fams
        names = [n for _v, n in pairs]
        cur = next((i for i, (val, _n) in enumerate(pairs) if val == (it.get(key) or "")), 0)
        v = tk.StringVar(value=names[cur])
        cb = ttk.Combobox(r, textvariable=v, values=names, state="readonly", width=34, style=self.app.S("TCombobox"))
        cb.pack(side="left", fill="x", expand=True)

        def chosen(_e=None):
            try:
                val = pairs[names.index(v.get())][0]
            except ValueError:
                return
            self._set(it, key, val)
        cb.bind("<<ComboboxSelected>>", chosen)
        self._keep_vars.append(v)

    def _leader(self, box, it):
        r = self._row(box, "Between the words and the number")
        lead = it.get("leader") or "dots"
        mode = "char" if lead.startswith("char:") else lead
        names = [T(n) for _v, n in LEADER_NAMES]
        v = tk.StringVar(value=names[[x for x, _n in LEADER_NAMES].index(mode)] if mode in
                         [x for x, _n in LEADER_NAMES] else names[0])
        cb = ttk.Combobox(r, textvariable=v, values=names, state="readonly", width=20, style=self.app.S("TCombobox"))
        cb.pack(side="left")
        cv = tk.StringVar(value=lead[5:6] if lead.startswith("char:") else "·")
        ent = ttk.Entry(r, textvariable=cv, width=3, style=self.app.S("TEntry"))
        ent.pack(side="left", padx=(int(8 * self.s), 0))

        def chosen(*_a):
            try:
                val = LEADER_NAMES[names.index(v.get())][0]
            except ValueError:
                return
            if val == "char":
                ch = (cv.get() or "·")[:1]
                val = "char:" + ch
            self._set(it, "leader", val)
        cb.bind("<<ComboboxSelected>>", chosen)
        cv.trace_add("write", lambda *_a: chosen() if v.get() == names[3] else None)
        self._keep_vars.extend([v, cv])

    def _color(self, box, label, it, key, allow_none=False):
        C, s = th.C, self.s
        r = self._row(box, label)
        target = self.design if it is None else it
        chip = tk.Canvas(r, width=int(28 * s), height=int(24 * s), highlightthickness=1,
                         highlightbackground=C["border.card"], background=C["bg.surface"], cursor="hand2")
        chip.pack(side="left")
        v = tk.StringVar(value=(target.get(key) or ""))
        ent = ttk.Entry(r, textvariable=v, width=10, style=self.app.S("TEntry"), font=(th.MONO, 11))
        ent.pack(side="left", padx=(int(8 * s), 0))

        def paint():
            chip.delete("all")
            col = target.get(key) or ""
            if bd.color(col) is None:
                chip.create_line(2, int(24 * s) - 2, int(28 * s) - 2, 2, fill=C["state.error"], width=2)
            else:
                chip.create_rectangle(2, 2, int(28 * s) - 2, int(24 * s) - 2, fill=col, outline="")

        def typed(*_a):
            t = v.get().strip()
            m = t.lstrip("#")
            if len(m) == 6 and all(ch in "0123456789abcdefABCDEF" for ch in m):
                self._set(it, key, "#" + m.upper())
                paint()
            elif allow_none and not t:
                self._set(it, key, "")
                paint()

        def pick(_e=None):
            try:
                got = colorchooser.askcolor(color=bd.color(target.get(key)) and target.get(key) or "#000000",
                                            parent=self.win, title=T(label))
            except tk.TclError:
                return
            if got and got[1]:
                v.set(got[1].upper())
        chip.bind("<Button-1>", pick)
        ttk.Button(r, text="Choose...", style=shell.button_style(self.app, "secondary", C["bg.surface"], small=True),
                   command=pick).pack(side="left", padx=(int(8 * s), 0))
        if allow_none:
            ttk.Button(r, text="None", style=shell.button_style(self.app, "ghost", C["bg.surface"], small=True),
                       command=lambda: v.set("")).pack(side="left", padx=(int(4 * s), 0))
        v.trace_add("write", typed)
        paint()
        self._keep_vars.append(v)

    def _own_look(self, box, it):
        """One entry of the list with a look of its own: size, bold, italic, colour, space above, indent, no number."""
        names = [(e["uid"], ("    " * int(e.get("level") or 0)) + ((e.get("text") or "")[:50] or T("(no title)")))
                 for e in self.entries if e.get("uid")]
        if not names:
            return
        uids = [u for u, _n in names]
        uid = self.__dict__.get("_own_uid")
        if uid not in uids:
            uid = uids[0]
        self._own_uid = uid
        self._head_small(box, T("One entry's own look"))
        r = self._row(box, "Entry")
        v = tk.StringVar(value=names[uids.index(uid)][1])
        cb = ttk.Combobox(r, textvariable=v, values=[n for _u, n in names], state="readonly", width=34,
                          style=self.app.S("TCombobox"))
        cb.pack(side="left", fill="x", expand=True)

        def chosen(_e=None):
            try:
                self._own_uid = uids[[n for _u, n in names].index(v.get())]
            except ValueError:
                return
            self.show_props()
        cb.bind("<<ComboboxSelected>>", chosen)
        self._keep_vars.append(v)
        over = it.setdefault("over", {})
        if not isinstance(over, dict):
            over = it["over"] = {}
        o = over.setdefault(uid, {})
        e = next(x for x in self.entries if x.get("uid") == uid)
        has_parts = any(x.get("level") == 0 for x in self.entries) and any(x.get("level", 0) > 0 for x in self.entries)
        bold_now = bool(it.get("bold")) or (has_parts and int(e.get("level") or 0) == 0 and it.get("part_bold", True))
        self._num(box, o, "Size (pt, 0 = the list's)", "size", 0, bd.MAX_SIZE, 0.5)
        r = self._row(box, "")
        for label, key, now in (("Bold", "bold", bold_now), ("Italic", "italic", bool(it.get("italic")))):
            bv = tk.BooleanVar(value=bool(o.get(key, now)))
            ttk.Checkbutton(r, text=label, variable=bv, style=self.app.S("Card.TCheckbutton"),
                            command=lambda bv=bv, k=key: self._set(o, k, bool(bv.get()))).pack(
                side="left", padx=(0, int(12 * self.s)))
            self._keep_vars.append(bv)
        self._color(box, "Colour (None = the list's)", o, "color", allow_none=True)
        self._num(box, o, "Space above it (pt)", "space", 0, 144, 1)
        self._num(box, o, "Extra indent (in)", "indent", -4, 4, 0.05)
        self._bools(box, o, [("No page number for this entry", "nonum")])
        r = self._row(box, "")
        ttk.Button(r, text="Back to the list's look", style=shell.button_style(self.app, "secondary", th.C["bg.surface"],
                                                                              small=True),
                   command=lambda: self._own_reset(o)).pack(side="left")

    def _own_reset(self, o):
        if not o:
            return
        self.snapshot()
        o.clear()
        self.show_props()
        self.render()

    def _head_small(self, box, text):
        tk.Label(box, text=text, background=th.C["bg.surface"], foreground=th.C["text.primary"],
                 font=shell.ui(12, True), anchor="w", justify="left", wraplength=int(320 * self.s)).grid(
            row=self._r, column=0, columnspan=2, sticky="w", pady=(int(16 * self.s), 0))
        self._r += 1

    def _geom(self, box, it):
        r = self._row(box, "Place and size (in, from the page's top left corner)")
        # (2.3.1: "Down" marked as a text to translate - it was left in English; the names in their own columns,
        # as wide as the longest - a fixed width of 7 letters cut "По горизонтали", "Horizontal", "Yükseklik")
        names = (("x", N_("Across")), ("y", N_("Down")), ("w", N_("Width")), ("h", N_("Height")))
        size = {"x": self.W, "y": self.H, "w": self.W, "h": self.H}
        for i, (key, label) in enumerate(names):
            row, col = i // 2, (i % 2) * 2
            tk.Label(r, text=T(label), background=th.C["bg.surface"], foreground=th.C["text.muted"],
                     font=shell.ui(10.5), anchor="w").grid(row=row, column=col, sticky="w", pady=1,
                                                           padx=(int(10 * self.s) if col else 0, int(4 * self.s)))
            v = tk.StringVar(value=f"{bd.num(it.get(key), -2, 3, 0) * size[key] / inch:.2f}")
            sp = ttk.Spinbox(r, textvariable=v, from_=-20, to=40, increment=0.05, width=7, style=self.app.S("TSpinbox"))
            sp.grid(row=row, column=col + 1, sticky="w", pady=1)

            def typed(*_a, key=key, v=v):
                if getattr(self, "_geom_updating", False):
                    return
                try:
                    x = float(v.get().replace(",", "."))
                except ValueError:
                    return
                self._set(it, key, round(x * inch / size[key], 5))
                self.draw_overlay()
            v.trace_add("write", typed)
            self.geom_vars[key] = (v, size[key])

    def _geom_fields(self):
        it = self.item()
        if it is None:
            return
        self._geom_updating = True
        try:
            for key, (v, size) in self.geom_vars.items():
                v.set(f"{bd.num(it.get(key), -2, 3, 0) * size / inch:.2f}")
        finally:
            self._geom_updating = False

    # ------------------------------------------------------------ pictures
    def replace_picture(self):
        it = self.item()
        if it is None:
            return
        from bf_pictures import PICTURE_FILES, read_picture
        path = filedialog.askopenfilename(title=T("Choose another picture"), filetypes=PICTURE_FILES, parent=self.win)
        if not path:
            return
        try:
            data, name = read_picture(path)
        except ValueError as e:
            messagebox.showerror("Choose another picture", f"That picture can't be used: {e}.", parent=self.win)
            return
        self.snapshot()
        it["data"], it["name"] = data, name or os.path.basename(path)
        self.show_props()
        self.render()

    def fill_page(self):
        it = self.item()
        if it is None:
            return
        self.snapshot()
        it.update(x=0.0, y=0.0, w=1.0, h=1.0, fit="fill")
        self.show_props()
        self.render()

    # ------------------------------------------------------------ (2.6.0) the Single pages tab
    def _sp_build(self, left, small):
        """The way through the book under the page: ‹ Page [n] of N ›, Show only, Update the pages, and the strip of
        the book's pages (a click goes to a page). Shown on the Single pages tab only (_draw_tabs)."""
        C, s = th.C, self.s
        nav = tk.Frame(left, background=C["bg.surface"])
        self.sp_nav = nav
        pager = tk.Frame(nav, background=C["bg.surface"])
        ttk.Button(pager, text="‹", width=3, style=small, command=lambda: self.sp_step(-1)).pack(side="left")
        self.sp_page_var = tk.StringVar(value="1")
        sp = ttk.Spinbox(pager, textvariable=self.sp_page_var, from_=1, to=9999, increment=1, width=5,
                         style=self.app.S("TSpinbox"), command=self._sp_typed)
        sp.pack(side="left", padx=(int(6 * s), int(4 * s)))
        sp.bind("<Return>", lambda e: self._sp_typed())
        self.sp_of = tk.Label(pager, background=C["bg.surface"], foreground=C["text.muted"], font=shell.ui(11))
        self.sp_of.pack(side="left")
        ttk.Button(pager, text="›", width=3, style=small, command=lambda: self.sp_step(1)).pack(
            side="left", padx=(int(4 * s), 0))
        names = [T(n) for _k, n in SHOW_ONLY_NAMES]
        self.sp_filter_var = tk.StringVar(value=names[[k for k, _n in SHOW_ONLY_NAMES].index(self.sp_filter)])
        try:                    # (2.6.0) as wide as its longest choice, in every language
            f = tkfont.nametofont("TkDefaultFont")
            chars = max(26, min(60, int(max(f.measure(n) for n in names) / max(1, f.measure("0"))) + 3))
        except tk.TclError:
            chars = 26
        cb = ttk.Combobox(nav, textvariable=self.sp_filter_var, values=names, state="readonly", width=chars,
                          style=self.app.S("TCombobox"))
        cb.bind("<<ComboboxSelected>>", lambda e: self._sp_filter_changed())
        self.sp_update_btn = ttk.Button(nav, text="Update the pages", style=small, command=self.sp_update)
        self.sp_two = tk.BooleanVar(value=False)
        two = ttk.Checkbutton(nav, text=T("Two facing pages"), variable=self.sp_two, style=self.app.S("Card.TCheckbutton"),
                              command=self._sp_relayout)
        # (the row wraps in a narrow window or a longer language)
        flow(nav, [pager, two, cb, self.sp_update_btn], gap=int(10 * s), row_gap=int(4 * s))
        self.sp_strip = tk.Canvas(left, height=int(80 * s), background=C["bg.app"], highlightthickness=1,
                                  highlightbackground=C["border.card"])
        self.sp_strip.bind("<Configure>", lambda e: self._sp_draw_strip(), add="+")
        self.sp_strip.bind("<Button-1>", self._sp_strip_click)

    def _sp_ex(self):
        """The last preview (App.exact) when it knows the pages' anchors, else None."""
        ex = self.app.__dict__.get("exact") or {}
        if ex.get("pdf") and isinstance(ex.get("anchors"), dict) and ex["anchors"] and os.path.isfile(ex["pdf"]):
            return ex
        return None

    def _sp_fresh(self):
        """Is the last preview the book as it is now (settings, the book's text, this window's margins)?"""
        ex = self._sp_ex()
        if ex is None:
            return False
        try:
            fresh = self.app._preview_key(self.app.collect()) == ex["key"] and \
                self.app.__dict__.get("book_rev", 0) == ex.get("rev")
        except Exception:
            fresh = False
        return fresh and self.margins == self.orig_margins

    def _sp_pages(self):
        ex = self._sp_ex()
        return int(ex.get("pages") or 0) if ex else 0

    def _sp_info(self, p):
        ex = self._sp_ex()
        return (ex.get("page_info") or {}).get(p) if ex and p else None

    def _sp_anchor(self, p):
        ex = self._sp_ex()
        return (ex.get("anchors") or {}).get(p) if ex and p else None

    def _sp_label(self, p):
        num = (self._sp_info(p) or {}).get("number")
        return str(num[0]) if num and num[0] else str(p)

    def _sp_title(self, uid):
        for ch in (self.app.book.active() if hasattr(self.app.book, "active") else []):
            if ch.uid == uid:
                return bf_core.plain(ch.title or ch.label or "")
        return ""

    def _sp_base_of(self, p, side=None):
        """(design, "odd" | "even" | "chapter") page p prints with now (this window's designs, the page's kind from
        the last preview), or (None, None) when it prints none: a page without the design (a picture on a page of its
        own, a blank page you added) or automatic pages. side: the design of that side instead of the page's."""
        info = self._sp_info(p)
        if info is None:
            return None, None
        even = (side == "even") if side else p % 2 == 0
        if info.get("chapter_page") and self.sides["chapter"].get("use"):
            return bd.chapter_side(self.sides["chapter"], even), "chapter"
        if self.sides["odd"].get("use"):
            return (self.sides["even"], "even") if even else (self.sides["odd"], "odd")
        return None, None

    def _sp_changes(self, p, side=None):
        """(the chapter-wide changes for page p, the page's own change or None), in this window's copy."""
        a = self._sp_anchor(p)
        if a is None:
            return [], None
        side = side or ("odd" if p % 2 else "even")
        cw = [] if (self._sp_info(p) or {}).get("chapter_page") else [
            c for c in self.changes if c.get("scope") == "chapter" and (c.get("anchor") or {}).get("uid") ==
            a.get("uid") and (c.get("anchor") or {}).get("side") == side]
        sig = bd.anchor_sig(a)
        own = next((c for c in self.changes if c.get("scope") != "chapter" and
                    bd.anchor_sig(c.get("anchor")) == sig and (c.get("anchor") or {}).get("side") == side), None)
        return cw, own

    def _sp_enter(self, p, commit=True):
        """Show page p (the page's design with its changes, ready to change)."""
        if commit:
            self._sp_commit()
        n = self._sp_pages()
        try:
            p = max(1, min(int(p), n or 1))
        except (TypeError, ValueError):
            p = 1
        self.sp_page = p
        base, look = self._sp_base_of(p)
        self.sp_base, self.sp_look = base, look or ("odd" if p % 2 else "even")
        cw, own = self._sp_changes(p)
        self.design = {"bg": "", "items": []} if base is None else \
            bd.clone(bd.with_changes(base, cw + ([own] if own else [])))         # (a copy: the design stays as it is)
        self.sp_nothing = bool(own and own.get("nothing"))
        self.sp_start = bd.clone(self.design)
        self.sel = None
        self._edit_key = None
        if "props" in self.__dict__:
            self.show_props()
        if self._sp_two_on() and self.__dict__.get("_cv_size"):
            class _E:
                width, height = self._cv_size
            self.pw_px = -1                   # (the page being changed: left or right of the two)
            self._canvas_resized(_E)

    def _sp_new_change(self, p, scope="page"):
        a = self._sp_anchor(p)
        side = "odd" if p % 2 else "even"
        if scope == "chapter":
            anchor = {"kind": "chapter_pages", "uid": a.get("uid"), "title": self._sp_title(a.get("uid")),
                      "side": side}
        else:
            anchor = dict(a, side=side)
            anchor.pop("designed", None)
        c = {"id": bd.new_id(), "scope": scope, "anchor": anchor, "items": {}, "added": [], "bg": None,
             "nothing": False, "lines": 0, "was": {"page": p, "label": self._sp_label(p)}}
        self.changes.append(c)
        return c

    def _sp_drop(self, c):
        if c is not None and c in self.changes:
            self.changes.remove(c)

    def _sp_commit(self):
        """The page shown as changed: kept as the scope says - this page's own change, the design of every page of
        its kind, or the change for its chapter's pages on this side."""
        if self.key != "pages" or self.tab != SINGLE or self.sp_base is None or self.sp_page is None:
            return
        if self.sp_nothing or self.design == self.sp_start:
            return
        p, base = self.sp_page, self.sp_base
        cw, own = self._sp_changes(p)
        scope = self.sp_scope if not (self.sp_scope == "chapter" and self.sp_look == "chapter") else "page"
        mine = bd.change_of(bd.with_changes(base, cw), self.design)       # (what this page changed itself)
        if scope == "side":
            new = bd.with_changes(base, [mine])
            if self.sp_look == "chapter":
                target = self.sides["chapter"]
                if p % 2 == 0:
                    new = bd.chapter_side(dict(new, mirror_even=target.get("mirror_even", True)), True)
            else:
                target = self.sides[self.sp_look]
            target["items"], target["bg"] = new["items"], new.get("bg") or ""
            self._sp_drop(own)
            self.sp_base, _look = self._sp_base_of(p)
        elif scope == "chapter":
            ch = cw[0] if cw else self._sp_new_change(p, "chapter")
            ch.update(bd.change_of(base, self.design))
            self._sp_drop(own)
            if bd.change_empty(ch):
                self._sp_drop(ch)
        else:
            if own is None:
                own = self._sp_new_change(p)
            own.update(mine)
            own["was"] = {"page": p, "label": self._sp_label(p)}
            if bd.change_empty(own):
                self._sp_drop(own)
        self.sp_start = bd.clone(self.design)

    def _sp_image(self):
        """The page as the last preview printed it, without its design, with the design (as changed) over it."""
        from PIL import Image
        ex, p = self._sp_ex(), self.sp_page
        if ex is None or not p:
            return Image.new("RGB", (self.pw_px, self.ph_px), "#FFFFFF")
        img = self._sp_page_image(p, self.design)
        if not self._sp_two_on():
            return img
        q = p - 1 if p % 2 else p + 1           # (the facing page: 2-3, 4-5...; page 1 faces nothing)
        other = None
        if 1 <= q <= self._sp_pages():
            base, _l = self._sp_base_of(q)
            cw, own = self._sp_changes(q)
            des = bd.with_changes(base, cw + ([own] if own else [])) if base is not None else {"bg": "", "items": []}
            other = self._sp_page_image(q, des)
        both = Image.new("RGB", (2 * img.width + self.SP_GAP, img.height), th.C["bg.app"])
        mine, theirs = (img.width + self.SP_GAP, 0) if p % 2 else (0, img.width + self.SP_GAP)
        both.paste(img, (mine, 0))
        if other is not None:
            both.paste(other.resize(img.size), (theirs, 0))
        return both

    def _sp_page_image(self, p, design):
        """Page p of the last preview without its design, with design drawn over it."""
        ex = self._sp_ex()
        key = (ex["pdf"], p)
        if key not in self._bare:
            self._bare = {k: v for k, v in self._bare.items() if k[0] == ex["pdf"]}
            self._bare[key] = bd.bare_page(ex["pdf"], p)
        kinds = (self._sp_info(p) or {}).get("kinds")
        self._sp_for = p
        try:
            ctx = self.ctx()
        finally:
            self._sp_for = None
        data = bd.page_over_pdf(design, self.W, self.H, ctx, self._bare[key], set(kinds) if kinds is not None else None)
        return bd.pdf_image(data, self.ph_px, self.H)

    def sp_go(self, p):
        """Show page p of the book (the Single pages tab, opened on it if needed)."""
        if self.tab != SINGLE:
            self.sp_page = int(p)
            self.set_tab(SINGLE)
            return
        self.snapshot()
        self._sp_enter(p)
        self.render()

    def _sp_typed(self):
        try:
            p = int(self.sp_page_var.get())
        except ValueError:
            return
        if p != self.sp_page:
            self.sp_go(p)

    def _sp_filtered(self):
        """The pages Show only leaves, in order."""
        n = self._sp_pages()
        f = self.sp_filter
        if f == "all" or not n:
            return list(range(1, n + 1))
        ex = self._sp_ex() or {}
        if f == "changed":
            return [p for p in range(1, n + 1) if any(self._sp_changes(p)) or p in (ex.get("flow") or {}).get(
                "changed", ())]
        if f == "check":
            out = set()
            for c in self.changes:
                st = (ex.get("changes") or {}).get(c["id"]) or {}
                if st.get("state") in ("side", "lost"):
                    out.add(st.get("page") or st.get("suggest") or (c.get("was") or {}).get("page"))
            return sorted(p for p in out if p)
        checks = self._sp_checks()
        if f == "flow":
            return sorted({p for c in checks if not c["info"] for p in c["pages"]})
        if f == "over":
            return sorted({p for c in checks if c["key"] in ("over_text", "over_pic") for p in c["pages"]})
        out = []                              # "nonum": pages with a design but no page number printed
        for p in range(1, n + 1):
            info = self._sp_info(p)
            if info is None:
                continue
            base, _l = self._sp_base_of(p)
            cw, own = self._sp_changes(p)
            des = bd.with_changes(base, cw + ([own] if own else [])) if base is not None else {"items": []}
            kinds = info.get("kinds")
            num = [it for it in des.get("items") or [] if it.get("kind") == "number" and
                   (kinds is None or bd.shows_here(it, set(kinds)))]
            if not info.get("number") or not num:
                out.append(p)
        return out

    def _sp_checks(self):
        ex = self._sp_ex() or {}
        if not ex.get("flow"):
            return []
        import bf_flow
        import bf_ui_flow
        return bf_flow.report(ex["flow"], dict(ex.get("snap") or self.app.collect()), bf_ui_flow.flow_prefs(self.app))

    def _sp_filter_changed(self):
        names = [T(n) for _k, n in SHOW_ONLY_NAMES]
        try:
            self.sp_filter = SHOW_ONLY_NAMES[names.index(self.sp_filter_var.get())][0]
        except ValueError:
            self.sp_filter = "all"
        pages = self._sp_filtered()
        if pages and self.sp_page not in pages:
            nxt = [p for p in pages if p > (self.sp_page or 0)]
            self.sp_go(nxt[0] if nxt else pages[0])
        else:
            self._sp_nav_update()
            if not pages:
                self.msg.configure(text=T("No pages to show: none of the book's pages is one of these."))

    def sp_step(self, d):
        """The page before / after in the pages Show only leaves."""
        pages = self._sp_filtered()
        cur = self.sp_page or 0
        nxt = [p for p in pages if (p > cur if d > 0 else p < cur)]
        if nxt:
            self.sp_go(nxt[0] if d > 0 else nxt[-1])

    def sp_update(self):
        """Update the pages: the book is typeset again (as Preview book); this tab shows the new pages after."""
        self._sp_commit()
        if self.changes != bd.changes_of(self.app.book) or self.changed():
            # (the preview typesets the book: what this window has done so far goes to it first)
            self._give_to_book()
        self.app.panel_preview()

    def _give_to_book(self):
        """(2.6.0) What this window has done so far, given to the book (as Done does), the window staying open."""
        margins = None
        if self.margins != self.orig_margins:
            margins = {k: round(self.margins[i] / inch, 3) for i, k in enumerate(
                ("margin_inner", "margin_outer", "margin_top", "margin_bottom"))}
        self.app.set_page_designs(bd.clone(self.sides["odd"]), bd.clone(self.sides["even"]), margins,
                                  bd.clone(self.sides["chapter"]), bd.clone(self.changes))
        self.orig = {k: bd.clone(v) for k, v in self.sides.items()}
        self.orig_changes = bd.clone(self.changes)
        self.orig_margins = self.margins

    def preview_done(self):
        """A preview was made: the Single pages tab shows its pages (the same page when it is still there)."""
        if not self.alive():
            return
        self._bare = {}
        if self.tab == SINGLE:
            self._sp_enter(self.sp_page or 1, commit=False)
            self.render()

    def _sp_nav_update(self):
        n = self._sp_pages()
        try:
            self.sp_page_var.set(str(self.sp_page or 1))
            self.sp_of.configure(text=T("of {0}").format(n) if n else "")
            self.sp_update_btn.configure(text=T("Update the pages") if self._sp_ex() else T("Preview book"))
        except (tk.TclError, AttributeError):
            pass
        self._sp_draw_strip()

    def _sp_draw_strip(self):
        cv = self.__dict__.get("sp_strip")
        if cv is None or self.tab != SINGLE:
            return
        import bf_flow
        import bf_ui_flow
        try:
            cv.delete("all")
            ex = self._sp_ex()
            if ex is None or not ex.get("flow"):
                return
            rec = ex["flow"]
            st = dict(ex.get("snap") or self.app.collect())
            lay, height = bf_ui_flow.strip_layout(rec["pages"], max(200, cv.winfo_width()), self.s, big=14.0,
                                                  min_h=int(44 * self.s))
            if int(float(cv.cget("height"))) != height:
                cv.configure(height=height)
            marks = {p for p in range(1, rec["pages"] + 1) if any(self._sp_changes(p))}
            bf_ui_flow.draw_strip(cv, rec, self._sp_checks(), bf_flow.numbers(rec, st), lay, marks, self.sp_page)
            self._sp_lay = lay
        except tk.TclError:
            pass

    def _sp_strip_click(self, e):
        import bf_ui_flow
        p = bf_ui_flow.strip_at(self.__dict__.get("_sp_lay") or [], e.x, e.y)
        if p is not None:
            self.sp_go(p)

    # -- the page tools
    def sp_hide_number(self):
        """Hide the number on this page."""
        if self.sp_base is None:
            return
        self.snapshot()
        self.design["items"] = [it for it in self.design["items"] if it.get("kind") != "number"]
        self.select(None)
        self.render()

    def sp_set_nothing(self, on):
        """Nothing on this page: no number, no headers, no decorations (on top of everything else)."""
        p = self.sp_page
        if self.sp_base is None or not p:
            return
        self._sp_commit()
        self.snapshot()
        _cw, own = self._sp_changes(p)
        if on:
            own = own or self._sp_new_change(p)
            own["nothing"] = True
        elif own is not None:
            own["nothing"] = False
            if bd.change_empty(own):
                self._sp_drop(own)
        self._sp_enter(p, commit=False)
        self.render()

    def sp_reset(self):
        """Reset this page: back to its design (its own change removed)."""
        p = self.sp_page
        _cw, own = self._sp_changes(p)
        if own is None and self.design == self.sp_start:
            return
        self.snapshot()
        self._sp_drop(own)
        self._sp_enter(p, commit=False)
        self.render()

    def sp_copy_facing(self):
        p = self.sp_page or 1
        self.sp_copy_to(p - 1 if p % 2 else p + 1)

    def sp_copy_ask(self):
        from tkinter import simpledialog
        q = simpledialog.askinteger(T("Copy this page's changes"), T("Copy this page's changes to page:"),
                                    parent=self.win, minvalue=1, maxvalue=max(1, self._sp_pages()))
        if q:
            self.sp_copy_to(q)

    def sp_copy_to(self, q):
        """This page's own changes on page q too (mirrored when q is on the other side)."""
        self._sp_commit()
        p = self.sp_page
        _cw, own = self._sp_changes(p)
        if own is None or q == p:
            self.msg.configure(text=T("This page has no changes of its own to copy."))
            return
        base_q, _look = self._sp_base_of(q)
        if base_q is None or self._sp_anchor(q) is None or q > self._sp_pages():
            self.msg.configure(text=T("Page {0} has nothing of the page designs, so the changes can't go there.")
                               .format(q))
            return
        self.snapshot()
        parts = bd.carry_change(own, self.sp_base, base_q, (p % 2) != (q % 2))
        _cw, have = self._sp_changes(q)
        c = have or self._sp_new_change(q)
        c.update(parts)
        c["nothing"] = bool(own.get("nothing"))
        c["was"] = {"page": q, "label": self._sp_label(q)}
        self.show_props()
        self._sp_draw_strip()
        self.msg.configure(text=T("This page's changes are on page {0} too.").format(q))

    # -- flow fixes
    def _sp_lines(self, p):
        """How many lines longer (+) or shorter (-) page p's text is made, its spread's fix included."""
        _cw, own = self._sp_changes(p)
        n = int((own or {}).get("lines") or 0) + int((own or {}).get("spread_lines") or 0)
        if p % 2 == 1 and p > 1:
            _cw, left = self._sp_changes(p - 1)
            n += int((left or {}).get("spread_lines") or 0)
        return max(-2, min(2, n))

    def sp_lines(self, d, spread=False):
        """This page (or this spread: both pages, so they stay level) one line longer (d = 1) or shorter (d = -1), at
        most two either way."""
        p = self.sp_page
        if self.sp_base is None or not p:
            return
        key, x = "lines", p
        if spread:                              # (kept on the spread's left page, for both: they stay level)
            key, x = "spread_lines", p if p % 2 == 0 else p - 1
            if x < 2 or x + 1 > self._sp_pages():
                return
        if self._sp_anchor(x) is None or self._sp_base_of(x)[0] is None:
            self.msg.configure(text=T("Page {0} has nothing of the page designs, so the changes can't go there.")
                               .format(x))
            return
        self._sp_commit()
        self.snapshot()
        _cw, own = self._sp_changes(x)
        own = own or self._sp_new_change(x)
        own[key] = max(-2, min(2, int(own.get(key) or 0) + d))
        own["was"] = {"page": x, "label": self._sp_label(x)}
        if bd.change_empty(own):
            self._sp_drop(own)
        self.show_props()
        self._sp_draw_strip()
        self.update_msg()

    def _sp_paragraphs(self, p):
        """[(chapter, block index, first words, starts a new page already?)] of the paragraphs that start on page p
        of the last preview (their first words are on the page)."""
        ex, a = self._sp_ex(), self._sp_anchor(p)
        if ex is None or a is None:
            return []
        chapter = next((ch for ch in (self.app.book.active() if hasattr(self.app.book, "active") else [])
                        if ch.uid == a.get("uid")), None)
        if chapter is None:
            return []
        try:
            import pypdfium2 as pdfium
            from bf_pdfin import PDFIUM_LOCK
            with PDFIUM_LOCK:
                doc = pdfium.PdfDocument(ex["pdf"])
                try:
                    page = doc[p - 1]
                    tp = page.get_textpage()
                    text = tp.get_text_range()
                    tp.close()
                    page.close()
                finally:
                    doc.close()
        except Exception:
            return []
        here = bd.norm_text(text)
        out = []
        for i, b in enumerate(chapter.blocks):
            if b.kind not in ("para", "quote", "item", "verse", "head", "anote"):
                continue
            words = bf_core.plain(b.text if b.kind != "verse" else " ".join(b.lines or []))
            key = bd.norm_text(words)[:30]
            if len(key) >= 8 and key in here:
                out.append((chapter, i, " ".join(words.split()[:9]), bool(getattr(b, "page_before", False))))
        return out

    def sp_page_before(self):
        """Start a new page before one of the paragraphs that start on this page (or not any more): a small list
        of them, by their first words."""
        p = self.sp_page
        paras = self._sp_paragraphs(p) if p else []
        if not paras:
            self.msg.configure(text=T("No paragraph starts on this page (in the last preview)."))
            return
        C, s = th.C, self.s
        w = tk.Toplevel(self.win)
        w.title(T("Start a new page before a paragraph"))
        w.transient(self.win)
        w.configure(background=C["bg.surface"])
        tk.Label(w, text=T("The paragraphs that start on page {0}. Choose one: the print PDF starts a new page before "
                           "it (the Book Editor shows it too). Choose it again to undo.").format(self._sp_label(p)),
                 background=C["bg.surface"], foreground=C["text.muted"], font=shell.ui(11), justify="left",
                 wraplength=int(460 * s), anchor="w").pack(fill="x", padx=int(14 * s), pady=(int(12 * s), int(6 * s)))
        lb = tk.Listbox(w, height=min(10, len(paras)), width=60, font=shell.ui(11), activestyle="none",
                        background=C["bg.app"], foreground=C["text.primary"], selectbackground=C["accent.primary"],
                        highlightthickness=0, borderwidth=0)
        for _ch, _i, words, on in paras:
            lb.insert("end", ("✓ " if on else "¶ ") + words + "…")
        lb.pack(fill="both", expand=True, padx=int(14 * s))
        lb.selection_set(0)

        def choose(_e=None):
            sel = lb.curselection()
            if not sel:
                return
            ch, i, _words, on = paras[sel[0]]
            w.destroy()
            if self.app.set_page_before(ch, i, not on):
                self.msg.configure(text=T("Done: update the pages to see where they break now.") if not on else
                                   T("That paragraph no longer starts a new page: update the pages to see it."))
        lb.bind("<Double-Button-1>", choose)
        foot = tk.Frame(w, background=C["bg.surface"])
        foot.pack(fill="x", padx=int(14 * s), pady=int(12 * s))
        ttk.Button(foot, text="Start a new page here", style=shell.button_style(self.app, "primary", C["bg.surface"]),
                   command=choose).pack(side="right")
        ttk.Button(foot, text="Cancel", style=shell.button_style(self.app, "secondary", C["bg.surface"]),
                   command=w.destroy).pack(side="right", padx=(0, int(8 * s)))
        self._pb_win = w

    # -- the changed pages
    def _sp_status(self, c):
        """(state, words) of a change from the last preview: "new" when it was made or changed since."""
        ex = self._sp_ex() or {}
        st = (ex.get("changes") or {}).get(c["id"])
        was = self._sp_was(c)
        if c.get("scope") == "chapter":
            title = (c.get("anchor") or {}).get("title") or self._sp_title((c.get("anchor") or {}).get("uid"))
            side = T("odd") if (c.get("anchor") or {}).get("side") == "odd" else T("even")
            head = T("The {0} pages of \u201c{1}\u201d").format(side, title)
            if st is None:
                return "new", head + ": " + T("new (preview the book to check it)")
            if st.get("state") == "lost":
                return "lost", head + ": " + T("its chapter isn't in the book now")
            return "chapter", head + ": " + T("on {0} page(s)").format(len(st.get("pages") or ()))
        if st is None:
            return "new", T("Page {0}").format(was) + ": " + T("new (preview the book to check it)")
        if st["state"] == "on":
            return "on", T("Page {0}").format(st["page"]) + ": " + T("✓ on its page") + self._sp_fix_words(c)
        if st["state"] == "moved":
            return "moved", T("Made on page {0}").format(was) + ": " + T("→ moved to page {0}").format(st["page"])
        if st["state"] == "side":
            return "side", T("Made on page {0}").format(was) + ": " + T(
                "⚠ its words now start page {0}, on the other side: not used").format(st["page"])
        return "lost", T("Made on page {0}").format(was) + ": " + (
            T("⚠ no page starts with its words now (they are on page {0}): not used").format(st["suggest"])
            if st.get("suggest") else T("⚠ its words aren't in the book now: not used"))

    @staticmethod
    def _sp_fix_words(c):
        out = ""
        n = int(c.get("lines") or 0)
        if n:
            out += " · " + (T("✎ {0} line(s) long").format(n) if n > 0 else T("✎ {0} line(s) short").format(-n))
        n = int(c.get("spread_lines") or 0)
        if n:
            out += " · " + (T("✎ its spread {0} line(s) long").format(n) if n > 0 else
                            T("✎ its spread {0} line(s) short").format(-n))
        return out

    @staticmethod
    def _sp_was(c):
        w = c.get("was") or {}
        return w.get("label") or w.get("page") or "?"

    def _sp_carry(self, c, q, mirror):
        """Apply mirrored / Apply as it is / Attach to page: change c on page q (its anchor, side and design)."""
        a = self._sp_anchor(q)
        if a is None:
            return
        made = (c.get("anchor") or {}).get("side", "odd")
        side = "odd" if q % 2 else "even"
        base_from, _l = self._sp_base_of(q, made)
        base_to, _l = self._sp_base_of(q)
        if base_to is None or base_from is None:
            self.msg.configure(text=T("Page {0} has nothing of the page designs, so the changes can't go there.")
                               .format(q))
            return
        self.snapshot()
        c.update(bd.carry_change(c, base_from, base_to, mirror and made != side))
        anchor = dict(a, side=side)
        anchor.pop("designed", None)
        c["anchor"] = anchor
        c["was"] = {"page": q, "label": self._sp_label(q)}
        ex = self._sp_ex() or {}
        (ex.get("changes") or {}).pop(c["id"], None)       # (new until the next preview)
        if q == self.sp_page:
            self._sp_enter(q, commit=False)
        self.render()
        self.show_props()

    def sp_remove(self, c):
        self.snapshot()
        self._sp_drop(c)
        self._sp_enter(self.sp_page or 1, commit=False)
        self.render()

    def _single_props(self, box):
        """The Single pages tab's panel with nothing chosen: the page, what a change applies to, the page tools and
        the list of changed pages."""
        C, s = th.C, self.s
        small = shell.button_style(self.app, "secondary", C["bg.surface"], small=True)
        p = self.sp_page
        ex = self._sp_ex()
        self._head(box, T("Single pages"))
        if ex is None:
            self._hint(box, T("Preview the book first: Single pages shows its real pages, so you can go through the "
                              "book and change any one of them."))
            r = self._row(box, "")
            ttk.Button(r, text="Preview book", style=small, command=self.sp_update).pack(side="left")
            return
        self._hint(box, T("The book's pages from the last preview. Click something on the page to change it on this "
                          "page, or add text, a picture, a line or a box with the buttons above. A changed page is "
                          "found again by its words when the book reflows."))
        if not self._sp_fresh():
            self._hint(box, T("These pages are from the last preview: settings or the text were changed since. "
                              "Update the pages to see them as they print now."))
        if self.sp_base is None:
            why = (T("The odd and even pages are automatic: tick \u201cUse these designs for the book's odd and even "
                     "pages\u201d below to change single pages (they start as your current look).")
                   if self._sp_info(p) is not None else
                   T("This page has nothing of the page designs (a picture on a page of its own, or a blank page you "
                     "added)."))
            self._hint(box, why)
        else:
            self._head_small(box, T("Page {0}").format(self._sp_label(p)))
            look = self.sp_look
            names = [("page", T("This page only")),
                     ("side", T("Every chapter title page") if look == "chapter" else
                      T("Every odd page") if look == "odd" else T("Every even page"))]
            if look != "chapter":
                names.append(("chapter", T("The odd pages of this chapter") if p % 2 else
                              T("The even pages of this chapter")))
            r = self._row(box, "This change applies to")
            v = tk.StringVar(value=dict(names).get(self.sp_scope, names[0][1]))
            cb = ttk.Combobox(r, textvariable=v, values=[n for _k, n in names], state="readonly", width=34,
                              style=self.app.S("TCombobox"))
            cb.pack(side="left")

            def picked(_e=None, v=v, names=names):
                self.sp_scope = next((k for k, n in names if n == v.get()), "page")
            cb.bind("<<ComboboxSelected>>", picked)
            self._keep_vars.append(v)
            self._hint(box, T("Every page of its kind changes the design itself (the Odd, Even or Chapter title page "
                              "tab). The pages of this chapter: this chapter's pages on this side."))
            r = self._row(box, "This page")
            nv = tk.BooleanVar(value=bool(self.sp_nothing))
            flow(r, [ttk.Button(r, text="Hide the number on this page", style=small, command=self.sp_hide_number),
                     ttk.Checkbutton(r, text=T("Nothing on this page"), variable=nv, style=self.app.S(
                         "Card.TCheckbutton"), command=lambda: self.sp_set_nothing(bool(nv.get()))),
                     ttk.Button(r, text="Reset this page", style=small, command=self.sp_reset)],
                 gap=int(6 * s), row_gap=int(4 * s))
            self._keep_vars.append(nv)
            r = self._row(box, "Copy this page's changes to")
            flow(r, [ttk.Button(r, text="The facing page (mirrored)", style=small, command=self.sp_copy_facing),
                     ttk.Button(r, text="A page...", style=small, command=self.sp_copy_ask)],
                 gap=int(6 * s), row_gap=int(4 * s))
            # flow fixes: the page (or spread) a line longer or shorter, a new page before a paragraph
            self._head_small(box, T("Flow fixes"))
            n = self._sp_lines(p)
            self._hint(box, T("This page's text: {0} line(s) longer than the others.").format(n) if n > 0 else
                       T("This page's text: {0} line(s) shorter than the others.").format(-n) if n < 0 else
                       T("This page's text is as long as the others."))
            r = self._row(box, "This page")
            flow(r, [ttk.Button(r, text="One line long", style=small, command=lambda: self.sp_lines(1)),
                     ttk.Button(r, text="One line short", style=small, command=lambda: self.sp_lines(-1))],
                 gap=int(6 * s), row_gap=int(4 * s))
            q = p - 1 if p % 2 else p + 1
            if 1 <= q <= self._sp_pages():
                r = self._row(box, T("This spread (pages {0} and {1})").format(min(p, q), max(p, q)))
                flow(r, [ttk.Button(r, text="One line long", style=small, command=lambda: self.sp_lines(1, True)),
                         ttk.Button(r, text="One line short", style=small, command=lambda: self.sp_lines(-1, True))],
                     gap=int(6 * s), row_gap=int(4 * s))
            r = self._row(box, "")
            nb = ttk.Button(r, text="Start a new page before a paragraph...", style=small,
                            command=self.sp_page_before)
            nb.pack(side="left", fill="x", expand=True)
            self.app.wrap_button(nb)          # (2.6.0: on two lines when a language needs more than the panel)
            self._hint(box, T("A flow fix moves where the next pages break, by a line at most: the typesetter's way "
                              "to take a short last page away or to level two facing pages. The next preview "
                              "finds every changed page again by its words."))
        self._head_small(box, T("Changed pages"))
        if not self.changes:
            self._hint(box, T("No page has changes of its own yet."))
        for c in sorted(self.changes, key=lambda c: int((c.get("was") or {}).get("page") or 0)):
            state, words = self._sp_status(c)
            self._hint(box, words)
            r = self._row(box, "")
            st = ((ex.get("changes") or {}).get(c["id"]) or {})
            btns = []
            go = st.get("page") or (c.get("was") or {}).get("page")
            if state in ("on", "moved", "new") and go:
                btns.append(ttk.Button(r, text="Go", style=small, command=lambda g=go: self.sp_go(g)))
            if state == "side":
                btns += [ttk.Button(r, text="Apply mirrored", style=small,
                                    command=lambda c=c, q=st["page"]: self._sp_carry(c, q, True)),
                         ttk.Button(r, text="Apply as it is", style=small,
                                    command=lambda c=c, q=st["page"]: self._sp_carry(c, q, False))]
            if state == "lost" and st.get("suggest"):
                btns.append(ttk.Button(r, text=T("Attach to page {0}").format(st["suggest"]), style=small,
                                       command=lambda c=c, q=st["suggest"]: self._sp_carry(c, q, True)))
            btns.append(ttk.Button(r, text="Remove", style=small, command=lambda c=c: self.sp_remove(c)))
            flow(r, btns, gap=int(6 * s), row_gap=int(4 * s))

    # ------------------------------------------------------------ (2.6.0) design files
    def save_design_file(self, path=None):
        """Save design...: the chapter title page, odd and even page designs (their pictures inside) and the
        margins, as a .bfdesign file to use the same look in another book."""
        if self.tab == SINGLE:
            self._sp_commit()
        if path is None:
            path = filedialog.asksaveasfilename(title=T("Save design"), parent=self.win, defaultextension=".bfdesign",
                                                filetypes=[(T("BookForge design"), "*.bfdesign")])
        if not path:
            return False
        margins = {k: round(self.margins[i] / inch, 3) for i, k in enumerate(
            ("margin_inner", "margin_outer", "margin_top", "margin_bottom"))}
        designs = {"page_odd": self.sides["odd"], "page_even": self.sides["even"], "chapter": self.sides["chapter"]}
        try:
            with open(path, "wb") as f:
                f.write(bd.design_file(designs, margins, bf_core.APP_VERSION))
        except OSError as e:
            messagebox.showerror("Save design", f"The design couldn't be saved: {e}.", parent=self.win)
            return False
        self.msg.configure(text=T("Saved: {0}. Use a saved design... in another book's page designer puts it "
                                  "there.").format(os.path.basename(path)))
        return True

    def use_design_file(self, path=None, margins=None):
        """Use a saved design...: a .bfdesign file's designs replace this window's (Undo brings them back); its
        margins too, when you say so. The book's single-page changes stay (they are this book's own)."""
        if path is None:
            path = filedialog.askopenfilename(title=T("Use a saved design"), parent=self.win,
                                              filetypes=[(T("BookForge design"), "*.bfdesign"), (T("All files"), "*.*")])
        if not path:
            return False
        try:
            with open(path, "rb") as f:
                designs, saved = bd.read_design_file(f.read())
        except (OSError, ValueError) as e:
            messagebox.showerror("Use a saved design", f"That file can't be used: {e}.", parent=self.win)
            return False
        if self.tab == SINGLE:
            self._sp_commit()
        self.snapshot()
        names = {"page_odd": "odd", "page_even": "even", "chapter": "chapter"}
        for key, des in designs.items():
            new = bd.clone(des)
            tab = names[key]
            if tab == "even":
                new.pop("use", None)
            else:
                new["use"] = bool(new.get("use", True))
            self.sides[tab] = new
        if saved and (margins if margins is not None else messagebox.askyesno(
                "Use a saved design", "Use the margins saved with the design too? (No: the designs keep this "
                "book's margins.)", parent=self.win)):
            m = list(self.margins)
            for i, k in enumerate(("margin_inner", "margin_outer", "margin_top", "margin_bottom")):
                if k in saved:
                    m[i] = max(0.2, min(6.0, saved[k])) * inch
            self.margins = tuple(m)
        if self.tab == SINGLE:
            self._sp_enter(self.sp_page or 1, commit=False)
        else:
            self.design = self.sides[self.tab]
        self._draw_tabs()
        self.select(None)
        self.render()
        self.msg.configure(text=T("The saved design is in use here: press Done to give it to the book (Undo takes it "
                                  "back)."))
        return True

    # ------------------------------------------------------------ closing
    def done(self):
        if self.key == "pages":               # (2.6.0) both designs, and the margins when they were changed
            if self.tab == SINGLE:
                self._sp_commit()
            margins = None
            if self.margins != self.orig_margins:
                margins = {k: round(self.margins[i] / inch, 3) for i, k in enumerate(
                    ("margin_inner", "margin_outer", "margin_top", "margin_bottom"))}
            # a design left as it started, not chosen and not in the book before, isn't kept (nothing was designed)
            def untouched(*tabs):
                return not any(self.orig[k]["items"] or self.orig[k].get("bg") for k in tabs) and \
                    not self.sides[tabs[0]].get("use") and all(
                        {a: b for a, b in self.sides[k].items() if a != "use"} ==
                        {a: b for a, b in self.start[k].items() if a != "use"} for k in tabs)
            pages = None if untouched("odd", "even") else (bd.clone(self.sides["odd"]), bd.clone(self.sides["even"]))
            chapter = None if untouched("chapter") else bd.clone(self.sides["chapter"])
            changes = bd.clone(self.changes) if self.changes != self.orig_changes else None
            self.app.set_page_designs(pages[0] if pages else None, pages[1] if pages else None, margins, chapter,
                                      changes)
            self.close()
            return
        self.app.set_design(self.key, bd.clone(self.design))
        self.close()

    def cancel(self):
        if self.changed() and self.undo_stack and not messagebox.askyesno(
                "Close", "Throw away the changes made in this window?", parent=self.win):
            return
        self.close()

    def close(self):
        if self.app.__dict__.get("design_win") is self:
            self.app.design_win = None
        try:
            self.win.destroy()
        except tk.TclError:
            pass


def _near_segment(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    if dx == dy == 0:
        return ((px - ax) ** 2 + (py - ay) ** 2) ** 0.5
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return ((px - ax - t * dx) ** 2 + (py - ay - t * dy) ** 2) ** 0.5


def _fmt(x):
    return f"{x:.2f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x)

