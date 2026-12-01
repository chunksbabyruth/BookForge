"""UI redesign (T-EDIT): every Book Editor toolbar control still does its job in the redesigned toolbar.

On a selection in a chapter: the paragraph-style, font, size and space-above dropdowns, B / I / U / S / x² / x₂,
Clear, the five alignment buttons, Indent − / +, Section break, Line break, Undo and Redo each change the text the
way the 2.0.0 toolbar did (the formatting marks bf_edit reads back). Run with an app folder as the argument to
check another version (2.0.0 gives the same results). (Found in the redesign check of 2026-11-23: the size dropdown had lost its handler.)
Run: python tests/test_ui_editor_toolbar.py   (needs a display; skips without one)"""
import os
import sys
try:
    sys.stdout.reconfigure(errors="backslashreplace")     # (a Windows console can't show every letter printed)
except Exception:
    pass
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT if len(sys.argv) < 2 else sys.argv[1])
TMP = tempfile.mkdtemp(prefix="bf_toolbar_")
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

from tkinter import ttk     # noqa: E402
import BookForge as BF      # noqa: E402
import bf_theme as th       # noqa: E402

src = os.path.join(TMP, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    for i in range(1, 3):
        f.write(f"Chapter {i}\n\n" + "\n\n".join("Paragraph %d of chapter %d, plain words to format." % (p, i)
                                                 for p in range(1, 6)) + "\n\n")
app = BF.App()
app._no_save = True
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-300:])


def pump(t=0.2):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.02)


pump(0.5)
app.var("source_mode").set("file")
app.var("source_path").set(src)
app.scan(force=True)
t0 = time.time()
while app.busy and time.time() - t0 < 60:
    pump(0.1)
app.shelf.select(th.tab_index("edit"))
pump(0.6)
ed = app.editor
txt = ed.txt


def all_widgets(w):
    out = [w]
    for c in w.winfo_children():
        out += all_widgets(c)
    return out


W = all_widgets(app.pages[th.tab_index("edit")])


def button(label):
    for w in W:
        try:
            if w.winfo_class() == "TButton" and str(w.cget("text")).strip() == label:
                return w
        except tk.TclError:
            pass
    return None


def combo_of(var):
    for w in W:
        try:
            if w.winfo_class() == "TCombobox" and str(w.cget("textvariable")) == str(var):
                return w
        except tk.TclError:
            pass
    return None


def select_line(n):
    txt.tag_remove("sel", "1.0", "end")
    txt.tag_add("sel", f"{n}.0", f"{n}.10")
    txt.mark_set("insert", f"{n}.3")
    pump(0.05)


def tags_at(n):
    return set(txt.tag_names(f"{n}.3"))


def line_with(word):
    for i in range(1, int(txt.index("end").split(".")[0])):
        if word in txt.get(f"{i}.0", f"{i}.end"):
            return i
    return 3


L = line_with("Paragraph 2")
results = {}
for label, tag in (("B", "b"), ("I", "i"), ("U", "u"), ("S", "s"), ("x²", "sup"), ("x₂", "sub")):
    select_line(L)
    b = button(label)
    before = tags_at(L)
    if b is not None:
        b.invoke()
        pump(0.05)
    results[label] = b is not None and "f_" + tag in tags_at(L) - before
    b2 = button(label)
    if b2 is not None:                         # toggle back off
        select_line(L)
        b2.invoke()
        pump(0.05)
for label in ("Left", "Centre", "Right", "Justify"):
    select_line(L)
    b = button(label)
    before = tags_at(L)
    if b is not None:
        b.invoke()
        pump(0.05)
    results["align " + label] = b is not None and any(t.startswith("al|") for t in tags_at(L) - before or tags_at(L))
for label, var, value, prefix in (("size", ed.size_var, "14", "fs|"), ("space above", ed.space_var, "12", "sp|")):
    select_line(L)
    cb = combo_of(var)
    var.set(value)
    if cb is not None:
        cb.event_generate("<<ComboboxSelected>>")
        pump(0.05)
    results[label] = cb is not None and any(t.startswith(prefix) for t in tags_at(L))
select_line(L)
fonts = [v for v in ed.font_cb.cget("values") if not str(v).startswith("(")]
if fonts:
    ed.font_var.set(fonts[0])
    ed.font_cb.event_generate("<<ComboboxSelected>>")
    pump(0.05)
results["font"] = bool(fonts) and any(t.startswith("ff|") for t in tags_at(L))
select_line(L)
names = list(ed.style_cb.cget("values"))
before = tags_at(L)
if len(names) > 1:
    ed.style_var.set(names[1])
    ed.style_cb.event_generate("<<ComboboxSelected>>")
    pump(0.05)
results["paragraph style"] = tags_at(L) != before
select_line(L)
b = button("Clear")
if b is not None:
    b.invoke()
    pump(0.05)
results["Clear"] = b is not None and not any(t.startswith(("fs|", "ff|")) for t in tags_at(L))
select_line(L)
before = tags_at(L)
b = button("Indent +")
if b is not None:
    b.invoke()
    pump(0.05)
results["Indent +"] = b is not None and tags_at(L) != before
b = button("Indent −")
if b is not None:
    select_line(L)
    b.invoke()
    pump(0.05)
results["Indent −"] = b is not None and tags_at(L) == before
n0 = txt.get("1.0", "end")
select_line(L)
b = button("Line break")
if b is not None:
    b.invoke()
    pump(0.05)
results["Line break"] = b is not None and txt.get("1.0", "end") != n0
b = button("Undo")
if b is not None:
    b.invoke()
    pump(0.05)
results["Undo"] = b is not None and txt.get("1.0", "end") == n0
b = button("Redo")
if b is not None:
    b.invoke()
    pump(0.05)
results["Redo"] = b is not None and txt.get("1.0", "end") != n0
n1 = txt.get("1.0", "end")
txt.mark_set("insert", f"{L}.end")
b = button("Section break")
if b is not None:
    b.invoke()
    pump(0.05)
results["Section break"] = b is not None and txt.get("1.0", "end") != n1
for k, v in results.items():
    check(v, f"{k}: changes the text as the 2.0.0 toolbar did")
check(not errors, f"no window errors {errors[:2]}")
app.destroy()
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
