"""UI redesign safety check (Phase 1 onward): a CENSUS of the window. Every setting BookForge has (bf_core.DEFAULTS and
the text boxes) must be bound to a control somewhere in the real window, the menus must have all their commands, the
dropdowns must offer every choice, and a first start must show the default of every setting.
Run: python tests/test_ui_census.py   (needs a display; skips itself without one)"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
TMP = tempfile.mkdtemp(prefix="bf_census_")
os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
FAILS = []


def check(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg)
    if not ok:
        FAILS.append(msg)


try:
    import tkinter as tk
    from tkinter import ttk
    r = tk.Tk()
    r.destroy()
except Exception as e:                        # no display: nothing to count
    print(f"SKIP  no display ({e})\n\n0 failure(s)")
    sys.exit(0)

import BookForge as BF                         # noqa: E402
import bf_core, bf_impose, bf_folio, bf_pdf, bf_pictures, bf_emoji, bf_ocr   # noqa: E402,E401

app = BF.App()
app.update()
# a first start shows every default
s = app.collect()
wrong = [k for k, d in bf_core.DEFAULTS.items() if not isinstance(d, list) and s.get(k) != d]
check(not wrong, f"first start: every setting shows its default ({len(bf_core.DEFAULTS)} keys; differing: {wrong})")
check(all(s.get(k, "") == "" for k in BF.TEXT_KEYS), "first start: text boxes are empty")


def walk(w):
    yield w
    for c in w.winfo_children():
        yield from walk(c)


def bound_keys(root):
    names = {str(v): k for k, v in app.vars.items()}
    found, combos = {}, {}
    for w in walk(root):
        sw = getattr(w, "var", None)          # (UI Phase 5: an on/off switch is a drawn control holding the variable)
        if isinstance(w, tk.Canvas) and getattr(w, "bf_setting", None) and str(sw) in names:
            found.setdefault(names[str(sw)], []).append(w)
        for opt in ("variable", "textvariable"):
            try:
                v = str(w.cget(opt))
            except (tk.TclError, AttributeError):
                continue
            if v in names:
                found.setdefault(names[v], []).append(w)
                if isinstance(w, ttk.Combobox):
                    combos[names[v]] = tuple(str(x) for x in w.cget("values"))
    return found, combos


found, combos = bound_keys(app)
# windows that hold a few settings of their own: Settings & storage
before = set(app.winfo_children())
app.settings_window()
app.update()
import bf_fonts                                     # noqa: E402
fonts_dir_shown = app.var("fonts_dir").get() or bf_fonts.default_user_fonts_dir()
for w in [w for w in app.winfo_children() if w not in before]:
    for x in walk(w):                                 # the fonts folder is shown in a copy of the setting (Change...)
        if isinstance(x, ttk.Entry) and x.get() == fonts_dir_shown:
            found.setdefault("fonts_dir", []).append(x)
    f2, c2 = bound_keys(w)
    for k, ws in f2.items():
        found.setdefault(k, []).extend(ws)
    w.destroy()
for k, ws in app.texts.items():
    found.setdefault(k, []).append(ws)
# settings shown through a helper control that stores the real value (translated or converted for display)
MIRRORS = {"split_mode": "split_disp", "book_language": "lang_disp", "sheet_unit": "unit_disp", "sheet_w": "sheet_entries",
           "sheet_h": "sheet_entries", "dark_mode": "dark_btn", "custom_fonts": "font_count",
           # (2.6.0, issue #11) one choice, "When the number is inside the text area", shown with its own variable and
           # kept in these two settings (tests/test_number_choice_260.py checks the two ways between them)
           "pn_custom_over_text": "pn_inside_var", "pn_custom_wrap": "pn_inside_var"}
DATA_ONLY = {"ocr_path", "custom_font_path"}         # carried through unchanged; no control (Phase 0 inventory)
missing = []
for k, d in bf_core.DEFAULTS.items():
    if k in DATA_ONLY:
        continue
    if k in found:
        continue
    if k in MIRRORS and getattr(app, MIRRORS[k], None) is not None:
        continue
    missing.append(k)
check(not missing, f"every setting has a control ({len(bf_core.DEFAULTS) - len(DATA_ONLY)} keys + "
                   f"{len(BF.TEXT_KEYS)} text boxes; missing: {missing})")
check(all(getattr(app, m, None) is not None for m in MIRRORS.values()), "helper controls for converted settings exist")
# dropdowns offer every choice of the engine's own lists
EXPECT = {"pdf_mode": bf_core.PDF_MODES, "ocr_lang": bf_ocr.OCR_LANGUAGES, "toc_spacing": bf_pdf.TOC_SPACING,
          "page_size": list(bf_core.PAGE_SIZES), "emoji_mode": list(bf_emoji.EMOJI_MODES), "fn_place": list(bf_pdf.FN_PLACES),
          "hyph_lang": list(bf_pdf.HYPH_LANGS), "pn_position": bf_folio.POSITIONS, "pn_numerals": bf_folio.NUMERALS,
          "tp_align": bf_core.TITLE_ALIGNS, "imp_layout": bf_impose.LAYOUT_NAMES, "sig_format": bf_impose.SIG_FORMATS,
          "imp_source_rot": list(bf_impose.SOURCE_ROT), "sheet_size": list(bf_impose.SHEETS),
          "imp_scaling": bf_impose.SCALINGS, "imp_position": bf_impose.POSITIONS, "fold_side": bf_impose.FOLD_SIDES,
          "sewing_where": bf_impose.SEWING_WHERE, "paper": bf_core.PAPER_CHOICES, "cover_image_fit": bf_pictures.COVER_FITS,
          "cover_align": bf_core.COVER_ALIGNS}
for k, want in EXPECT.items():
    got = combos.get(k)
    check(got is not None and list(got) == [str(x) for x in want], f"dropdown {k}: all {len(want)} choices offered")
# menus
m = [w for w in app.winfo_children() if isinstance(w, tk.Menu)][-1]
subs = [w for w in m.winfo_children() if isinstance(w, tk.Menu)]
labels = [[sm.entrycget(i, "label") for i in range(sm.index("end") + 1) if sm.type(i) == "command"] for sm in subs[:2]]
# (redesign: Preview book and Generate printing files were added to the File menu - Ctrl+P / Ctrl+G - so the printing
# files can be made from any step; the bottom bar shows Generate on the Print & Export step)
# (2.6.0) Forgemaster: check and finish the book... after Generate printing files
check(labels[0] == ["New book", "Open project...", "Save project...", "Open source file...", "Preview book",
                    "\u25B6  Generate printing files", "Forgemaster: check and finish the book...",
                    "Save settings as preset...",
                    "Load preset...", "Save typography preset...", "Apply typography preset...",
                    "Reset all settings to defaults", "Settings & storage...", "Interface language...", "Exit"],
      "File menu: all 12 commands, in order, plus Preview book, Generate printing files and Forgemaster")
# (UI Phase 10: First book walkthrough, Bookbinding terms and Keyboard shortcuts were added after the guide; the four
# commands that were there are all still there, in the same order)
check(labels[1] == ["How to use, print and bind", "First book walkthrough", "Bookbinding terms…", "Keyboard shortcuts",
                    "Fonts & licences", "Check for updates...", "About"],
      "Help menu: all 4 commands, in order (plus the walkthrough, the terms and the shortcuts - UI Phase 10)")
# window parts the existing tests and future phases rely on
for name in ("shelf", "pages", "texts", "status", "ctree", "editor", "logbox", "build_btn", "preview_btn", "custom_paper_on",
             "unit_disp", "sheet_entries", "pn_box", "toc_fit_label", "dark_btn"):
    check(getattr(app, name, None) is not None, f"app.{name} exists (compatibility contract)")
check(len(app.pages) == 7, "seven steps")
print(f"\n{len(FAILS)} failure(s)")
app.destroy()
sys.exit(1 if FAILS else 0)
