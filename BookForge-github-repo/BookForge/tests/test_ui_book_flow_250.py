"""The Book flow window (2.5.0, GitHub issue #11; run: python tests/test_ui_book_flow_250.py - needs a display, skips
without one).

Checked: Page Design → Page designs has the Book flow line (before a preview: what to do; after: the book in numbers
and the count of checks) and its button; the window shows the numbers, a block per page in spreads (chapter starts,
blank pages, the padding), the checks with Go to page, "since the last preview" after a second preview; Go to page
opens the Preview window at that page; the checks' preferences are kept in ui.json (never in the book's settings) and
turning one off takes it out of the list.
"""
import json
import os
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
TMP = tempfile.mkdtemp(prefix="bf_uiflow260_")
os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
FAILS = []


def check(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg, flush=True)
    if not ok:
        FAILS.append(msg)


try:
    import tkinter as tk
    _r = tk.Tk()
    _r.destroy()
except Exception as e:
    print(f"SKIP  no display ({e})\n\n0 failure(s)")
    sys.exit(0)

import BookForge as BF          # noqa: E402
import bf_ui_flow               # noqa: E402


def pump(app, t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.01)


def wait_preview(app, old=None, limit=150):
    end = time.time() + limit
    while time.time() < end and (app.busy or (app.__dict__.get("exact") or {}).get("pdf") in (None, old)):
        app.update()
        time.sleep(0.05)
    pump(app, 0.8)


app = BF.App()
app.geometry("1500x950+0+0")
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-900:])
pump(app, 0.8)
src = os.path.join(TMP, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    for n in range(1, 8):
        f.write(f"Chapter {n}\n\n" + ("The keeper climbed the stair while the sea rose. " * (30 + 25 * n)) + "\n\n")
app.var("source_path").set(src)
app.var("chapter_start").set("Right-hand page")
app.book = None
app.scan(force=True)
end = time.time() + 60
while time.time() < end and (app.book is None or app.busy):
    app.update()
    time.sleep(0.05)
app.show_tab(4)
pump(app, 0.8)
check("preview the book" in app.flow_line.cget("text"), "before a preview: the Book flow line says to preview the book")
app.preview_book()
wait_preview(app)
ex = app.exact
line = app.flow_line.cget("text")
check(ex.get("flow") and f"{ex['flow']['pages']} pages" in line and "flow check" in line,
      f"after a preview: the book in numbers and the checks ({line[:90]}...)")
fw = app.book_flow()
pump(app, 1.0)
lay = fw.layout()
check(fw.alive() and len(lay) == ex["flow"]["pages"] and fw.numbers.cget("text").startswith(f"{ex['flow']['pages']} pages"),
      "the Book flow window: the numbers and a block for every page")
check(lay[0][1] > lay[1][1] or lay[1][3] - lay[1][1] > 0, "the blocks in spreads (page 1 alone on the right)")
cv = fw.strip
chapter_marks = [i for i in cv.find_all() if cv.type(i) == "text" and cv.itemcget(i, "text").isdigit()]
check(len(chapter_marks) == 7, f"the 7 chapter starts are marked with their numbers ({len(chapter_marks)})")


def texts(w, out):
    for ch in w.winfo_children():
        try:
            t = ch.cget("text")
            if t:
                out.append(str(t))
        except Exception:
            pass
        texts(ch, out)
    return out


shown = texts(fw.list.inner, [])
check(BF.T("Blank pages from chapter starts") in shown and any(t.startswith("Go to page") for t in shown),
      "the checks: Blank pages from chapter starts (right-hand page starts), with Go to page")
check("Preview again" in fw.since.cget("text"), "one preview: the since-line says what a second one will show")
old = app.exact["pdf"]
app.var("body_size").set(15.0)
pump(app, 0.3)
app.preview_book()
wait_preview(app, old)
check("Since the last preview" in fw.since.cget("text") and "Body size" in fw.since.cget("text"),
      f"a second preview: what changed in pages and which setting ({fw.since.cget('text')})")
app.go_to_preview_page(5)
pump(app, 1.0)
pw = app.preview_win
check(pw is not None and pw.alive() and pw.i == 4, "Go to page: the Preview window shows that page")
prefs = bf_ui_flow.flow_prefs(app)
check(prefs["th"]["short_last"] == 3 and all(prefs["on"].values()), "the checks' standard numbers")
app._ui_prefs()["flow"] = {"on": {"chapter_blanks": False}, "th": {}}
fw.refresh()
pump(app, 0.4)
shown = texts(fw.list.inner, [])
check(BF.T("Blank pages from chapter starts") not in shown, "a check turned off isn't listed")
check("flow" not in app.collect() and not any(k.startswith("flow") for k in app.collect()),
      "the checks' preferences are the window's, not the book's settings")
fw.close()
check(app.__dict__.get("flow_win") is None, "Close")
check(not errors, f"no errors in the window ({errors[:1]})")
app.destroy()
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
