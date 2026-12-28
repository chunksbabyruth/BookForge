"""The bridge between the web page and BookForge's own engine (the same bf_*.py files as the desktop app). Every function takes and
gives plain texts (JSON) or bytes, so the page's worker can call it."""
import io
import json
import os
import shutil
import time

import bf_build
import bf_core
import bf_export
import bf_fonts
import bf_impose

IN, OUT = "/in", "/out"
STATE = {"book": None, "files": {}, "include": {}}
FOLDS = [n for n in bf_impose.LAYOUT_NAMES if n in bf_impose.FOLD_LAYOUTS]
MARGINS = {"Narrow": 0.08, "Normal": 0.11, "Wide": 0.14}          # (of the page's width; the inside one a little more, for the binding)

START = {"page_size": "Half Letter / Digest (5.5 x 8.5 in)", "font_family": "EB Garamond", "body_size": 11.0, "line_spacing": 1.3,
         "sheet_size": "Letter", "imp_layout": FOLDS[0], "sig_format": "Standard signatures", "sig_sheets": 4, "margins": "Normal",
         "title_page": True, "toc": True, "drop_cap": False, "running_heads": False, "ornament": False, "chapter_start": "New page",
         "pdf_mode": bf_core.PDF_MODES[0], "bookplate": "None", "fold_marks": True, "sig_marks": True,
         "fmt_cover": False, "printer_type": "Duplex (two-sided printer)"}
PRINTERS = ["Duplex (two-sided printer)", "Single-sided (fronts and backs files)", "Single-sided, backs in reverse order"]


def say(text, share=None):
    import js
    js.bfSay(str(text), -1.0 if share is None else float(share))


def options():
    return json.dumps({
        "version": bf_core.APP_VERSION, "start": START,
        "page_size": [n for n in bf_core.PAGE_SIZES if n != "Custom"], "sheet_size": [n for n in bf_impose.SHEETS if n != "Custom"][:24],
        "font_family": bf_fonts.included_families() + list(bf_fonts.BUILTIN), "imp_layout": FOLDS,
        "pdf_mode": bf_core.PDF_MODES, "sig_format": bf_impose.SIG_FORMATS[:3], "margins": list(MARGINS),
        "printer_type": PRINTERS, "chapter_start": ["New page", "Right-hand page", "Continuous"]})


def settings(d):
    s = dict(bf_core.DEFAULTS, **START)
    s.update(d or {})
    w, _h = bf_core.page_size_inches(s)
    m = max(0.35, MARGINS.get(s.pop("margins", "Normal"), 0.11) * w)
    s.update(margin_inner=round(m * 1.2, 3), margin_outer=round(m, 3), margin_top=round(m * 1.05, 3), margin_bottom=round(m * 1.2, 3),
             title_size=round(float(s["body_size"]) * 1.8, 1), out_dir=OUT, fmt_pdf=True, fmt_impose=True, fmt_epub=False, fmt_docx=False,
             fmt_html=False, fmt_txt=False)
    return s


def read(name, paste, given):
    """Read a book (a file put in /in, or pasted text)."""
    s = settings(json.loads(given))
    s.update(title="", author="", subtitle="")
    log = []
    t = time.time()
    if name:
        s.update(source_mode="file", source_path=os.path.join(IN, name))
    else:
        s.update(source_mode="paste")
    book = bf_core.load_book(s, paste or "", lambda *a: (log.append(" ".join(map(str, a))), say(log[-1]))[0])
    STATE["book"] = book
    ch = [{"title": (c.display() or "").strip() or "(no title)", "level": c.level,
           "words": sum(len(bf_core.plain(b.text or " ".join(b.lines or [])).split()) for b in c.blocks)} for c in book.chapters]
    return json.dumps({"title": book.title or "", "author": book.author or "", "chapters": ch, "log": log, "seconds": round(time.time() - t, 1),
                       "language": book.language or "", "fixed": book.fixed_pages if getattr(book, "fixed_pdf", "") else 0})


def build(given, include):
    """Make the print PDF and the printing sheets."""
    import pypdfium2
    book = STATE["book"]
    s = settings(json.loads(given))
    inc = json.loads(include)
    for i, c in enumerate(book.chapters):
        c.include = bool(inc[i]) if i < len(inc) else True
    bf_core.apply_info(book, s)
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    for d in STATE.get("docs", {}).values():
        d.close()
    log, t = [], time.time()

    def tell(*a):
        log.append(" ".join(map(str, a)))
        say(log[-1])
    folder, made, _notes = bf_build.run_build(book, s, tell)
    files = {"print": [], "sheets": [], "cover": []}
    for p in sorted(made, reverse=True):                     # (a one-sided printer gets two files: the fronts first, then the backs)
        n = os.path.basename(p)
        if n.endswith(".pdf"):
            files["print" if n.endswith(" - Print.pdf") else "cover" if n.endswith(" - Cover.pdf") else "sheets"].append(p)
    note = os.path.join(folder, "READ ME - printing notes.txt")
    STATE["files"] = files
    STATE["docs"] = {k: pypdfium2.PdfDocument(p[0]) for k, p in files.items() if p}
    count = {k: len(STATE["docs"][k]) if k in STATE["docs"] else 0 for k in files}
    n = count["print"]
    return json.dumps({"count": count, "sheets": count["sheets"] if len(files["sheets"]) > 1 else (count["sheets"] + 1) // 2,
                       "names": {k: [os.path.basename(x) for x in p] for k, p in files.items()},
                       "notes": how_to(open(note, encoding="utf-8-sig").read()) if os.path.exists(note) else "",
                       "spine": round(bf_export.estimated_spine(s, n), 2),
                       "log": log, "seconds": round(time.time() - t, 1)})


def how_to(notes):
    """The printing notes for this page: without the advice on tools that only the app has."""
    keep, flow = [], 0
    for x in notes.split("\n\n"):
        if x.startswith("- Book flow:"):
            flow += 1
            if flow > 1:
                continue
        keep.append(x)
    return "\n\n".join(keep).replace("(or tick 'Rotate back sides' if your printer only offers the other flip)",
                                     "(if your printer only offers the other flip, choose a single-sided printer on this page)").replace(
        "measure your printed pages and type the real width on the Print & Export step", "measure your printed pages before you glue")


def picture(which, i, width):
    """One page of a made file as a PNG (bytes)."""
    page = STATE["docs"][which][int(i)]
    w, _h = page.get_size()
    im = page.render(scale=float(width) / w).to_pil().convert("RGB")
    f = io.BytesIO()
    im.save(f, "PNG", compress_level=1)
    return f.getvalue()


def file(which, i=0):
    with open(STATE["files"][which][int(i)], "rb") as f:
        return f.read()
