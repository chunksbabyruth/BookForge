"""The page designer in the browser: the app's own designer (bf_ui_design.PageDesigner) with everything it knows - its undo, margins, single
pages and settings panel - run without a window. The few parts of the window's toolkit it uses are stood in for here by plain objects that only
remember what they were told; the page (designer.js) draws them, and sends back what was clicked or typed."""
import io
import json
import os
import sys
import types


class Ask(Exception):
    """A yes / no question the designer asks before it does something: the page asks it, and calls again with the answer."""


class TclError(Exception):
    pass


class Var:
    std = ""

    def __init__(self, master=None, value=None, **_o):
        self.v, self.told = self.std if value is None else value, []

    def get(self):
        return type(self.std)(self.v)

    def set(self, v):
        self.v = v
        for f in list(self.told):
            f()

    def trace_add(self, _mode, f):
        self.told.append(f)


class StringVar(Var):
    pass


class BooleanVar(Var):
    std = False


class W:
    """Any part of a window."""
    kind = "frame"
    n = 0

    def __init__(self, master=None, **o):
        W.n += 1
        self.id, self.master, self.kids, self.o, self.on, self.cell, self.off = W.n, master, [], o, {}, None, False
        if isinstance(master, W):
            master.kids.append(self)

    def configure(self, **o):
        self.o.update(o)

    config = configure

    def cget(self, k):
        return self.o.get(k, "")

    def grid(self, row=0, column=0, **_o):
        self.cell = [row, column]

    def destroy(self):
        if isinstance(self.master, W) and self in self.master.kids:
            self.master.kids.remove(self)

    def winfo_children(self):
        return self.kids

    def winfo_exists(self):
        return 1

    def bind(self, seq, f=None, add=None):
        self.on[seq] = f

    def state(self, spec):
        self.off = "disabled" in spec

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return lambda *a, **k: 0

    def told(self):
        """This part for the page: its kind, words, value and what is in it."""
        d = {"id": self.id, "k": self.kind}
        if self.o.get("text"):
            d["t"] = self.o["text"]
        v = self.o.get("textvariable") or self.o.get("variable")
        if v is not None:
            d["v"] = v.get()
        for a, b in (("values", "list"), ("from_", "min"), ("to", "max"), ("increment", "step"), ("value", "is")):
            if a in self.o:
                d[b] = list(self.o[a]) if a == "values" else self.o[a]
        if self.cell:
            d["cell"] = self.cell
        if self.off:
            d["off"] = True
        if self.kids:
            d["in"] = [x.told() for x in self.kids]
        return d

    def find(self, ident):
        if self.id == ident:
            return self
        return next((y for y in (x.find(ident) for x in self.kids) if y is not None), None)


def part(name):
    return type(name, (W,), {"kind": name})


class TextBox(W):
    kind = "words"
    text, caret, new = "", None, False

    def insert(self, at, s):
        i = len(self.text) if self.caret is None or at != "insert" else self.caret
        self.text = self.text[:i] + s + self.text[i:]
        self.caret, self.new = i + len(s), True

    def get(self, _a, _b=None):
        return self.text

    def edit_modified(self, v=None):
        if v is None:
            return self.new
        self.new = bool(v)
        return self.new

    def told(self):
        return dict(super().told(), v=self.text)


class Column(W):
    """The settings panel (shell.ScrollColumn)."""

    def __init__(self, master=None, **o):
        super().__init__(master, **o)
        self.inner, self.canvas = W(self), W()


class Tag(W):
    def __init__(self, master=None, text="", command=None, **o):
        super().__init__(master, text=text, command=command)


ANSWERS = []
SAID = []


def _yes(title, text, **_o):
    if ANSWERS:
        return ANSWERS.pop(0)
    raise Ask(title, text)


def _say(title, text, **_o):
    SAID.append(text)


def _module(name, **has):
    m = types.ModuleType(name)
    m.__dict__.update(has)
    sys.modules[name] = m
    return m


class _Colours(dict):
    def __missing__(self, k):
        return "#808080"


def stand_in():
    """The modules the designer asks for, before it is loaded."""
    names = {n: part(n.lower()) for n in ("Frame", "Label", "Button", "Checkbutton", "Radiobutton", "Entry", "Spinbox", "Combobox", "Canvas", "Listbox", "Menu", "Toplevel")}
    ttk = _module("tkinter.ttk", **names)
    boxes = {n: _module("tkinter." + n) for n in ("font", "colorchooser", "filedialog", "messagebox", "simpledialog")}
    boxes["font"].nametofont = boxes["font"].Font = lambda *a, **k: W()
    boxes["messagebox"].__dict__.update(askyesno=_yes, showinfo=_say, showerror=_say)
    _module("tkinter", ttk=ttk, TclError=TclError, StringVar=StringVar, BooleanVar=BooleanVar, Text=TextBox, **names, **boxes)
    _module("bf_theme", C=_Colours(), MONO="", UI="", TABS=())
    _module("bf_ui_shell", flow=lambda *a, **k: None, split_flow=lambda *a, **k: (lambda: None), ui=lambda *a, **k: None, button_style=lambda *a, **k: "", scaling=lambda a: 1.0, chars_for=lambda *a: 20,
            ScrollColumn=Column, Tag=Tag)
    _module("bf_ui_flow", flow_prefs=lambda app: app.checks())


stand_in()
import bf_core              # noqa: E402
import bf_design as bd      # noqa: E402
import bf_ui_design as ud   # noqa: E402
from bf_i18n import T       # noqa: E402

inch = 72.0
MARGINS = ("margin_inner", "margin_outer", "margin_top", "margin_bottom")


class App:
    """What the designer asks of the app's window: the settings, the book, the last preview, and where its designs go."""

    def __init__(self, s, book, last, rev, fonts, key_of, before, checks):
        self.checks = checks
        self.s, self.book, self.fonts, self._key, self._before = s, book, fonts, key_of, before
        self.new, self.want = {}, ""
        self.see(last, rev)

    def see(self, last, rev):
        last = last or {}
        self.book_rev, self.toc_labels = rev, dict(last.get("toc_labels") or {})
        self.exact = {"pdf": last.get("pdf") or "", "pages": last.get("pages") or 0, "key": last.get("settings"), "rev": last.get("rev"), "flow": last.get("flow"),
                      "anchors": dict(last.get("anchors") or {}), "changes": dict(last.get("changes") or {}), "page_info": dict(last.get("page_info") or {}),
                      "snap": json.loads(last["settings"]) if last.get("settings") else None}

    def collect(self):
        return dict(self.s)

    def _preview_key(self, s):
        return self._key(s, self.book)

    def set_design(self, key, design):
        self.book_rev = self._before({})
        self.book.designs = dict(self.book.designs or {}, **{key: design})

    def set_page_designs(self, odd, even, margins=None, chapter=None, changes=None):
        """(as BookForge.py's)"""
        self.book_rev = self._before({k: self.s[k] for k in margins or {}})
        d = dict(self.book.designs or {})
        if odd is not None:
            d["page_odd"], d["page_even"] = odd, even
        if chapter is not None:
            d["chapter"] = chapter
        if changes is not None:
            if changes:
                d["changes"] = changes
            else:
                d.pop("changes", None)
        self.book.designs = d
        self.s.update(margins or {})
        self.new.update(margins or {})

    def set_page_before(self, chapter, index, on):
        if chapter is None or not 0 <= index < len(chapter.blocks):
            return False
        self.book_rev = self._before({})
        chapter.blocks[index].page_before = bool(on)
        return True

    def panel_preview(self):
        self.want = "preview"

    def winfo_screenheight(self):
        return 900

    def __getattr__(self, name):          # (styles and the like: nothing to do)
        if name.startswith("__"):
            raise AttributeError(name)
        return lambda *a, **k: ""


class Designer(ud.PageDesigner):
    panel = 0

    # -- the window's own work isn't needed
    def fit_screen(self):
        self._cv_size = None

    def _canvas_resized(self, e):
        pass

    def draw_overlay(self):
        pass

    def _sp_draw_strip(self):
        pass

    def _size_msg(self):
        pass

    def _draw_guides(self):
        pass

    def render_soon(self, delay=120):
        self.render()

    def render(self):
        n = self.pages()
        self.page_i = max(0, min(self.page_i, n - 1))
        self.update_msg()
        if self.key == "pages" and self.tab == ud.SINGLE:
            self._sp_nav_update()

    # -- the settings panel
    def show_props(self):
        Designer.panel += 1
        super().show_props()

    def _head(self, box, text):
        part("head")(box, text=text)

    def _head_small(self, box, text):
        part("head2")(box, text=text)

    def _hint(self, box, text):
        if text:
            part("hint")(box, text=text)

    def _row(self, box, label):
        return part("row")(box, text=label)

    def _color(self, box, label, it, key, allow_none=False):
        target = self.design if it is None else it
        v = StringVar(value=target.get(key) or "")

        def typed():
            m = v.get().strip().lstrip("#")
            if len(m) == 6 and all(ch in "0123456789abcdefABCDEF" for ch in m):
                self._set(it, key, "#" + m.upper())
            elif allow_none and not m:
                self._set(it, key, "")
        v.trace_add("write", typed)
        part("colour")(self._row(box, label), textvariable=v, values=["none"] if allow_none else [])

    # -- pictures come as bytes from the page
    def add_picture(self, data=None, name=""):
        self.add(bd.new_item("picture", data=data, name=name, x=0.15, y=0.15, w=0.7, h=0.45, fit="fit"))

    def put_picture(self, data, name):
        it = self.item()
        if it is not None:
            self.snapshot()
            it["data"], it["name"] = data, name
            self.show_props()
            self.render()

    def replace_picture(self):
        self.app.want = "picture"

    def sp_copy_ask(self):
        self.app.want = "copy"

    def sp_page_before(self):
        if self._sp_paragraphs(self.sp_page):
            self.app.want = "paragraphs"
        else:
            self.msg.configure(text=T("No paragraph starts on this page (in the last preview)."))

    # -- what the page draws
    def told(self):
        W_, H_ = self.W, self.H
        num = lambda it, k: bd.num(it.get(k), -2, 3, 0)          # noqa: E731
        d = {"key": self.key, "tab": self.tab, "title": T(ud.TITLES[self.key][0]), "lead": T(ud.TITLES[self.key][1]), "w": W_, "h": H_,
             "items": [{"id": it["id"], "kind": it["kind"], "x": num(it, "x"), "y": num(it, "y"), "w": num(it, "w"), "h": num(it, "h")} for it in self.shown_items()],
             "sel": self.sel, "page_i": self.page_i, "pages": self.pages(), "msg": self.msg.cget("text"), "use": self._use_value(), "use_text": T(self._use_text()),
             "undo": len(self.undo_stack), "redo": len(self.redo_stack), "panel": self.panel, "props": [y for x in self.props.inner.kids for y in x.told().get("in", [])],
             "even": self.even_page(), "margins": [m / inch for m in self.margins]}
        if self.key == "pages":
            left, top, right, bottom = self.text_area()
            d["tabs"] = [[k, T(n)] for k, n in ud.PAGE_TABS + ((ud.SINGLE, "Single pages"),)]
            d["area"] = [left / W_, top / H_, right / W_, bottom / H_]
            d["edges"] = [] if self.tab == ud.SINGLE else ["top"] if self.tab == "chapter" else ["left", "right", "top", "bottom"]
            d["starts"] = self.look() == "chapter"
        else:
            mi, mo, mt, mb = self.margins
            d["area"], d["edges"], d["starts"] = [mi / W_, mt / H_, 1 - mo / W_, 1 - mb / H_], [], False
        if self.key == "contents":
            d["entries"] = [[e["uid"], int(e.get("level") or 0), (e.get("text") or "")[:60] or T("(no title)")] for e in self.entries if e.get("uid")]
        if self.key == "pages" and self.tab == ud.SINGLE:
            n, ex = self._sp_pages(), self._sp_ex()
            q = (self.sp_page - 1 if self.sp_page % 2 else self.sp_page + 1) if self.sp_page else 0
            d["single"] = {"page": self.sp_page or 1, "n": n, "fresh": self._sp_fresh(), "has": ex is not None, "facing": q if 1 <= q <= n else 0,
                           "filter": self.sp_filter, "filters": [[k, T(v)] for k, v in ud.SHOW_ONLY_NAMES], "strip": self.strip()}
        return d

    def strip(self):
        """The book's pages in small: each page's marks (c: its chapter's number, b: blank, f: full-page picture, w: a flow check, m: changed)."""
        ex = self._sp_ex()
        if ex is None or not ex.get("flow"):
            return []
        r, out = ex["flow"], []
        flagged = {p for c in self._sp_checks() if not c["info"] for p in c["pages"]}
        chapters, blank = {p: i + 1 for i, p in enumerate(r["chapters"])}, set(r["planned"]) | set(r["userblank"])
        for p in range(1, r["pages"] + 1):
            out.append({k: v for k, v in (("c", chapters.get(p)), ("b", p in blank), ("f", p in r["fullpage"]), ("w", p in flagged), ("m", any(self._sp_changes(p)))) if v})
        return out

    def picture(self, height, facing=False):
        """The page as it prints, as a PNG."""
        self.ph_px = int(height)
        self.pw_px = int(round(self.W * self.ph_px / self.H))
        if self.key == "pages" and self.tab == ud.SINGLE:
            if facing:
                q = self.sp_page - 1 if self.sp_page % 2 else self.sp_page + 1
                base, _l = self._sp_base_of(q)
                cw, own = self._sp_changes(q)
                img = self._sp_page_image(q, bd.with_changes(base, cw + ([own] if own else [])) if base is not None else {"bg": "", "items": []})
            else:
                img = self._sp_image()
        else:
            img = bd.page_image(self.design, self.W, self.H, self.ctx(), self.ph_px, self.page_i)
        out = io.BytesIO()
        img.convert("RGB").save(out, "PNG", compress_level=1)
        return out.getvalue()

    # -- what the page sends back
    def did(self, what, a):
        """One click, key or drag (a: its values)."""
        if what == "part":                             # a part of the settings panel
            w = self.props.inner.find(a["id"])
            if w is None:
                return
            v, f = w.o.get("textvariable") or w.o.get("variable"), w.o.get("command")
            if w.kind == "words":
                w.text, w.caret, w.new = a["v"], a.get("caret"), True
                w.on["<<Modified>>"]()
                return
            if v is not None:
                v.set(a["v"])
            if w.kind == "combobox":
                w.on["<<ComboboxSelected>>"](None)
            elif f:
                if self.text_box is not None and a.get("caret") is not None:
                    self.text_box.caret = a["caret"]
                f()
        elif what == "select":
            self.select(a)
        elif what == "place":                          # a box dragged: {id, x, y, w, h}
            it = self.item(a["id"])
            if it is not None:
                self.undo_stack.append(self._state())
                del self.undo_stack[:-ud.UNDO_MAX]
                self.redo_stack.clear()
                self._edit_key = None
                it.update({k: round(float(a[k]), 5) for k in ("x", "y", "w", "h")})
                self._geom_fields()
                self.render()
        elif what == "edge":                           # the text area's edge dragged: [edge, x, y] (parts of the page)
            edge, fx, fy = a
            self.snapshot()
            self._edit_key = None
            if self.tab == "chapter":
                self.design["text_top"] = round(max(0.0, min(1.0, fy)), 5)
            else:
                self.set_margin(self.margin_of(edge), {"left": fx * self.W, "right": (1 - fx) * self.W, "top": fy * self.H, "bottom": (1 - fy) * self.H}[edge])
            self._margin_fields()
            self.render()
        elif what == "nudge":
            self.nudge(a[:2], a[2])
        elif what == "use":
            self.use_var.set(bool(a))
            self._use_changed()
        elif what == "filter":
            self.sp_filter_var.set(T(dict(ud.SHOW_ONLY_NAMES)[a]))
            self._sp_filter_changed()
        elif what == "paragraphs":
            return [[i, words, on] for _c, i, words, on in self._sp_paragraphs(self.sp_page)]
        elif what == "page_before":
            ch, _i, _w, on = self._sp_paragraphs(self.sp_page)[a]
            if self.app.set_page_before(ch, _i, not on):
                self.msg.configure(text=T("Done: update the pages to see where they break now.") if not on else
                                   T("That paragraph no longer starts a new page: update the pages to see it."))
        elif what in ("add_text", "add_line", "add_box", "add_number", "add_list", "add_entry", "delete_item", "duplicate", "undo", "redo", "set_tab", "go_page", "sp_go",
                      "sp_step", "sp_copy_to", "sp_update", "preview_done"):
            getattr(self, what)(*([] if a is None else [a]))
        return None

    def design_bytes(self):
        """Save design...: the .bfdesign file."""
        if self.tab == ud.SINGLE:
            self._sp_commit()
        return bd.design_file({"page_odd": self.sides["odd"], "page_even": self.sides["even"], "chapter": self.sides["chapter"]},
                              {k: round(self.margins[i] / inch, 3) for i, k in enumerate(MARGINS)}, bf_core.APP_VERSION)

    def take_design(self, data, margins):
        path = "/tmp/used.bfdesign"
        with open(path, "wb") as f:
            f.write(data)
        try:
            return self.use_design_file(path, margins)
        finally:
            os.remove(path)
