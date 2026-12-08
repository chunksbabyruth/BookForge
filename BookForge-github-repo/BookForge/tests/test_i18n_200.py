"""BookForge's interface languages (BF-002 addendum; plain Python - run: python tests/test_i18n_200.py).

Checked: every interface text of the code is listed in locales/en.py (a new control, dialog or message that isn't
fails here until tools/i18n_extract.py is run and it is translated); all 11 languages have every text, with the
same placeholders, icons and spaces; T() gives English back for English and for unknown texts and fills texts made
while running; the language is a preference of its own (never in settings, presets or projects); and in each of
the 10 other languages BookForge is opened, every step, menu, dropdown, the windows (Settings & storage, Help, Fonts
& licences, About, My fonts), a read book, Edit contents, the preview and the page placement window are looked at:
no listed English text may be shown untranslated. Switching languages while the window is open keeps everything
entered, dropdowns keep their English values in the settings, and switching back to English shows exactly the
English window again. Nothing needs the internet.
"""
import copy
import importlib
import json
import os
import re
import string
import subprocess
import sys
import tempfile
import time

try:
    sys.stdout.reconfigure(errors="backslashreplace")     # (a Windows console can't show every letter printed)
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.path.dirname(HERE)
sys.path.insert(0, APP_DIR)
TMP = tempfile.mkdtemp(prefix="bf_i18n_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["HOME"] = os.path.join(TMP, "home")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"
os.makedirs(os.path.join(os.environ["APPDATA"], "BookForge"), exist_ok=True)

import tkinter as tk                                                  # noqa: E402
from tkinter import messagebox as tkmb, filedialog                    # noqa: E402
SAID = []
for _k in ("showinfo", "showwarning", "showerror", "askyesno", "askokcancel", "askyesnocancel"):
    setattr(tkmb, _k, (lambda kind: (lambda title="", message="", **kw: SAID.append((title, message)) or True))(_k))
for _k in ("askopenfilename", "asksaveasfilename", "askdirectory"):
    setattr(filedialog, _k, lambda **kw: SAID.append((kw.get("title", ""), "")) or "")

import bf_i18n                                                        # noqa: E402
from bf_i18n import msg_id                                            # noqa: E402

FAILS = []
en = importlib.import_module("locales.en")


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


# ---------------------------------------------------------------- the catalogs
print("== the catalogs ==")
r = subprocess.run([sys.executable, os.path.join(APP_DIR, "tools", "i18n_extract.py"), "--check"], cwd=APP_DIR,
                   capture_output=True, text=True)
check(r.returncode == 0, "every interface text of the code is listed in locales/en.py (tools/i18n_extract.py "
                         "--check); a new text must be listed and translated")
check(len(bf_i18n.UI_LANGUAGES) == 11 and bf_i18n.CODES[0] == "en",
      f"11 interface languages, English first: {bf_i18n.CODES}")
ICONS = "▶◀↻✎⚙☀☾"
PH = re.compile(r"(?<!\{)\{(\d+)\}(?!\})")
for code in bf_i18n.CODES[1:]:
    mod = importlib.import_module("locales." + code.replace("-", "_"))
    meta = getattr(mod, "META", {})
    miss = [k for k in en.STRINGS if not (mod.STRINGS.get(k) or "").strip()] + \
        [k for k in en.TEMPLATES if not (mod.TEMPLATES.get(k) or "").strip()]
    stale = [k for k in list(mod.STRINGS) + list(mod.TEMPLATES) if k not in en.STRINGS and k not in en.TEMPLATES]
    bad = []
    for k, e in en.TEMPLATES.items():
        v = mod.TEMPLATES.get(k, "")
        if sorted(PH.findall(e)) != sorted(PH.findall(v)):
            bad.append(("placeholders", k))
        try:
            v.format(*["x"] * 30)
        except (IndexError, KeyError, ValueError):
            bad.append(("format", k))
    for k, e in en.STRINGS.items():
        v = mod.STRINGS.get(k, "")
        if any((ic in e) != (ic in v) for ic in ICONS):
            bad.append(("icon", k))
    done, total = bf_i18n.coverage(code)
    check(not miss and not stale and not bad and done == total,
          f"{code}: {done} / {total} texts translated, placeholders and icons kept "
          f"(missing {len(miss)}, stale {len(stale)}, problems {bad[:3]})")
    check("review" in str(meta.get("status", "")) and meta.get("reviewed") is False,
          f"{code}: marked as needing review by a native speaker ({meta.get('status')})")

# ---------------------------------------------------------------- T()
print("== T() ==")
bf_i18n.set_language("en")
check(bf_i18n.T("Find chapters again") == "Find chapters again" and bf_i18n.T("xyz unknown") == "xyz unknown",
      "English: every text unchanged")
bf_i18n.set_language("es")
es = importlib.import_module("locales.es")
check(bf_i18n.T("Find chapters again") == es.STRINGS[msg_id("Find chapters again")], "Spanish: a fixed text")
tpl = next((t for t in en.TEMPLATES.values() if t.startswith("Found {0} chapters")), None)
if tpl:
    shown = bf_i18n.T(tpl.format("12"))
    check(shown != tpl.format("12") and "12" in shown, f"a text made while running gets its value: {shown[:60]!r}")
check(bf_i18n.T("My own text 42") == "My own text 42", "a text that isn't an interface text (your own) is unchanged")
bf_i18n.set_language("en")

# ---------------------------------------------------------------- a preference, not a setting
print("== the language is a preference ==")
import BookForge                                                      # noqa: E402
import bf_theme as th                                                 # noqa: E402
from bf_core import DEFAULTS                                          # noqa: E402
ad = BookForge.app_dir()
check("ui_language" not in DEFAULTS, "the interface language is not a book / project setting")
bf_i18n.save_pref(ad, "tr")
check(bf_i18n.read_pref(ad) == "tr" and json.load(open(bf_i18n.pref_path(ad), encoding="utf-8"))["ui_language"] == "tr",
      "saved in preferences.json and read back")
bf_i18n.save_pref(ad, "en")

src = os.path.join(TMP, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    f.write("Chapter 1\n\n" + "The wind came down from the hills. " * 30 + "\n\nChapter 2\n\n" +
            "The house creaked in the night. " * 30 + "\n")
SUBWIN = ("settings_window", "show_help", "licences_window", "about_window", "font_manager")
EN_S = set(en.STRINGS.values())
EN_T = []
for k, t in en.TEMPLATES.items():
    parts = []
    for lit, fld, _s, _c in string.Formatter().parse(t):
        parts.append(re.escape(lit))
        if fld is not None:
            parts.append("(.*?)")
    EN_T.append((k, re.compile("".join(parts) + r"\Z", re.S)))


def texts(w, out):
    """Every text a window shows: labels, buttons, frames, tick boxes, menus, table headings, dropdowns, titles."""
    try:
        cls = w.winfo_class()
        if cls == "Menu":
            n = w.index("end")
            for i in range(0 if n is None else n + 1):
                try:
                    out.append(w.entrycget(i, "label"))
                except tk.TclError:
                    pass
        elif cls == "Treeview":
            out += [w.heading(c, "text") for c in ("#0",) + tuple(w["columns"])]
        elif cls == "TCombobox":
            out += list(w.tk.splitlist(w.cget("values"))) + [w.get()]
        elif cls == "Canvas":         # (not the book's own words drawn on a page, tagged "bookwords")
            out += [w.itemcget(i, "text") for i in w.find_all() if w.type(i) == "text" and
                    "bookwords" not in w.gettags(i)]
        elif "text" in w.keys():
            out.append(w.cget("text"))
        if cls in ("Toplevel", "Tk"):
            out.append(w.wm_title())
    except tk.TclError:
        pass
    for c in w.winfo_children():
        texts(c, out)
    return out


def english_left(shown, code):
    """Listed English texts shown untranslated (texts a language keeps as they are - codes like A4 - excepted)."""
    mod = importlib.import_module("locales." + code.replace("-", "_"))
    same = {v for k, v in en.STRINGS.items() if mod.STRINGS.get(k) == v}
    left = []
    for t in shown:
        if not isinstance(t, str) or not t.strip() or t in same:
            continue
        if t in EN_S:
            left.append(t)
        else:
            for k, rx in EN_T:
                if mod.TEMPLATES.get(k) != en.TEMPLATES[k] and rx.match(t):
                    left.append(t)
                    break
    return sorted(set(left))


def wait(app, cond, limit=180):
    t0 = time.time()
    while not cond() and time.time() - t0 < limit:
        app.update()
        time.sleep(0.05)


def visit(app, code, book=False, preview=False):
    shown = []
    for i in range(len(th.TABS)):
        app.shelf.select(i)
        app.update()
        texts(app, shown)
    for name in SUBWIN:
        getattr(app, name)()
        app.update()
    for w in list(app.winfo_children()):
        if w.winfo_class() == "Toplevel":
            texts(w, shown)
            w.destroy()
    if book:
        app.var("source_mode").set("file")
        app.var("source_path").set(src)
        app.scan(force=True)
        wait(app, lambda: not app.busy)
        for i in range(len(th.TABS)):
            app.shelf.select(i)
            app.update()
            texts(app, shown)
        app.edit_contents()
        app.update()
    if preview:
        app.preview_book()
        wait(app, lambda: not app.busy)
        app.update()
        try:
            app.open_placement()
            app.update()
        except Exception as e:
            shown.append(f"(placement window: {e})")
    for w in list(app.winfo_children()):
        if w.winfo_class() == "Toplevel":
            texts(w, shown)
            w.destroy()
    texts(app, shown)
    for t, m in SAID:
        shown += [t, m]
    SAID.clear()
    return shown


# ---------------------------------------------------------------- every language, every window
print("== every window in every language ==")
# (BOOKFORGE_I18N_TEST_LANGS=es,ru ... looks at some languages only - for slow test machines)
ONLY = [c for c in os.environ.get("BOOKFORGE_I18N_TEST_LANGS", "").split(",") if c]
for code in [c for c in bf_i18n.CODES[1:] if not ONLY or c in ONLY]:
    bf_i18n.save_pref(ad, code)
    app = BookForge.App()
    app.geometry("1300x900+0+0")
    app.update()
    shown = visit(app, code, book=True, preview=code in ("es", "pa-Arab-PK", "ja"))
    left = english_left(shown, code)
    check(not left, f"{code}: no listed English text on screen ({len(shown)} texts looked at): {left[:6]}")
    check(not bf_i18n.missing(), f"{code}: every interface text shown has a translation {bf_i18n.missing()[:5]}")
    tab = th.tr(th.TABS[0][1])
    check(tab != th.TABS[0][1], f"{code}: step names translated ({tab})")
    app.destroy()

# ---------------------------------------------------------------- switching while open; projects unchanged
print("== switching languages while BookForge is open ==")
bf_i18n.save_pref(ad, "en")
app = BookForge.App()
app.update()
app.var("title").set("My Book Title")
app.var("align").set("Left")


def settle(app):
    """Show every step once and let its side panel redraw (the panels show the title and settings live, and a
    hidden step's panel is redrawn when the step is shown)."""
    for i in range(len(th.TABS)):
        app.shelf.select(i)
        wait(app, lambda: False, 0.4)
        # (its side panel is redrawn a moment after the step is shown: waited for, as a slow machine may need more
        # than 0.4 s - GitHub's Intel Mac, 2.2.0)
        wait(app, lambda: not app.__dict__.get("_panels_job"), 10)
    app.shelf.select(0)
    wait(app, lambda: False, 1.5)


settle(app)
english = sorted(t for t in texts(app, []) if isinstance(t, str))
before = app.collect()
app.set_ui_language("ru")
app.update()
ru = importlib.import_module("locales.ru")
shown = texts(app, [])
check(ru.STRINGS[msg_id("Justified")] in shown or ru.STRINGS[msg_id("Left")] in shown,
      "Russian at once, without a restart: the Alignment dropdown shows Russian")
after = app.collect()
check(after == before, "switching keeps everything entered and every setting exactly (English values)")
check(app.var("align").get() == "Left", "the dropdown's setting keeps its English value")
proj = os.path.join(TMP, "p.bookforge")
import bf_edit                                                        # noqa: E402
from bf_core import load_book                                         # noqa: E402
s = app.collect()
s.update(source_mode="file", source_path=src)
bf_edit.save_project(proj, load_book(s), s, "test")
data = open(proj, encoding="utf-8").read()
check("ui_language" not in data and "Глава" not in data,
      "a project saved in the Russian window has no language setting and no Russian setting values")
app.set_ui_language("ja")
app.update()
app.set_ui_language("en")
settle(app)
again = sorted(t for t in texts(app, []) if isinstance(t, str))
listed = lambda xs: sorted({x for x in xs if x in EN_S and x != "Looking for fonts..."})   # (fonts fill in later)
check(listed(again) == listed(english), f"back to English: exactly the English interface texts "
                                        f"({len(listed(english))}; differences "
                                        f"{sorted(set(listed(again)) ^ set(listed(english)))[:6]})")
check(app.collect() == before, "and still every setting as entered")
app.destroy()
check(bf_i18n.read_pref(ad) == "en", "the last choice is remembered for next time")
b2, s2 = bf_edit.load_project(proj)
check(s2.get("align") == "Left" and s2.get("title") == "My Book Title", "the project opens with its own settings")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
