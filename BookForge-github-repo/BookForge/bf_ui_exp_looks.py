"""The three new looks of the Experimental layout (BookForge 3.0): Paper and ink, Midnight Grimoire, Big and clear. Each is a
whole set of the interface's colours, made from ten (bf_colors.theme, as Custom colours are), so text stays readable; Big and
clear also makes every word and button larger. Dark, Light and your own colours are there as before; Legacy never shows these.

Kept in ui.json: "look" (the look), "look_was_dark" (what to go back to)."""
import bf_colors
from bf_i18n import N_

LOOKS = [("", N_("Dark, Light or your own colours"), None, 1.0, {}),
         ("paper", N_("Paper and ink"), "light", 1.0, {"app_bg": "#EADFC6", "surface": "#FBF4E3", "raised": "#F3E9D2", "selected": "#E7D3A8", "text": "#2C2118", "text2": "#66533E",
             "action": "#7C2D2A", "gold": "#8A5A12", "border": "#CDBB95", "page": "#FFFAEE"}),
         ("grimoire", N_("Midnight Grimoire"), "dark", 1.0, {"app_bg": "#0C0A18", "surface": "#17132A", "raised": "#211B3A", "selected": "#3A2C62", "text": "#F1EBFF", "text2": "#B9AEDA",
             "action": "#D9B65C", "gold": "#E9CB85", "border": "#41376A", "page": "#FBF1DC"}),
         ("clear", N_("Big and clear"), "light", 1.22, {"app_bg": "#FFFFFF", "surface": "#FFFFFF", "raised": "#F2F4F7", "selected": "#CFE3FF", "text": "#000000", "text2": "#2F3740",
             "action": "#0B4FA8", "gold": "#7A4A00", "border": "#7B8794", "page": "#FFFFFF"})]
BY_KEY = {x[0]: x for x in LOOKS}


def look(app):
    """The look in use: only in the Experimental layout."""
    p = app._ui_prefs()
    k = p.get("look") or ""
    return k if p.get("layout") == "experimental" and k in BY_KEY else ""


def colors(app):
    k = look(app)
    if not k:
        return None
    _k, _n, base, _z, ten = BY_KEY[k]
    t = bf_colors.theme(base, ten)
    if k == "clear":                                   # (stronger lines round every box and button)
        t.update({"border.strong": "#3A4450", "border.subtle": "#9AA5B1"})
    return t


def dark(app):
    """Is the look in use a dark one? (None: no look, so the app's own Dark or Light)"""
    k = look(app)
    return None if not k else BY_KEY[k][2] == "dark"


def fit_scale(app):
    """Big and clear: every word, picture and button larger (Tk's own scale, which every size here is worked out from)."""
    if "_tk_scale" not in app.__dict__:
        app._tk_scale = float(app.tk.call("tk", "scaling"))
    want = app._tk_scale * BY_KEY[look(app)][3]
    import bf_theme as th
    th.SCALED = abs(want - app._tk_scale) > 1e-3
    if abs(float(app.tk.call("tk", "scaling")) - want) > 1e-3:
        app.tk.call("tk", "scaling", want)
        import bf_ui_shell as shell
        shell.forget_measures()
        return True
    return False


def set_look(app, key, parent=None):
    """Change the look (the window is made again, as for dark and light). False: BookForge is busy."""
    p = app._ui_prefs()
    if key == look(app):
        return True
    if app.busy:
        from tkinter import messagebox
        messagebox.showinfo("Appearance", "Wait until the preview or the printing files are made, then choose the colours again.",
                            parent=parent or app)
        return False
    if key:
        if not look(app):
            p["look_was_dark"] = bool(app.dark)
        p["look"] = key
    else:
        p.pop("look", None)
    app._save_ui_prefs()
    now = dark(app)
    app._rebuild(dark=now if now is not None else own_dark(app))
    return True


def own_dark(app):
    """Dark or Light as it was before a look was chosen."""
    ap = app.appearance()
    if ap["mode"] == "custom":
        return ap["base"] == "dark"
    return bool(app._ui_prefs().get("look_was_dark", app.dark))


def appearance_chosen(app, dark_now):
    """Dark, Light or Custom colours were chosen (App.set_appearance): they take the place of the look in use. In Legacy the look
    is only remembered, for when you go back."""
    p = app._ui_prefs()
    if look(app):
        p.pop("look", None)
        p.pop("look_was_dark", None)
    elif p.get("look"):
        p["look_was_dark"] = bool(dark_now)
