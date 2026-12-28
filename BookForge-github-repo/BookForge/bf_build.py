"""One-click build pipeline used by the GUI."""
import contextlib
import errno
import os
import re
import bf_i18n
import shutil
import tempfile
import zipfile

from bf_core import safe_name, page_size_inches, blank_pages, plain, not_the_source
import bf_core
from bf_pdf import build_pdf, empty_pages_note, contents_fit_note, Cancelled, Progress   # noqa: F401
from bf_export import build_cover, build_epub, build_docx, build_html, build_txt, spine_extra_pages
import bf_folio
import bf_impose
import bf_matter


class NothingToPrint(ValueError):
    """The book has nothing to print (no chapters, all left out, or no text or pictures left)."""


def _has_content(b):
    if b.kind == "image":
        return bool(b.image)
    if b.kind == "verse":
        return any(plain(line).strip() for line in (b.lines or []))
    if b.kind == "scene":
        return False                        # a section break on its own isn't something to print
    return bool(plain(b.text or "").strip())


def book_problem(book, source=False):
    """Why this book can't be printed, as the end of a plain sentence ("there's nothing to print: ..."), or
    None when it can. Front matter, blank pages and empty parts are fine: the book needs some text or a
    picture in an included chapter (or the text before the first chapter), or a PDF kept as it is."""
    if book is None:
        return "no book has been read from the source yet."
    if getattr(book, "fixed_pdf", ""):
        if os.path.isfile(book.fixed_pdf):
            return None
        return f"the PDF it was made from can't be found any more ({book.fixed_pdf})."
    if any(_has_content(b) for b in book.front_blocks):
        return None
    if not book.chapters:
        if source:                           # (whole sentences, so each can be translated - BF-002)
            return "it has no chapters with any text in them."
        return "it has no chapters (they were all deleted)."
    active = book.active()
    if not active:
        return "every chapter is left out (select chapters on the Chapters & Contents step and click Skip / include to bring them back)."
    if any(_has_content(b) for ch in active for b in ch.blocks):
        return None
    return ("its chapters have no text or pictures" + (" in them." if source else
            " left (their text was deleted or is empty)."))


def nothing_to_print(book):
    """The full message for book_problem, with what to do about it."""
    return ("There's nothing to print: " + book_problem(book) + "\n\nTo fix it, press Re-read source on the "
            "Import Book step to make the book again from the source, bring left-out chapters back with Skip / include on the Chapters & Contents step, "
            "or use Undo in Book Editor.")


def empty_chapters_note(book):
    """A log line naming included chapters that have no text (they print as a title only), or ''."""
    if getattr(book, "fixed_pdf", ""):
        return ""
    empty = [c.display() or "(untitled)" for c in book.active() if c.level == 1 and
             not any(_has_content(b) for b in c.blocks)]
    if not empty:
        return ""
    names = ", ".join(f"\u201c{n}\u201d" for n in empty[:5]) + (", \u2026" if len(empty) > 5 else "")
    return f"Note: {len(empty)} chapter(s) have no text, so only their title is printed: {names}."


def check_book(book, log=print):
    """Stop before anything is made when the book has nothing to print (NothingToPrint, a plain message)."""
    if book_problem(book):
        raise NothingToPrint(nothing_to_print(book))
    note = empty_chapters_note(book)
    if note:
        log(note)


def default_out_dir():
    docs = os.path.join(os.path.expanduser("~"), "Documents")
    return os.path.join(docs if os.path.isdir(docs) else os.path.expanduser("~"), "BookForge Books")


def cover_art_problems(book, s):
    """Plain messages about cover pictures that were chosen but can't be used."""
    from bf_pictures import cover_art
    out = []
    for which in ("front", "back"):
        path = (s.get(f"cover_{which}_image") or "").strip()
        if not path:
            continue
        try:
            if cover_art(book, s, which) is None:      # (whole sentences, so each can be translated - BF-002)
                out.append(f"WARNING: the front cover picture wasn't found ({path}), so it was left out."
                           if which == "front" else
                           f"WARNING: the back cover picture wasn't found ({path}), so it was left out.")
        except ValueError as e:
            out.append(f"WARNING: front cover picture: {e}. It was left out." if which == "front" else
                       f"WARNING: back cover picture: {e}. It was left out.")
    return out


def typeset(book, s, pdf_path, log=print, progress=None):
    """Make the book's pages (reading order) in pdf_path; returns the page count.
    A PDF kept as it is: its own pages, all one size and upright, and s gets that page size.
    progress: a bf_pdf.Progress (page count and Cancel for the window), or None."""
    if getattr(book, "fixed_pdf", ""):
        import bf_pdfin
        if not os.path.isfile(book.fixed_pdf):
            raise ValueError(f"The PDF wasn't found: {book.fixed_pdf}")
        n_front, n_back = blank_pages(s, "start"), blank_pages(s, "end")
        log("Copying the PDF's pages (kept as they are)...")
        n, (w, h) = bf_pdfin.copy_pages(book.fixed_pdf, pdf_path, log)
        s["page_size"], s["custom_w"], s["custom_h"] = "Custom", w / 72, h / 72
        if n_front or n_back:
            add_blank_pages(pdf_path, n_front, n_back, w, h)
            n += n_front + n_back
        return n
    return build_pdf(book, s, pdf_path, log, progress)


def add_blank_pages(pdf_path, n_front, n_back, w, h):
    """Put blank pages (w x h points) before and after the pages of a PDF, in place."""
    from pypdf import PdfReader, PdfWriter
    reader = PdfReader(pdf_path)
    writer = PdfWriter()
    for _ in range(n_front):
        writer.add_blank_page(w, h)
    for page in reader.pages:
        writer.add_page(page)
    for _ in range(n_back):
        writer.add_blank_page(w, h)
    tmp = pdf_path + ".tmp"
    with open(tmp, "wb") as f:
        writer.write(f)
    os.replace(tmp, pdf_path)


def blank_pages_note(s):
    """Printing-notes line about added blank pages ('' when there are none)."""
    a, b = blank_pages(s, "start"), blank_pages(s, "end")
    if not (a or b):
        return ""
    # (whole sentences, so each can be translated - BF-002)
    if a and b:
        return (f"Blank pages you added: {a} at the beginning and {b} at the end (part of the book's pages, with no "
                "page number; signature padding is separate).")
    if a:
        return (f"Blank pages you added: {a} at the beginning (part of the book's pages, with no page number; "
                "signature padding is separate).")
    return (f"Blank pages you added: {b} at the end (part of the book's pages, with no page number; signature "
            "padding is separate).")


def planned_blanks_note(book):
    """Printing-notes line about the pages the layout leaves blank on purpose ('' when there are none): the
    left-hand page before a chapter that starts on a right-hand page, and the back of the front cover picture.
    They are pages of the book (in the print PDF too) - not signature padding, not flyleafs."""
    pl = getattr(book, "_planned_blanks", None) or {}
    if not pl:
        return ""

    def shown(ps):
        return ", ".join(map(str, ps[:12])) + (", \u2026" if len(ps) > 12 else "")
    lines = []                               # (whole clauses, so each can be translated - BF-002)
    cover = [p for p, why in pl.items() if why == "cover"]
    verso = [p for p, why in pl.items() if why == "verso"]
    if cover:
        lines.append(f"page {shown(cover)} (the back of the front cover picture)")
    if len(verso) == 1:
        lines.append(f"page {shown(verso)} (left-hand page left blank so the next chapter starts on a right-hand "
                    "page)")
    elif verso:
        lines.append(f"pages {shown(verso)} (left-hand pages left blank so the next chapter starts on a right-hand "
                    "page)")
    return ("Blank pages in the book on purpose (counting every page of the print PDF): " + "; ".join(lines) +
            ". They are part of the book's pages, not signature padding.")


def format_limits(book, s):
    """Edited front/back pages that a chosen file format can't hold, said in the printing notes (and the log)
    instead of being left out silently. Everything else edited on these pages is in every format that is made."""
    if getattr(book, "fixed_pdf", ""):
        return []
    named = lambda keys: [n for k, n in keys if s.get(k)]                         # noqa: E731
    reflow = named((("fmt_epub", "EPUB"), ("fmt_html", "web page"), ("fmt_txt", "text file")))
    others = named((("fmt_epub", "EPUB"), ("fmt_docx", "Word document"), ("fmt_html", "web page"),
                    ("fmt_txt", "text file")))
    # (whole sentences, the formats as a list of names in the interface language, so each can be translated)
    word = lambda xs: bf_i18n.list_join([bf_i18n.T(x) for x in xs])          # noqa: E731
    docx = bool(s.get("fmt_docx"))
    lines = []
    if reflow and s.get("bookplate", "None") != "None" and bf_matter.is_edited(book, "bookplate"):
        lines.append(f"Not in these files: {word(reflow)}. The bookplate page you edited is a print page: it is in "
                   "the print PDF and the Word document." if docx else
                   f"Not in these files: {word(reflow)}. The bookplate page you edited is a print page: it is in "
                   "the print PDF.")
    if others and int(s.get("notes_pages") or 0) > 0 and bf_matter.is_edited(book, "notes_page"):
        lines.append(f"Not in these files: {word(others)}. The Notes pages you edited are lined pages for writing "
                   "on, for print only.")
    toc = getattr(book, "toc", None) or []
    if reflow and s.get("toc") and toc:
        if any((e.get("page") or "").strip() and e.get("show", True) for e in toc):
            lines.append(f"These files have no page numbers because their text reflows: {word(reflow)}. The page "
                       "numbers typed in Edit contents are only in the print PDF and the Word document." if docx
                       else f"These files have no page numbers because their text reflows: {word(reflow)}. The page "
                       "numbers typed in Edit contents are only in the print PDF.")
        if any(e.get("markup") or e.get("space") for e in toc):
            lines.append(f"These files list only the words of the contents entries: {word(reflow)}. Their fonts, "
                       "bold, colours and space above are in the print PDF and the Word document." if docx
                       else f"These files list only the words of the contents entries: {word(reflow)}. Their fonts, "
                       "bold, colours and space above are in the print PDF.")
    if s.get("fmt_txt") and any(b.kind == "image" and b.image for k in bf_matter.SECTIONS
                                if bf_matter.is_edited(book, k) for b in (bf_matter.override(book, k) or [])):
        lines.append("The text file has no pictures: the pictures on the edited front/back pages are in the other "
                   "formats.")
    import bf_pictures
    if not getattr(book, "fixed_pdf", "") and (s.get("fmt_epub") or s.get("fmt_docx") or s.get("fmt_html")) and \
            any(bf_pictures.new_kind(b) and b.img_place in bf_pictures.NEW_TYPES for c in book.active() for b in c.blocks):
        lines.append("Pictures: the Word document, e-book and web page have no fixed pages, so half pages, pictures "
                     "across two pages, pictures facing or opening a chapter and page frames are shown there as near to "
                     "it as they can (page frames are left out).")                      # (3.0, GitHub issue #12)
    import bf_design
    pdes = bf_design.page_designs(book) if not getattr(book, "fixed_pdf", "") else None
    if pdes is not None:                 # (2.5.0) odd / even page designs
        if s.get("fmt_docx"):
            lines.append("Word document: the page numbers and the words in the top and bottom margins of the odd and "
                         "even page designs are in Word's odd and even headers and footers. Pictures, lines, boxes, "
                         "background colours and anything else in the designs are in the print PDF and the printing "
                         "sheets only (Word has no fixed pages).")
        if s.get("fmt_epub") or s.get("fmt_html") or s.get("fmt_txt"):
            lines.append("The e-book, web page and text file have no fixed pages, so the odd and even page designs are "
                         "in the print PDF and the printing sheets only.")
        if bf_design.changes_of(book) and (s.get("fmt_docx") or s.get("fmt_epub") or s.get("fmt_html")):
            lines.append("Single pages: the changes made to single pages and the flow fixes are in the print PDF and "
                         "the printing sheets only (the other formats lay out their own pages).")
    elif s.get("fmt_docx") and not getattr(book, "fixed_pdf", "") and bf_folio.word_note(s):
        lines.append(bf_folio.word_note(s))
    if bf_matter.is_edited(book, "blurb") and not s.get("fmt_cover") and (s.get("fmt_pdf") or s.get("fmt_impose")
                                                                         or others):
        lines.append("The back-cover text you edited is printed on the cover only, and the cover PDF isn't being made "
                   "this time.")
    return lines


def padding_note(info):
    """What the printing notes say about the blank pages the imposition adds, as one line ("; " between the
    parts; see padding_lines)."""
    return "; ".join(padding_lines(info))


def padding_lines(info):
    """What the printing notes say about the blank pages the imposition adds (signature-completion padding, kept
    apart from flyleafs and from the blank pages that are part of the book): whole clauses, one per fact, so each
    can be translated (BF-002)."""
    fly = info.get("flyleaf_pages", 0)
    lines = []
    if info.get("signatures"):
        pad, per_sheet = info["blanks"], info.get("per_sheet") or 1
        if not pad:
            lines.append("no blank pages needed to fill the sheets")
        elif pad < per_sheet:
            lines.append(f"{pad} blank page(s) added after the book's last page to complete the last sheet")
        else:
            lines.append(f"{pad} blank page(s) added after the book's last page to complete the last signature")
        custom, plan = info.get("custom") or [], info.get("plan") or []
        if custom and len(plan) < len(custom):
            lines.append(f"the book needs {len(plan)} of the {len(custom)} custom signature sizes, so only those "
                        "are made")
        elif custom and len(plan) > len(custom):
            lines.append(f"the custom sizes are used in order, the last one ({custom[-1]} sheets) again for the "
                        "rest")
    elif info.get("empty_spaces"):
        lines.append(f"{info['empty_spaces']} page space(s) on the sheets left empty after the book's last page")
    if fly:
        lines.append(f"flyleafs: {fly} blank page(s) at the beginning and {fly} at the end")
    only = info.get("flyleaf_only") or []
    which = ", ".join(map(str, only))
    if len(only) == 1:
        lines.append(f"signature {which} has no book pages, only flyleaf or padding pages (blank on purpose)"
                    if info.get("blanks") else
                    f"signature {which} has no book pages, only flyleaf pages (blank on purpose)")
    elif only:
        lines.append(f"signatures {which} have no book pages, only flyleaf or padding pages (blank on purpose)"
                    if info.get("blanks") else
                    f"signatures {which} have no book pages, only flyleaf pages (blank on purpose)")
    return lines


def check_settings(s):
    """Stop before anything is written when a setting can't be used (a plain ValueError message):
    the number of blank pages, a custom page size, and - when the pages are imposed - a custom printer paper
    size, the page margins and offsets, custom signature sizes and the guillotine marks' clearance."""
    blank_pages(s, "start")
    blank_pages(s, "end")
    page_size_inches(s)
    if s.get("fmt_cover") and not float(s.get("spine_width") or 0) > 0:
        bf_core.paper_thickness_in(s)                 # (BF-020) a custom paper thickness as typed
    if s.get("fmt_impose"):
        bf_impose.sheet_points(s)
        bf_impose.placement_settings(s)
        if s.get("sig_format", "").startswith("Custom") and s.get("imp_layout") not in bf_impose.WACKY:
            bf_impose.custom_sizes(s)
        if s.get("guillotine_marks"):
            bf_impose.guillotine_clearance(s)


def build_preview(book, s, log=print, progress=None):
    """Typeset the book exactly as run_build does, but into a temporary folder.

    Uses the same build_pdf (and, when "Imposed PDF for binding" is ticked, the same imposition)
    so the preview IS the final layout. Nothing is written to the output folder.
    progress: a bf_pdf.Progress, or None; when it stops the preview (Cancel), the temporary folder is removed."""
    s = dict(s)
    s["_anchors"] = True              # (2.5.0) each page's anchor, so Forgemaster can make flow fixes (same pages)
    check_settings(s)
    check_book(book, log)
    tmp = tempfile.mkdtemp(prefix="BookForge preview ")
    try:
        return _preview_in(tmp, book, s, log, progress)
    except Cancelled:
        shutil.rmtree(tmp, ignore_errors=True)
        raise


def _preview_in(tmp, book, s, log, progress):
    s.pop("_spine_extra", None)
    pdf = os.path.join(tmp, "preview.pdf")
    n = typeset(book, s, pdf, log, progress)
    if progress is not None:
        progress.check()
    sheets, duplex = [], True
    if s.get("fmt_impose"):
        if int(s.get("sig_sheets") or 0) <= 0 and s.get("sig_format", "").startswith("Standard"):
            s["sig_format"] = "Booklet (one signature)"       # same rule as run_build
        s["imp_files"] = "Aggregated file only"                # same sheets; just one file to show
        info = bf_impose.impose(pdf, tmp, "preview", s, log)
        sheets, duplex = info["files"], info["duplex"]
        s["_trim"] = info["trim"]                               # same as run_build, for the cover
        s["_spine_extra"] = spine_extra_pages(info)             # (BF-020) same as run_build
        if progress is not None:
            progress.check()
    cover = None
    if s.get("fmt_cover"):
        for problem in cover_art_problems(book, s):
            log(problem)
        cover = os.path.join(tmp, "cover.pdf")
        build_cover(book, s, cover, n)
    return {"dir": tmp, "pdf": pdf, "pages": n, "sheets": sheets, "duplex": duplex, "title": book.title,
            "cover": cover,
            "chapter_pages": list(getattr(book, "_chapter_pages", [])),
            "toc_labels": dict(getattr(book, "_toc_labels", {})),
            "empty_pages": list(getattr(book, "_empty_pages", [])),
            "planned_blanks": dict(getattr(book, "_planned_blanks", None) or {}),
            "contents_fit": getattr(book, "_contents_fit", None),
            "folio_notes": list(getattr(book, "_folio_notes", None) or []),
            "folio_infos": list(getattr(book, "_folio_infos", None) or []),
            "flow": getattr(book, "_flow_rec", None),             # (2.5.0) Book flow: what this preview found
            "anchors": dict(getattr(book, "_page_anchors", None) or {}),       # (2.5.0) Single pages: each page's
            "changes": dict(getattr(book, "_change_status", None) or {}),      # anchor, what became of each change,
            "page_info": dict(getattr(book, "_page_info", None) or {})}        # what each page's design printed


def run_build(book, s, log=print, progress=None):
    """Make the chosen files in the output folder. progress: a bf_pdf.Progress, or None.
    All or nothing (UI Phase 11; Robert, 2026-11-30: BookForge's intended behaviour from now on): every file is made
    in a temporary folder outside the output folder (stage_build), checked (check_outputs), and only then moved in
    (commit_build). If any step fails or Cancel is clicked, the temporary files are removed and the output folder is
    exactly as it was - no file of this build is left there and no earlier file is deleted or replaced. The error
    carries the name of the step that failed (exception.bf_step). Files of the same names are replaced when it
    succeeds, and the book's signature files from an earlier build that this build doesn't make are removed
    (stale_signatures; BookForge's window asks first; this function is for scripts and the tests)."""
    folder, made, notes, staged = stage_build(book, s, log, progress)
    try:
        commit_build(staged, log=log)
    except BaseException:
        discard_build(staged)
        raise
    return folder, made, notes


# The steps of making the printing files, as an error names them (exception.bf_step; BookForge's window says
# "Generating the printing files stopped at this step: ..." - the names are translated there).
STEP_READ = "Reading the book's source"             # (BookForge's window, when the book isn't read yet)
STEP_CHECK = "Checking the book and its settings"
STEP_TYPESET = "Typesetting the pages"
STEP_IMPOSE = "Imposing the pages for binding"
STEP_COVER = "Making the cover"
STEP_EPUB = "Writing the EPUB e-book"
STEP_DOCX = "Writing the Word document"
STEP_HTML = "Writing the web page"
STEP_TXT = "Writing the plain text file"
STEP_NOTES = "Writing the printing notes"
STEP_VERIFY = "Checking the finished files"
STEP_COMMIT = "Putting the finished files in the folder"


@contextlib.contextmanager
def build_step(name):
    """Name the step that is running: an error raised in it carries the step's name (exception.bf_step, the first
    step it went through) so the window can say which step failed. Cancel isn't an error."""
    try:
        yield
    except Cancelled:
        raise
    except BaseException as e:
        if not getattr(e, "bf_step", None):
            try:
                e.bf_step = name
            except Exception:
                pass
        raise


class OutputCheckFailed(Exception):
    """A requested file wasn't made whole (check_outputs)."""


def check_outputs(outputs):
    """Every requested file is there and whole: outputs [(path, kind)], kind "pdf" (starts %PDF-, ends with
    %%EOF), "zip" (EPUB, Word: every member's checksum right) or "text" (not empty). Raises OutputCheckFailed."""
    for path, kind in outputs:
        ok = False
        try:
            size = os.path.getsize(path)
            if size > 0:
                if kind == "pdf":
                    with open(path, "rb") as f:
                        head = f.read(5)
                        f.seek(max(0, size - 2048))
                        ok = head == b"%PDF-" and b"%%EOF" in f.read()
                elif kind == "zip":
                    with zipfile.ZipFile(path) as z:
                        ok = z.testzip() is None and bool(z.namelist())
                else:
                    ok = True
        except (OSError, zipfile.BadZipFile, ValueError):
            ok = False
        if not ok:
            raise OutputCheckFailed(f"\u201c{os.path.basename(path)}\u201d wasn't made completely: the file is "
                                    "missing, empty or unreadable.")


def output_folder(book, s):
    """The folder a build of this book writes to: a folder named after the book in the output folder."""
    return os.path.join(s.get("out_dir") or default_out_dir(), safe_name(book.title))


def stage_build(book, s, log=print, progress=None):
    """run_build's work, made and checked in a temporary folder outside the output folder (nothing in the output
    folder changes, and the book's folder isn't made yet): (folder, made, notes, staged). made: the paths the files
    will have in the folder; staged: for build_conflicts / commit_build / discard_build. A failure or Cancel removes
    every temporary file and re-raises (the error names its step: exception.bf_step)."""
    with build_step(STEP_CHECK):
        check_settings(s)
        check_book(book, log)
    folder = output_folder(book, s)
    work = tempfile.mkdtemp(prefix="BookForge-making-")
    staged = {"work": work, "folder": folder, "files": [], "title": book.title}
    try:
        made, notes, outputs = _stage_in(book, s, log, progress, folder, work)
        with build_step(STEP_VERIFY):
            check_outputs(outputs)
    except BaseException:
        discard_build(staged)
        raise
    for root_, _dirs, files in os.walk(work):
        for f in files:
            p = os.path.join(root_, f)
            staged["files"].append((p, os.path.relpath(p, work)))
    staged["files"].sort(key=lambda x: x[1])
    return folder, [os.path.join(folder, os.path.relpath(m, work)) for m in made], notes, staged


def _final(path, work, folder):
    return os.path.join(folder, os.path.relpath(path, work))


def build_conflicts(staged, folder=None):
    """The files of the staged build that are in the folder already (they would be replaced)."""
    dest = folder or staged["folder"]
    return [os.path.join(dest, rel) for _p, rel in staged["files"] if os.path.lexists(os.path.join(dest, rel))]


SIG_DIR = "Signatures"
SIG_ENDS = (".pdf", " - fronts (print first).pdf", " - backs (print second).pdf")   # (as bf_impose names them)


def signature_prefix(title):
    """The start of the book's signature files' names, as bf_impose.impose names them ("Title - signature ")."""
    return safe_name(safe_name(title)) + " - signature "


def signature_files(folder, title):
    """The book's signature files in folder/Signatures, found by the names BookForge gives them ("Title - signature
    03.pdf", "... - fronts (print first).pdf", "... - backs (print second).pdf"); any other file there isn't one."""
    sdir = os.path.join(folder, SIG_DIR)
    pat = re.compile(re.escape(signature_prefix(title)) + r"\d{2,}(?:" + "|".join(map(re.escape, SIG_ENDS)) + r")\Z")
    try:
        names = os.listdir(sdir)
    except OSError:
        return []
    return sorted(os.path.join(sdir, n) for n in names if pat.match(n) and os.path.isfile(os.path.join(sdir, n)))


def stale_signatures(staged, folder=None):
    """The book's signature files from an earlier build in the folder that this build doesn't make (it has fewer
    signatures, or prints them another way - fronts and backs): they go when this build is put in the folder (with
    the replaced files: asked first in BookForge's window, put back if anything fails), so the Signatures folder
    holds only this build's signatures. Empty when this build makes no signature files (nothing there is touched)."""
    dest = folder or staged["folder"]
    title = staged.get("title")
    if title is None:
        return []
    prefix = os.path.join(SIG_DIR, signature_prefix(title))
    mine = {os.path.normcase(rel) for _p, rel in staged["files"]}
    if not any(os.path.normcase(rel).startswith(os.path.normcase(prefix)) for _p, rel in staged["files"]):
        return []
    return [p for p in signature_files(dest, title) if os.path.normcase(os.path.relpath(p, dest)) not in mine]


def _move(a, b):
    """Move a file: renamed in place when it can be (on the same drive: a new name in one step), else copied to a
    temporary name beside b, renamed, and the original removed."""
    try:
        bf_core.swap_in(a, b)
    except OSError as e:
        if getattr(e, "errno", None) != errno.EXDEV:
            raise
        part = b + ".bookforge-part"
        shutil.copy2(a, part)
        try:
            os.replace(part, b)
        except OSError:
            try:
                os.remove(part)
            except OSError:
                pass
            raise
        os.remove(a)


def commit_build(staged, folder=None, log=print):
    """Put the staged files in the folder (folder: another folder chosen instead; default: the book's folder).
    A file of the same name is first moved aside, then the new one put in its place; the book's signature files
    from an earlier build that this build doesn't make (stale_signatures) are moved aside too. If anything fails (a
    file open in another program can't be replaced, a full disk), every file moved is put back as it was, folders
    made for it are removed, and OSError is raised (bf_step: STEP_COMMIT) - the folder is left exactly as it was,
    never with some new files and some old ones. Nothing else in the folder is touched."""
    dest = folder or staged["folder"]
    made_dirs = []                                  # (folders made for these files: removed again if it fails)
    pairs = [(p, os.path.join(dest, rel)) for p, rel in staged["files"]]
    stale = stale_signatures(staged, dest)
    aside = None
    old, new = [], []
    try:
        with build_step(STEP_COMMIT):
            for _p, final in pairs:
                if os.path.isdir(final):
                    raise OSError(errno.EISDIR, f"\u201c{os.path.basename(final)}\u201d is a folder", final)
            for d in sorted({os.path.dirname(f) for _p, f in pairs} | {dest}, key=len):
                todo = []
                while d and not os.path.isdir(d):
                    todo.append(d)
                    d = os.path.dirname(d)
                for d in reversed(todo):
                    os.mkdir(d)
                    made_dirs.append(d)
            for final in [f for _p, f in pairs] + stale:     # 1. the files being replaced (and the earlier
                if os.path.lexists(final):                      #    extra signature files) move aside
                    if aside is None:
                        aside = tempfile.mkdtemp(prefix=".BookForge-replaced-", dir=dest)
                    keep = os.path.join(aside, os.path.relpath(final, dest))
                    os.makedirs(os.path.dirname(keep), exist_ok=True)
                    _move(final, keep)
                    old.append((final, keep))
            for p, final in pairs:                  # 2. the new files go in
                _move(p, final)
                new.append((p, final))
    except BaseException:
        for p, final in reversed(new):
            try:
                _move(final, p)
            except OSError:
                pass
        for final, keep in reversed(old):
            try:
                _move(keep, final)
            except OSError:
                pass
        if aside is not None:
            shutil.rmtree(aside, ignore_errors=True)
        for d in reversed(made_dirs):
            try:
                os.rmdir(d)                         # (only made for this build, and empty again)
            except OSError:
                pass
        raise
    if aside is not None:
        shutil.rmtree(aside, ignore_errors=True)        # (the files that were replaced)
    if stale:
        log(f"Removed {len(stale)} signature file(s) of an earlier build that this build doesn't make.")
    discard_build(staged)


def discard_build(staged):
    """Remove the staged build's temporary folder (outside the output folder). Nothing else is touched."""
    shutil.rmtree(staged["work"], ignore_errors=True)


KIT_FILES = ("How to fold and bind it.pdf", "Printer test sheet.pdf")      # (3.0: the print kit)


def _stage_in(book, s, log, progress, folder, work):
    """Make every requested file in work: (made, notes, outputs); outputs [(path, kind)] for check_outputs. Each
    step runs in build_step, so an error names it. The print PDF made only for imposing or the cover (print PDF not
    ticked) is a temporary file, removed whatever happens."""
    base = os.path.join(work, safe_name(book.title))
    made, notes, outputs = [], [], []
    n_chap = len([c for c in book.active() if c.level == 1])
    fixed = bool(getattr(book, "fixed_pdf", ""))
    log(f"Book: {book.title}  " + (f"(a PDF of {book.fixed_pages} pages, kept as they are)" if fixed
                                   else f"({n_chap} chapters)"))

    pdf_path = None
    n_pages = 0
    s.pop("_spine_extra", None)                         # (set below when the pages are imposed - BF-020)

    def out_file(path):
        """The file to write (in the temporary folder): never one that will replace the book's own source file
        (see not_the_source - checked with the name the file will have in the folder)."""
        final = _final(path, work, folder)
        new = not_the_source(final, s)
        if new != final:
            msg = (f"\u201c{os.path.basename(final)}\u201d is the book's source file, so this file was saved as "
                   f"\u201c{os.path.basename(new)}\u201d instead: making the book never overwrites its source.")
            log(msg)
            notes.append(msg)
            return os.path.join(work, os.path.relpath(new, folder))
        return path
    if progress is not None and not (s["fmt_pdf"] or s["fmt_impose"] or s["fmt_cover"]):
        progress.lock()                     # nothing to typeset: the files are written straight away
    if s["fmt_pdf"] or s["fmt_impose"] or s["fmt_cover"]:
        if s["fmt_pdf"]:
            pdf_path = out_file(base + " - Print.pdf")
        else:                                       # (only to impose or measure the cover: in work, not kept)
            pdf_path = os.path.join(work, ".pages-for-imposing.pdf")
        with build_step(STEP_TYPESET):
            n_pages = typeset(book, s, pdf_path, log, progress)
        if progress is not None:
            progress.lock()
        pw, ph = page_size_inches(s)
        log(f"{'Copied' if fixed else 'Typeset'} {n_pages} pages at {pw:.3g} x {ph:.3g} in.")
        if s["fmt_pdf"]:
            made.append(pdf_path)
            outputs.append((pdf_path, "pdf"))
            notes.append(f"Print PDF: {n_pages} pages, book page size {pw:.3g} x {ph:.3g} in, "
                         + ("the PDF's own pages, kept as they are." if fixed
                            else "page numbers and contents included."))
        if blank_pages_note(s):
            notes.append(blank_pages_note(s))
        if planned_blanks_note(book):
            notes.append(planned_blanks_note(book))
        if getattr(book, "_empty_pages", None):
            notes.append("WARNING: " + empty_pages_note(book._empty_pages))
        for note in getattr(book, "_folio_notes", None) or []:     # page numbers (bf_folio)
            notes.append("WARNING: " + note)
        notes += getattr(book, "_folio_infos", None) or []        # (what was done as asked: plain notes)
        if getattr(book, "_flow_rec", None) and not fixed:         # (2.5.0) Book flow: the numbers and the checks
            import bf_flow
            prefs = s.get("_flow_prefs") or bf_flow.standard_prefs()
            prefs = dict(prefs, on=dict(prefs.get("on") or {}, empty=False))   # (said above already)
            notes += bf_flow.notes_lines(book._flow_rec, s, prefs)
        rep = (getattr(book, "forge", None) or {}).get("last_report")   # (2.5.0) Forgemaster: what its last run
        if rep:                                                           # changed and what it left
            import bf_forge
            notes += bf_forge.notes_lines(rep, bf_forge.LABELS)
        fit = getattr(book, "_contents_fit", None)        # "Fit contents on one page"
        if fit is not None and not fit["fits"]:
            notes.append("WARNING: " + contents_fit_note(fit))
        elif fit is not None and fit["step"]:
            notes.append(f"Contents fitted on one page: {contents_fit_note(fit)}.")

    if s["fmt_impose"]:
        log("Arranging pages on sheets for binding...")
        if int(s.get("sig_sheets") or 0) <= 0 and s.get("sig_format", "").startswith("Standard"):
            s["sig_format"] = "Booklet (one signature)"       # BookForge 1.0-1.2 setting
        with build_step(STEP_IMPOSE):
            info = bf_impose.impose(pdf_path, work, safe_name(book.title), s, log)
            if not info.get("files"):
                raise OutputCheckFailed("The pages for binding weren't made: no imposed file was written.")
        for f in info["files"]:                 # (never a file that would replace the source, by its final name)
            final = _final(f, work, folder)
            new = not_the_source(final, s)
            if new != final:
                moved = os.path.join(work, os.path.relpath(new, folder))
                os.replace(f, moved)
                f = moved
                notes.append(f"\u201c{os.path.basename(final)}\u201d is the book's source file, so this file was "
                             f"saved as \u201c{os.path.basename(new)}\u201d instead: making the book never "
                             "overwrites its source.")
            made.append(f)
            outputs.append((f, "pdf"))
        s["_trim"] = info["trim"]
        s["_spine_extra"] = spine_extra_pages(info)       # blank pages bound in too: they count for the spine
        SW, SH = info["sheet_in"]
        lay = info["layout"]
        # one line per fact, each a whole sentence (so each can be translated - BF-002; the printing notes file
        # and the window translate a note line by line)
        lines = []
        paper = bf_impose.paper_label(s)
        if info["signatures"]:
            plan = info["plan"]
            if len(set(plan)) == 1:
                lines.append(f"Imposed for binding ({lay}): {info['sheets']} sheet(s) of {paper} printer paper, "
                             f"printed {SW:.4g} x {SH:.4g} in; {info['signatures']} signature(s) of {plan[0]} "
                             f"sheet(s) each.")
            else:
                lines.append(f"Imposed for binding ({lay}): {info['sheets']} sheet(s) of {paper} printer paper, "
                             f"printed {SW:.4g} x {SH:.4g} in; {info['signatures']} signature(s) of "
                             f"{', '.join(map(str, plan))} sheets.")
        else:
            lines.append(f"Imposed for binding ({lay}): {info['sheets']} sheet(s) of {paper} printer paper, printed "
                         f"{SW:.4g} x {SH:.4g} in; small-format layout.")
        lines += padding_lines(info)            # (as they are: each a whole clause)
        if not info["duplex"]:
            lines.append("Print at Actual size / 100% on a single-sided printer: print the 'fronts' file, put the "
                         "printed stack back in the tray (turned over so the blank sides print), then print the "
                         "'backs' file (if the backs come out upside down, tick 'Rotate back sides 180' and make the "
                         "files again). Print one test sheet first.")
        elif SW > SH:                           # sheet size already reflects "Rotate paper 90"
            lines.append("Print at Actual size / 100%, double-sided, FLIP ON SHORT EDGE (or tick 'Rotate back "
                         "sides' if your printer only offers the other flip). Print one test sheet first.")
        else:
            lines.append("Print at Actual size / 100%, double-sided, FLIP ON LONG EDGE (or tick 'Rotate back "
                         "sides' if your printer only offers the other flip). Print one test sheet first.")
        lines.append(f"Folding: {info['instructions']}")
        if s.get("fold_marks") and s.get("fold_side", "Inside").startswith("Inside"):
            lines.append("Fold lines are printed on the inside of each fold (the side facing you as you fold).")
        if info.get("placement_note"):
            lines.append(info["placement_note"])
        if info.get("warning"):
            lines.append(f"WARNING: {info['warning']}")
        if info.get("placement_warning"):
            lines.append(f"WARNING: {info['placement_warning']}")
        notes.append("\n  ".join(lines))
        notes += info.get("mark_notes") or []           # guillotine / fore-edge marks (BF-005, BF-006)

    if s["fmt_cover"]:
        log("Drawing cover template...")
        out = out_file(base + " - Cover.pdf")
        for problem in cover_art_problems(book, s):
            log(problem)
        with build_step(STEP_COVER):
            ci = build_cover(book, s, out, n_pages)
        made.append(out)
        outputs.append((out, "pdf"))
        tw, th = ci["trim"]
        # (whole lines, so each can be translated - BF-002)
        lines = []
        lines.append(f"Cover: {ci['width']:.2f} x {ci['height']:.2f} in total (back + spine + front). Trim size "
                     f"{tw:.2f} x {th:.2f} in.")
        if ci.get("measured"):
            lines.append(f"Spine {ci['spine']:.3f} in, as you measured it.")
        elif s.get("paper") == bf_core.PAPER_CUSTOM:      # (BF-020; whole sentences - BF-002)
            t = float(str(s.get("paper_thickness")).replace(",", "."))
            lines.append(f"Spine {ci['spine']:.3f} in, estimated from your paper thickness ({t:g} mm a sheet): "
                         "measure your printed pages and type the real width on the Print & Export step."
                         if s.get("paper_thickness_unit") == "mm" else
                         f"Spine {ci['spine']:.3f} in, estimated from your paper thickness ({t:g} in a sheet): "
                         "measure your printed pages and type the real width on the Print & Export step.")
        else:
            lines.append(f"Spine {ci['spine']:.3f} in, estimated from {s['paper']}: measure your printed pages and "
                         "type the real width on the Print & Export step.")
        extra = int(s.get("_spine_extra") or 0)
        if extra and not ci.get("measured"):
            lines.append(f"The spine counts the {extra} blank pages the imposition adds (padding and flyleafs): "
                         "they are bound in too.")
        lines.append("Dashed lines mark the spine folds." if not ci.get("art") else
                     "Short dashed marks at the top and bottom edges show the spine folds.")
        lines.append("Print on cardstock large enough to hold it (e.g. legal or 11x17) and trim.")
        notes.append("\n  ".join(lines))

    if pdf_path and not s["fmt_pdf"]:               # (the pages made only for imposing or the cover)
        try:
            os.remove(pdf_path)
        except OSError:
            pass

    for key, ext, fn, label, step, kind in (("fmt_epub", ".epub", build_epub, "EPUB e-book", STEP_EPUB, "zip"),
                                            ("fmt_docx", ".docx", build_docx, "Word document", STEP_DOCX, "zip"),
                                            ("fmt_html", ".html", build_html, "Web page", STEP_HTML, "text"),
                                            ("fmt_txt", ".txt", build_txt, "Plain text", STEP_TXT, "text")):
        if s[key] and fixed:
            log(f"{label}: skipped - a PDF kept as it is has no editable text. Choose \u201cRebuild as an "
                "editable book\u201d for PDFs on the Import Book step to make one.")
            notes.append(f"{label}: not made, because the PDF's pages were kept as they are.")
            continue
        if s[key]:
            log(f"Writing {label}...")
            out = out_file(base + ext)
            with build_step(step):
                fn(book, s, out)
            made.append(out)
            outputs.append((out, kind))
            if key == "fmt_docx":
                notes.append("Word document: when Word asks to update fields on opening, click Yes to "
                             "fill in the contents page numbers.")

    if s.get("_kit") and pdf_path:                  # (3.0, the Experimental layout's print kit; never stops the book)
        import bf_kit
        try:
            info_ = info if s["fmt_impose"] else {}
            g = out_file(os.path.join(work, KIT_FILES[0]))
            bf_kit.guide(book, s, info_, g, n_pages, spine=ci["spine"] if s["fmt_cover"] else None)
            t = out_file(os.path.join(work, KIT_FILES[1]))
            bf_kit.test_sheet(t, tuple(info_["sheet"]) if info_.get("sheet") else (792.0, 612.0))
            for f in (g, t):
                made.append(f)
                outputs.append((f, "pdf"))
            notes.append("Print kit: a printed guide to folding and binding this book, and a test sheet for your printer.")
        except Exception as e:
            log(f"Note: the folding guide and the test sheet couldn't be made ({e}). The book's own files are not affected.")

    for line in format_limits(book, s):
        log(line)
        notes.append(line)
    readme = out_file(os.path.join(work, "READ ME - printing notes.txt"))
    with build_step(STEP_NOTES):
        with open(readme, "w", encoding="utf-8") as f:
            f.write(f"{book.title}\n{bf_i18n.T('Made with BookForge by ChunksBabyRuth')}\n\n")
            for n in notes:                     # (in the interface language, line by line - BF-002)
                f.write("- " + bf_i18n.T_lines(n) + "\n\n")
            f.write(bf_i18n.T("Files:") + "\n" + "\n".join("  " + os.path.basename(m) for m in made) + "\n")
    outputs.append((readme, "text"))
    log("Done.")
    return made, notes, outputs
