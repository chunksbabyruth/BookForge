"""The Forgemaster window (BookForge 2.5.0): check the whole book and fix what it finds, with BookForge's own rules.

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
import tkinter.font as tkfont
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


def place(app, win, w, h):
    """(2.5.0) A window of w x h (at 100 % scaling), never bigger than the screen (16 px across and 100 px down to
    spare, for the title bar and a taskbar), placed on it. All of Forgemaster's windows can be made smaller."""
    s = shell.scaling(app)
    try:
        sw, sh = app.winfo_screenwidth(), app.winfo_screenheight()
    except tk.TclError:
        return
    W, H = min(int(w * s), sw - 16), min(int(h * s), sh - 100)
    x = max(0, min(app.winfo_rootx() + int(40 * s), sw - W - 8))
    y = max(0, min(app.winfo_rooty() + int(20 * s), sh - H - 70))
    win.geometry(f"{W}x{H}+{x}+{y}")
    win.minsize(min(W, int(420 * s)), min(H, int(300 * s)))


def wrapping(app, label, start=300):
    """(2.5.0) A label whose words wrap at the width it really gets, in every language and window size (start: its
    wrapping until it is laid out, small enough never to make its window wider)."""
    label.configure(wraplength=int(start * shell.scaling(app)))
    return app.wrap_to_width(label)


def buttons_row(app, parent, bg, buttons, pady=12):
    """(2.5.0) A window's bottom row of buttons, right-aligned, going on to a second row when the window is too
    narrow for them (longer names in some languages): buttons = [(text, kind, command)], left to right. Pack it
    before the part of the window that grows, so it is never pushed out of the window."""
    s = shell.scaling(app)
    foot = tk.Frame(parent, background=bg)
    foot.pack(side="bottom", fill="x", padx=int(16 * s), pady=int(pady * s))
    made = [ttk.Button(foot, text=text, style=shell.button_style(app, kind, bg), command=cmd)
            for text, kind, cmd in buttons]
    shell.flow(foot, made, gap=int(8 * s), row_gap=int(6 * s), align="right")
    return foot, made


def chars_for(names, least=24, most=70):
    """(2.5.0) A dropdown's width (in characters) for its longest choice (bf_ui_shell.chars_for)."""
    return shell.chars_for(names, least, most)


def forge_state(app):
    """The book's Forgemaster record (book.forge): "yours" (locked settings), "ignored" (items left as they are),
    "no_disclaimer", "last_report", "undo". Without a book: the app's own, until a book is read."""
    book = getattr(app, "book", None)
    if book is not None:
        if not isinstance(getattr(book, "forge", None), dict):
            book.forge = {}
        return book.forge
    return app.__dict__.setdefault("_forge_loose", {})


def keep_unsaved(app):
    """(2.5.0) Forgemaster's own record changed (an item left as it is, its report, words that are right, the
    disclaimer): the project needs saving, but the book's pages are as they were. Not counted as an edit of the book
    (book_rev): the preview stays up to date, and so do its page checks (they had all gone from the list)."""
    app.__dict__["_unsaved"] = True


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
        place(app, self.win, 1000, 720)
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
                                anchor="w", justify="left")
        self.summary.pack(fill="x", padx=int(16 * s))
        wrapping(app, self.summary, 600)
        line = tk.Frame(self.win, background=bg)
        line.pack(fill="x", padx=int(16 * s), pady=(int(2 * s), int(6 * s)))
        self.fresh_lab = tk.Label(line, background=bg, foreground=C["text.muted"], font=shell.ui(10.5), anchor="w",
                                  justify="left")
        self.fresh_lab.pack(side="left", fill="x", expand=True)
        wrapping(app, self.fresh_lab, 400)
        self.preview_btn = ttk.Button(line, text="Update preview", style=shell.button_style(app, "secondary", bg,
                                                                                          small=True),
                                      command=self.update_preview)
        self.preview_btn.pack(side="right")
        # (2.5.0) the buttons wrap in a narrow window; the tick box and what Forgemaster is doing on a row above them
        buttons_row(app, self.win, bg, [("Check again", "secondary", self.refresh), ("Close", "primary", self.close)],
                    pady=10)
        opts = tk.Frame(self.win, background=bg)
        opts.pack(side="bottom", fill="x", padx=int(16 * s), pady=(int(6 * s), 0))
        opts.columnconfigure(1, weight=1)
        ttk.Checkbutton(opts, text="Show what you left as it is", variable=self.show_left,
                        style=app.S("Card.TCheckbutton"), command=self.refresh).grid(row=0, column=0, sticky="nw")
        self.status = tk.Label(opts, background=bg, foreground=C["text.warm"], font=shell.ui(10.5), anchor="w",
                               justify="left")
        self.status.grid(row=0, column=1, sticky="we", padx=(int(12 * s), 0))
        wrapping(app, self.status, 200)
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
        # (2.5.0) after a change the page checks of the last preview are out of date: shown as they were (greyed,
        # without a fix) until the preview is made again, instead of disappearing as if they had been fixed
        stale = []
        if not ctx.fresh() and (ctx.last.get("flow") or ctx.last.get("pages")):
            then = dict(ctx.last)
            then["fresh"] = True
            ids = {it.id for it in found}
            stale = [it for it in bf_forge.check(bf_forge.Context(ctx.s, ctx.book, then, ctx.locked, ctx.binding,
                                                                  ctx.flow_prefs, ctx.spell_ok), look_ahead=False)
                     if it.id not in ids and it.id not in ignored]
        self.stale = stale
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
        elif not items and self.__dict__.get("stale"):        # (2.5.0: only the last preview's, out of date)
            self.summary.configure(text=T("Update the preview, then check again."))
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
        stale = self.__dict__.get("stale") or []
        if stale:
            tk.Label(inner, text=T("From the last preview"), background=bg, foreground=C["text.muted"],
                     font=shell.ui(13, True), anchor="w").pack(fill="x", pady=(int(12 * s), int(2 * s)))
            note = tk.Label(inner, text=T("The preview was made before your last changes: these may be fixed now, "
                                          "or changed. Update the preview to check them again."),
                            background=bg, foreground=C["text.muted"], font=shell.ui(10.5), anchor="w",
                            justify="left")
            note.pack(fill="x", pady=(0, int(6 * s)))
            wrapping(self.app, note)
            for it in stale:
                self._row(inner, it, stale=True)
        if left:
            tk.Label(inner, text=T("Left as it is"), background=bg, foreground=C["text.muted"],
                     font=shell.ui(13, True), anchor="w").pack(fill="x", pady=(int(12 * s), int(2 * s)))
            for it in left:
                self._row(inner, it, left=True)
        self.list._fit()

    def _row(self, parent, it, left=False, stale=False):
        C, s, app = th.C, self.s, self.app
        bg = C["bg.surface"]
        row = tk.Frame(parent, background=bg)
        row.pack(fill="x", pady=(0, int(8 * s)))
        row.columnconfigure(1, weight=1)
        warm = it.level in ("must", "should") and not stale
        tk.Label(row, text=LEVEL_MARK.get(it.level, "•"), width=2, background=bg,
                 foreground=C["text.warm"] if warm else C["text.muted"], font=shell.ui(12, True)).grid(
            row=0, column=0, rowspan=3, sticky="n")
        head = tk.Label(row, text=T(bf_forge.LEVEL_NAMES[it.level]) + ":  " + T(it.what), background=bg,
                        foreground=C["text.muted"] if stale else C["text.primary"], font=shell.ui(11, True),
                        anchor="w", justify="left")
        head.grid(row=0, column=1, sticky="we")
        wrapping(app, head)
        what = T(it.why)
        if stale:                             # (no Fix until the preview is made again: what it found, and why)
            pass
        elif it.changes and it.also:
            # (2.5.0) the fix sets more than its own setting, so it doesn't cause another problem: every change listed
            what += "  " + T("Fix:") + " " + "; ".join(
                T(bf_forge.label(c.key)) + ": " + T(bf_forge.shown(c.before)) + " → " + T(bf_forge.shown(c.after))
                for c in it.changes if c.kind == "setting") + "  " + T(
                "(Set together, so the fix doesn't cause another problem.)")
        elif it.changes:
            what += "  " + T("Fix:") + " " + T(it.fix)
        elif it.advice:
            what += "  " + T(it.advice)
        if it.changes and it.risk and not stale:
            what += "  " + T("This fix may also make something else need a look: {0}").format(
                " ".join(T(x) for x in it.risk))
        where = (self.app.forge_where(it.keys[0]) if it.keys else None) or (T(it.where) if it.where else "")
        if where:
            what += "  (" + where + ")"
        body = tk.Label(row, text=what, background=bg, foreground=C["text.muted"], font=shell.ui(10.5), anchor="w",
                        justify="left")
        body.grid(row=1, column=1, sticky="we")
        wrapping(app, body)
        if it.locked:
            names = ", ".join(T(bf_forge.label(k)) for k in it.locked)
            lk = tk.Label(row, text=T("Locked: you set {0}.").format(names), background=bg, foreground=C["text.warm"],
                          font=shell.ui(10.5), anchor="w", justify="left")
            lk.grid(row=2, column=1, sticky="we")
            wrapping(app, lk)
        btns = tk.Frame(row, background=bg)
        btns.grid(row=0, column=2, rowspan=3, sticky="ne", padx=(int(8 * s), 0))
        style = shell.button_style(app, "secondary", bg, small=True)
        if stale:                             # (2.5.0: out of date - checked again with a new preview)
            ttk.Button(btns, text="Update preview", style=style, command=self.update_preview).pack(side="left")
            return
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
        keep_unsaved(self.app)
        self.refresh()

    def unignore(self, it):
        st = forge_state(self.app)
        st["ignored"] = sorted(set(st.get("ignored") or []) - {it.id})
        keep_unsaved(self.app)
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
        fresh = then is None and self.app.forge_context().fresh()
        self._remember_undo()
        made, reread = self.app.forge_apply(changes)
        st = forge_state(self.app)
        st.setdefault("undo", {}).setdefault("made", []).extend(made)
        self.say(T("{0} change(s) made.").format(len(made)) if made else "")
        # (2.5.0) the preview was up to date: it is made again, so the page checks are checked again at once
        after = then or ((lambda: self._preview_after(made)) if fresh and made else self.refresh)
        if reread:
            self._after_reread(after)
        else:
            after()

    def _preview_after(self, made):
        """(2.5.0) After a fix: the settings' checks at once, the page checks again once the preview is made."""
        self.refresh()
        if self.alive() and not self.app.busy:
            n = len(made)
            self.update_preview(then=lambda ok=True: (self.refresh(), self.say(
                T("{0} change(s) made.").format(n) if ok else "The preview wasn't made (see the message).")))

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
        # (2.5.0) Two fixes setting one setting to different values (a fix can set more than one, so it doesn't
        # cause another problem): the more important one is made now, the other one is checked again next round,
        # with the new settings (before, both were left).
        lv = {lvl: i for i, lvl in enumerate(bf_forge.LEVELS)}
        taken, now = {}, []
        for it in sorted(todo, key=lambda x: lv.get(x.level, 9)):
            sets = {c.key: c.after for c in it.changes if c.kind == "setting"}
            if any(k in taken and taken[k] != v for k, v in sets.items()):
                continue
            taken.update(sets)
            now.append(it)
        todo = now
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
        keep_unsaved(self.app)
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
        buttons_row(app, d, C["bg.surface"], [("Preview book", "secondary", lambda: (d.destroy(), app.preview_book())),
                                              ("Close", "primary", d.destroy)])
        if rep.get("stopped"):
            stop = tk.Label(d, text=T("The run stopped: the preview couldn't be made (see the message)."),
                            background=C["bg.surface"], foreground=C["text.warm"], font=shell.ui(10.5), anchor="w",
                            justify="left")
            stop.pack(side="bottom", fill="x", padx=int(16 * s), pady=(int(6 * s), 0))
            wrapping(app, stop)
        box = tk.Text(d, height=12, width=60, wrap="word", font=(th.UI, 10), padx=8, pady=6)
        th.style_text(box, app.k)
        box.pack(fill="both", expand=True, padx=int(16 * s), pady=(int(6 * s), 0))
        box.insert("end", "\n".join(self.report_lines(rep)))
        box.configure(state="disabled")
        place(app, d, 780, 560)

    def report_lines(self, rep):
        out = [T("Changed:")]
        for c in rep.get("made") or []:
            if c.get("kind") == "page":
                out.append("  • " + T("Page {0}: runs {1} line(s) long (a flow fix).").format(
                    c.get("key"), (c.get("data") or {}).get("lines", 0)))
            elif c.get("kind") == "unpage":
                out.append("  • " + T("Removed {0} flow fix(es) whose page moved.").format(
                    len((c.get("data") or {}).get("ids") or [])))
            elif c.get("kind") == "reread":
                out.append("  • " + T("The source was read again."))
            else:
                out.append("  • " + T(bf_forge.label(c.get("key"))) + ": " + T(bf_forge.shown(c.get("before"))) +
                           " → " + T(bf_forge.shown(c.get("after"))))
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
        state = {}
        buttons_row(app, d, bg, [("Cancel", "secondary", d.destroy),
                                 ("Finish my book", "primary", lambda: state["go"]())])
        body = tk.Frame(d, background=bg)
        body.pack(fill="x", padx=int(16 * s), pady=int(6 * s))
        body.columnconfigure(0, weight=1)
        vars_ = {}
        papers = list(bf_core.PAPERS)
        pv = tk.StringVar(value=paper if paper in papers else papers[0])
        rows = (("kind", "What kind of book is it?", bf_forge.KINDS, kind),
                ("bind", "How will you bind it?", bf_forge.BINDINGS, bind),
                ("printer", "How will you print it?", bf_forge.PRINTERS, printer),
                ("paper", "What paper will you print on?", None, None))
        for r, (key, q, opts, cur) in enumerate(rows):
            # (2.5.0) the question above its choices, the choices as wide as the longest one (in every language)
            lab = tk.Label(body, text=T(q), background=bg, foreground=C["text.primary"], font=shell.ui(11),
                           anchor="w", justify="left")
            lab.grid(row=2 * r, column=0, sticky="we", pady=(int(6 * s) if r else 0, int(2 * s)))
            wrapping(app, lab)
            if opts is None:
                names, v = papers, pv
            else:
                names = [T(n) for _k, n in opts]
                v = tk.StringVar(value=T(dict(opts).get(cur, opts[0][1])))
                vars_[key] = (v, opts)
            ttk.Combobox(body, textvariable=v, values=names, state="readonly", width=chars_for(names),
                         style=app.S("TCombobox")).grid(row=2 * r + 1, column=0, sticky="w")
        out = tk.Text(d, height=8, width=60, wrap="word", font=(th.UI, 10), padx=8, pady=6)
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
            lines += ["  • " + T(bf_forge.label(c.key)) + ": " + T(bf_forge.shown(c.before)) + " → " +
                      T(bf_forge.shown(c.after)) for c in changes] or ["  " + T("Nothing: the settings are already the recommended ones.")]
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
        state["go"] = go
        place(app, d, 760, 640)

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
        # (2.5.0) the buttons wrap in a narrow window; the goal's dropdown as wide as its longest choice
        _foot, (_close, find, use) = buttons_row(app, d, bg, [("Close", "secondary", d.destroy),
                                                              ("Find the settings", "secondary", None),
                                                              ("Use these settings", "primary", None)])
        use.configure(state="disabled")
        body = tk.Frame(d, background=bg)
        body.pack(fill="x", padx=int(16 * s), pady=int(6 * s))
        names = [(k, n) for k, n in bf_forge.GOALS]
        goals = [T(n).replace("{n}", "N") for _k, n in names]
        gv = tk.StringVar(value=goals[0])
        ttk.Combobox(body, textvariable=gv, values=goals, state="readonly", width=chars_for(goals),
                     style=app.S("TCombobox")).grid(row=0, column=0, sticky="w")
        tk.Label(body, text="N =", background=bg, foreground=C["text.primary"], font=shell.ui(11)).grid(
            row=0, column=1, padx=(int(10 * s), int(4 * s)))
        nv = tk.StringVar(value=str(max(1, (app.__dict__.get("_last_pages") or 100) - 8)))
        ttk.Spinbox(body, textvariable=nv, from_=0, to=5000, increment=1, width=8, style=app.S("TSpinbox")).grid(
            row=0, column=2, sticky="w")
        out = tk.Text(d, height=10, width=60, wrap="word", font=(th.UI, 10), padx=8, pady=6)
        th.style_text(out, app.k)
        out.pack(fill="both", expand=True, padx=int(16 * s), pady=(int(6 * s), 0))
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
        place(app, d, 760, 540)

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
        text = "\n".join("☐  " + x for x in lines)

        def copy_():
            d.clipboard_clear()
            d.clipboard_append(text)

        def save():
            path = filedialog.asksaveasfilename(parent=d, defaultextension=".txt", initialfile="Print checklist.txt",
                                                filetypes=[("Text", "*.txt")])
            if path:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text + "\n")
        buttons_row(app, d, bg, [("Copy", "secondary", copy_), ("Save as text...", "secondary", save),
                                 ("Close", "primary", d.destroy)])
        box = tk.Text(d, height=12, width=60, wrap="word", font=(th.UI, 10), padx=8, pady=6)
        th.style_text(box, app.k)
        box.pack(fill="both", expand=True, padx=int(16 * s), pady=(int(6 * s), 0))
        box.insert("end", text)
        box.configure(state="disabled")
        place(app, d, 720, 600)

    # ------------------------------------------------------------ (2.5.0) spelling: listed, never changed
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
        state = {}
        # (2.5.0) the buttons (wrapping in a narrow window) and the line about the words are packed first: the list
        # gets the room that is left, so neither is ever pushed out of the window
        buttons_row(app, d, bg, [("Right in this book", "secondary", lambda: state["right"](False)),
                                 ("Right in all my books", "secondary", lambda: state["right"](True)),
                                 ("Go there", "secondary", lambda: state["go"]()),
                                 ("Close", "primary", lambda: (d.destroy(), self.refresh()))])
        ctxt = tk.Label(d, background=bg, foreground=C["text.muted"], font=shell.ui(10.5), anchor="w", justify="left")
        ctxt.pack(side="bottom", fill="x", padx=int(16 * s), pady=(int(4 * s), 0))
        wrapping(app, ctxt, 500)
        body = tk.Frame(d, background=bg)
        body.pack(fill="both", expand=True, padx=int(16 * s), pady=int(6 * s))
        tree = ttk.Treeview(body, columns=("n", "where"), show="tree headings", height=10, selectmode="extended")
        try:
            hf = tkfont.nametofont("TkHeadingFont")
        except tk.TclError:
            hf = None
        for col, head, least, anchor in (("#0", "Unknown word", 180, "w"), ("n", "Times", 60, "e"),
                                         ("where", "First found in", 360, "w")):
            tree.heading(col, text=T(head))
            need = hf.measure(T(head)) + int(16 * s) if hf is not None else 0      # (the column's name shown whole)
            tree.column(col, width=max(int(least * s), need), minwidth=need, anchor=anchor)
        sb = ttk.Scrollbar(body, command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        tree.pack(side="left", fill="both", expand=True)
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
        state.update(right=right, go=go)
        fill()
        place(app, d, 740, 580)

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
        vars_ = {}

        def unlock(all_=False):
            keys = [k for k, v in vars_.items() if all_ or v.get()]
            app.forge_unlock(keys)
            d.destroy()
            self.refresh()
        buttons_row(app, d, bg, [("Unlock all", "secondary", lambda: unlock(True)), ("Unlock", "secondary", unlock),
                                 ("Close", "primary", d.destroy)])
        col = shell.ScrollColumn(d, bg=bg)
        col.pack(fill="both", expand=True, padx=int(16 * s), pady=int(6 * s))
        yours = sorted(app.forge_yours, key=lambda k: T(bf_forge.label(k)).lower())
        if not yours:
            none = tk.Label(col.inner, text=T("None yet: Forgemaster may change any setting."), background=bg,
                            foreground=C["text.muted"], font=shell.ui(11), anchor="w", justify="left")
            none.pack(fill="x")
            wrapping(app, none)
        for k in yours:
            v = tk.BooleanVar(value=False)
            cb = ttk.Checkbutton(col.inner, text=T(bf_forge.label(k)) + "  —  " +
                                 T(bf_forge.shown(app.collect().get(k, "")))[:60],
                                 variable=v, style=app.S("Card.TCheckbutton"))
            cb.pack(fill="x", anchor="w")
            app.wrap_button(cb)                  # (2.5.0: its words go on two lines rather than being cut off)
            vars_[k] = v
        col._fit()
        place(app, d, 640, 500)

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
        out.append("  • " + T(bf_forge.label(k)) + ": " + T(bf_forge.shown(v)))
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
    got = {"ok": False}
    # (2.5.0) the buttons first (they wrap in a narrow window and are never pushed out of it); the words scroll
    # when the screen is too low for all of them
    buttons_row(app, d, bg, [("Cancel", "secondary", d.destroy), ("Save a copy first...", "secondary",
                                                                  lambda: backup()),
                             ("Continue", "primary", lambda: ok())])
    sc = shell.ScrollColumn(d, bg=bg)
    sc.pack(fill="both", expand=True, padx=int(16 * s), pady=(0, int(6 * s)))
    body = sc.inner
    try:                       # (the paragraphs as wide as before, narrower on a narrow screen)
        wl = min(int(620 * s), app.winfo_screenwidth() - int(100 * s))
    except tk.TclError:
        wl = int(620 * s)
    for para in DISCLAIMER[1:]:
        tk.Label(body, text=T(para), background=bg, foreground=C["text.primary"], font=shell.ui(11), anchor="w",
                 justify="left", wraplength=wl).pack(fill="x", pady=(0, int(8 * s)))
    again = tk.BooleanVar(value=False)
    ttk.Checkbutton(body, text="Don't show this again for this book", variable=again,
                    style=app.S("Card.TCheckbutton")).pack(anchor="w")

    def ok():
        got["ok"] = True
        if again.get():
            forge_state(app)["no_disclaimer"] = True
            keep_unsaved(app)
        d.destroy()

    def backup():
        if app.forge_backup(d):
            ok()
    app._fit_dialog(d, sc)
    try:
        d.minsize(min(d.winfo_reqwidth(), wl + int(40 * s)), int(240 * s))
    except tk.TclError:
        pass
    d.bind("<Escape>", lambda e: d.destroy())
    try:
        d.grab_set()
    except tk.TclError:
        pass
    d.wait_window()
    return got["ok"]
