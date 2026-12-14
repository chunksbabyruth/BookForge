"""BookForge Book flow (2.6.0, GitHub issue #11): plan how the book flows and find the pages worth fixing.

While the book is typeset, bf_pdf.BookDoc notes for every page where its text starts and ends, the pictures, tables
and drop caps placed, the longest hyphen ladder, and (page designs) what the design found there; record() keeps that
on the book (book._flow_rec) after the build. report() turns it into "the book in numbers" (pages, the imposition's
sheets, signatures and the blank pages that finish the last sheet - bf_impose.plan_imposition, the same plan the
printing sheets use - and the spine) and the flow checks, each a plain sentence with its pages and, where there is
one, a suggested fix. Nothing here changes the book, measures it again or stops printing.

The thresholds (CHECKS) are the window's preferences (ui.json), never the book's settings: report() takes them.
"""
from bf_i18n import N_

# key: (name, standard threshold or None, what the threshold is)
CHECKS = {
    "sheet_fill": (N_("Sheet fill"), None, ""),
    "short_last": (N_("Short last page"), 3, N_("lines or fewer")),
    "uneven": (N_("Uneven spread"), 1, N_("lines apart, more than")),
    "nearly_empty": (N_("Nearly empty page"), 25, N_("% full, less than")),
    "empty": (N_("Empty page"), None, ""),
    "chapter_blanks": (N_("Blank pages from chapter starts"), None, ""),
    "over_pic": (N_("Number on a picture or table"), None, ""),
    "over_text": (N_("Design item on the text"), None, ""),
    "no_number": (N_("Number left out"), None, ""),
    "title_shrunk": (N_("Title made smaller"), None, ""),
    "head_cut": (N_("Header cut"), None, ""),
    "field_empty": (N_("Field empty"), None, ""),
    "ladder": (N_("Hyphen ladder"), 3, N_("lines in a row, at least")),
}
INFO = {"sheet_fill", "chapter_blanks", "field_empty"}     # said as information, not as something to fix


def standard_prefs():
    """Every check on, with its standard threshold."""
    return {"on": {k: True for k in CHECKS}, "th": {k: v[1] for k, v in CHECKS.items() if v[1] is not None}}


def record(doc, s, page_size, lead, chapter_pages, dropped):
    """What the last typesetting pass found, kept on the book (plain values only)."""
    bf = doc.bf
    n = doc.page
    return {
        "pages": n, "size": tuple(page_size), "lead": float(lead),
        "pg": {p: tuple(v[:4]) for p, v in bf.get("flow_pg", {}).items()},
        "pics": {p: [tuple(b) for b in v] for p, v in bf.get("flow_pics", {}).items()},
        "ladders": dict(bf.get("flow_ladders", {})),
        "items": {p: list(v) for p, v in bf.get("flow_items", {}).items()},
        "openers": sorted(p for p, v in bf.get("opener", {}).items() if v),
        "content": sorted(p for p, v in bf.get("content", {}).items() if v),
        "planned": {p: why for p, why in bf.get("planned", {}).items() if not bf["content"].get(p)},
        "fullpage": sorted(p for p, v in bf.get("fullpage", {}).items() if v),
        "userblank": sorted(p for p, v in bf.get("userblank", {}).items() if v),
        "body_start": bf.get("body_start"),
        "chapters": sorted(p for _i, p in chapter_pages if p),
        "dropped": list(dropped),
        "area_bottom": float(s.get("margin_bottom") or 0.75) * 72,
        # (Single pages: the pages with changes of their own, flow fixes on them included)
        "changed": sorted(set(bf.get("page_chg", {})) | set(bf.get("lines_pages", {}))),
        "lines": dict(bf.get("lines_pages", {})),          # (flow fixes: page -> lines longer (+) / shorter (-))
    }


def _pages(pages):
    shown = ", ".join(map(str, pages[:12]))
    return shown + (", …" if len(pages) > 12 else "")


def chapter_ends(rec):
    """The last page with text of each chapter (and of the book's body)."""
    content = set(rec["content"])
    starts = sorted(set(rec["chapters"]))
    ends = []
    for i, start in enumerate(starts):
        stop = starts[i + 1] - 1 if i + 1 < len(starts) else rec["pages"]
        last = max((p for p in range(start, stop + 1) if p in content), default=None)
        if last is not None:
            ends.append(last)
    return ends


def numbers(rec, s):
    """The book in numbers: {"pages", "layout", "sheets", "signatures", "plan", "blanks", "unit", "spine"} (the
    imposition's from bf_impose.plan_imposition with the book's page size; None values where it can't say)."""
    out = {"pages": rec["pages"], "layout": None, "sheets": None, "signatures": None, "plan": [], "blanks": 0,
           "unit": None, "spine": None}           # (unit: the book's pages on one sheet of paper, both sides)
    try:
        import bf_impose
        info, _sides = bf_impose.plan_imposition([rec["size"]] * rec["pages"], dict(s), lambda m: None)
        out.update(layout=info.get("layout"), sheets=info.get("sheets"), signatures=info.get("signatures"),
                   plan=list(info.get("plan") or []), blanks=int(info.get("blanks") or 0),
                   unit=int(info.get("per_sheet") or 0) or None)
        from bf_export import estimated_spine, spine_extra_pages
        out["spine"] = estimated_spine(dict(s, _spine_extra=spine_extra_pages(info)), rec["pages"])
    except Exception:
        pass
    return out


def numbers_parts(nums):
    """The book in numbers as clauses (each translatable on its own)."""
    lines = [f"{nums['pages']} pages"]
    if nums.get("sheets"):
        lines.append(f"{nums['layout']}: {nums['sheets']} sheet(s) of paper")
    if nums.get("signatures"):
        plan = nums.get("plan") or []
        lines.append(f"{nums['signatures']} signature(s) ({', '.join(map(str, plan))} sheets)" if plan else
                     f"{nums['signatures']} signature(s)")
    if nums.get("sheets") is not None:
        lines.append(f"{nums['blanks']} blank page(s) finish the last sheet" if nums.get("blanks") else
                     "no blank pages to finish the last sheet")
    if nums.get("spine"):
        lines.append(f"spine about {nums['spine']:.2f} in")
    return lines


def numbers_line(nums):
    """The book in numbers as one line."""
    return " · ".join(numbers_parts(nums))


def report(rec, s, prefs=None):
    """The flow checks: [{"key", "pages": [...], "text", "fix" (or ""), "info": bool}], in CHECKS order, only the
    checks that are on (prefs: standard_prefs() shape) and found something."""
    if not rec:
        return []
    prefs = prefs or standard_prefs()
    on = dict(standard_prefs()["on"], **(prefs.get("on") or {}))
    th = dict(standard_prefs()["th"], **(prefs.get("th") or {}))
    lead = max(1.0, rec["lead"])
    pg = rec["pg"]
    content = set(rec["content"])
    openers = set(rec["openers"])
    ends = set(chapter_ends(rec))
    bs = rec.get("body_start") or 1
    out = []

    def say(msg, fix, key, pages):
        """(msg and fix: the check's sentences - kept in variables of those names so they are translated)"""
        if on.get(key, True) and (pages or key in ("sheet_fill", "chapter_blanks")):
            out.append({"key": key, "pages": sorted(set(pages)), "text": msg, "fix": fix, "info": key in INFO})

    def lines(p):
        v = pg.get(p)
        return 0 if v is None else max(0, round((v[0] - v[1]) / lead))

    nums = numbers(rec, s)
    if nums.get("blanks") and nums.get("unit"):
        unit, blanks = nums["unit"], nums["blanks"]
        fewer = rec["pages"] % unit
        msg = (f"{blanks} blank page(s) finish the last sheet. {fewer} page(s) fewer, or {blanks} more, would need "
               f"none ({nums['layout']}: {unit} pages to a sheet).")
        fix = "Change a setting and preview: this line shows the new count. A flow fix can take off a page or two."
        say(msg, fix, "sheet_fill", [])
    t_short = th.get("short_last", 3)
    short = sorted(p for p in ends if p not in openers and lines(p) <= t_short and p in pg)
    msg = f"A chapter's last page has {t_short} line(s) or fewer (pages: {_pages(short)})."
    fix = "Run the facing page one line long, or let it be."
    say(msg, fix, "short_last", short)
    t_un = th.get("uneven", 1)
    uneven = []
    for p in range(bs + bs % 2, rec["pages"], 2):             # the spreads: even page p, odd page p + 1
        q = p + 1
        if all(x in content and x in pg and x not in ends and x not in openers and x not in rec["fullpage"]
               for x in (p, q)):
            if abs(pg[p][1] - pg[q][1]) > t_un * lead + 0.5:
                uneven.append(p)
    msg = f"Facing pages whose text ends more than {t_un} line(s) apart (pages: {_pages(uneven)})."
    fix = "Run the shorter page one line long."
    say(msg, fix, "uneven", uneven)
    t_ne = th.get("nearly_empty", 25)
    nearly = []
    for p in range(bs, rec["pages"] + 1):
        v = pg.get(p)
        if v is None or p not in content or p in ends or p in openers or p in rec["fullpage"]:
            continue
        full = v[0] - rec["area_bottom"]
        if full > 0 and (v[0] - v[1]) / full * 100 < t_ne:
            nearly.append(p)
    msg = f"Pages less than {t_ne} % full that don't end a chapter (pages: {_pages(nearly)})."
    fix = "Usually a picture or table that didn't fit below: make it smaller in the Book Editor, or let it move."
    say(msg, fix, "nearly_empty", nearly)
    empty = [p for p in range(1, rec["pages"] + 1) if p not in content and p not in rec["userblank"]
             and p not in rec["planned"] and p not in rec["fullpage"]]
    msg = f"Pages with nothing printed that the layout didn't plan (pages: {_pages(empty)})."
    fix = "See the printing notes: usually a picture or a page break before it."
    say(msg, fix, "empty", empty)
    verso = sorted(p for p, why in rec["planned"].items() if why == "verso")
    if verso:
        msg = f"Right-hand page starts add {len(verso)} blank page(s)."
        fix = "Chapters starting on a new page instead save them."
        say(msg, fix, "chapter_blanks", verso)
    items = rec["items"]

    def found(kind):
        return sorted(p for p, v in items.items() if any(k == kind for k, _w in v))
    msg = f"A page number over a picture, a table or a drop cap (pages: {_pages(found('over_pic'))})."
    fix = "Choose that the text flows around the number, or move it into a margin."
    say(msg, fix, "over_pic", found("over_pic"))
    msg = f"A design item in front of the book's text (pages: {_pages(found('over_text'))})."
    fix = "Move it into a margin, or set it behind the text (Layer)."
    say(msg, fix, "over_text", found("over_text"))
    msg = f"Pages that needed their whole text area, so they have no number (pages: {_pages(rec['dropped'])})."
    fix = "Make the picture smaller, or put the number in a margin."
    say(msg, fix, "no_number", rec["dropped"])
    msg = f"Chapter titles made smaller to fit their box (pages: {_pages(found('title_shrunk'))})."
    fix = "Make the box bigger in the page designer (Chapter title page)."
    say(msg, fix, "title_shrunk", found("title_shrunk"))
    msg = f"Running headers cut at 70 characters (pages: {_pages(found('head_cut'))})."
    fix = "A shorter title in Edit contents."
    say(msg, fix, "head_cut", found("head_cut"))
    msg = f"A field with nothing to print there, such as {{part}} before the first part (pages: " \
          f"{_pages(found('field_empty'))})."
    say(msg, "", "field_empty", found("field_empty"))
    t_lad = th.get("ladder", 3)
    ladders = sorted(p for p, n in rec["ladders"].items() if n >= t_lad)
    msg = f"{t_lad} or more lines in a row ending with a hyphen (pages: {_pages(ladders)})."
    fix = "Change the hyphenation settings, or add the word to your hyphenation dictionary."
    say(msg, fix, "ladder", ladders)
    return out


def notes_lines(rec, s, prefs=None):
    """The printing notes' "Book flow" section: the book in numbers and each check, one line each."""
    if not rec:
        return []
    lines = ["Book flow: " + numbers_line(numbers(rec, s)) + "."]
    for c in report(rec, s, prefs):
        lines.append("Book flow: " + c["text"] + ((" " + c["fix"]) if c["fix"] else ""))
    return lines


def changes_text(prev_rec, rec, prev_s, s, names=None):
    """"Since the last preview": the change in pages, and the settings that differ (their names)."""
    if not prev_rec or not rec:
        return ""
    d = rec["pages"] - prev_rec["pages"]
    keys = sorted(k for k in set(prev_s or {}) | set(s or {})
                  if not k.startswith("_") and (prev_s or {}).get(k) != (s or {}).get(k))
    shown = [(names or {}).get(k, k) for k in keys][:4]
    what = f" ({', '.join(shown)})" if shown else ""
    if d == 0:
        return f"the same number of pages as the last preview{what}"
    return (f"{d:+d} page(s) since the last preview{what}")


__all__ = ["CHECKS", "standard_prefs", "record", "report", "numbers", "numbers_parts", "numbers_line", "notes_lines",
           "changes_text", "chapter_ends"]
