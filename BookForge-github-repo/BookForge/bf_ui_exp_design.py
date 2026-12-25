"""Page Design in the Experimental layout (BookForge 3.0): the book's real pages in the middle - click a part to get its
settings - and beside them the settings people change most, page styles to pick from pictures, and every one of the nine
sections of 2.5 under "More". The settings are the same boxes Legacy has."""
import os
import queue
import shutil
import tempfile
import threading
import tkinter as tk
from tkinter import ttk

import bf_core
import bf_i18n
import bf_live
import bf_theme as th
import bf_ui_design
import bf_ui_exp_edit
import bf_ui_live
import bf_ui_shell as shell
from bf_i18n import N_, T

# what was clicked on the page -> the sections that change it
PARTS = {"title": ("chapters", "titles"), "front": ("titles",), "text": ("fonts",), "head": ("chapters",), "scene": ("chapters",),
         "number": ("numbers",), "header": ("numbers",), "margin": ("margins",)}
# (5B) page styles: only fonts that come with BookForge; the book's size, margins and words stay as they are
_BASE = dict(align="Justified", hyph_lang="English (US)", para_space=0.0, indent=0.25, first_para_indent=False, title_case="As written",
             heading_bold=True, ornament=False, drop_cap=False, drop_cap_lines=2, dropcap_font="Same as headings", chapter_sink=0.0,
             ch_align="Centered", scene_break="* * *", pn_position="Bottom center", pn_style="Plain", running_heads=False)
STYLES = [
    ("novel", N_("Classic novel"), dict(font_family="EB Garamond", body_size=12.0, line_spacing=1.32, heading_font="Same as body text",
                                        heading_bold=False, title_size=22.0, sub_size=14.0, ornament=True, drop_cap=True,
                                        drop_cap_lines=3, chapter_sink=1.0)),
    ("modern", N_("Modern"), dict(font_family="Source Serif 4", body_size=11.0, line_spacing=1.45, heading_font="Same as body text",
                                  title_size=26.0, sub_size=14.0, ch_align="Left", chapter_sink=0.5, pn_position="Bottom outside")),
    ("fairy", N_("Old fairy tale"), dict(font_family="IM Fell English", body_size=13.0, line_spacing=1.32, heading_font="Cinzel",
                                         heading_bold=False, title_size=20.0, sub_size=14.0, ornament=True, drop_cap=True,
                                         drop_cap_lines=3, chapter_sink=0.75, scene_break="~ ~ ~", pn_style="Dashes")),
    ("elegant", N_("Elegant"), dict(font_family="Cormorant Garamond", body_size=13.5, line_spacing=1.3, heading_font="Playfair Display",
                                    heading_bold=False, title_size=24.0, sub_size=15.0, chapter_sink=1.25, running_heads=True)),
    ("easy", N_("Easy to read"), dict(font_family="Literata", body_size=13.0, line_spacing=1.55, heading_font="Same as body text",
                                      title_size=22.0, sub_size=16.0, align="Left", para_space=6.0, indent=0.0, hyph_lang="Off",
                                      first_para_indent=True)),
    ("compact", N_("Fewer pages"), dict(font_family="Crimson Pro", body_size=10.5, line_spacing=1.22, heading_font="Same as body text",
                                        title_size=16.0, sub_size=12.0, indent=0.2)),
]


class DesignPage:
    """app.exp_design: Page Design's page and settings column."""

    def __init__(self, app):
        self.app = app
        s = self.s = shell.scaling(app)
        self.n = [k for k, _l, _c in th.TABS].index("lay")
        page = self.page = app.pages[self.n]
        C = th.C
        self.focus, self.ctx, self.chapter = None, None, None
        # ---- the columns: the live page (wide), then the settings
        page.own_layout = self._widths                           # (instead of the cards and the small preview)
        page.side.grid_remove()
        page.side_grip.grid_remove()
        page._side_shown = False
        for w in page.head.grid_slaves(row=2):
            w.grid_remove()                                      # (the row of section buttons: the side list has them)
        body = page.body
        left = page.canvas.master
        left.grid_configure(row=0, column=2, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, minsize=int(12 * s))
        body.columnconfigure(2, weight=0, minsize=int(430 * s))
        box = self.box = shell.Panel(body, "lay.Card.TFrame", radius=12, pad=(6, 6), stretch=True, outer=C["bg.app"])
        box.grid(row=0, column=0, sticky="nsew")
        box.body.rowconfigure(0, weight=1)
        box.body.columnconfigure(0, weight=1)
        self.lp = bf_ui_live.LivePage(app, box.body, self.job, view="fit", on_pick=self.pick, on_menu=self.menu, on_open=self.open)
        self.lp.grid(row=0, column=0, sticky="nsew")
        small = shell.button_style(app, "secondary", C["bg.surface_alt"], small=True)
        self.low = tk.Frame(box.body, background=self.lp.bar.cget("background"), height=1)
        self.low.grid(row=1, column=0, sticky="we")              # (a narrow page: the chapter goes here, under the arrows)
        self.ch_btn = ttk.Button(box.body, style=small, command=self.chapters_menu, compound="right",
                                 image=shell.icon("down", int(11 * s), C["text.muted"]))
        self.ch_btn.pack(in_=self.lp.bar, side="left", padx=(int(10 * s), 0))
        self.ch_name = ""
        for w in (self.lp.bar, self.lp.where):                   # (the window's width, or longer words beside it)
            w.bind("<Configure>", lambda e: self._name_chapter(), add="+")
        self._cards()
        self._tick()

    def _name_chapter(self):
        """The open chapter's name on its button, as much of it as there is room for."""
        bar, s = self.lp.bar, self.s
        others = sum(w.winfo_reqwidth() + int(14 * s) for w in bar.pack_slaves() if w is not self.ch_btn)
        room = bar.winfo_width() - others - int(54 * s) if bar.winfo_width() > 1 else int(180 * s)
        under = room < int(70 * s)
        if under != self.__dict__.get("ch_under", False):
            self.ch_under = under
            self.ch_btn.pack_forget()
            self.low.configure(height=1)                         # (an emptied frame keeps its height otherwise)
            self.ch_btn.pack(in_=self.low if under else bar, side="left", padx=(int((8 if under else 10) * s), 0),
                             pady=(0, int(6 * s)) if under else 0)
        if under:
            room = bar.winfo_width() - int(74 * s)
        self.ch_btn.lift()
        _set(self.ch_btn, shell.fit_text(self.app, self.ch_name, shell.ui(11), max(int(40 * s), min(int(180 * s), room))))

    def _widths(self, bw):
        page = self.page
        w = int(max(394 * self.s, min(470 * self.s, bw * 0.4)))
        if self.__dict__.get("need", 0) > w:     # (settings with longer words get more room: the page less)
            w = int(max(w, min(self.need + 26 * self.s, bw - max(262 * self.s, bw * 0.36))))
        if self.__dict__.get("_w") != w:
            self._w = w
            page.body.columnconfigure(2, minsize=w)
            page.canvas.configure(width=max(50, w - int(20 * self.s)))

    # ---- the settings column
    def _cards(self):
        app, t, s = self.app, self.page.inner, self.s
        for c in list(t.grid_slaves()):
            c.grid_configure(row=int(c.grid_info()["row"]) + 4)
        app.k, app._page = "lay", self.page
        # after a click on the page: whose settings these are, and the way back to all of them
        bar = self.back = ttk.Frame(t, style="lay.Page.TFrame")
        bar.grid(row=0, column=0, columnspan=2, sticky="we", pady=(0, int(8 * s)))
        ttk.Button(bar, text="All settings", style="Tool.TButton", image=shell.icon("back", int(13 * s), th.C["text.primary"]),
                   compound="left", command=lambda: self.show(None)).pack(side="left")
        self.what = ttk.Label(bar, style="Section.Head.TLabel")
        self.what.pack(side="left", padx=int(10 * s))
        self.tip = app.group(t, "Click a part of the page to change it", row=1, column=0, columnspan=2, icon="eye",
                             desc="The title, the words, the page number, a margin or a picture: its settings open here. "
                                  "Or choose a style.")
        self.styles = Styles(self, self.tip)
        q = self.quick = app.group(t, "Changed most often", row=2, column=0, columnspan=2, icon="sparkle")
        app.columns(q, 2)
        from bf_core import PAGE_SIZES
        app.fcombo(q, 0, 0, "Book page size", "page_size", list(PAGE_SIZES), colspan=2, pad=False)
        app.font_combos.append((app.fcombo(q, 1, 0, "Body text font", "font_family", app.fonts), "body"))
        app.fspin(q, 1, 1, "Body size (pt)", "body_size", 6, 30, 0.5, pad=False)
        app.fspin(q, 2, 0, "Line spacing", "line_spacing", 1.0, 2.5, 0.05)
        app.fcombo(q, 2, 1, "Each chapter starts on", "chapter_start", ["New page", "Right-hand page", "Continuous"], pad=False)
        m = self.more = ttk.Frame(t, style="lay.Page.TFrame")
        m.grid(row=3, column=0, columnspan=2, sticky="we", pady=(0, int(10 * s)))
        self.more_btn = ttk.Button(m, style="Tool.TButton", command=self.toggle_more)
        self.more_btn.pack(side="left")
        app.k = "src"
        self.open_more = app.experience.get() == "advanced"
        self.show(None)

    def cards(self):
        return self.app.lay_cards

    def toggle_more(self):
        self.open_more = not self.open_more
        self.show(None)

    def show(self, keys, what=None):
        """The settings of these sections only (keys None: the short list, and More)."""
        self.focus = keys
        for w in (self.tip.card, self.quick.card, self.more):
            w.grid_remove() if keys else w.grid()
        self.back.grid() if keys else self.back.grid_remove()
        if keys:
            self.what.configure(text="")
        else:
            self.more_btn.configure(text=T("Fewer settings") + "  ⌃" if self.open_more else T("More settings") + "  ⌄")
            self.lp.pick(None)
        for k, card in self.cards().items():
            if (keys and k in keys) or (not keys and self.open_more):
                card.grid()
                if keys:
                    card.set_open(True)
            else:
                card.grid_remove()
        self.need = 0
        self.page._layout()
        self.app.update_idletasks()
        if keys or self.open_more:
            for _again in range(2):                              # (words that were wrapped ask for more once there's room)
                self.need = max(self.need, self.page.inner.winfo_reqwidth())
                self.page._layout()
                self.app.update_idletasks()
        if keys:
            what = T(what) if what else ""                       # (as much of the name as there's room for)
            room = self.page.canvas.winfo_width() - sum(w.winfo_reqwidth() for w in self.back.pack_slaves() if w is not self.what)
            self.what.configure(text=shell.fit_text(self.app, what, ttk.Style(self.app).lookup("Section.Head.TLabel", "font"),
                                                    room - int(24 * self.s)))
        self.page._fit()
        self.page.canvas.yview_moveto(0.0)

    def section(self, key):
        """A section chosen in the side list or by the search box."""
        name = next((n for k, n, _i in self.app.LAY_SECTIONS if k == key), "")
        self.show((key,), name)

    def reveal(self, w):
        """The search box found this control: make sure it can be seen."""
        card = w
        while card is not None and not isinstance(card, shell.Card):
            card = card.master
        key = next((k for k, c in self.cards().items() if c is card), None)
        if key is not None:
            self.section(key)
        else:
            self.show(None)

    # ---- the page
    def job(self):
        app = self.app
        book = app.book
        if book is None:
            return None
        if getattr(book, "fixed_pdf", ""):
            return T("This PDF's pages are printed as they are, so BookForge adds nothing to them.")
        if not app._commit_editor():
            return None
        ch = self.shown_chapter()
        if ch is None:
            return None
        n = next(i for i, c in enumerate(book.chapters) if c is ch)
        s = app.collect()
        problem = app.settings_problem(s)
        if problem:
            raise ValueError(problem.splitlines()[0])
        first = next((c for c in book.chapters if c.include), None)
        self.ch_name = ch.title or ch.label or "-"
        self._name_chapter()
        j = bf_live.job(book, s, n, front=ch is first, start=None if ch is first else bf_ui_exp_edit.start_of(app, ch))
        if ch is first:                                          # (the first chapter: with the title page before it)
            from bf_core import apply_info
            apply_info(j["book"], j["s"])
        return j

    def shown_chapter(self):
        book = self.app.book
        chs = [c for c in book.chapters if c.include]
        if self.chapter is not None and any(c is self.chapter for c in chs):
            return self.chapter
        return next((c for c in chs if c.level != 0 and c.blocks), chs[0] if chs else None)

    def chapters_menu(self):
        app = self.app
        if app.book is None:
            return
        m = tk.Menu(app, tearoff=0)
        for i, c in enumerate(x for x in app.book.chapters if x.include):
            m.add_command(label=(c.title or c.label or "-")[:60], columnbreak=bool(i and i % 30 == 0), command=lambda c=c: self.go(c))
        self.menu_now = m
        try:
            m.tk_popup(self.ch_btn.winfo_rootx(), self.ch_btn.winfo_rooty())
        finally:
            m.grab_release()

    def go(self, ch):
        self.chapter = ch
        self.lp.request(10)

    def pick(self, what, got):
        if what == "pic":
            self.lp.pick(got)
            self.lp._say(T("Double-click the picture for its settings."))
            return
        keys = PARTS.get(what)
        if keys:
            self.show(keys, bf_ui_live.WHAT[what])
            self.lp.pick(got)

    def open(self, what, got):
        if what == "pic" and got[1] is not None and got[1][6] is not None:
            self.edit_picture(got)
        elif what in ("text", "head", "title"):
            self.edit_text(got)

    def _to_editor(self):
        app = self.app
        ch = self.shown_chapter()
        ed = app.editor
        app.shelf.select([k for k, _l, _c in th.TABS].index("edit"))
        i = next((i for i, c in enumerate(ed.chapters()) if c is ch), None)
        if i is not None and (ed.sec is not None or ed.cur_obj is not ch):
            ed.select(i)
        return ed

    def edit_text(self, got):
        self._to_editor()

    def edit_picture(self, got):
        pics = [b for b in self.shown_chapter().blocks if b.kind == "image"]
        block = self.shown_chapter().blocks[got[1][6]]
        n = next((i for i, b in enumerate(pics) if b is block), 0)
        ed = self._to_editor()

        def show():
            found = ed._pics()
            if n < len(found):
                ln = int(found[n][0].split(".")[0])
                ed.txt.mark_set("insert", f"{ln}.0")
                ed.picture_settings(ln)
        self.app.after(150, show)

    def menu(self, e, what, got):
        app = self.app
        m = tk.Menu(app, tearoff=0)
        if what in PARTS:
            m.add_command(label="Settings for this part", command=lambda: self.pick(what, got))
        if what == "pic" and got[1] is not None and got[1][6] is not None:
            m.add_command(label="Picture settings...", command=lambda: self.edit_picture(got))
        m.add_command(label="Edit the words here", command=lambda: self.edit_text(got))
        m.add_separator()
        m.add_command(label="Change only this page...", command=lambda: app.design_page("pages", bf_ui_design.SINGLE))
        m.add_command(label="Open the page designer...", command=lambda: app.design_page("pages", "chapter" if what == "title" else "odd" if got[2] % 2 else "even"))
        m.add_command(label="Book flow...", command=app.book_flow)
        bf_i18n.translate_tree(m)
        self.menu_now = m
        try:
            m.tk_popup(e.x_root, e.y_root)
        finally:
            m.grab_release()

    def _tick(self):
        try:
            if not self.lp.winfo_exists():
                return
            app = self.app
            mode = app.experience.get()
            if mode != self.__dict__.get("mode", mode):              # (Guided hides what is under "More", Advanced shows it)
                self.open_more = mode == "advanced"
                if not self.focus:
                    self.show(None)
            self.mode = mode
            if app.cur_page == self.n and not app._home_shown:
                ctx = (id(app.book), app.__dict__.get("_set_n", 0), id(app.__dict__.get("exact")), app.__dict__.get("book_rev", 0),
                       getattr(app.book, "designs", None) is not None and repr(sorted(app.book.designs)))
                if ctx != self.ctx:
                    new = self.ctx is None or ctx[0] != self.ctx[0]
                    self.ctx = ctx
                    self.lp.request(10 if new else 350)
                    self.styles.refresh_soon()
            self.lp.after(200, self._tick)
        except tk.TclError:
            pass


def _set(b, text):
    try:
        if str(b.cget("text")) != text:
            b.configure(text=text)
    except tk.TclError:
        pass


# ---------------------------------------------------------------- styles from pictures
class Styles:
    """Six page styles, each shown on your own book's page (made by the real page maker in the background)."""

    def __init__(self, design, g):
        self.d, self.app = design, design.app
        s = self.s = design.s
        self.f = ttk.Frame(g, style="lay.Card.TFrame")
        self.f.grid(row=0, column=0, columnspan=2, sticky="we")
        self.boxes, self.photos, self.q = {}, {}, queue.Queue()
        self.sig, self.job, self.busy, self.want = None, None, False, None
        for key, name, _set_ in STYLES:
            c = tk.Canvas(self.f, width=int(116 * s), height=int(168 * s), background=th.C["bg.surface"], highlightthickness=0,
                          cursor="hand2", takefocus=1)
            c.bind("<Button-1>", lambda e, k=key: self.choose(k))
            c.bind("<Return>", lambda e, k=key: self.choose(k))
            for ev in ("<FocusIn>", "<FocusOut>", "<Enter>", "<Leave>"):
                c.bind(ev, lambda e, k=key: self.draw(k, e))
            self.boxes[key] = (c, name)
            self.draw(key)
        shell.flow(self.f, [c for c, _n in self.boxes.values()], gap=int(8 * s), row_gap=int(8 * s))
        self.undo_btn = ttk.Button(g, text="Put the style back as it was", style="Tool.TButton", command=self.undo)
        self.undo_btn.grid(row=1, column=0, sticky="w")
        self.undo_btn.grid_remove()
        self.before = None

    @staticmethod
    def settings(key):
        from bf_core import TYPOGRAPHY_KEYS  # noqa: F401
        return dict(_BASE, **next(v for k, _n, v in STYLES if k == key))

    def values(self, key):
        """What a style sets: nothing that belongs to the book's words (another language's hyphenation stays)."""
        new = self.settings(key)
        if new["hyph_lang"] != "Off":
            now = self.app.var("hyph_lang").get()
            new["hyph_lang"] = now if now != "Off" else new["hyph_lang"]
        return new

    def set_now(self, k):
        """A setting as it is now, also while its number is half typed or typed as "1,25" (choosing a style did nothing then)."""
        try:
            return self.app.var(k).get()
        except (tk.TclError, ValueError):
            return self.app._typed_number(k, bf_core.DEFAULTS[k])

    def current(self):
        """The style the settings are now, or None."""
        app = self.app
        for key, _n, _v in STYLES:
            if all(str(self.set_now(k)) == str(v) for k, v in self.values(key).items()):
                return key
        return None

    def draw(self, key, e=None):
        c, name = self.boxes[key]
        s, C = self.s, th.C
        try:
            c.delete("all")
            w, h = int(116 * s), int(150 * s)
            ph = self.photos.get(key)
            on = self.__dict__.get("now") == key
            hot = on or shell.has_focus(c) or (e is not None and str(e.type) in ("7", "Enter", "EventType.Enter"))
            if ph is not None:
                c.create_image(w / 2, h / 2, image=ph)
                x, y = ph.width() / 2, ph.height() / 2
                c.create_rectangle(w / 2 - x - 1, h / 2 - y - 1, w / 2 + x, h / 2 + y, outline=C["accent.primary"] if hot else
                                   C["bg.page_edge"], width=2 if on else 1)
            else:
                c.create_rectangle(w * 0.15, 4, w * 0.85, h - 4, outline=C["accent.primary"] if hot else C["border.strong"], dash=(3, 3))
            t = c.create_text(w / 2, h + 8 * s, text=T(name), font=(th.UI, 9, "bold" if on else "normal"),
                              fill=C["accent.primary"] if on else C["text.primary"])
            for size in (8, 7):                                      # (a longer name in another language: all of it, smaller)
                x0, _y0, x1, _y1 = c.bbox(t)
                if x1 - x0 <= w:
                    break
                c.itemconfigure(t, font=(th.UI, size, "bold" if on else "normal"))
        except tk.TclError:
            pass

    def refresh_soon(self):
        now = self.current()
        if now != self.__dict__.get("now"):
            self.now = now
            for k in self.boxes:
                self.draw(k)
        if self.job is None:
            self.job = self.app.after(900, self._refresh)

    def _refresh(self):
        """Make the pictures again when something they show changed (the book, its size or margins)."""
        self.job = None
        app = self.app
        try:
            if app.busy or self.busy or app._home_shown or app.cur_page != self.d.n:
                return
            j = self.d.job()
        except Exception:                                         # noqa: BLE001  (a setting half typed)
            return
        if j is None or isinstance(j, str):
            return
        s = j["s"]
        sig = (id(app.book), j["uid"], s["page_size"], s["custom_w"], s["custom_h"]) + tuple(s[f"margin_{m}"] for m in
                                                                                       ("top", "bottom", "inner", "outer"))
        if sig == self.sig:
            return
        self.sig, self.busy = sig, True
        jobs = []
        for key, _n, _v in STYLES:
            js = dict(j["s"], **self.values(key))
            js.update(title_page=False, bookplate="None", dedication="")
            import dataclasses
            b = dataclasses.replace(j["book"], chapters=[dataclasses.replace(j["book"].chapters[0], blocks=j["blocks"][:12])])
            jobs.append((key, dict(j, book=b, s=js, blocks=b.chapters[0].blocks, start=None)))
        size = (int(108 * self.s), int(146 * self.s))

        def work():
            folder = tempfile.mkdtemp(prefix="BookForge styles ")
            for key, jj in jobs:
                try:
                    p = bf_live.make(jj, folder)
                    k = min(size[0] / p.size[0], size[1] / p.size[1])
                    self.q.put((key, p.picture(p.first, k * 2).resize((round(p.size[0] * k), round(p.size[1] * k)), 1)))
                    p.close()
                except Exception:                                 # noqa: BLE001  (a style that can't be shown keeps its frame)
                    pass
            shutil.rmtree(folder, ignore_errors=True)
            self.q.put(None)
        threading.Thread(target=work, daemon=True).start()
        app.after(120, self._poll)

    def _poll(self):
        from PIL import ImageTk
        try:
            while True:
                got = self.q.get_nowait()
                if got is None:
                    self.busy = False
                    return
                self.photos[got[0]] = ImageTk.PhotoImage(bf_ui_live._tint(got[1], th.C["bg.page"]), master=self.f)
                self.draw(got[0])
        except queue.Empty:
            pass
        except tk.TclError:
            return
        try:
            self.app.after(120, self._poll)
        except tk.TclError:
            pass

    def choose(self, key):
        """A style was clicked: show it beside the page as it is now, then use it (or straight away, if you chose that)."""
        name = next(n for k, n, _v in STYLES if k == key)
        new = self.values(key)
        if self.app._ui_prefs().get("compare_off") or self.app.book is None:
            self.use(new, name)
            return None
        before, after = both(self.d.job, new)
        self.compare = Compare(self.app, T(name), before, after, lambda: self.use(new, name), "Use this style", "Keep mine")
        return self.compare

    def use(self, new, name):
        app = self.app
        self.before = {k: self.set_now(k) for k in new}
        for k, v in new.items():
            app.var(k).set(v)
        self.undo_btn.grid()
        self.refresh_soon()
        app._say(T("Style: {0}. Every setting it changed can still be changed.").format(T(name)), kind="ok")

    def undo(self):
        if self.before:
            for k, v in self.before.items():
                self.app.var(k).set(v)
            self.before = None
            self.undo_btn.grid_remove()
            self.refresh_soon()


def both(job, new):
    """The two pictures for Compare: the chapter's first page with the settings as they are, and with these."""
    try:
        j = job()
    except Exception as e:                                        # noqa: BLE001  (a setting half typed: said in the window)
        why = str(e)
        return (lambda folder, size: why), (lambda folder, size: why)
    if j is None or isinstance(j, str):
        return None, None
    j = dict(j, start=None)

    def maker(jj):
        def make(folder, size):
            p = bf_live.make(jj, folder)
            try:
                at = next((x[0] for x in p.places if x[5] == "title"), p.first)
                return p.picture(at, min(size[0] / p.size[0], size[1] / p.size[1]) * 0.96)
            finally:
                p.close()
        return make
    return maker(j), maker(dict(j, s=dict(j["s"], **new)))


class Compare:
    """Before and after (5E, 8D): the page now and with the change, side by side; nothing changes until you say so.
    before, after: f(folder, (w, h)) -> a Pillow image or a sentence, called in a thread. "Don't show this again" is taken
    back in Settings."""

    def __init__(self, app, name, before, after, use, keep="Keep it", cancel="Don't change it", note=""):
        self.app, self.use = app, use
        s, C = shell.scaling(app), th.C
        w = self.w = tk.Toplevel(app)
        w.title("Before and after")
        w.configure(background=C["bg.surface"])
        w.transient(app)
        self.size = (int(330 * s), int(440 * s))
        tl = ttk.Label(w, text=name, style="Dialog.Title.TLabel", wraplength=2 * self.size[0], justify="left")
        tl.pack(anchor="w", padx=int(20 * s), pady=(int(16 * s), 4))
        if note:
            ttk.Label(w, text=note, style="src.CardText.TLabel", wraplength=2 * self.size[0], justify="left").pack(
                anchor="w", padx=int(20 * s), pady=(0, int(8 * s)))
        row = tk.Frame(w, background=C["bg.surface"])
        row.pack(padx=int(20 * s))
        self.cv = []
        for i, text in enumerate(("Now", "After")):
            tk.Label(row, text=text, background=C["bg.surface"], foreground=C["text.muted"], font=(th.UI, 10, "bold")).grid(
                row=0, column=i, pady=(0, 4))
            c = tk.Canvas(row, width=self.size[0], height=self.size[1], background=C["bg.surface_alt"], highlightthickness=0)
            c.grid(row=1, column=i, padx=(0, int(12 * s)) if not i else 0)
            c.create_text(self.size[0] / 2, self.size[1] / 2, text=T("Making the page..."), fill=C["text.muted"], font=(th.UI, 10))
            self.cv.append(c)
        self.off = tk.BooleanVar(value=False)
        foot = tk.Frame(w, background=C["bg.surface"])
        foot.pack(fill="x", padx=int(20 * s), pady=int(16 * s))
        ttk.Checkbutton(foot, text="Don't show this again", variable=self.off, style="src.Card.TCheckbutton").pack(side="left")
        self.keep_btn = ttk.Button(foot, text=keep, style=shell.button_style(app, "primary", C["bg.surface"]),
                                   command=lambda: self.done(True))
        self.keep_btn.pack(side="right")
        ttk.Button(foot, text=cancel, style=shell.button_style(app, "secondary", C["bg.surface"]),
                   command=lambda: self.done(False)).pack(side="right", padx=(0, int(8 * s)))
        w.protocol("WM_DELETE_WINDOW", lambda: self.done(False))
        w.bind("<Escape>", lambda e: self.done(False))
        w.bind("<Return>", lambda e: self.done(True))
        bf_i18n.translate_tree(w)
        w.update_idletasks()
        w.geometry("+%d+%d" % (app.winfo_rootx() + max(0, (app.winfo_width() - w.winfo_reqwidth()) // 2),
                               app.winfo_rooty() + max(0, (app.winfo_height() - w.winfo_reqheight()) // 4)))
        self.keep_btn.focus_set()
        self.q, self.ph, self.left = queue.Queue(), [], 2
        from PIL import Image
        self.first = Image.new("RGB", (1, 1))
        self.stopped = threading.Event()

        def work(q=self.q, size=self.size, stopped=self.stopped):
            folder = tempfile.mkdtemp(prefix="BookForge compare ")
            for i, make in enumerate((before, after)):
                try:
                    got = "" if make is None or stopped.is_set() else make(folder, size)
                except Exception as e:                            # noqa: BLE001
                    got = str(e) or type(e).__name__
                q.put((i, got))
            shutil.rmtree(folder, ignore_errors=True)
        threading.Thread(target=work, daemon=True).start()
        self._poll()

    def _poll(self):
        from PIL import ImageTk
        try:
            while True:
                i, got = self.q.get_nowait()
                self.left -= 1
                c = self.cv[i]
                c.delete("all")
                if isinstance(got, str):
                    c.create_text(self.size[0] / 2, self.size[1] / 2, text=got or T("There is no picture of this change."),
                                  width=self.size[0] - 30, justify="center", fill=th.C["text.muted"], font=(th.UI, 10))
                else:
                    if i and got.size == self.first.size and got.tobytes() == self.first.tobytes():
                        c.create_text(self.size[0] / 2, self.size[1] / 2, width=self.size[0] - 30, justify="center",
                                      text=T("This page stays the same. The change is somewhere else in the book or its files."),
                                      fill=th.C["text.muted"], font=(th.UI, 10))
                        continue
                    self.first = got if not i else self.first
                    self.ph.append(ImageTk.PhotoImage(bf_ui_live._tint(got, th.C["bg.page"]), master=c))
                    c.create_image(self.size[0] / 2, self.size[1] / 2, image=self.ph[-1])
        except queue.Empty:
            pass
        except tk.TclError:
            return
        if self.left > 0:
            self.w.after(80, self._poll)

    def done(self, use):
        self.stopped.set()
        if self.off.get():
            self.app._ui_prefs()["compare_off"] = True
            self.app._save_ui_prefs()
        try:
            self.w.destroy()
        except tk.TclError:
            pass
        if use:
            self.use()
