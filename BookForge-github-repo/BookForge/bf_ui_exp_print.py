"""Print & Export in the Experimental layout (BookForge 3.0): three questions at the top (they can be skipped), the binding
picked by its picture, one print kit, and "Check my printer". Every setting of 2.5 is under them as before; the answers only
set those."""
import os
import subprocess
import sys
import tempfile
import tkinter as tk
from tkinter import ttk

import bf_i18n
import bf_impose
import bf_kit
import bf_theme as th
import bf_ui_shell as shell
from bf_i18n import N_, T

PAPERS = [("Letter", N_("Letter"), "8.5 × 11 in"), ("A4", "A4", "210 × 297 mm"), ("Legal", N_("Legal"), "8.5 × 14 in")]
PRINTERS = [("Duplex (two-sided printer)", N_("Both sides by itself")),
            ("Single-sided (fronts and backs files)", N_("One side at a time"))]


def hexcol(c):
    return c if str(c).startswith("#") else "#808080"


class Questions:
    """app.exp_print: the card at the top of Print & Export."""

    def __init__(self, app):
        self.app = app
        s = self.s = shell.scaling(app)
        n = [k for k, _l, _c in th.TABS].index("out")
        page = self.page = app.pages[n]
        t = page.inner
        for w in page.head.grid_slaves(row=2):
            w.grid_remove()                                   # (the row of section buttons: the side list has them)
        app.k, app._page = "out", page
        g = self.g = app.group(t, "Three questions, and the rest is set for you", icon="sparkle", row=0, column=0, columnspan=2,
                               desc="Answer what you know and skip the rest. Everything they set is below, and you can still "
                                    "change it.")
        g.columnconfigure(0, weight=1)
        g.columnconfigure(1, weight=0)
        self.tiles, self.photos = [], []

        def ask(r, text):
            ttk.Label(g, text=text, style="out.CardStrong.TLabel").grid(row=r, column=0, sticky="w",
                                                                        pady=(int(10 * s) if r else 0, int(5 * s)))
            f = ttk.Frame(g, style="out.Card.TFrame")
            f.grid(row=r + 1, column=0, sticky="we")
            return f

        def tile(f, i, title, sub, cmd, on, height=50, art=None, icon=None, count=3):
            f.columnconfigure(i, weight=1, uniform="q")
            x = shell.ChoiceTile(f, title, sub, icon, cmd, on, height=height, art=art)
            x.grid(row=0, column=i, sticky="we", padx=(0, int(8 * s)) if i < count - 1 else 0)
            self.tiles.append(x)
            return x
        v = app.var
        f = ask(0, "1. How does your printer print?")
        for i, (value, title) in enumerate(PRINTERS):
            tile(f, i, title, None, lambda x=value: self.set({"printer_type": x}), lambda x=value: v("printer_type").get() == x)
        tile(f, 2, N_("Not sure?"), N_("Check my printer"), self.check_printer, lambda: False, icon="printer")
        f = ask(2, "2. What paper is in it?")
        for i, (value, title, sub) in enumerate(PAPERS):
            tile(f, i, title, sub, lambda x=value: self.set({"sheet_size": x}), lambda x=value: v("sheet_size").get() == x, count=4)
        tile(f, 3, N_("Another size"), N_("Choose it below"), self.other_paper,
             lambda: v("sheet_size").get() not in [p[0] for p in PAPERS], count=4)
        f = ask(4, "3. How will you bind it?")
        for i, (kind, title, sub) in enumerate(bf_kit.BINDINGS):
            tile(f, i, "", None, lambda k=kind: self.bind(k), lambda k=kind: bf_kit.binding_of(self.now()) == k,
                 height=126, art=self._art(kind, title), count=4)
        self.sub = ttk.Label(g, style="out.CardHint.TLabel", justify="left")
        self.sub.grid(row=6, column=0, sticky="we", pady=(int(6 * s), 0))
        app.wrap_to_width(self.sub)
        self.kit = tk.BooleanVar(value=app._ui_prefs().get("kit", True))
        kf = ttk.Frame(g, style="out.Card.TFrame")
        kf.grid(row=7, column=0, sticky="we", pady=(int(12 * s), 0))
        kf.columnconfigure(1, weight=1)
        ttk.Checkbutton(kf, variable=self.kit, command=self._kit, style="out.Card.TCheckbutton").grid(row=0, column=0, sticky="n")
        kl = ttk.Label(kf, text="Make it a print kit: add a printed folding and binding guide and a printer test sheet to the folder",
                       style="out.Card.TLabel", justify="left", cursor="hand2")
        kl.grid(row=0, column=1, sticky="we")
        app.wrap_to_width(kl)
        kl.bind("<Button-1>", lambda e: (self.kit.set(not self.kit.get()), self._kit()))
        self.said = ttk.Label(g, style="out.CardHint.TLabel", justify="left")
        self.said.grid(row=8, column=0, sticky="we", pady=(int(6 * s), 0))
        app.wrap_to_width(self.said)
        app.k = "src"
        for k in ("printer_type", "sheet_size", "sig_format", "fmt_impose", "rotate_back", "imp_layout"):
            app._trace_once(k, self.refresh, tag="exp")
        self.refresh()

    def now(self):
        v = self.app.var
        return {k: v(k).get() for k in ("fmt_impose", "sig_format")}

    def _art(self, kind, title):
        def art(cv, x, y, size, colour):
            from PIL import ImageTk
            on = cv.is_on()
            C, s = th.C, self.s
            w, h = int(110 * s), int(76 * s)
            ph = ImageTk.PhotoImage(bf_kit.draw(kind, w, h, hexcol(C["text.primary"]), hexcol(C["bg.surface_alt"]),
                                                hexcol(C["accent.primary"])), master=cv)
            cv._bf_art = ph
            W, H = cv.winfo_width(), cv.winfo_height()
            cv.create_image(W / 2, int(50 * s), image=ph)
            cv.create_text(W / 2, H - int(18 * s), text=shell.fit_text(cv, T(title), shell.ui(11, True), W - int(10 * s)),
                           fill=C["text.primary"] if on else C["text.muted"], font=shell.ui(11, True))
        return art

    def refresh(self):
        try:
            for x in self.tiles:
                x.draw()
            kind = bf_kit.binding_of(self.now())
            self.sub.configure(text=T(next(sub for k, _t, sub in bf_kit.BINDINGS if k == kind)) + ".")
            self.said.configure(text=printer_words(self.app))
        except tk.TclError:
            pass

    def set(self, new):
        for k, v in new.items():
            self.app.var(k).set(v)
        self.fit_printer()
        self.refresh()

    def bind(self, kind):
        new = bf_kit.setup(kind, self.app.collect())
        self.set(new)

    def other_paper(self):
        self.app._sec_goto("out", "printer")

    def fit_printer(self):
        """The printer was checked: its backs are turned (or not) for the sheets this book has now."""
        app = self.app
        p = app._ui_prefs().get("printer")
        if not p or app.var("printer_type").get() != PRINTERS[0][0]:
            return
        land = landscape(app)
        if land is not None:
            app.var("rotate_back").set(bf_kit.rotate_back(p, land))

    def _kit(self):
        p = self.app._ui_prefs()
        if self.kit.get():
            p.pop("kit", None)
        else:
            p["kit"] = False
        self.app._save_ui_prefs()

    def check_printer(self):
        self.printer = PrinterCheck(self.app, self)
        return self.printer


def sheet_points(app):
    """The printer sheet of the settings as they are, as it is printed (points), or None."""
    st = app._print_state()
    info = st.get("info")
    return tuple(info["sheet"]) if info else None


def landscape(app):
    try:
        z = sheet_points(app)
    except Exception:                                         # noqa: BLE001  (a setting half typed)
        return None
    return None if z is None else z[0] > z[1]


def printer_words(app):
    p = app._ui_prefs().get("printer")
    if not p:
        return ""
    text = T("Your printer was checked.")
    if p.get("right") or p.get("up"):
        text += " " + T("The backs are moved {0} mm sideways and {1} mm up or down so they fall behind the fronts.").format(
            f"{abs(p.get('right') or 0):g}", f"{abs(p.get('up') or 0):g}")
    return text


def extras(app, s):
    """What Generate passes on (App.build): the print kit, and the measured printer's correction of the backs."""
    p = app._ui_prefs()
    if app.__dict__.get("_exp") and p.get("kit", True):
        s["_kit"] = True
    q = p.get("printer") or {}
    if q.get("right") or q.get("up"):
        s["_back_shift"] = bf_kit.back_shift(q)
    return s


class PrinterCheck:
    """Print one sheet, look at it, answer two things: BookForge then knows which way the printer turns the paper and how far
    off its backs are."""

    def __init__(self, app, owner):
        self.app, self.owner = app, owner
        s, C = shell.scaling(app), th.C
        w = self.w = tk.Toplevel(app)
        w.title("Check my printer")
        w.configure(background=C["bg.surface"])
        w.transient(app)
        app._dialog_head(w, "Check my printer", "One sheet of paper shows which way your printer turns the page, and how far off "
                                                "the back is.")
        f = tk.Frame(w, background=C["bg.surface"])
        f.pack(fill="both", expand=True, padx=int(16 * s), pady=int(8 * s))
        z = None
        try:
            z = sheet_points(app)
        except Exception:                                     # noqa: BLE001
            pass
        self.size = z or (792.0, 612.0)
        self.land = self.size[0] > self.size[1]

        def step(text):
            lb = ttk.Label(f, text=text, style="src.CardText.TLabel", justify="left", wraplength=int(540 * s))
            lb.pack(anchor="w", pady=(int(10 * s), int(4 * s)))
        step("1. Print the test sheet on both sides, at actual size (100%), with the settings you will use for the book.")
        b = tk.Frame(f, background=C["bg.surface"])
        b.pack(anchor="w")
        ttk.Button(b, text="Open the test sheet", style="Tool.TButton", command=self.open_sheet).pack(side="left")
        self.said = ttk.Label(b, style="src.CardHint.TLabel")
        self.said.pack(side="left", padx=int(8 * s))
        step("2. Turn the sheet over like a page in a book. Which way does the arrow on the back (side 2) point?")
        self.up = tk.StringVar(value="")
        r = tk.Frame(f, background=C["bg.surface"])
        r.pack(anchor="w")
        for text, val in ((N_("Up"), "up"), (N_("Down (upside down)"), "down")):
            ttk.Radiobutton(r, text=text, value=val, variable=self.up, style="src.Card.TRadiobutton").pack(side="left",
                                                                                                         padx=(0, int(16 * s)))
        step("3. Hold side 1 up to a light. Where does the cross from the back fall on the scale? (Millimetres. Leave 0 if it is in "
             "the middle.)")
        r = tk.Frame(f, background=C["bg.surface"])
        r.pack(anchor="w")
        self.x, self.y = tk.StringVar(value="0"), tk.StringVar(value="0")
        self.xw, self.yw = tk.StringVar(value="right"), tk.StringVar(value="up")
        old = app._ui_prefs().get("printer") or {}
        for var, way, vals, key in ((self.x, self.xw, ((N_("to the right"), "right"), (N_("to the left"), "left")), "right"),
                                    (self.y, self.yw, ((N_("Up"), "up"), (N_("Down"), "down")), "up")):
            q = old.get(key) or 0
            var.set(f"{abs(q):g}")
            if q < 0:
                way.set(vals[1][1])
            ttk.Spinbox(r, textvariable=var, from_=0, to=10, increment=0.5, width=5, style="src.TSpinbox").pack(side="left")
            for text, val in vals:
                ttk.Radiobutton(r, text=text, value=val, variable=way, style="src.Card.TRadiobutton").pack(side="left",
                                                                                                          padx=(int(6 * s), 0))
            tk.Frame(r, width=int(20 * s), background=C["bg.surface"]).pack(side="left")
        self.msg = ttk.Label(f, style="src.CardHint.TLabel", justify="left", wraplength=int(540 * s))
        self.msg.pack(anchor="w", pady=(int(8 * s), 0))
        foot = tk.Frame(w, background=C["bg.surface"])
        foot.pack(fill="x", padx=int(16 * s), pady=int(14 * s))
        ttk.Button(foot, text="Use this", style=shell.button_style(app, "primary", C["bg.surface"]), command=self.use).pack(side="right")
        ttk.Button(foot, text="Close", style=shell.button_style(app, "secondary", C["bg.surface"]), command=w.destroy).pack(
            side="right", padx=(0, int(8 * s)))
        if old:
            ttk.Button(foot, text="Forget what was measured", style="Tool.TButton", command=self.forget).pack(side="left")
        bf_i18n.translate_tree(w)
        w.update_idletasks()
        w.geometry("+%d+%d" % (app.winfo_rootx() + max(0, (app.winfo_width() - w.winfo_reqwidth()) // 2),
                               app.winfo_rooty() + int(60 * s)))
        w.resizable(False, False)

    def open_sheet(self):
        folder = os.path.join(tempfile.gettempdir(), "BookForge printer test")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, "BookForge printer test.pdf")
        try:
            bf_kit.test_sheet(path, self.size)
        except OSError:                                       # (still open in a PDF reader: another name)
            path = os.path.join(tempfile.mkdtemp(prefix="BookForge printer test "), "BookForge printer test.pdf")
            bf_kit.test_sheet(path, self.size)
        self.path = path
        self.said.configure(text=T("Made: {0}").format(os.path.basename(path)))
        if not os.environ.get("BOOKFORGE_NO_OPEN"):
            open_file(path)
        return path

    def use(self):
        if not self.up.get():
            self.msg.configure(text=T("Choose which way the arrow points first."), foreground=th.C["text.warm"])
            return False
        try:
            x, y = float(self.x.get().replace(",", ".") or 0), float(self.y.get().replace(",", ".") or 0)
            if not (0 <= x <= 25 and 0 <= y <= 25):
                raise ValueError
        except ValueError:
            self.msg.configure(text=T("Type the distances as numbers from 0 to 25 (millimetres)."), foreground=th.C["text.warm"])
            return False
        p = bf_kit.printer_says(self.land, self.up.get() == "up", x if self.xw.get() == "right" else -x,
                                y if self.yw.get() == "up" else -y)
        self.app._ui_prefs()["printer"] = p
        self.app._save_ui_prefs()
        self.app.var("printer_type").set(PRINTERS[0][0])
        self.owner.fit_printer()
        self.owner.refresh()
        self.w.destroy()
        self.app._say(T("Your printer is set up. The test sheet can be printed again to check it."), kind="ok")
        return True

    def forget(self):
        self.app._ui_prefs().pop("printer", None)
        self.app._save_ui_prefs()
        self.owner.refresh()
        self.w.destroy()


def open_file(path):
    try:
        if sys.platform == "win32":
            os.startfile(path)                                # noqa: S606
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", path], stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
    except OSError:
        pass
