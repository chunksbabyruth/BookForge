"""UI Phase 11: Find & replace with emoji and other Unicode (the crash Robert found).

The cause (two parts, both fixed at the root, in bf_ui_shell.text_search):
- Tk 8.6's case-insensitive search of plain words - what Find used when "Match capitals" is off, the default - crashes
  the whole program (a segmentation fault, no error message) when the chapter or the words hold a character outside
  Unicode's Basic Multilingual Plane: an emoji, a flag, a skin tone. Its regular-expression search doesn't; the words
  are now searched as a regular expression that matches them literally (special characters escaped).
- Tk 8.6 keeps such a character as two units (line.column positions, the search's match length) but "+1c" steps over
  the whole of it, while Python counts one: lengths from Python cut an emoji in half (a selection one character too
  long or short, half an emoji deleted). The match's end is now checked against the text.
The Help window's search used the same crashing search; it uses the same fix.

Checked, in a chapter holding standard emoji, a ZWJ family, flags, skin tones, accents, Greek, Russian, Japanese,
Hebrew, Arabic, the special characters of a regular expression, bold text and a picture:
- Find (Match capitals off and on), Find next through every match and round again, Replace, Replace all: the right
  words selected and replaced, every match found (as Python counts them), no character cut in half (no lone surrogate),
  a picture's label never found or changed, bold text stays bold.
- Undo puts the chapter back exactly (text and formatting), Redo applies it again.
- Kept in the book, saved in a project and opened again: the same text, the picture still there.
- The Help window's search: an emoji or any of these words don't crash it; it finds words.
- bf_ui_shell.text_search itself on a plain Text box, the same cases.
Run: python tests/test_editor_unicode.py   (needs a display; skips without one)"""
import os
import re
import sys
try:
    sys.stdout.reconfigure(errors="backslashreplace")     # (a Windows console can't show every letter printed)
except Exception:
    pass
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
TMP = tempfile.mkdtemp(prefix="bf_unicode_")
os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
FAILS = []


def check(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg)
    if not ok:
        FAILS.append(msg)


try:
    import tkinter as tk
    r = tk.Tk()
    r.destroy()
except Exception as e:
    print(f"SKIP  no display ({e})\n\n0 failure(s)")
    sys.exit(0)

import BookForge as BF                 # noqa: E402
import bf_edit                         # noqa: E402
import bf_help                         # noqa: E402
import bf_theme as th                  # noqa: E402
import bf_ui_shell as shell            # noqa: E402
from PIL import Image                  # noqa: E402

BF.messagebox.showinfo = BF.messagebox.showwarning = BF.messagebox.showerror = lambda *a, **k: None
BF.messagebox.askyesno = lambda *a, **k: True
CHOSEN = [""]
BF.filedialog.asksaveasfilename = lambda *a, **k: CHOSEN[0]
BF.filedialog.askopenfilename = lambda *a, **k: CHOSEN[0]

FAM, FLAG_US, FLAG_JP, THUMB = "\U0001F468\u200d\U0001F469\u200d\U0001F467", "\U0001F1FA\U0001F1F8", \
    "\U0001F1EF\U0001F1F5", "\U0001F44D"
SMILE, FIRE = "\U0001F600", "\U0001F525"
P1 = f"Start bold {SMILE} text then {SMILE} again and {SMILE}."         # (the middle words are bold, below)
P2 = f"Family {FAM} and {FAM}, flags {FLAG_US} {FLAG_JP} {FLAG_US}, thumbs {THUMB}\U0001F3FD {THUMB}\U0001F3FF {THUMB}."
P3 = "Accents café CAFÉ Café naïve Ångström ÅNGSTRÖM."
P4 = "Greek Ελληνικά ΕΛΛΗΝΙΚΆ, Russian русский РУССКИЙ, Japanese 日本語 日本語, Hebrew עברית, Arabic العربية."
P5 = "Specials cost $5 (1) a.b [x] c:\\path *star* ^caret | pipe {brace} ?q +plus."
P6 = f"The end {FIRE} {SMILE}{SMILE}{SMILE}."
pic = os.path.join(TMP, "harbour.png")
Image.new("RGB", (300, 200), (30, 90, 140)).save(pic)
BOOK = os.path.join(TMP, "Unicode Book.html")
with open(BOOK, "w", encoding="utf-8") as f:
    p1 = P1.replace(f"bold {SMILE} text", f"<b>bold {SMILE} text</b>")
    f.write('<html><head><meta charset="utf-8"><title>Unicode Book</title></head><body>'
            f"<h2>Chapter 1</h2><p>{p1}</p><p>{P2}</p><p>{P3}</p>"
            f'<p><img src="harbour.png" alt="The harbour {SMILE}"/></p>'
            f"<p>{P4}</p><p>{P5}</p><p>{P6}</p><h2>Chapter 2</h2><p>Plain text {SMILE}.</p></body></html>")

# ---------------------------------------------------------------- 1. the search itself, on a plain Text box
print("== bf_ui_shell.text_search ==")
root = tk.Tk()
t0 = tk.Text(root)
ALL = "\n".join((P1, P2, P3, P4, P5, P6))
t0.insert("1.0", ALL)
for pat in (SMILE, FAM, "\U0001F469", FLAG_US, THUMB + "\U0001F3FD", THUMB, "café", "CAFÉ", "ångström", "русский",
            "ΕΛΛΗΝΙΚΆ", "日本語", "עברית", "العربية", "$5", "(1)", "a.b", "[x]", "c:\\path", "*star*", "^caret", "|",
            "{brace}", "?q", "+plus", "zzz", FIRE):
    for nocase in (True, False):
        found, at = [], "1.0"
        while True:
            a, b = shell.text_search(t0, pat, at, nocase=nocase)
            if not a:
                break
            found.append(t0.get(a, b))
            at = b
        want = re.findall(re.escape(pat), ALL, flags=re.IGNORECASE if nocase else 0)
        same = [x.casefold() for x in found] == [x.casefold() for x in want] if nocase else found == want
        check(same, f"text_search {pat!r} {'any capitals' if nocase else 'exact'}: {len(found)} found, as Python "
                    f"({len(want)})")
root.destroy()

# ---------------------------------------------------------------- 2. the Book Editor's Find & replace
app = BF.App()
app._no_save = True
app.geometry("1400x900+0+0")
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-600:])


def pump(t=0.25):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.01)


def idle():
    pump(0.2)
    while app.busy:
        app.update()
        time.sleep(0.03)
    pump(0.4)


app.var("include_images").set(True)
app.var("source_path").set(BOOK)
app.scan(force=True)
idle()
app.shelf.select(th.tab_index("edit"))
idle()
ed = app.editor
ed.select(0)
pump(0.3)
t = ed.txt
ed.find_window()
pump(0.3)
fv, rv, find, replace, replace_all = ed.find_funcs


def walk(w):
    yield w
    for c in w.winfo_children():
        yield from walk(c)


box = next(w for w in walk(ed.find_win) if w.winfo_class() == "TCheckbutton")     # (Match capitals)
case_var = box.cget("variable")


def set_case(on):
    app.setvar(str(case_var), 1 if on else 0)


def text():
    return t.get("1.0", "end-1c")


def label_text():
    return [t.get(a, b) for a, b in zip(t.tag_ranges("pl")[::2], t.tag_ranges("pl")[1::2])]


def plain(s):
    """The chapter's text without the picture's label (Find never looks there)."""
    for lab in label_text():
        s = s.replace(lab, "\u0000")
    return s


def bold_text():
    out = []
    for tag in t.tag_names():
        if tag == "f_b":                                    # (the editor's bold)
            r = t.tag_ranges(tag)
            out += [t.get(a, b) for a, b in zip(r[::2], r[1::2])]
    return out


def no_halves(s):
    return not any(0xD800 <= ord(c) <= 0xDFFF for c in s)


orig_read, orig_text, orig_labels = ed.read(), text(), label_text()
pics0 = len(ed._pics())
check(pics0 == 1 and orig_labels and no_halves(orig_text), f"the chapter is loaded with its picture ({pics0}), "
                                                           f"no half characters")
bold0 = bold_text()
check(any(SMILE in b for b in bold0), f"the bold words hold an emoji {bold0}")

CASES = [  # (find, replace with, match capitals)
    (SMILE, "X", False), (SMILE, "\U0001F642", True), (FAM, "family", False), ("\U0001F469", "W", False),
    (FLAG_US, FLAG_JP, False), (THUMB + "\U0001F3FD", "+1", True), (THUMB, "\U0001F44E", False),
    ("café", "coffee", False), ("CAFÉ", "Kaffee", True), ("ångström", "Å", False), ("русский", "Russian", False),
    ("ΕΛΛΗΝΙΚΆ", "Greek", False), ("日本語", "Nihongo", True), ("עברית", "Ivrit", False), ("العربية", "Arabiya", False),
    ("(1)", "(one)", False), ("a.b", "a-b", True), ("$5", "€5", False), ("[x]", "[y]", False), ("c:\\path", "D:", False),
    ("*star*", "★", False), ("{brace}", "{}", False), ("?q", "¿q", False), (FIRE, "fire", True),
    (SMILE + SMILE, "two", False), ("harbour", "sea", False)]
for pat, rep, exact in CASES:
    name = f"{pat!r} → {rep!r} ({'Match capitals' if exact else 'any capitals'})"
    set_case(exact)
    fv.set(pat)
    rv.set(rep)
    flags = 0 if exact else re.IGNORECASE
    want = [m.start() for m in re.finditer(re.escape(pat), plain(orig_text), flags)]
    # Find, then Find next round every match and back to the first
    t.mark_set("insert", "1.0")
    seen = []
    for _i in range(len(want) + 1):
        p = find()
        pump(0.02)
        if not p:
            break
        got = t.get("sel.first", "sel.last")
        seen.append((t.index("sel.first"), got))
    ok_sel = all((g == pat) if exact else (g.casefold() == pat.casefold()) for _p, g in seen)
    round_ok = (len(seen) == len(want) + 1 and seen[0][0] == seen[-1][0]) if want else not seen
    check(ok_sel and round_ok and no_halves(text()),
          f"{name}: Find / Find next select each of the {len(want)} matches and come round again "
          f"{[g for _p, g in seen][:3]}")
    if not want:
        check(text() == orig_text and label_text() == orig_labels, f"{name}: not in the text (a picture's label "
                                                                   f"isn't text): nothing changes")
        continue
    # Replace one
    t.mark_set("insert", "1.0")
    find()
    replace()
    pump(0.05)
    one = text()
    expect_one = len(re.findall(re.escape(pat), plain(one), flags))
    check(no_halves(one) and expect_one == len(want) - 1 + len(re.findall(re.escape(pat), rep, flags)) and
          label_text() == orig_labels, f"{name}: Replace changes one match, nothing cut in half")
    # Replace all
    replace_all()
    pump(0.05)
    after = text()
    expect = re.sub(re.escape(pat), lambda m: rep, plain(orig_text), flags=flags)
    check(plain(after) == expect and no_halves(after) and label_text() == orig_labels and len(ed._pics()) == pics0,
          f"{name}: Replace all gives exactly the text Python's replace gives; the picture and its label kept")
    if pat == SMILE and not exact:             # (the bold words hold one)
        check(any("bold" in b and rep in b for b in bold_text()), f"{name}: the bold words are still bold "
                                                                  f"{bold_text()}")
    # Undo back to the start, Redo, Undo
    for _i in range(4):
        ed.undo()
    pump(0.05)
    check(ed.read() == orig_read and text() == orig_text, f"{name}: Undo puts the chapter back exactly (text and "
                                                          f"formatting)")
    ed.redo()
    ed.redo()
    pump(0.05)
    check(plain(text()) == expect, f"{name}: Redo applies the replacements again")
    for _i in range(4):
        ed.undo()
    pump(0.05)
    if ed.read() != orig_read:
        ed._restore((orig_read, "1.0"))
check(not errors, f"no window errors {errors[:1]}")

# ---------------------------------------------------------------- 3. kept, saved, opened again
print("== kept and saved ==")
set_case(False)
fv.set(SMILE)
rv.set("\U0001F642 ok")
replace_all()
pump(0.1)
final = text()
check(app._commit_editor(), "the replaced chapter is kept in the book")
ch = app.book.chapters[0]
words = bf_edit.blocks_to_paras(ch.blocks)
flat = " ".join(str(x) for x in words)
check(SMILE not in flat.replace(f"The harbour {SMILE}", "") and "\U0001F642 ok" in flat and no_halves(flat),
      "the book's chapter holds the new words, no half characters")
proj = os.path.join(TMP, "unicode.bookforge")
CHOSEN[0] = proj
check(app.save_project_dialog() and os.path.exists(proj), "saved as a project")
app.open_project(proj, ask=False)
idle()
app.shelf.select(th.tab_index("edit"))
idle()
app.editor.select(0)
pump(0.3)
again = app.editor.txt.get("1.0", "end-1c")
check(again == final and len(app.editor._pics()) == pics0, "opened again: the same text, the picture still there")

# ---------------------------------------------------------------- 4. the Help window's search
print("== Help search ==")
bf_help.open_help(app)
pump(0.5)
hobj = getattr(app, "_help_win", None)
check(hobj is not None, "the Help window is open")
if hobj is not None:
    for q in (SMILE, FAM, FLAG_US, "café", "русский", "Ctrl"):
        hobj.q.set(q)
        hobj._mark()
        pump(0.1)
    check(len(hobj._matches) > 0, f"Help search: an emoji and other words don't crash it; 'Ctrl' is found "
                                  f"({len(hobj._matches)})")
check(not errors, f"no window errors {errors[:1]}")
app.destroy()
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
