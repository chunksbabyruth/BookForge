"""BookForge's colour customization (2.1.0): the ten colours a user can change, 15 swatches for each, the Custom
themes made from them, and the check a typed HEX value must pass. No window code here: BookForge.py draws the
Customize colours window and bf_theme hands the colours to the window.

Appearance is Dark mode, Light mode (BookForge's own colours, never changed) or Custom. Custom keeps two separate
sets of the ten colours - one built on the dark theme, one built on the light theme - and uses the one chosen as its
base. Every other colour of the window (hover shades, input fields, the bars, focus ring...) follows the ten: it
keeps the same relation to its colour as in BookForge's own theme, so a Custom set with BookForge's colours is
exactly the dark or light theme.

The choice is an interface preference, kept in ui.json (never in projects, presets or settings.json):
{"appearance": "dark" | "light" | "custom", "custom_base": "dark" | "light",
 "custom_colors": {"dark": {role: "#RRGGBB"}, "light": {role: "#RRGGBB"}}}
"""
import math
import re

import bf_ui_tokens as tokens
from bf_i18n import N_

MODES = ("dark", "light", "custom")
BASES = ("dark", "light")

# (key, token, label, group, what it colours) - in the order the window lists them
ROLES = [
    ("app_bg", "bg.app", N_("App background"), N_("Backgrounds"),
     N_("The window behind everything else")),
    ("surface", "bg.surface", N_("Main surface"), N_("Backgrounds"),
     N_("Panels, cards, the top bar and the sidebar")),
    ("raised", "bg.surface_alt", N_("Raised surface"), N_("Backgrounds"),
     N_("Buttons, raised panels and boxes inside cards")),
    ("selected", "bg.selected", N_("Selected panel"), N_("Backgrounds"),
     N_("The current step and the selected item in lists")),
    ("text", "text.primary", N_("Primary text"), N_("Text"),
     N_("Headings and the text you read")),
    ("text2", "text.muted", N_("Secondary text"), N_("Text"),
     N_("Hints, descriptions and the names of the other steps")),
    ("action", "accent.primary", N_("Primary action"), N_("Accents"),
     N_("Main buttons, ticks, switches, links and the focus ring")),
    ("gold", "accent.warm", N_("Occasional gold"), N_("Accents"),
     N_("Bookbinding tips, highlights and gentle warnings")),
    ("border", "border.card", N_("Border"), N_("Lines"),
     N_("Outlines of cards, fields and buttons, and separator lines")),
    ("page", "bg.page", N_("Page preview"), N_("Paper"),
     N_("The paper of the book pages drawn in the window")),
]
ROLE_KEYS = [r[0] for r in ROLES]
ROLE_TOKEN = {r[0]: r[1] for r in ROLES}
ROLE_LABEL = {r[0]: r[2] for r in ROLES}
ROLE_GROUP = {r[0]: r[3] for r in ROLES}
ROLE_DESC = {r[0]: r[4] for r in ROLES}
GROUPS = [N_("Backgrounds"), N_("Text"), N_("Accents"), N_("Lines"), N_("Paper")]

# Every other token follows one of the ten (per base theme). Tokens not listed never change: the message colours
# (error, warning, success, information), the book's ink and the colours of things drawn on paper.
_FOLLOW = {
    "dark": {
        "app_bg": ["dialog.overlay", "scroll.trough"],
        "surface": ["dialog.bg", "bg.head", "bg.sidebar", "nav.bg", "bg.input", "bg.input_disabled", "bg.log",
                    "bg.trough", "state.error_bg", "state.warning_bg", "state.success_bg", "state.info_bg"],
        "raised": ["bg.button", "bg.surface3", "bg.hover", "bg.pressed", "bg.tooltip"],
        "selected": ["nav.active_bg", "selection.bg"],
        "text": ["selection.fg", "nav.active_text"],
        "text2": ["nav.text", "text.faint", "text.disabled"],
        "action": ["accent.button", "accent.button_hover", "accent.button_pressed", "accent.button_disabled",
                   "accent.deep", "border.focus", "text.accent", "nav.active_border", "nav.done"],
        "gold": ["text.warm"],
        "border": ["dialog.border", "border.subtle", "border.strong", "scroll.thumb", "scroll.thumb_active"],
        "page": ["bg.page_edge"],
    },
    "light": {
        "app_bg": ["scroll.trough"],
        "surface": ["dialog.bg", "bg.head", "bg.sidebar", "nav.bg", "bg.input", "bg.input_disabled", "bg.log",
                    "bg.trough", "state.error_bg", "state.warning_bg", "state.success_bg", "state.info_bg"],
        "raised": ["bg.button", "bg.surface3", "bg.hover", "bg.pressed"],
        "selected": ["nav.active_bg", "selection.bg"],
        "text": ["selection.fg", "nav.active_text", "bg.tooltip", "dialog.overlay"],
        "text2": ["nav.text", "text.faint", "text.disabled"],
        "action": ["accent.button", "accent.button_hover", "accent.button_pressed", "accent.button_disabled",
                   "accent.deep", "border.focus", "text.accent", "nav.active_border", "nav.done"],
        "gold": ["text.warm"],
        "border": ["dialog.border", "border.subtle", "border.strong", "scroll.thumb", "scroll.thumb_active"],
        "page": ["bg.page_edge"],
    },
}
# text on the primary action colour: whichever of the theme's two inks reads better on it
_ON_ACCENT = ("text.on_accent", "text.on_button")
_ON_ACCENT_INKS = ("#073038", "#FFFFFF")

HEX_RE = re.compile(r"^#?([0-9A-Fa-f]{6})$")


def parse_hex(text):
    """'#40d3ba', '40D3BA' or ' #40D3BA ' -> '#40D3BA'; anything else (3 digits, names, other characters) -> None."""
    m = HEX_RE.match((text or "").strip())
    return "#" + m.group(1).upper() if m else None


def defaults(base):
    """BookForge's own ten colours of a theme ({role: '#RRGGBB'})."""
    c = tokens.COLORS[base]
    return {k: c[t].upper() for k, t, *_ in ROLES}


# ------------------------------------------------------------------ colour maths (sRGB <-> CIE Lab, D65)
def _lin(v):
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def _gam(v):
    return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055


def to_lab(h):
    h = h.lstrip("#")
    r, g, b = (_lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116      # noqa: E731
    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def _lab_rgb(L, a, b):
    fy = (L + 16) / 116
    fx, fz = fy + a / 500, fy - b / 200
    inv = lambda t: t ** 3 if t ** 3 > 216 / 24389 else (116 * t - 16) / (24389 / 27)  # noqa: E731
    x, y, z = inv(fx) * 0.95047, inv(fy), inv(fz) * 1.08883
    r = 3.2406 * x - 1.5372 * y - 0.4986 * z
    g = -0.9689 * x + 1.8758 * y + 0.0415 * z
    bb = 0.0557 * x - 0.2040 * y + 1.0570 * z
    return r, g, bb


def _in_gamut(rgb):
    return all(-1e-4 <= v <= 1 + 1e-4 for v in rgb)


def from_lab(L, a, b):
    """The sRGB colour of a Lab value; out-of-range colours keep their lightness and hue and lose chroma."""
    L = max(0.0, min(100.0, L))
    rgb = _lab_rgb(L, a, b)
    if not _in_gamut(rgb):
        lo, hi = 0.0, 1.0
        for _ in range(30):
            mid = (lo + hi) / 2
            if _in_gamut(_lab_rgb(L, a * mid, b * mid)):
                lo = mid
            else:
                hi = mid
        rgb = _lab_rgb(L, a * lo, b * lo)
    return "#" + "".join(f"{max(0, min(255, round(_gam(max(0.0, min(1.0, v))) * 255))):02X}" for v in rgb)


def from_lch(L, C, H):
    return from_lab(L, C * math.cos(math.radians(H)), C * math.sin(math.radians(H)))


def lch(h):
    L, a, b = to_lab(h)
    return L, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def delta_e(h1, h2):
    a, b = to_lab(h1), to_lab(h2)
    return math.dist(a, b)


def contrast(a, b):
    return tokens.contrast(a, b)


# ------------------------------------------------------------------ the theme made from a Custom set
def theme(base, colors):
    """Every token of a Custom theme: BookForge's own `base` theme with the ten colours of `colors` (missing or
    invalid ones are BookForge's) and the colours that follow them moved the same way."""
    own = dict(tokens.COLORS[base])
    out = dict(own)
    mine = defaults(base)
    for role, tok in ROLE_TOKEN.items():
        v = parse_hex((colors or {}).get(role, ""))
        mine[role] = v or mine[role]
        out[tok] = mine[role]
    for role, follows in _FOLLOW[base].items():
        parent_new, parent_own = mine[role], own[ROLE_TOKEN[role]].upper()
        if parent_new == parent_own:
            continue                                   # unchanged: exactly BookForge's colours
        pn, po = to_lab(parent_new), to_lab(parent_own)
        for tok in follows:
            d = to_lab(own[tok])
            out[tok] = from_lab(*(pn[i] + d[i] - po[i] for i in range(3)))
    if mine["action"] != own["accent.primary"].upper():
        ink = max(_ON_ACCENT_INKS, key=lambda c: contrast(c, out["accent.button"]))
        for tok in _ON_ACCENT:
            out[tok] = ink
    return out


# pairs the colour window checks, with the minimum contrast (WCAG AA): (fg token, bg token, need, what)
READABILITY = [
    ("text.primary", "bg.app", 4.5, N_("Primary text on the app background")),
    ("text.primary", "bg.surface", 4.5, N_("Primary text on the main surface")),
    ("text.primary", "bg.surface_alt", 4.5, N_("Primary text on a raised surface")),
    ("text.primary", "bg.selected", 4.5, N_("Primary text on the selected panel")),
    ("text.muted", "bg.surface", 4.5, N_("Secondary text on the main surface")),
    ("text.muted", "bg.app", 4.5, N_("Secondary text on the app background")),
    ("text.accent", "bg.surface", 4.5, N_("Links and teal text on the main surface")),
    ("text.on_button", "accent.button", 4.5, N_("Text on the primary action buttons")),
    ("accent.primary", "bg.surface", 3.0, N_("Ticks and switches on the main surface")),
    ("text.warm", "bg.surface", 4.5, N_("Gold text on the main surface")),
    ("border.card", "bg.app", 1.2, N_("Card borders against the app background")),
    ("text.page_ink", "bg.page", 4.5, N_("The book's ink on the page preview")),
]
ROLE_PAIRS = {"app_bg": ("bg.app",), "surface": ("bg.surface",), "raised": ("bg.surface_alt",),
              "selected": ("bg.selected",), "text": ("text.primary",), "text2": ("text.muted",),
              "action": ("text.accent", "accent.button", "accent.primary"), "gold": ("text.warm",),
              "border": ("border.card",), "page": ("bg.page",)}


def readability(base, colors, role=None):
    """[(what, ratio, need)] of the pairs below their minimum (only those that involve `role` when given)."""
    t = theme(base, colors)
    out = []
    for fg, bg, need, what in READABILITY:
        if role and not ({fg, bg} & set(ROLE_PAIRS[role])):
            continue
        r = contrast(t[fg], t[bg])
        if r + 1e-9 < need:
            out.append((what, round(r, 2), need))
    return out


# ------------------------------------------------------------------ 15 swatches for each colour
# per role: the region the 14 other swatches are picked from, around BookForge's colour - lightness offsets (CIE L)
# and chroma levels (None = the colour's own chroma: the accents keep theirs and change hue); the light theme's
# near-white backgrounds have little room for lightness, so they may be a little more colourful
_SPEC = {
    "app_bg": {"dl": (-3, -1.5, 0, 1.5, 3, 6), "chroma": (0, 5, 10, 15), "chroma_light": (0, 5, 10, 15, 20, 25)},
    "surface": {"dl": (-4.5, -3, -1.5, 0, 1.5, 3, 6), "chroma": (0, 5, 10, 15), "chroma_light": (0, 5, 10, 15, 20, 25)},
    "raised": {"dl": (-3, -1.5, 0, 1.5, 3, 6), "chroma": (0, 5, 10, 15), "chroma_light": (0, 5, 10, 15, 20, 25)},
    "selected": {"dl": (-4, 0, 4), "chroma": (8, 14, 20)},
    "text": {"dl": (-9, -6, -3, 0, 2), "chroma": (0, 4, 8, 12)},
    "text2": {"dl": (-5, 0, 5), "chroma": (0, 6, 12)},
    "action": {"dl": (-4, 0, 4), "chroma": (None,)},
    "gold": {"dl": (-4, 0, 4), "chroma": (None,)},
    "border": {"dl": (-5, 0, 5), "chroma": (0, 7, 14)},
    "page": {"dl": (-6, -4, -2, 0, 1.5), "chroma": (0, 4, 8, 12)},
}
# what a swatch must keep, against BookForge's other colours of the theme: (other role, minimum contrast)
_KEEP = {
    "app_bg": [("text", 4.5), ("text2", 4.5)], "surface": [("text", 4.5), ("text2", 4.5)],
    "raised": [("text", 4.5)], "selected": [("text", 4.5)],
    "text": [("surface", 4.5), ("app_bg", 4.5)], "text2": [("surface", 4.5), ("app_bg", 4.5)],
    "action": [("surface", 3.0)], "gold": [("surface", 3.0)],
    "border": [], "page": [],
}
_INK = "#27312E"
_MIN_APART = 6.0          # CIE76 colour difference between any two swatches (clearly different colours)


def _usable(role, base, hexv):
    d = defaults(base)
    for other, need in _KEEP[role]:
        if contrast(hexv, d[other]) < need:
            return False
    if role == "page" and contrast(hexv, _INK) < 7.0:
        return False
    if role == "border" and contrast(hexv, d["surface"]) < 1.25:
        return False
    return True


def _swatches(role, base):
    """BookForge's colour first, then 14 usable colours spread as far apart as the role allows (each next one is
    the candidate furthest from all chosen so far), listed greys first, then by hue."""
    own = defaults(base)[role]
    L0, C0, H0 = lch(own)
    spec = _SPEC[role]
    cands = []
    for dl in spec["dl"]:
        for c in spec.get("chroma_" + base, spec["chroma"]):
            cc = C0 if c is None else c
            for hue in range(0, 360, 15) if cc > 0.5 else (0,):
                h = from_lch(min(99.5, L0 + dl), cc, hue)
                if h not in cands and _usable(role, base, h):
                    cands.append(h)
    chosen = [own]
    labs = {h: to_lab(h) for h in cands + [own]}
    while len(chosen) < 15:
        best, best_d = None, -1.0
        for h in cands:
            if h in chosen:
                continue
            dmin = min(math.dist(labs[h], labs[o]) for o in chosen)
            if dmin > best_d:
                best, best_d = h, dmin
        if best is None or best_d < _MIN_APART:
            break
        chosen.append(best)
    rest = sorted(chosen[1:], key=lambda h: (lch(h)[1] >= 3, round(lch(h)[2] / 15), lch(h)[0]))
    return [own] + rest


_CACHE = {}


def swatches(role, base):
    """15 colours for a role (the first is BookForge's own), all usable with the theme's other colours."""
    k = (role, base)
    if k not in _CACHE:
        _CACHE[k] = _swatches(role, base)
    return list(_CACHE[k])


# ------------------------------------------------------------------ the preference (ui.json)
def load(prefs):
    """The appearance from ui.json's contents (anything missing or invalid: BookForge's own)."""
    prefs = prefs if isinstance(prefs, dict) else {}
    mode = prefs.get("appearance")
    base = prefs.get("custom_base") if prefs.get("custom_base") in BASES else "dark"
    cols = {}
    saved = prefs.get("custom_colors") if isinstance(prefs.get("custom_colors"), dict) else {}
    for b in BASES:
        mine = saved.get(b) if isinstance(saved.get(b), dict) else {}
        d = defaults(b)
        cols[b] = {k: parse_hex(mine.get(k, "") if isinstance(mine.get(k, ""), str) else "") or d[k]
                   for k in ROLE_KEYS}
    return {"appearance": mode if mode in MODES else None, "custom_base": base, "custom_colors": cols}


def store(prefs, state):
    """Put the appearance into ui.json's contents (only the colours that differ from BookForge's are kept)."""
    prefs["appearance"] = state["appearance"]
    prefs["custom_base"] = state["custom_base"]
    prefs["custom_colors"] = {b: {k: v for k, v in state["custom_colors"][b].items() if v != defaults(b)[k]}
                              for b in BASES}
    return prefs
