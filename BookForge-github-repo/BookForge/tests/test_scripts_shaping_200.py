"""Writing systems in the print PDF (Phase 9; plain Python - run: python tests/test_scripts_shaping_200.py).

Checked, for each script a font on this computer can draw (a script with no font is SKIPPED and named):
- Hindi and Bengali are shaped: conjuncts and vowel signs come out as the font's joined shapes (fewer glyphs than
  letters, exactly as HarfBuzz shapes the word with that font);
- Arabic and Shahmukhi letters are joined (contextual forms), and right-to-left lines read right to left;
- Hebrew, Arabic and Shahmukhi sentences with numbers and Latin words are drawn in the order of the Unicode bidi
  algorithm (python-bidi's own get_display is the reference), also inside an English paragraph;
- Chinese and Japanese lines never start with a closing mark or end with an opening one, never cut a Latin word or
  a number, and justified lines reach the right margin;
- a book in a Latin script is set exactly as before (no shaping, no other style);
- the preview is the print PDF, and the imposed PDF has the same shaped text.
Nothing needs the internet.
"""
import copy
import os
import re
import sys
try:
    sys.stdout.reconfigure(errors="backslashreplace")     # (a Windows console can't show every letter printed)
except Exception:
    pass
import tempfile
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, APP)
TMP = tempfile.mkdtemp(prefix="bf_scripts_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"

import pdfplumber                                                     # noqa: E402

import bf_script                                                      # noqa: E402
import bf_pdf                                                         # noqa: E402
from bf_build import build_preview, run_build                         # noqa: E402
from bf_core import DEFAULTS, apply_info, load_book                   # noqa: E402

FAILS, SKIPS = [], []


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


def skip(msg):
    print("SKIP  " + msg, flush=True)
    SKIPS.append(msg)


check(bf_script.SHAPING, "HarfBuzz (uharfbuzz) is installed, so the PDF can shape text")
check(bf_script.BIDI, "right-to-left order is available to ReportLab (python-bidi)")


def build(md, lang, **kw):
    d = tempfile.mkdtemp(dir=TMP)
    p = os.path.join(d, "book.md")
    with open(p, "w", encoding="utf-8") as f:
        f.write(md)
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=d, source_mode="file", source_path=p, fmt_pdf=True, fmt_impose=False,
             page_size="Custom", custom_w=5.5, custom_h=8.5, book_language=lang, toc=False, title_page=False,
             font_family="EB Garamond")
    s.update(kw)
    logs = []
    book = apply_info(load_book(s), s)
    _f, made, _n = run_build(book, s, logs.append)
    return s, book, made, logs


def drawable(logs):
    return not any("aren't in any installed font" in l for l in logs)


def page_lines(pdf_path, pages=None):
    """[(page, [chars of a line, left to right])] - the body text's lines."""
    out = []
    with pdfplumber.open(pdf_path) as pdf:
        for pi, pg in enumerate(pdf.pages):
            if pages is not None and pi not in pages:
                continue
            rows = {}
            for c in pg.chars:
                rows.setdefault(round((pg.height - c["matrix"][5]) * 2), []).append(c)
            for k in sorted(rows):
                out.append((pi, sorted(rows[k], key=lambda c: c["x0"])))
    return out


def line_text(chars):
    t = ""
    for i, c in enumerate(chars):
        if i and c["x0"] - chars[i - 1]["x1"] > 1.2:
            t += " "
        t += c["text"]
    return t


# ---- 1. Hindi and Bengali: shaped
for name, lang, word, heading in (("Hindi", "hi", "क्षत्रिय", "अध्याय"), ("Bengali", "bn", "ক্ষ্মা", "অধ্যায়")):
    md = f"# {heading}\n\n" + (f"{word} " * 6 + "\n\n") * 3
    s, book, made, logs = build(md, lang)
    if not drawable(logs):
        skip(f"{name}: no font on this computer has its letters")
        continue
    pr = next(m for m in made if m.endswith("Print.pdf"))
    lines = [line_text(ch) for _p, ch in page_lines(pr)]
    words = [w for l in lines for w in l.split() if not w.isascii() and len(w) < len(word)]
    check(len(words) >= 6, f"{name}: “{word}” ({len(word)} letters) is drawn with fewer, joined shapes "
                           f"(shaped: {len(words)} times, e.g. {len(words[0]) if words else '-'} glyphs)")
    import uharfbuzz as hb
    from reportlab.pdfbase import pdfmetrics
    # (the font the PDF drew the word with: the one the log names - a Mac has two with these letters, and the book's
    # language decides which is used)
    used = {f.strip() for m in logs if "so they were drawn with:" in m for f in m.split(":", 1)[1].split(",")}
    fb = [f for f, fam in bf_pdf.FALLBACK_NAMES.items() if fam in used and any(ord(c) in bf_pdf._cmap(f) for c in word)]
    if fb:
        f = pdfmetrics.getFont(fb[0])
        face = hb.Face(open(f.face.filename, "rb").read())
        buf = hb.Buffer()
        buf.add_str(word)
        buf.guess_segment_properties()
        hb.shape(hb.Font(face), buf, {"kern": True, "liga": True})
        check(any(len(w) == len(buf.glyph_infos) for w in words),
              f"{name}: the PDF has HarfBuzz's own {len(buf.glyph_infos)} glyphs for the word ({fb[0]})")
    pv = build_preview(apply_info(load_book(s), s), s, lambda m: None)
    check([line_text(ch) for _p, ch in page_lines(pv["pdf"])] == lines, f"{name}: the preview is the print PDF")
    s2, _b, made2, _l = build(md, lang, fmt_impose=True, imp_layout="Folio - 2 pages per side")
    with pdfplumber.open(next(m for m in made2 if "Imposed" in m)) as pdf:
        imposed = "".join(c["text"] for pg in pdf.pages for c in pg.chars)
    check(words[0] in imposed.replace(" ", "") if words else False, f"{name}: the imposed sheets have the shaped text")

# ---- 2. right-to-left: joined letters and the bidi order (python-bidi's get_display is the reference)
from bidi import get_display                                          # noqa: E402

RTL = (("Hebrew", "Auto", "ספר קטן מאוד עם המספר 42 והמילה BookForge בסוף"),
       ("Arabic", "Auto", "كتاب صغير جدا فيه الرقم 42 والكلمة BookForge في الوسط"),
       ("Shahmukhi", "pa-Arab-PK", "ایہہ نکی کتاب 2026 وچ BookForge نال بنی"))
for name, lang, sentence in RTL:
    md = "# 1\n\n" + sentence + "\n\nEnglish words around " + sentence.split()[1] + " " + sentence.split()[2] + \
         " in the middle, and then a long tail of plain English words so that this line is justified to the full " \
         "width of the text area like every other line.\n"
    s, book, made, logs = build(md, lang, align="Left", custom_w=8.5, custom_h=11)
    if not drawable(logs):
        skip(f"{name}: no font on this computer has its letters")
        continue
    pr = next(m for m in made if m.endswith("Print.pdf"))
    lines = [ch for _p, ch in page_lines(pr) if any(not c["text"].isascii() for c in ch)]
    got = [unicodedata.normalize("NFKC", line_text(ch)) for ch in lines]
    want = [get_display(sentence, base_dir="R"),
            get_display("English words around " + sentence.split()[1] + " " + sentence.split()[2] + " in the middle,",
                        base_dir="L")]

    # (a font may draw two letters with the same joined shape - Arabic yeh and Farsi yeh, heh and heh doachashmee,
    # kaf and keheh - and the PDF then names that shape by either letter: Windows' fonts do. They count as one.)
    SAME_SHAPE = str.maketrans({"\u06cc": "\u064a", "\u06be": "\u0647", "\u06c1": "\u0647", "\u06a9": "\u0643"})

    def words(t):
        # (a joined letter's shape can start a little left of its neighbour's, and a shape with no Unicode letter
        # of its own - a ligature - has a private code: the letters of a word are compared as a set, without those)
        return [frozenset(c for c in w.translate(SAME_SHAPE) if not "\ue000" <= c <= "\uf8ff")
                if not w.isascii() else w for w in t.split() if w]

    def same(a, b):
        return len(a) == len(b) and all(x == y if isinstance(x, str) else (isinstance(y, frozenset) and x <= y)
                                        for x, y in zip(a, b))

    pua = any("" <= c <= "" for t in got for c in t)
    letters = sum(1 for c in sentence if not c.isascii() and not c.isspace())
    readable = sum(1 for c in got[0] if not c.isascii() and not c.isspace() and not "" <= c <= "")
    if readable < 0.6 * letters:
        # (some fonts - Geeza Pro on a Mac - draw these letters with shapes that have no letter code, so the PDF's
        # text gives back only some of them and their order can't be read back from it)
        fonts = sorted({f.strip() for m in logs if "so they were drawn with:" in m
                        for f in m.split(":", 1)[1].split(",")})
        skip(f"{name}: the bidi order can't be read back from this PDF - its font ({', '.join(fonts)}) gives back "
             f"{readable} of the {letters} letters as text ({got[0][:30]}...)")
    else:
        check(same(words(got[0]), words(want[0])), f"{name}: a right-to-left sentence with a number and a Latin "
                                                    f"word is drawn in bidi order ({got[0][:40]}...)")
        check(words(got[1])[:3] == ["English", "words", "around"] and same(words(got[1])[3:5], words(want[1])[3:5]),
              f"{name}: an English paragraph with {name} words reads left to right around them")
    right, left = max(c["x1"] for c in lines[0]), min(c["x0"] for c in lines[0])
    # (the first line of a paragraph is set in from the right, where it starts: until 3.1.0 the space was left at its other end)
    edge = (8.5 - float(s["margin_outer"]) - float(s["indent"])) * 72
    eleft = min(c["x0"] for c in lines[1])
    check(abs(right - edge) < 1.5 and left > eleft + 20,
          f"{name}: a right-to-left paragraph set as “Left” is aligned on the right (starts at {right:.1f}, the "
          f"text area at {edge:.1f})")
    if name != "Hebrew":
        joined = sum(1 for t in got for c in t if "ﭐ" <= c <= "﻿" or "" <= c <= "")
        raw = sum(1 for ch in lines for c in ch if "ﭐ" <= c["text"] <= "﻿" or "" <= c["text"] <= "")
        check(raw > 5, f"{name}: the letters are joined (contextual forms: {raw})")

def ch_hang(r, edge):
    """A line whose full stop or comma hangs in the margin (by less than one character)."""
    return r - edge < 13


# ---- 3. Chinese and Japanese line breaking
CJK_TEXT = (("Chinese", "zh-Hans", "这是一本用中文写的小书。我们正在测试中文的换行规则：“引号”不能出现在行首或行尾的错误位置；"
                                   "标点符号如，。！？也不能在行首。English words 与数字 2026 应该保持完整。"),
            ("Japanese", "ja", "吾輩は猫である。名前はまだ無い。「どこで生れたかとんと見当がつかぬ」と言った。何でも薄暗い"
                               "じめじめした所で、ニャーニャー泣いていた事だけは記憶している。BookForge という名前も混ざる。"))
for name, lang, para in CJK_TEXT:
    s, book, made, logs = build("# 1\n\n" + (para * 2 + "\n\n") * 4, lang)
    if not drawable(logs):
        skip(f"{name}: no font on this computer has its characters")
        continue
    pr = next(m for m in made if m.endswith("Print.pdf"))
    lines = [ch for _p, ch in page_lines(pr) if any(ord(c["text"][0]) > 0x2e80 for c in ch)]
    bad_start = [line_text(ch)[:3] for ch in lines[1:] if ch[0]["text"] in bf_script.NO_START]
    bad_end = [line_text(ch)[-3:] for ch in lines if ch[-1]["text"] in bf_script.NO_END]
    split = [i for i in range(len(lines) - 1) if re.match(r"[A-Za-z0-9]", lines[i][-1]["text"]) and
             re.match(r"[A-Za-z0-9]", lines[i + 1][0]["text"])]
    check(not bad_start and not bad_end, f"{name}: no line starts with a closing mark or ends with an opening one "
                                         f"({len(lines)} lines; {bad_start[:2]} {bad_end[:2]})")
    check(not split, f"{name}: no Latin word or number is cut between two lines")
    rights = [max(c["x1"] for c in ch) for ch in lines]
    from collections import Counter
    edge = Counter(round(r) for r in rights).most_common(1)[0][0]      # (the text area's right edge)
    full = [r for r in rights[:-1] if abs(r - edge) < 1.5 or (r > edge and ch_hang(r, edge))]
    check(len(full) >= len(rights) // 2, f"{name}: justified lines reach the right margin ({len(full)} of "
                                         f"{len(rights)})")

# ---- 3b. Chinese / Japanese lines with a line break or a picture in them (Phase 9 regression: the line breaking
# stopped with a TypeError at a <br/> or a picture inside CJK text)
for name, lang, para in CJK_TEXT:
    md = "# 1\n\n" + para[:30] + "\n" + para[30:60] + "\n" + para[60:] + "\n\n" + ("\U0001F600" + para) * 2 + "\n"
    try:
        s, book, made, logs = build(md, lang, preserve_breaks=True)
        ok = any(m.endswith("Print.pdf") for m in made)
    except Exception as e:                                           # noqa: BLE001
        ok, logs = False, [repr(e)]
    if not drawable(logs):
        skip(f"{name}: no font on this computer has its characters")
        continue
    check(ok, f"{name}: a paragraph with line breaks (poetry) and an emoji in it is set ({logs[-1][:60] if not ok else 'ok'})")

# ---- 4. a Latin-script book is set as before
from reportlab.lib.styles import ParagraphStyle                       # noqa: E402
st = ParagraphStyle("x", fontName="Times-Roman")
check(bf_script.style_for(st, "Plain text, café, naïve, Ελληνικά, Русский") is st,
      "Latin, Greek and Cyrillic paragraphs keep their own style (nothing shaped or reordered)")
w = [10.0, (type("F", (), {"fontName": "Times-Roman", "fontSize": 10})(), "word")]
check(bf_script._shape_word(w) is w, "a Latin word is never shaped")

print(f"\n{len(FAILS)} failure(s), {len(SKIPS)} skipped")
sys.exit(1 if FAILS else 0)
