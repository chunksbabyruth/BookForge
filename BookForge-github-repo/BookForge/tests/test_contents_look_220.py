"""2.2.0: the automatic contents page's own look (Book Structure > Contents page > "Your own look").

Checked:
- every new setting starts at "automatic", and then the contents page (and the whole book) prints exactly as before:
  the same text and the same drawing as a project that has none of the new settings (an older project), with dot
  leaders, numbers in front of titles, parts, "Fit contents on one page" and a page number size of their own too;
- each setting does what it says in the PDF: the entries' font, the page numbers' font, the space between entries,
  the indent of the chapters under a part, the heading's font, size and the space under it, a line or a character
  of your own instead of the dots, and the page number just after the title;
- the contents page's page count worked out before a preview (Book Structure's note) is the one the PDF has, with
  these settings too, and "Fit contents on one page" still fits (and says when it can't);
- the window: the settings are on Book Structure's Contents page card, start at "automatic", change the book's
  settings, and the font lists keep their "Same as..." choices first (Page Design's font lists too).
Run: python tests/test_contents_look_220.py"""
import copy
import hashlib
import json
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
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
TMP = tempfile.mkdtemp(prefix="bf_contentslook220_")
os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
FAILS = []


def check(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg, flush=True)
    if not ok:
        FAILS.append(msg)


import pdfplumber                                        # noqa: E402
import bf_core                                           # noqa: E402
from bf_core import DEFAULTS, Block, Book, Chapter, apply_info  # noqa: E402
from bf_pdf import build_pdf, contents_fit_estimate      # noqa: E402

NEW_KEYS = ("toc_font", "toc_num_font", "toc_entry_gap", "toc_indent", "toc_title_font", "toc_title_size",
            "toc_title_gap", "toc_leader", "toc_leader_char", "toc_num_pos")
DIGEST = next((p for p in getattr(bf_core, "PAGE_SIZES", []) if "5.5" in p and "8.5" in p), None)


def settings(**kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="paste", toc=True, title_page=True,
             fmt_pdf=True, fmt_impose=False, fmt_cover=False, fmt_epub=False, fmt_docx=False, fmt_html=False,
             fmt_txt=False, title="The Lighthouse", author="A. Writer", toc_title="Contents")
    if DIGEST:
        s["page_size"] = DIGEST
    s.update(kw)
    return s


def book(n, parts=False, words=30):
    chs = []
    for i in range(1, n + 1):
        if parts and i % 5 == 1:
            chs.append(Chapter(f"Pq{i:03d} Part", level=0, blocks=[]))
        chs.append(Chapter(f"Zt{i:03d} Chapter", blocks=[Block("para", text=f"Text of chapter {i}. " * words)]))
    return Book(title="Source title", author="", chapters=chs)


RUN = [0]


def make(b, s):
    RUN[0] += 1
    b = apply_info(copy.deepcopy(b), dict(s))
    path = os.path.join(TMP, f"b{RUN[0]}.pdf")
    logs = []
    build_pdf(b, dict(s), path, log=logs.append)
    return path, b, logs


def page_hashes(path):
    with pdfplumber.open(path) as pdf:
        out = []
        for p in pdf.pages:
            out.append(hashlib.md5(json.dumps(
                [(round(c["x0"], 2), round(c["top"], 2), c["text"], c["fontname"], round(c["size"], 2))
                 for c in p.chars] +
                [(round(r["x0"], 2), round(r["top"], 2), round(r["x1"], 2)) for r in p.rects + p.lines] +
                [len(p.curves), len(p.annots or [])]).encode()).hexdigest())
        return out


def toc_pages(path):
    """The contents pages: (page, words, chars) for each."""
    out = []
    with pdfplumber.open(path) as pdf:
        for p in pdf.pages:
            t = p.extract_text() or ""
            if re.search(r"Zt\d{3}", t) and "Text of chapter" not in t:
                out.append((p, p.extract_words(keep_blank_chars=False, extra_attrs=["fontname", "size"]),
                            list(p.chars), {"lines": len(p.lines), "rects": len(p.rects), "w": float(p.width)}))
        # (pdfplumber pages are read while the file is open)
        return [(w, c, info) for _p, w, c, info in out]


def entries(words):
    return [w for w in words if re.fullmatch(r"Zt\d{3}", w["text"])]


def first_toc(path):
    return toc_pages(path)[0]


# ============================================================================ 1. automatic = as before
print("== every new setting automatic: as before ==")
variants = [
    ("plain", book(12), {}),
    ("dots, numbers, parts", book(14, parts=True), dict(toc_dots=True, toc_numbers="Number (1.)")),
    ("long, Compact, number size", book(60), dict(toc_spacing="Compact", toc_num_size=14.0, toc_dots=True)),
    ("fit on one page", book(45, parts=True), dict(toc_one_page=True, toc_dots=True, toc_entry_size=11.0)),
]
for name, b, kw in variants:
    s_new = settings(**kw)
    s_old = settings(**kw)
    for k in NEW_KEYS:
        s_old.pop(k, None)
    p_new, _b, _l = make(b, s_new)
    p_old, _b, _l = make(b, s_old)
    h_new, h_old = page_hashes(p_new), page_hashes(p_old)
    check(h_new == h_old, f"{name}: the new settings at 'automatic' print the same {len(h_new)} pages as a project "
                          "without them")
check(all(DEFAULTS[k] in ("Same as body text", "Same as the entries", "Same as headings", 0.0, "Dots",
                          "At the right edge", "·") for k in NEW_KEYS), "every new setting starts at 'automatic'")

# ============================================================================ 2. each setting
print("== each setting ==")
B = book(12)
base = settings(toc_dots=True)
p0, _b, _l = make(B, base)
w0, c0, i0 = first_toc(p0)
e0 = entries(w0)
head0 = [c for c in c0 if c["text"] == "C" and c["top"] < e0[0]["top"]][0]

# the entries' font / the page numbers' font
p, _b, _l = make(B, dict(base, toc_font="Helvetica (built-in)"))
w, c, _i = first_toc(p)
ent = entries(w)
nums = [x for x in w if x["text"].isdigit() and abs(x["top"] - ent[0]["top"]) < 3]
check(all("Helvetica" in x["fontname"] for x in ent), f"Entry font: the entries in Helvetica ({ent[0]['fontname']})")
check(nums and all("Helvetica" in x["fontname"] for x in nums), "... and their page numbers with them")
hc = [x for x in c if x["text"] == "C" and x["top"] < ent[0]["top"]][0]
check(hc["fontname"] == head0["fontname"], "... the heading keeps its font")

p, _b, _l = make(B, dict(base, toc_num_font="Courier (built-in)"))
w, c, _i = first_toc(p)
ent = entries(w)
nums = [x for x in w if x["text"].isdigit() and abs(x["top"] - ent[0]["top"]) < 3]
check(nums and all("Courier" in x["fontname"] for x in nums),
      f"Page number font: the numbers in Courier ({nums[0]['fontname'] if nums else '-'})")
check(ent[0]["fontname"] == e0[0]["fontname"], "... the entries keep theirs")

# the space between entries
p, _b, _l = make(B, dict(base, toc_entry_gap=24.0))
w, c, _i = first_toc(p)
ent = entries(w)
pitch0 = e0[1]["top"] - e0[0]["top"]
pitch = ent[1]["top"] - ent[0]["top"]
fs = ent[0]["size"]
check(abs(pitch - (fs * 1.2 + 24)) < 0.8, f"Space between entries 24 pt: lines {pitch:.1f} pt apart (type "
                                          f"{fs:.1f} pt; {pitch0:.1f} automatic)")

# the indent of the chapters under a part
BP = book(9, parts=True)
pp0, _b, _l = make(BP, base)
pp1, _b, _l = make(BP, dict(base, toc_indent=1.0))


def indent(path):
    w, _c, _i = first_toc(path)
    part = [x for x in w if re.fullmatch(r"Pq\d{3}", x["text"])][0]
    ch = [x for x in w if re.fullmatch(r"Zt\d{3}", x["text"]) and x["top"] > part["top"]][0]
    return ch["x0"] - part["x0"]


check(abs(indent(pp0) - 21.6) < 0.6 and abs(indent(pp1) - 72) < 0.6,
      f"Indent for each level 1 in: chapters under a part {indent(pp1):.1f} pt in (automatic {indent(pp0):.1f})")

# the heading: font, size, space under it


def heading(path):
    w, c, _i = first_toc(path)
    ent = entries(w)
    hc = [x for x in c if x["text"] == "C" and x["top"] < ent[0]["top"]][0]
    return hc, ent[0]["top"] - hc["bottom"]


h0, g0 = heading(p0)
p, _b, _l = make(B, dict(base, toc_title_font="Courier (built-in)"))
h, _g = heading(p)
check("Courier" in h["fontname"] and "Courier" not in h0["fontname"],
      f"Heading font: {h['fontname']} (automatic {h0['fontname']})")
p, _b, _l = make(B, dict(base, toc_title_size=30.0))
h, _g = heading(p)
check(abs(h["size"] - 30) < 0.1, f"Heading size 30 pt ({h['size']:.1f}; automatic {h0['size']:.1f})")
p, _b, _l = make(B, dict(base, toc_title_gap=60.0))
h, g = heading(p)
check(abs((g - g0) - 40) < 1.0, f"Space under the heading 60 pt: the first entry {g - g0:.1f} pt lower than with "
                                "the automatic 20 pt")

# the leader: a line, a character of your own; the number after the title
dots0 = sum(1 for x in c0 if x["text"] == "." and x["top"] < 9999)
p, _b, _l = make(B, dict(base, toc_leader="Line"))
w, c, i = first_toc(p)
check(dots0 > 20 and sum(1 for x in c if x["text"] == ".") < 3 and i["lines"] + i["rects"] >= 10,
      f"Leader Line: no dots ({dots0} with Dots), a line for each entry ({i['lines'] + i['rects']})")
p, _b, _l = make(B, dict(base, toc_leader="My own character", toc_leader_char="*"))
w, c, i = first_toc(p)
check(sum(1 for x in c if x["text"] == "*") > 20 and sum(1 for x in c if x["text"] == ".") < 3,
      "Leader My own character '*': stars instead of dots")
p, _b, _l = make(B, dict(base, toc_leader="My own character", toc_leader_char=""))
check(page_hashes(p) == page_hashes(p0), "... with no character typed: the dots as before")
p, _b, _l = make(B, dict(base, toc_leader="Line", toc_dots=False))
check(page_hashes(p) == page_hashes(make(B, dict(base, toc_dots=False))[0]),
      "a leader with Dot leaders off: no leader, as before")
p, _b, _l = make(B, dict(base, toc_num_pos="After the title"))
w, c, i = first_toc(p)
ent = entries(w)
line = sorted([x for x in w if abs(x["top"] - ent[0]["top"]) < 3], key=lambda x: x["x0"])
num = [x for x in line if x["text"].isdigit()]
title_end = [x for x in line if x["text"] == "Chapter"][0]["x1"]
right0 = max(x["x1"] for x in entries(w0) + [y for y in w0 if y["text"].isdigit()])
check(num and num[0]["x0"] - title_end < 40 and num[0]["x1"] < right0 - 40 and
      sum(1 for x in c if x["text"] == ".") < 3,
      f"Page number place After the title: the number {num[0]['x0'] - title_end:.1f} pt after the title, "
      "not at the edge, no leader" if num else "Page number place After the title: no number found")

# ============================================================================ 3. the estimate, and Fit on one page
print("== the page count worked out before a preview ==")
for name, b, kw in [("space 18 pt", book(40), dict(toc_entry_gap=18.0)),
                    ("heading 40 pt, 120 pt under it", book(40), dict(toc_title_size=40.0, toc_title_gap=120.0)),
                    ("parts, indent 1.5 in", book(40, parts=True), dict(toc_indent=1.5)),
                    ("Helvetica entries, Courier numbers", book(70), dict(toc_font="Helvetica (built-in)",
                                                                          toc_num_font="Courier (built-in)",
                                                                          toc_num_size=16.0))]:
    s = settings(**kw)
    est = contents_fit_estimate(apply_info(copy.deepcopy(b), dict(s)), s)
    path, _b, _l = make(b, s)
    n = len(toc_pages(path))
    check(est is not None and est.get("pages") == n,
          f"{name}: {n} contents pages, worked out {est.get('pages') if est else None}")
s = settings(toc_one_page=False, toc_entry_gap=4.0, toc_title_font="Helvetica (built-in)")
n_off = len(toc_pages(make(book(28), s)[0]))
path, _b, logs = make(book(28), dict(s, toc_one_page=True))
check(n_off == 2 and len(toc_pages(path)) == 1,
      f"Fit contents on one page with a space of your own: one page ({n_off} without it)")
s = settings(toc_one_page=True, toc_entry_gap=30.0)
path, bb, logs = make(book(40), s)
check(len(toc_pages(path)) > 1 and any("WARNING" in m and "one page" in m.lower() for m in logs),
      f"... and when it can't fit (30 pt between 40 entries): {len(toc_pages(path))} pages and a warning")

# ============================================================================ 4. the window
print("== the window ==")
import tkinter as tk                                     # noqa: E402
from tkinter import messagebox                           # noqa: E402
import BookForge as BF                                   # noqa: E402

messagebox.askyesno = lambda *a, **k: True
messagebox.showinfo = lambda *a, **k: None


def pump(app, t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.02)


app = BF.App()
app.geometry("1440x900+0+0")
pump(app)
s = app.collect()
check(all(s[k] == DEFAULTS[k] for k in NEW_KEYS), "the settings start at 'automatic' in the window")
roles = {r for _cb, r in app.font_combos}
check({"tocbody", "tocnum", "tochead", "body", "head", "drop"} <= roles,
      f"the contents' font lists and Page Design's are all kept for new fonts ({sorted(roles)})")
app.refresh_fonts()
pump(app, 0.3)
cbs = {r: cb for cb, r in app.font_combos}


def values(cb):
    return list(cb.cget("values"))


check(values(cbs["tocbody"])[0] == "Same as body text" and values(cbs["tocnum"])[0] == "Same as the entries" and
      values(cbs["tochead"])[:2] == ["Same as headings", "Same as body text"] and
      "Helvetica (built-in)" in values(cbs["tocbody"]), "the font lists keep 'Same as...' first, then the fonts")
check(values(cbs["body"])[0] == "Times (built-in)", "Page Design's body font list as before")
front = next(i for i, t in enumerate(BF.th.TABS) if t[0] == "front")
app.shelf.select(front)
pump(app, 0.6)


def walk(w):
    for ch in w.winfo_children():
        yield ch
        yield from walk(ch)


labels = {str(x.cget("text")) for x in walk(app) if isinstance(x, (tk.Label,)) or x.winfo_class() == "TLabel"}
want = ["Entry font", "Page number font", "Space between entries (pt)", "Indent for each level (in)", "Heading font",
        "Heading size (pt)", "Space under the heading (pt)", "Page number place", "Leader (with Dot leaders on)",
        "My own leader character"]
check(all(any(t == x or t.startswith(x) for x in labels) for t in want),
      "Book Structure's Contents page card has them all: " + ", ".join(t for t in want if not any(
          x == t or x.startswith(t) for x in labels)))
app.var("toc_entry_gap").set(12.0)
app.var("toc_num_pos").set("After the title")
pump(app, 0.2)
got = app.collect()
check(float(got["toc_entry_gap"]) == 12.0 and got["toc_num_pos"] == "After the title",
      "changing them changes the book's settings")
app.destroy()

print()
print(f"{len(FAILS)} failed" if FAILS else "all passed")
sys.exit(1 if FAILS else 0)
