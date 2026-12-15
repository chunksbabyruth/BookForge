"""The Book flow window (BookForge 2.6.0, GitHub issue #11): plan how the book flows and find the pages worth fixing.

What the last preview found (bf_flow): the book in numbers (pages, the printing sheets, signatures, the blank pages
that finish the last sheet, the spine) and what changed since the preview before; a strip of every page in spreads,
with the signature boundaries, chapter starts, blank pages, full-page pictures, the imposition's padding and the
pages with a flow check; the checks, each with its pages and a suggested fix, and Go to page (the Preview window).
The strip (strip_layout, draw_strip) is the page designer's Single pages tab's too.
Which checks are on and their thresholds are window preferences (ui.json "flow"), never the book's settings.

    App.book_flow()   opens it (one at a time)
"""
import tkinter as tk
from tkinter import ttk

import bf_flow
import bf_theme as th
import bf_ui_shell as shell
from bf_ui_forge import buttons_row, place, wrapping      # (2.6.0) windows that fit every language and screen
from bf_i18n import N_, T

TITLE = (N_("Book flow"),
         N_("How the book's pages flow, from the last preview: the pages in spreads with the signatures, chapter "
            "starts and blank pages, and the checks that point at pages worth a look. Nothing here changes the book."))
KEY_TEXT = N_("▮ chapter starts   ░ blank page   ▒ padding the printing sheets add   ▲ a flow check   "
              "│ a signature ends")


def flow_prefs(app):
    """The window's flow-check preferences (ui.json), each key with its standard."""
    p = app._ui_prefs().get("flow") or {}
    std = bf_flow.standard_prefs()
    return {"on": dict(std["on"], **{k: bool(v) for k, v in (p.get("on") or {}).items() if k in std["on"]}),
            "th": dict(std["th"], **{k: v for k, v in (p.get("th") or {}).items() if k in std["th"]})}


def strip_layout(n, width, scale, big=18.0, min_h=None):
    """([(page, x0, y0, x1, y1)], the height it needs) for a strip of n pages in spreads (page 1 alone, then 2-3,
    4-5...), in rows as wide as width."""
    spreads = 1 + n // 2
    bw = max(6.0, min(big * scale, (width - 16) / max(1, spreads) / 2.3))     # (bigger for shorter books)
    bh, gap, row_h = bw * 1.45, bw * 0.3, bw * 1.45 + 22
    per_row = max(4, int((width - 16) // (2 * bw + gap)))
    out = []
    for p in range(1, n + 1):
        sp = p // 2                             # (spread 0: page 1; spread k: pages 2k and 2k + 1)
        row, col = divmod(sp, per_row)
        x = 8 + col * (2 * bw + gap) + (bw if p % 2 == 1 else 0)
        y = 12 + row * row_h
        out.append((p, x, y, x + bw - 1, y + bh))
    return out, max(int(96 * scale) if min_h is None else min_h, int(12 + (spreads // per_row + 1) * row_h + 4))


def draw_strip(cv, rec, checks, nums, lay, marks=(), current=None):
    """The strip of pages on canvas cv: chapter starts (a bar and their number), blank pages, full-page pictures,
    the pages with a flow check (▲), signature ends, the padding the printing sheets add; (Single pages) marks: the
    pages with changes of their own (✎), current: the page shown (outlined)."""
    C = th.C
    flagged = {p for c in checks if not c["info"] for p in c["pages"]}
    chapters = {p: i + 1 for i, p in enumerate(rec["chapters"])}
    blanks = set(rec["planned"]) | set(rec["userblank"])
    bounds, at = set(), 0
    unit = nums.get("unit") or 0
    for sheets in nums.get("plan") or []:
        at += sheets * unit
        bounds.add(at)
    marks = set(marks or ())
    ink, paper = C["text.primary"], C["bg.page"] if "bg.page" in C else "#FFFFFF"
    for p, x0, y0, x1, y1 in lay:
        fill = "#D9D9D9" if p in blanks else ("#6F8FAF" if p in rec["fullpage"] else paper)
        cv.create_rectangle(x0, y0, x1, y1, fill=fill, outline=ink if p in chapters else "#9AA3AD")
        if p in chapters:
            cv.create_rectangle(x0, y0, x1, y0 + 3, fill=ink, outline="")
            cv.create_text((x0 + x1) / 2, y1 + 8, text=str(chapters[p]), fill=ink, font=shell.ui(8))
        if p in flagged:
            cv.create_text((x0 + x1) / 2, y0 - 6, text="▲", fill=C["text.warm"], font=shell.ui(8))
        if p in marks:
            cv.create_text((x0 + x1) / 2, (y0 + y1) / 2, text="✎", fill=C["accent.primary"], font=shell.ui(8))
        if p in bounds:
            cv.create_line(x1 + 2, y0 - 4, x1 + 2, y1 + 4, fill=C["accent.primary"], width=2)
        if p == current:
            cv.create_rectangle(x0 - 2, y0 - 2, x1 + 2, y1 + 2, outline=C["accent.primary"], width=2)
    pads = nums.get("blanks") or 0
    if pads and lay:
        p, x0, y0, x1, y1 = lay[-1]
        w_ = x1 - x0
        for i in range(pads):
            x = x1 + 6 + i * (w_ + 2)
            cv.create_rectangle(x, y0, x + w_, y1, fill="#EFEFEF", outline="#9AA3AD", stipple="gray50")


def strip_at(lay, x, y):
    """The page of a strip under a point, or None."""
    return next((p for p, x0, y0, x1, y1 in lay if x0 - 1 <= x <= x1 + 1 and y0 - 1 <= y <= y1 + 1), None)


class BookFlowWindow:
    def __init__(self, app):
        self.app = app
        self.s = shell.scaling(app)
        self.win = tk.Toplevel(app)
        self.win.title(T(TITLE[0]))
        self.win.transient(app)
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        self.photo = None
        self.build()
        place(app, self.win, 980, 700)            # (2.6.0) never bigger than the screen
        self.refresh()

    def alive(self):
        try:
            return bool(self.win.winfo_exists())
        except tk.TclError:
            return False

    # ------------------------------------------------------------ what the last preview found
    def data(self):
        """(record, settings of that preview, checks, numbers) or None when there is no preview."""
        ex = self.app.__dict__.get("exact") or {}
        rec = ex.get("flow")
        if not rec:
            return None
        s = dict(ex.get("snap") or self.app.collect())
        return rec, s, bf_flow.report(rec, s, flow_prefs(self.app)), bf_flow.numbers(rec, s)

    def build(self):
        C, s, app = th.C, self.s, self.app
        for w in list(self.win.winfo_children()):
            w.destroy()
        self.win.configure(background=C["bg.surface"])
        app._dialog_head(self.win, TITLE[0], TITLE[1])
        top = tk.Frame(self.win, background=C["bg.surface"])
        top.pack(fill="x", padx=int(16 * s))
        self.numbers = tk.Label(top, background=C["bg.surface"], foreground=C["text.primary"], font=shell.ui(12, True),
                                anchor="w", justify="left")
        self.numbers.pack(fill="x")
        wrapping(app, self.numbers, 600)          # (2.6.0) the lines wrap at the room they really have
        self.since = tk.Label(top, background=C["bg.surface"], foreground=C["text.muted"], font=shell.ui(11),
                              anchor="w", justify="left")
        self.since.pack(fill="x", pady=(int(2 * s), int(8 * s)))
        wrapping(app, self.since, 600)
        self.strip = tk.Canvas(self.win, height=int(96 * s), background=C["bg.app"], highlightthickness=1,
                               highlightbackground=C["border.card"])
        self.strip.pack(fill="x", padx=int(16 * s))
        self.strip.bind("<Configure>", lambda e: self.draw_strip(), add="+")
        self.strip.bind("<Button-1>", self._strip_click)
        self.strip.bind("<Motion>", self._strip_hover)
        key = tk.Label(self.win, text=T(KEY_TEXT), background=C["bg.surface"], foreground=C["text.muted"],
                       font=shell.ui(10), anchor="w", justify="left")
        key.pack(fill="x", padx=int(16 * s), pady=(int(4 * s), 0))
        wrapping(app, key, 600)
        self.hover = tk.Label(self.win, background=C["bg.surface"], foreground=C["text.warm"], font=shell.ui(10.5),
                              anchor="w", justify="left")
        self.hover.pack(fill="x", padx=int(16 * s))
        wrapping(app, self.hover, 600)
        buttons_row(app, self.win, C["bg.surface"], [("Checks and their numbers...", "secondary", self.edit_prefs),
                                                     ("Preview book", "secondary", self.app.preview_book),
                                                     ("Close", "primary", self.close)])
        self.list = shell.ScrollColumn(self.win, bg=C["bg.surface"])
        self.list.pack(fill="both", expand=True, padx=int(16 * s), pady=(int(10 * s), 0))

    def refresh(self):
        if not self.alive():
            return
        got = self.data()
        inner = self.list.inner
        for w in list(inner.winfo_children()):
            w.destroy()
        C, s = th.C, self.s
        if got is None:
            self.numbers.configure(text=T("Preview the book first: Book flow shows what the last preview found."))
            self.since.configure(text="")
            self.draw_strip()
            self.list._fit()
            return
        rec, st, checks, nums = got
        self.numbers.configure(text=" · ".join(T(x) for x in bf_flow.numbers_parts(nums)))
        prev = self.app.__dict__.get("flow_prev") or {}
        since = T(bf_flow.changes_text(prev.get("rec"), rec, prev.get("snap"), st, self._names()) or "")
        self.since.configure(text=(T("Since the last preview: {0}.").format(since) if since else
                                   T("Preview again after changing a setting: this line says what it did to the "
                                     "pages.")))
        import bf_design
        designed = self.app.book is not None and bf_design.page_designs(self.app.book) is not None
        if not checks:
            none = tk.Label(inner, text=T("No flow checks: nothing on the pages needs a look."),
                            background=C["bg.surface"], foreground=C["text.muted"], font=shell.ui(11), anchor="w",
                            justify="left")
            none.pack(fill="x")
            wrapping(self.app, none)
        for c in checks:
            row = tk.Frame(inner, background=C["bg.surface"])
            row.pack(fill="x", pady=(0, int(8 * s)))
            row.columnconfigure(1, weight=1)
            tk.Label(row, text="\u24d8" if c["info"] else "\u25b2", width=2, background=C["bg.surface"],
                     foreground=C["text.muted"] if c["info"] else C["text.warm"], font=shell.ui(12, True)).grid(
                row=0, column=0, rowspan=2, sticky="n")
            name = tk.Label(row, text=T(bf_flow.CHECKS[c["key"]][0]), background=C["bg.surface"],
                            foreground=C["text.primary"], font=shell.ui(11, True), anchor="w", justify="left")
            name.grid(row=0, column=1, sticky="we")
            wrapping(self.app, name)
            what = tk.Label(row, text=T(c["text"]) + ((" " + T(c["fix"])) if c["fix"] else ""),
                            background=C["bg.surface"], foreground=C["text.muted"], font=shell.ui(10.5), anchor="w",
                            justify="left")
            what.grid(row=1, column=1, sticky="we")
            wrapping(self.app, what)
            if c["pages"]:
                ttk.Button(row, text=T("Go to page {0}").format(c["pages"][0]), style=shell.button_style(
                    self.app, "secondary", C["bg.surface"], small=True),
                    command=lambda p=c["pages"][0]: self.app.go_to_preview_page(p)).grid(
                    row=0, column=2, rowspan=2, sticky="e", padx=(int(8 * s), 0))
                if designed and not c["info"]:   # (2.6.0) fixed on the page: the page designer's Single pages
                    ttk.Button(row, text=T("Fix it in Single pages..."), style=shell.button_style(
                        self.app, "secondary", C["bg.surface"], small=True),
                        command=lambda p=c["pages"][0]: self.app.design_page("pages", "single", page=p)).grid(
                        row=0, column=3, rowspan=2, sticky="e", padx=(int(6 * s), 0))
        self.list._fit()
        self.draw_strip()

    def _names(self):
        """The settings' names in the window's words (for "since the last preview")."""
        out = {}
        for key, label in (("body_size", N_("Body size")), ("line_spacing", N_("Line spacing")),
                           ("margin_top", N_("Top margin")), ("margin_bottom", N_("Bottom margin")),
                           ("margin_inner", N_("Inside margin")), ("margin_outer", N_("Outside margin")),
                           ("page_size", N_("Book page size")), ("font_family", N_("Body text font")),
                           ("chapter_start", N_("Each chapter starts on")), ("imp_layout", N_("Layout"))):
            out[key] = T(label)
        return out

    # ------------------------------------------------------------ the strip of pages
    def layout(self):
        """[(page, x0, y0, x1, y1)] of the strip's page blocks (see strip_layout)."""
        got = self.data()
        if got is None:
            return []
        out, height = strip_layout(got[0]["pages"], max(200, self.strip.winfo_width()), self.s)
        self.strip.configure(height=height)
        return out

    def draw_strip(self):
        if not self.alive():
            return
        self.strip.delete("all")
        got = self.data()
        if got is not None:
            draw_strip(self.strip, got[0], got[2], got[3], self.layout())

    def _at(self, e):
        return strip_at(self.layout(), e.x, e.y)

    def _strip_hover(self, e):
        p = self._at(e)
        got = self.data()
        if p is None or got is None:
            self.hover.configure(text="")
            return
        found = [T(bf_flow.CHECKS[c["key"]][0]) for c in got[2] if p in c["pages"]]
        self.hover.configure(text=T("Page {0}").format(p) + (" · " + ", ".join(found) if found else ""))

    def _strip_click(self, e):
        p = self._at(e)
        if p is not None:
            self.app.go_to_preview_page(p)

    # ------------------------------------------------------------ the checks' preferences
    def edit_prefs(self):
        C, s, app = th.C, self.s, self.app
        d = tk.Toplevel(self.win)
        d.title(T("Checks and their numbers"))
        d.transient(self.win)
        d.configure(background=C["bg.surface"])
        prefs = flow_prefs(app)
        vars_ = {}
        for r, (k, (name, std, what)) in enumerate(bf_flow.CHECKS.items()):
            v = tk.BooleanVar(value=prefs["on"].get(k, True))
            ttk.Checkbutton(d, text=T(name), variable=v, style=app.S("Card.TCheckbutton")).grid(
                row=r, column=0, sticky="w", padx=int(12 * s), pady=1)
            tv = None
            if std is not None:
                tv = tk.StringVar(value=str(prefs["th"].get(k, std)))
                ttk.Spinbox(d, textvariable=tv, from_=1, to=100, width=5, style=app.S("TSpinbox")).grid(
                    row=r, column=1, sticky="w")
                tk.Label(d, text=T(what), background=C["bg.surface"], foreground=C["text.muted"],
                         font=shell.ui(10), anchor="w", justify="left", wraplength=int(300 * s)).grid(
                    row=r, column=2, sticky="w", padx=(int(6 * s), int(12 * s)))
            vars_[k] = (v, tv)

        def save():
            out = {"on": {}, "th": {}}
            for k, (v, tv) in vars_.items():
                out["on"][k] = bool(v.get())
                if tv is not None:
                    try:
                        out["th"][k] = max(1, min(100, int(float(tv.get().replace(",", ".")))))
                    except ValueError:
                        pass
            app._ui_prefs()["flow"] = out
            app._save_ui_prefs()
            d.destroy()
            self.refresh()
        ttk.Button(d, text="Done", style=shell.button_style(app, "primary", C["bg.surface"]), command=save).grid(
            row=len(bf_flow.CHECKS), column=0, columnspan=3, sticky="e", padx=int(12 * s), pady=int(12 * s))
        try:                       # (2.6.0) placed where all of it is on the screen (it could open below its edge)
            d.update_idletasks()
            sw, sh = app.winfo_screenwidth(), app.winfo_screenheight()
            w, h = d.winfo_reqwidth(), d.winfo_reqheight()
            x = max(0, min(self.win.winfo_rootx() + int(40 * s), sw - w - 8))
            y = max(0, min(self.win.winfo_rooty() + int(40 * s), sh - h - 70))
            d.geometry(f"+{x}+{y}")
        except tk.TclError:
            pass

    def close(self):
        if self.app.__dict__.get("flow_win") is self:
            self.app.flow_win = None
        try:
            self.win.destroy()
        except tk.TclError:
            pass
