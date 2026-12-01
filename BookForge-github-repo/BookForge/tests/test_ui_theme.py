"""UI redesign Phase 1: the dark / light theme foundation in the real window.
Switching theme keeps every setting and the book's edits, the choice is saved and comes back after a restart, the
token colours are what the window uses (fields, focus ring, selection, Build button), dialogs open in both themes and
the window can be resized and scaled. Run: python tests/test_ui_theme.py   (needs a display; skips without one)"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
TMP = tempfile.mkdtemp(prefix="bf_theme_")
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
except Exception as e:
    print(f"SKIP  no display ({e})\n\n0 failure(s)")
    sys.exit(0)

import BookForge as BF           # noqa: E402
import bf_theme as th            # noqa: E402
import bf_ui_tokens as tok       # noqa: E402

SETTINGS = os.path.join(TMP, "BookForge", "settings.json")
app = BF.App()
app.update()
check(app.dark is True and th.MODE == "dark", "first start is dark (the default, as before)")
st = ttk.Style(app)
for mode in ("dark", "light"):
    C = tok.COLORS[mode]
    check(th.PAPER == C["bg.app"] and th.CARD == C["bg.surface"] and th.INK == C["text.primary"],
          f"{mode}: window, card and text colours are the tokens")
    check(st.lookup("src.TEntry", "fieldbackground") == C["bg.input"] and
          str(st.layout("src.TEntry")[0][0]).endswith(".field") and tok.contrast(C["border.strong"], C["bg.input"]) >= 3,
          f"{mode}: fields use the input colour and a rounded 3:1 outline (an image drawn from the tokens)")
    check(st.lookup(".", "focuscolor") == C["border.focus"], f"{mode}: keyboard focus ring is visible (accent colour)")
    check(str(st.layout("Build.TButton")[0][0]).startswith("primary"),
          f"{mode}: Generate button is the primary teal (a rounded image drawn in accent.button)")
    check(st.lookup("Treeview", "background", ["selected"]) == C["selection.bg"], f"{mode}: selected rows use the selection token")
    check(str(app.cget("background")) == C["bg.app"], f"{mode}: window background")
    # every step page and its cards follow the theme (no step colours inside the pages any more)
    check(all(st.lookup(f"{k}.Card.TFrame", "background") == C["bg.surface"] for k, _l, _c in th.TABS),
          f"{mode}: cards of all 7 steps use the surface colour")
    if mode == "dark":
        before = app.collect()
        app.var("body_size").set(15.5)
        app._set_box("dedication", "For the test")
        before = app.collect()
        app.toggle_dark()
        app.update()
        after = app.collect()
        check(app.dark is False and th.MODE == "light", "Light mode button switches to light")
        check({k: v for k, v in after.items() if k != "dark_mode"} == {k: v for k, v in before.items() if k != "dark_mode"},
              "switching theme keeps every setting and text box")
        check(after["dark_mode"] is False, "the dark_mode setting follows the switch (was left behind before Phase 1)")
        check(json.load(open(SETTINGS, encoding="utf-8")).get("dark_mode") is False, "the choice is saved in settings.json")
        st = ttk.Style(app)
# theme comes back after a restart
app.destroy()
app = BF.App()
app.update()
check(app.dark is False and th.MODE == "light", "light theme remembered after restart")
check(app.collect()["body_size"] == 15.5, "other remembered settings still load")
app.toggle_dark()
app.update()
app.destroy()
app = BF.App()
app.update()
check(app.dark is True, "dark theme remembered after restart")
# disabled and focused states
app.shelf.select(BF.th.tab_index("out"))
app.update()
w = app._thickness_widgets[0]
check("disabled" in w.state(), "paper thickness box is disabled until Custom thickness is chosen (disabled state kept)")
check(ttk.Style(app).lookup("out.TSpinbox", "foreground", ["disabled"]) == tok.COLORS["dark"]["text.disabled"],
      "disabled text uses the disabled token")
app.build_btn.focus_force()
app.update()
check(app.focus_get() is app.build_btn, "buttons take keyboard focus")
# supporting windows open in both themes
for dark in (True, False):
    if app.dark != dark:
        app.toggle_dark()
        app.update()
    for fn in (app.settings_window, app.about_window, app.licences_window, app.font_manager, app.show_help):
        before = set(app.winfo_children())
        ok = True
        try:
            fn()
            app.update()
        except Exception as e:
            ok = False
        new = [x for x in app.winfo_children() if x not in before and isinstance(x, tk.Toplevel)]
        check(ok and bool(new), f"{'dark' if dark else 'light'}: {fn.__name__} opens")
        for x in new:
            x.destroy()
# resizing and scaling
for geo in ("900x560", "1024x640", "1366x768", "1920x1080"):
    app.geometry(geo)
    app.update()
    check(abs(app.winfo_width() - int(geo.split("x")[0])) <= 2, f"window resizes to {geo} without errors")
for f in (1.25, 1.5, 2.0):
    try:
        app.tk.call("tk", "scaling", 96 * f / 72)
        app._rebuild(app.dark)
        app.update()
        ok = True
    except Exception as e:
        ok = False
    check(ok and len(app.pages) == 7, f"window rebuilds at {int(f * 100)} % scaling")
print(f"\n{len(FAILS)} failure(s)")
app.destroy()
sys.exit(1 if FAILS else 0)
