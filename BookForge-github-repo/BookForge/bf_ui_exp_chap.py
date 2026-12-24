"""Chapters as cards (BookForge 3.0, Experimental layout, Chapters & Contents): each chapter a card you can drag into order,
beside today's list. A card is a row of that list drawn another way: choosing, ticking, renaming and moving are the list's own."""
import tkinter as tk
from tkinter import ttk

import bf_theme as th
import bf_ui_shell as shell
from bf_i18n import T

MANY = 60                                                 # (more chapters than this: the list first)


class Cards:
    def __init__(self, app):
        self.app = app
        s = self.s = shell.scaling(app)
        C = th.C
        tf = self.table = app.ctree.master
        lst = tf.master
        bar = ttk.Frame(lst, style="chap.Card.TFrame")
        info = tf.grid_info()
        for w in lst.grid_slaves():                       # (a row for Cards / List above the list)
            r = int(w.grid_info()["row"])
            if r >= int(info["row"]):
                w.grid_configure(row=r + 1)
        lst.rowconfigure(int(info["row"]), weight=0)
        lst.rowconfigure(int(info["row"]) + 1, weight=1)
        bar.grid(row=int(info["row"]), column=0, sticky="we", pady=(0, int(6 * s)))
        self.want = app._ui_prefs().get("chapter_view")   # "cards", "list" or None: by how many there are
        self.view = tk.StringVar(value="cards")
        shell.Segmented(bar, [("cards", T("Cards"), "layers"), ("list", T("List"), "list")], self.view, self._chosen).pack(
            side="left", fill="x", expand=True)
        self.f = tk.Frame(lst, background=C["bg.surface"])
        self.f.grid(row=int(info["row"]) + 1, column=0, sticky="nsew")
        self.f.rowconfigure(0, weight=1)
        self.f.columnconfigure(0, weight=1)
        self.cv = tk.Canvas(self.f, background=C["bg.surface"], highlightthickness=0, height=int(380 * s), takefocus=1)
        self.cv.grid(row=0, column=0, sticky="nsew")
        self.vsb = ttk.Scrollbar(self.f, orient="vertical", command=self.cv.yview, style="Bf.Vertical.TScrollbar")
        self.cv.configure(yscrollcommand=self._scroll)
        self.cv.bf_wheel = self._wheel
        self.boxes, self.sig, self.press = [], None, None
        cv = self.cv
        cv.bind("<Configure>", lambda e: self.draw())
        cv.bind("<Button-1>", self._down)
        cv.bind("<B1-Motion>", self._drag)
        cv.bind("<ButtonRelease-1>", self._up)
        cv.bind("<Double-Button-1>", self._double)
        for key, d in (("<Left>", -1), ("<Right>", 1), ("<Up>", "up"), ("<Down>", "down")):
            cv.bind(key, lambda e, d=d: self._key(d))
        for key, d in (("<Alt-Left>", -1), ("<Alt-Right>", 1), ("<Alt-Up>", -1), ("<Alt-Down>", 1)):
            cv.bind(key, lambda e, d=d: (app.move_ch(d), "break")[1])
        cv.bind("<space>", lambda e: (app.toggle_ch(), "break")[1])
        cv.bind("<Return>", lambda e: self.open())
        cv.bind("<F2>", lambda e: self.rename())
        cv.bind("<FocusIn>", lambda e: self.draw())
        cv.bind("<FocusOut>", lambda e: self.draw())
        self.show()
        self._tick()

    # ---- which view
    def shown(self):
        v = self.want
        if v is None:
            v = "list" if self.app.book is not None and len(self.app.book.chapters) > MANY else "cards"
        return "list" if self.app.book is not None and getattr(self.app.book, "fixed_pdf", "") else v

    def _chosen(self, *_a):
        self.want = self.view.get()
        self.app._ui_prefs()["chapter_view"] = self.want
        self.app._save_ui_prefs()
        self.show()

    def show(self):
        v = self.shown()
        if self.view.get() != v:
            self.view.set(v)
        if v == "cards":
            self.table.grid_remove()
            self.f.grid()
        else:
            self.f.grid_remove()
            self.table.grid()

    def _tick(self):
        try:
            if not self.cv.winfo_exists():
                return
            if self.cv.winfo_ismapped() or self.table.winfo_ismapped():
                if self.shown() != ("cards" if self.f.winfo_manager() else "list"):
                    self.show()
                # (in one call for the whole list: while a book is being made every single call waits its turn, and with many
                # chapters the window stood still - 3.0.1)
                t = self.app.ctree
                sig = str(t.tk.eval(f"set _bf {{}}; foreach i [{t._w} children {{}}] {{lappend _bf $i [{t._w} item $i -values]}}; "
                                    f"list $_bf [{t._w} selection]"))
                if sig != self.sig and self.press is None:
                    self.sig = sig
                    self.draw()
            self.cv.after(250, self._tick)
        except tk.TclError:
            pass

    # ---- drawing
    def _scroll(self, a, b):
        self.vsb.set(a, b)
        if float(a) <= 0 and float(b) >= 1:
            self.vsb.grid_remove()
        else:
            self.vsb.grid(row=0, column=1, sticky="ns")

    def _wheel(self, delta):
        a, b = self.cv.yview()
        if a <= 0 and b >= 1:
            return False
        self.cv.yview_scroll(-1 if delta > 0 else 1, "units")
        return True

    def draw(self):
        cv, C, s, app = self.cv, th.C, self.s, self.app
        try:
            W = cv.winfo_width()
        except tk.TclError:
            return
        if W < 60:
            return
        cv.delete("all")
        gap, h = int(10 * s), int(104 * s)
        n = max(1, int((W + gap) // int(190 * s)))
        w = (W - gap * (n - 1)) // n
        self.cols, self.boxes = n, []
        x, y, col = 0, 0, 0
        chosen = set(app.ctree.selection())
        focus = shell.has_focus(cv)
        for iid in app.ctree.get_children():
            on, num, title, starts, words = app.ctree.item(iid, "values")
            part = str(num) == "PART"
            if part and col:                              # (a part starts a new row, and is as wide as the page)
                x, col, y = 0, 0, y + h + gap
            ww, hh = (W, int(44 * s)) if part else (w, h)
            sel = iid in chosen
            off = on != "\u2714"
            edge = C["accent.primary"] if sel else C["border.card"]
            cv.create_image(x, y, anchor="nw", image=shell.rounded(ww, hh, int(10 * s), C["bg.selected"] if sel else
                                                                   C["bg.surface_alt"], edge, C["bg.surface"], bw=2 if sel and focus else 1))
            ink = C["text.disabled"] if off else C["text.primary"]
            pad = int(11 * s)
            box = shell.icon("check", int(13 * s), C["accent.primary"] if not off else C["text.disabled"])
            cv.create_rectangle(x + ww - pad - 17 * s, y + pad - 2, x + ww - pad, y + pad + 15 * s, outline=C["border.strong"],
                                fill=C["bg.input"])
            if not off:
                cv.create_image(x + ww - pad - 8.5 * s, y + pad - 2 + 8.5 * s, image=box)
            tick = (x + ww - pad - 24 * s, y, x + ww, y + pad + 22 * s)
            room = int(ww - 2 * pad - 24 * s)
            if part:
                cv.create_text(x + pad, y + hh / 2, anchor="w", text=shell.fit_text(cv, title, shell.ui(12, True), room),
                               font=shell.ui(12, True), fill=ink)
            else:
                cv.create_text(x + pad, y + pad, anchor="nw", text=num if str(num) != "-" else "", font=shell.ui(10, True),
                               fill=C["accent.primary"] if not off else C["text.disabled"])
                cv.create_text(x + pad, y + pad + 16 * s, anchor="nw", text=shell.fit_text(cv, title, shell.ui(12, True), room + int(20 * s)),
                               font=shell.ui(12, True), fill=ink)
                cv.create_text(x + pad, y + pad + 36 * s, anchor="nw", width=ww - 2 * pad, text=two_lines(cv, starts, ww - 2 * pad),
                               font=shell.ui(10), fill=C["text.disabled"] if off else C["text.muted"])
                cv.create_text(x + ww - pad, y + hh - pad, anchor="se", text=T("{0} words").format(words), font=shell.ui(9.5),
                               fill=C["text.disabled"] if off else C["text.faint"])
            self.boxes.append((x, y, x + ww, y + hh, iid, tick))
            if part:
                y += hh + gap
            else:
                col += 1
                x += w + gap
                if col == n:
                    x, col, y = 0, 0, y + h + gap
        if col:
            y += h + gap
        if not self.boxes:
            cv.create_text(int(10 * s), int(14 * s), anchor="nw", width=W - 20, text=T("No chapters yet - pick a source on the Import "
                                                                                      "Book step."), font=shell.ui(11), fill=C["text.muted"])
        cv.configure(scrollregion=(0, 0, W, max(y, 10)), height=int(min(max(y, 120 * s), 460 * s)))

    # ---- the mouse and the keys
    def _at(self, e):
        x, y = self.cv.canvasx(e.x), self.cv.canvasy(e.y)
        return next((b for b in self.boxes if b[0] <= x <= b[2] and b[1] <= y <= b[3]), None), x, y

    def _down(self, e):
        self.cv.focus_set()
        b, x, y = self._at(e)
        if b is None:
            return
        app = self.app
        if e.state & 0x0005:                              # (Shift or Ctrl + click: several, as in the list)
            now = list(app.ctree.selection())
            app.ctree.selection_set([i for i in now if i != b[4]] if b[4] in now else now + [b[4]])
        else:
            app.ctree.selection_set(b[4])
            app.ctree.focus(b[4])
        t = b[5]
        if t[0] <= x <= t[2] and t[1] <= y <= t[3]:
            app.toggle_ch()
            return
        self.press = (x, y, b, False, None)

    def _place(self, x, y):
        """The card a dragged one would take the place of: (its row, before it or after it)."""
        best = None
        for b in self.boxes:
            cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            d = (cx - x) ** 2 + ((cy - y) * 2.2) ** 2
            if best is None or d < best[0]:
                best = (d, b, x > cx if b[2] - b[0] < self.cv.winfo_width() * 0.9 else y > cy)
        return best[1:] if best else None

    def _drag(self, e):
        if self.press is None:
            return
        x0, y0, b, on, _to = self.press
        _b, x, y = self._at(e)
        if not on and abs(x - x0) + abs(y - y0) < 8:
            return
        cv, C = self.cv, th.C
        to = self._place(x, y)
        self.press = (x0, y0, b, True, to)
        cv.configure(cursor="fleur")
        cv.delete("drag")
        if e.y < 24:
            cv.yview_scroll(-1, "units")
        elif e.y > cv.winfo_height() - 24:
            cv.yview_scroll(1, "units")
        cv.create_rectangle(x - (x0 - b[0]), y - (y0 - b[1]), x + (b[2] - x0), y + (b[3] - y0), outline=C["accent.primary"], width=2,
                            dash=(4, 3), tags="drag")
        if to:
            q, after = to
            if q[2] - q[0] >= cv.winfo_width() * 0.9:
                yy = q[3] + 5 if after else q[1] - 5
                cv.create_line(q[0], yy, q[2], yy, fill=C["accent.primary"], width=4, tags="drag")
            else:
                xx = q[2] + 5 if after else q[0] - 5
                cv.create_line(xx, q[1], xx, q[3], fill=C["accent.primary"], width=4, tags="drag")

    def _up(self, e):
        press, self.press = self.press, None
        self.cv.configure(cursor="")
        self.cv.delete("drag")
        if press is None or not press[3] or press[4] is None:
            self.sig = None
            return
        i, (q, after) = int(press[2][4]), press[4]
        j = int(q[4]) + (1 if after else 0)
        if j > i:
            j -= 1
        self.move(i, j)

    def move(self, i, j):
        """Chapter i to place j, the way the list's own drag does it."""
        app = self.app
        if i == j or not app.book or not 0 <= j < len(app.book.chapters):
            return
        step = 1 if j > i else -1
        for k in range(i, j, step):
            app.swap_chapters(k, k + step)
        app.ctree.selection_set(str(j))
        app._changed()
        app._say(T("Chapter moved. “Undo all changes” puts the chapters back as they were found."))

    def _double(self, e):
        self.press = None
        b, _x, _y = self._at(e)
        if b is not None:
            self.open()

    def open(self):
        """The chapter in the Book Editor."""
        app = self.app
        sel = app._sel()
        if len(sel) != 1:
            return "break"
        app.shelf.select([k for k, _l, _c in th.TABS].index("edit"))
        app.editor.select(sel[0])
        return "break"

    def rename(self):
        """A new title, typed on the card."""
        app, cv = self.app, self.cv
        sel = app._sel()
        b = next((b for b in self.boxes if len(sel) == 1 and b[4] == str(sel[0])), None)
        if b is None:
            return "break"
        ch = app.book.chapters[sel[0]]
        var = tk.StringVar(value=ch.title)
        ent = ttk.Entry(cv, textvariable=var, style="chap.TEntry")
        item = cv.create_window(b[0] + 6, b[1] + 22 * self.s, anchor="nw", window=ent, width=b[2] - b[0] - 12)
        ent.focus_set()
        ent.selection_range(0, "end")
        self.entry = ent

        def done(keep):
            try:
                text = var.get().strip()
                cv.delete(item)
                ent.destroy()
            except tk.TclError:
                return
            if keep and text and text != ch.title:
                ch.title = text
                app._changed()
            cv.focus_set()
        ent.bind("<Return>", lambda e: done(True))
        ent.bind("<Escape>", lambda e: done(False))
        ent.bind("<FocusOut>", lambda e: done(True))
        return "break"

    def _key(self, d):
        rows = [b[4] for b in self.boxes]
        if not rows:
            return "break"
        now = self.app.ctree.selection()
        i = rows.index(now[0]) if now and now[0] in rows else 0
        if d == "up":
            d = -self.cols
        elif d == "down":
            d = self.cols
        i = max(0, min(len(rows) - 1, i + d))
        self.app.ctree.selection_set(rows[i])
        b = self.boxes[i]
        top, H = self.cv.canvasy(0), self.cv.winfo_height()
        total = float(str(self.cv.cget("scrollregion")).split()[3])
        if b[1] < top or b[3] > top + H:
            self.cv.yview_moveto(max(0.0, (b[1] - 10) / total))
        self.sig = None
        return "break"


def two_lines(cv, text, room):
    """The words that fit in two lines of a card."""
    words, lines, line = str(text).split(), [], ""
    f = shell.ui(10)
    for w in words:
        t = f"{line} {w}".strip()
        if line and shell.fit_text(cv, t, f, room) != t:
            lines.append(line)
            line = w
            if len(lines) == 2:
                break
        else:
            line = t
    else:
        lines.append(line)
        return "\n".join(lines[:2])
    return lines[0] + "\n" + shell.fit_text(cv, lines[1] + " …", f, room)
