"""Forgemaster's checks, fixes and plans (2.5.0; run: python tests/test_forgemaster_250.py).

Checked:
- every setting has a line in its coverage (a check, Finish my book, Make it fit, or why it is left as you set it),
  and the table says what the code does; every setting has a name; every check says which settings it reads;
- each check finds what it is for, and doesn't when it isn't there (a sample of books and settings);
- every fix changes only the settings its check reads, never the words of the book or a box you type into, and
  after the fix the item is gone (checked again with the fix made);
- a setting you set yourself (locked) is never changed: the item says so, and Finish my book leaves it out;
- the same book and settings give the same items, in the same order (no randomness);
- Finish my book's settings are values the boxes offer; Make it fit's tries stay within their limits and never move a
  locked setting; measure / goal_met;
- a flow fix on a designed book: a chapter's last page with a line or two - the page before runs those lines long,
  and the short page is gone when the book is made again (the real engine);
- the print checklist and the printing notes' lines.
- (2.5.0, Robert's report) no fix makes another check find something new without saying so: a fix sets what it
  needs with it (7 pt text on a Letter page: the spacing too), never a setting you set yourself; no empty page when a
  chapter's last paragraph ends within its space after of the bottom (with or without a flow fix); Forgemaster's own
  flow fixes whose page moved can be removed by its fix, anything of yours can't.
"""
import copy
import os
import sys
import tempfile
import zipfile

try:
    sys.stdout.reconfigure(errors="backslashreplace")
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
TMP = tempfile.mkdtemp(prefix="bf_forge260_")
os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")

import bf_core                                                       # noqa: E402
import bf_design as bd                                               # noqa: E402
import bf_forge as fm                                                # noqa: E402
import bf_impose                                                     # noqa: E402
import bf_pdf                                                        # noqa: E402
from bf_build import build_preview                                   # noqa: E402

FAILS = []


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


B, C, K = bf_core.Book, bf_core.Chapter, bf_core.Block
WORDS = ("the quick brown fox jumps over the lazy dog while seven extraordinary bookbinders carefully measure "
         "their margins beside a lamp").split()


def para(n, k=[0]):
    t = " ".join(WORDS[(k[0] + i) % len(WORDS)] for i in range(n))
    k[0] += n
    return K("para", t + ".")


def book_of(n_ch=6, paras=8, title="Lamp Book", first=None):
    chs = [first] if first is not None else []
    chs += [C(f"Lamp {c + 1}", label=f"Chapter {c + 1}", blocks=[para(40 + 13 * i % 70) for i in range(paras)])
            for c in range(n_ch)]
    return B(title=title, author="Ann", chapters=chs)


def settings(**kw):
    s = copy.deepcopy(bf_core.DEFAULTS)
    s.update(open_when_done=False, out_dir="", source_mode="file", source_path="", title="Lamp Book", author="Ann",
             fmt_pdf=True, fmt_impose=False, fmt_cover=False, page_size="Custom", custom_w=5.5, custom_h=8.5,
             margin_inner=0.75, margin_outer=0.6, margin_top=0.7, margin_bottom=0.7, body_size=10.5, toc=True)
    s.update(kw)
    return s


def items(s, book=None, last=None, locked=(), binding=None):
    return fm.check(fm.Context(s, book if book is not None else book_of(), last, locked, binding))


def ids(s, book=None, **kw):
    return {it.id for it in items(s, book, **kw)}


def fixed(s, it):
    """The settings with the item's setting changes made."""
    out = dict(s)
    for c in it.changes:
        if c.kind == "setting":
            out[c.key] = c.after
    return out


# ---------------------------------------------------------------- coverage
print("== coverage ==")
cov = fm.coverage()
keys = set(bf_core.DEFAULTS)
check(set(cov) == keys, f"every setting has a line ({len(keys)}; missing {sorted(keys - set(cov))[:5]}, "
                        f"unknown {sorted(set(cov) - keys)[:5]})")
taste = {k for k, v in cov.items() if v & {"look", "yours", "printer"}}
used = {k for k, v in cov.items() if v & {"check", "finish", "fit"}}
check(not (taste & used), f"a setting left as you set it isn't also checked or changed ({sorted(taste & used)})")
check(all(k in keys for ks in fm.CHECK_KEYS.values() for k in ks), "every check reads real settings")
check(set(fm.LABELS) == keys and all(fm.LABELS[k] for k in keys), "every setting has a name")
check(len(fm.CHECKS) >= 40 and len(used) >= 100, f"{len(fm.CHECKS)} checks; {len(used)} settings checked or set")
check(not (set(fm.APP_SETTINGS) & used), "BookForge's own settings (dark mode, updates) are never touched")

# ---------------------------------------------------------------- the checks find what they are for
print("== the checks ==")
s0 = settings()
base = ids(s0)
check(not base & {"gutter", "body_small", "toc_none", "nothing_to_make", "src_gutenberg", "info_title_file"},
      f"a sensible book: none of the problems ({sorted(base)})")
cases = [
    ("gutter", dict(margin_inner=0.3)),
    ("margin:margin_top", dict(margin_top=0.2)),
    ("body_small", dict(body_size=6.5)),
    ("body_big", dict(body_size=20)),
    ("spacing_tight", dict(line_spacing=1.0)),
    ("spacing_loose", dict(line_spacing=2.4)),
    ("toc_one", "one chapter"),
    ("toc_none", dict(toc=False)),
    ("nothing_to_make", dict(fmt_pdf=False, fmt_impose=False, fmt_cover=False, fmt_epub=False, fmt_docx=False,
                             fmt_html=False, fmt_txt=False)),
    ("info_title_file", dict(title="my_lamp_book.epub")),
    ("info_dedication", dict(dedication="x " * 400)),
    ("info_note", dict(note_text="Some words about the book.", note_title="")),
    ("sig_thick", dict(fmt_impose=True, imp_layout="Folio - 2 pages per side", sig_format="Standard signatures",
                       sig_sheets=12, paper=next(p for p in bf_core.PAPERS if bf_core.paper_thickness_in(
                           dict(bf_core.DEFAULTS, paper=p)) >= 0.0049))),
    ("out_dir", dict(out_dir=os.path.join(TMP, "not", "there"))),
    ("invalid:sig_custom", dict(fmt_impose=True, sig_format="Custom signature sizes", sig_custom="4, x")),
    ("custom_pattern", dict(split_mode="Custom pattern", custom_regex="(")),
    ("font_missing", dict(custom_font_path=os.path.join(TMP, "gone.ttf"))),
    ("digits_dir", dict(pn_numerals="Custom digit images (0-9)", pn_digits_dir="")),
    ("plate_no_title", dict(bookplate="On title page", bookplate_text="Ex libris", title_page=False)),
    ("toc_leader", dict(toc_leader="My own character", toc_leader_char="")),
    ("sub_big", dict(sub_size=30, title_size=20)),
    ("title_small", dict(title_size=8)),
    ("paragraphs", dict(indent=0.0, para_space=0.0)),
    ("runts", dict(avoid_runts=False)),
    ("fold_outside", dict(fmt_impose=True, fold_side="Outside", fold_marks=True)),
    ("justified_gaps", dict(page_size="Custom", custom_w=4.0, custom_h=6.0, margin_inner=0.75, margin_outer=0.6,
                            body_size=12, hyph_lang="Off", align="Justified")),
]
BIG = {"sig_thick": book_of(n_ch=12, paras=24)}            # (a book with more sheets than a signature holds)
for want, kw in cases:
    if kw == "one chapter":
        got = ids(s0, book_of(n_ch=1, paras=4))
    else:
        got = ids(settings(**kw), BIG.get(want))
    check(want in got, f"{want}: found")
gb = book_of(first=C("Header", blocks=[K("para", "The Project Gutenberg eBook of Lamps. This eBook is for the use "
                                                 "of anyone anywhere.")]))
check("src_gutenberg" in ids(settings(strip_gutenberg=False), gb), "src_gutenberg: found")
check("src_gutenberg" not in ids(settings(strip_gutenberg=True), gb), "src_gutenberg: not when the option is on")
cb = book_of(first=C("Contents", blocks=[K("para", "Lamp 1. Lamp 2. Lamp 3.")]))
check("src_contents" in ids(settings(skip_contents=False), cb), "src_contents: the source's contents read as a chapter")
tb = book_of()
for n, c in enumerate(tb.chapters):
    c.title = f"Chapter {n + 1}"
    c.label = ""
check("toc_numbers" in ids(settings(toc_numbers="Number (1.)"), tb), "toc_numbers: numbers twice in the contents")
check("toc_numbers" not in ids(settings(toc_numbers="None"), tb), "toc_numbers: not without the numbers")
gap = book_of(n_ch=5)
for n, c in zip((1, 2, 3, 5, 6), gap.chapters):
    c.title, c.label = f"Chapter {n}", ""
check("chap_numbers" in ids(s0, gap), "chap_numbers: a chapter number skipped")
fr = book_of()
fr.language = "fr"
check("hyph_lang" in ids(settings(hyph_lang="English (US)"), fr), "hyph_lang: English rules for a French book")
it = next(i for i in items(settings(hyph_lang="English (US)"), fr) if i.id == "hyph_lang")
check(it.changes[0].after == "French", "...and the fix hyphenates by French rules")
check("hyph_lang" not in ids(settings(hyph_lang="French"), fr), "hyph_lang: not with French rules")
check("hyph_lang" not in ids(settings(hyph_lang="French"), book_of()),
      "hyph_lang: not for a book whose language isn't known (it says en)")
check({"impose_off", "sewing_off"} <= ids(settings(fmt_impose=False, sewing_marks=False), binding="sewn"),
      "a sewn binding (Finish my book): the printing sheets and sewing marks")
check("impose_off" not in ids(settings(fmt_impose=False)), "...not when the binding isn't known")

# a cover picture of another shape, an EPUB with pictures left out
try:
    from PIL import Image
    pic = os.path.join(TMP, "wide.png")
    Image.new("RGB", (1200, 400), "white").save(pic)
    check("cover_crop" in ids(settings(fmt_cover=True, cover_front_image=pic,
                                       cover_image_fit="Fill the panel (edges may be trimmed)")),
          "cover_crop: a wide picture filling a tall cover")
    check("cover_dpi" in ids(settings(fmt_cover=True, cover_front_image=pic)), "cover_dpi: a small cover picture")
    ep = os.path.join(TMP, "pics.epub")
    with zipfile.ZipFile(ep, "w") as z:
        z.writestr("mimetype", "application/epub+zip")
        z.writestr("OEBPS/images/fig1.png", b"x")
        z.writestr("OEBPS/images/fig2.jpg", b"x")
    check("src_pictures" in ids(settings(source_path=ep, include_images=False)),
          "src_pictures: an EPUB's pictures left out (a note)")
except ImportError:
    pass

# ---------------------------------------------------------------- fixes
print("== fixes ==")
NEVER = {"paste_text", "dedication", "note_text", "blurb", "hyph_words", "source_path", "source_mode", "chapter_words",
         "part_words", "credit", "subtitle", "author"} | set(fm.APP_SETTINGS)
total, bad_keys, bad_never, still = 0, [], [], []
for want, kw in cases + [("sig_thick", None)]:
    if kw is None or kw == "one chapter":
        continue
    s = settings(**kw)
    bk = BIG.get(want) or book_of()
    for it in items(s, bk):
        if not it.changes or it.id != want:
            continue
        total += 1
        ks = {c.key for c in it.changes if c.kind == "setting"}
        # (the settings set with it so it doesn't cause another problem - it.also - are other checks' fixes)
        if not ks - set(it.also) <= set(fm.CHECK_KEYS[it.check]):
            bad_keys.append((it.id, sorted(ks - set(it.also) - set(fm.CHECK_KEYS[it.check]))))
        if not set(it.also) <= {k for v in fm.CHECK_KEYS.values() for k in v}:
            bad_keys.append((it.id, "also", sorted(it.also)))
        if ks & NEVER:
            bad_never.append(it.id)
        if any(c.kind == "reread" for c in it.changes):
            continue
        if it.id in ids(fixed(s, it), bk):
            still.append(it.id)
check(total >= 15, f"{total} fixes tried")
check(not bad_keys, f"a fix changes only the settings its check reads ({bad_keys})")
check(not bad_never, f"a fix never changes the words, a box you type into, or BookForge's own settings ({bad_never})")
check(not still, f"after its fix, the item is gone ({still})")
every = items(settings(margin_inner=0.2, margin_top=0.1, body_size=6, line_spacing=1.0, toc=False, title="a_b.txt",
                       dedication="x " * 400, fmt_impose=True, sig_sheets=12, fold_side="Outside"), gb)
check(all(not ({c.key for c in i.changes if c.kind == "setting"} & NEVER) for i in every),
      f"all {len(every)} items of a book with many problems: no fix touches the words")

# ---------------------------------------------------------------- (Robert, 2026-12-15) a fix causing another problem
print("== a fix doesn't cause another problem ==")
LEVEL_OF = {"must", "should", "could"}
caused, tried, warned = [], 0, 0
for want, kw in cases:
    if kw is None or kw == "one chapter":
        continue
    s = settings(**kw)
    bk = BIG.get(want) or book_of()
    found = {i.id for i in items(s, bk) if i.level in LEVEL_OF}
    for it in items(s, bk):
        if it.id != want or not it.fixable() or any(c.kind == "reread" for c in it.changes):
            continue
        tried += 1
        new = {i.id for i in items(fixed(s, it), bk) if i.level in LEVEL_OF} - found - {"spelling"}
        if new and not it.risk:
            caused.append((it.id, sorted(new)))
        warned += bool(it.risk)
check(tried >= 15, f"{tried} fixes tried on their own")
check(not caused, f"no fix makes another check find something new without saying so ({caused})")
# the case Robert met: 7 pt text on a Letter page - 10 pt made the lines too long, and the spacing too tight
s = settings(page_size="Letter (8.5 x 11 in)", margin_inner=1.16, margin_outer=0.75, margin_top=0.78,
             margin_bottom=0.75, body_size=7.0, line_spacing=1.0)
it = next((i for i in items(s) if i.id == "body_small"), None)
check(it is not None and it.fixable(), "7 pt text on a Letter page: found, with a fix")
if it is not None:
    got = {c.key: c.after for c in it.changes if c.kind == "setting"}
    before = {i.id for i in items(s) if i.level in LEVEL_OF}
    after = {i.id for i in items(fixed(s, it)) if i.level in LEVEL_OF}
    check(len(got) > 1 and it.also, f"...its fix sets more than the text size ({got}, also {it.also})")
    check(not after - before, f"...and with it made, nothing new is found ({sorted(after - before)})")
    check("body_small" not in after, "...and the text isn't too small any more")
    plain = next(i for i in fm.check(fm.Context(s, book_of()), look_ahead=False) if i.id == "body_small")
    check([c.key for c in plain.changes] == ["body_size"], "without look-ahead the fix is the text size alone")
    locked = next(i for i in items(s, locked=("line_spacing",)) if i.id == "body_small")
    check("line_spacing" not in {c.key for c in locked.changes}, "a setting you set yourself isn't set with it")
same = [[(i.id, [(c.key, c.after) for c in i.changes]) for i in items(s)] for _ in range(2)]
check(same[0] == same[1], "the same settings give the same fixes")

# ---------------------------------------------------------------- locks
print("== locks ==")
it = next(i for i in items(settings(margin_inner=0.3), locked={"margin_inner"}) if i.id == "gutter")
check(it.locked == ("margin_inner",) and not it.fixable(), "a locked setting: the item says so and isn't fixable")
ch, locked = fm.profile_changes(fm.Context(settings(), book_of(), None, {"sewing_marks"}, "sewn"), "novel", "sewn",
                                "duplex")
check("sewing_marks" in locked and all(c.key != "sewing_marks" for c in ch),
      "Finish my book leaves a locked setting as it is (and says so)")

# ---------------------------------------------------------------- the same every time
a = [(i.id, i.what, i.fix) for i in every]
b = [(i.id, i.what, i.fix) for i in items(settings(margin_inner=0.2, margin_top=0.1, body_size=6, line_spacing=1.0,
                                                   toc=False, title="a_b.txt", dedication="x " * 400, fmt_impose=True,
                                                   sig_sheets=12, fold_side="Outside"), gb)]
check(a == b, "the same book and settings: the same items in the same order")
steps = [fm.STEPS.index(i.step) for i in every]
check(steps == sorted(steps), "items in the order of the steps")

# ---------------------------------------------------------------- Finish my book
print("== Finish my book ==")
OPTIONS = {"imp_layout": bf_impose.LAYOUT_NAMES, "sig_format": bf_impose.SIG_FORMATS,
           "printer_type": ["Duplex (two-sided printer)", "Single-sided (fronts and backs files)",
                            "Single-sided, backs in reverse order"],
           "align": ["Justified", "Left"], "chapter_start": ["New page", "Right-hand page", "Continuous"],
           "fic_info": ["Leave out", "Add a work info page"], "fic_summary": ["Add a summary page", "Leave out"],
           "verse_style": ["Centered italic", "Indented"], "toc_num_pos": bf_pdf.TOC_NUM_POS,
           "fold_side": bf_impose.FOLD_SIDES, "sewing_where": bf_impose.SEWING_WHERE,
           "imp_scaling": bf_impose.SCALINGS, "hyph_lang": list(bf_pdf.HYPH_LANGS), "paper": list(bf_core.PAPERS)}
bad = []
for kind, _n in fm.KINDS:
    for bind, _n2 in fm.BINDINGS:
        for pr, _n3 in fm.PRINTERS:
            vals, why = fm.profile(kind, bind, pr, None, fm.Context(settings()))
            for k, v in vals.items():
                if k not in bf_core.DEFAULTS or type(v) is not type(bf_core.DEFAULTS[k]) and not (
                        isinstance(v, (int, float)) and isinstance(bf_core.DEFAULTS[k], (int, float))):
                    bad.append((kind, bind, k, v))
                elif k in OPTIONS and v not in OPTIONS[k]:
                    bad.append((kind, bind, k, v))
check(not bad, f"every profile ({len(fm.KINDS) * len(fm.BINDINGS) * len(fm.PRINTERS)}) sets values the boxes "
               f"offer ({bad[:4]})")
vals, _w = fm.profile("novel", "sewn", "duplex", None, fm.Context(settings(paper=next(
    p for p in bf_core.PAPERS if bf_core.paper_thickness_in(dict(bf_core.DEFAULTS, paper=p)) >= 0.0049))))
check(vals.get("sig_sheets", 99) <= 5 and vals.get("sewing_marks") is True and vals.get("sewing_count") == 5,
      f"sewn, thick paper, 8.5 in pages: {vals.get('sig_sheets')} sheets a signature, "
      f"{vals.get('sewing_count')} sewing stations")
check(fm.guess_answers(fm.Context(settings(sewing_marks=True), book_of()))[1] == "sewn",
      "the binding guessed from the settings (sewing marks: sewn)")

# ---------------------------------------------------------------- Make it fit
print("== Make it fit ==")
ctx = fm.Context(settings(chapter_start="Right-hand page"), book_of(), None, {"line_spacing"})
tries = fm.fit_tries(ctx, "pages_max", 10, {"pages": 40, "blanks": 0, "signatures": 1, "spine": 0.1})
lim = fm.TARGETS["limits"]
check(0 < len(tries) <= fm.TARGETS["tries"] and tries[0] == {"chapter_start": "New page"},
      f"{len(tries)} tries, the least change first")
check(all("line_spacing" not in t for t in tries), "a locked setting is never tried")
check(all(lim[k][0] <= v <= lim[k][1] for t in tries for k, v in t.items() if k in lim), "tries within their limits")
small = fm.Context(settings(margin_top=0.3), book_of())
check(all(t.get("margin_top", 0.3) == 0.3 for t in fm.fit_tries(small, "pages_max", 10)),
      "a margin already under its limit isn't raised by a try to make the book smaller")
m = fm.measure(settings(fmt_impose=True, imp_layout="Folio - 2 pages per side", sig_format="Standard signatures",
                        sig_sheets=4), 50)
check(m["pages"] == 50 and m["sheets"] == 13 and m["blanks"] == 2 and m["signatures"] == 4 and m["spine"] > 0,
      f"measure: 50 pages in folios of 4 sheets ({m})")
check(fm.goal_met("no_blanks", 0, dict(m, blanks=0)) and not fm.goal_met("no_blanks", 0, m)
      and fm.goal_met("pages_max", 50, m) and fm.goal_gap("sigs_max", 2, m) == 2, "goals")

# ---------------------------------------------------------------- a flow fix on a designed book (the real engine)
print("== a flow fix ==")
NUM = bd.new_item("number", size=10.0, x=0.4, y=0.925, w=0.2, h=0.05, text_mode="through_top")


def designed(book):
    book.designs = {"page_odd": {"use": True, "bg": "", "items": [dict(NUM, id="numodd")]},
                    "page_even": {"bg": "", "items": [dict(NUM, id="numeven")]}}
    return book


found, book, s, res = None, None, None, None
for extra in range(100, 400, 6):                 # (the first chapter a little longer each time)
    book = designed(book_of(n_ch=3, paras=6))
    book.chapters[0].blocks.append(para(extra))
    s = settings(chapter_start="New page", toc=False, title_page=False)
    res = build_preview(copy.deepcopy(book), dict(s), log=lambda m: None)
    last = dict(res, fresh=True)
    its = [i for i in fm.check(fm.Context(s, book, last)) if i.id.startswith("short_last:") and i.changes]
    if its:
        found = its[0]
        break
check(found is not None, f"a chapter's last page with a line or two: found ({found.what if found else ''})")
if found is not None:
    ch = found.changes[0]
    p = int(found.id.split(":")[1])
    check(ch.kind == "page" and ch.data["lines"] in (1, 2) and int(ch.key) == p - 1,
          f"the fix: page {p - 1} runs {ch.data['lines']} line(s) long")
    book.designs = dict(book.designs, changes=[copy.deepcopy(ch.data)])
    res2 = build_preview(copy.deepcopy(book), dict(s), log=lambda m: None)
    rec1, rec2 = res["flow"], res2["flow"]
    end1 = [q for q in rec1["chapters"] if q > p][:1]
    end2 = [q for q in rec2["chapters"] if q > p - 1][:1]
    check(res2["pages"] < res["pages"] or (end1 and end2 and end2[0] < end1[0]),
          f"made again, the short page is gone ({res['pages']} -> {res2['pages']} pages)")
    check(not [i for i in fm.check(fm.Context(s, book, dict(res2, fresh=True))) if i.id == found.id],
          "and the item isn't found any more")

# ---------------------------------------------------------------- (Robert, 2026-12-15) the same without page designs
print("== a flow fix without page designs ==")
import pdfplumber                                                    # noqa: E402
from bf_build import run_build                                       # noqa: E402
found, book, s, res = None, None, None, None
for extra in range(100, 400, 6):
    book = book_of(n_ch=3, paras=6)
    book.chapters[0].blocks.append(para(extra))
    s = settings(chapter_start="New page", toc=False, title_page=False)
    res = build_preview(copy.deepcopy(book), dict(s), log=lambda m: None)
    its = [i for i in fm.check(fm.Context(s, book, dict(res, fresh=True))) if i.id.startswith("short_last:")
           and i.changes]
    if its:
        found = its[0]
        break
check(found is not None and not bd.page_designs(book), "no page designs: the short last page has a flow fix too")
if found is not None:
    ch = found.changes[0]
    check("side" not in ch.data["anchor"], "...made for its words' page on either side (no design to mirror)")
    book.designs = {"changes": [copy.deepcopy(ch.data)]}
    res2 = build_preview(copy.deepcopy(book), dict(s), log=lambda m: None)
    check(res2["pages"] < res["pages"] and not [i for i in fm.check(fm.Context(s, book, dict(res2, fresh=True)))
                                                if i.id == found.id],
          f"made again without designs, the short page is gone ({res['pages']} -> {res2['pages']} pages)")
    check(bd.project_format(book) == 3, "a project with a flow fix says it needs 2.5.0")
    out = tempfile.mkdtemp(dir=TMP)
    _f, made, _n = run_build(copy.deepcopy(book), dict(s, out_dir=out), lambda m: None)
    pp = next(m for m in made if m.endswith("Print.pdf"))
    with pdfplumber.open(pp) as pdf:
        check(len(pdf.pages) == res2["pages"], "Generate printing files makes the same pages as the preview")
# ---------------------------------------------------------------- (Robert, 2026-12-15) an empty page after a fix
print("== no empty page at a chapter's end ==")
# A chapter's last paragraph ending within its space after (6 pt) of the text area's bottom: the space ran past the
# bottom, and the chapter's page break came after an empty page (2.4.0 did it too; Forgemaster then said "Must fix:
# 1 page(s) have nothing on them", also right after a flow fix made a page a line or two longer).
empties, tried = [], 0
for extra in range(526, 566, 3):
    book = book_of(n_ch=3, paras=6)
    book.chapters[0].blocks.append(para(extra))
    s = settings(chapter_start="New page", toc=False, title_page=False)
    res = build_preview(copy.deepcopy(book), dict(s), log=lambda m: None)
    tried += 1
    if [i for i in fm.check(fm.Context(s, book, dict(res, fresh=True))) if i.id == "empty_pages"]:
        empties.append(extra)
    for it in [i for i in fm.check(fm.Context(s, book, dict(res, fresh=True))) if i.id.startswith("short_last:")
               and i.changes][:1]:
        b2 = copy.deepcopy(book)
        b2.designs = {"changes": [copy.deepcopy(it.changes[0].data)]}
        r2 = build_preview(copy.deepcopy(b2), dict(s), log=lambda m: None)
        if [i for i in fm.check(fm.Context(s, b2, dict(r2, fresh=True))) if i.id == "empty_pages"]:
            empties.append((extra, "after the flow fix"))
check(tried >= 10 and not empties, f"{tried} chapter lengths: no empty page, with or without a flow fix ({empties})")
fn = bf_pdf.FootnoteFlush()
check(fn.wrap(300, -1.95) == (0, -1.95) and fn.wrap(300, 40) == (0, 0),
      "nothing to print: it fits, also when the space after went past the bottom")

# ---------------------------------------------------------------- Forgemaster's own flow fixes whose page moved
print("== flow fixes whose page moved ==")
own = {"id": "a1", "scope": "page", "anchor": {"kind": "words", "key": "x"}, "items": {}, "added": [], "bg": None,
       "nothing": False, "lines": 1, "spread_lines": 0, "by": "forgemaster"}
yours = dict(own, id="b2", by=None, items={"num": {"x": 0.1}})
for chg, mine in (([own], True), ([own, yours], False), ([dict(own, added=[{"kind": "text"}])], False)):
    bk = book_of()
    bk.designs = {"changes": copy.deepcopy(chg)}
    last = {"fresh": True, "changes": {c["id"]: {"state": "lost"} for c in chg}}
    got = [i for i in fm.check(fm.Context(settings(), bk, last)) if i.id == "page_changes"]
    check(got and bool(got[0].changes) == mine and (not mine or (got[0].changes[0].kind == "unpage" and
                                                                 got[0].changes[0].data["ids"] == ["a1"])),
          f"{len(chg)} unused change(s), {'all Forgemaster' + chr(39) + 's own: a fix removes them' if mine else 'not all its own: no fix (you say where they go)'}")
check(fm.own_flow_fix(own) and not fm.own_flow_fix(yours) and not fm.own_flow_fix(dict(own, bg="#fff")),
      "only a flow fix Forgemaster made, with nothing of yours on it, is its own")
nl = fm.notes_lines(fm.report([], [{"kind": "unpage", "key": "flow", "data": {"ids": ["a1", "c3"]}}], []))
check(any("removed 2 flow fix(es)" in x for x in nl), "the printing notes say how many it removed")

# the anchors a preview works out never change the pages
plain_book = book_of(n_ch=4, paras=9)
s = settings(chapter_start="Right-hand page")
texts = []
for flag in (False, True):
    out = tempfile.mkdtemp(dir=TMP)
    import bf_pdf as _bp                                             # noqa: E402
    pdf_path = os.path.join(out, "t.pdf")
    _bp.build_pdf(copy.deepcopy(plain_book), dict(s, _anchors=flag), pdf_path, log=lambda m: None)
    with pdfplumber.open(pdf_path) as pdf:
        texts.append([(round(c["x0"], 2), round(c["top"], 2), c["text"]) for pg in pdf.pages for c in pg.chars])
check(texts[0] == texts[1] and texts[0], "a book without designs or fixes: the same letters in the same places "
                                         "with the preview's anchors as without")

# ---------------------------------------------------------------- (Robert, 2026-12-15) spelling: listed, never changed
print("== spelling ==")
import bf_spell                                                      # noqa: E402
sb = book_of(n_ch=2, paras=2)
TYPO = ("Thou hast seen the keeper\u2019s lamp, and teh sea recieve the ship. O\u2019er the hills, \u2019tis said, the "
        "colour of the realised dream was grey-green; Mowgli went huntin\u2019 with Akela. Accomodation was scarce.")
sb.chapters[1].blocks.append(K("para", TYPO))
before = [b.text for c in sb.chapters for b in c.blocks]
check(bf_spell.available("en") and len(bf_spell.words("en")) > 200000, "the English word list is there")
got = bf_spell.unknown_words(sb)
check(set(got) == {"teh", "recieve"}, f"only the two typos in small letters are listed ({sorted(got)})")
check(got["teh"]["where"][0][0] == 2 and "teh sea" in got["teh"]["where"][0][2], "...with the chapter and the words "
                                                                                  "around it")
it = [i for i in items(s0, sb) if i.id == "spelling"]
check(it and it[0].level == "note" and not it[0].changes and "teh" in it[0].what,
      "Forgemaster lists them as a note, with no fix (it never changes the words)")
check(not [i for i in fm.check(fm.Context(s0, sb, None, (), None, None, {"teh", "recieve"})) if i.id == "spelling"],
      "words you say are right aren't listed")
check([b.text for c in sb.chapters for b in c.blocks] == before, "the book's text is the same")
fr_book = copy.deepcopy(sb)
fr_book.language = "fr"
check(not [i for i in items(s0, fr_book) if i.id == "spelling"], "a French book: no spelling check (no word list)")

# ---------------------------------------------------------------- the print checklist, the printing notes
print("== the print checklist ==")
lines = fm.checklist(settings(fmt_impose=True, imp_layout="Folio - 2 pages per side", sig_format="Standard signatures",
                              sig_sheets=4, sewing_marks=True, sig_marks=True), 50)
txt = "\n".join(lines)
check("Actual size" in txt and "Folding:" in txt and "4 signature(s)" in txt and "Sewing:" in txt and
      "13 sheet(s)" in txt, "the checklist: actual size, the paper, the folding, the signatures, the sewing")
check(any("long edge" in x or "short edge" in x for x in lines), "the duplex flip edge")
one = "\n".join(fm.checklist(settings(fmt_impose=True, printer_type="Single-sided (fronts and backs files)"), 20))
check("fronts file" in one, "a one-sided printer: the fronts file, then the backs")
rep = fm.report(every[:2], [{"kind": "setting", "key": "toc", "before": False, "after": True}],
                [(every[2], "locked")])
nl = fm.notes_lines(rep, {"toc": "Contents page"})
check(nl[0].startswith("Forgemaster: 1 change(s), 1 thing(s) left") and "Contents page: Off → On" in nl[1]
      and nl[2].startswith("Forgemaster left:"), "the printing notes' lines (a tick box as Off / On, not False / True)")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
