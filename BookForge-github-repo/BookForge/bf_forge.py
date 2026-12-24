"""Forgemaster (BookForge 2.5.0): check the whole book and fix what it finds - with BookForge's own rules, offline,
the same way every time. No window code here (bf_ui_forge is the window), so it is tested without a display.

    check(ctx)                 -> [Item]: every problem found, each with what / why / where, how sure, and its fix
    Context(s, book, last)     what a check reads: the settings (a copy), the book (read only) and what the last
                               preview found (app.exact: Book flow's record, each page's anchor, the contents fit...)
    PROFILES / profile(...)    Finish my book: the recommended settings for a kind of book, binding, printer, paper
    TARGETS                    Make it fit: the goals and the settings each may move, with their limits
    COVERAGE                   every BookForge setting and what Forgemaster does with it (the plan's Appendix A);
                               tests/test_forgemaster_coverage.py fails when a setting has no line

A fix is a list of Change records - a setting's new value, a flow fix on a page (2.5.0 Single pages), or reading
the source again - and is never applied here: the window applies it through BookForge's own functions, exactly as
if you had made the change (App.var(key).set, App.set_page_designs, App.scan). Forgemaster never changes the words
of the book, a setting you changed yourself (locked: Context.locked) or anything you did to the book itself (your
designs, single-page changes, Edit contents, your own pages): for those it gives advice.
"""
import dataclasses
import os
import re

import bf_core
from bf_i18n import N_

STEPS = ("src", "info", "front", "chap", "lay", "edit", "out")     # (the seven steps: bf_theme.TABS)
LEVELS = ("must", "should", "could", "note")
LEVEL_NAMES = {"must": N_("Must fix"), "should": N_("Should fix"), "could": N_("Could improve"), "note": N_("Note")}
LEVEL_WHY = {"must": N_("It would print wrong, or not at all."), "should": N_("It looks wrong in print."),
             "could": N_("Polish: the book is fine without it."), "note": N_("Just so you know.")}


def say(msg):
    """A sentence Forgemaster shows (translated where it is shown; marked here for the catalogue)."""
    return msg


# ---------------------------------------------------------------- the numbers it goes by (in one place)
RULES = {
    # The inside margin (the gutter) a book needs so its text doesn't disappear into the binding. A glued
    # (perfect bound) book opens less than a sewn one and needs more, the more pages it has (book printers' usual
    # guidance: 0.75 in up to about 200 pages, about 0.1 in more for each further 100 pages, 1 in at most).
    "gutter_glued": 0.75, "gutter_glued_per100": 0.1, "gutter_glued_from": 200, "gutter_glued_max": 1.0,
    "gutter_sewn": 0.5,                    # (a sewn book opens flat)
    "margin_min": 0.4,                     # top, bottom, outside: less is cut into by trimming and handling
    "margin_fix": 0.5,
    "text_least": 0.55,                    # (3.1.0) a fix never leaves the text less of the page's width or height than this
    "text_narrow": 0.5,                    # and margins that leave it less than this are found
    # A comfortable line: 45 to 85 characters (typography's usual 45-75, with room for small books' fonts).
    "chars_min": 45, "chars_max": 85, "chars_aim": 65, "char_em": 0.5,   # (a character is about half an em)
    "body_min": 8.0, "body_max": 16.0, "body_lo": 9.0, "body_hi": 14.0, "body_fix_small": 10.0, "body_fix_big": 12.0,
    "spacing_min": 1.1, "spacing_max": 2.0, "spacing_fix_tight": 1.2, "spacing_fix_loose": 1.5,
    # Sheets folded together in one signature, by paper thickness (in): thicker paper won't fold flat with more.
    "sig_max_sheets": ((0.0042, 8), (0.0045, 6), (0.0050, 5), (0.0055, 4), (1.0, 3)),
    "booklet_max_sheets": 12,              # a saddle-stitched booklet: about 48 pages before it won't close
    "dpi_min": 200,                        # fewer pixels per inch than this: visibly softer than the text
    "dpi_soft": 150,                       # and fewer than this: soft or blocky
    "dedication_chars": 500,               # more than this runs off a dedication page
    "toc_min_chapters": 6,                 # a contents page is worth having from about this many chapters
    "title_chars": 70,                     # running headers are cut at 70 characters (bf_pdf)
    "page_scale_off": 0.03,                # imposition scaling more than 3 % off the page's size
    "blank_starts": 3,                     # Right-hand page starts making at least this many blank pages
    "long_one_chapter_words": 15000,       # one "chapter" this long: chapters probably weren't found
    "spine_off": 0.3,                      # a measured spine this much (30 %) off the estimate
}


@dataclasses.dataclass
class Change:
    """One change a fix makes. kind: "setting" (key, before, after), "page" (a flow fix on page `key`: data is the
    change for book.designs["changes"]), "unpage" ((2.5.0) remove Forgemaster's own flow fixes whose page moved:
    data["ids"]) or "reread" (read the source again after the settings change)."""
    kind: str
    key: str
    before: object = None
    after: object = None
    data: dict = None


@dataclasses.dataclass
class Item:
    id: str                      # the check and what it is about ("gutter", "short_last:57")
    check: str
    step: str                    # one of STEPS
    level: str                   # one of LEVELS
    what: str                    # one sentence (English; shown translated)
    why: str                     # why it matters, one sentence
    where: str                   # the step and section ("Page Design → Margins & spacing")
    keys: tuple = ()             # the settings it is about (Go there shows the first)
    changes: list = dataclasses.field(default_factory=list)    # the fix (empty: advice only)
    fix: str = ""                # what the fix does, in words
    advice: str = ""             # what only you can do
    pages: tuple = ()
    locked: tuple = ()           # settings the fix would change that you set yourself (filled in by check)
    also: tuple = ()             # (2.5.0) settings its fix sets too, so it doesn't cause another problem (keys)
    risk: tuple = ()             # (2.5.0) what its fix would still make worse (sentences), when nothing could prevent it

    def fixable(self):
        return bool(self.changes) and not self.locked


class Context:
    """What the checks read. s: the settings (a copy, every key); book: the book (read only, or None); last: what the
    last preview found (App.exact: "flow", "anchors", "changes", "page_info", "pages", "contents_fit", "toc_labels",
    "empty_pages", "fresh"); locked: the settings you set yourself; binding: Finish my book's answer, if given."""

    def __init__(self, s, book=None, last=None, locked=(), binding=None, flow_prefs=None, spell_ok=()):
        self.s = dict(bf_core.DEFAULTS)
        try:
            import bf_impose
            self.s.update(bf_impose.IMPOSE_DEFAULTS)
        except Exception:
            pass
        self.s.update(s or {})
        self.book = book
        self.last = last or {}
        self.locked = set(locked or ())
        self.binding = binding
        self.flow_prefs = flow_prefs
        self.spell_ok = set(spell_ok or ())          # (words you said are right: this book's and all your books')
        self._cache = {}

    # -- the book
    def chapters(self):
        if self.book is None:
            return []
        return [c for c in self.book.active() if c.level != 0]

    def words(self):
        if "words" not in self._cache:
            n = 0
            for ch in self.chapters():
                for b in ch.blocks:
                    if b.text:
                        n += len(bf_core.plain(b.text).split())
                    for ln in b.lines or []:
                        n += len(bf_core.plain(ln).split())
            self._cache["words"] = n
        return self._cache["words"]

    def language(self):
        """The book's language: the one chosen (Book language), the book's own (an EPUB says it), or a guess from
        its letters (bf_core.content_language); "" when it isn't known (the language checks then say nothing)."""
        if "lang" not in self._cache:
            lang = self.s.get("book_language") or "Auto"
            if lang == "Auto" and self.book is not None:
                tag = (getattr(self.book, "language", "") or "").strip()     # (the EPUB's, or "en": not known)
                try:
                    found = bf_core.content_language(self.s, "" if tag.lower() not in ("", "en") else
                                                     _all_text(self, self.chapters()[:3], 40), {"language": tag})
                except Exception:
                    found = None
                lang = found or (tag.split("-")[0].lower() if tag else "")
            self._cache["lang"] = "" if lang == "Auto" else lang
        return self._cache["lang"]

    def title(self):
        return (self.s.get("title") or "").strip() or ((getattr(self.book, "title", "") or "").strip()
                                                      if self.book is not None else "")

    def author(self):
        return (self.s.get("author") or "").strip() or ((getattr(self.book, "author", "") or "").strip()
                                                       if self.book is not None else "")

    # -- the pages
    def page_inches(self):
        try:
            return bf_core.page_size_inches(self.s)
        except Exception:
            return None

    def pages(self):
        """The book's pages: the last preview's (when it is the book as it is now), else an estimate."""
        if self.fresh() and self.last.get("pages"):
            return int(self.last["pages"])
        if "est_pages" not in self._cache:
            size = self.page_inches()
            words = self.words()
            if not size or not words:
                self._cache["est_pages"] = 0
            else:
                w, h = size
                fw = max(1.0, (w - self.num("margin_inner") - self.num("margin_outer")) * 72)
                fh = max(1.0, (h - self.num("margin_top") - self.num("margin_bottom")) * 72)
                body = max(4.0, self.num("body_size"))
                lines = fh / (body * max(0.8, self.num("line_spacing")))
                per_line = fw / (body * RULES["char_em"]) / 6.0          # (about 6 characters a word, space included)
                self._cache["est_pages"] = int(words / max(1.0, lines * per_line)) + 1 + len(self.chapters())
        return self._cache["est_pages"]

    def fresh(self):
        return bool(self.last.get("fresh"))

    def num(self, key, default=0.0):
        try:
            return float(self.s.get(key))
        except (TypeError, ValueError):
            return default

    def plan(self):
        """(info, sides) of the imposition for the book's pages (bf_impose.plan_imposition), or (None, [])."""
        if "plan" not in self._cache:
            try:
                import bf_impose
                size = self.page_inches()
                n = max(1, self.pages() or 1)
                ss = dict(self.s)
                if int(ss.get("sig_sheets") or 0) <= 0 and str(ss.get("sig_format", "")).startswith("Standard"):
                    ss["sig_format"] = "Booklet (one signature)"            # (as run_build)
                info, sides = bf_impose.plan_imposition([(size[0] * 72, size[1] * 72)] * n, ss, log=lambda m: None)
                self._cache["plan"] = (info, sides)
            except Exception:
                self._cache["plan"] = (None, [])
        return self._cache["plan"]

    def page_scale(self):
        """How much the printing sheets scale the book's pages (1.0 = their own size), or None."""
        if not self.s.get("fmt_impose"):
            return None
        info, sides = self.plan()
        if not sides:
            return None
        try:
            import bf_impose
            g = bf_impose.first_placement(sides)
            if g is None or getattr(g, "kind", "") == "small":
                return None
            return float(g.sx)
        except Exception:
            return None

    def thickness(self):
        try:
            return bf_core.paper_thickness_in(self.s)
        except Exception:
            return 0.004

    def flow_checks(self):
        """Book flow's checks on the last preview (bf_flow.report), when the preview is the book as it is now."""
        rec = self.last.get("flow")
        if not rec or not self.fresh():
            return []
        try:
            import bf_flow
            return bf_flow.report(rec, self.s, self.flow_prefs)
        except Exception:
            return []

    def fixed(self):
        """A PDF printed as it is ("Keep the pages as they are"): its pages aren't typeset, so most checks don't apply."""
        return bool(getattr(self.book, "fixed_pdf", "")) if self.book is not None else False

    def designed(self):
        import bf_design
        return self.book is not None and bf_design.page_designs(self.book) is not None


# ---------------------------------------------------------------- the checks
CHECKS = []          # [(id, step, function)]; each function(ctx) -> [Item]
CHECK_KEYS = {}      # id -> the settings the check looks at (tests/test_forgemaster_coverage.py reads it)


def _check(cid, step, keys=()):
    def deco(fn):
        CHECKS.append((cid, step, fn))
        CHECK_KEYS[cid] = tuple(keys)
        return fn
    return deco


def setting(key, before, after):
    return Change("setting", key, before, after)


def _choose(value, options):
    return value if value in options else options[0]


# ---- 1. Import Book
@_check("src_missing", "src", ('source_path', 'source_mode'))
def _src_missing(ctx):
    p = (ctx.s.get("source_path") or "").strip()
    if ctx.s.get("source_mode") != "file" or not p or os.path.isfile(p) or ctx.book is not None:
        return []
    return [Item("src_missing", "src_missing", "src", "must",
                 say(f"The source file isn't there any more: {os.path.basename(p)}."),
                 say("BookForge can't read the book without it."),
                 say("Import Book → Choose a source"), ("source_path",),
                 advice=say("Choose the file again (it may have been moved or renamed)."))]


def _all_text(ctx, chapters=None, limit=None):
    out = []
    for ch in (chapters if chapters is not None else ctx.chapters()):
        for b in ch.blocks[:limit]:
            if b.text:
                out.append(bf_core.plain(b.text))
    return " ".join(out)


@_check("src_gutenberg", "src", ('strip_gutenberg',))
def _src_gutenberg(ctx):
    if ctx.s.get("strip_gutenberg") or ctx.book is None:
        return []
    chs = ctx.chapters()
    edge = chs[:2] + chs[-2:]
    text = _all_text(ctx, edge)
    if not re.search(r"Project Gutenberg", text, re.I):
        return []
    return [Item("src_gutenberg", "src_gutenberg", "src", "should",
                 say("Project Gutenberg's header or licence text is in the book's chapters."),
                 say("It would print as part of the story."),
                 say("Import Book → Text cleanup & section breaks"), ("strip_gutenberg",),
                 [setting("strip_gutenberg", False, True), Change("reread", "source")],
                 say("Turn on Remove Project Gutenberg text and read the source again (BookForge asks first if you "
                     "changed the book)."))]


@_check("src_empty_chapters", "src", ('drop_empty',))
def _src_empty(ctx):
    if ctx.s.get("drop_empty") or ctx.book is None:
        return []
    empty = [c for c in ctx.chapters() if not c.blocks]
    if not empty:
        return []
    return [Item("src_empty_chapters", "src_empty_chapters", "src", "could",
                 say(f"{len(empty)} chapter(s) have a title and no text."),
                 say("Each prints as a page with only a heading."),
                 say("Import Book → Text cleanup & section breaks"), ("drop_empty",),
                 [setting("drop_empty", False, True), Change("reread", "source")],
                 say("Turn on Leave out empty chapters and read the source again."))]


# ---- 2. Book Details
FILE_LIKE = re.compile(r"(\.(epub|pdf|docx?|txt|md|markdown|html?|rtf|odt)$)|^[\w-]*_[\w-]*$", re.I)


def _clean_name(t):
    t = re.sub(r"\.(epub|pdf|docx?|txt|md|markdown|html?|rtf|odt)$", "", t.strip(), flags=re.I)
    t = re.sub(r"[_]+", " ", t)
    t = re.sub(r"\b(final|v\d+|copy|draft)\b", "", t, flags=re.I)
    t = " ".join(t.split()).strip(" -")
    return t[:1].upper() + t[1:] if t else t


@_check("info_title", "info", ('title',))
def _info_title(ctx):
    if ctx.book is None:
        return []
    t = ctx.title()
    if not t:
        return [Item("info_no_title", "info_title", "info", "should", say("The book has no title."),
                     say("The title page, the cover and the running headers print it."),
                     say("Book Details → Book information"), ("title",),
                     advice=say("Type the book's title in Book Details."))]
    if FILE_LIKE.search(t):
        meta = (getattr(ctx.book, "title", "") or "").strip()
        new = meta if meta and not FILE_LIKE.search(meta) else _clean_name(t)
        if new and new != t:
            return [Item("info_title_file", "info_title", "info", "should",
                         say(f"The title looks like a file name: “{t}”."),
                         say("It prints on the title page and the cover as it is."),
                         say("Book Details → Book information"), ("title",),
                         [setting("title", ctx.s.get("title") or "", new)],
                         say(f"Use “{new}” as the title."))]
    return []


@_check("info_author", "info", ('author',))
def _info_author(ctx):
    if ctx.book is None or ctx.author():
        return []
    return [Item("info_no_author", "info_author", "info", "could", say("The book has no author."),
                 say("The title page and the cover have a line for it."),
                 say("Book Details → Book information"), ("author",),
                 advice=say("Type the author's name in Book Details (or leave it empty on purpose)."))]


@_check("info_dedication", "info", ('dedication',))
def _info_dedication(ctx):
    d = (ctx.s.get("dedication") or "").strip()
    if len(d) <= RULES["dedication_chars"]:
        return []
    return [Item("info_dedication", "info_dedication", "info", "should",
                 say(f"The dedication is long ({len(d)} characters) for a dedication page."),
                 say("It runs onto a second page, or prints small."),
                 say("Book Details → Dedication"), ("dedication",),
                 advice=say("Shorten it, or move the longer text to the Additional front page."))]


@_check("info_note", "info", ('note_title', 'note_text'))
def _info_note(ctx):
    if not (ctx.s.get("note_text") or "").strip() or (ctx.s.get("note_title") or "").strip():
        return []
    return [Item("info_note", "info_note", "info", "could", say("The additional front page has text and no heading."),
                 say("It prints as a page of text with nothing to say what it is."),
                 say("Book Details → Additional front page"), ("note_title",),
                 advice=say("Give it a heading, such as “Author's note” or “Foreword”."))]


# ---- 3. Book Structure
@_check("toc_count", "front", ('toc',))
def _toc_count(ctx):
    if ctx.book is None or ctx.fixed():
        return []
    n = len(ctx.chapters())
    if ctx.s.get("toc") and n <= 1:
        return [Item("toc_one", "toc_count", "front", "should",
                     say(f"The contents page lists {n} chapter(s)."),
                     say("A contents page with one entry is an empty-looking page."),
                     say("Book Structure → Contents page"), ("toc",),
                     [setting("toc", True, False)], say("Leave out the contents page."))]
    if not ctx.s.get("toc") and n >= RULES["toc_min_chapters"]:
        return [Item("toc_none", "toc_count", "front", "could",
                     say(f"The book has {n} chapters and no contents page."),
                     say("A reader can't find a chapter without one."),
                     say("Book Structure → Contents page"), ("toc",),
                     [setting("toc", False, True)], say("Add the contents page."))]
    return []


@_check("toc_typed", "front", ('toc',))
def _toc_typed(ctx):
    if ctx.book is None or not ctx.s.get("toc") or not getattr(ctx.book, "toc", None) or not ctx.fresh():
        return []
    real = ctx.last.get("toc_labels") or {}
    stale = [e for e in ctx.book.toc if (e.get("page") or "").strip() and real.get(e.get("uid")) and
             (e.get("page") or "").strip() != real.get(e.get("uid")) and e.get("show", True)]
    if not stale:
        return []
    return [Item("toc_typed", "toc_typed", "front", "should",
                 say(f"{len(stale)} page number(s) typed in Edit contents aren't the pages the chapters start on."),
                 say("The contents page would send readers to the wrong pages."),
                 say("Chapters & Contents → Table of contents"), (),
                 advice=say("Edit contents: empty the Page number box of those entries (automatic), or type the "
                            "right numbers."))]


@_check("blank_last_sheet", "front", ('notes_pages',))
def _blank_last_sheet(ctx):
    if not ctx.s.get("fmt_impose") or ctx.book is None or not ctx.pages():
        return []
    info, _sides = ctx.plan()
    n = int((info or {}).get("blanks") or 0)
    if n < 2 or int(ctx.s.get("notes_pages") or 0):
        return []
    return [Item("blank_last_sheet", "blank_last_sheet", "front", "note",
                 say(f"{n} blank pages finish the last sheet of paper."),
                 say("They are printed and bound anyway: lined notes pages make them useful."),
                 say("Book Structure → End of the book"), ("notes_pages",),
                 [setting("notes_pages", 0, n)], say(f"Make them {n} lined notes pages."))]


# ---- 4. Chapters & Contents
@_check("chap_found", "chap", ('split_mode', 'running_heads'))
def _chap_found(ctx):
    chs = ctx.chapters()
    if ctx.book is None or getattr(ctx.book, "fixed_pdf", ""):
        return []
    out = []
    if len(chs) == 1 and ctx.words() >= RULES["long_one_chapter_words"]:
        out.append(Item("chap_one", "chap_found", "chap", "should",
                        say(f"BookForge found one chapter in {ctx.words():,} words."),
                        say("The chapters probably weren't found, so there is no contents and no chapter pages."),
                        say("Chapters & Contents → Chapter detection"), ("split_mode",),
                        advice=say("Try another way of finding chapters (Chapter detection), or your own chapter "
                                   "words; Detected chapters shows what each finds.")))
    titles = [bf_core.plain(c.title or c.label or "").strip().lower() for c in chs]
    dup = sorted({t for t in titles if t and titles.count(t) > 1})
    if dup:
        out.append(Item("chap_duplicates", "chap_found", "chap", "could",
                        say(f"{len(dup)} chapter title(s) are used more than once (“{dup[0]}”)."),
                        say("The contents page lists them twice and readers can't tell them apart."),
                        say("Chapters & Contents → Detected chapters"), (),
                        advice=say("Rename them in Detected chapters, if they aren't meant to be the same.")))
    if ctx.s.get("running_heads"):
        long_ = [c for c in chs if len(bf_core.plain(c.title or "")) > RULES["title_chars"]]
        if long_:
            out.append(Item("chap_long_titles", "chap_found", "chap", "could",
                            say(f"{len(long_)} chapter title(s) are longer than a running header holds."),
                            say("The headers print them cut with “...”."),
                            say("Chapters & Contents → Detected chapters"), ("running_heads",),
                            advice=say("Shorten those titles, or turn off Running headers.")))
    return out


# ---- 5. Page Design
def _fit_sizes(ctx):
    """[(name, scale)] of the preset page sizes the printing sheets print at their own size (scale 1)."""
    import bf_impose
    out = []
    n = max(4, min(ctx.pages() or 16, 64))
    for name, wh in bf_core.PAGE_SIZES.items():
        if wh is None:
            continue
        ss = dict(ctx.s, page_size=name)
        try:
            _info, sides = bf_impose.plan_imposition([(wh[0] * 72, wh[1] * 72)] * n, ss, log=lambda m: None)
            g = bf_impose.first_placement(sides)
        except Exception:
            continue
        if g is not None and getattr(g, "kind", "") != "small" and abs(float(g.sx) - 1.0) <= 0.005:
            out.append((name, wh))
    return out


@_check("page_scale", "lay", ('page_size', 'imp_scaling', 'imp_layout', 'sheet_size'))
def _page_scale(ctx):
    k = ctx.page_scale()
    if k is None or abs(k - 1.0) <= RULES["page_scale_off"]:
        return []
    cur = ctx.page_inches() or (0, 0)
    fits = _fit_sizes(ctx)
    fits.sort(key=lambda f: abs(f[1][0] * f[1][1] - cur[0] * cur[1]))
    where = say("Page Design → Book size & pages")
    if k < 1:
        what = say(f"The printing sheets shrink the book's pages to {round(k * 100)} % of their size.")
        why = say("The type prints smaller than you chose, with wide white borders on the sheets.")
    else:
        what = say(f"The printing sheets enlarge the book's pages to {round(k * 100)} % of their size.")
        why = say("The type and margins print bigger than you chose.")
    # (a note: printing a page smaller on purpose - two pages on a sheet of the same paper - is common, so Run
    # Forgemaster leaves it; Fix changes the page size)
    if not fits:
        return [Item("page_scale", "page_scale", "lay", "note", what, why, where, ("page_size",),
                     advice=say("Choose a book page size that is half (Folio) or a quarter (Quarto) of the printer "
                                "paper, or another layout."))]
    name = fits[0][0]
    return [Item("page_scale", "page_scale", "lay", "note", what, why, where, ("page_size",),
                 [setting("page_size", ctx.s.get("page_size"), name)],
                 say(f"Use the book page size {name}: the sheets print it at its own size."))]


def gutter_need(ctx):
    """The inside margin (in) the book needs for its binding and page count (RULES)."""
    if ctx.binding in ("sewn", "coptic", "saddle"):
        return RULES["gutter_sewn"]
    pages = ctx.pages() or 0
    over = max(0, pages - RULES["gutter_glued_from"])
    return min(RULES["gutter_glued_max"], round(RULES["gutter_glued"] + RULES["gutter_glued_per100"] * over / 100,
                                                2))


MARGINS = ("margin_inner", "margin_outer", "margin_top", "margin_bottom")


def text_share(s, size):
    """(3.1.0) How much of the page (width, height in inches) the margins leave to the text: (of its width, of its height)."""
    m = {k: float(s.get(k) or 0) for k in MARGINS}
    return (size[0] - m["margin_inner"] - m["margin_outer"]) / size[0], (size[1] - m["margin_top"] - m["margin_bottom"]) / size[1]


def narrow_text(s, size):
    """(3.1.0) {setting: its standard value} when the margins leave only a narrow block of text (less than half of the page's
    width or height), else {}. Small pages are left alone."""
    try:
        if not size or size[0] < 5 or min(text_share(s, size)) >= RULES["text_narrow"]:
            return {}
    except (TypeError, ValueError):
        return {}
    d = bf_core.DEFAULTS
    std = {k: d[k] for k in MARGINS}
    if min(text_share(std, size)) < RULES["text_least"]:
        std = {k: 0.75 if k in ("margin_inner", "margin_outer") else 0.7 for k in MARGINS}
    return {k: v for k, v in std.items() if float(s.get(k) or 0) != v}


@_check("text_block", "lay", MARGINS)
def _text_block(ctx):
    size = ctx.page_inches()
    if ctx.fixed() or not size:
        return []
    new = narrow_text(ctx.s, size)
    if not new:
        return []
    w = size[0] - ctx.num("margin_inner") - ctx.num("margin_outer")
    h = size[1] - ctx.num("margin_top") - ctx.num("margin_bottom")
    std = dict({k: ctx.num(k) for k in MARGINS}, **new)
    return [Item("text_block", "text_block", "lay", "should",
                 say(f"The margins leave a block of text only {w:.2f} × {h:.2f} in big on a {size[0]:g} × {size[1]:g} in page."),
                 say("Most of the page stays empty, and with one margin much wider the text sits off to one side."),
                 say("Page Design → Margins & spacing"), MARGINS, [setting(k, ctx.num(k), v) for k, v in new.items()],
                 say(f"Set the margins to {std['margin_inner']:g} in inside, {std['margin_outer']:g} in outside, "
                     f"{std['margin_top']:g} in at the top and {std['margin_bottom']:g} in at the bottom."))]


SHEET_MARGINS = ("imp_fore", "imp_binding", "imp_top", "imp_bottom")


def squeezed(ctx):
    """(3.1.0) (scale now, scale without them) when the printing sheets' own margins shrink the pages a lot, else None."""
    k = ctx.page_scale()
    if k is None or not any(ctx.num(m) > 0 for m in SHEET_MARGINS):
        return None
    k0 = Context(dict(ctx.s, **{m: 0.0 for m in SHEET_MARGINS}), ctx.book, ctx.last).page_scale()
    return (k, k0) if k0 and k < 0.85 * k0 else None


@_check("sheet_margins", "out", SHEET_MARGINS)
def _sheet_margins(ctx):
    got = squeezed(ctx)
    if got is None:
        return []
    k, k0 = got
    return [Item("sheet_margins", "sheet_margins", "out", "should",
                 say(f"The printing sheets' own margins shrink the pages to {round(k * 100)} % of their size (without them: "
                     f"{round(k0 * 100)} %)."),
                 say("The type prints much smaller than you chose."),
                 say("Print & Export → Advanced output settings"), SHEET_MARGINS,
                 [setting(m, ctx.num(m), 0.0) for m in SHEET_MARGINS if ctx.num(m) > 0],
                 say("Set the sheets' margins to 0. The book's own margins stay as they are."))]


@_check("margins", "lay", MARGINS)
def _margins(ctx):
    out = []
    if ctx.fixed():
        return out
    k = ctx.page_scale() or 1.0
    inner = ctx.num("margin_inner")
    need = gutter_need(ctx)
    if inner * k < need - 0.005 and ctx.book is not None:
        glued = ctx.binding not in ("sewn", "coptic", "saddle")
        new = round(need / k + 0.004, 2)
        out.append(Item("gutter", "margins", "lay", "should",
                        # (2.5.0) a whole sentence for each binding: "glued" / "sewn" put into one sentence stayed
                        # English in the other languages
                        say(f"The inside margin is {inner * k:.2f} in on the printed page; a glued book of "
                            f"{ctx.pages()} pages needs about {need:.2f} in.") if glued else
                        say(f"The inside margin is {inner * k:.2f} in on the printed page; a sewn book of "
                            f"{ctx.pages()} pages needs about {need:.2f} in."),
                        say("Text near the spine disappears into the binding when the book is opened."),
                        say("Page Design → Margins & spacing"), ("margin_inner",),
                        [setting("margin_inner", inner, new)], say(f"Set the inside margin to {new:.2f} in.")))
    for key, name in (("margin_top", "top"), ("margin_bottom", "bottom"), ("margin_outer", "outside")):
        v = ctx.num(key)
        if v * k < RULES["margin_min"] - 0.005:
            new = round(RULES["margin_fix"] / k + 0.004, 2)
            out.append(Item(f"margin:{key}", "margins", "lay", "should",
                            {"top": say(f"The top margin is {v * k:.2f} in on the printed page."),     # (2.5.0:
                             "bottom": say(f"The bottom margin is {v * k:.2f} in on the printed page."),  # whole
                             "outside": say(f"The outside margin is {v * k:.2f} in on the printed page.")  # sentences)
                             }[name],
                            say("Trimming and thumbs reach that close to the edge; the text looks crowded."),
                            say("Page Design → Margins & spacing"), (key,),
                            [setting(key, v, new)], say(f"Set it to {new:.2f} in.")))
    size = ctx.page_inches()
    if out and size and min(text_share(dict(ctx.s, **{c.key: c.after for it in out for c in it.changes}), size)) < \
            RULES["text_least"]:
        # (3.1.0: the sheets shrink the pages so much that margins big enough on paper would leave a narrow column of text
        # on the page; the shrinking is the problem, and a book made with other settings later would keep those margins)
        for it in out:
            it.changes, it.fix = [], ""
            it.advice = say("The printing sheets shrink the pages a lot, so wider margins would leave only a narrow block of "
                            "text. Choose a smaller book page size, larger paper or another layout instead.")
    return out


def chars_per_line(ctx, body=None):
    size = ctx.page_inches()
    if not size:
        return None
    fw = (size[0] - ctx.num("margin_inner") - ctx.num("margin_outer")) * 72
    body = body or ctx.num("body_size")
    if fw <= 0 or body <= 0:
        return None
    return fw / (body * RULES["char_em"])


@_check("type", "lay", ('body_size', 'line_spacing'))
def _type(ctx):
    out = []
    if ctx.fixed():
        return out
    body = ctx.num("body_size")
    if body < RULES["body_min"]:
        out.append(Item("body_small", "type", "lay", "should", say(f"The body text is {body:g} pt."),
                        say("Most readers find text under 8 pt hard to read on paper."),
                        say("Page Design → Fonts & typography"), ("body_size",),
                        [setting("body_size", body, RULES["body_fix_small"])],
                        say(f"Set Body size to {RULES['body_fix_small']:g} pt.")))
        return out
    if body > RULES["body_max"]:
        out.append(Item("body_big", "type", "lay", "could", say(f"The body text is {body:g} pt."),
                        say("Text this big is large print: more pages and fewer words a line."),
                        say("Page Design → Fonts & typography"), ("body_size",),
                        [setting("body_size", body, RULES["body_fix_big"])],
                        say(f"Set Body size to {RULES['body_fix_big']:g} pt (or keep it for large print).")))
        return out
    cpl = chars_per_line(ctx)
    if cpl is not None and not (RULES["chars_min"] <= cpl <= RULES["chars_max"]):
        aim = RULES["chars_aim"]
        best = None
        for step in range(int(RULES["body_lo"] * 4), int(RULES["body_hi"] * 4) + 1):
            b = step / 4
            c = chars_per_line(ctx, b)
            if c is not None and RULES["chars_min"] <= c <= RULES["chars_max"]:
                if best is None or abs(c - aim) < abs(chars_per_line(ctx, best) - aim):
                    best = b
        long_ = cpl > RULES["chars_max"]
        what = say(f"Lines hold about {round(cpl)} characters.")
        why = (say("Lines that long are hard to follow from one to the next.") if long_ else
               say("Lines that short break words and phrases too often."))
        if best is not None and abs(best - body) >= 0.25:
            out.append(Item("line_length", "type", "lay", "should", what, why,
                            say("Page Design → Fonts & typography"), ("body_size",),
                            [setting("body_size", body, best)],
                            say(f"Set Body size to {best:g} pt (about {round(chars_per_line(ctx, best))} characters "
                                f"a line).")))
        else:
            out.append(Item("line_length", "type", "lay", "should", what, why,
                            say("Page Design → Margins & spacing"), ("margin_outer",),
                            advice=say("Change the page size or the margins so a line holds 45 to 85 characters.")))
    sp = ctx.num("line_spacing")
    if sp < RULES["spacing_min"]:
        out.append(Item("spacing_tight", "type", "lay", "should", say(f"The line spacing is {sp:g}."),
                        say("The lines nearly touch: hard to read."), say("Page Design → Fonts & typography"),
                        ("line_spacing",), [setting("line_spacing", sp, RULES["spacing_fix_tight"])],
                        say(f"Set Line spacing to {RULES['spacing_fix_tight']:g}.")))
    elif sp > RULES["spacing_max"]:
        out.append(Item("spacing_loose", "type", "lay", "could", say(f"The line spacing is {sp:g}."),
                        say("The lines are far apart: the page looks empty and the book gets long."),
                        say("Page Design → Fonts & typography"), ("line_spacing",),
                        [setting("line_spacing", sp, RULES["spacing_fix_loose"])],
                        say(f"Set Line spacing to {RULES['spacing_fix_loose']:g}.")))
    return out


HYPH_FOR = {"en": ("English (US)", "English (UK)"), "fr": ("French",), "de": ("German",), "es": ("Spanish",),
            "it": ("Italian",), "pt": ("Portuguese (Brazil)", "Portuguese (Portugal)"), "nl": ("Dutch",),
            "sv": ("Swedish",), "da": ("Danish",), "no": ("Norwegian",), "nb": ("Norwegian",), "nn": ("Norwegian",),
            "fi": ("Finnish",), "pl": ("Polish",), "cs": ("Czech",), "hu": ("Hungarian",), "ru": ("Russian",),
            "uk": ("Ukrainian",), "el": ("Greek",), "la": ("Latin",)}       # (the languages bf_pdf.HYPH_LANGS has)


def hyph_for(lang):
    """The hyphenation choices for a language code ("en", "pt-BR"...), () when BookForge has no rules for it."""
    return HYPH_FOR.get((lang or "").split("-")[0].lower(), ())


@_check("hyphenation", "lay", ('hyph_lang', 'book_language'))
def _hyphenation(ctx):
    lang = ctx.language()
    hy = ctx.s.get("hyph_lang") or "Off"
    if ctx.book is None or hy == "Off" or ctx.fixed() or not lang:
        return []
    want = hyph_for(lang)
    if want and hy in want:
        return []
    if lang.split("-")[0].lower() == "en":
        return []           # ("en" is also what a book whose language isn't known says: not sure enough)
    if want:
        return [Item("hyph_lang", "hyphenation", "lay", "should",
                     say(f"Words are hyphenated by {hy} rules in a book that isn't in that language."),
                     say("Words break in the wrong places."), say("Page Design → Hyphenation & line breaks"),
                     ("hyph_lang",), [setting("hyph_lang", hy, want[0])], say(f"Hyphenate by {want[0]} rules."))]
    return [Item("hyph_lang", "hyphenation", "lay", "should",
                 say(f"Words are hyphenated by {hy} rules in a book that isn't in that language."),
                 say("Words break in the wrong places."), say("Page Design → Hyphenation & line breaks"),
                 ("hyph_lang",), [setting("hyph_lang", hy, "Off")],
                 say("Turn hyphenation off (BookForge has no rules for this language)."))]


@_check("numbers", "lay", ('pn_hide_title', 'pn_hide_blank', 'pn_numerals', 'pn_position', 'pn_mode'))
def _numbers(ctx):
    out = []
    if ctx.fixed():
        return out
    if ctx.s.get("title_page") and str(ctx.s.get("pn_mode", "")).startswith("Every") and \
            not ctx.s.get("pn_hide_title") and ctx.s.get("pn_position") != "None" and not ctx.designed():
        out.append(Item("title_number", "numbers", "lay", "could", say("The title page prints a page number."),
                        say("Books leave the title page without a number."),
                        say("Page Design → Page numbers & headers"), ("pn_hide_title",),
                        [setting("pn_hide_title", False, True)], say("Turn on Hide number on the title page.")))
    if not ctx.s.get("pn_hide_blank") and ctx.s.get("pn_position") != "None" and not ctx.designed():
        out.append(Item("blank_numbers", "numbers", "lay", "could", say("Blank pages print page numbers."),
                        say("A blank page with only a number looks like a printing mistake."),
                        say("Page Design → Page numbers & headers"), ("pn_hide_blank",),
                        [setting("pn_hide_blank", False, True)], say("Turn on Hide number on blank pages.")))
    if "Roman" in str(ctx.s.get("pn_numerals", "")) and (ctx.pages() or 0) > 3999:
        out.append(Item("roman_big", "numbers", "lay", "must", say("Roman numerals go up to 3999; the book is longer."),
                        say("The pages after 3999 print 1, 2, 3 instead."), say("Page Design → Page numbers & headers"),
                        ("pn_numerals",), advice=say("Use Arabic numerals.")))
    return out


@_check("designs_off_page", "lay", ())
def _designs_off(ctx):
    import bf_design
    if ctx.book is None:
        return []
    out = []
    for key, name in (("page_odd", say("odd page design")), ("page_even", say("even page design")),
                      ("chapter", say("chapter title page design"))):
        des = (getattr(ctx.book, "designs", None) or {}).get(key)
        if not isinstance(des, dict) or not (des.get("use") or key == "page_even" and
                                             bf_design.page_designs(ctx.book) is not None):
            continue
        off = []
        for it in des.get("items") or []:
            x, y, w, h = (bf_design.num(it.get(k), -5, 5, 0) for k in ("x", "y", "w", "h"))
            x0, x1, y0, y1 = min(x, x + w), max(x, x + w), min(y, y + h), max(y, y + h)
            if x1 < 0.001 or y1 < 0.001 or x0 > 0.999 or y0 > 0.999:
                off.append(it)
        if off:
            out.append(Item(f"design_off:{key}", "designs_off_page", "lay", "should",
                            {"page_odd": say(f"{len(off)} item(s) of the odd page design are off the page."),
                             "page_even": say(f"{len(off)} item(s) of the even page design are off the page."),
                             "chapter": say(f"{len(off)} item(s) of the chapter title page design are off the "
                                            f"page.")}[key],                       # (2.5.0: whole sentences)
                            say("They don't print."), say("Page Design → Page designs"), (),
                            advice=say("Open the page designer and drag them onto the page, or delete them.")))
    return out


def _page_change(ctx, p, lines=0, spread=0):
    """A flow fix for page p of the last preview (its anchor), as a Change (2.5.0 Single pages)."""
    a = (ctx.last.get("anchors") or {}).get(p)
    if not a:
        return None
    import bf_design
    anchor = dict(a, side="odd" if p % 2 else "even") if ctx.designed() else dict(a)   # (without designs: either side)
    anchor.pop("designed", None)
    data = {"id": bf_design.new_id(), "scope": "page", "anchor": anchor, "items": {}, "added": [], "bg": None,
            "nothing": False, "lines": lines, "spread_lines": spread, "was": {"page": p, "label": str(p)},
            "by": "forgemaster"}
    return Change("page", str(p), None, None, data)


def _has_change(ctx, p):
    import bf_design
    a = (ctx.last.get("anchors") or {}).get(p)
    sig = bf_design.anchor_sig(a)
    return any(bf_design.anchor_sig(c.get("anchor")) == sig for c in bf_design.changes_of(ctx.book)) if sig else False


@_check("flow", "lay", ('chapter_start', 'hyph_min'))
def _flow(ctx):
    """Book flow's checks on the last preview, with the flow fixes Single pages has (2.5.0)."""
    out = []
    checks = ctx.flow_checks()
    if not checks:
        return out
    rec = ctx.last.get("flow") or {}
    for c in checks:
        key, pages = c["key"], c["pages"]
        if not pages and key not in ("sheet_fill",):
            continue
        where = say("Page Design → Page designs → Book flow")
        if key == "short_last":
            for p in pages[:12]:
                q = p - 1
                n = _lines(rec, p)
                if q < 1 or _has_change(ctx, q) or _has_change(ctx, p):
                    continue
                ch = _page_change(ctx, q, lines=n) if 1 <= n <= 2 else None
                out.append(Item(f"short_last:{p}", "flow", "lay", "could",
                                say(f"Page {p} ends a chapter with only a line or two."), say(
                                    "A chapter's last page with a line or two looks like an accident."), where, (),
                                [ch] if ch else [], say(f"Run page {q} {n} line(s) long (a flow fix) to take them "
                                                       f"back.") if ch else "",
                                "" if ch else (say("Too many lines to take back on the page before: change a "
                                                   "setting a little, or let it be.") if n > 2 else
                                               say("Update the preview, then check again.")), (p,)))
        elif key == "uneven":
            for p in pages[:12]:
                lo = _shorter(rec, p)
                if lo is None or _has_change(ctx, lo):
                    continue
                ch = _page_change(ctx, lo, lines=1)
                out.append(Item(f"uneven:{p}", "flow", "lay", "could",
                                say(f"The text of facing pages {p} and {p + 1} ends at different heights."),
                                say("An open book shows two pages whose text doesn't end level."), where, (),
                                [ch] if ch else [], say(f"Run page {lo} one line long (a flow fix).") if ch else "",
                                "" if ch else say("Update the preview, then check again."), (p, p + 1)))
        elif key == "chapter_blanks":
            n = len(pages)
            if ctx.s.get("chapter_start") == "Right-hand page" and n >= RULES["blank_starts"]:
                out.append(Item("chapter_blanks", "flow", "lay", "note",
                                say(f"Starting chapters on right-hand pages adds {n} blank pages."),
                                say("More paper, and a thicker book; New page starts them on the next page."),
                                say("Page Design → Chapter styling"), ("chapter_start",),
                                [setting("chapter_start", "Right-hand page", "New page")],
                                say("Start chapters on a new page (left or right).")))
        elif key == "ladder":
            hm = int(ctx.num("hyph_min", 6))
            if hm < 8 and ctx.s.get("hyph_lang") != "Off":
                out.append(Item("ladder", "flow", "lay", "could",
                                say(f"{len(pages)} page(s) have three or more lines in a row ending with a hyphen."),
                                say("A stack of hyphens at the right edge catches the eye."),
                                say("Page Design → Hyphenation & line breaks"), ("hyph_min",),
                                [setting("hyph_min", hm, hm + 2)],
                                say(f"Hyphenate only words of {hm + 2} letters or more.")))
        elif key in ("empty",):
            out.append(Item("empty_pages", "flow", "lay", "must", say(f"{len(pages)} page(s) have nothing on them."),
                            say("Unplanned empty pages in a bound book look like a mistake."), where, (),
                            advice=say("Go to the pages in the Preview window: usually a picture or a page break "
                                       "before it."), pages=tuple(pages)))
        elif key in ("nearly_empty", "over_pic", "over_text", "no_number", "title_shrunk", "head_cut", "field_empty"):
            words = {"nearly_empty": say("Mostly a picture or a table that didn't fit below the text."),
                     "over_pic": say("Move the number into a margin, or make the picture smaller."),
                     "over_text": say("Move the item into a margin, or put it behind the text (Layer)."),
                     "no_number": say("A picture or something that can't be split needed the whole text area."),
                     "title_shrunk": say("Make the title boxes bigger in the page designer."),
                     "head_cut": say("Shorten the chapter titles."),
                     "field_empty": say("A field such as {part} has nothing to print on those pages.")}[key]
            out.append(Item(f"flow:{key}", "flow", "lay", "note" if key in ("no_number", "field_empty") else "could",
                            say(c["text"]), say("Book flow found it on the pages of the last preview."), where, (),
                            advice=words, pages=tuple(pages)))
    return out


def _lines(rec, p):
    """The lines on page p of the last preview's record."""
    v = (rec.get("pg") or {}).get(p)
    if not v:
        return 0
    return max(0, round((v[0] - v[1]) / max(1.0, rec.get("lead") or 1.0)))


def _shorter(rec, p):
    """The page of the spread p, p + 1 whose text ends higher (the shorter), or None."""
    pg = rec.get("pg") or {}
    a, b = pg.get(p), pg.get(p + 1)
    if not a or not b:
        return None
    return p if a[1] > b[1] else p + 1


@_check("page_changes", "lay", ())
def _page_changes(ctx):
    st = ctx.last.get("changes") or {}
    if ctx.book is None or not st:
        return []
    import bf_design
    bad = [c for c in bf_design.changes_of(ctx.book) if (st.get(c["id"]) or {}).get("state") in ("side", "lost")]
    if not bad:
        return []
    # (2.5.0) A fix that moves the book's pages (a text size, a page size...) leaves Forgemaster's own flow fixes on
    # pages that aren't there any more: those it can remove (the next preview's checks suggest new ones where they
    # are needed). Anything else is a change you made: only you can say where it goes.
    own = [c["id"] for c in bad if own_flow_fix(c)]
    mine = len(own) == len(bad)                  # (all of them Forgemaster's own: its fix removes them)
    return [Item("page_changes", "page_changes", "lay", "should",
                 say(f"{len(bad)} single-page change(s) aren't used: their page moved."),
                 say("Those pages print with their design only."), say("Page Design → Page designs → Single pages"),
                 (), [Change("unpage", "flow", None, None, {"ids": own})] if mine else [],
                 fix=say("Remove the flow fixes Forgemaster made there; the next preview suggests new ones where they "
                         "are needed.") if mine else "",
                 advice=say("Single pages lists them: Apply mirrored, Apply as it is, Attach to page or Remove."))]


def own_flow_fix(c):
    """(2.5.0) A single page's change Forgemaster made that only runs its page longer or shorter (a flow fix: no
    boxes, pictures or background of its own, nothing you added in Single pages): Forgemaster may remove it."""
    return (c.get("by") == "forgemaster" and not c.get("items") and not c.get("added") and not c.get("bg")
            and not c.get("nothing"))


# ---- 6. Book Editor
@_check("pictures", "edit", ())
def _pictures(ctx):
    if ctx.book is None:
        return []
    size = ctx.page_inches()
    if not size:
        return []
    try:
        from PIL import Image as _PILImage
        import io
        from bf_pictures import picture_scale
    except Exception:
        return []
    fw = (size[0] - ctx.num("margin_inner") - ctx.num("margin_outer")) * 72
    fh = (size[1] - ctx.num("margin_top") - ctx.num("margin_bottom")) * 72
    low, moving = [], 0
    for ch in ctx.chapters():
        for b in ch.blocks:
            if b.kind != "image" or not b.image:
                continue
            try:
                im = _PILImage.open(io.BytesIO(b.image))
                iw, ih = im.size
                if getattr(im, "is_animated", False) and getattr(im, "n_frames", 1) > 1:
                    moving += 1
            except Exception:
                continue
            k = picture_scale(iw, ih, int(b.img_width or 0), b.img_place if b.img_place in ("page", "full") else "",
                              fw, fh, size[0] * 72, size[1] * 72)
            if k > 0 and 72 / k < RULES["dpi_min"]:
                low.append((ch, round(72 / k)))
    out = []
    if low:
        out.append(Item("pictures_low", "pictures", "edit",
                        "should" if min(d for _c, d in low) < RULES["dpi_soft"] else "could",
                        say(f"{len(low)} picture(s) print at fewer than {RULES['dpi_min']} pixels per inch (as low "
                            f"as {min(d for _c, d in low)})."),
                        say("They look soft or blocky on paper."), say("Book Editor → the pictures"), (),
                        advice=say("Double-click those pictures in the Book Editor and make them smaller, or use "
                                   "pictures with more pixels.")))
    if moving:
        out.append(Item("pictures_moving", "pictures", "edit", "note",
                        say(f"{moving} animated picture(s) print as one still frame."),
                        say("Paper can't move; the e-book and web page keep the animation."),
                        say("Book Editor → the pictures"), ()))
    return out


# ---- 7. Print & Export
FORMATS = ("fmt_pdf", "fmt_impose", "fmt_cover", "fmt_epub", "fmt_docx", "fmt_html", "fmt_txt")


@_check("formats", "out", ('fmt_pdf', 'fmt_impose', 'fmt_cover', 'fmt_epub', 'fmt_docx', 'fmt_html', 'fmt_txt'))
def _formats(ctx):
    if any(ctx.s.get(k) for k in FORMATS):
        return []
    return [Item("nothing_to_make", "formats", "out", "must", say("No file is chosen to be made."),
                 say("Generate printing files would make nothing."), say("Print & Export → Output formats"),
                 ("fmt_pdf",), [setting("fmt_pdf", False, True)], say("Make the print PDF."))]


def sig_max(thickness):
    for limit, n in RULES["sig_max_sheets"]:
        if thickness <= limit + 1e-9:
            return n
    return RULES["sig_max_sheets"][-1][1]


@_check("signatures", "out", ('sig_sheets', 'sig_format', 'paper', 'paper_thickness', 'paper_thickness_unit'))
def _signatures(ctx):
    if not ctx.s.get("fmt_impose"):
        return []
    out = []
    fmt = str(ctx.s.get("sig_format", ""))
    t = ctx.thickness()
    most = sig_max(t)
    n = int(ctx.num("sig_sheets", 8))
    import bf_impose
    fold = ctx.s.get("imp_layout") in bf_impose.FOLD_LAYOUTS
    info, _sides = ctx.plan()
    biggest = n
    try:
        biggest = max(bf_impose.signature_plan(int((info or {}).get("sheets") or 0), ctx.s) or [n])
    except Exception:
        pass
    if fmt.startswith("Standard") and fold and n > most and biggest > most:
        out.append(Item("sig_thick", "signatures", "out", "should",
                        say(f"Signatures of {biggest} sheets are too thick to fold flat in this paper ({t:.4f} in)."),
                        say("Thick signatures spring open and make a wavy fore-edge; the inner sheets stick out."),
                        say("Print & Export → Binding & imposition"), ("sig_sheets",),
                        [setting("sig_sheets", n, most)], say(f"Use {most} sheets per signature.")))
    if fmt.startswith("Booklet") and fold:
        sheets = int((info or {}).get("sheets") or 0)
        if sheets > RULES["booklet_max_sheets"]:
            out.append(Item("booklet_thick", "signatures", "out", "should",
                            say(f"One booklet of {sheets} sheets is too thick to fold and staple."),
                            say("It won't close, and its middle pages stick out at the fore-edge."),
                            say("Print & Export → Binding & imposition"), ("sig_format", "sig_sheets"),
                            [setting("sig_format", fmt, "Standard signatures"),
                             setting("sig_sheets", n, most)],
                            say(f"Use signatures of {most} sheets (bound together).")))
    return out


@_check("out_dir", "out", ('out_dir',))
def _out_dir(ctx):
    d = (ctx.s.get("out_dir") or "").strip()
    if not d:
        return []
    ok = os.path.isdir(d) and os.access(d, os.W_OK)
    if ok:
        return []
    return [Item("out_dir", "out_dir", "out", "must", say("The save folder can't be written to (or isn't there)."),
                 say("Generate printing files would stop."), say("Print & Export → Save location"), ("out_dir",),
                 [setting("out_dir", d, "")], say("Save in BookForge's own folder (Documents → BookForge Books)."))]


@_check("cover", "out", ('cover_front_image', 'cover_back_image', 'spine_width'))
def _cover(ctx):
    if not ctx.s.get("fmt_cover"):
        return []
    out = []
    for key, attr, name in (("cover_front_image", "cover_front", say("front")),
                            ("cover_back_image", "cover_back", say("back"))):
        p = (ctx.s.get(key) or "").strip()
        if p and not os.path.isfile(p) and not getattr(ctx.book, attr, None):
            out.append(Item(f"cover_missing:{key}", "cover", "out", "should",
                            say("The front cover picture isn't there any more.") if key == "cover_front_image" else
                            say("The back cover picture isn't there any more."),          # (2.5.0: whole sentences)
                            say("The cover prints without it."), say("Print & Export → Book cover"), (key,),
                            advice=say("Choose the picture again.")))
    spine = ctx.num("spine_width")
    if spine > 0 and ctx.book is not None:
        try:
            from bf_export import estimated_spine
            est = estimated_spine(dict(ctx.s, spine_width=0.0), ctx.pages())
        except Exception:
            est = None
        if est and abs(spine - est) / est > RULES["spine_off"]:
            out.append(Item("spine_off", "cover", "out", "note",
                            say(f"The measured spine ({spine:.2f} in) is far from the estimate for this paper and "
                                f"page count ({est:.2f} in)."),
                            say("The cover is made for the measured spine: check it, or the paper chosen."),
                            say("Print & Export → Book cover"), ("spine_width", "paper"),
                            advice=say("Measure the bound book block again, or check Paper weight.")))
    return out


# ---------------------------------------------------------------- running the checks
def check(ctx, ignored=(), look_ahead=True):
    """Every item the checks find (in step order), with locked fixes marked; items you chose to leave as they are
    (ignored ids) are left out. look_ahead: each fix is tried first on a copy of the settings, and also makes the
    changes that keep it from causing another problem (2.5.0, follow_on)."""
    out = []
    for cid, step, fn in CHECKS:
        try:
            got = fn(ctx) or []
        except Exception as e:                      # (one check failing never stops the others)
            got = [Item(f"error:{cid}", cid, step, "note", say(f"A check couldn't run ({type(e).__name__})."),
                        say("The rest of the checks ran."), "", ())]
        for it in got:
            if it.id in ignored:
                continue
            it.locked = tuple(sorted({c.key for c in it.changes if c.kind == "setting" and c.key in ctx.locked}))
            out.append(it)
    if look_ahead:
        base = None
        for it in out:
            if it.fixable() and any(c.kind == "setting" for c in it.changes):
                if base is None:
                    base = _sim_run(_sim(ctx, {}))
                follow_on(ctx, it, base)
    order = {s: i for i, s in enumerate(STEPS)}
    lv = {lvl: i for i, lvl in enumerate(LEVELS)}
    out.sort(key=lambda it: (order.get(it.step, 99), lv.get(it.level, 9)))
    return out


# ---------------------------------------------------------------- (2.5.0) fixes that don't cause other problems
SIM_SKIP = {"spelling", "src_missing"}       # (checks that no setting changes: not run on the copies)


def _sim(ctx, values):
    """A copy of ctx with some settings changed; the last preview no longer shows the book (as after a change)."""
    s = dict(ctx.s)
    s.update(values)
    last = dict(ctx.last or {})
    last["fresh"] = False
    return Context(s, ctx.book, last, ctx.locked, ctx.binding, ctx.flow_prefs, ctx.spell_ok)


def _sim_run(ctx):
    """{id: Item} the checks that read settings find in ctx."""
    out = {}
    for cid, _step, fn in CHECKS:
        if cid in SIM_SKIP:
            continue
        try:
            got = fn(ctx) or []
        except Exception:
            got = []
        for it in got:
            out[it.id] = it
    return out


def follow_on(ctx, item, base=None, rounds=3):
    """A fix tried on a copy of the settings first. When it would make another check find something new (a bigger
    text size making the lines too long, a smaller page making them too short), that problem's fix is made with it,
    as long as the first problem stays fixed and nothing you set yourself is changed: item.changes then holds all of
    them and item.also their settings. When nothing can keep it from causing another problem, item.risk says what
    (and the fix stays as it was). Returns the item."""
    first = {c.key: c.after for c in item.changes if c.kind == "setting"}
    if not first:
        return item
    if base is None:
        base = _sim_run(_sim(ctx, {}))
    values = dict(first)
    for _round in range(rounds):
        after = _sim_run(_sim(ctx, values))
        new = [it for i, it in after.items() if i not in base and not i.startswith("error:") and it.level != "note"]
        if item.id not in after and not new:
            if values != first:
                before = {c.key: c.before for c in item.changes if c.kind == "setting"}
                rest = [c for c in item.changes if c.kind != "setting"]
                item.changes = [setting(k, before.get(k, ctx.s.get(k)), v) for k, v in values.items()] + rest
                item.also = tuple(k for k in values if k not in first or first[k] != values[k])
            return item
        if item.id in after:
            break                                   # (a follow-on fix undid the first one)
        grew = False
        for it in new:
            if it.level == "note":                 # (notes are only shown: never made by a fix)
                continue
            for c in it.changes:
                if c.kind == "setting" and c.key not in ctx.locked and values.get(c.key) != c.after:
                    values[c.key] = c.after
                    grew = True
        if not grew:
            break
    after = _sim_run(_sim(ctx, first))
    item.risk = tuple(it.what for i, it in after.items() if i not in base and i != item.id and
                      not i.startswith("error:") and it.level != "note")
    return item


def counts(items):
    """{step: number of items} (the sidebar's counts)."""
    out = {}
    for it in items:
        out[it.step] = out.get(it.step, 0) + 1
    return out


def conflicts(changes):
    """The settings a list of changes sets to two different values (two fixes pulling in different directions)."""
    seen, bad = {}, set()
    for c in changes:
        if c.kind != "setting":
            continue
        if c.key in seen and seen[c.key] != c.after:
            bad.add(c.key)
        seen[c.key] = c.after
    return bad


# ---------------------------------------------------------------- more checks (each declares the settings it reads)
CONTENTS_TITLE = re.compile(r"^\s*(table of )?contents\s*$", re.I)
COVER_TITLE = re.compile(r"^\s*(cover|front cover|title page)\s*$", re.I)
NUMBERED_TITLE = re.compile(r"^\s*(chapter\s+[\w]+|\d+\s*[.:)]|[IVXLC]+\s*[.:)])", re.I)
CHAPTER_NO = re.compile(r"^\s*chapter\s+(\d+)\b", re.I)


@_check("src_read_in", "src", ('skip_contents', 'skip_cover'))
def _src_read_in(ctx):
    """The source's own contents list, or its cover, read as a chapter."""
    if ctx.book is None or getattr(ctx.book, "fixed_pdf", ""):
        return []
    out = []
    chs = ctx.chapters()
    if not ctx.s.get("skip_contents") and any(CONTENTS_TITLE.match(bf_core.plain(c.title or "")) for c in chs):
        out.append(Item("src_contents", "src_read_in", "src", "should",
                        say("The source's own contents list is read as a chapter."),
                        say("It prints as a chapter, with no page numbers, besides BookForge's contents page."),
                        say("Import Book → Text cleanup & section breaks"), ("skip_contents",),
                        [setting("skip_contents", False, True), Change("reread", "source")],
                        say("Turn on Leave out the source's own contents and read the source again.")))
    if not ctx.s.get("skip_cover") and chs:
        first = chs[0]
        words = sum(len(bf_core.plain(b.text or "").split()) for b in first.blocks)
        if COVER_TITLE.match(bf_core.plain(first.title or "")) or (
                first.blocks and words < 15 and all(b.kind == "image" or not (b.text or "").strip()
                                                    for b in first.blocks) and any(b.kind == "image"
                                                                                  for b in first.blocks)):
            out.append(Item("src_cover", "src_read_in", "src", "should",
                            say("The source's cover is read as the first chapter."),
                            say("It prints as chapter 1 and is listed in the contents."),
                            say("Import Book → Text cleanup & section breaks"), ("skip_cover",),
                            [setting("skip_cover", False, True), Change("reread", "source")],
                            say("Turn on Leave out the source's cover page and read the source again.")))
    return out


@_check("src_pictures", "src", ('include_images',))
def _src_pictures(ctx):
    """An EPUB with pictures read without them."""
    p = (ctx.s.get("source_path") or "").strip()
    if ctx.s.get("include_images") or ctx.s.get("source_mode") != "file" or not p.lower().endswith(".epub") or \
            not os.path.isfile(p):
        return []
    try:
        import zipfile
        with zipfile.ZipFile(p) as z:
            pics = [n for n in z.namelist() if re.search(r"\.(jpe?g|png|gif|webp|svg)$", n, re.I) and
                    not re.search(r"cover", n, re.I)]
    except Exception:
        return []
    if not pics:
        return []
    return [Item("src_pictures", "src_pictures", "src", "note",
                 say(f"The source has {len(pics)} picture(s) besides its cover; they are left out."),
                 say("Include pictures from the source is off, so the book prints text only."),
                 say("Import Book → Source options"), ("include_images",),
                 [setting("include_images", False, True), Change("reread", "source")],
                 say("Turn on Include pictures from the source and read the source again."))]


@_check("custom_pattern", "chap", ('custom_regex', 'split_mode'))
def _custom_pattern(ctx):
    if ctx.s.get("split_mode") != "Custom pattern" and "pattern" not in str(ctx.s.get("split_mode", "")).lower():
        return []
    rx = (ctx.s.get("custom_regex") or "").strip()
    bad = not rx
    if rx:
        try:
            re.compile(rx)
        except re.error:
            bad = True
    if not bad:
        return []
    return [Item("custom_pattern", "custom_pattern", "chap", "must",
                 say("Chapters are found by your own pattern, and the pattern is empty or not a valid pattern."),
                 say("No chapters can be found that way."), say("Chapters & Contents → Chapter detection"),
                 ("custom_regex", "split_mode"),
                 advice=say("Type a pattern such as ^Part \\d+ in My own pattern, or choose another way."))]


@_check("chap_numbers", "chap", ())
def _chap_numbers(ctx):
    nums = []
    for c in ctx.chapters():
        m = CHAPTER_NO.match(bf_core.plain(c.title or c.label or ""))
        if m:
            nums.append(int(m.group(1)))
    if len(nums) < 3:
        return []
    gaps = [b for a, b in zip(nums, nums[1:]) if b != a + 1]
    if not gaps:
        return []
    return [Item("chap_numbers", "chap_numbers", "chap", "could",
                 say(f"Chapter numbers skip or go back {len(gaps)} time(s) (first at Chapter {gaps[0]})."),
                 say("A chapter may be missing, left out, or read as part of the one before it."),
                 say("Chapters & Contents → Detected chapters"), (),
                 advice=say("Look at Detected chapters around that chapter (and its Include tick)."))]


@_check("toc_numbers", "front", ('toc_numbers',))
def _toc_numbers(ctx):
    tn = ctx.s.get("toc_numbers") or "None"
    chs = ctx.chapters()
    if tn == "None" or not ctx.s.get("toc") or len(chs) < 2:
        return []
    numbered = sum(1 for c in chs if not c.label and NUMBERED_TITLE.match(bf_core.plain(c.title or "")))
    if numbered * 2 < len(chs):
        return []
    return [Item("toc_numbers", "toc_numbers", "front", "should",
                 say("The chapter titles already start with their number, and the contents add another."),
                 say("The contents read like “1. Chapter 1”."), say("Book Structure → Contents page"),
                 ("toc_numbers",), [setting("toc_numbers", tn, "None")],
                 say("Set Numbers in front of titles to None."))]


@_check("toc_fit", "front", ('toc_one_page', 'toc_spacing'))
def _toc_fit(ctx):
    """The contents page running a little onto a second page (worked out without a preview)."""
    if ctx.book is None or not ctx.s.get("toc") or ctx.s.get("toc_one_page") or getattr(ctx.book, "fixed_pdf", ""):
        return []
    try:
        if len(ctx.chapters()) * 9.2 > 2 * bf_core.page_size_inches(ctx.s)[1] * 72:
            return []                              # (3.1.0: far more than two pages at 8 pt - no need to lay it all out)
        import bf_pdf
        est = bf_pdf.contents_fit_estimate(ctx.book, dict(ctx.s, toc_one_page=True))
    except Exception:
        return []
    if not est or int(est.get("pages") or 1) != 2 or not est.get("fits") or int(est.get("step") or 0) > 2:
        return []
    return [Item("toc_spills", "toc_fit", "front", "should",
                 say("The contents page runs onto a second page by a few lines."),
                 say("A second contents page with a line or two on it looks like a mistake."),
                 say("Book Structure → Contents page"), ("toc_one_page",),
                 [setting("toc_one_page", False, True)],
                 say("Turn on Fit contents on one page (less space between entries; the type stays the same)."))]


@_check("title_page", "info", ('title_page',))
def _title_page(ctx):
    if ctx.book is None or ctx.s.get("title_page") or not ctx.title() or ctx.s.get("fmt_cover") or \
            getattr(ctx.book, "fixed_pdf", ""):
        return []
    return [Item("title_page", "title_page", "info", "could",
                 say("The book has a title and no title page (and no cover)."),
                 say("The book opens straight into the first page of text."),
                 say("Book Structure → Beginning of the book"), ("title_page",),
                 [setting("title_page", False, True)], say("Add the title page."))]


@_check("fonts_files", "lay", ('custom_font_path', 'font_family'))
def _fonts_files(ctx):
    p = (ctx.s.get("custom_font_path") or "").strip()
    if not p or os.path.isfile(p):
        return []
    return [Item("font_missing", "fonts_files", "lay", "must",
                 say(f"Your font file isn't there any more: {os.path.basename(p)}."),
                 say("The book prints in a built-in font instead."), say("Page Design → Fonts & typography"),
                 ("custom_font_path", "font_family"),
                 advice=say("Choose the font file again, or another font."))]


@_check("paragraphs", "lay", ('indent', 'para_space', 'title_size'))
def _paragraphs(ctx):
    if ctx.book is None or getattr(ctx.book, "fixed_pdf", ""):
        return []
    out = []
    if ctx.num("indent") <= 0 and ctx.num("para_space") <= 0:
        out.append(Item("paragraphs", "paragraphs", "lay", "should",
                        say("Paragraphs have no indent and no space between them."),
                        say("Readers can't tell where one paragraph ends and the next begins."),
                        say("Page Design → Margins & spacing"), ("indent",),
                        [setting("indent", ctx.num("indent"), 0.25)], say("Indent paragraphs 0.25 in.")))
    body, title = ctx.num("body_size"), ctx.num("title_size")
    if body > 0 and title and title < body:
        new = round(body * 1.6 * 2) / 2
        out.append(Item("title_small", "paragraphs", "lay", "should",
                        say(f"Chapter titles ({title:g} pt) are smaller than the text ({body:g} pt)."),
                        say("The titles don't stand out from the text."), say("Page Design → Chapter styling"),
                        ("title_size",), [setting("title_size", title, new)],
                        say(f"Set Chapter title size to {new:g} pt.")))
    return out


@_check("justified", "lay", ('align', 'hyph_lang'))
def _justified(ctx):
    if ctx.book is None or ctx.s.get("align") != "Justified" or (ctx.s.get("hyph_lang") or "Off") != "Off":
        return []
    cpl = chars_per_line(ctx)
    if cpl is None or cpl >= 55:
        return []
    want = hyph_for(ctx.language())
    if want:
        fix = [setting("hyph_lang", "Off", want[0])]
        how = say(f"Hyphenate by {want[0]} rules (the lines fill without big gaps).")
        key = "hyph_lang"
    else:
        fix = [setting("align", "Justified", "Left")]
        how = say("Set the text to Left (ragged right).")
        key = "align"
    return [Item("justified_gaps", "justified", "lay", "should",
                 say(f"Justified lines of about {round(cpl)} characters with hyphenation off."),
                 say("Short justified lines without hyphens get big gaps between words."),
                 say("Page Design → Hyphenation & line breaks"), (key,), fix, how)]


def binding(ctx):
    """How the book is bound: Finish my book's answer, else what the settings say (sewing marks: sewn; one
    booklet: saddle-stitched; the one-sheet zine; otherwise glued)."""
    if ctx.binding:
        return ctx.binding
    if str(ctx.s.get("imp_layout", "")).startswith("Single-sheet zine"):
        return "zine"
    if ctx.s.get("sewing_marks"):
        return "sewn"
    if str(ctx.s.get("sig_format", "")).startswith("Booklet"):
        return "saddle"
    return "glued"


@_check("binding_setup", "out", ('fmt_impose', 'sewing_marks', 'flyleafs'))
def _binding_setup(ctx):
    """What the binding needs from the printing sheets (the binding as Finish my book was told, or as set up)."""
    b = ctx.binding
    out = []
    if b is None:
        return out
    if b in ("sewn", "coptic", "saddle", "zine") and not ctx.s.get("fmt_impose"):
        out.append(Item("impose_off", "binding_setup", "out", "must",
                        say("The printing sheets are off, and this binding needs folded sheets."),
                        say("Only the book's pages would be made, one page per sheet, in reading order."),
                        say("Print & Export → Output formats"), ("fmt_impose",),
                        [setting("fmt_impose", False, True)], say("Make the printing sheets (Imposed PDF).")))
    if b in ("sewn", "coptic") and not ctx.s.get("sewing_marks"):
        out.append(Item("sewing_off", "binding_setup", "out", "should",
                        say("Sewing marks are off for a sewn binding."),
                        say("You would measure and mark every sewing station by hand."),
                        say("Print & Export → Advanced output settings"), ("sewing_marks",),
                        [setting("sewing_marks", False, True)], say("Print sewing marks.")))
    if b in ("sewn",) and int(ctx.num("flyleafs")) == 0:
        out.append(Item("flyleafs", "binding_setup", "out", "could",
                        say("A case-bound book with no flyleaves."),
                        say("The endpapers are glued to the first and last printed pages."),
                        say("Print & Export → Binding & imposition"), ("flyleafs",),
                        [setting("flyleafs", 0, 1)], say("Add one blank flyleaf at each end.")))
    return out


@_check("marks", "out", ('fold_side', 'fold_marks', 'sig_marks', 'sewing_count'))
def _marks(ctx):
    if not ctx.s.get("fmt_impose"):
        return []
    out = []
    import bf_impose
    if ctx.s.get("imp_layout") in bf_impose.FOLD_LAYOUTS and not str(ctx.s.get("fold_side", "")).startswith("Inside") \
            and ctx.s.get("fold_marks"):
        out.append(Item("fold_outside", "marks", "out", "could",
                        say("Fold lines are printed on the outside of the folds."),
                        say("They show on the finished book's pages."), say("Print & Export → Advanced output settings"),
                        ("fold_side",), [setting("fold_side", ctx.s.get("fold_side"), "Inside (recommended)")],
                        say("Print them on the inside.")))
    info, _sides = ctx.plan()
    if int((info or {}).get("signatures") or 0) >= 4 and not ctx.s.get("sig_marks"):
        out.append(Item("sig_marks", "marks", "out", "could",
                        say(f"{info['signatures']} signatures and no signature marks."),
                        say("Signatures are easy to stack in the wrong order without them."),
                        say("Print & Export → Advanced output settings"), ("sig_marks",),
                        [setting("sig_marks", False, True)], say("Print signature marks.")))
    if ctx.s.get("sewing_marks"):
        size = ctx.page_inches()
        if size:
            rec = sewing_stations(size[1])
            n = int(ctx.num("sewing_count", 3))
            if abs(n - rec) >= 3:
                out.append(Item("sewing_count", "marks", "out", "could",
                                say(f"{n} sewing stations on a {size[1]:g} in spine."),
                                say("Too few leave the signatures loose; too many weaken the fold."),
                                say("Print & Export → Advanced output settings"), ("sewing_count",),
                                [setting("sewing_count", n, rec)], say(f"Use {rec} sewing stations.")))
    return out


def sewing_stations(height_in):
    """Sewing stations for a spine height: about one every 1.75 in, 3 to 8 (a common hand-binding spacing)."""
    return max(3, min(8, round(height_in / 1.75)))


@_check("cover_setup", "out", ('fmt_cover', 'cover_front_image', 'blurb'))
def _cover_setup(ctx):
    out = []
    if not ctx.s.get("fmt_cover") and ((ctx.s.get("cover_front_image") or "").strip() or
                                       (ctx.s.get("blurb") or "").strip()):
        out.append(Item("cover_off", "cover_setup", "out", "could",
                        say("A cover picture or back-cover text is set, and the cover isn't made."),
                        say("They are only printed on the cover."), say("Print & Export → Output formats"),
                        ("fmt_cover",), [setting("fmt_cover", False, True)], say("Make the cover.")))
    if ctx.s.get("fmt_cover"):
        p = (ctx.s.get("cover_front_image") or "").strip()
        size = ctx.page_inches()
        if p and os.path.isfile(p) and size:
            try:
                from PIL import Image as _PILImage
                with _PILImage.open(p) as im:
                    iw, ih = im.size
                dpi = min(iw / size[0], ih / size[1])
                if dpi < RULES["dpi_min"]:
                    out.append(Item("cover_dpi", "cover_setup", "out", "should",
                                    say(f"The front cover picture has {iw} × {ih} pixels: about {round(dpi)} "
                                        f"pixels per inch on the cover."),
                                    say("It looks soft or blocky printed that big."), say("Print & Export → Book cover"),
                                    ("cover_front_image",),
                                    advice=say("Use a bigger picture (at least 300 pixels per inch of the cover).")))
            except Exception:
                pass
    return out


@_check("printer", "out", ('rotate_back', 'printer_type'))
def _printer(ctx):
    if not ctx.s.get("fmt_impose") or not str(ctx.s.get("printer_type", "")).startswith("Single") or \
            not ctx.s.get("rotate_back"):
        return []
    return [Item("rotate_single", "printer", "out", "note",
                 say("Rotate back sides is on for a one-sided printer."),
                 say("It turns the backs file; use it only if a test sheet's backs come out upside down."),
                 say("Print & Export → Printer & paper"), ("rotate_back",))]


# ---------------------------------------------------------------- Finish my book
KINDS = (("novel", N_("Novel")), ("fanfic", N_("Fan fiction (AO3)")), ("stories", N_("Short stories / anthology")),
         ("poetry", N_("Poetry")), ("nonfiction", N_("Non-fiction or illustrated")),
         ("chat", N_("Chat / text-message story")), ("zine", N_("Zine or booklet")),
         ("journal", N_("Journal with lined pages")))
BINDINGS = (("glued", N_("Glued (perfect bound)")), ("sewn", N_("Sewn signatures (case bound)")),
            ("saddle", N_("Saddle-stitched booklet")), ("zine", N_("One folded sheet (zine)")),
            ("coptic", N_("Exposed-spine sewn (Coptic, long-stitch)")))
PRINTERS = (("duplex", N_("Home printer, two-sided")), ("single", N_("Home printer, one side at a time")),
            ("shop", N_("A print shop")))

KIND_SETTINGS = {
    "novel": {"align": "Justified", "first_para_indent": True, "preserve_breaks": False, "chapter_start": "New page",
              "pn_hide_blank": True, "pn_hide_title": True},
    "fanfic": {"align": "Justified", "fic_info": "Add a work info page", "fic_summary": "Add a summary page",
               "an_mode": "Set apart (smaller, indented)", "chapter_start": "New page",
               "pn_hide_blank": True, "pn_hide_title": True},
    "stories": {"align": "Justified", "toc": True, "running_heads": True, "chapter_start": "New page",
                "pn_hide_blank": True, "pn_hide_title": True},
    "poetry": {"align": "Left", "preserve_breaks": True, "hyph_lang": "Off", "drop_cap": False,
               "verse_style": "Indented", "toc": True, "chapter_start": "New page", "pn_hide_blank": True,
               "pn_hide_title": True},
    "nonfiction": {"align": "Justified", "include_images": True, "toc": True, "toc_dots": True,
                   "toc_num_pos": "At the right edge", "running_heads": True, "pn_hide_blank": True,
                   "pn_hide_title": True},
    "chat": {"align": "Left", "keep_format": True, "include_images": True, "hyph_lang": "Off", "drop_cap": False,
             "pn_hide_blank": True, "pn_hide_title": True},
    "zine": {"toc": False, "include_images": True, "chapter_start": "Continuous", "running_heads": False,
             "pn_hide_title": True},
    "journal": {"notes_pages": 20, "pn_hide_blank": False, "pn_hide_title": True},
}
BINDING_SETTINGS = {
    "glued": {"fmt_impose": True, "imp_layout": "Folio - 2 pages per side",
              "sig_format": "Perfect bound (every sheet separate)", "sewing_marks": False, "flyleafs": 0,
              "fold_marks": True, "fold_side": "Inside (recommended)", "sig_marks": True},
    "sewn": {"fmt_impose": True, "imp_layout": "Folio - 2 pages per side", "sig_format": "Standard signatures",
             "sewing_marks": True, "sewing_where": "Center of every folio", "flyleafs": 1, "fold_marks": True,
             "fold_side": "Inside (recommended)", "sig_marks": True},
    "saddle": {"fmt_impose": True, "imp_layout": "Folio - 2 pages per side", "sig_format": "Booklet (one signature)",
               "sewing_marks": False, "flyleafs": 0, "fold_marks": True, "fold_side": "Inside (recommended)"},
    "zine": {"fmt_impose": True, "imp_layout": "Single-sheet zine: 8 pages, one side", "sewing_marks": False,
             "flyleafs": 0, "toc": False},
    "coptic": {"fmt_impose": True, "imp_layout": "Folio - 2 pages per side", "sig_format": "Standard signatures",
               "sewing_marks": True, "sewing_where": "Center of every folio", "flyleafs": 0, "fold_marks": True,
               "fold_side": "Inside (recommended)", "sig_marks": True},
}
PRINTER_SETTINGS = {
    "duplex": {"printer_type": "Duplex (two-sided printer)", "imp_scaling": "Keep proportional"},
    "single": {"printer_type": "Single-sided (fronts and backs files)", "rotate_back": False,
               "imp_scaling": "Keep proportional"},
    "shop": {"printer_type": "Duplex (two-sided printer)", "fmt_pdf": True, "fmt_cover": True,
             "imp_scaling": "Keep proportional"},
}


def profile(kind, bind, printer, paper=None, ctx=None):
    """Finish my book: the recommended settings for the answers, as {key: value} (in a fixed order), and why each.
    paper: a paper from the list (bf_core.PAPERS), or None to keep the paper chosen. The sheets per signature and
    sewing stations follow the paper and the page size."""
    out, why = {}, {}

    def put(d, reason):
        for k, v in d.items():
            out[k] = v
            why[k] = reason
    put(KIND_SETTINGS.get(kind, {}), "kind")
    put(BINDING_SETTINGS.get(bind, {}), "binding")
    put(PRINTER_SETTINGS.get(printer, {}), "printer")
    if paper and paper in bf_core.PAPERS:
        put({"paper": paper}, "paper")
    s = dict(ctx.s if ctx is not None else bf_core.DEFAULTS)
    s.update(out)
    if out.get("sig_format", s.get("sig_format")) == "Standard signatures":
        t = bf_core.paper_thickness_in(s)
        n = sig_max(t)
        if bind == "coptic":
            n = min(n, 4)                   # (exposed-spine sewing: thinner signatures show the stitching evenly)
        put({"sig_sheets": n}, "paper")
    if out.get("sewing_marks"):
        try:
            h = bf_core.page_size_inches(s)[1]
            put({"sewing_count": sewing_stations(h)}, "binding")
        except Exception:
            pass
    if kind == "journal":
        out.pop("chapter_start", None)
    order = [k for k in bf_core.DEFAULTS if k in out]
    return {k: out[k] for k in order}, why


def profile_changes(ctx, kind, bind, printer, paper=None):
    """The profile as Change records: only what differs from now; locked settings are left out (listed apart)."""
    vals, why = profile(kind, bind, printer, paper, ctx)
    changes, locked = [], []
    for k, v in vals.items():
        if ctx.s.get(k) == v:
            continue
        if k in ctx.locked:
            locked.append(k)
            continue
        changes.append(Change("setting", k, ctx.s.get(k), v, {"why": why[k]}))
    return changes, locked


def guess_answers(ctx):
    """Finish my book's standard answers, from what Forgemaster can see."""
    kind = "novel"
    b = ctx.book
    if b is not None:
        if getattr(b, "fic_meta", None):
            kind = "fanfic"
        elif ctx.s.get("preserve_breaks"):
            kind = "poetry"
        elif (ctx.pages() or 0) and (ctx.pages() or 0) <= 32 and str(ctx.s.get("imp_layout", "")).startswith(
                "Single-sheet"):
            kind = "zine"
    bind = binding(ctx)
    printer = "single" if str(ctx.s.get("printer_type", "")).startswith("Single") else "duplex"
    return kind, bind, printer, ctx.s.get("paper")


# ---------------------------------------------------------------- Make it fit
GOALS = (("pages_max", N_("{n} pages or fewer")), ("no_blanks", N_("No blank pages on the last sheet")),
         ("sigs_max", N_("At most {n} signatures")), ("spine_min", N_("Spine at least {n} in")))
TARGETS = {                                         # the settings each goal may move, their limits, in order
    "smaller": (("chapter_start", ("Right-hand page", "New page")), ("body_size", -0.25, -0.5),
                ("line_spacing", -0.03, -0.06), ("margin_outer", -0.1), ("margin_top", -0.05),
                ("margin_bottom", -0.05)),
    "bigger": (("body_size", 0.25, 0.5), ("line_spacing", 0.03, 0.06), ("notes_pages", 20)),
    "limits": {"body_size": (RULES["body_lo"], RULES["body_hi"]), "line_spacing": (1.15, 1.8),
               "margin_outer": (RULES["margin_min"], 3.0), "margin_top": (RULES["margin_min"], 3.0),
               "margin_bottom": (RULES["margin_min"], 3.0)},
    "tries": 8,
}


def measure(s, pages):
    """What a build of `pages` pages gives on paper: {"pages", "blanks", "signatures", "sheets", "spine"}."""
    out = {"pages": pages, "blanks": 0, "signatures": 0, "sheets": 0, "spine": 0.0}
    try:
        import bf_impose
        from bf_export import estimated_spine, spine_extra_pages
        size = bf_core.page_size_inches(s)
        if s.get("fmt_impose"):
            ss = dict(s)
            if int(ss.get("sig_sheets") or 0) <= 0 and str(ss.get("sig_format", "")).startswith("Standard"):
                ss["sig_format"] = "Booklet (one signature)"
            info, _sides = bf_impose.plan_imposition([(size[0] * 72, size[1] * 72)] * max(1, pages), ss,
                                                     log=lambda m: None)
            out.update(blanks=int(info.get("blanks") or 0), signatures=int(info.get("signatures") or 0),
                       sheets=int(info.get("sheets") or 0))
            out["spine"] = estimated_spine(dict(s, _spine_extra=spine_extra_pages(info)), pages)
        else:
            out["spine"] = estimated_spine(s, pages)
    except Exception:
        pass
    return out


def goal_met(goal, n, m):
    if goal == "pages_max":
        return m["pages"] <= n
    if goal == "no_blanks":
        return m["blanks"] == 0
    if goal == "sigs_max":
        return 0 < m["signatures"] <= n
    if goal == "spine_min":
        return m["spine"] >= n - 1e-9
    return False


def goal_gap(goal, n, m):
    """How far a measured build is from the goal (0 = reached; smaller is closer)."""
    if goal_met(goal, n, m):
        return 0.0
    if goal == "pages_max":
        return float(m["pages"] - n)
    if goal == "no_blanks":
        return float(m["blanks"])
    if goal == "sigs_max":
        return float(m["signatures"] - n)
    if goal == "spine_min":
        return float(n - m["spine"]) * 100
    return 1e9


def _move(ctx, key, d):
    """The setting moved by d, within its limits (TARGETS["limits"]), and never the other way: a value already past
    a limit stays as it is."""
    cur = ctx.num(key)
    lo, hi = TARGETS["limits"].get(key, (None, None))
    v = cur + d
    if lo is not None:
        v = max(lo, v)
    if hi is not None:
        v = min(hi, v)
    v = min(v, cur) if d < 0 else max(v, cur)
    return round(v, 3)


def fit_tries(ctx, goal, n, m=None):
    """Make it fit: the settings to try, in order (least change first), at most TARGETS["tries"]; each a dict
    {key: value} of unlocked settings only. m: the book as it is now (measure()), when known."""
    s = ctx.s
    free = lambda k: k not in ctx.locked
    tries = []

    def add(d):
        d = {k: v for k, v in d.items() if free(k) and s.get(k) != v}
        if d and d not in tries:
            tries.append(d)
    if goal == "sigs_max" and str(s.get("sig_format", "")).startswith("Standard") and free("sig_sheets"):
        most = sig_max(ctx.thickness())
        cur = int(ctx.num("sig_sheets", 8))
        for k in range(cur + 1, most + 1):
            add({"sig_sheets": k})
    if goal == "no_blanks" and m and m.get("blanks"):
        b = int(m["blanks"])
        notes = int(ctx.num("notes_pages"))
        if notes + b <= 20:
            add({"notes_pages": notes + b})
        add({"blank_pages_end": int(ctx.num("blank_pages_end")) + b})
    if goal == "spine_min":
        for db, dl in ((0.25, 0), (0, 0.03), (0.25, 0.03), (0.5, 0.06)):
            add({"body_size": _move(ctx, "body_size", db), "line_spacing": _move(ctx, "line_spacing", dl)})
        notes = int(ctx.num("notes_pages"))
        if notes < 20:
            add({"notes_pages": 20})
    else:
        if s.get("chapter_start") == "Right-hand page":
            add({"chapter_start": "New page"})
        steps = ((-0.25, 0), (0, -0.03), (-0.25, -0.03), (-0.5, -0.03), (-0.5, -0.06))
        for db, dl in steps:
            add({"body_size": _move(ctx, "body_size", db), "line_spacing": _move(ctx, "line_spacing", dl)})
        add({"body_size": _move(ctx, "body_size", -0.5), "line_spacing": _move(ctx, "line_spacing", -0.06),
             "margin_outer": _move(ctx, "margin_outer", -0.1), "margin_top": _move(ctx, "margin_top", -0.05),
             "margin_bottom": _move(ctx, "margin_bottom", -0.05)})
    return tries[:TARGETS["tries"]]


# ---------------------------------------------------------------- the report and the print checklist
def report(found, made, left, rounds=1):
    """The run's report, kept with the book (book.forge["last_report"]) and shown in the window."""
    return {"found": [_item_row(it) for it in found], "made": [dict(c) for c in made],
            "left": [dict(_item_row(it), why=why) for it, why in left], "rounds": rounds}


def _item_row(it):
    return {"id": it.id, "step": it.step, "level": it.level, "what": it.what, "fix": it.fix, "advice": it.advice,
            "locked": list(it.locked)}


def left_reason(it, ignored=()):
    """Why an item is left after a run (one of the four the report names)."""
    if it.id in ignored:
        return "ignored"
    if it.locked:
        return "locked"
    if not it.changes:
        return "advice"
    return "nofix"


LEFT_WHY = {"locked": N_("Locked: you set this."), "advice": N_("Only you can decide this."),
            "ignored": N_("You chose to leave it as it is."),
            "nofix": N_("No fix worked (two fixes pulled in different directions, or it came back).")}


def notes_lines(rep, names=None):
    """The printing notes' "Forgemaster" lines after a run: how many changes and things left, then each."""
    if not rep:
        return []
    made, left = rep.get("made") or [], rep.get("left") or []
    out = [say(f"Forgemaster: {len(made)} change(s), {len(left)} thing(s) left.")]
    for c in made:
        if c.get("kind") == "page":
            out.append(say(f"Forgemaster changed: page {c.get('key')} (a flow fix)."))
        elif c.get("kind") == "unpage":
            out.append(say(f"Forgemaster removed {len((c.get('data') or {}).get('ids') or [])} flow fix(es) whose "
                           f"page moved."))
        elif c.get("kind") == "reread":
            out.append(say("Forgemaster read the source again."))
        else:
            name = (names or {}).get(c.get("key"), c.get("key"))
            out.append(say(f"Forgemaster changed: {name}: {shown(c.get('before'))} \u2192 {shown(c.get('after'))}."))
    for r in left:
        out.append(say(f"Forgemaster left: {r.get('what')}"))
    return out


def checklist(s, pages, book=None):
    """The print checklist: whole sentences, from the book's own layout (the same instructions as the printing
    notes)."""
    out = []
    out.append(say("Print at Actual size / 100 % (never Fit or Shrink to page)."))
    if not s.get("fmt_impose"):
        out.append(say(f"Print the book PDF ({pages} pages) double-sided, or the odd and then the even pages."))
        out.append(say("Print one test page first and check the margins."))
        return out
    try:
        import bf_impose
        ss = dict(s)
        if int(ss.get("sig_sheets") or 0) <= 0 and str(ss.get("sig_format", "")).startswith("Standard"):
            ss["sig_format"] = "Booklet (one signature)"
        size = bf_core.page_size_inches(ss)
        info, _sides = bf_impose.plan_imposition([(size[0] * 72, size[1] * 72)] * max(1, pages), ss,
                                                 log=lambda m: None)
        sw, sh = info.get("sheet") or bf_impose.sheet_points(ss)
    except Exception:
        return out
    duplex = not str(s.get("printer_type", "")).startswith("Single")
    if not duplex:
        out.append(say("One-sided printer: print the fronts file, put the stack back turned over, then print the "
                       "backs file."))
    elif sw > sh:                           # (the sheet as printed, "Rotate paper 90" included - as the notes say)
        out.append(say("Two-sided: flip on the short edge (or tick Rotate back sides if your printer only offers "
                       "the other flip)."))
    else:
        out.append(say("Two-sided: flip on the long edge (or tick Rotate back sides if your printer only offers "
                       "the other flip)."))
    out.append(say("Print one test sheet first, fold it, and check that the page numbers run in order."))
    paper = s.get("paper") or ""
    out.append(say(f"Paper: {info.get('sheets', 0)} sheet(s) of {s.get('sheet_size', 'Letter')} paper "
                   f"({paper}), and a few spare."))
    if info.get("signatures"):
        out.append(say(f"Folding: {info.get('instructions', '')}"))
        out.append(say(f"{info['signatures']} signature(s): keep them in order (the signature marks on their spines "
                       f"make a diagonal line).") if s.get("sig_marks") else
                   say(f"{info['signatures']} signature(s): keep them in order."))
    elif info.get("instructions"):
        out.append(say(f"Folding: {info.get('instructions')}"))
    if s.get("sewing_marks"):
        out.append(say(f"Sewing: {int(float(s.get('sewing_count') or 3))} stations, at the sewing marks."))
    if s.get("guillotine_marks") or s.get("cut_marks"):
        out.append(say("Trim at the printed cut marks."))
    if s.get("fmt_cover"):
        out.append(say("Cover: print it on cardstock large enough, measure the bound book block, and check the "
                       "spine width before trimming."))
    return out


# ---------------------------------------------------------------- (Robert, 2026-12-15) the spelling check
@_check("spelling", "edit", ())
def _spelling(ctx):
    """Words in small letters that aren't in BookForge's word list (bf_spell): listed, never changed."""
    if ctx.book is None or ctx.fixed():
        return []
    import bf_spell
    lang = ctx.language()
    if not lang or not bf_spell.available(lang):
        return []
    found = bf_spell.unknown_words(ctx.book, lang, ctx.spell_ok)
    if not found:
        return []
    sample = ", ".join(f"\u201c{w}\u201d" for w in list(found)[:3])
    return [Item("spelling", "spelling", "edit", "note",
                 say(f"{len(found)} word(s) in small letters aren't in BookForge's word list ({sample})."),
                 say("Some may be typos; others are rare, old or made-up words. Forgemaster never changes them."),
                 say("Book Editor"), (),
                 advice=say("Spelling... lists each word with where it is: correct the typos in the Book Editor, and "
                            "mark the words that are right."))]


# ---------------------------------------------------------------- settings that can't be used, and the rest
SETTING_CHECKS = (        # (the settings, where, the check BookForge itself makes before it writes anything)
    (("blank_pages_start", "blank_pages_end"), "Book Structure → Beginning of the book",
     lambda s: (bf_core.blank_pages(s, "start"), bf_core.blank_pages(s, "end"))),
    (("page_size", "custom_w", "custom_h"), "Page Design → Book size & pages", lambda s: bf_core.page_size_inches(s)),
    (("paper", "paper_thickness", "paper_thickness_unit"), "Print & Export → Book cover",
     lambda s: bf_core.paper_thickness_in(s) if s.get("fmt_cover") and not float(s.get("spine_width") or 0) > 0
     else None),
    (("sheet_size", "sheet_w", "sheet_h", "sheet_unit"), "Print & Export → Printer & paper",
     lambda s: __import__("bf_impose").sheet_points(s) if s.get("fmt_impose") else None),
    (("imp_fore", "imp_binding", "imp_top", "imp_bottom", "imp_offset_x", "imp_offset_y"),
     "Print & Export → Advanced output settings",
     lambda s: __import__("bf_impose").placement_settings(s) if s.get("fmt_impose") else None),
    (("sig_custom", "sig_format"), "Print & Export → Binding & imposition",
     lambda s: __import__("bf_impose").custom_sizes(s) if s.get("fmt_impose") and
     str(s.get("sig_format", "")).startswith("Custom") and s.get("imp_layout") not in __import__("bf_impose").WACKY
     else None),
    (("guillotine_marks", "guillotine_clear"), "Print & Export → Advanced output settings",
     lambda s: __import__("bf_impose").guillotine_clearance(s) if s.get("fmt_impose") and s.get("guillotine_marks")
     else None),
)


@_check("settings_valid", "out", tuple(k for keys, _w, _f in SETTING_CHECKS for k in keys) + ("imp_range",))
def _settings_valid(ctx):
    """A setting BookForge can't use: the same checks Generate printing files makes before writing anything
    (bf_build.check_settings), one at a time so the item can say which settings. Only you can type the value."""
    out = []
    for keys, where, fn in SETTING_CHECKS:
        try:
            fn(ctx.s)
        except ValueError as e:
            out.append(Item(f"invalid:{keys[0]}", "settings_valid", _step_of(where), "must", say(str(e)),
                            say("Generate printing files stops on it."), say(where), keys,
                            advice=say("Type a value BookForge can use (the message says what it needs).")))
        except Exception:
            pass
    if ctx.s.get("fmt_impose") and ctx.book is not None and not out:
        try:
            import bf_impose
            size = ctx.page_inches()
            n = max(1, ctx.pages() or 1)
            bf_impose.plan_imposition([(size[0] * 72, size[1] * 72)] * n, dict(ctx.s), log=lambda m: None)
        except ValueError as e:
            out.append(Item("invalid:imposition", "settings_valid", "out", "must", say(str(e)),
                            say("The printing sheets can't be made this way."),
                            say("Print & Export → Binding & imposition"), ("imp_layout", "imp_range"),
                            advice=say("Change the layout or the pages to print.")))
        except Exception:
            pass
    return out


def _step_of(where):
    for word, step in (("Import", "src"), ("Details", "info"), ("Structure", "front"), ("Chapters", "chap"),
                       ("Page Design", "lay"), ("Editor", "edit"), ("Print", "out")):
        if where.startswith(word):
            return step
    return "out"


@_check("lang_words", "src", ("lang_words",))
def _lang_words(ctx):
    lang = ctx.language()
    if ctx.book is None or ctx.s.get("lang_words") or lang in ("en", "") or lang not in bf_core.CHAPTER_WORD_PRESETS \
            or len(ctx.chapters()) > 1:
        return []
    return [Item("lang_words", "lang_words", "src", "should",
                 say("One chapter was found in a book that isn't in English, and the chapter words of its language "
                     "aren't used."),
                 say("Chapter lines such as “Capítulo 1” aren't found without them."),
                 say("Chapters & Contents → Chapter words and the book's language"), ("lang_words",),
                 [setting("lang_words", False, True), Change("reread", "source")],
                 say("Use the chapter words of the book's language and read the source again."))]


@_check("hard_wrapped", "src", ("line_paragraphs",))
def _hard_wrapped(ctx):
    """A plain-text source with a line break at the end of every line, read with each line as a paragraph."""
    path = (ctx.s.get("source_path") or "").strip()
    lp = str(ctx.s.get("line_paragraphs") or "Auto")
    if ctx.book is None or not path.lower().endswith(".txt") or lp.startswith("Blank") or not os.path.isfile(path):
        return []
    paras = [bf_core.plain(b.text or "").strip() for ch in ctx.chapters() for b in ch.blocks if b.text]
    paras = [t for t in paras if len(t) > 20]
    if len(paras) < 40:
        return []
    open_ = sum(1 for t in paras if not re.search(r"[.!?:;\"'”’)\]]$", t))
    lens = sorted(len(t) for t in paras)
    mid = lens[len(lens) // 2]
    if open_ < len(paras) * 0.5 or not 50 <= mid <= 90:
        return []
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError:
        return []
    nonblank = sum(1 for ln in lines if ln.strip())
    if sum(1 for ln in lines if not ln.strip()) < nonblank * 0.03:
        return [Item("hard_wrapped", "hard_wrapped", "src", "must",
                     say("The text file breaks its lines every 60-80 characters, and each line is read as a "
                         "paragraph."),
                     say("Every line of the source would print as a paragraph of its own."),
                     say("Chapters & Contents → Chapter detection"), ("line_paragraphs",),
                     advice=say("The file has no blank lines between its paragraphs: add them (or save it from "
                                "the program it came from without line breaks), then import it again."))]
    return [Item("hard_wrapped", "hard_wrapped", "src", "must",
                 say("The text file breaks its lines every 60-80 characters, and each line is read as a "
                     "paragraph."),
                 say("Every line of the source would print as a paragraph of its own."),
                 say("Chapters & Contents → Chapter detection"), ("line_paragraphs",),
                 [setting("line_paragraphs", lp, "Blank line between paragraphs"), Change("reread", "source")],
                 say("Start a paragraph at each blank line and read the source again."))]


@_check("ocr_ready", "src", ("pdf_ocr", "ocr_path", "pdf_mode", "ocr_lang"))
def _ocr_ready(ctx):
    if not ctx.s.get("pdf_ocr") or not (ctx.s.get("source_path") or "").lower().endswith(".pdf"):
        return []
    try:
        import bf_ocr
        if bf_ocr.find_tesseract(ctx.s):
            return []
    except Exception:
        return []
    return [Item("ocr_missing", "ocr_ready", "src", "must",
                 say("Reading scanned pages (OCR) is on, and Tesseract isn't found on this computer."),
                 say("The scanned pages can't be read."), say("Import Book → Source options"), ("pdf_ocr", "ocr_path"),
                 advice=say("Install Tesseract, or choose where it is (Tesseract location)."))]


@_check("subtitle", "info", ("subtitle",))
def _subtitle(ctx):
    t = (ctx.s.get("subtitle") or "").strip()
    if len(t) <= 120:
        return []
    return [Item("subtitle_long", "subtitle", "info", "could", say(f"The subtitle is long ({len(t)} characters)."),
                 say("It runs over several lines on the title page and the cover."),
                 say("Book Details → Book information"), ("subtitle",),
                 advice=say("Shorten it, or move the longer text to the back-cover text."))]


@_check("fonts_more", "lay", ("custom_fonts", "fonts_dir", "fallback_fonts"))
def _fonts_more(ctx):
    out = []
    gone = []
    for fam in ctx.s.get("custom_fonts") or []:
        if not isinstance(fam, dict):
            continue
        for k in ("R", "B", "I", "BI"):
            p = (fam.get(k) or "").strip()
            if p and not os.path.isfile(p):
                gone.append(fam.get("name") or "?")
                break
    if gone:
        out.append(Item("fonts_gone", "fonts_more", "lay", "must",
                        say(f"The files of {len(gone)} of your fonts aren't there any more ({gone[0]})."),
                        say("Text in those fonts prints in a built-in font instead."),
                        say("Page Design → Fonts & typography"), ("custom_fonts",),
                        advice=say("Add the font files again (Fonts... in Page Design).")))
    d = (ctx.s.get("fonts_dir") or "").strip()
    if d and not os.path.isdir(d):
        out.append(Item("fonts_dir", "fonts_more", "lay", "should",
                        say("Your fonts folder isn't there any more."),
                        say("Fonts from it can't be used."), say("Page Design → Fonts & typography"), ("fonts_dir",),
                        advice=say("Choose the folder again.")))
    return out


@_check("headings", "lay", ("sub_size", "title_size", "drop_cap_lines", "drop_cap", "chapter_sink", "avoid_runts"))
def _headings(ctx):
    out = []
    if ctx.fixed():
        return out
    title, sub = ctx.num("title_size"), ctx.num("sub_size")
    if title and sub > title:
        new = round(title * 0.65 * 2) / 2
        out.append(Item("sub_big", "headings", "lay", "should",
                        say(f"Headings inside chapters ({sub:g} pt) are bigger than chapter titles ({title:g} pt)."),
                        say("A heading inside a chapter looks like a new chapter."),
                        say("Page Design → Chapter styling"), ("sub_size",), [setting("sub_size", sub, new)],
                        say(f"Set Sub-heading size to {new:g} pt.")))
    if ctx.s.get("drop_cap") and int(ctx.num("drop_cap_lines", 2)) > 4:
        n = int(ctx.num("drop_cap_lines", 2))
        out.append(Item("drop_cap_tall", "headings", "lay", "could", say(f"Drop capitals are {n} lines tall."),
                        say("A drop capital that tall crowds the first paragraph."),
                        say("Page Design → Chapter styling"), ("drop_cap_lines",),
                        [setting("drop_cap_lines", n, 3)], say("Make them 3 lines tall.")))
    size = ctx.page_inches()
    sink = ctx.num("chapter_sink")
    if size and sink > 0:
        room = size[1] - ctx.num("margin_top") - ctx.num("margin_bottom")
        if sink > room / 2:
            new = max(0.25, round(room / 3 * 4) / 4)
            out.append(Item("sink_deep", "headings", "lay", "should",
                            say(f"Chapters start {sink:g} in down the page, more than half its text area."),
                            say("Chapter pages hold only a few lines, and short chapters take more pages."),
                            say("Page Design → Title alignment & position"), ("chapter_sink",),
                            [setting("chapter_sink", sink, new)], say(f"Start them {new:g} in down.")))
    if not ctx.s.get("avoid_runts") and ctx.book is not None:
        out.append(Item("runts", "headings", "lay", "could",
                        say("Short last lines of paragraphs (one short word alone) aren't avoided."),
                        say("A paragraph ending with one short word on its own line looks unfinished."),
                        say("Page Design → Hyphenation & line breaks"), ("avoid_runts",),
                        [setting("avoid_runts", False, True)], say("Turn on Avoid a single short word alone on a paragraph's last line.")))
    return out


@_check("number_pictures", "lay", ("pn_numerals", "pn_digits_dir", "pn_glyphs_dir", "pn_glyph_pattern",
                                   "pn_wrap_clear", "pn_custom_wrap"))
def _number_pictures(ctx):
    out = []
    num = str(ctx.s.get("pn_numerals") or "")
    if num.startswith("Custom digit"):
        d = (ctx.s.get("pn_digits_dir") or "").strip()
        if not d or not os.path.isdir(d):
            out.append(Item("digits_dir", "number_pictures", "lay", "must",
                            say("Page numbers are pictures of digits, and their folder isn't there."),
                            say("The numbers print as plain digits instead."),
                            say("Page Design → Page numbers & headers"), ("pn_digits_dir",),
                            advice=say("Choose the folder with the pictures 0 to 9.")))
    elif num.startswith("Custom whole"):
        d = (ctx.s.get("pn_glyphs_dir") or "").strip()
        pat = ctx.s.get("pn_glyph_pattern") or ""
        if not d or not os.path.isdir(d) or "{number" not in pat:
            out.append(Item("glyphs_dir", "number_pictures", "lay", "must",
                            say("Page numbers are pictures of whole numbers, and their folder or file-name pattern "
                                "can't be used."),
                            say("The numbers print as plain digits instead."),
                            say("Page Design → Page numbers & headers"), ("pn_glyphs_dir", "pn_glyph_pattern"),
                            advice=say("Choose the folder, and a file-name pattern with {number} where the number goes.")))
    if ctx.s.get("pn_position") == "Custom position" and ctx.s.get("pn_custom_wrap") and ctx.num("pn_wrap_clear") < 3:
        v = ctx.num("pn_wrap_clear")
        out.append(Item("wrap_clear", "number_pictures", "lay", "could",
                        say(f"Text flows {v:g} pt from the page number."),
                        say("The words nearly touch the number."), say("Page Design → Page numbers & headers"),
                        ("pn_wrap_clear",), [setting("pn_wrap_clear", v, 6.0)], say("Keep the text 6 pt away.")))
    return out


@_check("front_pages", "front", ("bookplate", "bookplate_text", "toc_title", "toc_leader", "toc_leader_char",
                                 "toc_num_pos", "toc_dots", "fic_info", "fic_summary", "an_mode"))
def _front_pages(ctx):
    out = []
    plate = ctx.s.get("bookplate") or "None"
    if plate == "On title page" and not ctx.s.get("title_page"):
        out.append(Item("plate_no_title", "front_pages", "front", "should",
                        say("The bookplate is set to print on the title page, and there is no title page."),
                        say("The bookplate isn't printed."), say("Book Structure → Beginning of the book"),
                        ("bookplate",), [setting("bookplate", plate, "Separate page")],
                        say("Print the bookplate on a page of its own.")))
    if plate != "None" and not (ctx.s.get("bookplate_text") or "").strip():
        out.append(Item("plate_empty", "front_pages", "front", "could", say("The bookplate has no text."),
                        say("Nothing is printed for it."), say("Book Structure → Beginning of the book"),
                        ("bookplate_text",), advice=say("Type its text (such as “This book belongs to”).")))
    if ctx.s.get("toc"):
        if not (ctx.s.get("toc_title") or "").strip():
            out.append(Item("toc_title", "front_pages", "front", "should", say("The contents page has no heading."),
                            say("It starts with the list alone."), say("Book Structure → Contents page"),
                            ("toc_title",), [setting("toc_title", "", bf_core.DEFAULTS.get("toc_title", "CONTENTS"))],
                            say("Use the heading “CONTENTS”.")))
        if ctx.s.get("toc_leader") == "My own character" and not (ctx.s.get("toc_leader_char") or "").strip():
            out.append(Item("toc_leader", "front_pages", "front", "should",
                            say("Leaders are your own character, and no character is typed."),
                            say("The contents print without leaders."), say("Book Structure → Contents page"),
                            ("toc_leader_char",), [setting("toc_leader", "My own character", "Dots")],
                            say("Use dots.")))
    fic = ctx.book is not None and len(getattr(ctx.book, "fic_meta", None) or []) >= 3
    if fic and ctx.s.get("fic_info") == "Leave out" and ctx.s.get("fic_summary") == "Leave out":
        out.append(Item("fic_pages", "front_pages", "front", "note",
                        say("The book is a fan fiction download with work info and a summary; neither is printed."),
                        say("They say who wrote it, the fandom and the tags."), say("Book Structure → Special source options"),
                        ("fic_info", "fic_summary"),
                        [setting("fic_info", "Leave out", "Add a work info page"),
                         setting("fic_summary", "Leave out", "Add a summary page")],
                        say("Add the work info page and the summary page.")))
    return out


@_check("cover_more", "out", ("cover_image_fit", "sewing_margin", "sewing_where"))
def _cover_more(ctx):
    out = []
    p = (ctx.s.get("cover_front_image") or "").strip()
    size = ctx.page_inches()
    if ctx.s.get("fmt_cover") and p and os.path.isfile(p) and size and \
            str(ctx.s.get("cover_image_fit", "")).startswith("Fill"):
        try:
            from PIL import Image as _PILImage
            with _PILImage.open(p) as im:
                iw, ih = im.size
            a, b = iw / ih, size[0] / size[1]
            lost = 1 - min(a, b) / max(a, b)
            if lost > 0.2:
                out.append(Item("cover_crop", "cover_more", "out", "could",
                                say(f"The front cover picture is a different shape from the cover: filling it trims "
                                    f"about {round(lost * 100)} % of the picture."),
                                say("Parts of the picture (or its title) may be cut off."),
                                say("Print & Export → Book cover"), ("cover_image_fit",),
                                [setting("cover_image_fit", ctx.s.get("cover_image_fit"),
                                         "Fit inside the panel (whole picture shows)")],
                                say("Fit the whole picture inside the panel.")))
        except Exception:
            pass
    if ctx.s.get("fmt_impose") and ctx.s.get("sewing_marks") and size:
        m = ctx.num("sewing_margin") / 72
        if m > size[1] / 3:
            out.append(Item("sewing_margin", "cover_more", "out", "should",
                            say(f"The outer sewing stations are {m:.2f} in from the head and tail."),
                            say("They leave too little of the spine for the other stations."),
                            say("Print & Export → Advanced output settings"), ("sewing_margin",),
                            advice=say("Set them about 0.5 to 1 in from the edge.")))
    return out


# ---------------------------------------------------------------- every setting and what Forgemaster does with it
APP_SETTINGS = ("dark_mode", "check_updates", "open_when_done")      # how BookForge itself works, not the book
TASTE = {   # left as you set them: a matter of taste, your own words or lists, or how your printer handles paper
    "look": ("heading_font", "dropcap_font", "heading_bold", "drop_cap_quote", "scene_markers", "scene_symbols",
             "chapter_label", "title_case", "ornament", "tp_align", "tp_pos", "tp_title_size", "ch_align",
             "part_align", "part_pos", "part_size", "scene_break", "pn_style", "pn_hide_openers", "pn_img_height",
             "pn_img_gap", "pn_custom_x", "pn_custom_y", "pn_custom_mirror", "pn_custom_over_text", "pn_wrap_min",
             "toc_num_size", "toc_entry_size", "toc_case", "toc_font", "toc_num_font", "toc_entry_gap", "toc_indent",
             "toc_title_font", "toc_title_size", "toc_title_gap", "note_place", "the_end", "cover_text_over_art",
             "cover_art_in_book", "cover_align", "cover_pos", "emoji_mode", "fn_place"),
    "yours": ("chapter_words", "part_words", "keep_front_text", "credit", "hyph_words"),
    "printer": ("imp_source_rot", "rotate_paper", "imp_position", "cut_marks", "edge_marks", "sewing_tape",
                "imp_files", "wacky_spacing", "wacky_fore", "fore_edge_ticks", "fore_edge_lines"),
}
TASTE_WHY = {"look": N_("A matter of taste: Forgemaster leaves it as you set it."),
             "yours": N_("Your own words, lists or sizes: Forgemaster leaves them as you set them."),
             "printer": N_("How you print and finish the sheets: Forgemaster leaves it as you set it.")}


def coverage():
    """{key: (what Forgemaster does with it)} for every setting: the checks that look at it, Finish my book,
    Make it fit, or why it is left as you set it. tests/test_forgemaster_coverage.py checks that every setting is in
    it exactly as the code does it."""
    import bf_impose                                                 # (the imposition settings are settings too)
    _ = bf_impose
    out = {}
    for cid, keys in CHECK_KEYS.items():
        for k in keys:
            out.setdefault(k, set()).add("check")
    for table in (KIND_SETTINGS, BINDING_SETTINGS, PRINTER_SETTINGS):
        for d in table.values():
            for k in d:
                out.setdefault(k, set()).add("finish")
    for k in ("paper", "sig_sheets", "sewing_count"):
        out.setdefault(k, set()).add("finish")
    for t in TARGETS["smaller"] + TARGETS["bigger"]:
        out.setdefault(t[0], set()).add("fit")
    for k in ("notes_pages", "blank_pages_end", "sig_sheets"):
        out.setdefault(k, set()).add("fit")
    for why, keys in TASTE.items():
        for k in keys:
            out.setdefault(k, set()).add(why)
    for k in APP_SETTINGS:
        out.setdefault(k, set()).add("app")
    return out


# ---------------------------------------------------------------- the settings' names (as BookForge's steps say them)
LABELS = {             # (the names the steps give them: their translations are the boxes' own)
    "source_mode": N_("Source (file / pasted text)"),
    "source_path": N_("Source file"),
    "split_mode": N_("Find chapters"),
    "custom_regex": N_("My own pattern"),
    "strip_gutenberg": N_("Remove Project Gutenberg text"),
    "skip_contents": N_("Leave out the source's own contents"),
    "chapter_words": N_("My chapter words"),
    "part_words": N_("My part words"),
    "book_language": N_("Book language"),
    "lang_words": N_("Use the language's chapter words"),
    "skip_cover": N_("Leave out the source's cover page"),
    "include_images": N_("Include pictures from the source"),
    "keep_front_text": N_("Keep the source's front text"),
    "drop_empty": N_("Leave out empty chapters"),
    "line_paragraphs": N_("In text files, a new paragraph starts at"),
    "preserve_breaks": N_("Keep line breaks"),
    "pdf_mode": N_("PDF: keep the pages / rebuild"),
    "keep_format": N_("Keep the source's own fonts, sizes, colours and alignment"),
    "pdf_ocr": N_("Recognize text in scanned pages (OCR)"),
    "ocr_lang": N_("OCR language"),
    "ocr_path": N_("Tesseract location"),
    "fn_place": N_("Footnotes (Word and PDF sources)"),
    "title": N_("Title"),
    "subtitle": N_("Subtitle"),
    "author": N_("Author"),
    "credit": N_("Credit line"),
    "page_size": N_("Book page size"),
    "custom_w": N_("Custom width"),
    "custom_h": N_("Custom height"),
    "margin_top": N_("Top margin"),
    "margin_bottom": N_("Bottom margin"),
    "margin_inner": N_("Inside (spine) margin"),
    "margin_outer": N_("Outside margin"),
    "font_family": N_("Body text font"),
    "fallback_fonts": N_("Fonts for missing characters"),
    "emoji_mode": N_("Emoji in the PDF"),
    "custom_font_path": N_("Font file"),
    "body_size": N_("Body size (pt)"),
    "line_spacing": N_("Line spacing"),
    "align": N_("Alignment"),
    "indent": N_("Paragraph indent (in)"),
    "para_space": N_("Space between paragraphs (pt)"),
    "first_para_indent": N_("Indent the first paragraph of each chapter"),
    "title_size": N_("Chapter title size (pt)"),
    "sub_size": N_("Sub-heading size (pt)"),
    "heading_font": N_("Titles & headings font"),
    "dropcap_font": N_("Drop cap font"),
    "heading_bold": N_("Bold titles and headings"),
    "custom_fonts": N_("My fonts"),
    "fonts_dir": N_("Fonts folder"),
    "dark_mode": N_("Dark mode"),
    "hyph_lang": N_("Hyphenate words"),
    "hyph_min": N_("Shortest word to hyphenate"),
    "hyph_words": N_("Hyphenation dictionary"),
    "avoid_runts": N_("Avoid a single short word alone on a paragraph's last line"),
    "drop_cap_lines": N_("Drop cap height (lines)"),
    "drop_cap_quote": N_("Chapter opens with a quote"),
    "scene_markers": N_("Markers this text uses"),
    "scene_symbols": N_("Also treat lines made only of symbols (~~~, ***, •••) as section breaks"),
    "fic_info": N_("Work info (rating, fandom, tags...)"),
    "fic_summary": N_("Story summary"),
    "an_mode": N_("Author's notes"),
    "chapter_label": N_("Chapter number line"),
    "title_case": N_("Chapter title case"),
    "chapter_start": N_("Each chapter starts on"),
    "chapter_sink": N_("Drop chapter start down (in)"),
    "ornament": N_("Ornament under chapter titles"),
    "tp_align": N_("Title page alignment"),
    "tp_pos": N_("Title page position"),
    "tp_title_size": N_("Book title size (pt)"),
    "ch_align": N_("Chapter title alignment"),
    "part_align": N_("Part title alignment"),
    "part_pos": N_("Part title position"),
    "part_size": N_("Part title size (pt)"),
    "drop_cap": N_("Drop cap (large first letter) in each chapter"),
    "scene_break": N_("Section breaks print as"),
    "verse_style": N_("Poems / verse"),
    "pn_position": N_("Position"),
    "pn_style": N_("Style"),
    "pn_mode": N_("Numbering"),
    "pn_hide_openers": N_("Hide number on chapter opening pages"),
    "pn_hide_blank": N_("Hide number on blank pages"),
    "pn_hide_title": N_("Hide number on the title page"),
    "running_heads": N_("Running headers (book title / chapter title)"),
    "pn_numerals": N_("Numerals"),
    "pn_digits_dir": N_("Digit pictures folder"),
    "pn_glyphs_dir": N_("Number pictures folder"),
    "pn_glyph_pattern": N_("Picture file names"),
    "pn_img_height": N_("Picture height (pt)"),
    "pn_img_gap": N_("Space between digits (pt)"),
    "pn_custom_x": N_("Across (% from the spine)"),
    "pn_custom_y": N_("Down (% from the top)"),
    "pn_custom_mirror": N_("Mirror on facing pages"),
    "pn_custom_over_text": N_("The text goes through it"),
    "pn_custom_wrap": N_("The text flows around it"),
    "pn_wrap_clear": N_("Clearance around the number (pt)"),
    "pn_wrap_min": N_("Narrowest text beside it (in)"),
    "title_page": N_("Title page"),
    "bookplate": N_("Bookplate"),
    "bookplate_text": N_("Bookplate wording"),
    "dedication": N_("Dedication"),
    "toc": N_("Contents page"),
    "toc_title": N_("Contents heading"),
    "toc_dots": N_("Dot leaders ( ........ 12 )"),
    "toc_numbers": N_("Numbers in front of titles"),
    "toc_num_size": N_("Page number size (pt)"),
    "toc_entry_size": N_("Entry text size (pt)"),
    "toc_case": N_("Contents title case"),
    "toc_spacing": N_("Contents spacing"),
    "toc_one_page": N_("Fit contents on one page"),
    "toc_font": N_("Entry font"),
    "toc_num_font": N_("Page number font"),
    "toc_entry_gap": N_("Space between entries (pt)"),
    "toc_indent": N_("Indent for each level (in)"),
    "toc_title_font": N_("Heading font"),
    "toc_title_size": N_("Heading size (pt)"),
    "toc_title_gap": N_("Space under the heading (pt)"),
    "toc_leader": N_("Leader (with Dot leaders on)"),
    "toc_leader_char": N_("My own leader character"),
    "toc_num_pos": N_("Page number place"),
    "note_title": N_("Heading"),
    "note_text": N_("Additional front page text"),
    "note_place": N_("Place it"),
    "the_end": N_("THE END"),
    "notes_pages": N_("Lined notes pages"),
    "blank_pages_start": N_("Blank pages at beginning"),
    "blank_pages_end": N_("Blank pages at end"),
    "out_dir": N_("Output folder"),
    "fmt_pdf": N_("Print PDF"),
    "fmt_impose": N_("Imposed PDF (printing sheets)"),
    "fmt_cover": N_("Cover"),
    "fmt_epub": N_("E-book"),
    "fmt_docx": N_("Word file"),
    "fmt_html": N_("Web page"),
    "fmt_txt": N_("Text file"),
    "sheet_size": N_("Printer paper size"),
    "sig_sheets": N_("Sheets per signature"),
    "fold_marks": N_("Fold lines"),
    "sig_marks": N_("Signature order marks on the spine"),
    "rotate_back": N_("Rotate back sides 180° (flip on the other edge)"),
    "paper": N_("Paper weight (sets spine width)"),
    "blurb": N_("Back cover text"),
    "open_when_done": N_("Open the folder when finished"),
    "spine_width": N_("Spine width (inches)"),
    "cover_front_image": N_("Front cover picture"),
    "cover_back_image": N_("Back cover picture"),
    "paper_thickness": N_("Custom thickness"),
    "paper_thickness_unit": N_("Thickness unit"),
    "cover_image_fit": N_("Pictures"),
    "cover_text_over_art": N_("Print the title and author over the front picture"),
    "cover_art_in_book": N_("Also print the front picture as the first page of the book"),
    "cover_align": N_("Cover title alignment"),
    "cover_pos": N_("Cover title position"),
    "check_updates": N_("Check for updates"),
    "imp_layout": N_("Page layout"),
    "sig_format": N_("Signature format"),
    "sig_custom": N_("Custom signature sizes"),
    "flyleafs": N_("Flyleafs (blank leaves each end)"),
    "imp_range": N_("Page range"),
    "imp_source_rot": N_("Rotate source pages"),
    "sheet_w": N_("Custom paper width"),
    "sheet_h": N_("Custom paper height"),
    "sheet_unit": N_("Paper unit"),
    "printer_type": N_("Printer"),
    "rotate_paper": N_("Rotate paper 90°"),
    "imp_scaling": N_("Page scaling"),
    "imp_position": N_("Page position"),
    "imp_fore": N_("Fore-edge margin (pt)"),
    "imp_binding": N_("Binding margin (pt)"),
    "imp_top": N_("Top margin (pt)"),
    "imp_bottom": N_("Bottom margin (pt)"),
    "imp_offset_x": N_("Offset toward fore-edge (pt)"),
    "imp_offset_y": N_("Offset toward top (pt)"),
    "fold_side": N_("Fold lines printed on"),
    "cut_marks": N_("Cut lines / crop marks"),
    "edge_marks": N_("Page edge marks at the spine"),
    "sewing_marks": N_("Sewing marks"),
    "sewing_where": N_("Sewing marks on"),
    "sewing_margin": N_("Distance from ends (pt)"),
    "sewing_count": N_("Sewing stations"),
    "sewing_tape": N_("Tape width (pt)"),
    "imp_files": N_("Files to make"),
    "wacky_spacing": N_("Small layouts: spacing"),
    "wacky_fore": N_("Small layouts: fore-edge padding (pt)"),
    "guillotine_marks": N_("Guillotine marks (furthest safe cut)"),
    "guillotine_clear": N_("Clearance from the ink (pt)"),
    "fore_edge_ticks": N_("Page edge marks at the fore-edge"),
    "fore_edge_lines": N_("Head and tail cut lines across the sheet"),
}


def shown(v):
    """(2.5.0) A setting's value as Forgemaster shows it: On / Off for a tick box (not True / False), numbers
    without trailing zeros, text as it is (translated where it is shown)."""
    if isinstance(v, bool):
        return say("On") if v else say("Off")
    if isinstance(v, float):
        return f"{v:g}"
    return "" if v is None else str(v)


def label(key):
    """A setting's name, as the step it is on says it (the key itself for one not listed)."""
    return LABELS.get(key, key)
