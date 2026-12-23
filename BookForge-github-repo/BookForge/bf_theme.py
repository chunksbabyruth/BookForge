"""BookForge look: the ttk styles of the window, made from the design tokens (bf_ui_tokens) for the dark and light themes.

Every text/background pair meets WCAG AA contrast (see bf_ui_tokens.audit). The window's drawn pieces (steps bar,
sidebar, rounded cards, icons) are in bf_ui_shell.
"""
import tkinter as tk
from tkinter import ttk

import bf_ui_tokens as tokens

# The palettes come from the design tokens (bf_ui_tokens, UI redesign Phase 1); the names are the ones this module has
# always handed out, so every style and window that uses them keeps working.
LIGHT = tokens.legacy_palette("light")
DARK = tokens.legacy_palette("dark")
MODE = "light"
KEY = "light"       # names the ttk images made for the current colours: the theme, or the theme and a Custom set
PAPER, CARD, INK, MUTED, LINE, TROUGH = (LIGHT[k] for k in ("PAPER", "CARD", "INK", "MUTED", "LINE", "TROUGH"))
P = dict(LIGHT)
C = dict(tokens.COLORS["light"])        # every colour token of the current theme ("bg.app", "accent.primary"...)
BUILD, BUILD_HOVER, BUILD_DOWN = (C[k] for k in ("accent.button", "accent.button_hover", "accent.button_pressed"))


def set_mode(dark, colors=None):
    """Switch every colour this module hands out between the light and dark palettes - or to a Custom theme built
    on one of them (`colors`: every token, from bf_colors.theme; 2.1.0)."""
    global MODE, KEY, P, C, PAPER, CARD, INK, MUTED, LINE, TROUGH, BUILD, BUILD_HOVER, BUILD_DOWN
    MODE = "dark" if dark else "light"
    KEY = MODE
    if colors:
        import hashlib
        KEY += "c" + hashlib.md5(repr(sorted(colors.items())).encode()).hexdigest()[:8]
    P = tokens.legacy_palette(MODE, colors) if colors else dict(DARK if dark else LIGHT)
    C = dict(colors or tokens.COLORS[MODE])
    PAPER, CARD, INK, MUTED, LINE, TROUGH = (P[k] for k in ("PAPER", "CARD", "INK", "MUTED", "LINE", "TROUGH"))
    BUILD, BUILD_HOVER, BUILD_DOWN = (C[k] for k in ("accent.button", "accent.button_hover", "accent.button_pressed"))


# (key, tab label, spine colour) -- one bookcloth colour per tab, in the order of the steps.
# The keys never change (code and saved settings refer to them); only the order and labels may.
tr = lambda text: text      # the interface language's text for an English one (set by BookForge: bf_i18n.T)
TABS = [
    ("src", "Import Book", "#4A6FA5"),   # slate blue
    ("info", "Book Details", "#7D5A8E"),    # dusty plum
    ("front", "Book Structure", "#94691F"),  # ochre
    ("chap", "Chapters & Contents", "#3F7F86"),  # sea green
    ("lay", "Page Design", "#5E7F3A"),   # moss green
    ("edit", "Book Editor", "#6A79C2"),   # periwinkle
    ("out", "Print & Export", "#B0505C"),  # rose madder
]


def tab_index(key):
    """The position of a step in the tab bar."""
    return [k for k, _l, _c in TABS].index(key)

UI = "Segoe UI"                       # the interface font family; resolved for this computer by apply()
UI_SEMI = ("Segoe UI Semibold", 10)
DISPLAY = "Georgia"                   # serif for the BookForge name and display headings
MONO = "Consolas"
SCALED = False                        # (3.0) the window is drawn at another scale than it was started with
_SEMI_FAMILY = "Segoe UI Semibold"    # (Windows); elsewhere the UI family in bold


def semi(size):
    """The interface's semibold font at this size (Segoe UI Semibold on Windows, the UI family in bold elsewhere)."""
    return (_SEMI_FAMILY, size) if _SEMI_FAMILY else (UI, size, "bold")


def resolve_fonts(root):
    """Pick the interface fonts this computer has (tokens.UI_STACK...). On Windows they stay Segoe UI, as before."""
    global UI, UI_SEMI, DISPLAY, MONO, _SEMI_FAMILY
    try:
        import tkinter.font as tkfont
        fams = list(tkfont.families(root))
    except Exception:
        fams = []
    f = tokens.fonts(fams)
    UI, DISPLAY, MONO, _SEMI_FAMILY = f["ui"], f["display"], f["mono"], f["ui_semibold"]
    if SCALED:
        # (3.0, the "Big and clear" look) Tk keeps a font it has made for as long as anything used it, at the size it had
        # then; the same family written in capitals is a new font to Tk, made at the new scale (names aren't case-sensitive)
        UI, DISPLAY, MONO = UI.upper(), DISPLAY.upper(), MONO.upper()
        _SEMI_FAMILY = _SEMI_FAMILY.upper() if _SEMI_FAMILY else _SEMI_FAMILY
    UI_SEMI = semi(10)


def mix(hex_color, other="#FFFFFF", t=0.85):
    """Blend hex_color toward `other` by t (0 = colour, 1 = other)."""
    a = [int(hex_color[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(other[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(a, b))


def colors(key):
    """Colours for a step's page, cards and controls: the same neutral token colours on every step (the design system).
    "spine" is the accent (ticks, focus, arrows); the step's own bookcloth colour is kept for the tab bar (spine_colors)."""
    return {"spine": C["accent.primary"], "page": C["bg.app"], "soft": C["bg.button"], "mid": C["border.strong"],
            "deep": C["text.primary"], "hover": C["bg.hover"], "pressed": C["bg.pressed"]}


def spine_colors(key):
    """The tab bar's bookcloth colours for a step (unchanged until the navigation is redesigned)."""
    spine = dict((k, c) for k, _l, c in TABS)[key]
    if MODE == "dark":
        return {"spine": spine, "page": mix(spine, PAPER, 0.88), "soft": mix(spine, CARD, 0.70),
                "mid": mix(spine, CARD, 0.45), "deep": mix(spine, "#FFFFFF", 0.55)}
    return {"spine": spine, "page": mix(spine, t=0.86), "soft": mix(spine, t=0.78),
            "mid": mix(spine, t=0.62), "deep": mix(spine, "#000000", 0.18)}


_IMAGES = []


def _indicator_images(spine, mid, radio, tick="#FFFFFF", scale=1.0):
    """Soft rounded checkbox / radio images, drawn at 4x and scaled down for smooth edges (scale: the screen's
    scaling, so the boxes grow with the text on a high-DPI screen)."""
    from PIL import Image, ImageDraw, ImageTk
    S = max(18, int(round(18 * scale)))      # the drawing below is in units of an 18-pixel box (k = 4 x per unit)
    f = S / 18.0
    k = 4 * f
    out = {}
    for state in ("off", "on", "hover"):
        im = Image.new("RGBA", (int((18 + 7) * k), int(18 * k)), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        box = (1 * k, 1 * k, (18 - 1) * k, (18 - 1) * k)
        on = state == "on"
        fill = spine if on else (mix(spine, CARD, 0.80) if state == "hover" else C["bg.input"])
        edge = spine if on or state == "hover" else mid
        if radio:
            d.ellipse(box, fill=fill if not on else CARD, outline=edge, width=int(1.6 * k))
            if on:
                r = 4.2 * k
                c = 18 * k / 2
                d.ellipse((c - r, c - r, c + r, c + r), fill=spine)
        else:
            d.rounded_rectangle(box, radius=3.5 * k, fill=fill, outline=edge, width=int(1.6 * k))
            if on:
                d.line([(4.6 * k, 9.4 * k), (7.6 * k, 12.4 * k), (13.6 * k, 5.6 * k)], fill=tick,
                       width=int(2.2 * k), joint="curve")
        im = im.resize((int(round(25 * f)), S), Image.LANCZOS)
        out[state] = ImageTk.PhotoImage(im)
    _IMAGES.append(out)
    return out


def apply(root):
    st = ttk.Style(root)
    st.theme_use("clam")
    resolve_fonts(root)
    root.configure(background=PAPER)
    # Selected text: the token selection colour (readable in both themes; never a pale box with light text).
    sel_bg = C["selection.bg"]
    # focuscolor: the focus ring of buttons and tick boxes is the accent, so keyboard focus can be seen (Phase 1)
    st.configure(".", background=PAPER, foreground=INK, font=(UI, 10), bordercolor=LINE,
                 lightcolor=CARD, darkcolor=LINE, troughcolor=TROUGH, focuscolor=C["border.focus"],
                 selectbackground=sel_bg, selectforeground=C["selection.fg"])
    # The clam theme shows text that stays selected in a widget without focus on light grey; in dark mode
    # that is a pale box with light, unreadable text. Use the palette's own selection colour instead.
    st.map(".", selectbackground=[("!focus", sel_bg)], selectforeground=[("!focus", INK)])
    st.configure("Paper.TFrame", background=PAPER)
    st.configure("Paper.TLabel", background=PAPER, foreground=INK)
    st.configure("PaperHint.TLabel", background=PAPER, foreground=MUTED)
    st.configure("Paper.TCheckbutton", background=PAPER, foreground=INK)        # (2.4.0: the preview's Two pages)
    st.map("Paper.TCheckbutton", background=[("active", PAPER)])
    st.configure("Brand.TLabel", background=PAPER, foreground=INK, font=(DISPLAY, 17, "bold"))
    st.configure("Maker.TLabel", background=PAPER, foreground=MUTED, font=(UI, 10, "italic"))
    st.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=INK, bordercolor=C["border.subtle"],
                 lightcolor=CARD, darkcolor=CARD, rowheight=30, font=(UI, 10))
    st.map("Treeview", background=[("selected", sel_bg)], foreground=[("selected", C["selection.fg"])])
    st.configure("Treeview.Heading", background=C["bg.surface_alt"], foreground=MUTED, bordercolor=C["border.subtle"],
                 relief="flat", lightcolor=C["bg.surface_alt"], darkcolor=C["bg.surface_alt"], font=semi(9),
                 padding=(6, 5))
    st.map("Treeview.Heading", background=[("active", P["SCROLL"])])
    st.configure("Header.TButton", background=TROUGH, foreground=INK, bordercolor=LINE, lightcolor=TROUGH,
                 darkcolor=TROUGH, font=UI_SEMI, padding=(10, 4))
    st.map("Header.TButton", background=[("active", P["SCROLL"]), ("pressed", P["SCROLL_ACT"])])
    st.configure("Tool.TButton", background=TROUGH, foreground=INK, bordercolor=LINE, lightcolor=TROUGH,
                 darkcolor=TROUGH, font=(UI, 9), padding=(5, 2), width=-1)
    st.map("Tool.TButton", background=[("active", P["SCROLL"]), ("pressed", P["SCROLL_ACT"])])
    st.configure("Build.TButton", background=BUILD, foreground=C["text.on_button"], bordercolor=BUILD,
                 lightcolor=BUILD, darkcolor=BUILD, font=(UI, 12, "bold"), padding=(22, 9))
    st.map("Build.TButton",
           background=[("disabled", C["accent.button_disabled"]), ("pressed", BUILD_DOWN), ("active", BUILD_HOVER)],
           lightcolor=[("pressed", BUILD_DOWN), ("active", BUILD_HOVER)],
           darkcolor=[("pressed", BUILD_DOWN), ("active", BUILD_HOVER)],
           foreground=[("disabled", C["text.on_button"])])
    st.configure("Build.Horizontal.TProgressbar", background=C["accent.primary"], troughcolor=C["bg.head"],
                 bordercolor=C["bg.head"], lightcolor=C["accent.primary"], darkcolor=C["accent.primary"], thickness=4)
    st.configure("Vertical.TScrollbar", background=P["SCROLL"], troughcolor=P["SCROLL_TROUGH"],
                 bordercolor=P["SCROLL_TROUGH"], arrowcolor=MUTED, lightcolor=P["SCROLL"], darkcolor=P["SCROLL"])
    st.map("Vertical.TScrollbar", background=[("active", P["SCROLL_ACT"])])

    import bf_ui_shell as shell
    shell.register_styles(st, root)
    surface, raised = C["bg.surface"], C["bg.surface_alt"]
    for key, _label, _c in TABS:
        c = colors(key)
        sp = c["spine"]
        st.configure(f"{key}.Page.TFrame", background=PAPER)
        st.configure(f"{key}.PageHint.TLabel", background=PAPER, foreground=MUTED, font=shell.ui(11.5))
        st.configure(f"{key}.PageText.TLabel", background=PAPER, foreground=INK, font=shell.ui(12.5))
        st.configure(f"{key}.TLabelframe", background=CARD, bordercolor=C["border.card"], relief="solid",
                     lightcolor=CARD, darkcolor=CARD)
        st.configure(f"{key}.TLabelframe.Label", background=CARD, foreground=INK, font=shell.ui(15, True))
        st.configure(f"{key}.Card.TFrame", background=CARD)
        st.configure(f"{key}.Raised.TFrame", background=raised)
        st.configure(f"{key}.Card.TLabel", background=CARD, foreground=MUTED, font=shell.ui(11.4, True))
        st.configure(f"{key}.CardText.TLabel", background=CARD, foreground=INK, font=shell.ui(12.2))
        st.configure(f"{key}.CardStrong.TLabel", background=CARD, foreground=INK, font=shell.ui(12.2, True))
        st.configure(f"{key}.CardHint.TLabel", background=CARD, foreground=MUTED, font=shell.ui(11.5))
        st.configure(f"{key}.CardSmall.TLabel", background=CARD, foreground=C["text.faint"], font=shell.ui(10.5, True))
        st.configure(f"{key}.CardAccent.TLabel", background=CARD, foreground=C["text.accent"], font=shell.ui(11, True))
        st.configure(f"{key}.CardTitle.TLabel", background=CARD, foreground=INK, font=shell.ui(15, True))
        st.configure(f"{key}.RaisedText.TLabel", background=raised, foreground=INK, font=shell.ui(12.2, True))
        st.configure(f"{key}.RaisedHint.TLabel", background=raised, foreground=MUTED, font=shell.ui(11.5))
        st.configure(f"{key}.Notice.TFrame", background=C["bg.selected"])
        st.configure(f"{key}.NoticeTitle.TLabel", background=C["bg.selected"], foreground=INK, font=shell.ui(12, True))
        st.configure(f"{key}.NoticeText.TLabel", background=C["bg.selected"], foreground=MUTED, font=shell.ui(11.7))
        for w, radio in (("TCheckbutton", False), ("TRadiobutton", True)):
            base = w[1:]
            name = f"{key}.Card.{w}"
            isc = shell.scaling(root)
            el = f"{key}.{base}.indicator.{KEY}" + (f".x{int(round(isc * 100))}" if isc > 1.01 else "")
            try:
                if el not in st.element_names():
                    imgs = _indicator_images(sp, C["text.faint"], radio, C["text.on_accent"], isc)
                    st.element_create(el, "image", imgs["off"], ("selected", imgs["on"]),
                                      ("active", imgs["hover"]))
                st.layout(name, [(f"{base}.padding", {"sticky": "nswe", "children": [
                    (el, {"side": "left", "sticky": ""}),
                    (f"{base}.focus", {"side": "left", "sticky": "w", "children": [
                        (f"{base}.label", {"sticky": "nswe"})]})]})])
            except Exception:
                pass
            st.configure(name, background=CARD, foreground=INK, focuscolor=C["border.focus"], padding=(1, 3),
                         font=shell.ui(12))
            st.map(name, background=[("active", CARD)], foreground=[("disabled", P["DISABLED"])])
        for w in ("TEntry", "TCombobox", "TSpinbox"):
            st.configure(f"{key}.{w}", fieldbackground=C["bg.input"], foreground=INK, bordercolor=LINE,
                         lightcolor=C["bg.input"], darkcolor=C["bg.input"], arrowcolor=C["text.muted"],
                         background=C["bg.input"], insertcolor=INK, padding=3)
            st.map(f"{key}.{w}", bordercolor=[("focus", sp)], lightcolor=[("focus", sp)],
                   fieldbackground=[("readonly", C["bg.input"]), ("disabled", P["FIELD_OFF"])],
                   foreground=[("disabled", P["DISABLED"])],
                   # The chosen value stays selected after a dropdown closes; once the field loses focus the
                   # selection must not show (no light box behind the text), in both light and dark mode.
                   selectbackground=[("readonly", "focus", sel_bg), ("focus", sel_bg),
                                     ("disabled", P["FIELD_OFF"]), ("!focus", C["bg.input"])],
                   selectforeground=[("disabled", P["DISABLED"]), ("focus", INK), ("!focus", INK)])
        shell.field_styles(root, key)
        shell.alias_button(st, root, f"{key}.TButton", "secondary", CARD, small=True)
        shell.alias_button(st, root, f"{key}.Page.TButton", "secondary", PAPER, small=True)
    shell.alias_button(st, root, "Tool.TButton", "secondary", CARD, small=True)
    st.configure("Tool.TButton", padding=(int(8 * shell.scaling(root)), int(3 * shell.scaling(root))))
    shell.alias_button(st, root, "Header.TButton", "secondary", C["bg.head"], small=True)
    shell.alias_button(st, root, "Build.TButton", "primary", C["bg.head"])
    shell.alias_button(st, root, "Footer.TButton", "secondary", C["bg.head"])
    shell.alias_button(st, root, "Ghost.TButton", "ghost", C["bg.head"])
    shell.alias_button(st, root, "CardPrimary.TButton", "primary", CARD)
    shell.alias_button(st, root, "CardSecondary.TButton", "secondary", CARD)
    shell.alias_button(st, root, "AppPrimary.TButton", "primary", PAPER)
    # dropdown lists of comboboxes
    root.option_add("*TCombobox*Listbox.background", C["bg.input"])
    root.option_add("*TCombobox*Listbox.foreground", INK)
    root.option_add("*TCombobox*Listbox.selectBackground", sel_bg)
    root.option_add("*TCombobox*Listbox.selectForeground", C["selection.fg"])
    root.option_add("*TCombobox*Listbox.font", (UI, 10))
    # menus: the menu bar on Linux, its menus, Recent projects and right-click menus (UI Phase 10). Windows and macOS
    # draw their own menu bar; these colours are for the menus Tk draws itself.
    for opt, val in (("background", C["bg.surface"]), ("foreground", C["text.primary"]),
                     ("activeBackground", C["selection.bg"]), ("activeForeground", C["selection.fg"]),
                     ("disabledForeground", C["text.disabled"]), ("selectColor", C["accent.primary"]),
                     ("relief", "flat"), ("activeBorderWidth", 0), ("borderWidth", 1)):
        root.option_add("*Menu.%s" % opt, val)
    try:                                   # the reusable components' styles (bf_ui_kit), rebuilt with the theme
        import bf_ui_kit
        bf_ui_kit.register_styles(st, root)
    except ImportError:
        pass
    return st


def style_text(widget, key):
    c = colors(key)
    widget.configure(background=CARD, foreground=INK, relief="flat",
                     highlightthickness=1, highlightbackground=LINE, highlightcolor=c["spine"],
                     selectbackground=C["selection.bg"], selectforeground=C["selection.fg"])
    if isinstance(widget, tk.Text):
        widget.configure(insertbackground=INK)


class ScrollPage(tk.Frame):
    """A tab page that grows to fill the window and scrolls if the window is too small."""

    def __init__(self, master, key):
        c = colors(key)
        super().__init__(master, background=c["page"])
        self.canvas = tk.Canvas(self, background=c["page"], highlightthickness=0, borderwidth=0)
        self.vsb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.vsb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner = ttk.Frame(self.canvas, padding=10, style=f"{key}.Page.TFrame")
        self._win = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda e: self._fit())
        self.canvas.bind("<Configure>", lambda e: self._fit())

    def _fit(self):
        cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()
        need = self.inner.winfo_reqheight()
        self.canvas.itemconfigure(self._win, width=cw, height=max(ch, need))
        self.canvas.configure(scrollregion=(0, 0, cw, max(ch, need)))
        if need > ch + 2:
            if not self.vsb.winfo_ismapped():
                self.vsb.pack(side="right", fill="y")
        elif self.vsb.winfo_ismapped():
            self.vsb.pack_forget()
            self.canvas.yview_moveto(0)

    def wheel(self, delta):
        if self.vsb.winfo_ismapped():
            self.canvas.yview_scroll(int(-delta / 120) or (-1 if delta > 0 else 1), "units")


class Shelf(tk.Canvas):
    """The tab bar: a row of book spines. The open tab is the book pulled up off the shelf."""

    H = 50

    def __init__(self, master, on_select):
        super().__init__(master, height=self.H + 5, background=PAPER, highlightthickness=0,
                         borderwidth=0, cursor="hand2", takefocus=1)
        self.on_select = on_select
        self.current = 0
        self.hover = None
        self.boxes = []
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Button-1>", self._click)
        self.bind("<Motion>", self._motion)
        self.bind("<Leave>", lambda e: self._set_hover(None))
        self.bind("<Left>", lambda e: self.select((self.current - 1) % len(TABS)))
        self.bind("<Right>", lambda e: self.select((self.current + 1) % len(TABS)))

    def select(self, i):
        self.current = i
        self.draw()
        self.on_select(i)

    def _hit(self, x):
        for i, (x0, x1) in enumerate(self.boxes):
            if x0 <= x <= x1:
                return i
        return None

    def _click(self, e):
        self.focus_set()
        i = self._hit(e.x)
        if i is not None:
            self.select(i)

    def _set_hover(self, i):
        if i != self.hover:
            self.hover = i
            self.draw()

    def _motion(self, e):
        self._set_hover(self._hit(e.x))

    def draw(self):
        self.delete("all")
        self.boxes = []
        w = max(self.winfo_width(), 400)
        gap, x = 6, 10
        font = semi(10)
        texts = [f"{i + 1}  {tr(label)}" for i, (_k, label, _s) in enumerate(TABS)]
        try:                                   # (translated names: room for what they really measure)
            import tkinter.font as tkfont
            measure = tkfont.Font(root=self, font=font).measure
        except Exception:
            measure = lambda t: 0
        widths = [max(110, len(t) * 8 + 34, measure(t) + 24) for t in texts]
        room = w - 2 * x - gap * (len(TABS) - 1)
        if sum(widths) > room:                 # narrow window: tighter tabs so every step stays visible
            widths = [max(64, len(t) * 7 + 12) for t in texts]
            if sum(widths) > room:
                k = room / sum(widths)
                widths = [max(40, int(wd * k)) for wd in widths]
        for i, (key, label, spine) in enumerate(TABS):
            c = spine_colors(key)
            text = texts[i]
            tw = widths[i]
            active = i == self.current
            top = 0 if active else (6 if i == self.hover else 10)
            fill = spine if active else c["mid"] if i == self.hover else c["soft"]
            txt = "#FFFFFF" if active else c["deep"]
            band = mix(spine, t=0.45) if active else c["mid"]
            self.create_rectangle(x, top, x + tw, self.H, fill=fill, outline=fill)
            for y in (top + 6, self.H - 7):                       # two gilt lines, like a spine
                self.create_line(x + 6, y, x + tw - 6, y, fill=band)
            self.create_text(x + tw / 2, (top + self.H) / 2 + 1, text=text, fill=txt, font=font)
            if active and self.focus_get() is self:
                self.create_rectangle(x + 3, top + 3, x + tw - 3, self.H - 3, outline="#FFFFFF", dash=(2, 2))
            self.boxes.append((x, x + tw))
            x += tw + gap
        self.create_rectangle(0, self.H, w, self.H + 5, fill=TABS[self.current][2], outline="")
