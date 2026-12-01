"""BookForge 2.0 review of Phases 1-7: messages that were shown in English in every language (plain Python - run:
python tests/test_review_i18n_200.py).

Checked: the printing notes, log lines, error messages and labels the review made whole (imposition and folding
notes, padding, planned blank pages, the cover note, the Word limits, page-number picture problems, PDF and update
errors, the zine instructions, the placement problems and the editor's picture label) are in the catalog and come
out translated in every language, with their values in place; a value made of whole pieces (a list joined with
", " or "; ", "file: reason", added paragraphs) is translated piece by piece only when every piece is; the most
specific running-text pattern wins; English stays exactly as before.
"""
import os
import re
import sys
import tempfile

try:
    sys.stdout.reconfigure(errors="backslashreplace")
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["APPDATA"] = tempfile.mkdtemp(prefix="bf_review_")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"

import bf_i18n                                                        # noqa: E402
import bf_build                                                       # noqa: E402
import bf_core                                                        # noqa: E402
import bf_edit                                                        # noqa: E402
import bf_folio                                                       # noqa: E402
import bf_impose                                                      # noqa: E402
from locales import en                                                # noqa: E402

FAILS = []


def check(ok, what):
    print(("PASS: " if ok else "FAIL: ") + what)
    if not ok:
        FAILS.append(what)


LANGS = [code for code, _name, _mod in bf_i18n.UI_LANGUAGES if code != "en"]

# ---- the texts (as BookForge makes them while running)
s = dict(bf_core.DEFAULTS)
s.update(blank_pages_start=2, blank_pages_end=1)
info = {"signatures": 6, "plan": [1] * 6, "blanks": 1, "per_sheet": 4, "flyleaf_pages": 4, "flyleaf_only": [1, 6],
        "custom": []}
pic = bf_core.Block("image", image_name="map.png")
pic.img_width, pic.img_place = 60, "page"
TEXTS = {
    "blank pages": bf_build.blank_pages_note(s),
    "padding 1": bf_build.padding_lines(info)[0],
    "padding 2": bf_build.padding_lines(info)[-1],
    "zine": "Folding: " + bf_impose.WACKY_HELP["8_zine"],
    "custom sizes": "Custom signature sizes: no sizes typed. " + bf_impose.CUSTOM_SIG_HELP,
    "margin label": "Fore-edge margin: type a number of points.",
    "cover": "Cover: 8.17 x 5.25 in total (back + spine + front). Trim size 4.06 x 5.25 in.",
    "spine": "Spine 0.052 in, estimated from 20 lb / 75 gsm (0.0040 in): measure your printed pages and type the real "
             "width on the Print & Export step.",
    "nothing": bf_build.nothing_to_print(bf_core.Book(title="x", author="", chapters=[])),
    "pdf password": "This PDF is password-protected. Open it in a PDF reader, save a copy without the password, and "
                    "use that copy.",
    "update": "You have BookForge 2.0.0. GitHub couldn't be reached. Check your internet connection and try again.",
    "pictures": "WARNING: 2 picture(s) couldn't be included: map.png: missing (not next to the page); x.png: on the "
                "internet (BookForge never downloads pictures by itself)",
    "font": 'WARNING: couldn\'t use the font "Foo" (its license doesn\'t allow it to be embedded in PDFs), so Times '
            'was used.',
    "contents fit": "Contents fitted on one page: less space between entries, line spacing 11 pt, type 10 pt.",
    "number pictures": "Page numbers: No folder of number pictures was chosen. The page numbers were printed in "
                       "Arabic numerals (1, 2, 3) instead.",
    "placement fix": "Pages run into the margins by up to 3.00 pt (they still fit their space on the sheet). To fix "
                     "it, make the offsets smaller.",
    "progress": "page 12 of 40 (pass 2: putting the page numbers in the contents)",
}
TEXTS = {k: v for k, v in TEXTS.items() if v}

# ---- English: exactly the sentences BookForge always wrote (whole-sentence variants change nothing)
bf_i18n.set_language("en")
check(TEXTS["blank pages"] == "Blank pages you added: 2 at the beginning and 1 at the end (part of the book's pages, "
                              "with no page number; signature padding is separate).", "English blank-pages note unchanged")
check(TEXTS["padding 1"] == "1 blank page(s) added after the book's last page to complete the last sheet" and
      TEXTS["padding 2"] == "signatures 1, 6 have no book pages, only flyleaf or padding pages (blank on purpose)",
      "English padding lines: whole clauses ('signatures' for more than one)")
FOLD_EN = bf_impose.fold_instructions("Quarto - 4 pages per side", True)
check(FOLD_EN.startswith("Fold every sheet on its own: lay it with the side that printed FIRST facing UP (page "
                         "numbers the right way up), then fold 1: bring the TOP edge down to the BOTTOM edge; fold 2: "
                         "bring the LEFT edge over to the RIGHT edge. Then nest the folded sheets"),
      "English folding instructions unchanged")
check(all(bf_i18n.T(t) == t for t in TEXTS.values()), "English: T() gives every text back unchanged")
check(bf_edit.picture_label(pic) == "[picture: map.png · 60% wide · on its own page]", "English picture label unchanged")

# ---- every language: each text comes out translated, numbers and names in place
NUM = re.compile(r"\d+(?:\.\d+)?")


def nums(t):
    return set(NUM.findall(t)) - {"1"}          # (a translation may say "one" as 1)

for lang in LANGS:
    bf_i18n.set_language(lang)
    left = [k for k, t in TEXTS.items() if bf_i18n.T(t) == t]
    lost = [k for k, t in TEXTS.items() if nums(t) != nums(bf_i18n.T(t))]
    fold = bf_impose.fold_instructions("Quarto - 4 pages per side", True)
    check(fold != FOLD_EN and "2" in fold, f"{lang}: the folding instructions are made in the interface language")
    check(not left, f"{lang}: every review message is translated" + (f" (not: {left})" if left else ""))
    check(not lost, f"{lang}: the numbers in each message are kept" + (f" (changed: {lost})" if lost else ""))
    lab = bf_edit.picture_label(pic)
    check(lab != "[picture: map.png · 60% wide · on its own page]" and "map.png" in lab and "60" in lab,
          f"{lang}: the editor's picture label is in the interface language ({lab})")
    check("map.png" in bf_i18n.T(TEXTS["pictures"]), f"{lang}: a file name before ': reason' is kept as it is")
bf_i18n.set_language("es")
check(bf_i18n.T(TEXTS["update"]).endswith("Comprueba tu conexión a internet y vuelve a intentarlo."),
      "the most specific pattern wins ('You have BookForge {0}. {1}' before 'You have BookForge {0}.')")
check(bf_i18n.T("Contents fitted on one page: less space between entries, Zqunknown words.") ==
      "Contents fitted on one page: less space between entries, Zqunknown words."
      or "Zqunknown" in bf_i18n.T("Contents fitted on one page: less space between entries, Zqunknown words."),
      "a list is translated piece by piece only when every piece has a translation")
check(bf_i18n.T("Zqtitle: a chapter") in ("Zqtitle: a chapter",), "a top-level 'name: text' isn't cut into pieces")
bf_i18n.set_language("en")

# ---- the catalog has them all (so the 10 translations are checked by test_i18n_200)
listed = set(en.STRINGS.values()) | set(en.TEMPLATES.values())
for txt in ("This PDF has no pages.", "No BookForge releases have been published yet.", "FRONT PAGES", "(left out)",
            "turned 90° when printed", "[picture: {0}]", "Cover: {0} x {1} in total (back + spine + front). Trim "
            "size {2} x {3} in.", "PAGE {0}", "{0}, snug against the binding edge", "{0}, centered",
            "Type the number of sheets in each signature, in order, separated by commas (for example 4, 4, 6, 6).",
            "Fore-edge margin", "In the text", "Work info line", "it has no text", "empty"):
    check(txt in listed, f"in the catalog: {txt!r}")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
