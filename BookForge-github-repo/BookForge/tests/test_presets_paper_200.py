"""Typography presets, presets without book content, paper thickness and the spine (BF-019, BF-020; plain Python -
run: python tests/test_presets_paper_200.py).

Checked:
- BF-020: the paper list keeps the four 1.8.1 papers (same names, same thickness) and adds 80 gsm; "Custom
  thickness" takes one sheet's thickness in inches or mm ("0,1" too) and says plainly when it can't be used; the
  spine is pages bound / 2 x thickness, where the pages bound are the book's own plus the blank pages the
  imposition binds in (padding and flyleafs) - never for small-format layouts; a measured spine width always wins;
  the preview's cover and the built cover have the same spine; the printing notes say how the spine was found;
  settings and projects from before have the 1.8.1 paper and no custom thickness.
- BF-019 (window): "Save typography preset" writes only the typography settings; "Apply typography preset" changes
  only those - not the text, chapters, edits, title, author, pictures, page size, margins or output - also from a
  whole-settings preset; unreadable files and files without typography settings change nothing.
- Presets keep settings only: "Save settings as preset" never saves a book's dedication, notes, back-cover text,
  cover pictures or language, and "Load preset" never applies them (presets saved before 2.0 hold them).
- The paper-thickness box is used only with "Custom thickness", and a thickness that can't be used stops the
  preview and the build with a plain message.
"""
import copy
import json
import math
import os
import re
import sys
import tempfile
import time

try:
    sys.stdout.reconfigure(errors="backslashreplace")
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
TMP = tempfile.mkdtemp(prefix="bf_p8_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"
os.makedirs(os.path.join(os.environ["APPDATA"], "BookForge"), exist_ok=True)

import bf_core                                                         # noqa: E402
from bf_core import DEFAULTS, PAPERS, PAPER_CUSTOM, apply_info, load_book, paper_thickness_in   # noqa: E402
from bf_build import run_build, build_preview, check_settings          # noqa: E402
import bf_export                                                       # noqa: E402

FAILS = []


def check(ok, what):
    print(("PASS: " if ok else "FAIL: ") + what)
    if not ok:
        FAILS.append(what)


def raises(fn, needle=""):
    try:
        fn()
    except ValueError as e:
        return needle in str(e)
    return False


# ===================================================================== 1. the paper list and the custom thickness
OLD = {"20 lb / 75 gsm (0.0040 in)": 0.0040, "24 lb / 90 gsm (0.0045 in)": 0.0045,
       "28 lb / 105 gsm (0.0050 in)": 0.0050, "32 lb / 120 gsm (0.0055 in)": 0.0055}
check(all(PAPERS.get(k) == v for k, v in OLD.items()) and DEFAULTS["paper"] == "20 lb / 75 gsm (0.0040 in)",
      "the four 1.8.1 papers keep their names and thickness, and 75 gsm stays the default")
check(PAPERS.get("21 lb / 80 gsm (0.0042 in)") == 0.0042 and
      list(PAPERS).index("21 lb / 80 gsm (0.0042 in)") == 1 and bf_core.PAPER_CHOICES[-1] == PAPER_CUSTOM,
      "80 gsm (0.0042 in a sheet) is in the list after 75 gsm, and Custom thickness is last")
cs = lambda v, u="in": {"paper": PAPER_CUSTOM, "paper_thickness": v, "paper_thickness_unit": u}   # noqa: E731
check(paper_thickness_in({"paper": "28 lb / 105 gsm (0.0050 in)", "paper_thickness": "nonsense"}) == 0.0050,
      "a paper from the list ignores the custom thickness box")
check(abs(paper_thickness_in(cs(0.0043)) - 0.0043) < 1e-12 and abs(paper_thickness_in(cs(0.1, "mm")) - 0.1 / 25.4) < 1e-12
      and abs(paper_thickness_in(cs(0.004), "0,0045") - 0.0045) < 1e-12,
      "custom thickness: inches, millimetres, and a comma as the decimal point")
check(raises(lambda: paper_thickness_in(cs("")), "type the thickness of one sheet in in") and
      raises(lambda: paper_thickness_in(cs(0)), "Paper thickness") and
      raises(lambda: paper_thickness_in(cs(-1)), "Paper thickness") and
      raises(lambda: paper_thickness_in(cs("abc", "mm")), "(for example 0.1)") and
      raises(lambda: paper_thickness_in(cs(80, "mm")), "can't be right") and
      raises(lambda: paper_thickness_in(cs(0.0001)), "can't be right") and
      raises(lambda: paper_thickness_in(cs(True)), "Paper thickness"),
      "a custom thickness that can't be used (empty, 0, negative, text, 80 mm, 0.0001 in) gives a plain message")
check(paper_thickness_in({"paper": "Some paper from a newer version"}) == 0.004,
      "an unknown paper name is read as 0.0040 in a sheet, as in 1.8.1")

# ===================================================================== 2. the spine of built books
W = "the quick brown fox jumps over the lazy dog".split()
src = os.path.join(TMP, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    f.write("".join(f"Chapter {c}\n\n" + "\n\n".join(" ".join(W * 30) for _ in range(14)) + "\n\n" for c in range(1, 9)))


def build(**kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="file", source_path=src,
             fmt_pdf=True, fmt_impose=True, fmt_cover=True, page_size="Custom", custom_w=5.5, custom_h=8.5)
    s.update(kw)
    logs = []
    book = apply_info(load_book(s), s)
    folder, made, notes = run_build(book, s, logs.append)
    cover = [n for n in notes if n.startswith("Cover:")][0]
    imp = [n for n in notes if n.startswith("Imposed for binding")]
    spine = float(re.search(r"Spine ([0-9.]+) in", cover).group(1))
    width = float(re.search(r"Cover: ([0-9.]+) x", cover).group(1))
    trim = float(re.search(r"Trim size ([0-9.]+) x", cover).group(1))
    pages = int(re.search(r"Print PDF: (\d+) pages", " ".join(notes)).group(1))
    return dict(s=s, notes=notes, cover=cover, imp=imp[0] if imp else "", spine=spine, width=width, trim=trim,
                pages=pages, made=made, book=book)


def padding(imp):
    m = re.search(r"(\d+) blank page\(s\) added after the book's last page", imp)
    fl = re.search(r"flyleafs: (\d+) blank page\(s\) at the beginning and (\d+) at the end", imp)
    return (int(m.group(1)) if m else 0) + (int(fl.group(1)) + int(fl.group(2)) if fl else 0)


plain = build(fmt_impose=False)
check(abs(plain["spine"] - math.ceil(plain["pages"] / 2) * 0.004) < 0.0006 and "blank pages the imposition" not in plain["cover"],
      f"no imposition: the spine is the book's pages / 2 x 0.0040 in ({plain['pages']} pages, {plain['spine']} in)")
quarto = build(imp_layout="Quarto - 4 pages per side", sig_sheets=8)
extra = padding(quarto["imp"])
check(extra > 0 and abs(quarto["spine"] - math.ceil((quarto["pages"] + extra) / 2) * 0.004) < 0.0006 and
      f"The spine counts the {extra} blank pages the imposition adds" in quarto["cover"],
      f"quarto: the {extra} padding pages count for the spine ({quarto['spine']} in) and the notes say so")
folio = build(imp_layout="Folio - 2 pages per side", sig_sheets=6, flyleafs=2)
extra_f = padding(folio["imp"])
check(extra_f >= 8 and abs(folio["spine"] - math.ceil((folio["pages"] + extra_f) / 2) * 0.004) < 0.0006,
      f"folio with 2 flyleafs: padding and the 4 + 4 flyleaf pages count ({extra_f} pages, spine {folio['spine']} in)")
check(abs(folio["width"] - (2 * folio["trim"] + folio["spine"])) < 0.011,
      "the cover is back + spine + front with that spine")
zine = build(imp_layout=[k for k in __import__("bf_impose").WACKY][0])
check("blank pages the imposition" not in zine["cover"] and
      abs(zine["spine"] - math.ceil(zine["pages"] / 2) * 0.004) < 0.0006,
      "a small-format layout (folded, not spine-bound): only the book's pages count")
measured = build(imp_layout="Quarto - 4 pages per side", sig_sheets=8, spine_width=0.5)
check(measured["spine"] == 0.5 and "as you measured it" in measured["cover"] and
      "blank pages the imposition" not in measured["cover"], "a measured spine width always wins")
eighty = build(fmt_impose=False, paper="21 lb / 80 gsm (0.0042 in)")
check(abs(eighty["spine"] - math.ceil(eighty["pages"] / 2) * 0.0042) < 0.0006 and
      "estimated from 21 lb / 80 gsm (0.0042 in)" in eighty["cover"], "80 gsm: 0.0042 in a sheet")
mm = build(fmt_impose=False, paper=PAPER_CUSTOM, paper_thickness=0.12, paper_thickness_unit="mm")
check(abs(mm["spine"] - math.ceil(mm["pages"] / 2) * 0.12 / 25.4) < 0.0006 and
      "estimated from your paper thickness (0.12 mm a sheet)" in mm["cover"],
      f"custom 0.12 mm a sheet: spine {mm['spine']} in, and the notes name the thickness")
inch = build(fmt_impose=False, paper=PAPER_CUSTOM, paper_thickness=0.0047)
check(abs(inch["spine"] - math.ceil(inch["pages"] / 2) * 0.0047) < 0.0006 and "(0.0047 in a sheet)" in inch["cover"],
      "custom 0.0047 in a sheet")
s_bad = dict(copy.deepcopy(DEFAULTS), paper=PAPER_CUSTOM, paper_thickness=0.0, fmt_cover=True)
check(raises(lambda: check_settings(s_bad), "Paper thickness") and
      not raises(lambda: check_settings(dict(s_bad, spine_width=0.3))) and
      not raises(lambda: check_settings(dict(s_bad, fmt_cover=False))),
      "a custom thickness that can't be used stops the build only when the cover is made and not measured")

# the preview's cover has the same spine as the built one
s = copy.deepcopy(quarto["s"])
s.pop("_spine_extra", None)
res = build_preview(apply_info(load_book(s), s), s, lambda m: None)
import pypdf                                                           # noqa: E402
pw = float(pypdf.PdfReader(res["cover"]).pages[0].mediabox.width) / 72
check(abs(pw - quarto["width"]) < 0.011, f"the preview's cover is as wide as the built cover ({pw:.2f} in)")
check(bf_export.spine_extra_pages({"signatures": 3, "blanks": 6, "flyleaf_pages": 4}) == 14 and
      bf_export.spine_extra_pages({"signatures": 0, "blanks": 0, "flyleaf_pages": 4}) == 0 and
      bf_export.spine_extra_pages(None) == 0, "spine_extra_pages: padding + flyleafs at both ends; 0 for small layouts")

# ===================================================================== 3. the window: presets and the thickness box
import tkinter as tk                                                   # noqa: E402
from tkinter import messagebox, filedialog                             # noqa: E402
SAID = []
for _k in ("showinfo", "showwarning", "showerror", "askyesno", "askokcancel", "askyesnocancel"):
    setattr(messagebox, _k, (lambda kind: (lambda *a, **kw: SAID.append((kind,) + a) or True))(_k))
NEXT = {}
filedialog.asksaveasfilename = lambda **kw: NEXT.pop("save", "")
filedialog.askopenfilename = lambda **kw: NEXT.pop("open", "")
import BookForge as BF                                                 # noqa: E402

try:
    app = BF.App()
except tk.TclError as e:                                               # (no display)
    print(f"SKIP: the window can't be opened here ({e})")
    print(f"\n{len(FAILS)} failure(s)")
    sys.exit(1 if FAILS else 0)
app._no_save = True


def idle(sec=120):
    end = time.time() + sec
    while time.time() < end:
        app.update()
        if not app.busy:
            return True
        time.sleep(0.02)
    return False


app.var("source_mode").set("paste")
app._mode_changed()
app.texts["paste_text"].insert("1.0", "".join(f"Chapter {i}\n\n" + " ".join(W * 20) + "\n\n" for i in range(1, 4)))
app.scan(force=True)
idle()
app.var("title").set("Book A")
app.var("author").set("Author A")
app.texts["dedication"].insert("1.0", "For book A")
app.texts["blurb"].insert("1.0", "Blurb A")
app.book.chapters[0].title = "Renamed by hand"
app.edited = True
for k, v in (("body_size", 11.5), ("line_spacing", 1.6), ("font_family", "Times (built-in)"), ("drop_cap", True),
             ("drop_cap_lines", 3), ("align", "Left"), ("indent", 0.4), ("title_size", 28.0), ("ch_align", "Left"),
             ("hyph_min", 7), ("page_size", "Custom"), ("custom_w", 5.0), ("custom_h", 8.0), ("margin_inner", 0.9),
             ("out_dir", "/folder/A"), ("fmt_epub", True)):
    app.var(k).set(v)
app.update()

typo = os.path.join(TMP, "typo.json")
NEXT["save"] = typo
app.save_typography_preset()
data = json.load(open(typo, encoding="utf-8"))
check(data.get(bf_core.TYPOGRAPHY_MARK) == 1 and set(data) - {bf_core.TYPOGRAPHY_MARK} == set(bf_core.TYPOGRAPHY_KEYS)
      and data["body_size"] == 11.5 and data["drop_cap"] is True,
      "Save typography preset writes only the typography settings (and its own mark)")
check(not any(k in data for k in ("title", "author", "dedication", "page_size", "margin_inner", "out_dir",
                                  "fmt_epub", "paper", "source_path", "paste_text")),
      "... no book text, title, author, page size, margins, output or paper")

# change everything, then apply the typography preset
for k, v in (("body_size", 13.0), ("line_spacing", 1.38), ("drop_cap", False), ("drop_cap_lines", 2),
             ("align", "Justified"), ("indent", 0.25), ("title_size", 23.0), ("ch_align", "Centered"),
             ("hyph_min", 6), ("page_size", "Letter (8.5 x 11 in)"), ("margin_inner", 1.2),
             ("out_dir", "/folder/B"), ("fmt_epub", False)):
    app.var(k).set(v)
app.var("title").set("Book B")
app.texts["dedication"].delete("1.0", "end")
app.texts["dedication"].insert("1.0", "For book B")
before = app.collect()
chapters_before = [c.title for c in app.book.chapters]
NEXT["open"] = typo
n = app.apply_typography_preset()
after = app.collect()
changed = {k for k in after if after[k] != before[k]}
check(n == len(bf_core.TYPOGRAPHY_KEYS) and after["body_size"] == 11.5 and after["line_spacing"] == 1.6 and
      after["drop_cap"] is True and after["drop_cap_lines"] == 3 and after["align"] == "Left" and
      after["ch_align"] == "Left" and after["title_size"] == 28.0,
      "Apply typography preset sets the saved fonts, sizes, spacing, drop caps and headings")
check(changed <= set(bf_core.TYPOGRAPHY_KEYS),
      f"... and changes nothing else (changed: {sorted(changed - set(bf_core.TYPOGRAPHY_KEYS)) or 'only typography'})")
check(after["title"] == "Book B" and after["dedication"] == "For book B" and after["out_dir"] == "/folder/B" and
      after["margin_inner"] == 1.2 and [c.title for c in app.book.chapters] == chapters_before and app.edited,
      "the title, dedication, output folder, margins and the hand-edited chapters stay as they were")
check("Typography preset applied" in str(app.status.cget("text")), "the status line says what was applied")

# from a whole-settings preset (Save settings as preset): only its typography part
whole = os.path.join(TMP, "whole.json")
app.var("body_size").set(12.25)
app.var("out_dir").set("/folder/C")
NEXT["save"] = whole
app.save_preset()
wdata = json.load(open(whole, encoding="utf-8"))
check(not any(k in wdata for k in BF.BOOK_KEYS),
      "Save settings as preset keeps settings only: no source, title, author, dedication, notes, back-cover "
      "text, cover pictures or book language")
app.var("body_size").set(13.0)
app.var("out_dir").set("/folder/D")
NEXT["open"] = whole
app.apply_typography_preset()
check(app.var("body_size").get() == 12.25 and app.var("out_dir").get() == "/folder/D",
      "Apply typography preset from a whole-settings preset applies only its typography")

# files that can't be used change nothing
bad = os.path.join(TMP, "bad.json")
open(bad, "w").write("{not json")
none = os.path.join(TMP, "none.json")
json.dump({"out_dir": "/x", "page_size": "Custom", "body_size": "big", "drop_cap": "yes"}, open(none, "w"))
snap = app.collect()
SAID.clear()
NEXT["open"] = bad
r1 = app.apply_typography_preset()
NEXT["open"] = none
r2 = app.apply_typography_preset()
check(r1 == 0 and r2 == 0 and app.collect() == snap and [s[0] for s in SAID] == ["showerror", "showerror"],
      "an unreadable file, or one with no usable typography settings (wrong types too), changes nothing and says so")

# an old preset (saved before 2.0) with a book's own text and pictures: Load preset leaves them alone
old = dict(wdata, dedication="For the old book", note_title="Old notes", note_text="old", blurb="Old blurb",
           cover_front_image="/old/front.png", cover_back_image="/old/back.png", book_language="ru",
           body_size=14.5)
oldp = os.path.join(TMP, "old_preset.json")
json.dump(old, open(oldp, "w"))
ded = app.texts["dedication"].get("1.0", "end-1c")
NEXT["open"] = oldp
app.load_preset()
app.update()
check(app.texts["dedication"].get("1.0", "end-1c") == ded and app.var("cover_front_image").get() != "/old/front.png"
      and app.var("book_language").get() != "ru" and app.var("body_size").get() == 14.5,
      "Load preset applies an old preset's settings but not its dedication, notes, cover pictures or language")

# the thickness box: used only with Custom thickness; a thickness that can't be used stops the preview / build
sp, cu = app._thickness_widgets
app.var("paper").set("20 lb / 75 gsm (0.0040 in)")
app.update()
off = str(sp.cget("state")) == "disabled" and str(cu.cget("state")) == "disabled"
app.var("paper").set(PAPER_CUSTOM)
app.update()
on = str(sp.cget("state")) == "normal" and str(cu.cget("state")) == "readonly"
check(off and on, "the thickness box can be typed in only with Custom thickness")
app.var("fmt_cover").set(True)
app.var("spine_width").set(0.0)
app.tk.globalsetvar(str(app.var("paper_thickness")), "0,1")
app.var("paper_thickness_unit").set("mm")
s1 = app.collect()
check(abs(s1["paper_thickness"] - 0.1) < 1e-12 and app.settings_problem(s1) is None,
      "a thickness typed as 0,1 (mm) is read as 0.1 and can be used")
app.tk.globalsetvar(str(app.var("paper_thickness")), "thin")
s2 = app.collect()
msg = app.settings_problem(s2) or ""
check("Paper thickness" in msg and "(Print & Export → Book cover)" in msg,
      "a thickness that isn't a number stops the preview / build with a plain message")
app.var("spine_width").set(0.4)
check(app.settings_problem(app.collect()) is None, "... unless a measured spine width is typed")
app.destroy()

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
