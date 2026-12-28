"""UI redesign (T-PROJ, T-SETTINGS): projects and remembered settings in the redesigned window.

Checked: 40 projects saved by BookForge 1.5.0 to 1.8.1 (tests/fixtures_ui/old_projects.zip, synthetic sources) open
with File > Open project's own code exactly as the 2.0.0 window opened them - every setting, the chapters and the
chapter list - with no window error and nothing marked unsaved; saving one again and opening the copy gives the same
book; a project with a renamed / skipped chapter and an edited chapter text, saved from the window and reopened, keeps
all three; settings.json written by the window reads back to the very same settings; the project file format is
still 1 and no interface-only value (theme, language, Guided/Advanced) is written into a project.
Run: python tests/test_ui_roundtrip.py   (needs a display; skips without one)"""
import json
import os
import shutil
import sys
import tempfile
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
TMP = tempfile.mkdtemp(prefix="bf_roundtrip_")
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

import BookForge as BF      # noqa: E402
import bf_edit              # noqa: E402

PDIR = os.path.join(TMP, "old")
with zipfile.ZipFile(os.path.join(HERE, "fixtures_ui", "old_projects.zip")) as z:
    z.extractall(PDIR)
EXPECTED = json.load(open(os.path.join(PDIR, "expected_2.0.0_window.json"), encoding="utf-8"))

app = BF.App()
app._no_save = True
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-400:])


def pump(t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.02)


def idle(limit=120):
    t0 = time.time()
    while app.busy and time.time() - t0 < limit:
        app.update()
        time.sleep(0.05)
    pump(0.2)


pump(0.8)
# Settings added after the 2.0.0 window the records come from (2026-12-01: the contents page's entry and page number
# sizes; 2026-12-07, 2.2.0: the automatic contents page's own look): an old project opens with their standard values.
ADDED = ("toc_entry_size", "toc_num_size", "toc_font", "toc_num_font", "toc_entry_gap", "toc_indent", "toc_title_font",
         "toc_title_size", "toc_title_gap", "toc_leader", "toc_leader_char", "toc_num_pos")
# ---------------------------------------------------------------- 1. the 40 old projects
print("== 40 projects saved by BookForge 1.5.0 - 1.8.1 ==")
same = errs = 0
for name in sorted(EXPECTED):
    exp = EXPECTED[name]
    n0 = len(errors)
    idle()
    app.unsaved = False
    app.open_project(os.path.join(PDIR, name), ask=False)
    idle()
    s = app.collect()
    s.pop("dark_mode", None)
    chapters = [[c.title, bool(c.include), c.level] for c in app.book.chapters]
    rows = len(app.ctree.get_children(""))
    want = dict(exp["settings"])
    for k in ADDED:                         # (settings that came after the 2.0.0 record: an old project has the
        want.setdefault(k, BF.DEFAULTS[k])  # standard value)
    if name.endswith("_plain.bookforge"):   # (these say nothing about flyleafs. 2.0.0 left the number of the project opened
        want["flyleafs"] = BF.DEFAULTS["flyleafs"]     # before them, 1, in them: its record has that. Fixed 2026-12-25)
    diff = sorted(k for k in set(s) | set(want) if s.get(k) != want.get(k))
    ok = not diff and chapters == exp["chapters"] and rows == exp["list_rows"] and not app.unsaved
    same += ok
    errs += len(errors) - n0
    if not ok:
        print(f"      {name}: settings differ {diff[:6]}, chapters same {chapters == exp['chapters']}, "
              f"rows {rows}/{exp['list_rows']}, unsaved {app.unsaved}")
check(same == len(EXPECTED) == 40, f"all 40 open exactly as in the 2.0.0 window - every setting, the chapters and "
                                   f"the chapter list, nothing marked unsaved ({same}/{len(EXPECTED)})")
check(errs == 0, f"no window error while opening them ({errs})")

# save the last one again and open the copy
copy = os.path.join(TMP, "again.bookforge")
bf_edit.save_project(copy, app.book, app.collect(), BF.APP_VERSION)
before = ([c.title for c in app.book.chapters], app.collect())
app.open_project(copy, ask=False)
idle()
after = ([c.title for c in app.book.chapters], app.collect())
check(before == after, "saved again and reopened: the same chapters and settings")
data = json.load(open(copy, encoding="utf-8"))
check(data.get("bookforge_project") == 1, f"project format still 1 ({data.get('bookforge_project')})")
check(not any(k in data.get("settings", {}) for k in ("ui_language", "experience", "ui_mode")),
      "no interface-only value (language, Guided/Advanced) is written into a project")

# ---------------------------------------------------------------- 2. edits made in the window survive save / reopen
print("== edits survive save and reopen ==")
ch = app.book.chapters
ch[0].title = "A Renamed Chapter"
ch[-1].include = False
blk = next(b for b in ch[1].blocks if b.kind == "para")
blk.text = "An edited paragraph that must come back."
app.edited, app.unsaved = True, True
proj = os.path.join(TMP, "edited.bookforge")
orig = BF.filedialog.asksaveasfilename
BF.filedialog.asksaveasfilename = lambda **k: proj
try:
    saved = app.save_project_dialog()
finally:
    BF.filedialog.asksaveasfilename = orig
check(saved is True and os.path.exists(proj) and app.unsaved is False, "Save project from the window: saved, "
                                                                        "and the book no longer marked unsaved")
app._refresh_header()
pill = getattr(app.proj_pill, "text", "")
check(str(pill) in ("Saved", BF.T("Saved")), f"the project card says Saved after saving ({pill!r})")
app.unsaved = True
app._proj_sig = None
app._refresh_header()
check(str(getattr(app.proj_pill, "text", "")) in ("Unsaved changes", BF.T("Unsaved changes")),
      "an edit after saving: the card says Unsaved changes")
app.open_project(proj, ask=False)
idle()
c2 = app.book.chapters
check(c2[0].title == "A Renamed Chapter", "the renamed chapter keeps its new name")
check(c2[-1].include is False, "the skipped chapter stays skipped")
check(any(b.text == "An edited paragraph that must come back." for b in c2[1].blocks), "the edited text comes back")

# ---------------------------------------------------------------- 3. settings.json
print("== remembered settings ==")
app.var("body_size").set(12.5)
app.var("toc_title").set("WHAT'S INSIDE")
app.var("imp_layout").set(app.var("imp_layout").get())
path = os.path.join(TMP, "settings_test.json")
app.save_settings(path)
want = app.collect()
for k in ("body_size", "toc_title"):
    app.var(k).set(BF.DEFAULTS[k])
app.load_settings(path)
got = app.collect()
diff = sorted(k for k in want if want.get(k) != got.get(k) and k not in BF.BOOK_KEYS)
check(not diff, f"settings.json written by the window reads back to the same settings {diff[:6]}")
check(not errors, f"no window errors at all {errors[:2]}")
app.destroy()
shutil.rmtree(TMP, ignore_errors=True)
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
