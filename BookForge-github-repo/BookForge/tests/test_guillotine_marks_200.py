"""Guillotine marks and fore-edge cut marks (BF-005, BF-006; plain Python - run: python tests/test_guillotine_marks_200.py).

Guillotine marks: the furthest the sewn book can be cut at the fore-edge, head and tail while staying a clearance
X pt away from the ink of every page - one set of lines for the whole book, measured from the fold and from the
head / tail edges of each page's space on the sheet; printed as small ticks at the fore-edge corners, in the strip
the cut removes, on the outside face of each signature's outer sheet. Fore-edge cut marks: short ticks at the head
and tail of each page's fore-edge, and head and tail lines across the sheet.

Checked: defaults (all off) and the sheets made without them unchanged by the new code; the coordinate functions
against the PDF's own placement for every turn; the measured ink against the text and picture boxes in the print
PDF; the lines move by exactly the clearance; the printed ticks against the plan on folio, quarto, octavo, custom
signatures, scaled / placed / offset pages, rotated backs, single-sided files, turned source pages, blank and
illustrated pages; no ink beyond the lines; an edge with no room (a picture to the fore-edge) is left out and the
pages are named; the sewing warning; the fore-edge ticks and lines (never on a fold line); the preview's sheets =
the PDF's; projects; a clearance that isn't a number. Nothing needs the internet.
"""
import copy
import io
import math
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, APP)
TMP = tempfile.mkdtemp(prefix="bf_guill_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"

import pdfplumber                                                     # noqa: E402
from pypdf import PdfReader, PdfWriter                                # noqa: E402
from reportlab.pdfgen import canvas                                   # noqa: E402

import bf_edit                                                        # noqa: E402
import bf_impose                                                      # noqa: E402
from bf_build import build_preview, check_settings, run_build         # noqa: E402
from bf_core import DEFAULTS, apply_info, load_book                   # noqa: E402

FAILS = []


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


src = os.path.join(TMP, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    f.write("Sample Book\n\n")
    for c in range(1, 4):
        f.write(f"Chapter {c}\n\n")
        for _p in range(9):
            f.write(("The quick brown fox jumps over the lazy dog near the riverbank at dawn. " * 6) + "\n\n")


def settings(**kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="file", source_path=src,
             fmt_pdf=True, fmt_impose=True, fmt_cover=False, fmt_epub=False, fmt_docx=False, fmt_html=False,
             fmt_txt=False, page_size="Custom", custom_w=4.25, custom_h=5.5, margin_top=0.5, margin_bottom=0.6,
             margin_inner=0.6, margin_outer=0.5, imp_layout="Quarto - 4 pages per side", sheet_size="Letter",
             fold_marks=False, sig_marks=False)
    s.update(kw)
    return s


def build(s):
    logs = []
    folder, made, notes = run_build(apply_info(load_book(s), s), s, logs.append)
    return made, logs, notes


def print_pdf(made):
    return next(m for m in made if m.endswith("Print.pdf"))


def imposed(made):
    return sorted(m for m in made if m.endswith(".pdf") and "Print.pdf" not in m and "Cover" not in m)


def short_lines(path, width=None):
    """[(side, x1, y1, x2, y2, width)] of the straight lines shorter than 20 pt (the marks), PDF y up."""
    out = []
    with pdfplumber.open(path) as pdf:
        for i, pg in enumerate(pdf.pages):
            H = float(pg.height)
            for ln in pg.lines:
                if math.hypot(ln["x1"] - ln["x0"], ln["bottom"] - ln["top"]) < 20 and \
                        (width is None or abs(ln["linewidth"] - width) < 0.01):
                    out.append((i, round(ln["x0"], 2), round(H - ln["bottom"], 2), round(ln["x1"], 2),
                                round(H - ln["top"], 2), round(ln["linewidth"], 2)))
    return out


def plan_and_sides(s, made):
    """(plan, sides, info) worked out again from the print PDF, the way impose does."""
    pp = print_pdf(made)
    rd = PdfReader(pp)
    sizes = [(float(p.mediabox.width), float(p.mediabox.height)) for p in rd.pages]
    info, sides = bf_impose.plan_imposition(sizes, s, lambda m: None)
    used = sorted({si for side in sides for si, _g in side["places"]})
    mbs = [(float(p.mediabox.left), float(p.mediabox.bottom), float(p.mediabox.width), float(p.mediabox.height))
           for p in rd.pages]
    plan = bf_impose.guillotine_plan(bf_impose.ink_boxes(pp, used), mbs, sides, info["cell"],
                                     float(s["guillotine_clear"]))
    return plan, sides, info


def expected_ticks(plan, sides):
    """{(side index, segment rounded)} the guillotine ticks should be at."""
    exp = set()
    for i, side in enumerate(sides):
        if side.get("face") != "F":
            continue
        for (_x, _y, _w, _h, _b, it) in side["rects"]:
            if it["outer"]:
                for seg in bf_impose.guillotine_ticks(it["geo"], plan)[0]:
                    x1, y1, x2, y2 = seg
                    exp.add((i, round(min(x1, x2), 1), round(min(y1, y2), 1), round(max(x1, x2), 1),
                             round(max(y1, y2), 1)))
    return exp


def got_ticks(path):
    return {(i, round(x1, 1), round(y1, 1), round(x2, 1), round(y2, 1)) for i, x1, y1, x2, y2, w in
            short_lines(path, 0.5)}


def same(got, exp, tol=0.11):
    """The same marks, each coordinate within tol (the PDF stores them rounded)."""
    if len(got) != len(exp):
        return False
    left = list(got)
    for e in exp:
        m = next((g for g in left if len(g) == len(e) and g[0] == e[0] and
                  all(abs(a - b) <= tol for a, b in zip(g[1:], e[1:]))), None)
        if m is None:
            return False
        left.remove(m)
    return True


# ---------------------------------------------------------------- defaults, nothing new unless asked
print("== defaults ==")
check(all(DEFAULTS[k] is False for k in ("guillotine_marks", "fore_edge_ticks", "fore_edge_lines")) and
      DEFAULTS["guillotine_clear"] == 9.0 and set(bf_impose.MARK_KEYS) <= set(DEFAULTS),
      "the guillotine and fore-edge marks are off as standard (clearance 9 pt); old projects get them off")
s0 = settings(fold_marks=True, sig_marks=True, cut_marks=True, edge_marks=True, sewing_marks=True)
made0, logs0, notes0 = build(s0)
check(not any("uillotine" in x or "Fore-edge cut" in x for x in logs0 + notes0),
      "with them off nothing is measured and no new note is written")


def all_items(path):
    with pdfplumber.open(path) as pdf:
        return [[(round(c["x0"], 2), round(c["top"], 2), c["text"]) for c in pg.chars] +
                [("L", round(ln["x0"], 2), round(ln["top"], 2), round(ln["x1"], 2), round(ln["bottom"], 2))
                 for ln in pg.lines + pg.rects] + [("C", round(c["x0"], 2), round(c["top"], 2)) for c in pg.curves]
                for pg in pdf.pages]


base_items = all_items(imposed(made0)[0])
made1, logs1, _n = build(dict(s0, out_dir=tempfile.mkdtemp(dir=TMP), guillotine_marks=True))
with_items = all_items(imposed(made1)[0])
extra_only = all(set(a) <= set(b) for a, b in zip(base_items, with_items)) and len(base_items) == len(with_items)
added = sum(len(b) - len(a) for a, b in zip(base_items, with_items))
check(extra_only and added > 0, f"guillotine marks only add their ticks ({added} lines); everything else on the "
      "sheets (text, fold / crop / spine / signature / sewing marks) is exactly as without them")

# ---------------------------------------------------------------- the coordinate functions
print("== coordinates ==")
buf = io.BytesIO()
cv = canvas.Canvas(buf, pagesize=(200, 300))
cv.rect(20, 30, 50, 40, fill=1, stroke=0)
cv.save()
probe = PdfReader(io.BytesIO(buf.getvalue())).pages[0]
worst = 0.0
for ang in (0, 90, 180, 270):
    for bind in ("L", "R"):
        rot = 180 if ang in (180, 270) else 0
        ps = bf_impose.placement_settings(dict(DEFAULTS, imp_fore=7, imp_top=11, imp_offset_x=5))
        g = bf_impose.place_page((100, 50, 280, 380), bind, rot, 200, 300, ang, ps)
        tf = bf_impose._transform(probe, g.ang, g.x, g.y, g.w, g.h, g.sx, g.sy)
        pts = [tf.apply_on(p) for p in ((20, 30), (70, 30), (20, 70), (70, 70))]
        want = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
        got = bf_impose.sheet_box(g, (0, 0, 200, 300), (20, 30, 70, 70))
        worst = max(worst, max(abs(a - b) for a, b in zip(want, got)))
check(worst < 1e-6, f"sheet_box = where the PDF's own transformation puts a box, for every turn and spine side "
      f"(within {worst:.1e} pt)")
g = bf_impose.place_page((0, 0, 300, 400), "R", 180, 300, 400, 180, bf_impose.placement_settings(DEFAULTS))
reach, head, tail = bf_impose.cell_gaps(g, (10, 20, 120, 380))
check((reach, head, tail) == (290, 20, 20), "cell_gaps: the reach from the fold and the white at the head and tail "
      "follow the page (spine on the right, upside down)")

# ---------------------------------------------------------------- the measured ink
print("== the ink ==")
s = settings(guillotine_marks=True, guillotine_clear=9.0)
made, logs, notes = build(s)
plan, sides, info = plan_and_sides(s, made)
with pdfplumber.open(print_pdf(made)) as pdf:
    W, H = float(pdf.pages[0].width), float(pdf.pages[0].height)
    vreach, vhead, vtail = 0.0, H, H
    for i, pg in enumerate(pdf.pages):
        objs = pg.chars + pg.images + pg.lines + pg.rects
        objs = [o for o in objs if o.get("text", "x").strip()]
        if not objs:
            continue
        x0, x1 = min(o["x0"] for o in objs), max(o["x1"] for o in objs)
        top, bottom = min(o["top"] for o in objs), max(o["bottom"] for o in objs)
        vreach = max(vreach, x1 if (i + 1) % 2 else W - x0)
        vhead, vtail = min(vhead, top), min(vtail, H - bottom)
ink_r, ink_h, ink_t = plan["ink"]["fore"][0], plan["ink"]["head"][0], plan["ink"]["tail"][0]
check(-1.0 <= ink_r - vreach <= 3.0 and -1.0 <= ink_h - vhead <= 3.0 and -1.0 <= ink_t - vtail <= 3.0,
      f"measured ink agrees with the letter / line boxes in the print PDF: reach {ink_r:.1f} (boxes {vreach:.1f}), "
      f"white above {ink_h:.1f} ({vhead:.1f}), below {ink_t:.1f} ({vtail:.1f}) pt - letter boxes include the "
      f"font's space above and below the letters, so the ink is a little inside them, never more than 1 pt outside")
check(abs(plan["fore"] - (ink_r + 9)) < 1e-9 and abs(plan["head"] - (ink_h - 9)) < 1e-9 and
      abs(plan["tail"] - (ink_t - 9)) < 1e-9, f"lines = ink + 9 pt: fore-edge {plan['fore']:.1f} pt from the fold, "
      f"head {plan['head']:.1f}, tail {plan['tail']:.1f} pt from their edges")
check(any("Guillotine marks (9 pt clear" in n for n in notes),
      "the printing notes say where the lines are")
lines = {}
for X in (0.0, 9.0, 18.0):
    p2 = bf_impose.guillotine_plan(bf_impose.ink_boxes(print_pdf(made), range(len(PdfReader(print_pdf(made)).pages))),
                                   [(0, 0, W, H)] * 99, sides, info["cell"], X)
    lines[X] = (p2["fore"], p2["head"], p2["tail"])
check(all(abs(lines[18][0] - lines[9][0] - 9) < 1e-9 and abs(lines[9][1] - lines[18][1] - 9) < 1e-9 and
          abs(lines[0][2] - lines[9][2] - 9) < 1e-9 for _ in [0]),
      "the lines move by exactly the clearance: X 0 / 9 / 18 -> fore-edge " +
      " / ".join(f"{lines[X][0]:.1f}" for X in (0, 9, 18)) + ", head " +
      " / ".join(f"{lines[X][1]:.1f}" for X in (0, 9, 18)) + " pt")

# ---------------------------------------------------------------- printed ticks vs the plan, many layouts
print("== printed ticks ==")
CASES = [
    ("Quarto", {}),
    ("Folio", dict(imp_layout="Folio - 2 pages per side", custom_w=5.5, custom_h=8.5)),
    ("Octavo", dict(imp_layout="Octavo - 8 pages per side", custom_w=2.75, custom_h=4.25, margin_top=0.3,
                    margin_bottom=0.4, margin_inner=0.35, margin_outer=0.3, body_size=6.0, title_size=8.0)),
    ("Quarto, custom signatures 1, 2", dict(sig_format="Custom signature sizes", sig_custom="1, 2")),
    ("Quarto, perfect bound", dict(sig_format="Perfect bound (every sheet separate)")),
    ("Quarto, pages scaled into margins + offset", dict(imp_top=20, imp_bottom=10, imp_fore=14, imp_offset_x=-4)),
    ("Quarto, snug, original size", dict(imp_position="Snug against binding edge", imp_scaling="Original size",
                                         custom_w=4.0, custom_h=5.2)),
    ("Quarto, backs rotated", dict(rotate_back=True)),
    ("Quarto, single-sided", dict(printer_type="Single-sided (fronts and backs files)")),
    ("Folio, source pages turned 90", dict(imp_layout="Folio - 2 pages per side", custom_w=8.5, custom_h=5.5,
                                           imp_source_rot="Rotate 90° clockwise")),
    ("Quarto, blank pages, clearance 15", dict(blank_pages_start=3, blank_pages_end=2, guillotine_clear=15.0)),
]
for name, kw in CASES:
    s = settings(guillotine_marks=True, guillotine_clear=kw.pop("guillotine_clear", 9.0), **kw)
    made, logs, notes = build(s)
    plan, sides, info = plan_and_sides(s, made)
    files = imposed(made)
    if len(files) == 1:
        got = got_ticks(files[0])
        exp = expected_ticks(plan, sides)
    else:            # single-sided: the fronts file has the inside faces, the backs file the outside faces
        backs = [f for f in files if "backs" in f][0]
        got = {t[1:] for t in got_ticks(backs)}
        exp = {t[1:] for t in expected_ticks(plan, sides)}
    if s.get("rotate_back"):
        # rotated backs: the PDF page is turned 180 (/Rotate), the drawing itself is the same
        rot = [p.get("/Rotate", 0) for p in PdfReader(files[0]).pages]
        ok_rot = any(rot) and all(r in (0, 180) for r in rot)
    else:
        ok_rot = True
    feasible = all(plan[e] is not None for e in ("fore", "head", "tail"))
    check(feasible and same(got, exp) and len(exp) > 0 and ok_rot,
          f"{name}: {len(got)} ticks printed exactly where the plan puts them (fore-edge {plan['fore']:.1f}, "
          f"head {plan['head']:.1f}, tail {plan['tail']:.1f} pt; {plan['inked']} pages with ink)")

# ---------------------------------------------------------------- nothing printed beyond the lines
print("== no ink beyond the lines ==")
import pypdfium2 as pdfium                                            # noqa: E402
from PIL import ImageChops                                            # noqa: E402
s = settings(guillotine_marks=True, guillotine_clear=9.0, imp_top=20, imp_bottom=10)
made, _l, _n = build(s)
plan, sides, info = plan_and_sides(s, made)
s_off = dict(s, guillotine_marks=False, out_dir=tempfile.mkdtemp(dir=TMP))
made_off, _l, _n = build(s_off)          # the same sheets without the ticks: every dark pixel is book ink
doc = pdfium.PdfDocument(imposed(made_off)[0])
bad = 0
for i, side in enumerate(sides):
    im = doc[i].render(scale=2).to_pil().convert("RGB")
    r, g_, b = im.split()
    dark = ImageChops.darker(ImageChops.darker(r, g_), b).point(lambda v: 255 if v < 200 else 0)
    for (_x, _y, _w, _h, _b, it) in side["rects"]:
        g = it["geo"]
        x0, y0, cw, ch = g.cell
        fold = x0 if g.bind == "L" else x0 + cw
        d = 1 if g.bind == "L" else -1
        xf = fold + d * plan["fore"]
        strip = (min(xf + d * 1, x0 + cw if d == 1 else x0), y0, max(xf + d * 1, x0 + cw if d == 1 else x0), y0 + ch)
        heads = (y0 + ch - plan["head"] + 1, y0 + ch) if g.rot == 0 else (y0, y0 + plan["head"] - 1)
        tails = (y0, y0 + plan["tail"] - 1) if g.rot == 0 else (y0 + ch - plan["tail"] + 1, y0 + ch)
        for (a, bb, c, dd) in (strip, (x0, heads[0], x0 + cw, heads[1]), (x0, tails[0], x0 + cw, tails[1])):
            if c - a < 1 or dd - bb < 1:
                continue
            box = (int(a * 2), int(im.size[1] - dd * 2), int(c * 2), int(im.size[1] - bb * 2))
            if dark.crop(box).getbbox():
                bad += 1
check(bad == 0, "no ink of any page lies beyond its fore-edge, head or tail line on any sheet (rendered and checked)")

# ---------------------------------------------------------------- an edge with no room
print("== no room ==")
s = settings(fmt_impose=False)
made, _l, _n = build(s)
pp = print_pdf(made)
rd = PdfReader(pp)
W, H = float(rd.pages[0].mediabox.width), float(rd.pages[0].mediabox.height)
buf = io.BytesIO()
cv = canvas.Canvas(buf, pagesize=(W, H))
cv.setFillColorRGB(0.2, 0.4, 0.7)
cv.rect(W * 0.4, H * 0.45, W * 0.6, H * 0.3, fill=1, stroke=0)      # a picture running to the fore-edge
cv.save()
art = PdfReader(io.BytesIO(buf.getvalue())).pages[0]
wr = PdfWriter()
for i, p in enumerate(rd.pages):
    wp = wr.add_page(p)                                               # merge on the writer's copy (pypdf 6 and 7)
    if i == 6:                                                        # page 7, a right-hand page
        wp.merge_page(art)
ill = os.path.join(TMP, "illustrated.pdf")
with open(ill, "wb") as f:
    wr.write(f)
logs = []
out = tempfile.mkdtemp(dir=TMP)
info = bf_impose.impose(ill, out, "ill", settings(guillotine_marks=True), logs.append)
gp = info["guillotine"]
txt = " ".join(info["mark_notes"])
check(gp["fore"] is None and gp["head"] is not None and gp["tail"] is not None and gp["close"]["fore"] == [7] and
      "no fore-edge mark" in txt and "(pages: 7)" in txt,
      "a picture to the fore-edge on page 7: no fore-edge line (it can't be kept clear), the notes name page 7; "
      "head and tail still marked")
ticks = got_ticks(info["files"][0])
xs = {t[1] for t in ticks if t[1] == t[3]}                            # vertical ticks = the fore-edge line
check(not xs and ticks, f"so no fore-edge ticks are printed; the head and tail ticks are ({len(ticks)} ticks)")
info = bf_impose.impose(pp, out, "big", settings(guillotine_marks=True, guillotine_clear=144.0), logs.append)
gp = info["guillotine"]
check(all(gp[e] is None for e in ("fore", "head", "tail")) and len(info["mark_notes"]) == 3 and
      not got_ticks(info["files"][0]),
      "a clearance of 144 pt (more room than any edge has): no line at all, and a note for each edge")
blank = os.path.join(TMP, "blank.pdf")
wr = PdfWriter()
for _ in range(8):
    wr.add_blank_page(306, 396)
with open(blank, "wb") as f:
    wr.write(f)
info = bf_impose.impose(blank, out, "blank", settings(guillotine_marks=True), logs.append)
check(info["guillotine"]["inked"] == 0 and "no page has any ink" in info["mark_notes"][0] and
      not got_ticks(info["files"][0]), "blank pages only: nothing to measure, no marks, a plain note")

# ---------------------------------------------------------------- sewing
print("== sewing ==")
s = settings(guillotine_marks=True, sewing_marks=True, sewing_margin=20.0)
made, logs, notes = build(s)
check(any("cut the sewing thread" in n for n in notes),
      "the head cut line goes past a kettle stitch 20 pt from the ends: a warning says so")
s = settings(guillotine_marks=True, sewing_marks=True, sewing_margin=72.0)
made, logs, notes = build(s)
check(not any("sewing thread" in n for n in notes), "kettle stitch 72 pt from the ends: no warning")

# ---------------------------------------------------------------- BF-006
print("== fore-edge cut marks ==")
s = settings(fore_edge_ticks=True, fore_edge_lines=True, imp_top=18, imp_bottom=18)
made, logs, notes = build(s)
f = imposed(made)[0]
plan_info, sides = bf_impose.plan_imposition([(306.0, 396.0)] * len(PdfReader(print_pdf(made)).pages), s,
                                             lambda m: None)
ticks = {(i, x1, y1, x2, y2) for i, x1, y1, x2, y2, w in short_lines(f, 0.6)}
exp = set()
for i, side in enumerate(sides):
    for (x, y, w_, h_, bind, it) in side["rects"]:
        if it["outer"]:
            for seg in bf_impose.fore_edge_ticks(x, y, w_, h_, bind, 612.0, [0.0, 792.0, 396.0])[0]:
                exp.add((i, round(min(seg[0], seg[2]), 2), round(seg[1], 2), round(max(seg[0], seg[2]), 2),
                         round(seg[3], 2)))
check(same(ticks, exp) and len(exp) > 0 and all(abs(t[3] - t[1] - 6) < 0.02 for t in ticks),
      f"fore-edge ticks: {len(ticks)} ticks, 6 pt long, at the head and tail of each outer page's fore-edge")
rects = [r for side in sides for r in side["rects"]]
outward = all(not any(r[0] + 0.5 < (t[1] + t[3]) / 2 < r[0] + r[2] - 0.5 for r in rects) for t in ticks)
check(outward, "they point away from the page where the sheet has room (the pages are scaled into margins here)")
with pdfplumber.open(f) as pdf:
    long_lines = [(i, round(ln["x0"], 1), round(float(pg.height) - ln["top"], 1), round(ln["x1"], 1))
                  for i, pg in enumerate(pdf.pages) for ln in pg.lines if abs(ln["x1"] - ln["x0"]) > 300 and
                  abs(ln["linewidth"] - 0.3) < 0.01]
ys = sorted({ln[2] for ln in long_lines})
check(long_lines and all(abs(y - 396) > 1 and 1 < y < 791 for y in ys) and
      all(ln[1] in (0.0, 306.0) for ln in long_lines),
      f"head and tail lines: across each page's space at its head and tail ({', '.join(map(str, ys))} pt), never on "
      f"the fold line (396) or the sheet edge")
s = settings(fore_edge_ticks=True, fore_edge_lines=True)
made, logs, notes = build(s)
check(not short_lines(imposed(made)[0], 0.6) and any("nothing to cut" in n for n in notes),
      "pages filling their space up to the folds and sheet edges: no fore-edge marks (they would lie on the fold "
      "line or the paper edge), and the notes say why")

# ---------------------------------------------------------------- preview = PDF
print("== preview and projects ==")
s = settings(guillotine_marks=True, fore_edge_ticks=True, imp_top=18, imp_bottom=18)
made, _l, _n = build(s)
r = build_preview(apply_info(load_book(dict(s)), dict(s)), dict(s), log=lambda m: None)
check(short_lines(r["sheets"][0]) == short_lines(imposed(made)[0]),
      "the preview's sheets have exactly the same marks as the imposed PDF")
proj = os.path.join(TMP, "p.bookforge")
book = apply_info(load_book(s), s)
bf_edit.save_project(proj, book, dict(s, guillotine_clear=12.5), "2.0.0")
_b, back = bf_edit.load_project(proj)
check(back["guillotine_marks"] is True and back["guillotine_clear"] == 12.5 and back["fore_edge_ticks"] is True,
      "a project keeps the marks and the clearance")
for bad_value in ("abc", -1, 200):
    try:
        check_settings(settings(guillotine_marks=True, guillotine_clear=bad_value))
        ok = False
    except ValueError as e:
        ok = "Guillotine marks: clearance" in str(e)
    check(ok, f"a clearance of {bad_value!r} is refused with a plain message")
s = settings(guillotine_marks=True, fore_edge_lines=True, imp_layout="Small book: 6 per side (3-folio signature)")
made, logs, notes = build(s)
check(any("for the folded layouts" in n for n in logs), "small layouts: the marks aren't drawn, and the log says so")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
