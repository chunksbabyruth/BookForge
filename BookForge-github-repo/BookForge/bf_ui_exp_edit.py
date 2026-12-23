"""The Book Editor in the Experimental layout (BookForge 3.0): the chapter's real pages to type on, a short toolbar with
menus, and a tray of the book's pictures. The editor itself (bf BookEditor: its text box, keys, Undo, styles) is the same
one Legacy has; this only arranges it."""
import dataclasses
import os
import sys
import time
import tkinter as tk
from tkinter import messagebox, ttk

import bf_edit
import bf_i18n
import bf_live
import bf_pictures
import bf_theme as th
import bf_ui_live
import bf_ui_shell as shell
from bf_core import Block
from bf_i18n import N_, T


class EditorPage:
    """app.exp_editor: the Book Editor's page view."""

    def __init__(self, app):
        self.app, ed = app, app.editor
        self.ed = ed
        s = self.s = shell.scaling(app)
        self.view = "beside" if app._ui_prefs().get("edit_view") == "beside" else "page"
        self.seen, self.ctx, self.first_change = None, None, None
        toolbar(self)
        paper = ed.paper
        for c in range(4):
            ed.desk.columnconfigure(c, weight=0, minsize=0)
        ed.desk.columnconfigure(0, weight=1)
        paper.grid_configure(row=0, column=0, columnspan=4, sticky="nsew", pady=0)
        paper.configure(highlightthickness=0, background=th.C["bg.surface_alt"])
        paper.columnconfigure(0, weight=0)
        paper.columnconfigure(1, weight=1)
        self.old = {o: ed.txt.cget(o) for o in ("padx", "pady", "spacing3", "yscrollcommand", "height", "font", "spacing1",
                                                "spacing2")}
        self.lp = bf_ui_live.LivePage(app, paper, self.job, view="flow", on_pick=self.pick, on_menu=self.menu, on_open=self.open,
                                      on_drop=self.drop)
        self.on = bf_ui_live.OnPage(ed, self.lp)
        self.tray = Tray(self, paper)
        self.kind = None
        self.arrange()
        self._drops()
        self._tick()

    # ---- which of the two views: typing on the page, or the text beside the page
    def text_only(self):
        """A front or back page, or a PDF kept as it is: the text box alone, as in Legacy."""
        ed = self.ed
        return ed.sec is not None or ed.cur_obj is None or self.app.book is None or bool(getattr(self.app.book, "fixed_pdf", ""))

    def arrange(self):
        ed, paper = self.ed, self.ed.paper
        kind = "text" if self.text_only() else self.view
        if kind == self.kind:
            return
        self.kind = kind
        t = ed.txt
        self.on.hide()
        if kind == "page":
            self.lp.grid(row=0, column=0, columnspan=2, sticky="nsew")
            self.on.start()
            ed.vs.grid_remove()
        else:
            if self.on.on:
                self.on.stop()
                if self.on.box is not None:
                    self.lp.cv.delete(self.on.box)
                    self.on.box = None
                ed.live_k = None
                self.on._fonts_sig = None
                t.configure(**self.old)
                for tag, kw in BOX_TAGS.items():
                    t.tag_configure(tag, **kw)
                ed.refresh()
            t.configure(padx=int(26 * self.s), pady=int(20 * self.s), yscrollcommand=ed._text_scrolled, height=20)
            if kind == "beside":
                paper.columnconfigure(0, weight=1, uniform="half")
                paper.columnconfigure(1, weight=1, uniform="half")
                t.grid(row=0, column=0, sticky="nsew", columnspan=1)
                self.lp.grid(row=0, column=1, sticky="nsew", columnspan=1)
            else:
                paper.columnconfigure(0, weight=1, uniform="")
                paper.columnconfigure(1, weight=0, uniform="")
                self.lp.grid_remove()
                t.grid(row=0, column=0, sticky="nsew", columnspan=2)
                t.configure(padx=int(56 * self.s))
        if kind == "page":
            paper.columnconfigure(0, weight=1, uniform="")
            paper.columnconfigure(1, weight=0, uniform="")
        if kind != "text":
            self.lp.request(10)
        self.tray.show_if()

    def set_view(self, view):
        self.view = view
        p = self.app._ui_prefs()
        if view == "beside":
            p["edit_view"] = "beside"
        else:
            p.pop("edit_view", None)
        self.app._save_ui_prefs()
        self.arrange()

    # ---- the pages follow the editor
    def job(self):
        app, ed = self.app, self.ed
        if self.text_only():
            return None
        n = next((i for i, c in enumerate(app.book.chapters) if c is ed.cur_obj), None)
        if n is None:
            return None
        self.seen = self.on.count()
        self.first_change = None
        blocks, lines = bf_live.lines_to_blocks(ed.read())
        gen = self.on.remember(lines)
        self.on.asked = self.seen
        s = app.collect()
        problem = app.settings_problem(s)
        if problem:
            raise ValueError(problem.splitlines()[0])
        j = bf_live.job(app.book, s, n, blocks=blocks, lines=lines, title=ed.title_var.get(), start=start_of(app, ed.cur_obj))
        j["gen"] = gen
        return j

    def _tick(self):
        try:
            if not self.lp.winfo_exists():
                return
            ed, app = self.ed, self.app
            if app.cur_page is not None and th.TABS[app.cur_page][0] == "edit" and not app._home_shown:
                self.arrange()
                if self.kind != "text":
                    ctx = (id(ed.loaded), ed.title_var.get(), app.__dict__.get("_set_n", 0), id(app.__dict__.get("exact")))
                    n = self.on.count()
                    if n != self.tray.seen:
                        self.tray.seen = n
                        self.tray.follow()
                    if ctx != self.ctx:
                        if self.ctx is None or ctx[0] != self.ctx[0]:
                            self.on.hide()
                            self.on.seen = None
                            self.tray.refresh_soon()
                            self.lp.request(10)
                        else:
                            self.lp.request(400)
                        self.ctx, self.seen = ctx, n
                    elif n != self.seen:
                        self.seen = n
                        now = time.time()
                        self.first_change = self.first_change or now
                        self.lp.request(60 if now - self.first_change > 1.6 else 380)
                        if self.kind == "page" and self.on.active:
                            self.on.follow()
                            self.on.size()
                    elif self.kind == "page" and self.on.box is not None:
                        sig = self.on._sig()
                        if self.on.active:
                            self.on.follow()
                        elif sig != self.on.seen and self.on.seen is not None and sig[1]:     # (Find & replace found something)
                            self.on.active = True
                            self.on.follow(force=True)
                            self.on.see()
                    if self.kind == "beside":
                        self._follow_text()
            self.lp.after(130, self._tick)
        except tk.TclError:
            pass

    def _follow_text(self):
        """Text beside the page: the page shows the paragraph the cursor is in."""
        ln = int(self.ed.txt.index("insert").split(".")[0])
        if ln == self.__dict__.get("_beside_ln") or self.lp.pages is None or self.lp.job is not None or self.lp.live.busy:
            return
        self._beside_ln = ln
        i = self.on.block_at(ln)
        qs = self.lp.pages.of_block(i) if i is not None else []
        if qs:
            self.lp.show_page(qs[0][0], self.lp.pages.size[1] - qs[0][2] - qs[0][4])

    # ---- the mouse on the page
    def pick(self, what, got):
        if what in ("title", "front"):
            self.on.hide()
            self.ed.title_entry.focus_set()
            self.ed.title_entry.selection_range(0, "end")
        elif what == "pic":
            self.on.hide()
            ln = self.on.line_of(got[1][6])
            if ln:
                self.ed.txt.mark_set("insert", f"{ln}.0")
            self.lp.pick(got)
            self.lp._say(T("Drag it to move it. Double-click or right-click it for its settings."))
        elif self.kind == "beside":
            ln = self.on.line_of(got[1][6]) if got[1] is not None else None
            if ln:
                self._beside_ln = ln
                self.ed.txt.mark_set("insert", f"{ln}.0")
                self.ed.txt.see(f"{ln}.0")
                self.ed.txt.focus_set()
        elif got[1] is not None and got[1][6] is not None:
            self.lp.pick(None)
            self.on.click(got)
        else:
            self.on.hide()
            self.lp.pick(None)

    def _pic_line(self, got):
        ln = self.on.line_of(got[1][6]) if got[0] == "pic" and got[1] is not None else None
        return ln if ln and self.ed._picture_line(ln) else None

    def open(self, what, got):
        ln = self._pic_line(got)
        if ln:
            self.ed.picture_settings(ln)

    def menu(self, e, what, got):
        import bf_ui_pictures
        ln = self._pic_line(got)
        if ln:
            self.lp.pick(got)
            self.ed.txt.mark_set("insert", f"{ln}.0")
            bf_ui_pictures.picture_menu(self.ed, ln, e)
        elif what in ("text", "head") and self.kind == "page" and self.on.click(got):
            text_menu(self, e)

    # ---- moving and adding pictures
    def drop(self, source, spot):
        """A picture let go on the page: it goes there, and what happened is said (3.0.1). One behind or in front of the text is
        put exactly there; one beside the text takes the side it was let go on, one in the text left, middle or right; one
        that has a place of its own (at the top of the chapter, at its end, on the page before it) prints in the text now."""
        import bf_ui_pictures
        ed, lp = self.ed, self.lp
        kind, what = source
        spot = dict({"align": "", "left": spot["x"], "up": spot["y"], "top": spot["before"], "starts": spot["before"]}, **spot)
        q = key = ln = None
        if kind == "page":
            ln = self.on.line_of(what)
            found = ed._picture_line(ln) if ln else None
            if not found:
                return False
            key, block = found
            q = next((q for q in lp.pages.of_block(what) if q[5] == "pic"), None)
        else:
            block = dataclasses.replace(what)
        place, look, before = block.img_place, dict(block.look or {}), spot["before"]
        new, put_in = block, False
        if place == "frame" and kind == "page":
            lp.tell(T("A frame goes round the pages, so it can't be moved. Double-click it for its settings."))
            return False
        if place in ("opening", "tail", "facing", "frame"):
            if q is not None and q[0] == spot["page"] and lp.inside(q, spot) and place != "facing":
                lp.tell(T("It is there already. The line shows where it goes: between two paragraphs."))
                return False
            new, put_in = bf_ui_pictures.with_type(block, ""), kind == "page"
        if new.img_place in ("behind", "front"):
            look.update(x=round(min(95.0, max(0.0, spot["left"])), 1), y=round(min(95.0, max(0.0, spot["up"])), 1))
            new = dataclasses.replace(new, look=bf_pictures.clean_look(look, place))
            if q is not None and q[0] == spot["page"]:
                ed.change_picture(key, new)
                lp.tell(T("Moved. Undo puts it back."))
                return True
            before = spot["starts"]                              # (another page: with what starts there)
        elif new.img_place in ("beside", "shape"):
            now = bf_pictures.look(block, "side")
            if now in ("outside", "inside"):
                now = "right" if (spot["page"] % 2 == 1) == (now == "outside") else "left"
            if now != spot["side"]:
                new = dataclasses.replace(new, look=bf_pictures.clean_look(dict(look, side=spot["side"]), place))
        elif new.img_place == "half":
            at = "top" if spot["y"] < 50 else "bottom"
            if at != bf_pictures.look(block, "at"):
                new = dataclasses.replace(new, look=bf_pictures.clean_look(dict(look, at=at), place))
            if q is not None and q[0] == spot["page"] and new is block:
                lp.tell(T("It is there already. The line shows where it goes: between two paragraphs."))
                return False
            before = spot["top"] if at == "top" else spot["starts"]      # (with the first words of that page)
        elif new.img_place in ("", "ornament") and spot["align"] and spot["align"] != (new.align or "center"):
            new = dataclasses.replace(new, align="" if spot["align"] == "center" else spot["align"])
        if not self.put(new, before, frm=ln):
            lp.tell(T("It is there already. The line shows where it goes: between two paragraphs."))
            return False
        if kind != "page":
            lp.tell(T("The picture is here too now. Undo takes it out again."))
        elif put_in:
            lp.tell(T("It prints in the text now, where you let it go. Undo puts it back."))
        elif new.img_place in ("page", "full", "spread", "half"):
            lp.tell(T("Moved in the text. This type takes the next page it fits on, so it may look the same."))
        else:
            lp.tell(T("Moved. Undo puts it back."))
        return True

    def put(self, block, before, frm=None):
        """The picture into the text before a paragraph shown on the page (frm: the line it stood on until now)."""
        ed, on = self.ed, self.on
        n = on.marks.get(on.shown, 0)
        at = on.line_of(before) if before < n else int(ed.txt.index("end-1c").split(".")[0]) + 1
        if at is None:
            return False
        ed._snap(force=True)
        paras = ed.read()
        moved = None
        if frm is not None:
            moved = next((p for p in paras if p.line == frm and p.style == "image"), None)
            if moved is None or at in (frm, frm + 1) and block is moved.block:
                return False
            paras.remove(moved)
        p = dataclasses.replace(moved, block=block, align=block.align) if moved is not None else \
            bf_edit.Para("image", [(bf_edit.picture_label(block), {})], align=block.align, block=block)
        p.line = 0
        i = next((i for i, q in enumerate(paras) if q.line >= at), len(paras))
        paras.insert(i, p)
        ed._load(paras)
        ed.dirty = True
        self.app.unsaved = True
        ln = next((x for x in range(1, len(paras) + 2) if ed._is_pic_line(x) and ed._picture_line(x)[1] is block), 1)
        ed.txt.mark_set("insert", f"{ln}.0")
        ed._update_info()
        self.lp.request(10)
        self.tray.refresh_soon()
        return True

    def _drops(self):
        """Picture files can be dropped on the page (where tkdnd is there)."""
        if not self.app.dnd:
            return
        cv = self.lp.cv
        try:
            cv.drop_target_register("DND_Files")
            cv.dnd_bind("<<DropPosition>>", lambda e: (self.lp.drag_over(e.x_root, e.y_root), e.action)[1])
            cv.dnd_bind("<<DropLeave>>", lambda e: (self.lp.drag_end(0, 0), e.action)[1])
            cv.dnd_bind("<<Drop>>", self._files)
        except (tk.TclError, AttributeError):
            pass

    def _files(self, e):
        spot = self.lp.drag_end(e.x_root, e.y_root)
        if spot is not None:
            for path in reversed([p for p in self.app.tk.splitlist(e.data) if os.path.isfile(p)]):
                self.add_file(path, spot["before"])
        return getattr(e, "action", "copy")

    def add_file(self, path, before):
        try:
            data, name = bf_pictures.read_picture(path)
        except ValueError as e:
            messagebox.showerror("Insert picture", f"That picture can't be used: {e}.")
            return False
        return self.put(Block("image", image=data, image_name=name), before)


BOX_TAGS = {"st|para": dict(lmargin1=0, lmargin2=0), "st|quote": dict(lmargin1=36, lmargin2=36, rmargin=36),
            "st|item": dict(lmargin1=18, lmargin2=34, rmargin=0), "st|verse": dict(lmargin1=30, lmargin2=30, rmargin=0),
            "st|anote": dict(lmargin1=24, lmargin2=24, rmargin=0),
            "pb|1": dict(spacing1=14, relief="groove", borderwidth=1),
            **{f"in|{n}": dict(lmargin1=24 * n, lmargin2=24 * n) for n in range(1, 9)},
            **{f"sp|{v}": dict(spacing1=int(v)) for v in ("6", "12", "18", "24", "36")}}


def start_of(app, ch):
    """(page, number printed there) of a chapter in the last exact preview, or None (its number is then its own count)."""
    ex = app.__dict__.get("exact")
    if not ex:
        return None
    page = dict(ex.get("chapter_pages") or []).get(id(ch))
    return (page, (ex.get("toc_labels") or {}).get(ch.uid, "")) if page else None


# ---------------------------------------------------------------- the toolbar
def toolbar(view):
    """One short row: the paragraph's style, bold / italic / underline, three menus, Undo and Redo; Find, the pictures and the
    view on the right. The two rows of 2.5 are put aside (their buttons still work: the menus use the same functions)."""
    ed, app = view.ed, view.app
    C, s = th.C, view.s
    for bar in ed._bar_frames:
        bar.grid_remove()
    cb = ed.card.body
    bar = view.bar = ttk.Frame(cb, style=app.S("Card.TFrame") if app.k == "edit" else "edit.Card.TFrame")
    bar.grid(row=0, column=0, sticky="we", padx=2)
    ink = C["text.primary"]

    def mbutton(var=None, text=None, width=None):
        b = ttk.Button(bar, style="Tool.TButton", compound="right", image=shell.icon("down", int(11 * s), C["text.muted"]))
        if text:
            b.configure(text=text)
        if width:
            b.configure(width=width)
        b.pack(side="left", padx=(0, 4))
        return b

    def tool(ic, fn, tip, side="left"):
        b = ttk.Button(bar, style="Icon.Tool.TButton", image=shell.icon(ic, int(15 * s), ink), command=fn)
        b.pack(side=side, padx=(0, 3))
        shell.Tip(b, lambda t=tip: T(t))
        return b

    def pop(b, fill):
        m = tk.Menu(app, tearoff=0)
        fill(m)
        bf_i18n.translate_tree(m)
        view.menu_now = m
        try:
            m.tk_popup(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height() + 2)
        finally:
            m.grab_release()
    st = view.style_btn = mbutton(width=16)
    st.configure(command=lambda: pop(st, lambda m: styles(ed, m)))
    ed.style_var.trace_add("write", lambda *a: _set(st, T(ed.style_var.get())))
    _set(st, T(ed.style_var.get() or "Normal text"))
    tool("bold", lambda: ed.toggle("b"), "Bold (Ctrl+B)")
    tool("italic", lambda: ed.toggle("i"), "Italic (Ctrl+I)")
    tool("underline", lambda: ed.toggle("u"), "Underline (Ctrl+U)")
    a = view.text_btn = mbutton(text="Text")
    a.configure(command=lambda: pop(a, lambda m: letters(ed, m)))
    p = view.para_btn = mbutton(text="Paragraph")
    p.configure(command=lambda: pop(p, lambda m: paragraph(ed, m)))
    i = view.insert_btn = mbutton(text="Insert")
    i.configure(command=lambda: pop(i, lambda m: inserts(ed, m)))
    tool("undo", ed.undo, "Undo (Ctrl+Z)")
    tool("redo", ed.redo, "Redo (Ctrl+Y)")
    tool("search", ed.find_window, "Find & replace (Ctrl+F)", side="right")       # (left to right, at the right-hand edge)
    view.tray_btn = tool("image", lambda: view.tray.toggle(), "Pictures in this book", side="right")
    v = view.view_btn = mbutton(text="View")
    v.pack_configure(side="right", padx=(4, 0))
    v.configure(command=lambda: pop(v, lambda m: views(view, m)))
    view.lay = ed._flow(bar, s)                    # (a narrow window: on two rows - none is cut off)


def _set(b, text):
    try:
        b.configure(text=text)
    except tk.TclError:
        pass


def english(choices):
    """A dropdown's choices as the program knows them (bf_i18n.Choices)."""
    return [choices.to_val.get(v, v) for v in choices.cb.tk.splitlist(choices.cb.cget("values"))]


def styles(ed, m):
    var = tk.StringVar(value=ed.style_var.get())
    m._var = var
    names = {v: k for k, v in bf_edit.STYLE_NAMES.items()}
    for name in english(ed.style_choices):
        m.add_radiobutton(label=T(name), value=name, variable=var, command=lambda n=name: ed.set_style(names.get(n, "para")))


def letters(ed, m):
    for label, flag in (("Strikethrough", "s"), ("Superscript", "sup"), ("Subscript", "sub")):
        m.add_command(label=label, command=lambda f=flag: ed.toggle(f))
    m.add_separator()
    f = tk.Menu(m, tearoff=0)
    for i, name in enumerate(english(ed.font_choices)):
        f.add_command(label=T(name), columnbreak=bool(i and i % 28 == 0),
                      command=lambda n=name: ed.set_value("ff|", "" if n.startswith("(") else n))
    m.add_cascade(label="Font", menu=f)
    z = tk.Menu(m, tearoff=0)
    for size in ed.SIZES:
        z.add_command(label=T(size), command=lambda n=size: ed.set_value("fs|", "" if n.startswith("(") else n))
    m.add_cascade(label="Size (points)", menu=z)
    m.add_command(label="Text colour", command=ed.pick_color)
    m.add_separator()
    m.add_command(label="Clear character formatting", command=ed.clear_format)


def paragraph(ed, m):
    for label, al in (("Align left", "left"), ("Centre", "center"), ("Align right", "right"), ("Justify", "justify"),
                      ("Alignment of the paragraph style", "")):
        m.add_command(label=label, command=lambda a=al: ed.set_line("al|", a))
    m.add_separator()
    m.add_command(label="Indent −", command=lambda: ed.indent(-1))
    m.add_command(label="Indent +", command=lambda: ed.indent(1))
    sp = tk.Menu(m, tearoff=0)
    for v in ed.SPACES:
        sp.add_command(label=v, command=lambda v=v: ed.set_line("sp|", "" if v == "0" else v))
    m.add_cascade(label="Space above", menu=sp)
    m.add_separator()
    m.add_command(label="New page before", command=ed.toggle_page_before)


def inserts(ed, m):
    m.add_command(label="Insert picture...", command=ed.insert_picture)
    m.add_command(label="Section break", command=ed.insert_break)
    m.add_command(label="Line break", command=ed.insert_linebreak)


def views(view, m):
    var = tk.StringVar(value=view.view)
    m._var = var
    m.add_radiobutton(label="Type on the page", value="page", variable=var, command=lambda: view.set_view("page"))
    m.add_radiobutton(label="Text on the left, page on the right", value="beside", variable=var,
                      command=lambda: view.set_view("beside"))


def text_menu(view, e):
    ed = view.ed
    m = tk.Menu(view.app, tearoff=0)
    m.add_command(label="Bold", command=lambda: ed.toggle("b"))
    m.add_command(label="Italic", command=lambda: ed.toggle("i"))
    m.add_separator()
    inserts(ed, m)
    m.add_separator()
    paragraph(ed, m)
    bf_i18n.translate_tree(m)
    view.menu_now = m
    try:
        m.tk_popup(e.x_root, e.y_root)
    finally:
        m.grab_release()


# ---------------------------------------------------------------- the tray of pictures
class Tray:
    """Every picture in the book in a strip beside the page: click one to go to it, drag one onto the page to use it there."""

    def __init__(self, view, master):
        self.view, self.app, self.ed = view, view.app, view.ed
        C, s = th.C, view.s
        self.f = tk.Frame(master, background=C["bg.surface"], width=int(118 * s))
        self.f.grid_propagate(False)
        self.f.rowconfigure(1, weight=1)
        self.f.columnconfigure(0, weight=1)
        tk.Label(self.f, text="Pictures", background=C["bg.surface"], foreground=C["text.muted"], font=(th.UI, 9, "bold")).grid(
            row=0, column=0, sticky="w", padx=int(8 * s), pady=(int(6 * s), 0))
        self.cv = tk.Canvas(self.f, background=C["bg.surface"], highlightthickness=0)
        self.cv.grid(row=1, column=0, sticky="nsew")
        self.vsb = ttk.Scrollbar(self.f, orient="vertical", command=self.cv.yview, style="Bf.Vertical.TScrollbar")
        self.cv.configure(yscrollcommand=self._scroll)
        ttk.Button(self.f, text="Add...", style=shell.button_style(self.app, "secondary", C["bg.surface"], small=True),
                   command=self.ed.insert_picture).grid(row=2, column=0, columnspan=2, sticky="we", padx=int(6 * s), pady=int(6 * s))
        self.cv.bind("<Button-1>", self._down)
        self.cv.bind("<B1-Motion>", self._drag)
        self.cv.bind("<ButtonRelease-1>", self._up)
        self.cv.bind("<Double-Button-1>", self.open)
        for ev in ("<Button-3>",) + (("<Button-2>", "<Control-Button-1>") if sys.platform == "darwin" else ()):
            self.cv.bind(ev, lambda e: self.open(e, menu=True))
        self.cv.bf_wheel = lambda d: self.cv.yview_scroll(-1 if d > 0 else 1, "units")
        self.thumbs, self.items, self.job, self.press, self.seen = {}, [], None, None, None
        self.want = self.app._ui_prefs().get("tray")             # None: shown while the book has pictures

    def _scroll(self, a, b):
        self.vsb.set(a, b)
        if float(a) <= 0 and float(b) >= 1:
            self.vsb.grid_remove()
        else:
            self.vsb.grid(row=1, column=1, sticky="ns")

    def pictures(self):
        """[(chapter place, block, its key in the text or None)], in the book's order."""
        app, ed, out = self.app, self.ed, []
        if app.book is None:
            return out
        for n, ch in enumerate(app.book.chapters):
            if ch is ed.cur_obj and ed.loaded is ch:
                out += [(n, ed.images[k], k) for _i, k in ed._pics()]
            else:
                out += [(n, b, None) for b in ch.blocks if b.kind == "image" and b.image]
        return out

    def show_if(self):
        shown = self.view.kind != "text" and (bool(self.pictures()) if self.want is None else bool(self.want))
        if shown:
            self.f.grid(row=0, column=2, sticky="ns")
        else:
            self.f.grid_remove()
        return shown

    def toggle(self):
        self.want = not bool(self.f.winfo_manager())
        self.app._ui_prefs()["tray"] = self.want
        self.app._save_ui_prefs()
        if self.show_if():
            self.refresh_soon()

    def follow(self):
        """(3.0.1) The text changed (Undo, a picture put in, taken out or replaced): the strip shows the pictures there are now."""
        if [(it[4], id(it[3].image)) for it in self.items] != [(k, id(b.image)) for _n, b, k in self.pictures()]:
            self.refresh_soon()

    def refresh_soon(self):
        if self.job is None:
            self.job = self.view.lp.after(250, self._refresh)

    def _refresh(self):
        self.job = None
        try:
            if self.show_if():
                self.draw()
        except tk.TclError:
            pass

    def draw(self):
        from PIL import ImageTk
        cv, C, s = self.cv, th.C, self.view.s
        cv.delete("all")
        self.items = []
        y, w = int(6 * s), int(96 * s)
        last = None
        for n, b, key in self.pictures():
            if n != last:
                last = n
                here = self.app.book.chapters[n] is self.ed.cur_obj
                name = self.app.book.chapters[n].title or self.app.book.chapters[n].label or "-"
                t = cv.create_text(int(8 * s), y + 2, anchor="nw", width=w, text=shell.fit_text(self.app, name, shell.ui(10), w),
                                   font=(th.UI, 8), fill=C["accent.primary"] if here else C["text.muted"])
                y = cv.bbox(t)[3] + int(4 * s)
            sig = (id(b.image), len(b.image or b""))
            if sig not in self.thumbs:
                im = bf_pictures.thumbnail(b.image, w, int(80 * s))
                self.thumbs[sig] = ImageTk.PhotoImage(im, master=cv) if im is not None else shell.icon("image", int(40 * s), C["text.muted"])
            ph = self.thumbs[sig]
            cv.create_image(int(8 * s), y, image=ph, anchor="nw")
            self.items.append((y, y + ph.height(), n, b, key))
            y += ph.height() + int(9 * s)
        if not self.items:
            cv.create_text(int(8 * s), y, anchor="nw", width=w, font=(th.UI, 9), fill=C["text.muted"],
                           text=T("No pictures yet. Add one, or drop a picture file on the page."))
            y += int(80 * s)
        cv.configure(scrollregion=(0, 0, int(110 * s), y))

    def _at(self, e):
        y = self.cv.canvasy(e.y)
        return next((it for it in self.items if it[0] <= y <= it[1]), None)

    def _down(self, e):
        self.press = (e.x_root, e.y_root, self._at(e), False)

    def _drag(self, e):
        if self.press is None or self.press[2] is None:
            return
        x, y, it, moving = self.press
        if not moving and abs(e.x_root - x) + abs(e.y_root - y) < 7:
            return
        if not moving:
            self._hold(it)
        self.press = (x, y, it, True)
        self.cv.configure(cursor="fleur")
        self.view.lp.drag_over(e.x_root, e.y_root)

    def _up(self, e):
        press, self.press = self.press, None
        self.cv.configure(cursor="")
        if press is None or press[2] is None:
            return
        _x, _y, it, moving = press
        if moving:
            spot = self.view.lp.drag_end(e.x_root, e.y_root)
            if spot is not None:
                self.view.drop(("tray", it[3]), spot)
            else:
                self.view.lp.tell(T("Let it go on a page to move it."))
            return
        self.go(it)

    def _hold(self, it):
        """(3.0.1) The picture goes along under the mouse, as big as it prints."""
        lp, b = self.view.lp, it[3]
        im = bf_pictures.thumbnail(b.image, 400, 400)
        w, h = im.size if im is not None else (90, 60)
        try:
            s, (pw, ph) = lp.pages.job["s"], lp.pages.size
            fw = pw - 72 * (float(s["margin_inner"]) + float(s["margin_outer"]))
            fh = ph - 72 * (float(s["margin_top"]) + float(s["margin_bottom"]))
            place = "" if b.img_place in ("opening", "tail", "facing", "frame") else b.img_place
            w, h = (v * lp.scale for v in bf_pictures.natural_box(dataclasses.replace(b, img_place=place), w, h, fw, fh, pw, ph))
        except (AttributeError, KeyError, ValueError):           # (no pages now)
            place = ""
        lp.hold(place, w, h, im=im)

    def open(self, e, menu=False):
        """(3.0.1) A double-click: the picture's settings. A right click: its menu. (Also for one that is hard to get at on the
        page: behind the text, or a frame.)"""
        it, self.press = self._at(e), None
        if it is not None:
            ln = self.go(it)
            if ln is not None and menu:
                import bf_ui_pictures
                bf_ui_pictures.picture_menu(self.ed, ln, e)
            elif ln is not None:
                self.ed.picture_settings(ln)
        return "break"

    def go(self, it):
        """Show where the picture is in the book. Returns its line in the text, or None."""
        n, b, key = it[2:]
        ed, view = self.ed, self.view
        if self.app.book.chapters[n] is not ed.cur_obj or ed.sec is not None:
            i = next((i for i, c in enumerate(ed.chapters()) if c is self.app.book.chapters[n]), None)
            if i is None:
                return
            ed.select(i)
            key = next((k for _i, k in ed._pics() if ed.images[k].image is b.image), None)
        ln = ed.picture_line_of(key) if key is not None else None
        if ln is None:                                           # (3.0.1: the strip is a moment behind the text)
            now = [k for _i, k in ed._pics() if ed.images[k].image is b.image]
            ln = ed.picture_line_of(now[0]) if now else None
        if ln is None:
            return None
        ed.txt.mark_set("insert", f"{ln}.0")
        ed.txt.see(f"{ln}.0")

        def show(tries=40):
            lp = view.lp
            if (lp.pages is None or lp.job is not None or lp.live.busy or lp.pages.job["uid"] != ed.cur_obj.uid) and tries:
                lp.after(100, lambda: show(tries - 1))
                return
            i = view.on.block_at(ln)
            q = next((q for q in lp.pages.of_block(i) if q[5] == "pic"), None) if lp.pages is not None and i is not None else None
            if q is not None:
                lp.show_page(q[0], lp.pages.size[1] - q[2] - q[4])
                lp.pick(("pic", q, q[0], 0, 0))
        show()
        return ln
