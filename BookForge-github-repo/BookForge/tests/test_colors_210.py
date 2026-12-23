"""BookForge 2.1.0: your own colours (Settings > Appearance: Dark mode, Light mode or Custom colours, and the
Customize colours window).

Checked (Robert's acceptance list, 2026-12-01):
- the ten colours (App background, Main surface, Raised surface, Border, Primary text, Secondary text, Primary
  action, Selected panel, Occasional gold, Page preview) can each be changed on their own, and their defaults are
  exactly the palette picture's (dark) and BookForge's light theme (light);
- every colour has 15 swatches (the first is BookForge's own, all different, all keep text readable with the
  theme's other colours) and a Custom HEX box: with or without #, six digits only; an invalid value never changes
  anything, a valid one is used (in a moment, or at once with Enter);
- a change shows at once in the main window (the window is drawn again; the colour window stays open), and the
  diagram shows the new colour and points out what it changes;
- the colours survive closing and opening BookForge (ui.json, never in projects, presets or settings.json);
- the Custom sets built on Dark and on Light are kept apart;
- Reset to Default Colors asks first, then puts that set back to BookForge's colours, nothing else;
- Dark mode and Light mode stay BookForge's own colours, Custom colours is a third choice; the light / dark button
  still works;
- a Custom set with BookForge's colours is exactly the dark or light theme; what is entered is kept through every
  change; the printing engine never reads the interface colours;
- the colour window is translated (Spanish shown).
Run: python tests/test_colors_210.py   (needs a display for the window part; skips that part without one)"""
import json
import os
import re
import sys
try:
    sys.stdout.reconfigure(errors="backslashreplace")
except Exception:
    pass
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
TMP = tempfile.mkdtemp(prefix="bf_colors_")
os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
FAILS = []


def check(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg)
    if not ok:
        FAILS.append(msg)


import bf_colors as bc          # noqa: E402
import bf_ui_tokens as tokens   # noqa: E402

PALETTE = {"app_bg": "#0B141F", "surface": "#142332", "raised": "#1B2D3C", "border": "#344B58", "text": "#EDF5F4",
           "text2": "#A6BAC3", "action": "#40D3BA", "selected": "#173F47", "gold": "#E6BC79", "page": "#FFF8E8"}

print("== 1. The ten colours, their defaults and their swatches")
check(len(bc.ROLES) == 10 and set(bc.ROLE_KEYS) == set(PALETTE), "ten colours, the ones of the brief")
check(bc.defaults("dark") == PALETTE, "the dark defaults are exactly the palette picture's colours")
check(all(bc.defaults("light")[k] == tokens.COLORS["light"][t].upper() for k, t, *_ in bc.ROLES),
      "the light defaults are BookForge's light theme")
for base in bc.BASES:
    own = bc.defaults(base)
    for role in bc.ROLE_KEYS:
        sw = bc.swatches(role, base)
        apart = min(bc.delta_e(a, b) for i, a in enumerate(sw) for b in sw[i + 1:])
        ok = len(sw) == 15 and sw[0] == own[role] and len(set(sw)) == 15 and apart >= 6.0 and \
            all(bc.parse_hex(x) == x for x in sw)
        keep = all(bc._usable(role, base, x) for x in sw)
        check(ok and keep, f"{base} {role}: 15 swatches, BookForge's first, all different (at least "
                           f"{apart:.1f} apart), all readable with the other colours")
check(len({x for r in bc.ROLE_KEYS for x in bc.swatches(r, "dark")[1:]}) > 100,
      "a good range of colours, not 15 near-identical shades of each")

print("== 2. HEX values")
for text, want in (("#40D3BA", "#40D3BA"), ("40d3ba", "#40D3BA"), ("  #a1B2c3 ", "#A1B2C3"), ("#FFF", None),
                   ("12345G", None), ("#40D3BA1", None), ("", None), ("teal", None), ("##40D3BA", None),
                   ("#40 D3BA", None), (None, None)):
    check(bc.parse_hex(text) == want, f"HEX {text!r} -> {want}")

print("== 3. Custom themes")
for base in bc.BASES:
    t = bc.theme(base, bc.defaults(base))
    check(all(t[k].upper() == v.upper() for k, v in tokens.COLORS[base].items()) and set(t) == set(tokens.COLORS[base]),
          f"{base}: a Custom set with BookForge's colours is exactly the {base} theme")
t0 = bc.theme("dark", {})
t1 = bc.theme("dark", {"action": "#E07A5F"})
changed = {k for k in t0 if t0[k] != t1[k]}
check(t1["accent.primary"] == "#E07A5F" and {"accent.button", "border.focus", "text.accent", "nav.done"} <= changed and
      not changed & {"bg.app", "bg.surface", "text.primary", "bg.page", "state.error"},
      f"one colour changes it and the colours that follow it only ({sorted(changed)[:6]}...)")
check(tokens.contrast(t1["text.on_button"], t1["accent.button"]) >= 4.5,
      "the text on the primary buttons stays readable (it changes ink when the colour needs it)")
t2 = bc.theme("dark", {"action": "#1A2B8C"})
check(t2["text.on_button"] == "#FFFFFF" and tokens.contrast("#FFFFFF", t2["accent.button"]) >= 4.5,
      "a dark action colour gets white button text")
check(bc.theme("dark", {"text": "nonsense"})["text.primary"] == PALETTE["text"], "an invalid colour is never used")
check(bc.readability("dark", {}) == [], "BookForge's own colours read well")
bad = bc.readability("dark", {"text": "#333333"}, "text")
check(bad and all(r < need for _w, r, need in bad), f"unreadable text is reported ({len(bad)} pairs)")

print("== 4. The preference")
st = bc.load({"appearance": "custom", "custom_base": "light",
              "custom_colors": {"light": {"page": "#ffeeee", "text": "bad", "nope": "#000000"}, "dark": "x"}})
check(st["appearance"] == "custom" and st["custom_base"] == "light" and
      st["custom_colors"]["light"]["page"] == "#FFEEEE" and
      st["custom_colors"]["light"]["text"] == bc.defaults("light")["text"] and
      st["custom_colors"]["dark"] == bc.defaults("dark") and "nope" not in st["custom_colors"]["light"],
      "ui.json is read safely (invalid values and unknown names are left out)")
check(bc.load(None)["appearance"] is None and bc.load({"appearance": "pink"})["appearance"] is None,
      "no appearance saved: BookForge's own")
p = bc.store({}, st)
check(p["custom_colors"]["light"] == {"page": "#FFEEEE"} and p["custom_colors"]["dark"] == {},
      "only the colours you changed are kept")
src = {f: open(os.path.join(ROOT, f), encoding="utf-8").read() for f in os.listdir(ROOT)
       if f.endswith(".py") and f.startswith("bf_") and not f.startswith("bf_ui_") and f not in ("bf_theme.py", "bf_colors.py", "bf_ui_colors.py",
                                                                  "bf_ui_shell.py", "bf_ui_kit.py", "bf_ui_tokens.py",
                                                                  "bf_placement.py", "bf_help.py", "bf_i18n.py",
                                                                  "bf_ui_design.py",     # (2.2.0: a window)
                                                                  "bf_ui_flow.py",       # (2.5.0: a window)
                                                                  "bf_ui_forge.py")}     # (2.5.0: a window)
check(not [f for f, s in src.items() if re.search(r"^\s*(import|from)\s+bf_(theme|colors|ui_\w+)", s, re.M)],
      "the printing engine never reads the interface colours (the books print the same in every appearance)")

# ------------------------------------------------------------------ the window
try:
    import tkinter as tk
    r = tk.Tk()
    r.destroy()
except Exception as e:
    print(f"SKIP  no display ({e})")
    print(f"\n{len(FAILS)} failure(s)")
    sys.exit(1 if FAILS else 0)

import BookForge as BF          # noqa: E402
import bf_theme as th           # noqa: E402
import bf_ui_colors             # noqa: E402
import bf_i18n                  # noqa: E402
from tkinter import ttk         # noqa: E402

UI_JSON = os.path.join(TMP, "BookForge", "ui.json")
SETTINGS = os.path.join(TMP, "BookForge", "settings.json")


def pump(app, t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.02)


def settle(app, limit=10.0):
    """Until the window has been drawn in the new colours."""
    end = time.time() + limit
    while time.time() < end:
        app.update()
        if not app.__dict__.get("_recolor_job"):
            break
        time.sleep(0.03)
    pump(app, 0.2)


def ui_json():
    try:
        return json.load(open(UI_JSON, encoding="utf-8"))
    except Exception:
        return {}


def on_screen(app):
    """The colours the main window shows for each of the ten (from its widgets and styles)."""
    st = ttk.Style(app)
    return {"app_bg": str(app.cget("background")).upper(),
            "surface": str(st.lookup(app.S("Card.TFrame"), "background")).upper(),
            "raised": str(st.lookup(app.S("RaisedText.TLabel"), "background")).upper(),
            "selected": str(st.lookup(app.S("Notice.TFrame"), "background")).upper(),
            "text": str(st.lookup(app.S("CardStrong.TLabel"), "foreground")).upper(),
            "text2": str(st.lookup(app.S("CardHint.TLabel"), "foreground")).upper(),
            "action": str(st.lookup("Build.Horizontal.TProgressbar", "background")).upper(),
            "border": str(st.lookup(app.S("TLabelframe"), "bordercolor")).upper(),
            "gold": str(app.imp_sets[-1]["warn"].cget("foreground")).upper(),
            "page": str(app.editor.paper.cget("background")).upper()}


app = BF.App()
pump(app, 0.6)
app.var("title").set("My Colour Test Book")
entered = app.collect()
check(app.appearance()["mode"] == "dark" and th.C["bg.app"] == PALETTE["app_bg"],
      "BookForge starts in Dark mode with its own colours")

print("== 5. Settings > Appearance")
app.settings_window()
pump(app, 0.4)
sw = [w for w in app.winfo_children() if isinstance(w, tk.Toplevel) and w.title() == "Settings & storage"]


def all_widgets(w):
    out = [w]
    for c in w.winfo_children():
        out += all_widgets(c)
    return out


texts = [str(x.cget("text")) for x in all_widgets(sw[0]) if isinstance(x, (ttk.Radiobutton, ttk.Button))] if sw else []
check(bool(sw) and {"Dark mode", "Light mode", "Custom colours", "Customize colours..."} <= set(texts),
      "Appearance offers Dark mode, Light mode, Custom colours and Customize colours...")
radios = [x for x in all_widgets(sw[0]) if isinstance(x, ttk.Radiobutton)] if sw else []
custom_radio = [x for x in radios if str(x.cget("text")) == "Custom colours"]
if custom_radio:
    custom_radio[0].invoke()
settle(app)
pump(app, 0.5)
check(app.appearance()["mode"] == "custom" and ui_json().get("appearance") == "custom",
      "choosing Custom colours is saved")
cw = app.colors_win
check(cw is not None and cw.alive(), "choosing Custom colours opens the Customize colours window")
for w in [w for w in app.winfo_children() if isinstance(w, tk.Toplevel) and w.title() == "Settings & storage"]:
    w.destroy()
if cw is None or not cw.alive():
    cw = app.customize_colors()
pump(app, 0.3)

print("== 6. Every colour, one at a time, shows at once in the main window")
for i, role in enumerate(bc.ROLE_KEYS):
    before = on_screen(app)
    cw.select(role)
    pick = 3 + i % 10
    want = bc.swatches(role, "dark")[pick]
    t_start = time.time()
    cw.pick(pick)
    settle(app)
    took = time.time() - t_start
    if took >= 6:              # (2.5.0) once more when a busy test machine slowed it down (seen once on macOS Intel)
        cw.pick(pick - 1)
        settle(app)
        t_start = time.time()
        cw.pick(pick)
        settle(app)
        took = time.time() - t_start
    now = on_screen(app)
    others_same = all(now[k] == before[k] for k in now if k != role)
    check(now[role] == want and others_same and cw.alive() and took < 6,
          f"{role}: swatch {pick} {want} is in the main window ({now[role]}) in {took:.1f} s; the other nine "
          f"unchanged; the colour window stays open")
    diag = cw.diagram
    fills = {str(diag.itemcget(x, "fill")).upper() for x in diag.find_all() if diag.type(x) in ("rectangle",)}
    check(want in fills and cw._regions[role] and diag.find_withtag("hl"),
          f"{role}: the diagram shows the new colour and points out what it changes ({len(cw._regions[role])} parts)")
saved = ui_json().get("custom_colors", {}).get("dark", {})
check(len(saved) == 10 and all(bc.parse_hex(v) == v for v in saved.values()), "all ten are saved (ui.json)")
check(app.collect() == entered, "everything entered is kept through every change")

print("== 7. The Custom HEX box")
cw.select("action")
cur = th.C["accent.primary"]
for bad_hex in ("12345G", "#12", "#40D3BA1", "teal"):
    cw.hex_var.set(bad_hex)
    pump(app, 0.9)
    settle(app)
    check(th.C["accent.primary"] == cur and app.appearance()["colors"]["dark"]["action"] == cur and
          "Nothing changes" in cw.hex_msg.cget("text") and cw.apply_hex() is False,
          f"{bad_hex!r} is refused and changes nothing (the box says how to type a colour)")
cw.hex_var.set("a1b2c3")
check("valid" in cw.hex_msg.cget("text"), "a valid value is said to be valid at once")
pump(app, 1.0)
settle(app)
check(th.C["accent.primary"] == "#A1B2C3" and on_screen(app)["action"] == "#A1B2C3",
      "a valid value (no #, small letters) is used in a moment, as #A1B2C3")
cw.hex_var.set("#3366CC")
cw.win.focus_force()
cw.hex_entry.focus_force()
pump(app, 0.2)
cw.hex_entry.event_generate("<Return>")
settle(app)
check(th.C["accent.primary"] == "#3366CC", "Enter uses a valid value at once")

print("== 8. Dark and Light sets are kept apart")
dark_set = dict(app.appearance()["colors"]["dark"])
cw.base_var.set("light")
cw._base_chosen()
settle(app)
cw = app.colors_win
check(not app.dark and app.appearance()["base"] == "light" and th.C["accent.primary"] == bc.defaults("light")["action"],
      "the set built on Light starts as BookForge's light colours")
cw.select("page")
cw.pick(4)
settle(app)
want_page = bc.swatches("page", "light")[4]
check(on_screen(app)["page"] == want_page and app.appearance()["colors"]["dark"] == dark_set,
      "a change to the Light set leaves the Dark set exactly as it was")
cw.base_var.set("dark")
cw._base_chosen()
settle(app)
cw = app.colors_win
check(app.dark and th.C["accent.primary"] == dark_set["action"] and
      app.appearance()["colors"]["light"]["page"] == want_page, "and back: each set has its own colours")

print("== 9. Closing and opening BookForge keeps the colours")
cw.close()
pump(app, 0.5)
app.on_close()
app2 = BF.App()
pump(app2, 0.6)
check(app2.appearance()["mode"] == "custom" and th.C["accent.primary"] == dark_set["action"] and
      on_screen(app2)["app_bg"] == dark_set["app_bg"], "the Custom colours come back after a restart")
try:
    sj = json.load(open(SETTINGS, encoding="utf-8"))
except Exception:
    sj = {}
check(not any(k in json.dumps(sj) for k in ("custom_colors", dark_set["action"])),
      "the colours are an interface preference: not in settings.json (so not in projects or presets)")
app = app2

print("== 10. Reset to Default Colors")
cw = app.customize_colors("text")
pump(app, 0.3)
asked = []
bf_ui_colors.messagebox.askyesno = lambda *a, **k: (asked.append(a), False)[1]
check(cw.reset() is False and app.appearance()["colors"]["dark"] == dark_set and asked,
      "Reset asks first; No changes nothing")
light_before = dict(app.appearance()["colors"]["light"])
lang_before = bf_i18n.language()
bf_ui_colors.messagebox.askyesno = lambda *a, **k: (asked.append(a), True)[1]
check(cw.reset() is True, "Yes resets")
settle(app)
check(app.appearance()["colors"]["dark"] == bc.defaults("dark") and th.C["bg.app"] == PALETTE["app_bg"] and
      th.C["accent.primary"] == PALETTE["action"], "the Dark set is BookForge's colours again (the palette picture)")
check(app.appearance()["mode"] == "custom" and app.appearance()["colors"]["light"] == light_before and
      bf_i18n.language() == lang_before and app.dark, "nothing else changes: still Custom, the Light set, the language")

print("== 11. Dark mode and Light mode stay BookForge's own")
app.set_custom_color("dark", "surface", "#2A1B17")
settle(app)
app.toggle_dark()
settle(app)
check(app.appearance()["mode"] == "light" and th.C == tokens.COLORS["light"], "the light / dark button: Light mode, "
                                                                              "BookForge's own light colours")
app.toggle_dark()
settle(app)
check(app.appearance()["mode"] == "dark" and th.C == tokens.COLORS["dark"] and
      app.appearance()["colors"]["dark"]["surface"] == "#2A1B17",
      "Dark mode: BookForge's own dark colours; the Custom colours stay saved")
app.set_appearance("custom")
settle(app)
check(th.C["bg.surface"] == "#2A1B17", "Custom colours again: they are used again")
app.set_appearance("dark")
settle(app)

print("== 12. The window in another language")
app.set_ui_language("es")
settle(app)
cw = app.customize_colors()
pump(app, 0.4)
KINDS = (tk.Label, ttk.Label, ttk.Button, ttk.Radiobutton)
shown = [str(w.cget("text")) for w in all_widgets(cw.win) if isinstance(w, KINDS)]
check(cw.win.title() == "Personalizar colores" and "Fondo de la aplicación" in shown and
      "Restablecer los colores predeterminados" in shown and not bf_i18n.missing(),
      f"Spanish: the window, the colours and the buttons are translated ({cw.win.title()})")
app.set_ui_language("en")
settle(app)
cw.close()
app.destroy()

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
