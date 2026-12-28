"""UI redesign safety check: the engine modules - reading, typesetting, imposition, exports, projects - keep exactly the
logic they had at the UI-redesign baseline (tag ui-baseline-2.0.0): the code with every text blanked is unchanged. The
exact files are recorded too; their changes so far are the approved renaming of the steps in shown texts (D-2) and, in
UI Phase 11 (Robert's brief, 2026-11-30), bf_build.py making the printing files in a temporary folder and putting them
in place safely (recorded under "approved_logic_changes" in ui_engine_hashes.json), and on 2026-12-01, at Robert's
request, bf_pdf.py's Title Case (Roman numerals, every alphabet) and bf_build.py removing the earlier extra signature
files with the files it replaces; bf_script.py hanging a comma or full stop in the margin only when the next
character may start a line (Chinese and Japanese); bf_pdf.py's number zone on the first chapter's page with "Start
at 1 on first chapter" (GitHub issue #9); and the contents page's entry and page number sizes (bf_core, bf_pdf,
bf_folio). In 2.2.0 (Robert's requests, 2026-12-07): Title Case after a colon or dash and with acronyms (bf_pdf); the
designed title page and contents page (bf_design, new and recorded from then on; bf_core, bf_edit, bf_matter, bf_pdf,
bf_export); and the automatic contents page's own look (bf_core, bf_pdf). In 2.3.0 (2026-12-07/08): "Chapter Mix"
in Title Case (bf_pdf) and words fitted to a designed text box (bf_design). In 2.3.1 (2026-12-08): the version
number only (bf_core) - the fixes change only the window. In 2.4.0 (2026-12-09): the version
number only (bf_core) - the 2.4.0 changes are all in the window. In 2.5.0 (2026-12-14/15, GitHub issue #11 and Forgemaster): the page
designs, single pages, flow fixes and Book flow (bf_core, bf_design, bf_edit, bf_pdf, bf_build, bf_folio), and
Forgemaster's record in projects and its flow fixes on any book (bf_core, bf_edit, bf_pdf, bf_build); the version.
In 3.0.0 (2026-12-23, GitHub issue #12, the plan Robert approved): the picture types and looks (bf_pictures, bf_picflow,
bf_pdf, bf_export, bf_design, bf_edit), the open chapter's live pages (bf_live, bf_pdf) and the print kit (bf_kit,
bf_build, bf_impose); bf_picflow, bf_live and bf_kit are new and recorded from then on.
In 3.1.0 (2026-12-23, Robert's report on 3.0.0: pictures that couldn't be dragged, freezes): every picture's place for the live
page (bf_picflow, bf_live), "Top of the chapter" in the first chapter of a book whose chapters run on (bf_pdf), pages made
only for the screen without ReportLab's ASCII 85 step (bf_pdf, bf_live); the version; and, from testing thousands of random
books (tests/test_bughunt_310.py): endless words, titles taller than a page, running heads, letters a font hasn't got (drop
cap, cover, page numbers, bold and italic), shaped pictures with a wide indent, half-saved fonts (bf_pdf, bf_picflow,
bf_design, bf_export, bf_script, bf_fonts).
On 2026-12-28 (the bug hunt Robert asked for after 3.1.0): what was found while reading, printing and exporting some thousand
real and random books; the list is in ui_engine_hashes.json, the tests are test_bughunt2_import.py and test_bughunt2_pages.py.
Run: python tests/test_ui_freeze.py"""
import ast
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FAILS = []


def check(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg)
    if not ok:
        FAILS.append(msg)


def _canon(node):
    """The code of a module with every text blanked, in a form that is the same on Python 3.10-3.13."""
    if isinstance(node, ast.AST):
        parts = [type(node).__name__]
        for f in node._fields:
            v = getattr(node, f, None)
            if f == "kind" or v is None or v == []:
                continue
            if isinstance(node, ast.Constant) and f == "value" and isinstance(v, str):
                v = ""
            parts.append(f + "=" + _canon(v))
        return "(" + " ".join(parts) + ")"
    if isinstance(node, list):
        return "[" + ",".join(_canon(x) for x in node) + "]"
    return repr(node)


def logic_hash(path):
    return hashlib.sha256(_canon(ast.parse(open(path, encoding="utf-8").read())).encode()).hexdigest()


rec = json.load(open(os.path.join(HERE, "ui_engine_hashes.json"), encoding="utf-8"))
for name, want in sorted(rec["files"].items()):
    with open(os.path.join(ROOT, name), "rb") as f:
        got = hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()
    check(logic_hash(os.path.join(ROOT, name)) == rec["logic"][name],
          f"{name}: the code is exactly the baseline's (texts aside)")
    check(got == want, f"{name}: the file is exactly as recorded (baseline, plus approved text changes only)")
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
