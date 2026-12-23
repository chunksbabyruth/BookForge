"""Checking in the Experimental layout (BookForge 3.0), with Forgemaster's own checks (bf_forge): the health bar at the top, its
findings pinned to the page they are about, a fix shown before it is kept, and a short check before the files are made.
Forgemaster's window is still there for everything else."""
import copy
import os
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk

import bf_design
import bf_forge
import bf_i18n
import bf_theme as th
import bf_ui_exp_design
import bf_ui_forge
import bf_ui_shell as shell
from bf_i18n import T

LOOK = ("must", "should")                                # the findings the health bar counts and the page shows


class Health:
    """app.exp_check: checks the book in the background a moment after something changed."""

    def __init__(self, app):
        self.app, self.tag = app, app.exp_health
        self.items, self.fresh, self.sig, self.changed, self.busy = [], False, None, 0.0, False
        self.q, self.win = queue.Queue(), None
        self.done_once = False
        self._tick()

    # ---- the check itself
    def _now(self):
        app = self.app
        st = bf_ui_forge.forge_state(app)
        return (id(app.book), app.__dict__.get("book_rev", 0), app.__dict__.get("_set_n", 0), id(app.__dict__.get("exact")),
                tuple(st.get("ignored") or ()), len(st.get("words") or ()))

    def _tick(self):
        try:
            if not self.tag.winfo_exists():
                return
            sig = self._now()
            now = time.time()
            if sig != self.__dict__.get("seen"):
                self.seen, self.changed = sig, now
            elif sig != self.sig and not self.busy and not self.app.busy and now - self.changed > 0.9:
                self.sig = sig
                self.check()
            self._take()
            self.tag.after(350, self._tick)
        except tk.TclError:
            pass

    def check(self):
        app = self.app
        if app.book is None:
            self.items, self.done_once = [], False
            self.show()
            return
        try:
            ctx = app.forge_context()
        except Exception:                                       # noqa: BLE001  (a setting half typed: checked again later)
            return
        ignored = set(bf_ui_forge.forge_state(app).get("ignored") or [])
        self.busy = True

        def work(sig=self.sig):
            try:
                got = [it for it in bf_forge.check(ctx) if it.id not in ignored]
                self.q.put((sig, got, ctx.fresh()))
            except Exception as e:                              # noqa: BLE001
                self.q.put((sig, e, False))
        threading.Thread(target=work, daemon=True).start()

    def _take(self):
        try:
            while True:
                sig, got, fresh = self.q.get_nowait()
                self.busy = False
                if isinstance(got, Exception):
                    continue
                self.items, self.fresh, self.done_once = got, fresh, True
                self.show()
        except queue.Empty:
            pass

    def wait(self, limit=20.0):
        """(Before printing) the findings for the book exactly as it is now, checked at once if they aren't up to date."""
        app = self.app
        if app.book is None:
            return []
        ignored = set(bf_ui_forge.forge_state(app).get("ignored") or [])
        ctx = app.forge_context()
        self.items = [it for it in bf_forge.check(ctx) if it.id not in ignored]
        self.fresh, self.sig, self.seen, self.done_once = ctx.fresh(), self._now(), self._now(), True
        self.show()
        return self.items

    # ---- showing it
    def show(self):
        n = len([it for it in self.items if it.level in LOOK])
        if self.app.book is None or not self.done_once:
            text, ic = T("Check the book"), "check"
        elif n:
            text, ic = (T("1 thing to look at") if n == 1 else T("{0} things to look at").format(n)), "info"
        else:
            text, ic = T("Nothing needs fixing."), "check"
        try:
            self.tag.set_text(text, ic)
        except TypeError:
            self.tag.set_text(text)
        self.app._fit_header_soon()
        self.pin()
        if self.win is not None and self.win.alive():
            self.win.fill()

    def pin(self):
        """8B: findings about pages, on the pages they are about (from the last preview, while it is up to date)."""
        app = self.app
        for lp in (app.exp_design.lp, app.exp_editor.lp):
            notes = []
            pg = lp.pages
            if pg is not None and self.fresh and app.__dict__.get("exact"):
                ch = next((c for c in app.book.chapters if c.uid == pg.job["uid"]), None) if app.book is not None else None
                start = dict(app.exact.get("chapter_pages") or []).get(id(ch))
                first = next((p[0] for p in pg.places if p[5] == "title"), pg.first)
                for it in self.items:
                    for p in it.pages if start else ():
                        at = p - start + first
                        if it.level != "note" and pg.first <= at <= pg.n:
                            notes.append((None, at, T(it.what), "warn" if it.level in LOOK else "info", lambda it=it: self.see(it)))
            lp.set_notes(notes)

    def toggle(self):
        if self.app.book is None:
            self.app._say(T("Read a book first (Import Book): then BookForge can check it."), kind="info")
            return None
        if self.win is not None and self.win.alive():
            self.win.close()
            return None
        self.win = Panel(self)
        return self.win

    # ---- one finding
    def go(self, it):
        if it.keys:
            self.app.forge_go(it.keys[0])
        elif it.pages:
            self.app.go_to_preview_page(it.pages[0])

    def leave(self, it):
        st = bf_ui_forge.forge_state(self.app)
        st["ignored"] = sorted(set(st.get("ignored") or []) | {it.id})
        bf_ui_forge.keep_unsaved(self.app)

    def see(self, it):
        """8D: the page before and after the fix, then keep it or not. A fix that can't be shown is described."""
        app = self.app
        if not it.changes or it.locked:
            self.go(it)
            return None
        if app.busy:
            app._say(T("BookForge is busy: try again when it has finished."), kind="warn")
            return None
        if app._ui_prefs().get("compare_off"):
            self.apply(it)
            return None
        new = {c.key: c.after for c in it.changes if c.kind == "setting"}
        pages = [c for c in it.changes if c.kind == "page"]
        if pages or (it.pages and self.fresh):
            before, after = self._whole(it, new, pages)
        elif it.step in ("lay", "chap", "info", "front"):
            before, after = bf_ui_exp_design.both(app.exp_design.job, new)
        else:
            before = after = None
        words = T(it.why) + "  " + T("Fix:") + " " + (T(it.fix) if it.fix else "; ".join(
            T(bf_forge.label(k)) + ": " + T(bf_forge.shown(v)) for k, v in new.items()))
        self.compare = bf_ui_exp_design.Compare(app, T(it.what), before, after, lambda: self.apply(it), "Keep the fix",
                                                "Don't change it", note=words)
        return self.compare

    def _whole(self, it, new, pages):
        """The page of the last preview, and that page of the book made again with the fix (the whole book: a fix on one page
        can move the next ones)."""
        app = self.app
        n = it.pages[0] if it.pages else int(pages[0].key)
        pdf = (app.__dict__.get("exact") or {}).get("pdf")
        s = dict(app.collect(), **new)
        book = copy.copy(app.book)
        if pages:
            designs = copy.deepcopy(getattr(book, "designs", None) or {})
            designs["changes"] = copy.deepcopy(bf_design.changes_of(app.book)) + [copy.deepcopy(c.data) for c in pages]
            book.designs = designs

        def shot(path, size):
            import bf_pdfin
            import pypdfium2 as pdfium
            with open(path, "rb") as f:
                data = f.read()
            with bf_pdfin.PDFIUM_LOCK:
                d = pdfium.PdfDocument(data)
                try:
                    p = d[min(n, len(d)) - 1]
                    return p.render(scale=min(size[0] / p.get_width(), size[1] / p.get_height()) * 0.96).to_pil().convert("RGB")
                finally:
                    d.close()

        def after(folder, size):
            import bf_pdf
            from bf_core import apply_info
            out = os.path.join(folder, "after.pdf")
            bf_pdf.build_pdf(apply_info(book, s), dict(s, _anchors=True), out, log=lambda *a: None)
            return shot(out, size)
        return (lambda folder, size: shot(pdf, size)) if pdf else None, after

    def apply(self, it):
        """Make the fix as Forgemaster does (its Undo takes it back), and the preview again if it was up to date."""
        app = self.app
        fresh = self.fresh
        st = bf_ui_forge.forge_state(app)
        if not st.get("undo"):
            st["undo"] = {"settings": app.collect(), "changes": copy.deepcopy(bf_design.changes_of(app.book)), "made": []}
        made, reread = app.forge_apply(it.changes)
        st.setdefault("undo", {}).setdefault("made", []).extend(made)
        if reread:
            app.forge_reread()
        elif made and fresh:
            app.panel_preview()
        app._say(T("Fixed: {0}").format(T(it.what)) if made else T("Nothing was changed."), kind="ok" if made else "info")
        return made


class Panel:
    """The health bar's list: what was found, most important first."""

    def __init__(self, health):
        self.h, self.app = health, health.app
        app = self.app
        s = self.s = shell.scaling(app)
        C = th.C
        w = self.w = tk.Toplevel(app)
        w.title("Check the book")
        w.configure(background=C["bg.surface"])
        w.transient(app)
        app._dialog_head(w, "Check the book", "Found by Forgemaster's checks. Nothing is changed until you say so.")
        self.sc = app._scroll_body(w, C["bg.surface"])
        foot = tk.Frame(w, background=C["bg.surface"])
        foot.pack(side="bottom", fill="x", padx=int(16 * s), pady=int(12 * s))
        small = shell.button_style(app, "secondary", C["bg.surface"], small=True)
        ttk.Button(foot, text="Close", style=small, command=self.close).pack(side="right")
        ttk.Button(foot, text="Open Forgemaster...", style=small, command=lambda: (self.close(), app.forgemaster())).pack(
            side="right", padx=(0, int(6 * s)))
        ttk.Button(foot, text="Update preview", style=small, command=app.panel_preview).pack(side="right", padx=(0, int(6 * s)))
        self.fill()
        b = app.exp_health
        W, H = int(560 * s), min(int(600 * s), int(app.winfo_height() * 0.8))
        x = max(app.winfo_rootx(), min(b.winfo_rootx() + b.winfo_width() - W, app.winfo_rootx() + app.winfo_width() - W - 8))
        w.geometry(f"{W}x{H}+{x}+{b.winfo_rooty() + b.winfo_height() + 6}")
        w.bind("<Escape>", lambda e: self.close())

    def alive(self):
        try:
            return bool(self.w.winfo_exists())
        except tk.TclError:
            return False

    def close(self):
        try:
            self.w.destroy()
        except tk.TclError:
            pass

    def fill(self):
        h, C, s = self.h, th.C, self.s
        inner = self.sc.inner
        for x in list(inner.winfo_children()):
            x.destroy()
        order = {lv: i for i, lv in enumerate(bf_forge.LEVELS)}
        rows(self.app, inner, sorted(h.items, key=lambda it: order[it.level]), h)
        text = T("Nothing needs fixing.") if not h.items else ""
        if not h.fresh:
            text += (" " if text else "") + T("The pages themselves are checked once the preview is up to date: press Update preview.")
        if text:
            lb = tk.Label(inner, text=text, background=C["bg.surface"], foreground=C["text.muted"], font=shell.ui(11),
                          justify="left", anchor="w", wraplength=int(500 * s))
            lb.pack(fill="x", padx=int(16 * s), pady=int(8 * s))
        bf_i18n.translate_tree(inner)
        self.sc._fit()


def rows(app, parent, items, h):
    C, s = th.C, shell.scaling(app)
    bg = C["bg.surface"]
    small = shell.button_style(app, "secondary", bg, small=True)
    for it in items:
        r = tk.Frame(parent, background=bg)
        r.pack(fill="x", padx=int(16 * s), pady=(int(8 * s), 0))
        warm = it.level in LOOK
        tk.Label(r, text="!" if warm else "·", background=bg, foreground=C["text.warm"] if warm else C["text.muted"],
                 font=shell.ui(14, True), width=2).pack(side="left", anchor="n")
        b = tk.Frame(r, background=bg)
        b.pack(side="left", fill="x", expand=True)
        for text, col, font in ((T(it.what), "text.primary", shell.ui(12, True)), (T(it.why), "text.muted", shell.ui(11)),
                                ((T(it.advice) if not it.changes else ""), "text.muted", shell.ui(11)),
                                (T("You set this yourself, so it is left as it is.") if it.locked else "", "text.warm", shell.ui(11))):
            if text:
                tk.Label(b, text=text, background=bg, foreground=C[col], font=font, justify="left", anchor="w",
                         wraplength=int(480 * s)).pack(fill="x")
        a = tk.Frame(b, background=bg)
        a.pack(anchor="w", pady=(int(4 * s), 0))
        if it.fixable():
            ttk.Button(a, text="See the fix", style=small, command=lambda it=it: h.see(it)).pack(side="left", padx=(0, int(6 * s)))
        if it.keys or it.pages:
            ttk.Button(a, text="Go there", style=small, command=lambda it=it: h.go(it)).pack(side="left", padx=(0, int(6 * s)))
        ttk.Button(a, text="Leave as it is", style=small, command=lambda it=it: h.leave(it)).pack(side="left")


# ---------------------------------------------------------------- a check before you print
def before_print(app):
    """8C, called when Generate printing files was pressed, after the settings were checked and before the question about files
    that are there already. True: go on. Otherwise a short list shows, with "Make them anyway"."""
    if app.__dict__.pop("_print_anyway", False):
        return True
    h = app.__dict__.get("exp_check")
    if h is None or app.book is None:
        return True
    try:
        found = [it for it in h.wait() if it.level in LOOK]
    except Exception:                                           # noqa: BLE001  (the check never stands in the way of printing)
        return True
    if not found:
        return True
    app.exp_before = Before(app, found, h)
    return False


class Before:
    def __init__(self, app, found, h):
        self.app = app
        s, C = shell.scaling(app), th.C
        w = self.w = tk.Toplevel(app)
        w.title("Before you print")
        w.configure(background=C["bg.surface"])
        w.transient(app)
        app._dialog_head(w, "Before you print", "BookForge found this. You can print anyway.")
        sc = app._scroll_body(w, C["bg.surface"])
        rows(app, sc.inner, found[:12], self)
        self.h = h
        foot = tk.Frame(w, background=C["bg.surface"])
        foot.pack(side="bottom", fill="x", padx=int(16 * s), pady=int(12 * s))
        self.anyway_btn = ttk.Button(foot, text="Make them anyway", style=shell.button_style(app, "primary", C["bg.surface"]),
                                     command=self.anyway)
        self.anyway_btn.pack(side="right")
        ttk.Button(foot, text="Go back", style=shell.button_style(app, "secondary", C["bg.surface"]), command=self.close).pack(
            side="right", padx=(0, int(8 * s)))
        bf_i18n.translate_tree(w)
        w.update_idletasks()
        W, H = int(560 * s), min(int(app.winfo_height() * 0.8), int(150 * s) + sc.inner.winfo_reqheight())
        w.geometry(f"{W}x{H}+{app.winfo_rootx() + (app.winfo_width() - W) // 2}+{app.winfo_rooty() + int(70 * s)}")
        w.bind("<Escape>", lambda e: self.close())

    def close(self):
        try:
            self.w.destroy()
        except tk.TclError:
            pass

    def anyway(self):
        self.close()
        self.app._print_anyway = True
        self.app.build()

    # (rows' buttons: this window makes room for what they show)
    def see(self, it):
        self.close()
        self.h.see(it)

    def go(self, it):
        self.close()
        self.h.go(it)

    def leave(self, it):
        self.h.leave(it)
        self.close()
        self.app.build()
