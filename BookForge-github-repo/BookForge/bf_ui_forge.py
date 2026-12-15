"""The Forgemaster window (BookForge 2.6.0): check the whole book and fix what it finds, with BookForge's own rules.

Everything it finds (bf_forge.check), grouped by the seven steps, each with why it matters, where it is, and its
fix (or what only you can do): Fix, Go there, Leave as it is, and Unlock and fix for a setting you set yourself.
Run Forgemaster fixes everything it can (must, should and could; notes are only shown), previews the book and checks
again, at most three rounds. Finish my book asks four questions (the kind of book, the binding, the printer, the
paper) and sets the recommended settings, then runs. Make it fit looks for the least change that reaches a goal
(pages, blank pages on the last sheet, signatures, spine), with real preview builds of a copy of the book. The print
checklist says how to print and fold this book. Undo puts back the settings (and the page fixes) of the last run.
The first time it opens for a book it says what it does and doesn't do (DISCLAIMER).

    App.forgemaster()   opens it (one at a time)
"""
import copy
import queue
import shutil
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import bf_core
import bf_forge
import bf_theme as th
import bf_ui_shell as shell
from bf_i18n import N_, T

TITLE = (N_("Forgemaster"),
         N_("Checks the whole book with BookForge's own rules and fixes what it finds. It changes settings only; "
            "the words of your book are never changed."))
DISCLAIMER = (
    N_("Before you use Forgemaster"),
    N_("Forgemaster checks your whole book against BookForge's own rules: the source, the book's details and "
       "structure, the chapters, the page design, the pictures, and the printing and binding setup. It lists what it "
       "finds, from things that would print wrong to small polish, and says why each matters."),
    N_("It can fix them one at a time, or all at once (Run Forgemaster). A fix changes BookForge settings, such as "
       "the margins, the type size, the contents page or the signatures; it can also run a page a line or two long "
       "(a flow fix). When a fix needs it, the source is read again (BookForge asks first if you changed the book)."),
    N_("It never changes the words of your book, or anything you made yourself: your page designs and single-page "
       "changes, Edit contents, and the changes made in the Book Editor."),
    N_("Settings you change yourself are locked: Forgemaster leaves them as you set them and only gives advice "
       "about them. You can unlock them (Your settings)."),
    N_("Its fixes follow general rules, so they can change your book in ways you didn't expect, and one fix can "
       "change how other parts of the book come out, overriding settings made earlier. Try it on a new book, or a "
       "copy of this one, before using it on a book you care about, and look at the preview before you print. Every "
       "change is listed in its report, and Undo the last run puts the settings back as they were."),
)
LEVEL_MARK = {"must": "●", "should": "▲", "could": "◆", "note": "ⓘ"}
STEP_NAME = {k: name for k, name, _c in th.TABS}
FIX_LEVELS = ("must", "should", "could")          # Run Forgemaster fixes these; notes are only shown
ROUNDS = 3


def forge_state(app):
    """The book's Forgemaster record (book.forge): "yours" (locked settings), "ignored" (items left as they are),
    "no_disclaimer", "last_report", "undo". Without a book: the app's own, until a book is read."""
    book = getattr(app, "book", None)
    if book is not None:
        if not isinstance(getattr(book, "forge", None), dict):
            book.forge = {}
        return book.forge
    return app.__dict__.setdefault("_forge_loose", {})


class ForgeWindow:
    def __init__(self, app):
        self.app = app
        self.s = shell.scaling(app)
        self.items = []
        self.running = False
        self.win = tk.Toplevel(app)
        self.win.title(T(TITLE[0]))
        self.win.transient(app)
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        self.show_left = tk.BooleanVar(value=False)
        self.build()
        self.win.geometry(f"{int(1000 * self.s)}x{int(720 * self.s)}")
        self.refresh()

    def alive(self):
        try:
            return bool(self.win.winfo_exists())
        except tk.TclError:
            return False

    # ------------------------------------------------------------ the window
    def build(self):
        C, s, app = th.C, self.s, self.app
        bg = C["bg.surface"]
        self.win.configure(background=bg)
        app._dialog_head(self.win, TITLE[0], TITLE[1])
        bar = tk.Frame(self.win, background=bg)
        bar.pack(fill="x", padx=int(16 * s), pady=(int(4 * s), int(6 * s)))
        self.run_btn = ttk.Button(bar, text="Run Forgemaster", style=shell.button_style(app, "primary", bg),
                                  command=self.run_all)
        btns = [self.run_btn,
                ttk.Button(bar, text="Finish my book...", style=shell.button_style(app, "secondary", bg),
                           command=self.finish_dialog),
                ttk.Button(bar, text="Make it fit...", style=shell.button_style(app, "secondary", bg),
                           command=self.fit_dialog),
                ttk.Button(bar, text="Print checklist...", style=shell.button_style(app, "secondary", bg),
                           command=self.checklist_dialog),
                ttk.Button(bar, text="Spelling...", style=shell.button_style(app, "secondary", bg),
                           command=self.spelling_dialog),
                ttk.Button(bar, text="Your settings...", style=shell.button_style(app, "secondary", bg),
                           command=self.yours_dialog)]
        self.undo_btn = ttk.Button(bar, text="Undo the last run", style=shell.button_style(app, "secondary", bg),
                                   command=self.undo)
        btns.append(self.undo_btn)
        shell.flow(bar, btns, gap=int(8 * s), row_gap=int(6 * s))
        self.summary = tk.Label(self.win, background=bg, foreground=C["text.primary"], font=shell.ui(12, True),
                                anchor="w", justify="left", wraplength=int(940 * s))
        self.summary.pack(fill="x", padx=int(16 * s))
        line = tk.Frame(self.win, background=bg)
        line.pack(fill="x", padx=int(16 * s), pady=(int(2 * s), int(6 * s)))
        self.fresh_lab = tk.Label(line, background=bg, foreground=C["text.muted"], font=shell.ui(10.5), anchor="w",
                                  justify="left", wraplength=int(760 * s))
        self.fresh_lab.pack(side="left", fill="x", expand=True)
        self.preview_btn = ttk.Button(line, text="Update preview", style=shell.button_style(app, "secondary", bg,
                                                                                          small=True),
                                      command=self.update_preview)
        self.preview_btn.pack(side="right")
        foot = tk.Frame(self.win, background=bg)
        foot.pack(side="bottom", fill="x", padx=int(16 * s), pady=int(12 * s))
        ttk.Button(foot, text="Close", style=shell.button_style(app, "primary", bg), command=self.close).pack(
            side="right")
        ttk.Button(foot, text="Check again", style=shell.button_style(app, "secondary", bg),
                   command=self.refresh).pack(side="right", padx=(0, int(8 * s)))
        ttk.Checkbutton(foot, text="Show what you left as it is", variable=self.show_left,
                        style=app.S("Card.TCheckbutton"), command=self.refresh).pack(side="left")
        self.status = tk.Label(foot, background=bg, foreground=C["text.warm"], font=shell.ui(10.5), anchor="w")
        self.status.pack(side="left", padx=(int(12 * s), 0))
        self.list = shell.ScrollColumn(self.win, bg=bg)
        self.list.pack(fill="both", expand=True, padx=int(16 * s), pady=(int(4 * s), 0))

    def say(self, text):
        if self.alive():
            self.status.configure(text=T(text) if text else "")

    def refresh(self):
        """Check the book again and show what is found."""
        if not self.alive():
            return
        st = forge_state(self.app)
        ignored = set(st.get("ignored") or [])
        ctx = self.app.forge_context()
        found = bf_forge.check(ctx)
        self.items = [it for it in found if it.id not in ignored]
        left = [it for it in found if it.id in ignored] if self.show_left.get() else []
        self._draw(self.items, left, ctx)
        self.undo_btn.configure(state="normal" if st.get("undo") else "disabled")
        self.run_btn.configure(state="disabled" if self.running else "normal")

    def _draw(self, items, left, ctx):
        C, s = th.C, self.s
        bg = C["bg.surface"]
        inner = self.list.inner
        for w in list(inner.winfo_children()):
            w.destroy()
        n = {lv: sum(1 for it in items if it.level == lv) for lv in bf_forge.LEVELS}
        if self.app.book is None:
            self.summary.configure(text=T("Read a book first (Import Book): Forgemaster checks the book and its "
                                          "settings."))
        elif not items:
            self.summary.configure(text=T("Nothing to fix: Forgemaster found nothing that needs a look."))
        else:
            parts = [f"{n[lv]} × {T(name)}" for lv, name in bf_forge.LEVEL_NAMES.items() if n[lv]]
            self.summary.configure(text="  ·  ".join(parts))
        fresh = ctx.fresh()
        self.fresh_lab.configure(text=T("The page checks use the last preview, which shows the book as it is now.")
                                 if fresh else
                                 T("Update the preview for the page checks too (the flow of the pages, blank pages, "
                                   "the contents page): the last preview isn't the book as it is now."))
        by_step = {}
        for it in items:
            by_step.setdefault(it.step, []).append(it)
        for step in bf_forge.STEPS:
            got = by_step.get(step)
            if not got:
                continue
            tk.Label(inner, text=T(STEP_NAME.get(step, step)), background=bg, foreground=C["text.primary"],
                     font=shell.ui(13, True), anchor="w").pack(fill="x", pady=(int(8 * s), int(2 * s)))
            for it in got:
                self._row(inner, it)
        if left:
            tk.Label(inner, text=T("Left as it is"), background=bg, foreground=C["text.muted"],
                     font=shell.ui(13, True), anchor="w").pack(fill="x", pady=(int(12 * s), int(2 * s)))
            for it in left:
                self._row(inner, it, left=True)
        self.list._fit()

    def _row(self, parent, it, left=False):
        C, s, app = th.C, self.s, self.app
        bg = C["bg.surface"]
        row = tk.Frame(parent, background=bg)
        row.pack(fill="x", pady=(0, int(8 * s)))
        row.columnconfigure(1, weight=1)
        warm = it.level in ("must", "should")
        tk.Label(row, text=LEVEL_MARK.get(it.level, "•"), width=2, background=bg,
                 foreground=C["text.warm"] if warm else C["text.muted"], font=shell.ui(12, True)).grid(
            row=0, column=0, rowspan=3, sticky="n")
        tk.Label(row, text=T(bf_forge.LEVEL_NAMES[it.level]) + ":  " + T(it.what), background=bg,
                 foreground=C["text.primary"], font=shell.ui(11, True), anchor="w", justify="left",
                 wraplength=int(620 * s)).grid(row=0, column=1, sticky="we")
        what = T(it.why)
        if it.changes:
            what += "  " + T("Fix:") + " " + T(it.fix)
        elif it.advice:
            what += "  " + T(it.advice)
        where = (self.app.forge_where(it.keys[0]) if it.keys else None) or (T(it.where) if it.where else "")
        if where:
            what += "  (" + where + ")"
        tk.Label(row, text=what, background=bg, foreground=C["text.muted"], font=shell.ui(10.5), anchor="w",
                 justify="left", wraplength=int(620 * s)).grid(row=1, column=1, sticky="we")
        if it.locked:
            names = ", ".join(T(bf_forge.label(k)) for k in it.locked)
            tk.Label(row, text=T("Locked: you set {0}.").format(names), background=bg, foreground=C["text.warm"],
                     font=shell.ui(10.5), anchor="w").grid(row=2, column=1, sticky="w")
        btns = tk.Frame(row, background=bg)
        btns.grid(row=0, column=2, rowspan=3, sticky="ne", padx=(int(8 * s), 0))
        style = shell.button_style(app, "secondary", bg, small=True)
        if left:
            ttk.Button(btns, text="Check it again", style=style, command=lambda: self.unignore(it)).pack(side="left")
            return
        if it.changes and not it.locked:
            ttk.Button(btns, text="Fix", style=shell.button_style(app, "primary", bg, small=True),
                       command=lambda: self.fix([it])).pack(side="left")
        elif it.changes and it.locked:
            ttk.Button(btns, text="Unlock and fix", style=style, command=lambda: self.unlock_fix(it)).pack(
                side="left")
        if it.keys or it.pages:
            ttk.Button(btns, text="Go there", style=style, command=lambda: self.go(it)).pack(
                side="left", padx=(int(6 * s), 0))
        ttk.Button(btns, text="Leave as it is", style=style, command=lambda: self.ignore(it)).pack(
            side="left", padx=(int(6 * s), 0))

    # ------------------------------------------------------------ one item
    def go(self, it):
        if it.keys:
            self.app.forge_go(it.keys[0])
        elif it.pages:
            self.app.go_to_preview_page(it.pages[0])

    def ignore(self, it):
        st = forge_state(self.app)
        st["ignored"] = sorted(set(st.get("ignored") or []) | {it.id})
        self.app.unsaved = True
        self.refresh()

    def unignore(self, it):
        st = forge_state(self.app)
        st["ignored"] = sorted(set(st.get("ignored") or []) - {it.id})
        self.app.unsaved = True
        self.refresh()

    def unlock_fix(self, it):
        names = ", ".join(T(bf_forge.label(k)) for k in it.locked)
        if not messagebox.askyesno(T("Unlock and fix"), T("You set {0} yourself. Unlock it and let Forgemaster "
                                                          "change it?").format(names), parent=self.win):
            return
        self.app.forge_unlock(it.locked)
        it.locked = ()
        self.fix([it])

    def fix(self, items, then=None):
        """Apply the items' fixes (one undo step), then read the source again if a fix needs it."""
        if self.app.busy:
            self.say("BookForge is busy: try again when it has finished.")
            return
        changes = [c for it in items for c in it.changes]
        self._remember_undo()
        made, reread = self.app.forge_apply(changes)
        st = forge_state(self.app)
        st.setdefault("undo", {}).setdefault("made", []).extend(made)
        self.say(T("{0} change(s) made.").format(len(made)) if made else "")
        if reread:
            self._after_reread(then or self.refresh)
        else:
            (then or self.refresh)()

    def _remember_undo(self, fresh=False):
        """The settings and page fixes before Forgemaster changes anything (kept until the next run)."""
        st = forge_state(self.app)
        if fresh or not st.get("undo"):
            import bf_design
            st["undo"] = {"settings": self.app.collect(), "changes": copy.deepcopy(bf_design.changes_of(self.app.book))
                          if self.app.book is not None else [], "made": []}

    def undo(self):
        st = forge_state(self.app)
        u = st.get("undo")
        if not u or self.app.busy:
            return
        if not messagebox.askyesno(T("Undo the last run"), T("Put back the settings as they were before Forgemaster "
                                                             "changed them ({0} change(s))? Settings you changed "
                                                             "since then are put back too.").format(
                len(u.get("made") or [])), parent=self.win):
            return
        reread = self.app.forge_undo(u)
        st.pop("undo", None)
        self.say("The settings are as they were before Forgemaster changed them.")
        if reread:
            self._after_reread(self.refresh)
        else:
            self.refresh()

    # ------------------------------------------------------------ waiting for BookForge
    def _wait(self, then, what):
        """Call then(ok) once BookForge has finished reading the source or making the preview."""
        if not self.alive():
            return
        if self.app.busy:
            self.win.after(300, lambda: self._wait(then, what))
            return
        then()

    def _after_reread(self, then):
        before = id(self.app.book)
        self.say("Reading the source again...")
        if not self.app.forge_reread():
            self.say("The source wasn't read again (see the message).")
            then()
            return

        def done():
            self.say("The source was read again." if id(self.app.book) != before else
                     "The source wasn't read again.")
            then()
        self.win.after(300, lambda: self._wait(done, "scan"))

    def update_preview(self, then=None):
        n0 = self.app.__dict__.get("_exact_n", 0)
        if self.app.busy:
            self.say("BookForge is busy: try again when it has finished.")
            return
        self.say("Making the preview...")
        self.app.panel_preview()

        def done():
            ok = self.app.__dict__.get("_exact_n", 0) != n0
            self.say("" if ok else "The preview wasn't made (see the message).")
            if then:
                then(ok)
            else:
                self.refresh()
        self.win.after(300, lambda: self._wait(done, "preview"))

    # ------------------------------------------------------------ Run Forgemaster
    def run_all(self, after=None):
        """Fix everything it can (must, should, could), preview, check again: at most three rounds."""
        if self.running or self.app.busy:
            return
        if self.app.book is None:
            messagebox.showinfo(T(TITLE[0]), T("Read a book first (Import Book): Forgemaster checks the book and its "
                                               "settings."), parent=self.win)
            return
        if not messagebox.askyesno(T("Run Forgemaster"), T(
                "Fix everything Forgemaster can fix, preview the book and check it again (up to three times)? "
                "Settings you set yourself are left as they are, and so is anything you chose to leave as it is. "
                "Undo the last run puts the settings back."), parent=self.win):
            return
        self.running = True
        self.run_btn.configure(state="disabled")
        self._remember_undo(fresh=True)
        self.found_first = None
        self.applied = {}
        self.rounds = 0
        self.after_run = after
        self._round()

    def _round(self):
        if not self.alive():
            return
        st = forge_state(self.app)
        ctx = self.app.forge_context()
        items = bf_forge.check(ctx, set(st.get("ignored") or []))
        if self.found_first is None:
            self.found_first = list(items)
        todo, skip = [], set()
        for it in items:
            if it.level not in FIX_LEVELS or not it.fixable():
                continue
            settings = [c for c in it.changes if c.kind == "setting"]
            if any(c.key in self.applied and self.applied[c.key] != c.after for c in settings):
                skip.add(it.id)                  # (two fixes pulling one setting in different directions: left)
                continue
            todo.append(it)
        bad = bf_forge.conflicts([c for it in todo for c in it.changes])
        todo = [it for it in todo if not any(c.kind == "setting" and c.key in bad for c in it.changes)]
        if not todo or self.rounds >= ROUNDS:
            self._finish(items)
            return
        self.rounds += 1
        self.say(T("Round {0}: fixing {1} thing(s)...").format(self.rounds, len(todo)))
        changes = [c for it in todo for c in it.changes]
        made, reread = self.app.forge_apply(changes)
        for c in made:
            if c.get("kind") == "setting":
                self.applied[c["key"]] = c["after"]
        st.setdefault("undo", {}).setdefault("made", []).extend(made)
        if not made and not reread:
            self._finish(items)
            return

        def previewed(ok=True):
            if not ok:
                self._finish(bf_forge.check(self.app.forge_context(), set(st.get("ignored") or [])), stopped=True)
                return
            self._round()

        def go_preview():
            self.update_preview(then=previewed)
        if reread:
            self._after_reread(go_preview)
        else:
            go_preview()

    def _finish(self, left_items, stopped=False):
        self.running = False
        st = forge_state(self.app)
        ignored = set(st.get("ignored") or [])
        made = list((st.get("undo") or {}).get("made") or [])
        left = [(it, bf_forge.left_reason(it, ignored)) for it in left_items]
        rep = bf_forge.report(self.found_first or [], made, left, self.rounds)
        rep["stopped"] = stopped
        st["last_report"] = rep
        self.app.unsaved = True
        self.refresh()
        self.report_dialog(rep)
        if self.after_run:
            self.after_run()

    def report_dialog(self, rep):
        C, s, app = th.C, self.s, self.app
        d = tk.Toplevel(self.win)
        d.title(T("Forgemaster's report"))
        d.transient(self.win)
        d.configure(background=C["bg.surface"])
        app._dialog_head(d, "Forgemaster's report", T("{0} round(s): {1} found, {2} change(s) made, {3} left.").format(
            rep.get("rounds", 0), len(rep.get("found") or []), len(rep.get("made") or []), len(rep.get("left") or [])))
        box = tk.Text(d, height=20, width=96, wrap="word", font=(th.UI, 10), padx=8, pady=6)
        th.style_text(box, app.k)
        box.pack(fill="both", expand=True, padx=int(16 * s), pady=(int(6 * s), 0))
        box.insert("end", "\n".join(self.report_lines(rep)))
        box.configure(state="disabled")
        foot = tk.Frame(d, background=C["bg.surface"])
        foot.pack(fill="x", padx=int(16 * s), pady=int(12 * s))
        ttk.Button(foot, text="Close", style=shell.button_style(app, "primary", C["bg.surface"]),
                   command=d.destroy).pack(side="right")
        ttk.Button(foot, text="Preview book", style=shell.button_style(app, "secondary", C["bg.surface"]),
                   command=lambda: (d.destroy(), app.preview_book())).pack(side="right", padx=(0, int(8 * s)))
        if rep.get("stopped"):
            tk.Label(foot, text=T("The run stopped: the preview couldn't be made (see the message)."),
                     background=C["bg.surface"], foreground=C["text.warm"], font=shell.ui(10.5)).pack(side="left")

    def report_lines(self, rep):
        out = [T("Changed:")]
        for c in rep.get("made") or []:
            if c.get("kind") == "page":
                out.append("  • " + T("Page {0}: runs {1} line(s) long (a flow fix).").format(
                    c.get("key"), (c.get("data") or {}).get("lines", 0)))
            elif c.get("kind") == "reread":
                out.append("  • " + T("The source was read again."))
            else:
                out.append("  • " + T(bf_forge.label(c.get("key"))) + ": " + T(str(c.get("before"))) +
                           " → " + T(str(c.get("after"))))
        if not rep.get("made"):
            out.append("  " + T("Nothing."))
        out.append("")
        out.append(T("Left:"))
        for r in rep.get("left") or []:
            out.append("  • " + T(r.get("what") or "") + "  — " + T(bf_forge.LEFT_WHY.get(r.get("why"), "")))
            if r.get("advice"):
                out.append("      " + T(r["advice"]))
        if not rep.get("left"):
            out.append("  " + T("Nothing."))
        return out

    # ------------------------------------------------------------ Finish my book
    def finish_dialog(self):
        C, s, app = th.C, self.s, self.app
        if app.book is None:
            messagebox.showinfo(T(TITLE[0]), T("Read a book first (Import Book): Forgemaster checks the book and its "
                                               "settings."), parent=self.win)
            return
        bg = C["bg.surface"]
        d = tk.Toplevel(self.win)
        d.title(T("Finish my book"))
        d.transient(self.win)
        d.configure(background=bg)
        app._dialog_head(d, "Finish my book", "Four questions: Forgemaster sets the recommended settings for the "
                                              "answers (not the ones you set yourself), then runs.")
        ctx = app.forge_context()
        kind, bind, printer, paper = bf_forge.guess_answers(ctx)
        body = tk.Frame(d, background=bg)
        body.pack(fill="both", expand=True, padx=int(16 * s), pady=int(6 * s))
        vars_ = {}
        rows = (("kind", "What kind of book is it?", bf_forge.KINDS, kind),
                ("bind", "How will you bind it?", bf_forge.BINDINGS, bind),
                ("printer", "How will you print it?", bf_forge.PRINTERS, printer))
        for r, (key, q, opts, cur) in enumerate(rows):
            tk.Label(body, text=T(q), background=bg, foreground=C["text.primary"], font=shell.ui(11),
                     anchor="w").grid(row=r, column=0, sticky="w", pady=int(3 * s))
            names = [T(n) for _k, n in opts]
            v = tk.StringVar(value=T(dict(opts).get(cur, opts[0][1])))
            ttk.Combobox(body, textvariable=v, values=names, state="readonly", width=40,
                         style=app.S("TCombobox")).grid(row=r, column=1, sticky="w", padx=(int(10 * s), 0))
            vars_[key] = (v, opts)
        tk.Label(body, text=T("What paper will you print on?"), background=bg, foreground=C["text.primary"],
                 font=shell.ui(11), anchor="w").grid(row=3, column=0, sticky="w", pady=int(3 * s))
        papers = list(bf_core.PAPERS)
        pv = tk.StringVar(value=paper if paper in papers else papers[0])
        ttk.Combobox(body, textvariable=pv, values=papers, state="readonly", width=40,
                     style=app.S("TCombobox")).grid(row=3, column=1, sticky="w", padx=(int(10 * s), 0))
        out = tk.Text(d, height=12, width=90, wrap="word", font=(th.UI, 10), padx=8, pady=6)
        th.style_text(out, app.k)
        out.pack(fill="both", expand=True, padx=int(16 * s), pady=(int(6 * s), 0))

        def answers():
            got = {}
            for key, (v, opts) in vars_.items():
                got[key] = next((k for k, n in opts if T(n) == v.get()), opts[0][0])
            return got["kind"], got["bind"], got["printer"], pv.get()

        def show(*_a):
            k, b, p, pa = answers()
            changes, locked = bf_forge.profile_changes(app.forge_context(binding=b), k, b, p, pa)
            lines = [T("Forgemaster will change:")]
            lines += ["  • " + T(bf_forge.label(c.key)) + ": " + T(str(c.before)) + " → " + T(str(c.after))
                      for c in changes] or ["  " + T("Nothing: the settings are already the recommended ones.")]
            if locked:
                lines += ["", T("Kept as you set them:")] + ["  • " + T(bf_forge.label(k2)) for k2 in locked]
            lines += ["", T("Then it runs: it fixes what it finds, previews the book and checks it again.")]
            out.configure(state="normal")
            out.delete("1.0", "end")
            out.insert("end", "\n".join(lines))
            out.configure(state="disabled")
        for v, _o in vars_.values():
            v.trace_add("write", show)
        pv.trace_add("write", show)
        show()

        def go():
            k, b, p, pa = answers()
            changes, _locked = bf_forge.profile_changes(app.forge_context(binding=b), k, b, p, pa)
            d.destroy()
            self.binding = b
            forge_state(app)["answers"] = {"kind": k, "binding": b, "printer": p, "paper": pa}
            self._remember_undo(fresh=True)
            made, _reread = app.forge_apply(changes)
            forge_state(app).setdefault("undo", {}).setdefault("made", []).extend(made)
            self.refresh()
            self.running = False
            self._run_now()
        foot = tk.Frame(d, background=bg)
        foot.pack(fill="x", padx=int(16 * s), pady=int(12 * s))
        ttk.Button(foot, text="Finish my book", style=shell.button_style(app, "primary", bg), command=go).pack(
            side="right")
        ttk.Button(foot, text="Cancel", style=shell.button_style(app, "secondary", bg), command=d.destroy).pack(
            side="right", padx=(0, int(8 * s)))

    def _run_now(self):
        """Run Forgemaster without asking again (Finish my book has asked)."""
        if self.running or self.app.busy:
            return
        self.running = True
        self.run_btn.configure(state="disabled")
        self.found_first = None
        self.applied = {}
        self.rounds = 0
        self.after_run = None
        self.update_preview(then=lambda ok=True: self._round() if ok else self._finish(
            bf_forge.check(self.app.forge_context()), stopped=True))

    # ------------------------------------------------------------ Make it fit
    def fit_dialog(self):
        C, s, app = th.C, self.s, self.app
        if app.book is None:
            messagebox.showinfo(T(TITLE[0]), T("Read a book first (Import Book): Forgemaster checks the book and its "
                                               "settings."), parent=self.win)
            return
        bg = C["bg.surface"]
        d = tk.Toplevel(self.win)
        d.title(T("Make it fit"))
        d.transient(self.win)
        d.configure(background=bg)
        app._dialog_head(d, "Make it fit", "Forgemaster tries small changes (at most 8, each a real preview of a "
                                           "copy of the book) and keeps the least change that reaches the goal. The "
                                           "book isn't changed until you click Use these settings.")
        body = tk.Frame(d, background=bg)
        body.pack(fill="x", padx=int(16 * s), pady=int(6 * s))
        names = [(k, n) for k, n in bf_forge.GOALS]
        gv = tk.StringVar(value=T(names[0][1]).replace("{n}", "N"))
        ttk.Combobox(body, textvariable=gv, values=[T(n).replace("{n}", "N") for _k, n in names], state="readonly",
                     width=36, style=app.S("TCombobox")).grid(row=0, column=0, sticky="w")
        tk.Label(body, text="N =", background=bg, foreground=C["text.primary"], font=shell.ui(11)).grid(
            row=0, column=1, padx=(int(10 * s), int(4 * s)))
        nv = tk.StringVar(value=str(max(1, (app.__dict__.get("_last_pages") or 100) - 8)))
        ttk.Spinbox(body, textvariable=nv, from_=0, to=5000, increment=1, width=8, style=app.S("TSpinbox")).grid(
            row=0, column=2, sticky="w")
        out = tk.Text(d, height=14, width=90, wrap="word", font=(th.UI, 10), padx=8, pady=6)
        th.style_text(out, app.k)
        out.pack(fill="both", expand=True, padx=int(16 * s), pady=(int(6 * s), 0))
        foot = tk.Frame(d, background=bg)
        foot.pack(fill="x", padx=int(16 * s), pady=int(12 * s))
        use = ttk.Button(foot, text="Use these settings", style=shell.button_style(app, "primary", bg),
                         state="disabled")
        use.pack(side="right")
        find = ttk.Button(foot, text="Find the settings", style=shell.button_style(app, "secondary", bg))
        find.pack(side="right", padx=(0, int(8 * s)))
        ttk.Button(foot, text="Close", style=shell.button_style(app, "secondary", bg), command=d.destroy).pack(
            side="left")
        state = {"best": None}

        def write(lines):
            out.configure(state="normal")
            out.delete("1.0", "end")
            out.insert("end", "\n".join(lines))
            out.configure(state="disabled")

        def goal():
            g = next((k for k, n in names if T(n).replace("{n}", "N") == gv.get()), names[0][0])
            try:
                n = float(nv.get().replace(",", "."))
            except ValueError:
                n = 0
            return g, n

        def start():
            if app.busy:
                write([T("BookForge is busy: try again when it has finished.")])
                return
            g, n = goal()
            s0 = app.collect()
            ctx = app.forge_context()
            book = copy.deepcopy(app.book)
            q = queue.Queue()
            find.configure(state="disabled")
            use.configure(state="disabled")
            write([T("Making a preview of the book as it is now...")])
            threading.Thread(target=fit_search, args=(book, s0, ctx, g, n, q), daemon=True).start()

            def poll():
                lines = []
                try:
                    while True:
                        msg = q.get_nowait()
                        if msg[0] == "say":
                            lines.append(msg[1])
                        elif msg[0] == "done":
                            state["best"] = msg[1]
                            find.configure(state="normal")
                            write(fit_lines(msg[1], g, n))
                            use.configure(state="normal" if msg[1] and msg[1].get("changes") else "disabled")
                            return
                except queue.Empty:
                    pass
                if lines and d.winfo_exists():
                    write([T(x) for x in lines[-1:]])
                if d.winfo_exists():
                    d.after(300, poll)
            d.after(300, poll)

        def apply_best():
            best = state["best"]
            if not best or not best.get("changes"):
                return
            changes = [bf_forge.Change("setting", k, app.collect().get(k), v) for k, v in best["changes"].items()]
            self._remember_undo(fresh=True)
            made, _r = app.forge_apply(changes)
            forge_state(app).setdefault("undo", {}).setdefault("made", []).extend(made)
            d.destroy()
            self.update_preview()
        find.configure(command=start)
        use.configure(command=apply_best)
        write([T("Choose a goal and click Find the settings.")])

    # ------------------------------------------------------------ the print checklist
    def checklist_dialog(self):
        C, s, app = th.C, self.s, self.app
        bg = C["bg.surface"]
        st = app.collect()
        pages = app.__dict__.get("_last_pages") or app.forge_context().pages()
        lines = [T(x) for x in bf_forge.checklist(st, pages, app.book)]
        d = tk.Toplevel(self.win)
        d.title(T("Print checklist"))
        d.transient(self.win)
        d.configure(background=bg)
        app._dialog_head(d, "Print checklist", "How to print, fold and bind this book, from its own settings.")
        box = tk.Text(d, height=16, width=90, wrap="word", font=(th.UI, 10), padx=8, pady=6)
        th.style_text(box, app.k)
        box.pack(fill="both", expand=True, padx=int(16 * s), pady=(int(6 * s), 0))
        text = "\n".join("☐  " + x for x in lines)
        box.insert("end", text)
        box.configure(state="disabled")
        foot = tk.Frame(d, background=bg)
        foot.pack(fill="x", padx=int(16 * s), pady=int(12 * s))
        ttk.Button(foot, text="Close", style=shell.button_style(app, "primary", bg), command=d.destroy).pack(
            side="right")

        def copy_():
            d.clipboard_clear()
            d.clipboard_append(text)

        def save():
            path = filedialog.asksaveasfilename(parent=d, defaultextension=".txt", initialfile="Print checklist.txt",
                                                filetypes=[("Text", "*.txt")])
            if path:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text + "\n")
        ttk.Button(foot, text="Save as text...", style=shell.button_style(app, "secondary", bg), command=save).pack(
            side="right", padx=(0, int(8 * s)))
        ttk.Button(foot, text="Copy", style=shell.button_style(app, "secondary", bg), command=copy_).pack(
            side="right", padx=(0, int(8 * s)))

    # ------------------------------------------------------------ (2.6.0) spelling: listed, never changed
    def spelling_dialog(self):
        import bf_spell
        C, s, app = th.C, self.s, self.app
        bg = C["bg.surface"]
        ctx = app.forge_context()
        lang = ctx.language()
        if app.book is None:
            messagebox.showinfo(T(TITLE[0]), T("Read a book first (Import Book): Forgemaster checks the book and its "
                                               "settings."), parent=self.win)
            return
        if not lang or not bf_spell.available(lang):
            messagebox.showinfo(T("Spelling"), T("BookForge has a word list for English books only: the spelling of "
                                                 "this book isn't checked."), parent=self.win)
            return
        d = tk.Toplevel(self.win)
        d.title(T("Spelling"))
        d.transient(self.win)
        d.configure(background=bg)
        app._dialog_head(d, "Spelling", "The words in small letters that aren't in BookForge's word list. Some may "
                                        "be typos; others are rare, old or made-up words. Nothing here changes the "
                                        "book: correct a typo in the Book Editor (Go there).")
        body = tk.Frame(d, background=bg)
        body.pack(fill="both", expand=True, padx=int(16 * s), pady=int(6 * s))
        tree = ttk.Treeview(body, columns=("n", "where"), show="tree headings", height=14, selectmode="extended")
        tree.heading("#0", text=T("Unknown word"))
        tree.heading("n", text=T("Times"))
        tree.heading("where", text=T("First found in"))
        tree.column("#0", width=int(180 * s))
        tree.column("n", width=int(60 * s), anchor="e")
        tree.column("where", width=int(360 * s))
        sb = ttk.Scrollbar(body, command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        ctxt = tk.Label(d, background=bg, foreground=C["text.muted"], font=shell.ui(10.5), anchor="w", justify="left",
                        wraplength=int(640 * s))
        ctxt.pack(fill="x", padx=int(16 * s), pady=(int(4 * s), 0))
        found = {}

        def fill():
            found.clear()
            found.update(bf_spell.unknown_words(app.book, lang, app.forge_spell_ok()))
            tree.delete(*tree.get_children())
            for w, e in found.items():
                ci, title, _snip = e["where"][0]
                tree.insert("", "end", iid=w, text=w, values=(e["count"], f"{ci}. {title}"))
            ctxt.configure(text=T("{0} word(s).").format(len(found)) if found else
                           T("Every word in small letters is in the word list (or marked right)."))

        def chosen():
            return [w for w in tree.selection() if w in found]

        def show(_e=None):
            ws = chosen()
            if ws:
                e = found[ws[0]]
                ctxt.configure(text="\n".join(f"{ci}. {title}: {snip}" for ci, title, snip in e["where"]))
        tree.bind("<<TreeviewSelect>>", show)

        def right(everywhere):
            ws = chosen()
            if ws:
                app.forge_spell_add(ws, everywhere)
                fill()

        def go():
            ws = chosen()
            if ws:
                app.forge_go_word(found[ws[0]]["where"][0][0], ws[0])
        tree.bind("<Double-1>", lambda e: go())
        foot = tk.Frame(d, background=bg)
        foot.pack(fill="x", padx=int(16 * s), pady=int(12 * s))
        ttk.Button(foot, text="Close", style=shell.button_style(app, "primary", bg),
                   command=lambda: (d.destroy(), self.refresh())).pack(side="right")
        ttk.Button(foot, text="Go there", style=shell.button_style(app, "secondary", bg), command=go).pack(
            side="right", padx=(0, int(8 * s)))
        ttk.Button(foot, text="Right in this book", style=shell.button_style(app, "secondary", bg),
                   command=lambda: right(False)).pack(side="left")
        ttk.Button(foot, text="Right in all my books", style=shell.button_style(app, "secondary", bg),
                   command=lambda: right(True)).pack(side="left", padx=(int(8 * s), 0))
        fill()
        d.geometry(f"{int(700 * s)}x{int(560 * s)}")

    # ------------------------------------------------------------ your settings (the locks)
    def yours_dialog(self):
        C, s, app = th.C, self.s, self.app
        bg = C["bg.surface"]
        d = tk.Toplevel(self.win)
        d.title(T("Your settings"))
        d.transient(self.win)
        d.configure(background=bg)
        app._dialog_head(d, "Your settings", "Settings you changed yourself are locked: Forgemaster leaves them as "
                                             "you set them. Tick the ones it may change, then click Unlock.")
        col = shell.ScrollColumn(d, bg=bg)
        col.pack(fill="both", expand=True, padx=int(16 * s), pady=int(6 * s))
        vars_ = {}
        yours = sorted(app.forge_yours, key=lambda k: T(bf_forge.label(k)).lower())
        if not yours:
            tk.Label(col.inner, text=T("None yet: Forgemaster may change any setting."), background=bg,
                     foreground=C["text.muted"], font=shell.ui(11), anchor="w").pack(fill="x")
        for k in yours:
            v = tk.BooleanVar(value=False)
            ttk.Checkbutton(col.inner, text=T(bf_forge.label(k)) + "  —  " + str(app.collect().get(k, ""))[:60],
                            variable=v, style=app.S("Card.TCheckbutton")).pack(anchor="w")
            vars_[k] = v
        col._fit()
        foot = tk.Frame(d, background=bg)
        foot.pack(fill="x", padx=int(16 * s), pady=int(12 * s))

        def unlock(all_=False):
            keys = [k for k, v in vars_.items() if all_ or v.get()]
            app.forge_unlock(keys)
            d.destroy()
            self.refresh()
        ttk.Button(foot, text="Close", style=shell.button_style(app, "primary", bg), command=d.destroy).pack(
            side="right")
        ttk.Button(foot, text="Unlock", style=shell.button_style(app, "secondary", bg), command=unlock).pack(
            side="right", padx=(0, int(8 * s)))
        ttk.Button(foot, text="Unlock all", style=shell.button_style(app, "secondary", bg),
                   command=lambda: unlock(True)).pack(side="left")
        d.geometry(f"{int(620 * s)}x{int(480 * s)}")

    def close(self):
        if self.app.__dict__.get("forge_win") is self:
            self.app.forge_win = None
        try:
            self.win.destroy()
        except tk.TclError:
            pass


# ---------------------------------------------------------------- Make it fit's search (in a thread: no Tk here)
def fit_search(book, s0, ctx, goal, n, q):
    """Build the book as it is, then the tries (bf_forge.fit_tries) one at a time, and put ("done", best) on q:
    best = {"changes": {key: value}, "measure": ..., "now": ...} or None. Never touches the app or its book."""
    from bf_build import build_preview
    from bf_core import apply_info
    best = None
    dirs = []
    try:
        apply_info(book, s0)
        res = build_preview(book, dict(s0), log=lambda m: None)
        dirs.append(res.get("dir"))
        now = bf_forge.measure(s0, res["pages"])
        if bf_forge.goal_met(goal, n, now):
            q.put(("done", {"changes": {}, "measure": now, "now": now, "met": True}))
            return
        tries = bf_forge.fit_tries(ctx, goal, n, now)
        for i, t in enumerate(tries, 1):
            q.put(("say", T("Try {0} of {1}...").format(i, len(tries))))
            st = dict(s0, **t)
            try:
                apply_info(book, st)
                r = build_preview(book, dict(st), log=lambda m: None)
            except Exception:
                continue
            dirs.append(r.get("dir"))
            m = bf_forge.measure(st, r["pages"])
            gap = bf_forge.goal_gap(goal, n, m)
            if best is None or gap < best["gap"]:
                best = {"changes": t, "measure": m, "now": now, "gap": gap, "met": gap == 0}
            if gap == 0:
                break
    except Exception as e:
        q.put(("say", f"The preview couldn't be made: {e}"))       # (translated where it is shown)
    finally:
        for d in dirs:
            if d:
                shutil.rmtree(d, ignore_errors=True)
        q.put(("done", best))


def fit_lines(best, goal, n):
    if not best:
        return [T("No try could be made (see the log).")]
    now, m = best["now"], best["measure"]
    out = [T("Now: {0} pages, {1} blank page(s) on the last sheet, {2} signature(s), spine {3:.2f} in.").format(
        now["pages"], now["blanks"], now["signatures"], now["spine"])]
    if not best.get("changes"):
        out.append(T("The goal is already reached: nothing needs to change."))
        return out
    out.append((T("Reached with:") if best.get("met") else T("Not reached. The closest try:")))
    for k, v in best["changes"].items():
        out.append("  • " + T(bf_forge.label(k)) + ": " + T(str(v)))
    out.append(T("Then: {0} pages, {1} blank page(s) on the last sheet, {2} signature(s), spine {3:.2f} in.").format(
        m["pages"], m["blanks"], m["signatures"], m["spine"]))
    return out


# ---------------------------------------------------------------- the disclaimer
def disclaimer(app, parent=None):
    """The first time Forgemaster opens for a book: what it does and doesn't do. True: go on."""
    C, s = th.C, shell.scaling(app)
    bg = C["bg.surface"]
    d = tk.Toplevel(parent or app)
    d.title(T(DISCLAIMER[0]))
    d.transient(parent or app)
    d.configure(background=bg)
    app._dialog_head(d, DISCLAIMER[0], "")
    body = tk.Frame(d, background=bg)
    body.pack(fill="both", expand=True, padx=int(16 * s), pady=(0, int(6 * s)))
    for para in DISCLAIMER[1:]:
        tk.Label(body, text=T(para), background=bg, foreground=C["text.primary"], font=shell.ui(11), anchor="w",
                 justify="left", wraplength=int(620 * s)).pack(fill="x", pady=(0, int(8 * s)))
    again = tk.BooleanVar(value=False)
    ttk.Checkbutton(body, text="Don't show this again for this book", variable=again,
                    style=app.S("Card.TCheckbutton")).pack(anchor="w")
    got = {"ok": False}
    foot = tk.Frame(d, background=bg)
    foot.pack(fill="x", padx=int(16 * s), pady=int(12 * s))

    def ok():
        got["ok"] = True
        if again.get():
            forge_state(app)["no_disclaimer"] = True
            app.unsaved = True
        d.destroy()

    def backup():
        if app.forge_backup(d):
            ok()
    ttk.Button(foot, text="Continue", style=shell.button_style(app, "primary", bg), command=ok).pack(side="right")
    ttk.Button(foot, text="Save a copy first...", style=shell.button_style(app, "secondary", bg),
               command=backup).pack(side="right", padx=(0, int(8 * s)))
    ttk.Button(foot, text="Cancel", style=shell.button_style(app, "secondary", bg), command=d.destroy).pack(
        side="left")
    d.bind("<Escape>", lambda e: d.destroy())
    try:
        d.grab_set()
    except tk.TclError:
        pass
    d.wait_window()
    return got["ok"]
