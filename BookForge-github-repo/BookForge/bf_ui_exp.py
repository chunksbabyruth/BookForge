"""The Experimental layout (BookForge 3.0): the same app, book, settings and page maker as Legacy, arranged more simply.

    layout(app) / set_layout(app, name)   "legacy" (as 2.5.0) or "experimental"; kept in ui.json ("layout"), never in
                                          the book, a project, a preset or the settings
    arrange(app)                          called once App._ui has made the window: rearranges what is there and adds the
                                          new parts. Legacy never comes here, so its window is the one 2.5.0 made
    first_launch(app)                     the pop-up that offers the new layout, once for each release that asks for it

Nothing is taken away: a part that is put aside here (the row of steps, some top bar buttons) is still the same widget
doing its work out of sight, and what it did has another place (the side list, the menu)."""
import hashlib
import json
import os
import queue
import threading
import tkinter as tk
from tkinter import ttk

import bf_i18n
import bf_theme as th
import bf_ui_shell as shell
from bf_i18n import N_, T

LAYOUTS = [("experimental", N_("Experimental layout (new)")), ("legacy", N_("Legacy layout (as in 2.5)"))]
NOTICE = "3.0"                                   # the release the pop-up is for (ui.json "layout_notice")
ISSUES = "https://github.com/chunksbabyruth/BookForge/issues"


def layout(app):
    return "experimental" if app._ui_prefs().get("layout") == "experimental" else "legacy"


def on(app):
    return bool(app.__dict__.get("_exp"))


def set_layout(app, name, parent=None):
    """Change the layout now, keeping everything (App._rebuild makes the window again, as for light and dark).
    False: BookForge is busy, so nothing was changed (the reason is said)."""
    name = "experimental" if name == "experimental" else "legacy"
    if name == layout(app) and on(app) == (name == "experimental"):
        return True
    if app.busy:
        from tkinter import messagebox
        messagebox.showinfo("Layout", "BookForge is still working. The layout can be changed when it has finished.",
                            parent=parent or app)
        return False
    import bf_ui_exp_looks as looks
    had = looks.look(app)
    app._ui_prefs()["layout"] = name
    app._save_ui_prefs()
    now = looks.dark(app)                        # (a look is only for the Experimental layout: Legacy has its own colours)
    app._rebuild(dark=now if now is not None else looks.own_dark(app) if had else app.dark)
    return True


def settings(app, w, lo):
    """Settings: the looks, and the before-and-after pop-up again."""
    import bf_ui_exp_looks as looks
    S = app.S
    ttk.Label(lo, text="Look", style=S("Card.TLabel"), font=th.semi(11)).grid(row=3, column=0, columnspan=2, sticky="w", pady=(12, 4))
    f = ttk.Frame(lo, style=S("Card.TFrame"))
    f.grid(row=4, column=0, columnspan=2, sticky="we")
    var = tk.StringVar(value=looks.look(app))

    def chosen():
        key = var.get()
        if app.busy:
            looks.set_look(app, key, parent=w)
            var.set(looks.look(app))
            return
        w.destroy()
        if looks.set_look(app, key):
            app.after_idle(app.settings_window)
    for i, (key, name, *_x) in enumerate(looks.LOOKS):
        ttk.Radiobutton(f, text=name, value=key, variable=var, style=S("Card.TRadiobutton"), command=chosen).grid(
            row=i // 2, column=i % 2, sticky="w", padx=(0, 14), pady=2)
    show = tk.BooleanVar(value=not app._ui_prefs().get("compare_off"))

    def again():
        if show.get():
            app._ui_prefs().pop("compare_off", None)
        else:
            app._ui_prefs()["compare_off"] = True
        app._save_ui_prefs()
    ttk.Checkbutton(lo, text="Show before and after when a style or a fix is chosen", variable=show, command=again,
                    style=S("Card.TCheckbutton")).grid(row=5, column=0, columnspan=2, sticky="w", pady=(10, 0))
    app._exp_settings_vars = (var, show)


# ---------------------------------------------------------------- the frame of the window
def arrange(app):
    C, s = th.C, shell.scaling(app)
    app._exp = True
    head = C["bg.head"]
    app.shelf.pack_forget()                      # (the steps are in the side list; this one still knows where you are)
    top, brand, acts, card = app._head_parts
    top.configure(height=int(56 * s))
    brand.pack_configure(padx=(int(16 * s), 0))
    icon, words = brand.winfo_children()[:2]
    icon.configure(image=shell.icon("book", int(26 * s), C["accent.primary"]))
    icon.pack_configure(padx=(0, int(8 * s)))
    words.winfo_children()[1].pack_forget()      # (the line under the name: in About)
    acts.pack_configure(padx=(0, int(14 * s)))
    save = app.head_btns[2]
    for b in app.head_btns + [app.dark_btn, app.update_btn]:
        b.pack_forget()
    app.exp_search = Search(app, acts)
    app.exp_search.box.pack(side="left", padx=(0, int(10 * s)))
    app.exp_health = shell.Tag(acts, T("Check the book"), bg=head, icon_name="check", command=lambda: open_health(app))
    app.exp_health.pack(side="left", padx=(0, int(8 * s)))
    save.pack(side="left", padx=(0, int(8 * s)))
    app.exp_menu_btn = ttk.Button(acts, text="Menu", style="Header.TButton", command=lambda: menu(app))
    app.exp_menu_btn.pack(side="left")
    app.log_btn.pack_forget()                    # (the log: in the menu)
    side_steps(app)
    for page in app.pages + [app.home_page]:
        slim_heading(app, page)
    Shelf(app)
    import bf_ui_exp_design
    import bf_ui_exp_chap
    import bf_ui_exp_check
    import bf_ui_exp_edit
    import bf_ui_exp_print
    app.exp_editor = bf_ui_exp_edit.EditorPage(app)
    app.exp_design = bf_ui_exp_design.DesignPage(app)
    app.exp_print = bf_ui_exp_print.Questions(app)
    app.exp_cards = bf_ui_exp_chap.Cards(app)
    app.exp_check = bf_ui_exp_check.Health(app)


def slim_heading(app, page):
    """A step's heading in one line: its name, and what it had on the right."""
    s = shell.scaling(app)
    ttk.Style(app).configure("Slim.Stage.Title.TLabel", font=shell.display(19))
    for w in page.head.winfo_children():
        if isinstance(w, tk.Canvas):
            w.grid_remove()
    page.title.configure(style="Slim.Stage.Title.TLabel")
    page.subtitle.grid_remove()
    page.head.grid_configure(pady=(int(8 * s), int(6 * s)))


def side_steps(app):
    """The side list's rows: Home, the seven steps, and the open step's sections under it."""
    nav = app.nav
    app.side_label.configure(text="STEPS")
    nav.row_h = int(38 * shell.scaling(app))


def side_rows(app, where, secs):
    """(rows, levels, the open row's place) for App._side_refresh."""
    rows, levels, active = [("home", N_("Home"), "home")], [0], 0
    if where == "home":
        rows += [(k, t, ic) for k, t, ic, _x in secs]
        levels += [1] * len(secs)
    for i, (key, label, _c) in enumerate(th.TABS):
        rows.append((key, label, app.STAGE_INFO[key][2]))
        levels.append(0)
        if key == where:
            active = len(rows) - 1
            rows += [(k, t, ic) for k, t, ic, _x in secs]
            levels += [1] * len(secs)
    return rows, levels, active


def pick_row(app, key):
    """A click on one of the steps in the side list. True: dealt with."""
    keys = [k for k, _l, _c in th.TABS]
    if key in keys and app._side_where() != key:
        app.shelf.select(keys.index(key))
        return True
    return False


def menu(app):
    """Everything the 2.5 top bar and its menus had."""
    m = tk.Menu(app, tearoff=0)
    m.add_command(label="New book", command=app.new_book)
    m.add_command(label="Open project...", command=app.open_project_dialog)
    m.add_command(label="Save project...", command=app.save_project_dialog, accelerator="Ctrl+S")
    m.add_separator()
    m.add_command(label="Forgemaster: check and finish the book...", command=app.forgemaster)
    m.add_command(label="Book flow...", command=app.book_flow)
    m.add_command(label="Log", command=app.toggle_log)
    m.add_separator()
    m.add_command(label="Settings", command=app.settings_window)
    m.add_command(label="☀  Light mode" if app.dark else "☾  Dark mode", command=app.toggle_dark)
    m.add_command(label="Legacy layout (as in 2.5)", command=lambda: set_layout(app, "legacy"))
    m.add_separator()
    m.add_command(label="Walkthrough", command=lambda: app.start_walkthrough(restart=False))
    m.add_command(label="Help", command=app.show_help)
    m.add_command(label=app._update_label(), command=app.check_updates_window)
    bf_i18n.translate_tree(m)
    app.exp_menu = m
    b = app.exp_menu_btn
    try:
        m.tk_popup(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height() + 2)
    finally:
        m.grab_release()
    return m


def header(app):
    """Called with App._refresh_header: the menu button says when a newer BookForge was found."""
    b = app.__dict__.get("exp_menu_btn")
    if b is not None:
        try:
            b.configure(text=("★  " if getattr(app, "update_info", None) else "") + T("Menu"))
        except tk.TclError:
            pass


def open_health(app):
    app.exp_check.toggle()


# ---------------------------------------------------------------- type what you want to change
WINDOWS = [(N_("Settings & storage"), "settings_window"), (N_("Forgemaster"), "forgemaster"), (N_("Book flow"), "book_flow"),
           (N_("Help"), "show_help"), (N_("Check for updates"), "check_updates_window"),
           (N_("Fonts"), "font_manager"), (N_("Preview book"), "preview_book"), (N_("Save project..."), "save_project_dialog"),
           (N_("Open project..."), "open_project_dialog")]
SKIP = {"Canvas", "TScrollbar", "Scrollbar", "Text", "Menu", "TProgressbar"}


class Search:
    """The box at the top: type a word of what you want to change, choose, and the window goes there."""

    def __init__(self, app, master):
        self.app = app
        s = shell.scaling(app)
        self.var = tk.StringVar()
        self.box = tk.Frame(master, background=th.C["bg.head"])
        tk.Label(self.box, image=shell.icon("search", int(15 * s), th.C["text.muted"]), background=th.C["bg.head"]).pack(
            side="left", padx=(0, int(6 * s)))
        self.entry = ttk.Entry(self.box, textvariable=self.var, width=26, style="src.TEntry")
        self.entry.pack(side="left")
        self.empty = True
        self._placeholder()
        self.entry.bind("<FocusIn>", self._focus)
        self.entry.bind("<FocusOut>", lambda e: app.after(180, self._left))
        self.entry.bind("<KeyRelease>", self._typed)
        self.entry.bind("<Down>", lambda e: self._move(1))
        self.entry.bind("<Up>", lambda e: self._move(-1))
        self.entry.bind("<Return>", lambda e: self.choose())
        self.entry.bind("<Escape>", lambda e: (self.close(), self.var.set(""), app.focus_set()))
        self.pop, self.hits, self.lb = None, [], None
        app.bind_all("<Control-k>", self.focus)

    def _placeholder(self):
        self.empty = True
        self.var.set(T("Type what you want to change"))
        self.entry.configure(foreground=th.C["text.faint"])

    def _focus(self, _e=None):
        if self.empty:
            self.empty = False
            self.var.set("")
            self.entry.configure(foreground=th.C["text.primary"])

    def _left(self):
        try:
            if self.app.focus_get() is self.entry or (self.lb is not None and self.app.focus_get() is self.lb):
                return
        except (KeyError, tk.TclError):
            pass
        self.close()
        try:
            if not self.var.get().strip():
                self._placeholder()
        except tk.TclError:
            pass

    def focus(self, e=None):
        """Ctrl+K. (In a text box Ctrl+K cut the rest of the line: that isn't wanted together with this.)"""
        self.entry.focus_set()
        self._focus()
        self.entry.selection_range(0, "end")
        return "break"

    # ---- what can be found
    def index(self):
        """[(words, where, go)]: the steps, their sections, their settings (as the window words them) and the windows."""
        app, out, seen = self.app, [], set()

        def add(text, where, go):
            text = " ".join(str(text or "").split())
            if 2 < len(text) <= 90 and (text, where) not in seen:
                seen.add((text, where))
                out.append((text, where, go))
        for i, (key, label, _c) in enumerate(th.TABS):
            add(T(label), "", lambda i=i: app.shelf.select(i))
        for i, (key, label, _c) in enumerate(th.TABS):
            page = app.pages[i]
            for k, t, _ic, target in app._side_list(key):
                add(T(t), T(label), lambda i=i, k=k: self._section(i, k))
            stack = [page.inner] + ([page.side] if page.side is not None else [])
            while stack:
                w = stack.pop()
                cls = w.winfo_class()
                if cls in SKIP and not isinstance(w, shell.Panel):
                    continue
                stack += reversed(w.winfo_children())
                if cls in ("TLabel", "TCheckbutton", "TRadiobutton", "TButton"):
                    try:
                        style = str(w.cget("style"))
                        if cls == "TLabel" and "Hint" in style:
                            continue
                        add(w.cget("text"), T(label), lambda i=i, w=w: self._control(i, w))
                    except tk.TclError:
                        continue
        for text, name in WINDOWS:
            fn = getattr(app, name, None)
            if fn is not None:
                add(T(text).rstrip("."), T("Window"), fn)
        return out

    def _section(self, i, key):
        app = self.app
        app.shelf.select(i)
        app.after(250, lambda: app._side_go(key))

    def _control(self, i, w):
        """Open the step, the card it is in, and point at it."""
        app = self.app
        app.shelf.select(i)

        def show():
            try:
                card = w
                while card is not None and not isinstance(card, shell.Card):
                    card = card.master
                p = w
                while p is not None:                       # (every folded part it is in)
                    if hasattr(p, "set_open"):
                        p.set_open(True)
                    elif hasattr(p, "toggle") and getattr(p, "is_open", True) is False:
                        p.toggle()
                    p = p.master
                if th.TABS[i][0] == "lay":
                    app.exp_design.reveal(w)
                app.update_idletasks()
                page = app.pages[i]
                page._fit()
                if not w.winfo_ismapped():                 # (shown only with another choice, or in Advanced)
                    if app.experience.get() != "advanced":
                        app.experience.set("advanced")
                        app._experience_changed()
                        app.update_idletasks()
                target = w if w.winfo_ismapped() else (card or w)
                app._scroll_to(target, page)
                app.update_idletasks()
                app._flash(target)
            except tk.TclError:
                pass
        app.after(300, show)

    def find(self, q, limit=9):
        words = [w for w in q.casefold().split() if w]
        if not words:
            return []
        got = []
        for text, where, go in self.index():
            t = text.casefold()
            if all(w in t or w in where.casefold() for w in words) and any(w in t for w in words):
                rank = 0 if t.startswith(words[0]) else 1 if any(x.startswith(words[0]) for x in t.split()) else 2
                got.append((rank, len(text), len(got), text, where, go))
        return [x[3:] for x in sorted(got)[:limit]]

    # ---- the list under the box
    def _typed(self, e):
        if e.keysym in ("Up", "Down", "Return", "Escape", "Tab"):
            return
        self.show(self.find(self.var.get()))

    def show(self, hits):
        self.hits = hits
        if not self.var.get().strip():
            self.close()
            return
        C, s = th.C, shell.scaling(self.app)
        if self.pop is None:
            self.pop = p = tk.Toplevel(self.app)
            p.wm_overrideredirect(True)
            p.configure(background=C["border.strong"])
            self.lb = tk.Listbox(p, activestyle="none", relief="flat", borderwidth=0, highlightthickness=0,
                                 background=C["bg.surface"], foreground=C["text.primary"], font=(th.UI, 10),
                                 selectbackground=C["bg.selected"], selectforeground=C["text.primary"], exportselection=False)
            self.lb.pack(fill="both", expand=True, padx=1, pady=1)
            self.lb.bind("<ButtonRelease-1>", lambda e: self.choose())
            self.lb.bind("<Motion>", lambda e: self._pick(self.lb.nearest(e.y)))
        self.lb.delete(0, "end")
        for text, where, _go in hits:
            self.lb.insert("end", f"  {text}" + (f"   ·   {where}" if where else ""))
        if not hits:
            self.lb.insert("end", "  " + T("Nothing found. Try another word."))
        self.lb.configure(height=max(1, len(hits)))
        self._pick(0)
        e = self.entry
        w = max(int(420 * s), e.winfo_width())
        self.pop.update_idletasks()
        x = min(e.winfo_rootx(), self.app.winfo_rootx() + self.app.winfo_width() - w - int(8 * s))
        self.pop.geometry(f"{w}x{self.lb.winfo_reqheight() + 2}+{x}+{e.winfo_rooty() + e.winfo_height() + 3}")
        self.pop.lift()

    def _pick(self, i):
        if self.lb is not None and self.hits:
            self.lb.selection_clear(0, "end")
            self.lb.selection_set(max(0, min(i, len(self.hits) - 1)))

    def _move(self, d):
        if self.lb is not None and self.hits:
            now = self.lb.curselection()
            self._pick(((now[0] if now else -1) + d) % len(self.hits))
        return "break"

    def choose(self):
        if self.lb is None or not self.hits:
            return "break"
        now = self.lb.curselection()
        go = self.hits[now[0] if now else 0][2]
        self.close()
        self.var.set("")
        self.app.focus_set()
        self._placeholder()
        go()
        return "break"

    def close(self):
        if self.pop is not None:
            try:
                self.pop.destroy()
            except tk.TclError:
                pass
        self.pop = self.lb = None


# ---------------------------------------------------------------- the bookshelf on Home
COLORS = ("#2F5D62", "#7A3E48", "#3F4E7A", "#6B5A2E", "#4B6B3C", "#5E3F6B", "#8A5A3B", "#2E5674")


def _cache_dir(app):
    d = os.path.join(_app_dir(), "shelf")
    os.makedirs(d, exist_ok=True)
    return d


def _app_dir():
    import BookForge
    return BookForge.app_dir()


def cover_of(path, folder, w, h):
    """(cover picture, title, author) of a project: from the small copy kept beside the settings while the project hasn't
    changed since, otherwise read from the project (in a thread: a book with many pictures takes a moment)."""
    from PIL import Image
    st = os.stat(path)
    key = hashlib.sha1(f"{os.path.abspath(path)}|{st.st_mtime_ns}|{st.st_size}|2".encode("utf-8")).hexdigest()[:20]
    js, png = os.path.join(folder, key + ".json"), os.path.join(folder, key + ".png")
    if os.path.isfile(js):
        with open(js, encoding="utf-8") as f:
            d = json.load(f)
        im = Image.open(png).convert("RGB") if d.get("cover") and os.path.isfile(png) else None
        if im is not None:
            im.load()
        return im, d.get("title") or "", d.get("author") or ""
    import bf_edit
    import bf_pictures
    book, s = bf_edit.load_project(path)
    title = (s.get("title") or book.title or os.path.splitext(os.path.basename(path))[0]).strip()
    author = (s.get("author") or book.author or "").strip()
    im = None
    try:
        art = bf_pictures.cover_art(book, s, "front")
        if art:
            im = bf_pictures.thumbnail(art, w * 3, h * 3)
            im = im.convert("RGB") if im is not None else None
    except (ValueError, OSError):
        im = None
    if im is not None:
        im.save(png)
    with open(js, "w", encoding="utf-8") as f:
        json.dump({"title": title, "author": author, "cover": im is not None}, f, ensure_ascii=False)
    return im, title, author


def paint_cover(im, title, author, w, h, seed=0):
    """A book standing on the shelf: its cover picture, or a plain cloth cover with its title."""
    from PIL import Image, ImageDraw, ImageFont
    import BookForge
    k = 2
    W, H = w * k, h * k
    out = Image.new("RGB", (W, H), COLORS[seed % len(COLORS)])
    d = ImageDraw.Draw(out)
    if im is not None:
        q = max(W / im.width, H / im.height)
        big = im.resize((max(1, round(im.width * q)), max(1, round(im.height * q))), Image.LANCZOS)
        out.paste(big, ((W - big.width) // 2, (H - big.height) // 2))
    else:
        m = int(W * 0.08)
        d.rectangle([m, m, W - m, H - m], outline="#D8C48A", width=k)
        size = int(W * 0.13)
        while size > 8 * k // 2:
            font = ImageFont.truetype(BookForge._hero_font(), size)
            lines, line = [], ""
            for word in (title or "?").split():
                t = f"{line} {word}".strip()
                if line and d.textlength(t, font=font) > W - 4 * m:
                    lines.append(line)
                    line = word
                else:
                    line = t
            lines.append(line)
            if len(lines) * size * 1.2 < H * 0.55 and all(d.textlength(x, font=font) <= W - 3 * m for x in lines):
                break
            size -= k
        y = H * 0.2
        for x in lines[:6]:
            d.text((W / 2, y), x, font=font, fill="#F3E9C9", anchor="ma")
            y += size * 1.2
        if author:
            f2 = ImageFont.truetype(BookForge._hero_font(), max(7 * k, int(W * 0.075)))
            while author and d.textlength(author, font=f2) > W - 3 * m:
                author = author[:-2].rstrip() + "…" if len(author) > 3 else ""
            d.text((W / 2, H - 2.6 * m), author, font=f2, fill="#F3E9C9", anchor="ms")
    d.rectangle([0, 0, int(W * 0.035), H], fill=tuple(int(c * 0.6) for c in out.getpixel((int(W * 0.05), H // 2))))   # the hinge
    return out.resize((w, h), Image.LANCZOS)


class Shelf:
    """Home's banner becomes a shelf of your books by their covers, with a place to drop a file."""

    def __init__(self, app):
        self.app = app
        s = self.s = shell.scaling(app)
        C = th.C
        t = app.home_page.inner
        hidden = [w for w in (app.home_ov, app.home_hero) if not w.winfo_manager()]
        for w in hidden:
            w.grid()
        for c in t.grid_slaves():                         # (make room: everything one row down)
            c.grid_configure(row=int(c.grid_info()["row"]) + 1)
        for w in hidden:
            w.grid_remove()
        for c in app.home_hero.body.winfo_children():
            c.destroy()                                   # (the banner's words and picture; its panel stays)
        app.hero_art = None
        app.home_hero.grid_remove()
        self.panel = shell.Panel(t, "src.Card.TFrame", fill=C["bg.surface"], border=C["border.card"], radius=15, pad=(22, 18))
        self.panel.grid(row=0, column=0, columnspan=3, sticky="we", pady=(0, 14))
        b = self.panel.body
        b.columnconfigure(0, weight=1)
        ttk.Label(b, text="Your bookshelf", style="src.CardStrong.TLabel", font=shell.display(17)).grid(row=0, column=0, sticky="w")
        self.cv = tk.Canvas(b, background=C["bg.surface"], highlightthickness=0, height=int(210 * s), takefocus=1)
        self.cv.grid(row=1, column=0, sticky="we", pady=(int(8 * s), 0))
        self.cv.bind("<Configure>", lambda e: self.draw())
        self.cv.bind("<Button-1>", self._click)
        self.cv.bind("<Motion>", lambda e: self.cv.configure(cursor="hand2" if self._at(e.x, e.y) else ""))
        self.cv.bind("<Left>", lambda e: self._key(-1))
        self.cv.bind("<Right>", lambda e: self._key(1))
        self.cv.bind("<Return>", lambda e: self._open(self.focus))
        self.cv.bind("<FocusIn>", lambda e: self.draw())
        self.cv.bind("<FocusOut>", lambda e: self.draw())
        self.q, self.known, self.boxes, self.focus, self.busy = queue.Queue(), {}, [], 0, False
        app._drop_targets(self.panel, self.cv)
        app.exp_shelf = self
        self.refresh()

    def paths(self):
        return self.app.recent_projects()

    def refresh(self):
        """The books saved or opened lately (called whenever Home is shown)."""
        todo = [p for p in self.paths() if self._key_of(p) not in self.known]
        self.draw()
        if todo and not self.busy:
            self.busy = True
            w, h = self._size()

            def work(paths=todo, folder=_cache_dir(self.app)):
                for p in paths:
                    try:
                        got = cover_of(p, folder, w, h)
                    except Exception:                     # noqa: BLE001  (a damaged project: its name on a plain cover)
                        got = (None, os.path.splitext(os.path.basename(p))[0], "")
                    self.q.put((self._key_of(p), got))
                self.q.put(None)
            threading.Thread(target=work, daemon=True).start()
            self.app.after(120, self._poll)

    @staticmethod
    def _key_of(p):
        try:
            return p, os.path.getmtime(p)
        except OSError:
            return p, 0

    def _poll(self):
        try:
            while True:
                got = self.q.get_nowait()
                if got is None:
                    self.busy = False
                    self.draw()
                    return
                self.known[got[0]] = got[1]
        except queue.Empty:
            pass
        except tk.TclError:
            return
        try:
            self.draw()
            self.app.after(150, self._poll)
        except tk.TclError:
            pass

    def _size(self):
        return int(104 * self.s), int(150 * self.s)

    def draw(self):
        cv, C, s = self.cv, th.C, self.s
        try:
            W = cv.winfo_width()
            cv.delete("all")
        except tk.TclError:
            return
        if W < 50:
            return
        from PIL import ImageTk
        w, h = self._size()
        gap, y = int(20 * s), int(10 * s)
        self.boxes, self.imgs = [], []
        x = int(4 * s)
        # the first place: a new book (choose a file, or drop one)
        focus = shell.has_focus(cv)
        cv.create_rectangle(x, y, x + w, y + h, dash=(5, 4), outline=C["accent.primary"], width=2 if focus and self.focus == 0 else 1)
        img = shell.icon("plus", int(26 * s), C["accent.primary"])
        icon = cv.create_image(x + w / 2, y + h * 0.33, image=img)
        words = cv.create_text(x + w / 2, y + h * 0.5, text=T("Drop a book file here, or click to choose one") if self.app.dnd else
                       T("Click to choose a book file"), width=w - 12 * s, justify="center", anchor="n", font=(th.UI, 9),
                       fill=C["text.primary"])
        for up, size in ((0.32, 9), (0.32, 8), (0.28, 7)):           # (longer words in another language: higher, then smaller)
            if cv.bbox(words)[3] <= y + h - 5 * s:
                break
            cv.coords(icon, x + w / 2, y + h * up / 2)
            cv.coords(words, x + w / 2, y + h * up)
            cv.itemconfigure(words, font=(th.UI, size))
        self.boxes.append((x, y, x + w, y + h, None))
        x += w + gap
        for i, p in enumerate(self.paths()):
            if x + w > W - 4:
                break
            im, title, author = self.known.get(self._key_of(p), (None, os.path.splitext(os.path.basename(p))[0], ""))
            ph = ImageTk.PhotoImage(paint_cover(im, title, author, w, h, sum(map(ord, title))))
            self.imgs.append(ph)
            cv.create_image(x, y, image=ph, anchor="nw")
            now = getattr(self.app, "project_path", None)
            if (now and os.path.abspath(now) == os.path.abspath(p)) or (focus and self.focus == i + 1):
                cv.create_rectangle(x - 2, y - 2, x + w + 1, y + h + 1, outline=C["accent.primary"], width=2)
            cv.create_text(x + w / 2, y + h + 12 * s, text=T("Continue") if i == 0 else shell.fit_text(
                self.app, title, shell.ui(12), w + gap - 6), anchor="n", font=(th.UI, 9, "bold" if i == 0 else "normal"),
                fill=C["accent.primary"] if i == 0 else C["text.muted"])
            self.boxes.append((x, y, x + w, y + h, p))
            x += w + gap
        by = y + h + int(5 * s)
        cv.create_rectangle(0, by, W, by + int(4 * s), fill=C["border.card"], outline="")            # the shelf itself
        if len(self.boxes) == 1:
            cv.create_text(x, y + h / 2, anchor="w", width=max(80, W - x - 20), font=(th.UI, 10), fill=C["text.muted"],
                           text=T("Books you save stand here by their covers. Save one with Save and it appears."))

    def _at(self, x, y):
        return next((b for b in self.boxes if b[0] <= x <= b[2] and b[1] <= y <= b[3]), None)

    def _click(self, e):
        self.cv.focus_set()
        b = self._at(e.x, e.y)
        if b is not None:
            self._open(self.boxes.index(b))

    def _key(self, d):
        self.focus = max(0, min(len(self.boxes) - 1, self.focus + d))
        self.draw()

    def _open(self, i):
        if not 0 <= i < len(self.boxes):
            return
        p = self.boxes[i][4]
        if p is None:
            self.app.browse_source()
            return
        now = getattr(self.app, "project_path", None)
        if now and os.path.abspath(now) == os.path.abspath(p) and self.app.book is not None:
            self.app.continue_work()
        else:
            self.app.open_project(p)


# ---------------------------------------------------------------- the first launch
def first_launch(app):
    """Offer the new layout once (for each release that asks for it). Closing it without choosing changes nothing."""
    p = app._ui_prefs()
    if p.get("layout_notice") == NOTICE:
        return None
    return Notice(app)


class Notice:
    def __init__(self, app):
        self.app = app
        s = shell.scaling(app)
        C = th.C
        self.w = w = tk.Toplevel(app)
        w.title("A new layout to try")
        w.configure(background=C["bg.surface"])
        w.transient(app)
        body = tk.Frame(w, background=C["bg.surface"])
        body.pack(fill="both", expand=True, padx=int(26 * s), pady=(int(22 * s), int(6 * s)))
        ttk.Label(body, text="A new layout to try", style="Dialog.Title.TLabel").pack(anchor="w")
        for text in ("BookForge 3.0 has a new Experimental layout, made to be easier: fewer buttons, your real page in the "
                     "middle, and a search box that finds any setting.",
                     "It is an experiment. Please try it, and tell us about anything that is broken, confusing or missing on "
                     "the GitHub Issues page.",
                     "Your books, settings and projects are the same in both layouts. Change your mind whenever you like: "
                     "Settings, Layout."):
            lb = ttk.Label(body, text=text, style="src.CardText.TLabel", justify="left", wraplength=int(520 * s))
            lb.pack(anchor="w", pady=(int(10 * s), 0))
        ttk.Button(body, text="Open the Issues page", style="Tool.TButton", command=lambda: app._open_link(ISSUES)).pack(
            anchor="w", pady=(int(12 * s), 0))
        foot = tk.Frame(w, background=C["bg.surface"])
        foot.pack(side="bottom", fill="x", padx=int(26 * s), pady=int(18 * s))
        self.try_btn = ttk.Button(foot, text="Try the New Experimental Layout",
                                  style=shell.button_style(app, "primary", C["bg.surface"]), command=lambda: self.done("experimental"))
        self.keep_btn = ttk.Button(foot, text="Continue Using Legacy Mode",
                                   style=shell.button_style(app, "secondary", C["bg.surface"]), command=lambda: self.done("legacy"))
        shell.flow(foot, [self.try_btn, self.keep_btn], gap=int(10 * s), row_gap=int(8 * s), align="right")
        w.protocol("WM_DELETE_WINDOW", lambda: self.done(None))
        w.bind("<Escape>", lambda e: self.done(None))
        bf_i18n.translate_tree(w)
        w.update_idletasks()
        W, H = max(int(580 * s), w.winfo_reqwidth()), w.winfo_reqheight()
        x = app.winfo_rootx() + max(0, (app.winfo_width() - W) // 2)
        y = app.winfo_rooty() + max(0, (app.winfo_height() - H) // 3)
        w.geometry(f"{W}x{H}+{x}+{y}")
        w.resizable(False, False)
        self.try_btn.focus_set()

    def done(self, choice):
        p = self.app._ui_prefs()
        p["layout_notice"] = NOTICE
        self.app._save_ui_prefs()
        try:
            self.w.destroy()
        except tk.TclError:
            pass
        if choice is not None:
            set_layout(self.app, choice)
