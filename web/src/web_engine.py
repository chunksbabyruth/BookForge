"""The bridge between the web page and BookForge's own engine (the same bf_*.py files as the desktop app). Every function takes and
gives plain texts (JSON) or bytes, so the page's worker can call it. The book itself (its chapters, edits, designs) is kept here;
the settings are kept by the page and come with every call."""
import copy
import dataclasses
import glob
import io
import json
import os
import re
import shutil
import time
import zipfile

import bf_build
import bf_core
import bf_design
import bf_edit
import bf_export
import bf_folio
import bf_fonts
import bf_flow
import bf_forge
import bf_impose
import bf_kit
import bf_matter
import bf_pdf
import bf_pictures
import bf_i18n
from bf_core import Block, Chapter, plain
from bf_i18n import T

IN, OUT, FONTS, ART, DIGITS, GLYPHS = "/in", "/out", "/fonts", "/art", "/digits", "/glyphs"
ALL = dict(bf_core.DEFAULTS, **bf_impose.IMPOSE_DEFAULTS)
TEXTS = ("paste_text", "dedication", "note_text", "blurb", "hyph_words")
# What the web page starts with where the app's own standard suits a browser less (the app's are for a Letter-size book)
START = {"page_size": "Half Letter / Digest (5.5 x 8.5 in)", "font_family": "EB Garamond", "body_size": 11.0, "line_spacing": 1.3,
         "sig_sheets": 4, "margin_top": 0.65, "margin_bottom": 0.75, "margin_inner": 0.75, "margin_outer": 0.6, "title_size": 20.0,
         "bookplate": "None", "include_images": True}
# Settings that only make sense for a program on a computer: the page has no control for them (test_site.mjs checks that every other
# setting of the app has one)
APP_ONLY = ("source_mode", "source_path", "out_dir", "open_when_done", "check_updates", "ocr_path", "pdf_ocr", "ocr_lang", "fonts_dir",
            "custom_font_path", "custom_fonts", "dark_mode", "sheet_unit")
PARSE = ("split_mode", "custom_regex", "chapter_words", "part_words", "book_language", "lang_words", "strip_gutenberg", "skip_contents",
         "skip_cover", "include_images", "keep_front_text", "drop_empty", "line_paragraphs", "preserve_breaks", "pdf_mode", "keep_format")
BOOK_KEYS = ("title", "subtitle", "author", "credit", "dedication", "note_title", "note_text", "blurb", "cover_front_image",
             "cover_back_image", "book_language")
B = {"book": None, "src": None, "rev": 0, "undo": [], "redo": [], "last": None, "prev": None, "files": {}, "docs": {}, "blk": {}, "n": 0,
     "typeset": None, "yours": set()}


def say(text, share=None):
    import js
    js.bfSay(T(str(text)), -1.0 if share is None else float(share))


def tell(log):
    def f(*a):
        log.append(" ".join(map(str, a)))
        say(log[-1])
    return f


# ---------------------------------------------------------------------------------------------------- settings
def full(given):
    """The page's settings as the engine needs them: every key there, each of its own kind."""
    d = json.loads(given) if isinstance(given, str) else dict(given or {})
    s = copy.deepcopy(ALL)
    for k, v in d.items():
        if k not in s:
            if k in TEXTS:
                s[k] = str(v or "")
            continue
        std = s[k]
        try:
            if isinstance(std, bool):
                s[k] = bool(v)
            elif isinstance(std, int):
                s[k] = int(float(v))
            elif isinstance(std, float):
                s[k] = float(str(v).replace(",", ".").replace("\u2212", "-"))
            elif isinstance(std, str):
                s[k] = str(v if v is not None else "")
        except (TypeError, ValueError):
            pass                                     # (a box left empty: the standard value)
    s.update(out_dir=OUT, fonts_dir=FONTS, open_when_done=False, pdf_ocr=False, custom_fonts=[])
    if bf_fonts.USER_FONTS_DIR != FONTS:
        bf_fonts.set_user_fonts_dir(FONTS)
    return s


def families():
    mine = [f for f in bf_fonts.list_families() if f not in bf_fonts.BUILTIN and f not in bf_fonts.INCLUDED]
    return {"mine": mine, "book": [n for n in bf_fonts.included_families() if bf_fonts.INCLUDED[n][3] == "book"],
            "display": [n for n in bf_fonts.included_families() if bf_fonts.INCLUDED[n][3] == "display"], "builtin": list(bf_fonts.BUILTIN)}


def options():
    """What the page's controls offer: the app's own lists."""
    sheets = list(bf_impose.SHEETS)
    return json.dumps({
        "version": bf_core.APP_VERSION, "standard": {k: v for k, v in ALL.items() if not isinstance(v, list)}, "start": START,
        "app_only": APP_ONLY, "parse": PARSE, "book_keys": BOOK_KEYS, "typography": bf_core.TYPOGRAPHY_KEYS,
        "typography_mark": bf_core.TYPOGRAPHY_MARK, "fonts": families(),
        "lists": {
            "pdf_mode": bf_core.PDF_MODES, "page_size": list(bf_core.PAGE_SIZES), "hyph_lang": list(bf_pdf.HYPH_LANGS),
            "toc_spacing": list(bf_pdf.TOC_SPACING), "toc_leader": list(bf_pdf.TOC_LEADERS), "toc_num_pos": list(bf_pdf.TOC_NUM_POS),
            "pn_numerals": list(bf_folio.NUMERALS), "imp_layout": list(bf_impose.LAYOUT_NAMES), "sig_format": list(bf_impose.SIG_FORMATS),
            "imp_source_rot": list(bf_impose.SOURCE_ROT), "sheet_size": sheets if "Custom" in sheets else sheets + ["Custom"],
            "sewing_where": list(bf_impose.SEWING_WHERE), "fold_side": list(bf_impose.FOLD_SIDES), "imp_scaling": list(bf_impose.SCALINGS),
            "imp_position": list(bf_impose.POSITIONS), "paper": list(bf_core.PAPERS),
            "book_language": [["Auto", "Auto"]] + [[c, n] for c, n in bf_core.CONTENT_LANGUAGES]},
        "page_sizes": {n: bf_core.page_size_inches(dict(ALL, page_size=n)) for n in bf_core.PAGE_SIZES if n != "Custom"},
        "languages": [[c, n, c in bf_i18n.RTL] for c, n, _m in bf_i18n.UI_LANGUAGES], "styles": bf_edit.STYLES, "matter_styles": bf_edit.MATTER_STYLES,
        "pic": {"types": bf_pictures.TYPES, "section_types": bf_pictures.SECTION_TYPES, "words_on": bf_pictures.WORDS_ON, "frames": bf_pictures.FRAMES,
                "fades": bf_pictures.FADES, "aligns": bf_pictures.ALIGNS, "standard": bf_pictures.DEFAULTS, "limits": bf_pictures.LIMITS,
                "effects": bf_pictures.EFFECTS, "new": sorted(bf_pictures.NEW_TYPES)},
        "sections": {k: {"name": v[0], "at": v[1], "heading": v[2] is not None, "styles": v[3], "pictures": v[4]}
                     for k, v in bf_matter.SECTIONS.items()}})


def summary(s):
    """What the page says about the choices on it (the size of the sheets, how the pages are arranged...)."""
    s = full(s)
    w, h = bf_core.page_size_inches(s)
    out = {"page": [w, h]}
    try:
        out["paper"] = T(bf_impose.paper_label(s))
    except Exception:
        pass
    try:
        lay = s["imp_layout"]
        out["layout_help"] = bf_impose.WACKY_HELP.get(lay, "") if lay in bf_impose.WACKY else ""
    except Exception:
        pass
    try:
        bf_build.check_settings(s)
        out["problem"] = ""
    except ValueError as e:
        out["problem"] = T(str(e))
    return json.dumps(out)


# ---------------------------------------------------------------------------------------------------- the book
def need():
    if B["book"] is None:
        raise ValueError("Choose a book first.")
    return B["book"]


def words_of(c):
    return sum(len(plain(b.text or " ".join(b.lines or [])).split()) for b in c.blocks)


def start_of(c, n=320):
    out = ""
    for b in c.blocks:
        if b.kind in ("image", "scene"):
            continue
        out += (" " if out else "") + plain(b.text or " / ".join(b.lines or [])).strip()
        if len(out) > n:
            return out[:n].rsplit(" ", 1)[0] + "..."
    return out


def shown(s):
    """The book as the page's lists show it."""
    b = B["book"]
    if b is None:
        return None
    b2 = copy.copy(b)
    bf_core.apply_info(b2, s)
    pics = sum(1 for c in b.chapters for x in c.blocks if x.kind == "image")
    sec = []
    for k, v in bf_matter.SECTIONS.items():
        try:
            has = bool(bf_matter.has_text(bf_matter.section_blocks(b2, s, k) or []))
        except Exception:
            has = False
        sec.append({"key": k, "name": v[0], "at": v[1], "edited": bf_matter.is_edited(b, k), "has": has})
    return {"title": b.title or "", "author": b.author or "", "subtitle": b.subtitle or "", "credit": b.credit or "",
            "language": b.language or "", "fixed": b.fixed_pages if getattr(b, "fixed_pdf", "") else 0, "pictures": pics,
            "fic": bool(b.fic_meta or b.fic_summary or b.fic_notes), "sections": sec, "toc_edited": bool(b.toc),
            "designs": sorted(k for k in (b.designs or {}) if k != "changes" and bf_design.in_use(b, k)),
            "design_made": sorted(k for k in (b.designs or {}) if k != "changes" and b.designs[k]),
            "has_art": {"front": bool(b.cover_front), "back": bool(b.cover_back)},
            "undo": len(B["undo"]), "redo": len(B["redo"]), "can_reread": B["src"] is not None, "rev": B["rev"],
            "chapters": [{"uid": c.uid, "title": c.title or "", "label": c.label or "", "name": (c.display() or "").strip(),
                          "level": c.level, "include": bool(c.include), "words": words_of(c)} for c in b.chapters]}


def result(s, **more):
    return json.dumps(dict({"book": shown(s)}, **more))


def snap():
    """Before a change: what Undo goes back to (pictures are shared, not copied)."""
    B["undo"].append((copy.deepcopy(B["book"]), {}))
    del B["undo"][:-40]
    B["redo"].clear()
    touched()


def touched():
    B["rev"] += 1


def undo(s, back=True):
    """One step back (or forward). The words of Book Details that a page's text had changed go back with it."""
    s, a, b = full(s), *((B["undo"], B["redo"]) if back else (B["redo"], B["undo"]))
    old = {}
    if a:
        book, old = a.pop()
        b.append((B["book"], {k: s[k] for k in old}))
        B["book"] = book
        s.update(old)
        touched()
    return result(s, settings=old)


def new_book(book, src):
    B.update(book=book, src=src, undo=[], redo=[], last=None, prev=None, blk={}, n=0, typeset=None)
    touched()


def read(name, paste, given, keep=False):
    """Read a book (a file put in /in, or pasted text). keep: the same book read again (your own pages stay)."""
    s = full(given)
    log, t = [], time.time()
    s.update(source_mode="file" if name else "paste", source_path=os.path.join(IN, name) if name else "")
    was = B["book"]
    book = bf_core.load_book(s, paste or "", tell(log))
    pages = bf_matter.user_pages(was) if keep and was is not None else None
    forge = copy.deepcopy(was.forge) if keep and was is not None else {}
    new_book(book, {"name": name, "paste": paste or ""})
    if pages:
        bf_matter.restore_user_pages(book, pages)
        book.forge = forge
    return result(s, log=log, seconds=round(time.time() - t, 1))


def reread(given):
    if B["src"] is None:
        raise ValueError("The book was opened from a project, so there is no source file to read again.")
    return read(B["src"]["name"], B["src"]["paste"], given, True)


def chapter_words(given):
    """The chapter and part words of the book's language ("Copy the language's words here")."""
    s = full(given)
    lang = s["book_language"] if s["book_language"] != "Auto" else (B["book"].language if B["book"] else "en")
    p = bf_core.CHAPTER_WORD_PRESETS.get(lang) or bf_core.CHAPTER_WORD_PRESETS.get((lang or "").split("-")[0]) or ((), ())
    get = (lambda k, i: p.get(k, "") if isinstance(p, dict) else p[i])
    out = [get("chapter", 0), get("part", 1)]
    return json.dumps([x if isinstance(x, str) else ", ".join(x) for x in out])


# ---------------------------------------------------------------------------------------------------- chapters
def chapters(given, what, a):
    s, b, a = full(given), need(), json.loads(a)
    ch, note = b.chapters, ""
    if what == "start":
        return json.dumps(start_of(ch[a["i"]]))
    snap()
    if what == "include":
        for i in a["list"]:
            ch[i].include = bool(a["on"])
    elif what == "rename":
        ch[a["i"]].title = " ".join(a["title"].split())
        if "label" in a:
            ch[a["i"]].label = " ".join(a["label"].split())
    elif what == "level":
        ch[a["i"]].level = 0 if a["part"] else 1
    elif what == "move":
        i, to = a["i"], max(0, min(a["to"], len(ch) - 1))
        while i != to:
            j = i + (1 if to > i else -1)
            if b.toc:
                b.toc = bf_pdf.swap_contents_entries(b.toc, ch[i].uid, ch[j].uid)
            ch[i], ch[j] = ch[j], ch[i]
            i = j
    elif what == "merge":
        i = a["i"]
        prev, c = ch[i - 1], ch[i]
        rows = {r["uid"]: r for r in bf_pdf.contents_rows(bf_pdf.contents_entries(b, s), b.toc) if not r["custom"]}
        gone, keep = (rows.get(c.uid) or {}).get("page", ""), (rows.get(prev.uid) or {}).get("page", "")
        page = bf_pdf.merged_contents_page(keep, gone, keep)
        heading = c.title if not c.label else f"{c.label} {c.title}".strip()
        if heading:
            prev.blocks.append(Block("head" if c.heading_kind == "head" else "para", bf_core.esc(heading)))
        prev.blocks.extend(c.blocks)
        del ch[i]
        if b.toc:
            new, auto = bf_pdf.merge_contents_edits(b.toc, prev.uid, c.uid, page), bf_pdf.contents_entries(b, s)
            b.toc = new if bf_pdf.rows_to_edits(bf_pdf.contents_rows(auto, new), auto) else []
    elif what == "split":                            # (the paragraph the caret is in starts a chapter of its own)
        i, at = a["i"], a["at"]
        c = ch[i]
        rest = c.blocks[at:]
        title = " ".join(plain(rest[0].text or "").split()) if rest and rest[0].kind in ("head", "subtitle") else ""
        if title:
            rest = rest[1:]
        c.blocks = c.blocks[:at]
        ch.insert(i + 1, Chapter(title=title or "New chapter", blocks=rest))
    elif what == "add":
        ch.insert(a["i"] + 1, Chapter(title="New chapter", blocks=[Block("para", text="Type the new chapter here.")]))
    elif what == "delete":
        for i in sorted(a["list"], reverse=True):
            del ch[i]
    return result(s, note=note)


# ---------------------------------------------------------------------------------------------------- Edit contents
def contents(given, rows=None):
    s, b = full(given), need()
    auto = bf_pdf.contents_entries(b, s)
    if rows is not None:
        rows = json.loads(rows)
        snap()
        b.toc = bf_pdf.rows_to_edits(rows, auto) if rows else []
    labels = (B["last"] or {}).get("toc_labels") or {}
    out = bf_pdf.contents_rows(auto, b.toc)
    for r in out:
        r["now"] = labels.get(r["uid"]) or ""
    return result(s, rows=out)


# ---------------------------------------------------------------------------------------------------- Book Editor
def keep_block(b):
    for k, v in B["blk"].items():
        if v is b:
            return k
    B["n"] += 1
    B["blk"][B["n"]] = b
    return B["n"]


def paras_out(blocks):
    out = []
    for p in bf_edit.blocks_to_paras(blocks):
        d = {"st": p.style, "runs": [[t, f] for t, f in p.runs]}
        for k, v in (("al", p.align), ("in", p.indent), ("sp", p.space), ("lb", p.label), ("bu", p.bullet), ("de", p.depth),
                     ("note", p.note), ("pb", p.page_before), ("g", p.group if p.style == "verse" else None)):
            if v not in ("", 0, None, False) or (k == "g" and v is not None):
                d[k] = v
        if p.style in ("image", "scene"):
            d["k"] = keep_block(p.block)
        if p.style == "image":
            d["pic"] = pic_info(p.block)
        out.append(d)
    return out


def paras_in(data):
    paras = []
    for d in data:
        paras.append(bf_edit.Para(d["st"], [(t, dict(f)) for t, f in d.get("runs", [])], d.get("al", ""), int(d.get("in", 0)), int(d.get("sp", 0)),
                                  d.get("lb", ""), d.get("bu", None if d["st"] == "item" else ""), int(d.get("de", 0)), d.get("g"),
                                  B["blk"].get(d.get("k")), d.get("note", ""), bool(d.get("pb"))))
    return bf_edit.paras_to_blocks(paras)


def edit_get(given, where):
    """A chapter ({"i": n}) or a front / back page ({"key": name}) for the editor."""
    s, b, w = full(given), need(), json.loads(where)
    if "i" in w:
        c = b.chapters[w["i"]]
        return json.dumps({"title": c.title or "", "label": c.label or "", "paras": paras_out(c.blocks), "edited": False})
    b2 = copy.copy(b)
    bf_core.apply_info(b2, s)
    k = w["key"]
    return json.dumps({"title": bf_matter.section_heading(b2, s, k) if bf_matter.SECTIONS[k][2] is not None else None, "label": "",
                       "paras": paras_out(bf_matter.section_blocks(b2, s, k) or []), "edited": bf_matter.is_edited(b, k)})


def edit_set(given, where, data, first=True):
    """Keep what the editor holds. first: the first change since the chapter was opened (one step for Undo)."""
    s, b, w, d = full(given), need(), json.loads(where), json.loads(data)
    if first:
        snap()
    else:
        touched()
    changed = {}
    if "i" in w:
        c = b.chapters[w["i"]]
        c.title = " ".join((d.get("title") or "").split())
        c.blocks = paras_in(d["paras"])
        return result(s, settings=changed)
    k, blocks = w["key"], paras_in(d["paras"])
    if d.get("text", True):
        bf_matter.set_override(b, k, blocks)
        b2 = copy.copy(b)
        bf_core.apply_info(b2, s)
        if k == "title":                             # (as in the app: the words belong to Book Details)
            for kind, fld in bf_matter.TITLE_LINES:
                x = next((x for x in blocks if x.kind == kind), None)
                words = " ".join(plain(x.text or "").split()) if x is not None else ""
                if words and words != (getattr(b2, fld) or "").strip():
                    changed[fld] = words
        elif k == "bookplate":
            x = next((x for x in blocks if x.kind == "plate"), None)
            words = " ".join(plain(x.text or "").split()) if x is not None else ""
            if words and words != s["bookplate_text"].strip():
                changed["bookplate_text"] = words
        elif k in ("dedication", "note", "blurb"):
            changed["note_text" if k == "note" else k] = bf_matter.plain_text(blocks)
    if d.get("title") is not None:
        if k == "note":
            changed["note_title"] = d["title"]
        elif k == "contents":
            changed["toc_title"] = d["title"]
        elif bf_matter.SECTIONS[k][2] is not None and d["title"] != bf_matter.section_heading(b, s, k):
            bf_matter.set_heading(b, k, d["title"])
    if B["undo"]:
        for x, v in changed.items():
            if s[x] != v:
                B["undo"][-1][1].setdefault(x, s[x])
    s.update(changed)
    return result(s, settings=changed)


def edit_auto(given, key):
    s, b = full(given), need()
    snap()
    bf_matter.clear(b, key)
    if key == "contents":
        b.toc = []
    return result(s)


def find(given, a):
    """Find (and replace) in every chapter: the places, or how many were replaced."""
    s, b, a = full(given), need(), json.loads(a)
    flags = 0 if a.get("case") else re.I
    pat = re.escape(a["find"])
    if a.get("word"):
        pat = r"(?<!\w)" + pat + r"(?!\w)"
    rx = re.compile(pat, flags)
    if a.get("replace") is None:
        out, n = [], 0
        for i, c in enumerate(b.chapters):
            for j, x in enumerate(c.blocks):
                for t in ([x.text] if x.text else []) + list(x.lines or []):
                    p = plain(t)
                    for m in rx.finditer(p):
                        n += 1
                        if len(out) < 300:
                            out.append({"i": i, "at": j, "before": p[max(0, m.start() - 30):m.start()], "hit": m.group(0),
                                        "after": p[m.end():m.end() + 40]})
        return json.dumps({"n": n, "list": out})
    n = 0
    snap()
    only = a.get("only")
    for i, c in enumerate(b.chapters):
        if only is not None and i != only:
            continue
        new, hit = [], False
        for p in bf_edit.blocks_to_paras(c.blocks):
            if p.style not in ("image", "scene"):
                text = "".join(t for t, _f in p.runs)
                hits = [m for m in rx.finditer(text) if bf_edit.BR not in m.group(0)]
                if hits:
                    hit, n = True, n + len(hits)
                    p.runs = swap_in_runs(p.runs, hits, a["replace"])
            new.append(p)
        if hit:
            c.blocks = bf_edit.paras_to_blocks(new)
    if not n:
        B["undo"].pop()
    return result(s, n=n)


def swap_in_runs(runs, hits, new):
    """The new words take the look of the first letter they replace."""
    out, at, h = [], 0, list(hits)
    for t, f in runs:
        end, i, buf = at + len(t), at, ""
        while h and h[0].start() < end:
            m = h[0]
            buf += t[i - at:max(0, m.start() - at)] if m.start() > i else ""
            if m.start() >= at:
                buf += new
            i = min(end, m.end())
            if m.end() > end:
                break
            h.pop(0)
        buf += t[i - at:]
        out.append((buf, f))
        at = end
    return bf_edit.merge(out)


# ---------------------------------------------------------------------------------------------------- pictures
def pic_info(b):
    try:
        size = bf_pictures.size(b.image)
    except Exception:
        size = (0, 0)
    return {"name": b.image_name or "", "place": b.img_place or "", "width": b.img_width or 0, "align": b.align or "", "look": b.look or {},
            "size": size, "label": bf_edit.picture_label(b)}


def pic_add(name, data):
    """A picture file from the page: kept ready, its number given back."""
    data = data.to_py() if hasattr(data, "to_py") else data
    good, name = bf_pictures.normalise(bytes(data), os.path.basename(name))
    b = Block("image", image=good, image_name=name)
    k = keep_block(b)
    return json.dumps({"k": k, "pic": pic_info(b)})


def pic_set(k, a):
    """Another way of placing a picture, its size, its looks: a new block in the old one's place (blocks are never changed in place)."""
    a, b = json.loads(a), B["blk"][int(k)]
    look = {x: v for x, v in (a.get("look") or {}).items() if v not in ("", None, 0, False)} or None
    new = dataclasses.replace(b, img_place=a.get("place", b.img_place), img_width=int(a.get("width") or 0), align=a.get("align", ""),
                                      look=bf_pictures.clean_look(look, a.get("place", b.img_place)) if look else None)
    return json.dumps({"k": keep_block(new), "pic": pic_info(new)})


def pic_replace(k, name, data):
    good, name = bf_pictures.normalise(bytes(data.to_py() if hasattr(data, "to_py") else data), os.path.basename(name))
    new = dataclasses.replace(B["blk"][int(k)], image=good, image_name=name)
    return json.dumps({"k": keep_block(new), "pic": pic_info(new)})


def pic_sample(given, k, width=520):
    """How the picture looks with its edges and looks (as the book prints it), as a PNG."""
    b = B["blk"][int(k)]
    data = b.image
    try:
        got = bf_pictures.finish(b)
        data = got if isinstance(got, bytes) else getattr(got, "data", None) or (got[0] if isinstance(got, tuple) else data)
    except Exception:
        pass
    im = bf_pictures.thumbnail(data, int(width), int(width) * 2)
    f = io.BytesIO()
    im.convert("RGBA").save(f, "PNG", compress_level=1)
    return f.getvalue()


def pic_bytes(k, width=0):
    b = B["blk"][int(k)]
    if not width:
        return b.image
    im = bf_pictures.thumbnail(b.image, int(width), int(width) * 2)
    if im is None:                                       # (a kind of picture that can't be printed, as an SVG drawing)
        return b""
    f = io.BytesIO()
    im.convert("RGBA").save(f, "PNG", compress_level=1)
    return f.getvalue()


# ---------------------------------------------------------------------------------------------------- files from the page
def put(kind, name, data):
    """A font, a cover picture or a page-number picture from the page. Gives back what the page needs to know."""
    data = bytes(data.to_py() if hasattr(data, "to_py") else data)
    name = re.sub(r"[\\/:]", "_", os.path.basename(name))
    if kind == "font":
        os.makedirs(FONTS, exist_ok=True)
        p = os.path.join(FONTS, name)
        with open(p, "wb") as f:
            f.write(data)
        try:
            faces = bf_fonts.read_faces(p)
        except Exception:
            faces = []
        if not faces:
            os.remove(p)
            raise ValueError(f"“{name}” isn't a font BookForge can use.")
        bf_fonts.set_user_fonts_dir(FONTS)
        bf_fonts.scan_installed(True)
        B["typeset"] = None
        return json.dumps(families())
    if kind in ("front", "back"):
        d = os.path.join(ART, kind)
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        p = os.path.join(d, name)
        with open(p, "wb") as f:
            f.write(data)
        bf_pictures.read_picture(p)                   # (says so when it isn't a picture)
        touched()
        return json.dumps(p)
    d = DIGITS if kind == "digits" else GLYPHS
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, name), "wb") as f:
        f.write(data)
    B["typeset"] = None
    return json.dumps({"dir": d, "files": sorted(os.listdir(d))})


def clear_folder(kind):
    shutil.rmtree(DIGITS if kind == "digits" else GLYPHS, ignore_errors=True)
    return "{}"


def art(given, which, width=360):
    s, b = full(given), B["book"]
    data = bf_pictures.cover_art(b, s, which)
    if not data:
        return b""
    im = bf_pictures.thumbnail(data, int(width), int(width) * 2)
    f = io.BytesIO()
    im.convert("RGBA").save(f, "PNG", compress_level=1)
    return f.getvalue()


# ---------------------------------------------------------------------------------------------------- projects
def project_save(given, yours):
    s, b = full(given), need()
    for w in ("front", "back"):
        p = s[f"cover_{w}_image"].strip()
        if not p:
            setattr(b, f"cover_{w}", None)
        elif os.path.isfile(p):
            try:
                setattr(b, f"cover_{w}", bf_pictures.read_picture(p)[0])
            except ValueError:
                pass
    if s["pn_numerals"] == bf_folio.DIGIT_IMAGES:
        c = bf_folio.digit_copies(s["pn_digits_dir"].strip())
        if c:
            b.pn_digits = c
    yours = json.loads(yours)
    if yours or b.forge:
        b.forge = dict(b.forge or {}, yours=sorted(yours))
        b.forge.pop("undo", None)
    keep = {k: v for k, v in s.items() if k not in ("out_dir", "open_when_done", "check_updates", "ocr_path", "fonts_dir", "custom_font_path",
                                                    "dark_mode", "custom_fonts")}
    keep.update(source_mode="file", source_path=(B["src"] or {}).get("name", "") or "")
    os.makedirs("/tmp/project", exist_ok=True)
    p = "/tmp/project/x.bookforge"
    bf_edit.save_project(p, b, keep, bf_core.APP_VERSION)
    with open(p, "rb") as f:
        data = f.read()
    os.remove(p)
    return data


def project_open(data):
    data = bytes(data.to_py() if hasattr(data, "to_py") else data)
    os.makedirs("/tmp/project", exist_ok=True)
    p = "/tmp/project/in.bookforge"
    with open(p, "wb") as f:
        f.write(data)
    book, st = bf_edit.load_project(p)
    os.remove(p)
    new_book(book, None)
    d = {k: v for k, v in ALL.items() if not isinstance(v, list)}
    d.update({k: v for k, v in st.items() if (k in d or k in TEXTS) and k not in ("dark_mode",)})
    bf_fonts.migrate(d)
    if getattr(book, "fixed_pdf", "") and not os.path.isfile(book.fixed_pdf):
        raise ValueError("this project prints a PDF's own pages, and the PDF isn't inside the project. Open the PDF itself here instead")
    s = full(d)
    missing = [d[k] for k in ("font_family", "heading_font", "dropcap_font") if d.get(k) and not d[k].startswith("Same as") and
               d[k] not in bf_fonts.BUILTIN and d[k] not in bf_fonts.list_families()]
    return result(s, settings=d, yours=(book.forge or {}).get("yours") or [], missing=sorted(set(missing)))


# ---------------------------------------------------------------------------------------------------- making the pages
_typeset = bf_build.typeset
_KEYS_AFTER = tuple(bf_impose.IMPOSE_DEFAULTS) + ("_kit", "fmt_pdf", "fmt_impose", "fmt_cover", "fmt_epub", "fmt_docx", "fmt_html", "fmt_txt", "paper",
                                                  "paper_thickness", "paper_thickness_unit", "spine_width", "blurb", "_anchors")
_NOTED = ("_chapter_pages", "_toc_labels", "_empty_pages", "_planned_blanks", "_contents_fit", "_folio_notes", "_folio_infos", "_flow_rec",
          "_page_anchors", "_change_status", "_page_info")


def typeset(book, s, path, log=print, progress=None):
    """The preview's pages are the files' pages: when nothing changed since, they aren't made a second time."""
    key = json.dumps([B["rev"], {k: v for k, v in sorted(s.items()) if k not in _KEYS_AFTER}], default=str)
    t = B["typeset"]
    if t and t["key"] == key and t["book"] is B["book"]:
        with open(path, "wb") as f:
            f.write(t["pdf"])
        for k, v in t["noted"].items():
            setattr(book, k, v)
        for line in t["log"]:
            log(line)
        s.update(t["set"])
        return t["n"]
    lines, before = [], dict(s)

    def both(*a):
        lines.append(" ".join(map(str, a)))
        log(lines[-1])
    n = _typeset(book, s, path, both, progress)
    with open(path, "rb") as f:
        pdf = f.read()
    B["typeset"] = {"key": key, "book": B["book"], "pdf": pdf, "n": n, "log": lines, "set": {k: v for k, v in s.items() if before.get(k) != v},
                    "noted": {k: getattr(book, k) for k in _NOTED if hasattr(book, k)}}
    return n


bf_build.typeset = typeset


class Told(bf_pdf.Progress):
    def __init__(self):
        super().__init__(report=lambda t: say(f"Making the pages: {t}..."))


def ready(given):
    """The book with your details, as it is printed (the read book itself stays as it was read)."""
    s, b = full(given), need()
    b2 = copy.copy(b)
    bf_core.apply_info(b2, s)
    return s, b2


def close_docs():
    for d in B["docs"].values():
        d.close()
    B["docs"] = {}


def preview(given):
    """The book's pages, printing sheets and cover exactly as they will be made."""
    import pypdfium2
    s, b = ready(given)
    B["key_now"] = preview_key(s, b)
    folded = s["fmt_impose"]
    s["fmt_impose"] = True
    log, t = [], time.time()
    r = bf_build.build_preview(b, s, tell(log), Told())
    if r["cover"] and not folded:                        # (no printing sheets are made: the cover fits the pages themselves)
        bf_build.build_cover(b, dict(s, fmt_impose=False), r["cover"], r["pages"])
    close_docs()
    files = {"print": r["pdf"], "sheets": r["sheets"][0] if r["sheets"] else "", "cover": r["cover"] or ""}
    if len(r["sheets"]) > 1:                              # (a one-sided printer: the fronts' file, then the backs' file)
        from pypdf import PdfWriter
        w = PdfWriter()
        for p in r["sheets"]:
            w.append(p)
        files["sheets"] = os.path.join(r["dir"], "both.pdf")
        w.write(files["sheets"])
    B["docs"] = {k: pypdfium2.PdfDocument(open(p, "rb").read()) for k, p in files.items() if p}
    count = {k: len(B["docs"][k]) if k in B["docs"] else 0 for k in files}
    B["prev"] = B["last"]
    kept = f"/tmp/pages-{B['rev']}-{int(time.time() * 1000)}.pdf"      # (Single pages in the page designer shows these pages)
    for old in glob.glob("/tmp/pages-*.pdf"):
        os.remove(old)
    shutil.copy(files["print"], kept)
    B["last"] = dict({k: r.get(k) for k in ("toc_labels", "contents_fit", "empty_pages", "flow", "anchors", "changes", "page_info",
                                            "chapter_pages", "pages")}, rev=B["rev"], settings=B.pop("key_now", ""), pdf=kept)
    shutil.rmtree(r["dir"], ignore_errors=True)
    n = r["pages"]
    sides = count["sheets"]
    out = {"count": count, "sheets": sides // 2 if r["duplex"] is False else (sides + 1) // 2, "log": log, "duplex": bool(r["duplex"]),
           "spine": round(bf_export.estimated_spine(s, n), 2) if n else 0, "chapter_pages": chapter_pages(r),
           "toc_labels": r["toc_labels"], "seconds": round(time.time() - t, 1), "rev": B["rev"]}
    out["log"] = [[x, T(x)] for x in log]
    out["numbers"] = " · ".join(T(x) for x in bf_flow.numbers_parts(bf_flow.numbers(r["flow"], s))) if r.get("flow") else T(f"{n} pages")
    return json.dumps(out, default=str)


def chapter_pages(r):
    out = []
    for x in r.get("chapter_pages") or []:
        try:
            out.append([x[0], x[1]] if isinstance(x, (list, tuple)) else x)
        except Exception:
            pass
    return out


FLOW_NAMES = {"body_size": "Body size", "line_spacing": "Line spacing", "margin_top": "Top margin", "margin_bottom": "Bottom margin",
              "margin_inner": "Inside margin", "margin_outer": "Outside margin", "page_size": "Book page size", "font_family": "Body text font",
              "chapter_start": "Each chapter starts on", "imp_layout": "Layout"}


def flow_prefs():
    """The flow checks that are on, and their numbers (as chosen on the page; kept in the browser)."""
    std, p = bf_flow.standard_prefs(), B.get("flow_prefs") or {}
    return {"on": dict(std["on"], **{k: bool(v) for k, v in (p.get("on") or {}).items() if k in std["on"]}),
            "th": dict(std["th"], **{k: max(1, min(100, int(v))) for k, v in (p.get("th") or {}).items() if k in std["th"]})}


def flow(prefs=None):
    """Book flow: what the last preview found, as the app's window of that name shows it."""
    if prefs is not None:
        B["flow_prefs"] = json.loads(prefs)
    now, was, p = B["last"] or {}, B["prev"] or {}, flow_prefs()
    out = {"all": [[k, T(v[0]), p["on"][k], p["th"].get(k), T(v[2])] for k, v in bf_flow.CHECKS.items()], "strip": [], "checks": []}
    if not now.get("flow"):
        return json.dumps(out)
    rec, st = now["flow"], json.loads(now["settings"])
    checks, nums = bf_flow.report(rec, st, p), bf_flow.numbers(rec, st)
    since = T(bf_flow.changes_text(was.get("flow"), rec, json.loads(was["settings"]) if was.get("settings") else None, st, {k: T(v) for k, v in FLOW_NAMES.items()}) or "")
    flagged = {x for c in checks if not c["info"] for x in c["pages"]}
    chapters, blank, ends, at = {x: i + 1 for i, x in enumerate(rec["chapters"])}, set(rec["planned"]) | set(rec["userblank"]), set(), 0
    for sheets in nums.get("plan") or []:
        at += sheets * (nums.get("unit") or 0)
        ends.add(at)
    out.update(numbers=" · ".join(T(x) for x in bf_flow.numbers_parts(nums)), pads=nums.get("blanks") or 0,
               since=T("Since the last preview: {0}.").format(since) if since else "",
               checks=[{"name": T(bf_flow.CHECKS[c["key"]][0]), "text": T(c["text"]) + ((" " + T(c["fix"])) if c["fix"] else ""), "info": bool(c["info"]), "pages": list(c["pages"])}
                       for c in checks],
               strip=[{k: v for k, v in (("c", chapters.get(x)), ("b", x in blank), ("f", x in rec["fullpage"]), ("w", x in flagged), ("e", x in ends)) if v}
                      for x in range(1, rec["pages"] + 1)])
    return json.dumps(out)


def picture(which, i, width):
    """One page of the preview as a PNG (bytes)."""
    page = B["docs"][which][int(i)]
    w, _h = page.get_size()
    im = page.render(scale=float(width) / w).to_pil().convert("RGB")
    f = io.BytesIO()
    im.save(f, "PNG", compress_level=1)
    return f.getvalue()


NAMES = {"fmt_pdf": "Print PDF", "fmt_impose": "Sheets PDF", "fmt_cover": "Cover PDF", "fmt_epub": "EPUB e-book", "fmt_docx": "Word document",
         "fmt_html": "Web page", "fmt_txt": "Plain text", "guide": "How to print and fold it", "test": "Printer test sheet", "notes": "Printing notes"}


def make(given, kit=False):
    """The ticked files, made and checked the way the app does it. kit: also the folding guide and the printer test sheet. Gives back their names
    and sizes."""
    s, b = ready(given)
    s["_kit"] = bool(kit)
    log, t = [], time.time()
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    folder, made, _notes = bf_build.run_build(b, s, tell(log), Told())
    B["files"] = {}
    out = []
    for r, _d, fs in os.walk(folder):
        for f in sorted(fs):
            p = os.path.join(r, f)
            n = os.path.relpath(p, folder)
            kind = ("guide" if f == bf_build.KIT_FILES[0] else "test" if f == bf_build.KIT_FILES[1] else "notes" if f.startswith("READ ME") else "fmt_cover" if f.endswith(" - Cover.pdf") else "fmt_pdf" if f.endswith(" - Print.pdf")
                    else "fmt_impose" if f.endswith(".pdf") else "fmt_" + f.rsplit(".", 1)[-1].lower())
            B["files"][n] = p
            out.append({"name": n, "kind": kind, "what": NAMES.get(kind, ""), "size": os.path.getsize(p)})
    order = list(NAMES)
    out.sort(key=lambda x: (order.index(x["kind"]) if x["kind"] in order else 99, x["name"]))
    note = next((B["files"][x["name"]] for x in out if x["kind"] == "notes"), None)
    text = open(note, encoding="utf-8-sig").read() if note else ""
    return json.dumps({"files": out, "notes": how_to(text), "log": log, "seconds": round(time.time() - t, 1), "folder": os.path.basename(folder)})


def how_to(notes):
    return notes


def file(name):
    with open(B["files"][name], "rb") as f:
        return f.read()


def all_files():
    f = io.BytesIO()
    with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        for n, p in B["files"].items():
            z.write(p, n)
    return f.getvalue()


# ---------------------------------------------------------------------------------------------------- fonts for the page
def font_file(name, style):
    """A font's file, so the Book Editor shows the text in it (empty when there is none)."""
    try:
        f = (bf_fonts.included_files(name) if name in bf_fonts.INCLUDED else bf_fonts.family_files(name, full({}))).get(style)
        path = f[0] if isinstance(f, (tuple, list)) else f
        if path and os.path.isfile(path):
            with open(path, "rb") as fh:
                return fh.read()
    except Exception:
        pass
    return b""


# ---------------------------------------------------------------------------------------------------- Forgemaster
def forge_context(s, yours, binding=None):
    b, last = B["book"], dict(B["last"] or {})
    last["fresh"] = bool(last) and last.get("rev") == B["rev"] and last.get("settings") == preview_key(s, b)
    st = b.forge if isinstance(b.forge, dict) else {}
    return bf_forge.Context(s, b, last, set(yours), binding=binding or (st.get("answers") or {}).get("binding"), flow_prefs=flow_prefs(), spell_ok=set(st.get("words") or []))


def preview_key(s, b):
    s2 = dict(s)
    s2["fmt_impose"] = True
    return json.dumps({k: v for k, v in sorted(s2.items()) if not k.startswith("_")}, default=str)


def forge_list(s, yours):
    b = need()
    ctx = forge_context(s, yours)
    st = b.forge if isinstance(b.forge, dict) else {}
    items = bf_forge.check(ctx, set(st.get("ignored") or []) | {"fonts_dir"})       # (the page has no fonts folder of its own to miss)
    B["items"] = {it.id: it for it in items}
    out = []
    for it in items:
        d = {"id": it.id, "step": it.step, "level": it.level, "what": T(it.what), "why": T(it.why), "where": T(it.where), "keys": list(it.keys),
             "fix": T(it.fix) if it.changes else "", "advice": T(it.advice), "pages": list(it.pages), "fixable": it.fixable(),
             "locked": [T(bf_forge.label(k)) for k in it.locked], "locked_keys": list(it.locked), "risk": [T(x) for x in it.risk]}
        if it.changes and it.also:
            d["sets"] = [[T(bf_forge.label(c.key)), T(bf_forge.shown(c.before)), T(bf_forge.shown(c.after))] for c in it.changes if c.kind == "setting"]
        out.append(d)
    return {"items": out, "fresh": ctx.fresh() if callable(getattr(ctx, "fresh", None)) else bool(ctx.last.get("fresh")),
            "ignored": len(st.get("ignored") or []), "can_undo": bool(st.get("undo")), "made": len((st.get("undo") or {}).get("made") or [])}


def forge(given, yours, what="", arg="null"):
    """Forgemaster's list, after doing what the page asks: fix, round (one round of Run Forgemaster), ignore, unignore, undo, words."""
    s, b, yours, arg = full(given), need(), json.loads(yours), json.loads(arg)
    if not isinstance(b.forge, dict):
        b.forge = {}
    st, out = b.forge, {}
    if what in ("fix", "round"):
        if what == "round" and arg.get("first") or not st.get("undo"):
            st["undo"] = {"settings": dict(s), "changes": copy.deepcopy(bf_design.changes_of(b)), "made": []}
        if what == "fix":
            items = [B["items"][i] for i in arg if i in B["items"]]
        else:
            items = forge_round(s, yours, arg)
        made, new, reread = forge_apply(s, b, [c for it in items for c in it.changes], yours)
        st["undo"]["made"].extend(made)
        s.update(new)
        out = {"settings": new, "reread": reread, "changed": len(made), "made": [describe(c) for c in made]}
    elif what == "finish":                              # (Finish my book: the recommended settings for the answers; the page then runs the rounds)
        ch, _locked = bf_forge.profile_changes(forge_context(s, yours, arg["bind"]), arg["kind"], arg["bind"], arg["printer"], arg["paper"])
        st["answers"] = {"kind": arg["kind"], "binding": arg["bind"], "printer": arg["printer"], "paper": arg["paper"]}
        st["undo"] = {"settings": dict(s), "changes": copy.deepcopy(bf_design.changes_of(b)), "made": []}
        made, new, reread = forge_apply(s, b, ch, yours)
        st["undo"]["made"].extend(made)
        s.update(new)
        out = {"settings": new, "reread": reread, "changed": len(made), "made": [describe(c) for c in made]}
    elif what == "fit":                                 # (Make it fit: the settings found)
        st["undo"] = {"settings": dict(s), "changes": copy.deepcopy(bf_design.changes_of(b)), "made": []}
        made, new, _r = forge_apply(s, b, [bf_forge.Change("setting", k, s.get(k), v) for k, v in arg.items()], ())
        st["undo"]["made"].extend(made)
        s.update(new)
        out = {"settings": new, "reread": False, "changed": len(made), "made": [describe(c) for c in made]}
    elif what == "ignore":
        st["ignored"] = sorted(set(st.get("ignored") or []) | {arg})
    elif what == "unignore":
        st["ignored"] = []
    elif what == "words":
        st["words"] = sorted(set(st.get("words") or []) | {w.lower() for w in arg})
    elif what == "undo" and st.get("undo"):
        u = st.pop("undo")
        new = {k: v for k, v in u["settings"].items() if s.get(k) != v and k in s}
        put_changes(b, copy.deepcopy(u["changes"]))
        s.update(new)
        out = {"settings": new, "reread": any(k in PARSE for k in new), "changed": len(new)}
    return json.dumps(dict(forge_list(s, yours), **out, book=shown(s)), default=str)


def forge_finish(given, yours, a="null"):
    """Finish my book: the four questions with their choices, and what the answers (a) change. a = null: the answers BookForge guesses."""
    s, a = full(given), json.loads(a)
    ctx = forge_context(s, json.loads(yours))
    if not a:
        a = dict(zip(("kind", "bind", "printer", "paper"), bf_forge.guess_answers(ctx)))
    if a["paper"] not in bf_core.PAPERS:
        a["paper"] = list(bf_core.PAPERS)[0]
    ch, locked = bf_forge.profile_changes(forge_context(s, json.loads(yours), a["bind"]), a["kind"], a["bind"], a["printer"], a["paper"])
    return json.dumps({"answers": a, "kind": bf_forge.KINDS, "bind": bf_forge.BINDINGS, "printer": bf_forge.PRINTERS, "paper": [[p, p] for p in bf_core.PAPERS],
                       "changes": [[T(bf_forge.label(c.key)), T(bf_forge.shown(c.before)), T(bf_forge.shown(c.after))] for c in ch],
                       "locked": [T(bf_forge.label(k)) for k in locked]})


def forge_fit(given, yours, goal, n):
    """Make it fit: the least change that reaches the goal, found with real previews of a copy of the book (the app's own search)."""
    import web_design  # noqa: F401  (the window's toolkit, stood in for)
    import bf_ui_forge
    s, best = full(given), {}

    class Told2:
        def put(self, m):
            if m[0] == "done":
                best["is"] = m[1]
            else:
                say(m[1])
    cached, B["typeset"] = B["typeset"], None
    bf_ui_forge.fit_search(copy.deepcopy(need()), s, forge_context(s, json.loads(yours)), goal, float(n), Told2())
    B["typeset"] = cached
    got = best.get("is")
    return json.dumps({"lines": bf_ui_forge.fit_lines(got, goal, n), "changes": (got or {}).get("changes") or {}})


def checklist(given):
    """The print checklist: how to print, fold and bind this book, from its own settings."""
    s, b = full(given), need()
    return json.dumps([T(x) for x in bf_forge.checklist(s, (B["last"] or {}).get("pages") or 0, b)])


def terms():
    """The bookbinding terms explained (the app's Help)."""
    import web_design  # noqa: F401
    import bf_help
    return json.dumps(sorted(([T(t["title"]), T(t["short"]), T(t["more"]), T(t["where"])] for t in bf_help.TERMS), key=lambda x: x[0].casefold()))


def describe(c):
    if c["kind"] == "setting":
        return [T(bf_forge.label(c["key"])), T(bf_forge.shown(c["before"])), T(bf_forge.shown(c["after"]))]
    if c["kind"] == "page":
        return [T("Page {0}").format(c["key"]), "", "a line longer or shorter"]
    return [{"reread": "The source was read again", "unpage": "Page fixes that were no longer needed"}.get(c["kind"], c["kind"]), "", ""]


def forge_round(s, yours, arg):
    """What one round of Run Forgemaster fixes (the same choice as the app's window makes)."""
    applied, lv = arg.get("applied") or {}, {x: i for i, x in enumerate(bf_forge.LEVELS)}
    st = B["book"].forge
    items = bf_forge.check(forge_context(s, yours), set(st.get("ignored") or []))
    taken, now = {}, []
    for it in sorted(items, key=lambda x: lv.get(x.level, 9)):
        sets = {c.key: c.after for c in it.changes if c.kind == "setting"}
        if it.level == "note" or not it.fixable() or any(k in applied and applied[k] != v for k, v in sets.items()) or \
                any(k in taken and taken[k] != v for k, v in sets.items()):
            continue
        taken.update(sets)
        now.append(it)
    return now


def put_changes(b, changes):
    d = dict(b.designs or {})
    if changes:
        d["changes"] = changes
    else:
        d.pop("changes", None)
    if d != (b.designs or {}):
        b.designs = d
        touched()


def forge_apply(s, b, changes, yours):
    made, new, reread, pages, drop = [], {}, False, [], []
    for c in changes:
        if c.kind == "setting":
            if s.get(c.key) == c.after or c.key in yours:
                continue
            made.append({"kind": "setting", "key": c.key, "before": s.get(c.key), "after": c.after})
            new[c.key] = c.after
        elif c.kind == "page":
            pages.append(c)
        elif c.kind == "unpage":
            drop.extend((c.data or {}).get("ids") or [])
        elif c.kind == "reread":
            reread = True
    if pages or drop:
        have = bf_design.changes_of(b)
        gone = [x["id"] for x in have if x.get("id") in drop and bf_forge.own_flow_fix(x)]
        put_changes(b, [x for x in have if x.get("id") not in gone] + [copy.deepcopy(c.data) for c in pages])
        if gone:
            made.append({"kind": "unpage", "key": "flow", "data": {"ids": gone}})
        made += [{"kind": "page", "key": c.key, "data": copy.deepcopy(c.data)} for c in pages]
    if reread:
        made.append({"kind": "reread", "key": "source"})
    return made, new, reread


def spelling(given):
    """The words of an English book that aren't in BookForge's English word list."""
    import bf_spell
    b = need()
    st = b.forge if isinstance(b.forge, dict) else {}
    if not bf_spell.available((b.language or "en").split("-")[0]):
        return json.dumps({"no": True, "words": []})
    got = bf_spell.unknown_words(b, "en", set(st.get("words") or []))
    return json.dumps({"words": [{"word": w, "count": e["count"], "where": [[x[0], x[1], x[2]] for x in e["where"]]}
                                 for w, e in sorted(got.items(), key=lambda x: -x[1]["count"])]})


# ---------------------------------------------------------------------------------------------------- the page designer (web_design.py)
def design_use(given, key, want):
    """Automatic or Designed for the title, contents, chapter title or odd and even pages (key "page_odd" stands for both)."""
    s, b = full(given), need()
    snap()
    d = dict(b.designs or {})
    d[key] = dict(bf_design.clone(bf_design.get(b, key)), use=bool(want))
    b.designs = d
    return result(s)


def design(given, what, a="null", answer=None):
    """The page designer: open {key, tab, page}, one thing done in it, done or cancel. Gives what the page draws."""
    import web_design as wd
    s, b, a = full(given), need(), json.loads(a)
    d, out = B.get("designer"), {}
    wd.SAID.clear()
    wd.ANSWERS[:] = [] if answer is None else [bool(answer)]
    try:
        if what == "open":
            app = wd.App(s, b, B["last"], B["rev"], list(bf_fonts.list_families()), preview_key, design_before, flow_prefs)
            d = B["designer"] = wd.Designer(app, a["key"], **({"tab": a.get("tab") or "odd", "page": a.get("page")} if a["key"] == "pages" else {}))
        elif what == "seen":                         # (a preview was made while it is open)
            d.app.s = s
            d.app.see(B["last"], B["rev"])
            d.preview_done()
        elif what in ("done", "cancel"):
            if what == "cancel" and d.changed() and d.undo_stack and not answer:
                raise wd.Ask("Close", "Throw away the changes made in this window?")
            if what == "done":
                d.done()
            B["designer"] = None
            return result(s, closed=True, settings=d.app.new)
        else:
            out["got"] = d.did(what, a)
    except wd.Ask as e:
        return json.dumps({"ask": list(e.args)})
    want, new = d.app.want, d.app.new
    d.app.want, d.app.new = "", {}
    return json.dumps(dict(d.told(), said=wd.SAID[:], want=want, settings=new, **out), default=str)


def design_before(old):
    """Before the designer gives the book something: one step for Undo (old: the margins as they were)."""
    snap()
    B["undo"][-1][1].update(old)
    return B["rev"]


def design_image(height, facing=False):
    return B["designer"].picture(max(200, min(2400, int(height))), facing)


def design_put(kind, name, data, margins=None):
    """A picture or a saved design (.bfdesign) put in: "add" / "replace" / "design"."""
    from bf_pictures import read_picture
    d = B["designer"]
    if kind == "design":
        d.take_design(bytes(data), bool(margins))
    else:
        path = os.path.join("/tmp", os.path.basename(name) or "picture")
        with open(path, "wb") as f:
            f.write(bytes(data))
        try:
            data, n = read_picture(path)
        finally:
            os.remove(path)
        (d.add_picture if kind == "add" else d.put_picture)(data, n or os.path.basename(name))
    return json.dumps(d.told(), default=str)


def design_file():
    return B["designer"].design_bytes()


# ---------------------------------------------------------------------------------------------------- the interface languages
def language(code, texts=""):
    """The page and the engine in another interface language: the app's own translations (more/lang-CODE.json, made by build_site.py). Gives
    {English: translation} for the page's own words."""
    if texts:
        d, m = json.loads(texts), bf_i18n._MODULES[code]
        m.STRINGS.update(d["strings"])
        m.TEMPLATES.update(d["templates"])
        m.OWN = d["own"]
        m.STRINGS.update({bf_i18n.msg_id(k): v for k, v in d["own"].items()})
    bf_i18n.set_language(code)
    if code == "en":
        return "{}"
    m, en = bf_i18n._MODULES[code], bf_i18n._en_mod
    out = {en.TEMPLATES[k]: v for k, v in m.TEMPLATES.items() if k in en.TEMPLATES and v}
    out.update({en.STRINGS[k]: v for k, v in m.STRINGS.items() if k in en.STRINGS and v})
    out.update(getattr(m, "OWN", {}))
    return json.dumps(out)


def words(text):
    """A message of the engine in the interface language."""
    return json.dumps(T(text))


# ---------------------------------------------------------------------------------------------------- letters the included fonts don't have
# (the page loads them from its own folder "more" when a book needs them; a computer's own fonts, which the app uses, can't be read by a page)
SCRIPT_FONTS = [("Noto Serif", "notoserif-regular.ttf", "notoserif-bold.ttf", "notoserif-italic.ttf", "notoserif-bolditalic.ttf")] + [
    (f"Noto Serif {n}", f"notoserif{n.lower()}-regular.ttf", f"notoserif{n.lower()}-bold.ttf", "", "")
    for n in ("Gurmukhi", "Gujarati", "Tamil", "Telugu", "Kannada", "Malayalam", "Thai")] + [
    (f"Noto Sans {n}", f"notosans{n.lower()}-regular.ttf", "", "", "") for n in ("SC", "TC", "JP", "KR")] + [
    ("Noto Sans Symbols 2", "notosanssymbols2-regular.ttf", "", "", "")]
bf_pdf.FALLBACKS.extend(SCRIPT_FONTS)
for _code, _name in (("ja", "Noto Sans JP"), ("zh-Hans", "Noto Sans SC"), ("zh-Hant", "Noto Sans TC"), ("ko", "Noto Sans KR")):
    bf_pdf.FALLBACK_PREFER[_code] = tuple(bf_pdf.FALLBACK_PREFER.get(_code, ())) + (_name,)
RANGES = (("hebrew", 0x590, 0x5FF), ("arabic", 0x600, 0x6FF), ("arabic", 0x750, 0x77F), ("arabic", 0x8A0, 0x8FF), ("devanagari", 0x900, 0x97F),
          ("bengali", 0x980, 0x9FF), ("gurmukhi", 0xA00, 0xA7F), ("gujarati", 0xA80, 0xAFF), ("tamil", 0xB80, 0xBFF), ("telugu", 0xC00, 0xC7F),
          ("kannada", 0xC80, 0xCFF), ("malayalam", 0xD00, 0xD7F), ("thai", 0xE00, 0xE7F), ("korean", 0x1100, 0x11FF), ("han", 0x2E80, 0x303F),
          ("japanese", 0x3040, 0x30FF), ("korean", 0x3130, 0x318F), ("japanese", 0x31F0, 0x31FF), ("han", 0x3200, 0x9FFF), ("devanagari", 0xA8E0, 0xA8FF),
          ("korean", 0xAC00, 0xD7AF), ("han", 0xF900, 0xFAFF), ("hebrew", 0xFB1D, 0xFB4F), ("arabic", 0xFB50, 0xFDFF), ("arabic", 0xFE70, 0xFEFC),
          ("han", 0xFF00, 0xFFEF), ("han", 0x20000, 0x3134F))


def letters():
    """The letters of the book beyond ASCII: (in its text, in its titles)."""
    b = B["book"]
    if B.get("letters", (None,))[0] != (id(b), B["rev"]):
        body, head = set(), set()
        for c in b.chapters:
            head.update(c.title or "", c.label or "")
            for x in c.blocks:
                body.update(x.text or "", *(x.lines or []))
        for v in (b.title, b.author, b.subtitle, b.credit):
            head.update(v or "")
        for d in (b.designs or {}).values():
            for it in (d.get("items") or []) if isinstance(d, dict) else []:
                body.update(str(it.get("text") or ""))
        B["letters"] = ((id(b), B["rev"]), *({ch for ch in x if ord(ch) > 0xBF and not ch.isspace()} for x in (body, head)))
    return B["letters"][1:]


def scripts(given):
    """The groups of fonts (web/parts.json "fonts") that the book's letters need and that aren't here yet."""
    import bf_emoji
    s, b = full(given), B["book"]
    if b is None or getattr(b, "fixed_pdf", ""):
        return "[]"
    body, head = letters()
    head = head | {ch for k in ("title", "subtitle", "author", "credit", "toc_title", "the_end_text") for ch in str(s.get(k) or "") if ord(ch) > 0xBF}
    body = body | {ch for k in ("dedication", "note_title", "note_text", "blurb", "header_text", "bookplate_text") for ch in str(s.get(k) or "") if ord(ch) > 0xBF}
    have = B.setdefault("have", set())
    try:
        b_font, h_font, _d = bf_pdf.font_roles(bf_fonts.quick(s), lambda *a: None)
    except Exception:
        return "[]"
    loaded = [bf_pdf._cmap(n) for n in B.setdefault("fallback", {}).values()]

    def lacks(ch, font):
        if font in bf_pdf.BUILTIN_NAMES:
            try:
                ch.encode("cp1252")
                return False
            except UnicodeEncodeError:
                pass
        elif ord(ch) in bf_pdf._cmap(font):
            return False
        return not any(ord(ch) in m for m in loaded)
    missing = {ch for ch in body if lacks(ch, b_font[0])} | {ch for ch in head if lacks(ch, h_font[0])}
    lang, out = (b.language or "").lower(), []
    kinds = set()
    for ch in missing:
        n = ord(ch)
        k = next((k for k, a, z in RANGES if a <= n <= z), None)
        kinds.add(k or ("emoji" if n > 0x2190 and bf_emoji.is_emoji(ch) else "symbols" if 0x2100 <= n < 0x2C00 or n >= 0x10000 else "general"))
    if "han" in kinds:
        kinds.discard("han")
        kinds.add("japanese" if lang.startswith("ja") or "japanese" in kinds else "korean" if lang.startswith("ko") or "korean" in kinds else
                  "taiwan" if re.match("zh-(hant|tw|hk)", lang) else "chinese")
        if kinds & {"japanese", "korean"} & have:                  # (a Chinese letter their fonts don't have)
            kinds.add("chinese")
    if kinds & {"general", "emoji"} & have:
        kinds.add("symbols")
    out = sorted(k for k in kinds if k not in have)
    return json.dumps(out)


def script_font(group, name, data):
    """One of those fonts, loaded by the page. It draws the letters the book's font doesn't have, as the computer's own fonts do for the app."""
    os.makedirs("/scripts", exist_ok=True)
    p = os.path.join("/scripts", name)
    with open(p, "wb") as f:
        f.write(bytes(data))
    bf_pdf.font_index()[name] = p
    B.setdefault("have", set()).add(group)
    if group != "emoji" and (name.endswith("-regular.ttf") or name == "dejavusans.ttf"):
        B.setdefault("fallback", {})[name] = bf_pdf._ttf("BFweb_" + name[:-4], p)
    B["typeset"] = None
    return "true"
