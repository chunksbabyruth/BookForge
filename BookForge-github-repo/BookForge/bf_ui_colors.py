"""The Customize colours window (BookForge 2.1.0): the ten colours of the Custom appearance, each with 15 swatches,
a Custom HEX box and a live picture of the window that points out what the chosen colour changes.

The window only shows and asks; BookForge.App keeps the colours (ui.json) and redraws the main window with them:
    app.appearance()                       -> {"mode", "base", "colors": {"dark": {...}, "light": {...}}}
    app.set_custom_color(base, role, hex)  a colour of a Custom set (switches the appearance to Custom on that set)
    app.use_custom_base(base)              Custom, built on the dark or the light theme
    app.reset_custom_colors(base)          a Custom set back to BookForge's colours
The main window is rebuilt after a change (as for dark / light); this window stays open and redraws itself in the
new colours (refresh)."""
import tkinter as tk
from tkinter import messagebox, ttk

import bf_colors as bc
import bf_theme as th
import bf_ui_shell as shell
from bf_i18n import T

SW = 34            # a swatch, in pixels at 96 dpi
COLS = 5


class ColorWindow:
    def __init__(self, app, role="app_bg"):
        self.app = app
        self.role = role if role in bc.ROLE_KEYS else "app_bg"
        self.focus_i = 0                 # the swatch the keyboard is on
        self.hover_i = None
        self.hex_var = tk.StringVar()
        self.hex_var.trace_add("write", lambda *a: self._hex_typed())
        self._hex_job = None
        self.win = tk.Toplevel(app)
        self.win.title(T("Customize colours"))
        self.win.transient(app)
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        self.win.bind("<Escape>", lambda e: self.close())
        self.s = shell.scaling(app)
        self.diag_k = 1.0                # (the picture of the window is made smaller on a small screen)
        sw, sh = app.winfo_screenwidth(), app.winfo_screenheight()
        self.win.minsize(min(int(900 * self.s), sw - 40), min(int(600 * self.s), sh - 80))
        self.build()
        self.fit_screen()

    # ------------------------------------------------------------ state
    def alive(self):
        try:
            return bool(self.win.winfo_exists())
        except tk.TclError:
            return False

    def close(self):
        if self._hex_job:
            try:
                self.win.after_cancel(self._hex_job)
            except tk.TclError:
                pass
        try:
            self.win.destroy()
        except tk.TclError:
            pass
        if getattr(self.app, "colors_win", None) is self:
            self.app.colors_win = None

    def state(self):
        return self.app.appearance()

    def base(self):
        st = self.state()
        return st["base"] if st["mode"] == "custom" else ("dark" if self.app.dark else "light")

    def colors(self):
        return dict(self.state()["colors"][self.base()])

    def current(self):
        return self.colors()[self.role]

    def edited_theme(self):
        return bc.theme(self.base(), self.colors())

    # ------------------------------------------------------------ building
    def fit_screen(self):
        """(2.2.0) Keep the whole window on the screen: on a small or scaled screen the picture of the window gets
        smaller (never below 55 %) until the window fits, and the window is placed where all of it shows."""
        app, win = self.app, self.win
        sw, sh = app.winfo_screenwidth(), app.winfo_screenheight()
        for _ in range(3):
            self._size_body(sh)
            over = win.winfo_reqwidth() - (sw - 16)
            if over <= 0 or self.diag_k <= 0.55:
                break
            self.diag_k = max(0.55, self.diag_k - over / (380 * self.s) - 0.02)
            self.build()
        self._size_body(sh)
        w, h = min(win.winfo_reqwidth(), sw - 16), min(win.winfo_reqheight(), sh - 60)
        x = max(0, min(app.winfo_rootx() + int(40 * self.s), sw - w - 8))
        y = max(0, min(app.winfo_rooty() + int(30 * self.s), sh - h - 52))
        try:
            win.geometry(f"{w}x{h}+{x}+{y}")
        except tk.TclError:
            pass

    def _size_body(self, sh):
        """The scrolling part as big as what is in it - but never so tall that the window leaves the screen."""
        win, sc = self.win, self.sc
        win.update_idletasks()
        iw, ih = sc.inner.winfo_reqwidth(), sc.inner.winfo_reqheight()
        sc.canvas.configure(width=iw, height=ih)
        win.update_idletasks()
        over = win.winfo_reqheight() - (sh - 60)
        if over > 0:
            sc.canvas.configure(height=max(int(160 * self.s), ih - over))
            win.update_idletasks()

    def refresh(self):
        """Draw the window again in the main window's (new) colours, keeping what is chosen."""
        if self.alive():
            self.build()

    def build(self):
        C, s = th.C, self.s
        for w in list(self.win.winfo_children()):
            w.destroy()
        self.win.configure(background=C["bg.surface"])
        self.win.title(T("Customize colours"))          # (again: the interface language may have changed)
        st = self.state()
        base = self.base()
        app = self.app
        app._dialog_head(self.win, "Customize colours",
                         "Choose your own colour for each part of BookForge. Every change shows at once in the "
                         "whole window; the picture on the right shows which parts the colour you are changing "
                         "affects.")
        top = tk.Frame(self.win, background=C["bg.surface"])
        top.pack(fill="x", padx=int(16 * s), pady=(int(4 * s), int(8 * s)))
        tk.Label(top, text=T("Colours based on:"), background=C["bg.surface"], foreground=C["text.primary"],
                 font=shell.ui(12, True)).pack(side="left")
        self.base_var = tk.StringVar(value=base)
        for b, label in (("dark", "Dark"), ("light", "Light")):
            ttk.Radiobutton(top, text=T(label), value=b, variable=self.base_var, style=app.S("Card.TRadiobutton"),
                            command=self._base_chosen).pack(side="left", padx=(int(10 * s), 0))
        now = (T("In use now: Custom colours, based on Dark") if st["mode"] == "custom" and base == "dark" else
               T("In use now: Custom colours, based on Light") if st["mode"] == "custom" else
               T("In use now: BookForge's own colours. A change here switches the appearance to Custom colours."))
        tk.Label(top, text=now, background=C["bg.surface"], foreground=C["text.muted"],
                 font=shell.ui(11)).pack(side="left", padx=(int(18 * s), 0))

        # (2.2.0) the footer first, at the bottom, so Reset and Close always show; the rest scrolls when the
        # screen is too low for it (a scaled laptop screen)
        foot = tk.Frame(self.win, background=C["bg.surface"])
        foot.pack(side="bottom", fill="x", padx=int(16 * s), pady=int(14 * s))
        self.sc = shell.ScrollColumn(self.win, bg=C["bg.surface"])
        self.sc.pack(fill="both", expand=True, padx=(int(16 * s), int(4 * s)))
        body = tk.Frame(self.sc.inner, background=C["bg.surface"])
        body.pack(fill="both", expand=True, padx=(0, int(12 * s)))
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        self._build_list(body)
        self._build_editor(body)
        self._build_diagram(body)
        self.reset_btn = ttk.Button(foot, text=T("Reset to Default Colors"),
                                    style=shell.button_style(app, "secondary", C["bg.surface"]), command=self.reset)
        self.reset_btn.pack(side="left")
        self.close_btn = ttk.Button(foot, text=T("Close"), style=shell.button_style(app, "primary", C["bg.surface"]),
                                    command=self.close)
        self.close_btn.pack(side="right")
        self.busy_lab = tk.Label(foot, text="", background=C["bg.surface"], foreground=C["text.warm"],
                                 font=shell.ui(11))
        self.busy_lab.pack(side="left", padx=int(12 * s))
        self.show_role()

    def _build_list(self, parent):
        C, s = th.C, self.s
        box = tk.Frame(parent, background=C["bg.surface_alt"], highlightthickness=1,
                       highlightbackground=C["border.card"])
        box.grid(row=0, column=0, sticky="nsw", padx=(0, int(14 * s)))
        self.rows = {}
        cols = self.colors()
        # (2.3.1) the names as wide as the longest one in the interface language (16 letters cut "Приподнятая
        # поверхность", "Vista previa de la página"...)
        try:
            import tkinter.font as tkfont
            f = tkfont.Font(root=self.win, font=shell.ui(12))
            longest = max(f.measure(T(bc.ROLE_LABEL[r])) for r in bc.ROLE_KEYS)
            name_w = max(16, -(-longest // max(1, f.measure("0"))))
        except (tk.TclError, ValueError):
            name_w = 16
        for group in bc.GROUPS:
            tk.Label(box, text=T(group).upper(), background=C["bg.surface_alt"], foreground=C["text.faint"],
                     font=shell.ui(9.5, True)).pack(anchor="w", padx=int(12 * s), pady=(int(8 * s), int(2 * s)))
            for role in bc.ROLE_KEYS:
                if bc.ROLE_GROUP[role] != group:
                    continue
                row = tk.Frame(box, background=C["bg.surface_alt"], cursor="hand2", takefocus=1,
                               highlightthickness=1, highlightbackground=C["bg.surface_alt"],
                               highlightcolor=C["border.focus"])
                row.pack(fill="x", padx=int(6 * s), pady=1)
                chip = tk.Canvas(row, width=int(22 * s), height=int(22 * s), highlightthickness=0,
                                 background=C["bg.surface_alt"])
                chip.create_rectangle(1, 1, int(21 * s), int(21 * s), fill=cols[role], outline=C["border.strong"])
                chip.pack(side="left", padx=(int(6 * s), int(8 * s)), pady=int(4 * s))
                name = tk.Label(row, text=T(bc.ROLE_LABEL[role]), background=C["bg.surface_alt"],
                                foreground=C["text.primary"], font=shell.ui(12), anchor="w", width=name_w)
                name.pack(side="left")
                code = tk.Label(row, text=cols[role], background=C["bg.surface_alt"], foreground=C["text.muted"],
                                font=(th.MONO, 9))
                code.pack(side="right", padx=int(8 * s))
                for w in (row, chip, name, code):
                    w.bind("<Button-1>", lambda e, r=role: self.select(r))
                row.bind("<Return>", lambda e, r=role: self.select(r))
                row.bind("<space>", lambda e, r=role: self.select(r))
                row.bind("<Up>", lambda e, r=role: self._step_role(r, -1))
                row.bind("<Down>", lambda e, r=role: self._step_role(r, 1))
                self.rows[role] = (row, chip, name, code)
        tk.Frame(box, background=C["bg.surface_alt"], height=int(8 * s)).pack()

    def _build_editor(self, parent):
        C, s = th.C, self.s
        ed = tk.Frame(parent, background=C["bg.surface"])
        ed.grid(row=0, column=1, sticky="nsew")
        self.title_lab = tk.Label(ed, background=C["bg.surface"], foreground=C["text.primary"],
                                  font=shell.ui(15, True), anchor="w")
        self.title_lab.pack(fill="x")
        self.desc_lab = tk.Label(ed, background=C["bg.surface"], foreground=C["text.muted"], font=shell.ui(11.5),
                                 anchor="w", justify="left", wraplength=int(330 * s))
        self.desc_lab.pack(fill="x", pady=(int(2 * s), int(10 * s)))
        now = tk.Frame(ed, background=C["bg.surface"])
        now.pack(fill="x")
        self.now_chip = tk.Canvas(now, width=int(64 * s), height=int(36 * s), highlightthickness=0,
                                  background=C["bg.surface"])
        self.now_chip.pack(side="left")
        self.now_lab = tk.Label(now, background=C["bg.surface"], foreground=C["text.primary"], font=(th.MONO, 11),
                                anchor="w")
        self.now_lab.pack(side="left", padx=int(10 * s))
        self.own_lab = tk.Label(now, background=C["bg.surface"], foreground=C["text.muted"], font=shell.ui(11),
                                anchor="w")
        self.own_lab.pack(side="left")
        tk.Label(ed, text=T("Choose a colour"), background=C["bg.surface"], foreground=C["text.primary"],
                 font=shell.ui(12, True), anchor="w").pack(fill="x", pady=(int(14 * s), int(4 * s)))
        rows = 3
        self.grid = tk.Canvas(ed, width=int(COLS * (SW + 8) * s), height=int(rows * (SW + 8) * s),
                              highlightthickness=1, highlightbackground=C["bg.surface"],
                              highlightcolor=C["border.focus"], background=C["bg.surface"], takefocus=1)
        self.grid.pack(anchor="w")
        self.grid.bind("<Button-1>", self._grid_click)
        self.grid.bind("<Motion>", self._grid_motion)
        self.grid.bind("<Leave>", lambda e: self._set_hover(None))
        for key, d in (("<Left>", -1), ("<Right>", 1), ("<Up>", -COLS), ("<Down>", COLS)):
            self.grid.bind(key, lambda e, d=d: self._move(d))
        self.grid.bind("<Return>", lambda e: self.pick(self.focus_i))
        self.grid.bind("<space>", lambda e: self.pick(self.focus_i))
        self.grid.bind("<FocusIn>", lambda e: self._draw_grid())
        self.grid.bind("<FocusOut>", lambda e: self._draw_grid())
        self.swatch_lab = tk.Label(ed, background=C["bg.surface"], foreground=C["text.muted"], font=shell.ui(11),
                                   anchor="w", justify="left", wraplength=int(330 * s))
        self.swatch_lab.pack(fill="x", pady=(int(4 * s), 0))
        tk.Label(ed, text=T("Custom colour"), background=C["bg.surface"], foreground=C["text.primary"],
                 font=shell.ui(12, True), anchor="w").pack(fill="x", pady=(int(14 * s), int(4 * s)))
        hx = tk.Frame(ed, background=C["bg.surface"])
        hx.pack(fill="x")
        tk.Label(hx, text=T("HEX"), background=C["bg.surface"], foreground=C["text.muted"],
                 font=shell.ui(11)).pack(side="left")
        shell.field_styles(self.app, "colorbox", C["bg.surface"])
        self.hex_entry = ttk.Entry(hx, textvariable=self.hex_var, width=10, style="colorbox.TEntry",
                                   font=(th.MONO, 11))
        self.hex_entry.pack(side="left", padx=(int(8 * s), int(8 * s)))
        self.hex_entry.bind("<Return>", lambda e: self.apply_hex(now=True))
        self.hex_chip = tk.Canvas(hx, width=int(28 * s), height=int(28 * s), highlightthickness=0,
                                  background=C["bg.surface"])
        self.hex_chip.pack(side="left")
        small = shell.button_style(self.app, "secondary", C["bg.surface"], small=True)
        ttk.Button(hx, text=T("More colours..."), style=small, command=self.more_colours).pack(
            side="left", padx=(int(10 * s), 0))
        self.hex_msg = tk.Label(ed, background=C["bg.surface"], foreground=C["text.muted"], font=shell.ui(11),
                                anchor="w", justify="left", wraplength=int(330 * s))
        self.hex_msg.pack(fill="x", pady=(int(4 * s), 0))
        self.read_lab = tk.Label(ed, background=C["bg.surface"], foreground=C["text.warm"], font=shell.ui(11),
                                 anchor="w", justify="left", wraplength=int(330 * s))
        self.read_lab.pack(fill="x", pady=(int(10 * s), 0))

    def _build_diagram(self, parent):
        C, s = th.C, self.s
        right = tk.Frame(parent, background=C["bg.surface"])
        right.grid(row=0, column=2, sticky="nse", padx=(int(14 * s), 0))
        tk.Label(right, text=T("What this colour changes"), background=C["bg.surface"], foreground=C["text.primary"],
                 font=shell.ui(12, True), anchor="w").pack(fill="x", pady=(0, int(4 * s)))
        self.DW, self.DH = int(380 * s * self.diag_k), int(300 * s * self.diag_k)
        self.diagram = tk.Canvas(right, width=self.DW, height=self.DH, highlightthickness=1,
                                 highlightbackground=C["border.card"], background=C["bg.surface"])
        self.diagram.pack()
        self.diag_lab = tk.Label(right, background=C["bg.surface"], foreground=C["text.muted"], font=shell.ui(11),
                                 anchor="w", justify="left", wraplength=self.DW)
        self.diag_lab.pack(fill="x", pady=(int(4 * s), 0))

    # ------------------------------------------------------------ showing the chosen colour
    def select(self, role):
        self.role = role
        self.focus_i = 0
        self.show_role()
        if role in self.rows:
            self.rows[role][0].focus_set()

    def _step_role(self, role, d):
        i = bc.ROLE_KEYS.index(role) + d
        if 0 <= i < len(bc.ROLE_KEYS):
            self.select(bc.ROLE_KEYS[i])

    def show_role(self):
        C = th.C
        for role, (row, chip, name, code) in self.rows.items():
            on = role == self.role
            bg = C["bg.selected"] if on else C["bg.surface_alt"]
            for w in (row, chip, name, code):
                w.configure(background=bg)
            row.configure(highlightbackground=C["accent.primary"] if on else C["bg.surface_alt"])
            name.configure(font=shell.ui(12, on))
        cur = self.current()
        self.title_lab.configure(text=T(bc.ROLE_LABEL[self.role]))
        self.desc_lab.configure(text=T(bc.ROLE_DESC[self.role]))
        self.now_chip.delete("all")
        self.now_chip.create_rectangle(1, 1, self.now_chip.winfo_reqwidth() - 2, self.now_chip.winfo_reqheight() - 2,
                                       fill=cur, outline=C["border.strong"])
        own = bc.defaults(self.base())[self.role]
        self.now_lab.configure(text=cur)
        self.own_lab.configure(text=T("(BookForge's colour)") if cur == own else "")
        self._hex_set_quietly(cur)
        self._draw_grid()
        self._set_hover(None)
        self._readability()
        self.draw_diagram()

    def _readability(self):
        issues = bc.readability(self.base(), self.colors(), self.role)
        if issues:
            lines = [T("Some text may be hard to read with this colour:")]
            for what, ratio, need in issues[:3]:
                lines.append(f"• {T(what)}: {ratio}:1 ({T('needs')} {need}:1)")
            self.read_lab.configure(text="⚠ " + "\n".join(lines))
        else:
            self.read_lab.configure(text="")

    # ------------------------------------------------------------ the 15 swatches
    def swatches(self):
        return bc.swatches(self.role, self.base())

    def _cell(self, i):
        s = self.s
        r, c = divmod(i, COLS)
        x0, y0 = int((c * (SW + 8) + 4) * s), int((r * (SW + 8) + 4) * s)
        return x0, y0, x0 + int(SW * s), y0 + int(SW * s)

    def _draw_grid(self):
        C = th.C
        g = self.grid
        g.delete("all")
        cur = self.current()
        has_focus = self.win.focus_get() is g if self.alive() else False
        for i, col in enumerate(self.swatches()):
            x0, y0, x1, y1 = self._cell(i)
            if col == cur:
                g.create_rectangle(x0 - 3, y0 - 3, x1 + 3, y1 + 3, outline=C["accent.primary"], width=2)
            g.create_rectangle(x0, y0, x1, y1, fill=col, outline=C["border.strong"], tags=(f"sw{i}",))
            if i == 0:
                g.create_text((x0 + x1) / 2, (y0 + y1) / 2, text="★",
                              fill=max(("#000000", "#FFFFFF"), key=lambda ink: bc.contrast(ink, col)),
                              font=(th.UI, 9))
            if has_focus and i == self.focus_i:
                g.create_rectangle(x0 - 5, y0 - 5, x1 + 5, y1 + 5, outline=C["border.focus"], width=1, dash=(2, 2))

    def _hit(self, x, y):
        for i in range(len(self.swatches())):
            x0, y0, x1, y1 = self._cell(i)
            if x0 <= x <= x1 and y0 <= y <= y1:
                return i
        return None

    def _grid_click(self, e):
        i = self._hit(e.x, e.y)
        self.grid.focus_set()
        if i is not None:
            self.focus_i = i
            self.pick(i)

    def _grid_motion(self, e):
        self._set_hover(self._hit(e.x, e.y))

    def _set_hover(self, i):
        self.hover_i = i
        sw = self.swatches()
        k = i if i is not None else (self.focus_i if self.alive() and self.win.focus_get() is self.grid else None)
        if k is None:
            self.swatch_lab.configure(text=T("Point at a colour (or move to it with the arrow keys) to see its HEX "
                                             "value. The first (★) is BookForge's own colour."))
        else:
            self.swatch_lab.configure(text=f"{sw[k]}" + ("   " + T("(BookForge's colour)") if k == 0 else ""))

    def _move(self, d):
        n = len(self.swatches())
        self.focus_i = max(0, min(n - 1, self.focus_i + d))
        self._draw_grid()
        self._set_hover(None)
        return "break"

    def pick(self, i):
        sw = self.swatches()
        if 0 <= i < len(sw):
            self.set_color(sw[i])

    # ------------------------------------------------------------ Custom HEX
    def _hex_set_quietly(self, value):
        self._quiet = True
        try:
            self.hex_var.set(value)
        finally:
            self._quiet = False
        self._hex_feedback()

    def _hex_feedback(self):
        """What the HEX box says about what is typed in it (nothing is changed here)."""
        C = th.C
        text = self.hex_var.get()
        v = bc.parse_hex(text)
        self.hex_chip.delete("all")
        w = self.hex_chip.winfo_reqwidth()
        if v:
            self.hex_chip.create_rectangle(1, 1, w - 2, w - 2, fill=v, outline=C["border.strong"])
            if v == self.current():
                self.hex_msg.configure(text=T("This is the colour in use."), foreground=C["text.muted"])
            else:
                self.hex_msg.configure(text="✓ " + T("A valid colour: it is used in a moment (or press Enter)."),
                                       foreground=C["state.success"])
        else:
            self.hex_chip.create_rectangle(1, 1, w - 2, w - 2, fill=C["bg.surface"], outline=C["border.strong"],
                                           dash=(2, 2))
            self.hex_chip.create_line(6, 6, w - 7, w - 7, fill=C["state.error"], width=2)
            self.hex_msg.configure(text=T("Type 6 characters from 0-9 and A-F, with or without #, for example "
                                          "#40D3BA. Nothing changes until the value is valid."),
                                   foreground=C["state.error"])
        return v

    def _hex_typed(self):
        if getattr(self, "_quiet", False) or not self.alive():
            return
        v = self._hex_feedback()
        if self._hex_job:
            self.win.after_cancel(self._hex_job)
            self._hex_job = None
        if v and v != self.current():
            self._hex_job = self.win.after(700, self.apply_hex)

    def apply_hex(self, now=False):
        """Use the colour typed in the HEX box - only when it is a valid six-digit HEX value."""
        self._hex_job = None
        v = bc.parse_hex(self.hex_var.get())
        if v is None:
            self._hex_feedback()
            try:
                self.win.bell()
            except tk.TclError:
                pass
            return False
        if v != self.current():
            self.set_color(v)
        return True

    def more_colours(self):
        from tkinter import colorchooser
        try:
            got = colorchooser.askcolor(color=self.current(), parent=self.win, title=T(bc.ROLE_LABEL[self.role]))
        except tk.TclError:
            return
        v = bc.parse_hex(got[1]) if got and got[1] else None
        if v:
            self.set_color(v)

    # ------------------------------------------------------------ changes
    def set_color(self, value):
        v = bc.parse_hex(value)
        if v is None:
            return False
        self.app.set_custom_color(self.base(), self.role, v)
        if self.alive():
            self._update_after_change()
        return True

    def _update_after_change(self):
        cols = self.colors()
        for role, (_row, chip, _name, code) in self.rows.items():
            chip.itemconfigure("all", fill=cols[role])
            code.configure(text=cols[role])
        self.show_role()
        self.busy_lab.configure(text=T("The colours are used when the current job finishes.")
                                if self.app.busy else "")

    def _base_chosen(self):
        b = self.base_var.get()
        if b in bc.BASES:
            self.app.use_custom_base(b)
            if self.alive():
                self.refresh()

    def reset(self):
        base = self.base()
        if not messagebox.askyesno(
                T("Reset to Default Colors"),
                T("Put all ten colours of the Custom set based on Dark back to BookForge's own colours?") if
                base == "dark" else
                T("Put all ten colours of the Custom set based on Light back to BookForge's own colours?"),
                parent=self.win):
            return False
        self.app.reset_custom_colors(base)
        if self.alive():
            self._update_after_change()
        return True

    # ------------------------------------------------------------ the picture of the window
    def draw_diagram(self):
        """A small BookForge window in the colours being edited; the parts the chosen colour changes are outlined
        and named."""
        t = self.edited_theme()
        c = self.diagram
        c.delete("all")
        W, H, s = self.DW, self.DH, self.s
        regions = {k: [] for k in bc.ROLE_KEYS}

        def rect(x0, y0, x1, y1, fill, outline="", role=None, **kw):
            c.create_rectangle(x0, y0, x1, y1, fill=fill, outline=outline, **kw)
            if role:
                regions[role].append((x0, y0, x1, y1))

        def bar(x0, y, w, h, fill, role=None):
            rect(x0, y, x0 + w, y + h, fill, role=role)

        u = s
        rect(0, 0, W, H, t["bg.app"])
        regions["app_bg"].append((79 * u, 50 * u, W, H))          # (the window around the card)
        rect(0, 0, W, 26 * u, t["bg.head"], role="surface")                                    # top bar
        bar(10 * u, 9 * u, 52 * u, 8 * u, t["text.primary"], role="text")                       # "BookForge"
        rect(W - 70 * u, 6 * u, W - 10 * u, 20 * u, t["bg.button"], t["border.card"], role="raised")
        rect(0, 26 * u, W, 50 * u, t["nav.bg"], role="surface")                                 # steps bar
        rect(0, 49 * u, W, 50 * u, t["border.card"], role="border")
        x = 10 * u
        for i in range(4):
            if i == 1:
                rect(x - 4 * u, 29 * u, x + 54 * u, 47 * u, t["nav.active_bg"], role="selected")
                rect(x - 4 * u, 45 * u, x + 54 * u, 47 * u, t["nav.active_border"], role="action")
                bar(x, 35 * u, 42 * u, 6 * u, t["nav.active_text"], role="text")
            else:
                bar(x, 35 * u, 42 * u, 6 * u, t["nav.text"], role="text2")
            x += 66 * u
        rect(0, 50 * u, 78 * u, H, t["bg.sidebar"], role="surface")                              # sidebar
        rect(78 * u, 50 * u, 79 * u, H, t["border.card"], role="border")
        y = 62 * u
        for i in range(5):
            if i == 0:
                rect(6 * u, y - 4 * u, 72 * u, y + 10 * u, t["bg.selected"], role="selected")
                bar(12 * u, y, 46 * u, 6 * u, t["text.primary"], role="text")
            else:
                bar(12 * u, y, 40 * u, 5 * u, t["nav.text"], role="text2")
            y += 20 * u
        # a card on the window
        cx0, cy0, cx1, cy1 = 96 * u, 66 * u, W - 16 * u, H - 18 * u
        rect(cx0, cy0, cx1, cy1, t["bg.surface"], t["border.card"], role="surface")
        regions["border"].append((cx0, cy0, cx1, cy1))
        bar(cx0 + 12 * u, cy0 + 12 * u, 120 * u, 9 * u, t["text.primary"], role="text")          # heading
        bar(cx0 + 12 * u, cy0 + 28 * u, 150 * u, 5 * u, t["text.muted"], role="text2")           # hint
        bar(cx0 + 12 * u, cy0 + 37 * u, 110 * u, 5 * u, t["text.muted"], role="text2")
        # a raised panel with a field and a tick box
        px0, py0, px1, py1 = cx0 + 12 * u, cy0 + 52 * u, cx0 + 158 * u, cy0 + 120 * u
        rect(px0, py0, px1, py1, t["bg.surface_alt"], t["border.subtle"], role="raised")
        rect(px0 + 10 * u, py0 + 10 * u, px1 - 10 * u, py0 + 28 * u, t["bg.input"], t["border.strong"],
             role="border")
        bar(px0 + 16 * u, py0 + 17 * u, 60 * u, 5 * u, t["text.primary"], role="text")
        rect(px0 + 10 * u, py0 + 40 * u, px0 + 22 * u, py0 + 52 * u, t["accent.primary"], role="action")
        c.create_line(px0 + 12.5 * u, py0 + 46 * u, px0 + 15.5 * u, py0 + 49 * u, px0 + 20 * u, py0 + 43 * u,
                      fill=t["text.on_accent"], width=max(1, int(1.6 * u)))
        bar(px0 + 28 * u, py0 + 43 * u, 70 * u, 5 * u, t["text.primary"], role="text")
        # a gold tip
        bar(cx0 + 12 * u, cy0 + 132 * u, 8 * u, 8 * u, t["accent.warm"], role="gold")
        bar(cx0 + 24 * u, cy0 + 133 * u, 120 * u, 5 * u, t["text.warm"], role="gold")
        # a link
        bar(cx0 + 12 * u, cy0 + 150 * u, 70 * u, 5 * u, t["text.accent"], role="action")
        # buttons: secondary and primary
        by = cy1 - 30 * u
        rect(cx0 + 12 * u, by, cx0 + 82 * u, by + 20 * u, t["bg.button"], t["border.card"], role="raised")
        bar(cx0 + 24 * u, by + 8 * u, 46 * u, 5 * u, t["text.primary"], role="text")
        rect(cx0 + 90 * u, by, cx0 + 170 * u, by + 20 * u, t["accent.button"], role="action")
        bar(cx0 + 104 * u, by + 8 * u, 52 * u, 5 * u, t["text.on_button"])
        # the page preview
        gx0, gy0, gx1, gy1 = cx1 - 96 * u, cy0 + 14 * u, cx1 - 14 * u, cy0 + 126 * u
        rect(gx0 + 3 * u, gy0 + 3 * u, gx1 + 3 * u, gy1 + 3 * u, t["bg.page_edge"])
        rect(gx0, gy0, gx1, gy1, t["bg.page"], t["bg.page_edge"], role="page")
        yy = gy0 + 12 * u
        for i in range(8):
            bar(gx0 + 10 * u, yy, (62 if i % 3 else 48) * u, 3 * u, t["text.page_ink"])
            yy += 10 * u
        self._regions = regions
        self._outline(regions[self.role])
        self.diag_lab.configure(text=T(bc.ROLE_LABEL[self.role]) + ": " + T(bc.ROLE_DESC[self.role]))

    def _outline(self, boxes):
        """Point out the parts in the picture: a dashed double line (black and white, seen on any colour) around
        each, and the colour's name once."""
        c = self.diagram
        u = self.s
        for (x0, y0, x1, y1) in boxes:
            c.create_rectangle(x0 + 1, y0 + 1, x1 - 1, y1 - 1, outline="#FFFFFF", width=3, tags=("hl",))
            c.create_rectangle(x0 + 1, y0 + 1, x1 - 1, y1 - 1, outline="#000000", width=1, dash=(4, 3), tags=("hl",))
        if boxes:
            # the name, beside the largest part (above it, or below it when there is no room), never over it
            x0, y0, x1, y1 = max(boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
            tid = c.create_text(0, 0, text=T(bc.ROLE_LABEL[self.role]), anchor="nw", fill="#FFFFFF",
                                font=shell.ui(10, True), tags=("hl",))
            bx = c.bbox(tid)
            tw, th_ = bx[2] - bx[0] + 10 * u, bx[3] - bx[1] + 6 * u
            if y0 - th_ - 3 * u >= 0:
                ty = y0 - th_ - 3 * u
            elif y1 + th_ + 3 * u <= self.DH:
                ty = y1 + 3 * u
            else:
                ty = y0 + 3 * u
            tx = max(2 * u, min(x0, self.DW - tw - 2 * u))
            c.coords(tid, tx + 5 * u, ty + 3 * u)
            back = c.create_rectangle(tx, ty, tx + tw, ty + th_, fill="#111111", outline="#FFFFFF", tags=("hl",))
            c.tag_lower(back, tid)
