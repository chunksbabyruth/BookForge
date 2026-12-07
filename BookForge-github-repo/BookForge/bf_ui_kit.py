"""BookForge reusable interface components (UI redesign, Phase 1).

Every component is a real ttk/tk widget (or a small frame of them) with the widget's own behaviour: buttons call their
command, check boxes and toggles set their variable, dropdowns store the English value while showing the interface
language (bf_i18n.Choices), every text goes through bf_i18n.T. Colours, sizes and fonts come from the design tokens
(bf_ui_tokens via bf_theme), and the styles are made again by bf_theme.apply() whenever the theme changes.

Phase 1 only provides them (see tools/ui_gallery.py); the seven steps start using them from Phase 2 on.
"""
import tkinter as tk
from tkinter import ttk

import bf_theme as th
import bf_ui_tokens as tokens
from bf_i18n import T

_IMG = {}            # PhotoImages must stay referenced while Tk uses them


def _scale(root):
    try:
        return max(1.0, float(root.tk.call("tk", "scaling")) * 72 / 96)
    except Exception:
        return 1.0


def _rounded(name, w, h, r, fill, outline=None, width=1.0, ring=None):
    """A rounded rectangle image (drawn 4x larger, then scaled down for smooth corners)."""
    from PIL import Image, ImageDraw, ImageTk
    k = 4
    im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    inset = 0
    if ring:                                     # focus ring: an outer line in the accent colour
        d.rounded_rectangle((0, 0, w * k - 1, h * k - 1), radius=(r + 1) * k, outline=ring, width=int(2 * k))
        inset = int(3 * k)
    d.rounded_rectangle((inset, inset, w * k - 1 - inset, h * k - 1 - inset), radius=r * k, fill=fill,
                        outline=outline or fill, width=max(1, int(width * k)))
    im = im.resize((w, h), Image.LANCZOS)
    ph = ImageTk.PhotoImage(im)
    _IMG[name] = ph
    return ph


def _switch(name, on, hover, disabled, focus, s):
    from PIL import Image, ImageDraw, ImageTk
    C = th.C
    w, h, k = int(36 * s), int(20 * s), 4
    im = Image.new("RGBA", ((w + 6) * k, (h + 4) * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    track = C["accent.primary"] if on else (C["bg.hover"] if hover else C["bg.input"])
    if disabled:
        track = C["bg.input_disabled"] if not on else C["accent.button_disabled"]
    edge = C["border.focus"] if focus else (C["accent.primary"] if on else C["border.strong"])
    x0, y0 = 2 * k, 2 * k
    d.rounded_rectangle((x0, y0, x0 + w * k, y0 + h * k), radius=h * k // 2, fill=track, outline=edge,
                        width=int((2 if focus else 1.4) * k))
    knob = C["text.on_accent"] if on else C["border.strong"]
    if disabled:
        knob = C["text.disabled"]
    r = (h - 6) * k // 2
    cx = x0 + (w * k - h * k // 2) if on else x0 + h * k // 2
    cy = y0 + h * k // 2
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=knob)
    im = im.resize((w + 6, h + 4), Image.LANCZOS)
    ph = ImageTk.PhotoImage(im)
    _IMG[name] = ph
    return ph


def register_styles(st, root):
    """Make every component style for the current theme (called by bf_theme.apply)."""
    C, s = th.C, _scale(root)
    mode = th.KEY        # (the theme, or the theme and a Custom set of colours: their images differ)
    tag = f"{mode}{int(s * 100)}"
    names = set(st.element_names())
    R = int(tokens.RADIUS["md"] * s)
    sz = int(48 * s)

    def elem(el, states, border, padding=None):
        if el in names:
            return
        first, rest = states[0], states[1:]
        kw = {"border": border, "sticky": "nsew"}
        if padding is not None:
            kw["padding"] = padding
        st.element_create(el, "image", first, *rest, **kw)
        names.add(el)

    # buttons: primary (filled teal) and secondary (outlined)
    for kind, fill, hov, prs, dis, fg, edge in (
            ("Primary", C["accent.button"], C["accent.button_hover"], C["accent.button_pressed"],
             C["accent.button_disabled"], C["text.on_button"], None),
            ("Secondary", C["bg.button"], C["bg.hover"], C["bg.pressed"], C["bg.input_disabled"], C["text.primary"],
             C["border.strong"])):
        el = f"Kit.{kind}.{tag}.bg"
        if el not in names:
            imgs = {state: _rounded(f"{el}.{state}", sz, sz, R, f, edge, ring=ring)
                    for state, f, ring in (("n", fill, None), ("h", hov, None), ("p", prs, None), ("d", dis, None),
                                           ("f", fill, C["border.focus"]))}
            elem(el, [imgs["n"], ("disabled", imgs["d"]), ("pressed", imgs["p"]), ("focus", imgs["f"]),
                      ("active", imgs["h"])], R + 3)
        st.layout(f"{kind}.TButton", [(el, {"sticky": "nswe", "children": [
            ("Button.padding", {"sticky": "nswe", "children": [("Button.label", {"sticky": "nswe"})]})]})])
        st.configure(f"{kind}.TButton", foreground=fg, font=th.semi(10), anchor="center",
                     padding=(int(16 * s), int(7 * s)))
        st.map(f"{kind}.TButton", foreground=[("disabled", C["text.disabled"] if kind == "Secondary"
                                                else C["text.on_button"])])

    # cards and information panels: flat surfaces with a 1 px border (rounded frame images did not draw reliably
    # behind child windows in Tk; rounded corners are kept for buttons - see the Phase 1 report)
    for kind, fill, edge in (("Card", C["bg.surface"], C["border.subtle"]), ("Raised", C["bg.surface_alt"], C["border.subtle"]),
                             ("info", C["state.info_bg"], C["state.info"]), ("warning", C["state.warning_bg"], C["state.warning"]),
                             ("error", C["state.error_bg"], C["state.error"]), ("success", C["state.success_bg"], C["state.success"])):
        style = f"Kit.{kind}.TFrame"
        st.configure(style, padding=int(tokens.SPACE["md"] * s), background=fill, borderwidth=1, relief="solid",
                     bordercolor=edge, lightcolor=fill, darkcolor=fill)
        st.configure(f"Kit.{kind}.TLabel", background=fill,
                     foreground=C[f"state.{kind}"] if kind in ("info", "warning", "error", "success") else C["text.primary"])
        st.configure(f"Kit.{kind}Hint.TLabel", background=fill, foreground=C["text.muted"])

    # plain text styles (on the window and on cards)
    for bgname, bg in (("", C["bg.app"]), ("Card.", C["bg.surface"])):
        st.configure(f"Kit.{bgname}Label.TLabel", background=bg, foreground=C["text.primary"], font=th.semi(10))
        st.configure(f"Kit.{bgname}Body.TLabel", background=bg, foreground=C["text.primary"], font=(th.UI, 10))
        st.configure(f"Kit.{bgname}Hint.TLabel", background=bg, foreground=C["text.muted"], font=(th.UI, 9))
        st.configure(f"Kit.{bgname}Title.TLabel", background=bg, foreground=C["text.primary"], font=(th.DISPLAY, 18))
        st.configure(f"Kit.{bgname}Heading.TLabel", background=bg, foreground=C["text.primary"], font=th.semi(12))
        for kind in ("error", "warning", "success", "info"):
            st.configure(f"Kit.{bgname}Msg.{kind}.TLabel", background=bg, foreground=C[f"state.{kind}"], font=(th.UI, 9))
    st.configure("Kit.App.TFrame", background=C["bg.app"])
    st.configure("Kit.Sidebar.TFrame", background=C["bg.sidebar"])
    st.configure("Kit.Plain.TFrame", background=C["bg.surface"])

    # fields: input background, 3:1 outline, accent focus
    for w in ("TEntry", "TCombobox", "TSpinbox"):
        st.configure(f"Kit.{w}", fieldbackground=C["bg.input"], foreground=C["text.primary"],
                     bordercolor=C["border.strong"], lightcolor=C["bg.input"], darkcolor=C["bg.input"],
                     arrowcolor=C["accent.primary"], background=C["bg.surface"], insertcolor=C["text.primary"],
                     padding=(int(6 * s), int(4 * s)))
        st.map(f"Kit.{w}", bordercolor=[("focus", C["border.focus"])], lightcolor=[("focus", C["border.focus"])],
               darkcolor=[("focus", C["border.focus"])],
               fieldbackground=[("readonly", C["bg.input"]), ("disabled", C["bg.input_disabled"])],
               foreground=[("disabled", C["text.disabled"])],
               selectbackground=[("focus", C["selection.bg"]), ("!focus", C["bg.input"])],
               selectforeground=[("focus", C["selection.fg"]), ("!focus", C["text.primary"])])

    # check boxes and radio options (rounded indicators in the accent colour)
    for w, radio in (("TCheckbutton", False), ("TRadiobutton", True)):
        base = w[1:]
        el = f"Kit.{base}.indicator.{tag}"
        if el not in names:
            imgs = th._indicator_images(C["accent.primary"], C["border.strong"], radio, C["text.on_accent"])
            st.element_create(el, "image", imgs["off"], ("selected", imgs["on"]), ("active", imgs["hover"]))
            names.add(el)
        st.layout(f"Kit.{w}", [(f"{base}.padding", {"sticky": "nswe", "children": [
            (el, {"side": "left", "sticky": ""}),
            (f"{base}.focus", {"side": "left", "sticky": "w", "children": [(f"{base}.label", {"sticky": "nswe"})]})]})])
        st.configure(f"Kit.{w}", background=C["bg.surface"], foreground=C["text.primary"],
                     focuscolor=C["border.focus"], padding=(1, 3))
        st.map(f"Kit.{w}", background=[("active", C["bg.surface"])], foreground=[("disabled", C["text.disabled"])])

    # toggle switch: a Checkbutton (same variable semantics) drawn as a switch
    el = f"Kit.Toggle.indicator.{tag}"
    if el not in names:
        imgs = {k: _switch(f"{el}.{k}", on, hov, dis, foc, s) for k, on, hov, dis, foc in (
            ("off", False, False, False, False), ("on", True, False, False, False), ("hov", False, True, False, False),
            ("don", True, False, True, False), ("doff", False, False, True, False),
            ("fon", True, False, False, True), ("foff", False, False, False, True))}
        st.element_create(el, "image", imgs["off"], ("disabled", "selected", imgs["don"]), ("disabled", imgs["doff"]),
                          ("focus", "selected", imgs["fon"]), ("focus", imgs["foff"]), ("selected", imgs["on"]),
                          ("active", imgs["hov"]))
        names.add(el)
    st.layout("Toggle.TCheckbutton", [("Checkbutton.padding", {"sticky": "nswe", "children": [
        (el, {"side": "left", "sticky": ""}),
        ("Checkbutton.label", {"side": "left", "sticky": "w"})]})])
    st.configure("Toggle.TCheckbutton", background=C["bg.surface"], foreground=C["text.primary"], padding=(1, 3))
    st.map("Toggle.TCheckbutton", background=[("active", C["bg.surface"])], foreground=[("disabled", C["text.disabled"])])

    # collapsible section header, help button, navigation
    st.configure("Kit.Section.TButton", background=C["bg.surface_alt"], foreground=C["text.primary"], font=th.semi(10),
                 bordercolor=C["border.subtle"], lightcolor=C["bg.surface_alt"], darkcolor=C["bg.surface_alt"],
                 anchor="w", padding=(int(10 * s), int(6 * s)), focuscolor=C["border.focus"])
    st.map("Kit.Section.TButton", background=[("active", C["bg.hover"]), ("pressed", C["bg.pressed"])])
    st.configure("Kit.Help.TButton", background=C["bg.surface"], foreground=C["text.accent"], font=th.semi(10),
                 bordercolor=C["bg.surface"], lightcolor=C["bg.surface"], darkcolor=C["bg.surface"], padding=(2, 0),
                 width=2, focuscolor=C["border.focus"])
    st.map("Kit.Help.TButton", background=[("active", C["bg.hover"])])
    st.configure("Kit.Nav.TButton", background=C["nav.bg"], foreground=C["nav.text"], font=(th.UI, 10),
                 bordercolor=C["nav.bg"], lightcolor=C["nav.bg"], darkcolor=C["nav.bg"], anchor="w",
                 padding=(int(12 * s), int(8 * s)), focuscolor=C["border.focus"])
    st.map("Kit.Nav.TButton", background=[("selected", C["nav.active_bg"]), ("active", C["bg.hover"])],
           foreground=[("selected", C["nav.active_text"])])
    st.configure("Kit.Dialog.TFrame", background=C["dialog.bg"])


# ------------------------------------------------------------------ simple components
def primary_button(parent, text, command=None, **kw):
    return ttk.Button(parent, text=T(text), command=command, style="Primary.TButton", **kw)


def secondary_button(parent, text, command=None, **kw):
    return ttk.Button(parent, text=T(text), command=command, style="Secondary.TButton", **kw)


def form_label(parent, text, on_card=True):
    return ttk.Label(parent, text=T(text), style="Kit.Card.Label.TLabel" if on_card else "Kit.Label.TLabel")


def hint(parent, text, on_card=True, wrap=420):
    return ttk.Label(parent, text=T(text), style="Kit.Card.Hint.TLabel" if on_card else "Kit.Hint.TLabel",
                     wraplength=wrap, justify="left")


def text_input(parent, variable, width=30, **kw):
    return ttk.Entry(parent, textvariable=variable, width=width, style="Kit.TEntry", **kw)


def numeric_input(parent, variable, from_, to, increment=1, width=8, **kw):
    return ttk.Spinbox(parent, textvariable=variable, from_=from_, to=to, increment=increment, width=width,
                       style="Kit.TSpinbox", **kw)


def dropdown(parent, variable, values, width=30, command=None):
    """A read-only dropdown that stores the English value and shows the interface language (like App.combo)."""
    import bf_i18n
    cb = ttk.Combobox(parent, state="readonly", width=width, style="Kit.TCombobox")
    cb._bf_choices = bf_i18n.Choices(cb, variable, values)
    if command:
        cb.bind("<<ComboboxSelected>>", command, add="+")
    return cb


def checkbox(parent, text, variable, command=None):
    return ttk.Checkbutton(parent, text=T(text), variable=variable, command=command, style="Kit.TCheckbutton")


def radio(parent, text, variable, value, command=None):
    return ttk.Radiobutton(parent, text=T(text), variable=variable, value=value, command=command,
                           style="Kit.TRadiobutton")


def toggle(parent, text, variable, command=None):
    """An on/off switch. It IS a ttk.Checkbutton (same variable, keyboard Space, command), drawn as a switch."""
    return ttk.Checkbutton(parent, text=T(text), variable=variable, command=command, style="Toggle.TCheckbutton")


class Card(ttk.Frame):
    """A rounded panel with an optional title and subtitle; put content in .body."""

    def __init__(self, parent, title=None, subtitle=None, kind="Card", **kw):
        kw.setdefault("padding", int(tokens.SPACE["md"] * _scale(parent)))
        super().__init__(parent, style=f"Kit.{kind}.TFrame", **kw)
        self.columnconfigure(0, weight=1)
        r = 0
        if title:
            head = ttk.Frame(self, style="Kit.Plain.TFrame")
            head.grid(row=0, column=0, sticky="we", pady=(0, 6))
            ttk.Label(head, text=T(title), style="Kit.Card.Heading.TLabel").pack(side="left")
            if subtitle:
                ttk.Label(head, text=T(subtitle), style="Kit.Card.Hint.TLabel").pack(side="left", padx=(8, 0))
            r = 1
        self.body = ttk.Frame(self, style="Kit.Plain.TFrame")
        self.body.grid(row=r, column=0, sticky="nsew")
        self.rowconfigure(r, weight=1)


class InfoPanel(ttk.Frame):
    """A message panel: kind = info | warning | error | success (icon + wrapped text)."""
    ICONS = {"info": "ⓘ", "warning": "⚠", "error": "✖", "success": "✔"}

    def __init__(self, parent, text, kind="info", wrap=520, **kw):
        kw.setdefault("padding", (int(tokens.SPACE["md"] * _scale(parent)), int(tokens.SPACE["sm"] * _scale(parent))))
        super().__init__(parent, style=f"Kit.{kind}.TFrame", **kw)
        self.kind = kind
        self.icon = ttk.Label(self, text=self.ICONS[kind], style=f"Kit.{kind}.TLabel", font=th.semi(12))
        self.icon.pack(side="left", anchor="n", padx=(0, 8))
        self.label = ttk.Label(self, text=T(text), style=f"Kit.{kind}.TLabel", wraplength=wrap, justify="left")
        self.label.pack(side="left", fill="x", expand=True)


class ValidationMessage(ttk.Label):
    """A line under a field: show(text, kind) with kind error | warning | success | info; clear() empties it."""

    def __init__(self, parent, on_card=True, wrap=420):
        self._pre = "Kit.Card." if on_card else "Kit."
        super().__init__(parent, text="", style=self._pre + "Hint.TLabel", wraplength=wrap, justify="left")
        self.kind = None

    def show(self, text, kind="error"):
        self.kind = kind
        self.configure(text=T(text), style=f"{self._pre}Msg.{kind}.TLabel")

    def clear(self):
        self.kind = None
        self.configure(text="", style=self._pre + "Hint.TLabel")


class Section(ttk.Frame):
    """An expandable settings section: a header button (▸ / ▾, title, optional badge) and a .body frame.
    Opens and closes by mouse, Enter or Space; nothing in the body is destroyed when it is closed."""

    def __init__(self, parent, title, open=True, badge="", **kw):
        super().__init__(parent, style="Kit.Plain.TFrame", **kw)
        self.title, self.badge = T(title), badge
        self.columnconfigure(0, weight=1)
        self.header = ttk.Button(self, style="Kit.Section.TButton", command=self.toggle)
        self.header.grid(row=0, column=0, sticky="we")
        self.body = ttk.Frame(self, style="Kit.Plain.TFrame", padding=(10, 6))
        self.is_open = not open
        self.toggle()

    def set_badge(self, badge):
        self.badge = badge
        self._label()

    def _label(self):
        mark = "▾" if self.is_open else "▸"
        self.header.configure(text=f"{mark}  {self.title}" + (f"   · {self.badge}" if self.badge else ""))

    def toggle(self):
        self.is_open = not self.is_open
        if self.is_open:
            self.body.grid(row=1, column=0, sticky="nsew")
        else:
            self.body.grid_remove()
        self._label()


class HelpTip(ttk.Button):
    """A small ⓘ button. Click, Enter or Space shows the help text in a little window; Escape, a second click or
    moving the focus away hides it. (Help is never available only by hovering.)"""

    def __init__(self, parent, text, wrap=320, **kw):
        super().__init__(parent, text="ⓘ", style="Kit.Help.TButton", command=self.toggle, **kw)
        self.text, self.wrap, self.tip = text, wrap, None
        self.bind("<Escape>", lambda e: self.hide())
        self.bind("<FocusOut>", lambda e: self.hide())

    def toggle(self):
        self.hide() if self.tip else self.show()

    def show(self):
        if self.tip:
            return
        C = th.C
        self.tip = tk.Toplevel(self)
        self.tip.wm_overrideredirect(True)
        self.tip.configure(background=C["border.strong"])
        lab = tk.Label(self.tip, text=T(self.text), wraplength=self.wrap, justify="left", padx=10, pady=8,
                       background=C["bg.tooltip"], foreground="#FFFFFF" if th.MODE == "light" else C["text.primary"],
                       font=(th.UI, 9))
        lab.pack(padx=1, pady=1)
        self.update_idletasks()
        x, y = self.winfo_rootx(), self.winfo_rooty() + self.winfo_height() + 4
        self.tip.wm_geometry(f"+{x}+{y}")
        self.tip.bind("<Button-1>", lambda e: self.hide())

    def hide(self):
        if self.tip:
            try:
                self.tip.destroy()
            except tk.TclError:
                pass
            self.tip = None


class EmptyState(ttk.Frame):
    """Shown where there is nothing yet: an icon, a title, a sentence and (optionally) one real action."""

    def __init__(self, parent, title, message, action_text=None, command=None, icon="✎", **kw):
        super().__init__(parent, style="Kit.Plain.TFrame", padding=24, **kw)
        ttk.Label(self, text=icon, style="Kit.Card.Title.TLabel").pack(pady=(0, 6))
        ttk.Label(self, text=T(title), style="Kit.Card.Title.TLabel").pack()
        ttk.Label(self, text=T(message), style="Kit.Card.Hint.TLabel", wraplength=420, justify="center").pack(pady=(6, 12))
        self.action = primary_button(self, action_text, command) if action_text and command else None
        if self.action:
            self.action.pack()


class Dialog(tk.Toplevel):
    """A themed dialog: title, .body frame, button row. Escape = cancel, Enter = the default button."""

    def __init__(self, parent, title, modal=True):
        super().__init__(parent)
        self.title(T(title))
        self.configure(background=th.C["dialog.bg"])
        try:
            self.transient(parent.winfo_toplevel())
        except tk.TclError:
            pass
        self.result = None
        outer = ttk.Frame(self, style="Kit.Dialog.TFrame", padding=16)
        outer.pack(fill="both", expand=True)
        self.body = ttk.Frame(outer, style="Kit.Dialog.TFrame")
        self.body.pack(fill="both", expand=True)
        self.buttons = ttk.Frame(outer, style="Kit.Dialog.TFrame")
        self.buttons.pack(fill="x", pady=(14, 0))
        self._default = None
        self.bind("<Escape>", lambda e: self.cancel())
        self.bind("<Return>", lambda e: self._default() if self._default else None)
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        if modal:
            self.after_idle(self._grab)

    def _grab(self):
        try:
            self.grab_set()
        except tk.TclError:
            pass

    def add_button(self, text, command, primary=False, default=False):
        b = (primary_button if primary else secondary_button)(self.buttons, text, command)
        b.pack(side="right", padx=(8, 0))
        if default:
            self._default = command
        return b

    def cancel(self):
        self.result = None
        self.destroy()


class Stepper(tk.Canvas):
    """Numbered stage pills (for the redesigned navigation, Phase 2). Same small API as bf_theme.Shelf:
    select(i), current, draw(); done = the stages already visited (shown with ✓). Left/Right keys move."""

    def __init__(self, parent, labels, on_select, **kw):
        s = _scale(parent)
        self.h = int(40 * s)
        super().__init__(parent, height=self.h + 8, background=th.C["bg.app"], highlightthickness=0, borderwidth=0,
                         takefocus=1, cursor="hand2", **kw)
        self.labels, self.on_select, self.current, self.done, self.boxes = list(labels), on_select, 0, set(), []
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Button-1>", self._click)
        self.bind("<Left>", lambda e: self.select((self.current - 1) % len(self.labels)))
        self.bind("<Right>", lambda e: self.select((self.current + 1) % len(self.labels)))
        self.bind("<FocusIn>", lambda e: self.draw())
        self.bind("<FocusOut>", lambda e: self.draw())

    def select(self, i):
        self.done.add(self.current)
        self.current = i
        self.draw()
        if self.on_select:
            self.on_select(i)

    def _click(self, e):
        self.focus_set()
        for i, (x0, x1) in enumerate(self.boxes):
            if x0 <= e.x <= x1:
                self.select(i)
                return

    def draw(self):
        C = th.C
        self.delete("all")
        self.boxes = []
        w = max(self.winfo_width(), 400)
        n, gap, x = len(self.labels), 8, 4
        tw = (w - 8 - gap * (n - 1)) / n
        for i, lab in enumerate(self.labels):
            active = i == self.current
            fill = C["nav.active_bg"] if active else C["bg.surface"]
            edge = C["nav.active_border"] if active else C["border.subtle"]
            self.create_rectangle(x, 4, x + tw, 4 + self.h, fill=fill, outline=edge, width=2 if active else 1)
            mark = "✓" if (i in self.done and not active) else str(i + 1)
            cx = x + 22
            self.create_oval(cx - 10, 4 + self.h / 2 - 10, cx + 10, 4 + self.h / 2 + 10,
                             fill=C["accent.primary"] if active else C["bg.app"],
                             outline=C["accent.primary"] if (active or i in self.done) else C["border.strong"])
            self.create_text(cx, 4 + self.h / 2, text=mark, font=th.semi(9),
                             fill=C["text.on_accent"] if active else C["text.primary"])
            self.create_text(cx + 18, 4 + self.h / 2, text=T(lab), anchor="w", font=th.semi(10),
                             fill=C["nav.active_text"] if active else C["nav.text"])
            if active and self.focus_get() is self:
                self.create_rectangle(x + 3, 7, x + tw - 3, 1 + self.h, outline=C["border.focus"], dash=(2, 2))
            self.boxes.append((x, x + tw))
            x += tw + gap
