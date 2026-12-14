"""2.6.0 work, Phase 1 (GitHub issue #11): "text flows around the number, or goes through it" made easy to find.

The Custom position box's two ticks ("Allow it inside the text area", "Text flows around the number") became one
choice, "When the number is inside the text area": Not allowed / The text goes through it / The text flows around it.
The book still keeps it in the two settings it has always used, so nothing printed changes.

Checked:
1. the choice and the two settings: each choice writes them as listed; the four combinations a project or preset can
   hold are shown as the right choice and are not rewritten just by being shown; choosing "flows around" leaves
   "Allow it inside the text area" as it was (it was always overruled by "flows around").
2. what is shown: the line about Custom position under Position for the other positions (and not with Custom); the
   box only with Custom; clearance and narrowest width only with "flows around".
3. the little picture: with the number inside the text, the grey lines run around it ("flows around"), under it
   ("goes through"); the message and the preview's refusal ("Not allowed") name the new choice.
4. the new texts are translated (Spanish and Japanese checked here; every language: test_i18n_200).
Run: python tests/test_number_choice_260.py   (needs a display; skips without one)"""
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
TMP = tempfile.mkdtemp(prefix="bf_choice260_")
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
import bf_folio                 # noqa: E402
import bf_i18n                  # noqa: E402


def pump(app, t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.01)


app = BF.App()
app._no_save = True
app.geometry("1500x950+0+0")
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-600:])
pump(app, 0.8)
app.show_tab(4)                 # Page Design
pump(app, 0.8)
check(hasattr(app, "pn_inside_var") and len(app.pn_inside_radios) == 3,
      "Page Design has the choice “When the number is inside the text area” with three answers")
check([v for v, _l in app.PN_INSIDE] == ["margin", "over", "around"] and
      [l for _v, l in app.PN_INSIDE] == ["Not allowed: keep it in a margin",
                                         "The text goes through it (the number prints over the text)",
                                         "The text flows around it"], "the three answers, in that order")
check(app.pn_inside_var.get() == "margin" and not app.var("pn_custom_over_text").get() and
      not app.var("pn_custom_wrap").get(), "standard: Not allowed (both settings off, as in every version)")


def mapped(w):
    app.update_idletasks()
    try:
        return bool(w.winfo_ismapped())
    except tk.TclError:
        return False


def settle():
    app.update_custom_position()
    pump(app, 0.3)


# ---------------------------------------------------------------- 2. what is shown
print("== what is shown")
app.var("pn_position").set("Bottom center")
settle()
check(mapped(app.pn_position_hint) and not mapped(app.pn_custom_box),
      "Bottom center: the line about Custom position is shown under Position; the custom box isn't")
hint_txt = app.pn_position_hint.cget("text")
check("Custom position" in hint_txt and "flow around" in hint_txt and "go through" in hint_txt,
      f"the line says the number can go anywhere and the text can flow around it or go through it ({hint_txt!r})")
app.var("pn_position").set(bf_folio.CUSTOM)
settle()
check(not mapped(app.pn_position_hint) and mapped(app.pn_custom_box),
      "Custom position: its box is shown and the line isn't (the box says it all)")

# ---------------------------------------------------------------- 1. the choice and the two settings
print("== the choice and the two settings")
expect = {"margin": (False, False), "over": (True, False)}
for val, rb in zip(("over", "around", "margin", "around", "over"), [app.pn_inside_radios[i] for i in (1, 2, 0, 2, 1)]):
    before_over = app.var("pn_custom_over_text").get()
    rb.invoke()
    pump(app, 0.1)
    over, wrap = app.var("pn_custom_over_text").get(), app.var("pn_custom_wrap").get()
    if val == "around":
        ok = wrap is True and over == before_over
        want = f"wrap on, Allow-inside left as it was ({before_over})"
    else:
        ok = (over, wrap) == expect[val]
        want = f"over={expect[val][0]}, wrap={expect[val][1]}"
    check(ok and app.pn_inside_var.get() == val, f"choosing {val!r} writes {want} (got over={over}, wrap={wrap})")

print("== projects and presets with the two settings (all four combinations)")
for over, wrap, shown in ((False, False, "margin"), (True, False, "over"), (False, True, "around"),
                          (True, True, "around")):
    app.var("pn_custom_over_text").set(over)
    app.var("pn_custom_wrap").set(wrap)
    settle()
    kept = (app.var("pn_custom_over_text").get(), app.var("pn_custom_wrap").get()) == (over, wrap)
    check(app.pn_inside_var.get() == shown and app.pn_inside_choice() == shown and kept,
          f"over={over}, wrap={wrap} is shown as {shown!r} and both settings stay as they were "
          "(both on prints “flows around”, as it always did)")

print("== clearance and narrowest width: only for flows around")
for val, idx in (("margin", 0), ("over", 1), ("around", 2)):
    app.pn_inside_radios[idx].invoke()
    settle()
    rows = app.pn_wrap_rows
    shown = all(mapped(w) for w in rows) if val == "around" else not any(mapped(w) for w in rows)
    check(len(rows) == 4 and shown, f"{val}: the clearance and narrowest boxes are "
                                    f"{'shown' if val == 'around' else 'hidden'}")

# ---------------------------------------------------------------- 3. the little picture and the messages
print("== the little picture: the text around the number, or under it")
app.var("pn_custom_x").set(50.0)
app.var("pn_custom_y").set(50.0)
app.var("pn_custom_mirror").set(True)
c = app.pn_custom_canvas


def picture():
    """The right-hand page's number (x, y) on the canvas and its grey lines [(x1, x2, y)]."""
    settle()
    nums = [i for i in c.find_all() if c.type(i) == "text" and c.itemcget(i, "text") == "13"]
    nx, ny = c.coords(nums[0])
    lines = []
    for i in c.find_all():
        if c.type(i) == "line" and c.itemcget(i, "fill").upper() == "#8A8A8A":
            x1, y1, x2, _y2 = c.coords(i)
            lines.append((min(x1, x2), max(x1, x2), y1))
    return nx, ny, lines


for val, idx in (("around", 2), ("over", 1), ("margin", 0)):
    app.pn_inside_radios[idx].invoke()
    nx, ny, lines = picture()
    near = [ln for ln in lines if abs(ln[2] - ny) < 2.5 and ln[0] > nx - 60]     # the right page's lines at the number
    crossing = [ln for ln in near if ln[0] < nx < ln[1]]
    if val == "around":
        check(len(lines) > 30 and near and not crossing,
              f"flows around: no grey line runs through the number on its row ({len(near)} line(s) there, all "
              "beside it)")
    else:
        check(crossing != [], f"{val}: the lines run under the number ({len(crossing)} crossing it)")

msg = app.pn_custom_msg.cget("text")
check("When the number is inside the text area" in msg and "Allow it inside" not in msg,
      "Not allowed + inside the text: the message names the new choice, not the old tick")
problem = app.settings_problem(app.collect()) or ""
check("When the number is inside the text area" in problem and "goes through" in problem and
      "flows around" in problem and "Allow it inside" not in problem,
      "the preview and the printing files are refused with a message that names the new choice")
app.pn_inside_radios[1].invoke()
pump(app, 0.2)
check(not app.settings_problem(app.collect()), "“The text goes through it”: nothing is refused (as before)")
app.pn_inside_radios[2].invoke()
pump(app, 0.2)
check(not app.settings_problem(app.collect()), "“The text flows around it”: nothing is refused (as before)")

# ---------------------------------------------------------------- 4. translated
print("== the new texts are translated")
NEW = [l for _v, l in app.PN_INSIDE] + ["When the number is inside the text area:",
                                         "Custom position: put the number anywhere on the page, even inside the "
                                         "text - the text can flow around it or go through it."]
for code in ("es", "ja"):
    bf_i18n.set_language(code)
    tr = [bf_i18n.T(x) for x in NEW]
    check(all(t and t != e for t, e in zip(tr, NEW)), f"{code}: the {len(NEW)} new texts are translated "
                                                       f"({tr[2]!r})")
bf_i18n.set_language("en")

check(not errors, "no errors in the window" + (f": {errors[0]}" if errors else ""))
app.destroy()
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
