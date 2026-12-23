"""The live page in the window (BookForge 3.0, Experimental layout): the real pages of the chapter you are in, made by the
real page maker (bf_live). Click a part to change it (Page Design), click a paragraph and type in it, or drag a picture
to where you want it (Book Editor).

LivePage    the pages: "fit" (whole pages, one or two) or "flow" (one under the other, as wide as there is room)
OnPage      typing on the page: the Book Editor's own text box, shown right over the paragraph the cursor is in - so every
            key, shortcut, Undo and toolbar button is the editor's, and nothing has to be copied from one box to another"""
import sys
import time
import tkinter as tk
from tkinter import ttk

import bf_live
import bf_theme as th
import bf_ui_shell as shell
from bf_i18n import N_, T

WHAT = {"title": N_("Chapter title"), "text": N_("Text"), "pic": N_("Picture"), "number": N_("Page number"),
        "header": N_("Top of the page"), "margin": N_("Margins"), "front": N_("Title page"), "head": N_("Heading in the text"),
        "scene": N_("Section break")}


def _tint(im, color):
    """The page on the interface's paper colour instead of white (only on the screen)."""
    from PIL import Image, ImageChops
    return ImageChops.multiply(im, Image.new("RGB", im.size, color))


class LivePage(tk.Frame):
    """source(): the job to show (bf_live.job) or None; asked for in the window's thread each time something changed.
    on_pick(what, place): a part was clicked; on_menu(event, what, place); on_open(what, place): a double-click;
    on_drop(source, spot): a picture was let go (source: ("page", block) or what drag_over was given)."""

    def __init__(self, app, master, source, view="fit", two=True, on_pick=None, on_menu=None, on_open=None, on_drop=None):
        C = th.C
        super().__init__(master, background=C["bg.surface_alt"])
        s = self.s = shell.scaling(app)
        self.app, self.source, self.view, self.two = app, source, view, two
        self.on_pick, self.on_menu, self.on_open, self.on_drop = on_pick, on_menu, on_open, on_drop
        self.pages, self.at, self.scale, self.rects = None, 1, 1.0, {}
        self.cache, self.job, self.asked_at, self.alive = {}, None, 0.0, True
        self.hover = self.picked = None
        self.press = None
        self.after_new = []                      # f(): called when new pages are shown
        self.notes = []                          # [(page or None, block or None, text, kind)] (8B: pinned to the page)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.cv = tk.Canvas(self, background=C["bg.surface_alt"], highlightthickness=0, bd=0, takefocus=1)
        self.cv.grid(row=0, column=0, sticky="nsew")
        self.vsb = ttk.Scrollbar(self, orient="vertical", command=self._yview, style="Bf.Vertical.TScrollbar")
        bar = self.bar = tk.Frame(self, background=C["bg.surface_alt"])
        bar.grid(row=1, column=0, columnspan=2, sticky="we", padx=int(8 * s), pady=int(5 * s))
        small = shell.button_style(app, "secondary", C["bg.surface_alt"], small=True)
        self.prev = ttk.Button(bar, style=small, image=shell.icon("back", int(13 * s), C["text.primary"]),
                               command=lambda: self.step(-1))
        self.next = ttk.Button(bar, style=small, image=shell.icon("arrow", int(13 * s), C["text.primary"]),
                               command=lambda: self.step(1))
        self.where = tk.Label(bar, background=C["bg.surface_alt"], foreground=C["text.muted"], font=(th.UI, 9))
        self.say = tk.Label(bar, background=C["bg.surface_alt"], foreground=C["text.muted"], font=(th.UI, 9), anchor="e")
        self.prev.pack(side="left")
        self.where.pack(side="left", padx=int(8 * s))
        self.next.pack(side="left")
        self.say.pack(side="right", fill="x", expand=True, padx=(int(10 * s), 0))
        self.live = bf_live.Live()
        cv = self.cv
        cv.bind("<Configure>", lambda e: self._resized())
        cv.bind("<Motion>", self._motion)
        cv.bind("<Leave>", lambda e: self._show_hover(None))
        cv.bind("<Button-1>", self._down)
        cv.bind("<B1-Motion>", self._drag)
        cv.bind("<ButtonRelease-1>", self._up)
        cv.bind("<Double-Button-1>", self._double)
        cv.bind("<Prior>", lambda e: self.step(-1))
        cv.bind("<Next>", lambda e: self.step(1))
        cv.bind("<Return>", self._start_here)
        for ev in ("<Button-3>",) + (("<Button-2>", "<Control-Button-1>") if sys.platform == "darwin" else ()):
            cv.bind(ev, self._menu)
        self.bind("<Destroy>", lambda e: self._gone(e))
        self._poll()

    # ---- making the pages
    def _gone(self, e):
        if e.widget is self:
            self.alive = False
            self.live.close()
            if self.pages is not None:
                self.pages.close()

    def request(self, delay=300):
        """Something changed: make the pages again in a moment (only while they can be seen)."""
        if self.job is not None:
            self.after_cancel(self.job)
        self.job = self.after(delay, self._ask)

    def _ask(self):
        self.job = None
        try:
            if not self.winfo_ismapped() or self.app.busy:           # (a preview or the files are being made: afterwards)
                self.job = self.after(700, self._ask)
                return
            j = self.source()
        except Exception as e:                                       # noqa: BLE001  (a setting half typed: the reason is said)
            self._say(str(e), True)
            return
        if j is None or isinstance(j, str):
            self._empty(j)
            return
        self.asked_at = time.time()
        self._say(T("Making the page..."))
        self.live.ask(j)

    def _poll(self):
        if not self.alive:
            return
        got = self.live.poll()
        try:
            if isinstance(got, Exception):
                self._say(str(got), True)
            elif got is not None:
                self._take(got)
            self.after(60 if self.live.busy else 160, self._poll)
        except tk.TclError:
            pass

    def _say(self, text, bad=False):
        try:
            self.say.configure(text=text, foreground=th.C["text.warm"] if bad else th.C["text.muted"])
        except tk.TclError:
            pass

    def _take(self, got):
        old, self.pages = self.pages, got
        if old is not None:
            old.close()
        self.cache = {}
        self._show_hover(None)
        if old is None or old.job["uid"] != got.job["uid"]:
            self.at = got.first
            if self.view == "fit":                 # (a chapter opens at its first page, not at the title page before it)
                self.at = next((q[0] for q in got.places if q[5] == "title"), got.first)
            self.cv.yview_moveto(0)
        self.at = max(got.first, min(self.at, got.n))
        self._say("")
        self.draw()
        for fn in self.after_new:
            fn()

    def _empty(self, why=None):
        if self.pages is not None:
            self.pages.close()
        self.pages, self.cache, self.rects, self.hover = None, {}, {}, None
        self.cv.delete("all")
        self._say("")
        self.where.configure(text="")
        self.cv.create_text(max(80, self.cv.winfo_width() // 2), max(40, self.cv.winfo_height() // 3), width=int(320 * self.s),
                            justify="center", fill=th.C["text.muted"], font=(th.UI, 11), tags="empty",
                            text=why or T("Your book's real pages show here once a book is imported."))

    # ---- drawing
    def _resized(self):
        if self.pages is None:
            if not self.live.busy:
                self._empty()
            return
        if self.__dict__.get("_size_job"):
            self.after_cancel(self._size_job)
        self._size_job = self.after(60, self._resize_now)

    def _resize_now(self):
        self._size_job = None
        keep = self.cv.yview()[0]
        self.draw()
        if self.view == "flow":
            self.cv.yview_moveto(keep)
            self.draw()
        for fn in self.after_new:
            fn()

    def spread(self):
        """The pages of the opening shown ("fit"): facing pages together, as in the book."""
        p, pg = self.at, self.pages
        if not self.two or self.cv.winfo_width() < self.cv.winfo_height() * 1.05 * 2 * pg.size[0] / pg.size[1] * 0.62:
            return [p]
        left = p if p % 2 == 0 else p - 1
        return [x for x in (left, left + 1) if x >= pg.first and x <= pg.n] or [p]

    def draw(self):
        pg, cv, C, s = self.pages, self.cv, th.C, self.s
        if pg is None:
            return
        W, H = cv.winfo_width(), cv.winfo_height()
        if W < 40 or H < 40:
            return
        pw, ph = pg.size
        rects = {}
        if self.view == "fit":
            pad = int(16 * s)
            shown = self.spread()
            slots = 2 if len(shown) == 2 or (self.two and shown[0] % 2 == 1 and W > 1.2 * H * 2 * pw / ph * 0.62) else 1
            k = min((W - 2 * pad - 2) / (slots * pw), (H - 2 * pad) / ph)
            x0 = (W - slots * pw * k) / 2
            y0 = max(pad, (H - ph * k) / 2)
            for p in shown:
                x = x0 + (pw * k if slots == 2 and p % 2 == 1 else 0)
                rects[p] = (x, y0)
            region = (0, 0, W, H)
        else:
            k = min((W - int(36 * s)) / pw, self.zoom())
            y = int(14 * s)
            for p in range(pg.first, pg.n + 1):
                rects[p] = ((W - pw * k) / 2, y)
                y += ph * k + int(16 * s)
            region = (0, 0, W, max(H, y))
        if abs(k - self.scale) > 1e-6:
            self.cache = {}
        self.scale, self.rects = k, rects
        cv.configure(scrollregion=region)
        if self.view == "flow" and region[3] > H:
            cv.configure(yscrollcommand=self._scrolled)
            self.vsb.grid(row=0, column=1, sticky="ns")
        else:
            cv.configure(yscrollcommand="")
            self.vsb.grid_remove()
        self._paint()

    def zoom(self):
        """The widest a page is shown in "flow": about 1.5 times its printed size (easy to read and type in)."""
        return 1.55 * self.s

    def _paint(self):
        """The pages in view (the others only when they come into view)."""
        from PIL import ImageTk
        pg, cv, C = self.pages, self.cv, th.C
        if pg is None:
            return
        k, (pw, ph) = self.scale, pg.size
        top = cv.canvasy(0)
        H = cv.winfo_height()
        see = [p for p, (x, y) in self.rects.items() if y + ph * k > top - H * 0.4 and y < top + H * 1.4]
        cv.delete("page", "note", "empty")
        for p in see:
            x, y = self.rects[p]
            if p not in self.cache:
                im = _tint(pg.picture(p, k), C["bg.page"])
                self.cache[p] = ImageTk.PhotoImage(im, master=cv)
            cv.create_rectangle(x + 3, y + 3, x + pw * k + 3, y + ph * k + 3, fill=C["bg.app"], outline="",
                                tags="page")
            cv.create_image(x, y, image=self.cache[p], anchor="nw", tags="page")
        for p in list(self.cache):
            if p not in see and len(self.cache) > 12:
                del self.cache[p]
        cv.tag_lower("page")
        self._draw_notes(see)
        self._draw_picked()
        mid = [p for p in see if self.rects[p][1] < top + H * 0.55] or see
        if mid:
            a = mid[-1] if self.view == "flow" else min(self.rects)
            b = a if self.view == "flow" else max(self.rects)
            f = pg.first - 1
            self.where.configure(text=T("Page {0} of {1}").format(a - f, pg.n - f) if a == b else
                                 T("Pages {0}-{1} of {2}").format(a - f, b - f, pg.n - f))
            if self.view == "flow":
                self.at = a
        self.prev.state(["!disabled"] if min(self.rects, default=1) > pg.first or (self.view == "flow" and self.at > pg.first)
                        else ["disabled"])
        self.next.state(["!disabled"] if max(self.rects, default=1) < pg.n or (self.view == "flow" and self.at < pg.n)
                        else ["disabled"])

    def _scrolled(self, a, b):
        self.vsb.set(a, b)
        if not self.__dict__.get("_paint_job"):
            self._paint_job = self.after_idle(self._paint_now)

    def _paint_now(self):
        self._paint_job = None
        try:
            self._paint()
        except tk.TclError:
            pass

    def _yview(self, *a):
        self.cv.yview(*a)

    def bf_wheel(self, delta):
        """The mouse wheel: scroll, or the next opening (App._wheel asks the widget under the mouse)."""
        if self.view == "flow":
            self.cv.yview_scroll(int(-delta / 40) or (-1 if delta > 0 else 1), "units")
        else:
            now = time.time()
            if now - self.__dict__.get("_wheeled", 0) > 0.18:
                self._wheeled = now
                self.step(-1 if delta > 0 else 1)
        return True

    def step(self, d):
        pg = self.pages
        if pg is None:
            return
        if self.view == "flow":
            self.show_page(max(pg.first, min(pg.n, self.at + d)))
            return
        now = list(self.rects)
        p = max(now) + 1 if d > 0 else min(now) - 1
        if pg.first <= p <= pg.n:
            self.at = p
            self.picked = None
            self.draw()

    def show_page(self, p, y=None):
        """Bring page p (and its height y, points from the top) into view."""
        if self.pages is None:
            return
        self.at = max(self.pages.first, min(self.pages.n, p))
        if self.view == "fit":
            if self.at not in self.rects:
                self.draw()
            return
        if self.at not in self.rects or not str(self.cv.cget("scrollregion")):
            self.draw()
            if self.at not in self.rects:                        # (not on the screen yet: drawn, from this page, when it is)
                return
        total = float(str(self.cv.cget("scrollregion")).split()[3])
        top = self.rects[self.at][1] + (y or 0) * self.scale - (int(10 * self.s) if y is None else self.cv.winfo_height() * 0.35)
        self.cv.yview_moveto(max(0.0, top / total))
        self._paint()

    # ---- what is where
    def box(self, place):
        """A place's box on the canvas."""
        p, x, y, w, h = place[:5]
        x0, y0 = self.rects[p]
        k, H = self.scale, self.pages.size[1]
        return x0 + x * k, y0 + (H - y - h) * k, x0 + (x + w) * k, y0 + (H - y) * k

    def hit(self, cx, cy):
        """(what, place, page, x, y) under a canvas point: a place, or a part of the page ("number", "header", "margin":
        place None), or None beside the pages. x, y: points from the page's top left."""
        pg = self.pages
        if pg is None:
            return None
        k, (pw, ph) = self.scale, pg.size
        for p, (x0, y0) in self.rects.items():
            x, y = (cx - x0) / k, (cy - y0) / k
            if not (0 <= x <= pw and 0 <= y <= ph):
                continue
            up = ph - y
            found = [q for q in pg.on_page(p) if q[1] - 2 <= x <= q[1] + q[3] + 2 and q[2] - 1 <= up <= q[2] + q[4] + 1]
            if found:
                q = min(found, key=lambda q: (q[5] != "pic", q[3] * q[4]))
                return self.kind(q), q, p, x, y
            s = pg.job["s"]
            top, low = float(s["margin_top"]) * 72, float(s["margin_bottom"]) * 72
            inn, out = float(s["margin_inner"]) * 72, float(s["margin_outer"]) * 72
            left, right = (inn, out) if p % 2 else (out, inn)
            if left <= x <= pw - right:
                if y < top:
                    return ("number" if str(s.get("pn_position", "")).startswith("Top") else "header"), None, p, x, y
                if y > ph - low:
                    return ("number" if str(s.get("pn_position", "")).startswith("Bottom") else "margin"), None, p, x, y
                near = [q for q in pg.on_page(p) if q[5] == "text"]
                if near:
                    q = min(near, key=lambda q: min(abs(q[2] - up), abs(q[2] + q[4] - up)))
                    if min(abs(q[2] - up), abs(q[2] + q[4] - up)) < 30:
                        return self.kind(q), q, p, x, y
            return "margin", None, p, x, y
        return None

    def kind(self, q):
        if q[5] == "text":
            return "head" if q[7] == "sub" else "scene" if q[7] == "scene" else "text"
        return q[5]

    def area(self, what, place, page):
        """The box to outline for something hit."""
        x0, y0 = self.rects[page]
        k, (pw, ph) = self.scale, self.pages.size
        if place is not None:
            if what in ("title", "front"):                # (all its lines together)
                all_ = [self.box(q) for q in self.pages.on_page(page) if q[5] == place[5]]
                return min(b[0] for b in all_) - 4, min(b[1] for b in all_) - 4, max(b[2] for b in all_) + 4, \
                    max(b[3] for b in all_) + 4
            b = self.box(place)
            return b[0] - 4, b[1] - 3, b[2] + 4, b[3] + 3
        s = self.pages.job["s"]
        top, low = float(s["margin_top"]) * 72 * k, float(s["margin_bottom"]) * 72 * k
        inn, out = float(s["margin_inner"]) * 72 * k, float(s["margin_outer"]) * 72 * k
        left, right = (inn, out) if page % 2 else (out, inn)
        if what == "header" or (what == "number" and str(s.get("pn_position", "")).startswith("Top")):
            return x0 + left, y0 + top * 0.25, x0 + pw * k - right, y0 + top * 0.92
        if what == "number":
            return x0 + left, y0 + ph * k - low * 0.92, x0 + pw * k - right, y0 + ph * k - low * 0.25
        return x0 + left, y0 + top, x0 + pw * k - right, y0 + ph * k - low

    # ---- the mouse
    def _xy(self, e):
        return self.cv.canvasx(e.x), self.cv.canvasy(e.y)

    def _motion(self, e):
        got = self.hit(*self._xy(e))
        if self.view == "flow" and got is not None and got[1] is not None and got[1][6] is not None and \
                got[1][6] == self.__dict__.get("typing_in"):
            got = None                                     # (you are typing in this one)
        self._show_hover(got)
        self.cv.configure(cursor="" if got is None else "fleur" if got[0] == "pic" else "xterm" if self.view == "flow" and
                          got[0] in ("text", "head") else "hand2")

    def _show_hover(self, got):
        sig = None if got is None else (got[0], got[2], got[1][:5] if got[1] and got[0] not in ("title", "front") else None)
        if sig == self.hover:
            return
        self.hover = sig
        self.cv.delete("hover")
        if got is None or (self.view == "flow" and got[1] is None):
            return
        self._outline(got, "hover", th.C["accent.primary"], (4, 3))

    def _outline(self, got, tag, color, dash=()):
        x1, y1, x2, y2 = self.area(got[0], got[1], got[2])
        cv = self.cv
        cv.create_rectangle(x1, y1, x2, y2, outline=color, dash=dash, width=1 if dash else 2, tags=tag)
        if self.view == "flow" and got[0] in ("text",):
            return
        t = cv.create_text(x1 + 6, y1 - 2, text=T(WHAT[got[0]]), anchor="sw", font=(th.UI, 8, "bold"),
                           fill=th.C["text.on_button"], tags=tag)
        b = cv.bbox(t)
        r = cv.create_rectangle(b[0] - 5, b[1] - 2, b[2] + 5, b[3] + 2, fill=color, outline="", tags=tag)
        cv.tag_lower(r, t)

    def _draw_picked(self):
        self.cv.delete("picked")
        got = self.picked
        if got is None or got[2] not in self.rects:
            return
        if got[1] is not None and got[1] not in self.pages.places:
            near = [q for q in self.pages.on_page(got[2]) if q[5] == got[1][5] and q[6] == got[1][6]]
            if not near:
                return
            got = (got[0], near[0]) + got[2:]
            self.picked = got
        self._outline(got, "picked", th.C["accent.primary"])

    def pick(self, got):
        self.picked = got
        self._draw_picked()

    def _down(self, e):
        self.cv.focus_set()
        x, y = self._xy(e)
        self.press = (x, y, self.hit(x, y), False)

    def _drag(self, e):
        if self.press is None:
            return
        x, y, got, moving = self.press
        if got is None or got[0] != "pic" or self.on_drop is None:
            return
        cx, cy = self._xy(e)
        if not moving and abs(cx - x) + abs(cy - y) < 7:
            return
        self.press = (x, y, got, True)
        self.drag_over(e.x_root, e.y_root, self._ghost_of(got[1]))

    def _ghost_of(self, place):
        x1, y1, x2, y2 = self.box(place)
        return x2 - x1, y2 - y1

    def _up(self, e):
        press, self.press = self.press, None
        if press is None:
            return
        x, y, got, moving = press
        if moving:
            spot = self.drag_end(e.x_root, e.y_root)
            if spot is not None and got[1][6] is not None:
                self.on_drop(("page", got[1][6]), spot)
            return
        if got is not None and self.on_pick is not None:
            self.on_pick(got[0], got)

    def _start_here(self, e=None):
        """Enter, with the keyboard on the page: as a click on the first thing in view."""
        pg, top = self.pages, self.cv.canvasy(0)
        if pg is None:
            return "break"
        for q in sorted((q for q in pg.places if q[0] in self.rects), key=lambda q: (q[0], -q[2] - q[4])):
            b = self.box(q)
            if b[1] >= top and self.on_pick is not None and (self.view == "fit" or q[6] is not None):
                got = (self.kind(q), q, q[0], q[1] + 1, pg.size[1] - q[2] - q[4] + 1)
                self.on_pick(got[0], got)
                break
        return "break"

    def _double(self, e):
        got = self.hit(*self._xy(e))
        self.press = None
        if got is not None and self.on_open is not None:
            self.on_open(got[0], got)

    def _menu(self, e):
        got = self.hit(*self._xy(e))
        if got is not None and self.on_menu is not None:
            self.on_menu(e, got[0], got)
        return "break"

    # ---- dragging a picture (from the page or from the tray)
    def spot(self, rx, ry):
        """Where a picture let go at this point of the screen would go: {"before": block (or the number of blocks: the end),
        "page", "x", "y" (percent of the page), "side"} or None."""
        pg = self.pages
        cx, cy = self.cv.canvasx(rx - self.cv.winfo_rootx()), self.cv.canvasy(ry - self.cv.winfo_rooty())
        if pg is None or not (0 <= rx - self.cv.winfo_rootx() <= self.cv.winfo_width() and
                              0 <= ry - self.cv.winfo_rooty() <= self.cv.winfo_height()):
            return None
        k, (pw, ph) = self.scale, pg.size
        on = next((p for p, (x0, y0) in self.rects.items() if x0 <= cx <= x0 + pw * k and y0 <= cy <= y0 + ph * k), None)
        if on is None:
            return None
        x0, y0 = self.rects[on]
        x, y = (cx - x0) / k, (cy - y0) / k
        rows = sorted((q for q in pg.on_page(on) if q[5] == "text" and q[6] is not None), key=lambda q: -q[2] - q[4])
        spot = {"page": on, "x": 100 * x / pw, "y": 100 * y / ph, "side": "left" if x < pw * 0.5 else "right"}
        if not rows:
            near = [q[6] for q in pg.places if q[0] < on and q[6] is not None]
            return dict(spot, before=max(near) + 1 if near else 0, line=y)
        best = None
        for q in rows:
            for edge, before in ((ph - q[2] - q[4], q[6]), (ph - q[2], q[6] + 1)):
                if best is None or abs(edge - y) < abs(best[0] - y):
                    best = (edge, before)
        return dict(spot, before=best[1], line=best[0])

    def drag_over(self, rx, ry, size=(90, 60)):
        """Show where the picture would go."""
        cv = self.cv
        top = ry - cv.winfo_rooty()
        if self.view == "flow" and 0 <= rx - cv.winfo_rootx() <= cv.winfo_width():      # (near an edge: scroll)
            if top < 30 * self.s:
                cv.yview_scroll(-1, "units")
            elif top > cv.winfo_height() - 30 * self.s:
                cv.yview_scroll(1, "units")
        cv.delete("drag")
        spot = self.spot(rx, ry)
        cx, cy = cv.canvasx(rx - cv.winfo_rootx()), cv.canvasy(top)
        w, h = size
        q = min(1.0, 160 * self.s / max(w, h, 1))
        cv.create_rectangle(cx - w * q / 2, cy - h * q / 2, cx + w * q / 2, cy + h * q / 2, outline=th.C["accent.primary"],
                            dash=(4, 3), width=2, tags="drag")
        if spot is not None:
            x0, y0 = self.rects[spot["page"]]
            pw, k = self.pages.size[0], self.scale
            y = y0 + spot["line"] * k
            cv.create_line(x0 + pw * k * 0.1, y, x0 + pw * k * 0.9, y, fill=th.C["accent.primary"], width=3, tags="drag")
        return spot

    def drag_end(self, rx, ry):
        self.cv.delete("drag")
        return self.spot(rx, ry)

    # ---- notes pinned to the page
    def set_notes(self, notes):
        """[(block or None, page or None, text, "warn" or "info", go)]"""
        self.notes = notes
        if self.pages is not None:
            self._paint()

    def _draw_notes(self, see):
        cv, C, s = self.cv, th.C, self.s
        used = {}
        for n, (block, page, text, kind, go) in enumerate(self.notes):
            q = next(iter(self.pages.of_block(block)), None) if block is not None else None
            p = q[0] if q is not None else page
            if p not in see:
                continue
            x0, y0 = self.rects[p]
            y = self.box(q)[1] if q is not None else y0 + 12 * s
            y = max(y, used.get(p, 0))
            r = 9 * s
            x = x0 + self.pages.size[0] * self.scale - r - 4
            col = C["text.warm"] if kind == "warn" else C["accent.primary"]
            tag = f"note{n}"
            cv.create_oval(x - r, y, x + r, y + 2 * r, fill=col, outline="", tags=("note", tag))
            cv.create_text(x, y + r, text="!" if kind == "warn" else "i", font=(th.UI, 9, "bold"), fill=C["bg.app"],
                           tags=("note", tag))
            used[p] = y + 2 * r + 4
            cv.tag_bind(tag, "<Enter>", lambda e, t=text, x=x, y=y, r=r: self._note_tip(t, x - r - 6, y + r))
            cv.tag_bind(tag, "<Leave>", lambda e: cv.delete("tip"))
            cv.tag_bind(tag, "<Button-1>", lambda e, go=go: (setattr(self, "press", None), go and self.after(1, go), "break")[2])

    def _note_tip(self, text, x, y):
        cv, C = self.cv, th.C
        cv.delete("tip")
        t = cv.create_text(x - 8, y, text=text, anchor="e", width=int(240 * self.s), font=(th.UI, 9), fill=C["text.primary"],
                           tags="tip")
        b = cv.bbox(t)
        cv.tag_lower(cv.create_rectangle(b[0] - 8, b[1] - 6, b[2] + 8, b[3] + 6, fill=C["bg.surface"], outline=C["border.strong"],
                                         tags="tip"), t)


# ---------------------------------------------------------------- typing on the page
class OnPage:
    """The Book Editor's text box over the paragraph the cursor is in. page: a LivePage inside the editor's paper frame."""
    N = [0]

    def __init__(self, ed, page):
        self.ed, self.page, self.t = ed, page, ed.txt
        self.gen, self.marks, self.shown = 0, {}, None       # {generation: number of blocks}; the pages' generation
        self.box = None                                      # (canvas window item, its first line's mark, last line)
        self.active, self.on = False, False
        self.seen = self.asked = None
        self.wait = None                                     # a click to finish when the new pages are there
        OnPage.N[0] += 1
        self.count_var = f"::bf_txt_changes_{OnPage.N[0]}"
        self._count_changes()
        page.after_new.append(self._new_pages)

    def _count_changes(self):
        """Every change of the text (typing, formatting, Undo, Find & replace...) counts one up - in Tcl, so it costs nothing."""
        t, w = self.t, str(self.t)
        t.tk.eval(f"set {self.count_var} 0")
        t.tk.eval(f"rename {w} {w}_bf\nproc {w} {{args}} {{\n set c [lindex $args 0]\n"
                  f" if {{$c in {{insert delete replace image}} || ($c eq \"tag\" && [lindex $args 1] in {{add remove}} && "
                  f"[lindex $args 2] ne \"sel\" && ![string match df|* [lindex $args 2]])}} {{incr {self.count_var}}}\n"
                  f" uplevel 1 [list {w}_bf {{*}}$args]\n}}")

    def count(self):
        return int(self.t.tk.eval(f"set {self.count_var}"))

    # ---- where the paragraphs are
    def remember(self, lines):
        """The editor's lines the blocks just asked for came from: a mark at each, which moves with the text."""
        self.gen += 1
        g, t = self.gen, self.t
        for i, ls in enumerate(lines):
            m = f"bfb{g}_{i}"
            t.mark_set(m, f"{ls[0]}.0")
            t.mark_gravity(m, "left")
        self.marks[g] = len(lines)
        for old in [x for x in self.marks if x not in (g, self.shown)]:
            self._forget(old)
        return g

    def _forget(self, g):
        n = self.marks.pop(g, 0)
        if n:
            self.t.mark_unset(*[f"bfb{g}_{i}" for i in range(n)])

    def line_of(self, block):
        if self.shown is None or block is None or block >= self.marks.get(self.shown, 0):
            return None
        return int(self.t.index(f"bfb{self.shown}_{block}").split(".")[0])

    def block_at(self, line):
        """The block shown on the page that this editor line is in, or None."""
        n = self.marks.get(self.shown, 0)
        lo, hi, best = 0, n - 1, None
        while lo <= hi:
            mid = (lo + hi) // 2
            if self.line_of(mid) <= line:
                best, lo = mid, mid + 1
            else:
                hi = mid - 1
        return best

    def _new_pages(self):
        g = self.page.pages.job.get("gen") if self.page.pages is not None else None
        if g is not None and g in self.marks:
            old, self.shown = self.shown, g
            if old is not None and old != g:
                self._forget(old)
        if self.wait is not None:
            wait, self.wait = self.wait, None
            self.click(wait)
        elif self.active and self.on:
            self.follow(force=True)

    # ---- the box
    def start(self):
        """Typing happens on the page from now on (the text box leaves its own place)."""
        self.on = True
        t = self.t
        t.grid_remove()
        t.configure(padx=0, pady=0, yscrollcommand="", spacing3=0, highlightthickness=0, height=2)
        t.tag_configure("pb|1", spacing1=0, relief="flat", borderwidth=0)
        self.fonts()

    def stop(self):
        self.on = False
        self.hide()

    def fonts(self):
        """The box's letters the size they are on the page."""
        app, k = self.ed.app, self.page.scale
        try:
            size, gap = float(app._raw("body_size")), float(app._raw("line_spacing"))
            indent = float(app._raw("indent")) * 72
        except (ValueError, tk.TclError):
            return
        sig = (round(k, 3), size, gap, indent, app.var("font_family").get(), app.var("align").get())
        if sig == self.__dict__.get("_fonts_sig"):
            return
        self._fonts_sig = sig
        self.leading = max(1.0, size * gap)
        self.ed.live_k = (k, size)
        self.ed.refresh()
        import tkinter.font as tkfont
        f = tkfont.Font(font=(self.ed._tk_family(""), -max(4, round(size * k))))
        extra = max(0, round(size * gap * k) - f.metrics("linespace"))
        t = self.t
        t.configure(font=f, spacing2=extra, spacing1=0)
        self._font = f
        t.tag_configure("st|para", lmargin1=round(indent * k), lmargin2=0)
        for st, l1, l2, r in (("quote", 26, 26, 26), ("item", 8, 22, 0), ("verse", 0, 0, 0), ("anote", 14, 14, 14)):
            t.tag_configure(f"st|{st}", lmargin1=round(l1 * k), lmargin2=round(l2 * k), rmargin=round(r * k))
        for n in range(1, 9):
            t.tag_configure(f"in|{n}", lmargin1=round(18 * n * k), lmargin2=round(18 * n * k))
        for v in self.ed.SPACES[1:]:
            t.tag_configure(f"sp|{v}", spacing1=0)

    def click(self, got):
        """A paragraph was clicked: the cursor goes to that word."""
        what, q, p, x, y = got
        if q is None or q[6] is None:
            return False
        ln = self.line_of(q[6])
        if ln is None or q not in self.page.pages.places:
            return False
        self.active = True
        t = self.t
        t.tag_remove("sel", "1.0", "end")
        t.mark_set("insert", f"{ln}.0")
        self.show(ln, at=q)
        t.update_idletasks()
        x1, y1, _x2, _y2 = self.where
        k = self.page.scale
        self.on_pic = False
        x0, y0 = self.page.rects[p]
        t.mark_set("insert", t.index(f"@{int(x0 + x * k - x1)},{int(max(1, y0 + y * k - y1))}"))
        t.focus_set()
        self.ed._update_toolbar()
        self.seen = self._sig()
        return True

    def _sig(self):
        t = self.t
        sel = t.tag_ranges("sel")
        up = self.box is not None and t.compare("insert", "<", "bf_top") and t.compare("insert", ">=", "bf_box")
        return int(t.index("insert").split(".")[0]), str(sel[0]) if sel else "", up

    def show(self, ln, at=None):
        """The box over the paragraph of editor line ln. at: the part of it that was clicked (a paragraph that goes on on the
        next page has two); None: the part the cursor is in."""
        page, t = self.page, self.t
        if page.pages is None:
            return
        self.fonts()
        i = self.block_at(ln)
        qs = page.pages.of_block(i) if i is not None else []
        if not qs:
            return
        first = self.line_of(i)
        own = first == ln or qs[0][7] == "verse"
        q = qs[0] if own else qs[-1]                             # (not its own: an empty or a new line after that paragraph)
        x1, y1, x2, y2 = page.box(q)
        t.mark_set("bf_box", f"{first if own else ln}.0")
        t.mark_set("bf_top", "bf_box")
        for m in ("bf_box", "bf_top"):
            t.mark_gravity(m, "left")
        cv = page.cv
        if self.box is None:
            self.box = cv.create_window(x1, y1, window=t, anchor="nw", tags="typing")
            t.lift()
        cv.itemconfigure(self.box, state="normal", width=max(40, int(x2 - x1) + 2))
        if own and len(qs) > 1:
            part, top = self.part(qs, at)
            if part:
                x1, y1, x2, y2 = page.box(qs[part])
                t.mark_set("bf_top", top)
                if at is not None:
                    t.mark_set("insert", top)
        if not own:
            y1, y2 = y2 + 2, y2 + 22
        self.where = (x1, y1, x2, y2)
        cv.coords(self.box, x1, y1)
        page.typing_in = i
        page._show_hover(None)
        t.update_idletasks()
        self.size()

    def part(self, qs, at):
        """(which part of a paragraph over two or more pages, the place in the text where that part starts)"""
        t, cv = self.t, self.page.cv
        want = qs.index(at) if at is not None and at in qs else None
        if want is not None:                                     # (at its place first: Tk only lays out what can be seen)
            b = self.page.box(qs[want])
            cv.coords(self.box, b[0], b[1])
        t.update_idletasks()
        best, lines = (0, "bf_box"), 0
        for n in range(1, len(qs)):
            lines += max(1, round(qs[n - 1][4] / self.leading))
            top = t.index(f"bf_box + {lines} display lines")
            if want == n or (want is None and t.compare("insert", ">=", top)):
                best = (n, top)
        return best

    def size(self):
        """The box as tall as what is in it: from its first line to the line the cursor is in."""
        t = self.t
        if self.box is None:
            return
        a = int(t.index("bf_box").split(".")[0])
        if t.compare("insert", "<", "bf_top") and t.compare("insert", ">=", "bf_box"):
            self.show(a)                                         # (up into the part on the page before)
            self.see()
            return
        b = max(a, int(t.index("insert").split(".")[0]))
        end = f"{b}.end"
        try:
            px = t.count("bf_top", end, "update", "ypixels")
            px = px[-1] if isinstance(px, tuple) else int(px or 0)
        except tk.TclError:
            px = 0
        px += self._font.metrics("linespace") + 3
        self.page.cv.itemconfigure(self.box, height=int(px))
        t.update_idletasks()
        t.yview("bf_top")
        cv = self.page.cv
        cv.delete("typing_line")
        x1, y1, x2, _y = self.where
        cv.create_line(x1 - 5, y1, x1 - 5, y1 + px, fill=th.C["accent.primary"], width=3, tags="typing_line")

    def hide(self):
        self.active, self.page.typing_in = False, None
        cv = self.page.cv
        if self.box is not None:
            try:
                cv.itemconfigure(self.box, state="hidden")
                cv.delete("typing_line")
            except tk.TclError:
                pass

    def follow(self, force=False):
        """The cursor went somewhere else (the arrow keys, Find & replace, Undo): the box goes there."""
        sig = self._sig()
        if sig == self.seen and not force:
            return
        moved = self.seen is None or sig[0] != self.seen[0]
        self.seen = sig
        ln = sig[0]
        a = int(self.t.index("bf_box").split(".")[0]) if self.box is not None else None
        if self.ed._is_pic_line(ln):                             # (the picture is marked; a key acts on it as always)
            i = self.block_at(ln)
            q = next((q for q in self.page.pages.of_block(i) if q[5] == "pic"), None) if i is not None and self.page.pages else None
            if self.box is not None:
                self.page.cv.itemconfigure(self.box, width=1, height=1)
                self.page.cv.delete("typing_line")
            if q is not None and moved:
                self.page.show_page(q[0], self.page.pages.size[1] - q[2] - q[4])
                self.page.pick(("pic", q, q[0], 0, 0))
            self.on_pic = True
            return
        if self.__dict__.get("on_pic"):
            self.on_pic, force = False, True
            self.page.pick(None)
        if force or a is None or ln < a or (moved and ln != a and self.block_at(ln) != self.block_at(a)):
            if not force and self.count() != self.asked and ln >= (a or 0) and ln - (a or 0) <= 3:
                self.size()                                   # (a new paragraph just typed: the box grows until the pages come)
                return
            self.show(ln)
            if moved:
                self.see()
        else:
            self.size()

    def see(self):
        """Bring the box into view."""
        page = self.page
        cv = page.cv
        x1, y1, _x2, y2 = self.where
        top, H = cv.canvasy(0), cv.winfo_height()
        if y1 < top + 10 or y1 > top + H - 60 * page.s:
            total = float(str(cv.cget("scrollregion")).split()[3])
            cv.yview_moveto(max(0.0, (y1 - H * 0.35) / total))
