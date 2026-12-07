"""BookForge design tokens: every colour, size and font the interface uses, in one place, for the dark and light themes.
No window code here; bf_theme and bf_ui_shell turn these into Tk styles and drawings.

Source (UI redesign, 2026-11-18): the 16-screen reference set (bookforge_reference.html / CLAUDE_DESIGN_GUIDE.md):
dark #0B141F window, #0F1B28 bars, #142332 cards, #40D3BA teal; light #F1F3F0 window, #FFFEFB cards, #087F75 teal.
Values marked "contrast-corrected" differ from the reference so text reaches WCAG AA (4.5:1) and control outlines 3:1
(see audit() and tests/test_ui_tokens.py). The book page stays warm paper with dark ink in both themes.
"""
import sys

_DARK = {
    # backgrounds
    "bg.app": "#0B141F", "bg.head": "#0F1B28", "bg.sidebar": "#0F1B28", "bg.surface": "#142332",
    "bg.surface_alt": "#1B2D3C", "bg.surface3": "#223745", "bg.input": "#101E2B", "bg.input_disabled": "#0E1924",
    "bg.hover": "#223745", "bg.pressed": "#2A4258", "bg.button": "#1B2D3C", "bg.selected": "#173F47",
    "bg.log": "#0E1A26", "bg.trough": "#101E2B", "bg.page": "#FFF8E8", "bg.page_edge": "#DFD3BB",
    "bg.tooltip": "#223745",
    # text
    "text.primary": "#EDF5F4", "text.muted": "#A6BAC3", "text.faint": "#78939F", "text.disabled": "#67808E",
    "text.on_accent": "#073038", "text.on_button": "#073038", "text.accent": "#40D3BA", "text.warm": "#E6BC79",
    "text.page_ink": "#27312E",
    # borders: cards and separators as the reference; control outlines contrast-corrected (3:1)
    "border.card": "#344B58", "border.subtle": "#283C49", "border.strong": "#57707E", "border.focus": "#40D3BA",
    # accents
    "accent.primary": "#40D3BA", "accent.deep": "#154F50", "accent.button": "#40D3BA",
    "accent.button_hover": "#5EDCC6", "accent.button_pressed": "#33B8A1", "accent.button_disabled": "#29464A",
    "accent.warm": "#E6BC79",
    # states (text colours on panels, and soft backgrounds for message panels)
    "state.error": "#F08A84", "state.error_bg": "#3A2229", "state.warning": "#DDA86B", "state.warning_bg": "#352C22",
    "state.success": "#80DFC2", "state.success_bg": "#123A36", "state.info": "#7FB6E6", "state.info_bg": "#1B3047",
    # scrollbars and selection
    "scroll.thumb": "#3E5766", "scroll.thumb_active": "#57707E", "scroll.trough": "#0F1B28",
    "selection.bg": "#2B575E", "selection.fg": "#EDF5F4",
    # navigation (steps bar, sidebar)
    "nav.bg": "#0F1B28", "nav.active_bg": "#173F47", "nav.active_border": "#40D3BA", "nav.text": "#A6BAC3",
    "nav.active_text": "#EDF5F4", "nav.done": "#40D3BA",
    # dialogs
    "dialog.bg": "#142332", "dialog.border": "#344B58", "dialog.overlay": "#0B141F",
}

_LIGHT = {
    "bg.app": "#F1F3F0", "bg.head": "#FFFEFB", "bg.sidebar": "#FFFEFB", "bg.surface": "#FFFEFB",
    "bg.surface_alt": "#F6F8F5", "bg.surface3": "#E9F1EC", "bg.input": "#F9FBF8", "bg.input_disabled": "#EEF1ED",
    "bg.hover": "#E9F1EC", "bg.pressed": "#DCE9E3", "bg.button": "#F6F8F5", "bg.selected": "#E0F2EA",
    "bg.log": "#ECEFEB", "bg.trough": "#EEF1ED", "bg.page": "#FFF9ED", "bg.page_edge": "#E4D8C2",
    "bg.tooltip": "#18313D",
    "text.primary": "#18313D", "text.muted": "#5A6E79", "text.faint": "#66787F", "text.disabled": "#818B90",
    # muted, faint: contrast-corrected
    "text.on_accent": "#FFFFFF", "text.on_button": "#FFFFFF", "text.accent": "#06736A", "text.warm": "#8E6223",
    "text.page_ink": "#27312E",                                   # accent text, warm text: contrast-corrected
    "border.card": "#CBD8D5", "border.subtle": "#DBE4E1", "border.strong": "#788C93", "border.focus": "#087F75",
    "accent.primary": "#087F75", "accent.deep": "#D8F0E6", "accent.button": "#087F75",
    "accent.button_hover": "#0A8F83", "accent.button_pressed": "#066B62", "accent.button_disabled": "#A9C7C3",
    "accent.warm": "#A97734",
    "state.error": "#B3261E", "state.error_bg": "#FBE9E7", "state.warning": "#8A5A12", "state.warning_bg": "#FBF1DF",
    "state.success": "#146E54", "state.success_bg": "#E0F2EA", "state.info": "#1F5F9E", "state.info_bg": "#E6EFF8",
    "scroll.thumb": "#B5C3C0", "scroll.thumb_active": "#788C93", "scroll.trough": "#F1F3F0",
    "selection.bg": "#CDE9DF", "selection.fg": "#18313D",
    "nav.bg": "#FFFEFB", "nav.active_bg": "#E0F2EA", "nav.active_border": "#087F75", "nav.text": "#5A6E79",
    "nav.active_text": "#18313D", "nav.done": "#087F75",
    "dialog.bg": "#FFFEFB", "dialog.border": "#CBD8D5", "dialog.overlay": "#18313D",
}

# Colours of things drawn on paper or of pictures (the same in both themes: paper is paper): text on a page, the
# selection in the editor's page, ornaments, the cells of a printing sheet, the book on the Home page.
_PAPER_ART = {"page.accent": "#0B6E66", "page.muted": "#6B6257", "page.ornament": "#AA8C63",
              "page.selection": "#CDE9DF", "page.selection_text": "#18313D", "page.cell": "#C9BB9C",
              "art.cover": "#135550", "art.gilt": "#C9A36B", "art.lettering": "#E4D3AE", "art.edge": "#D7C7A4",
              "art.edge_dark": "#AF9C79"}
_DARK.update(_PAPER_ART)
_LIGHT.update(_PAPER_ART)

COLORS = {"dark": _DARK, "light": _LIGHT}

# sizes in pixels at 96 dpi (multiply by scale() for the current Tk scaling); fonts in points (Tk scales those itself)
SPACE = {"xxs": 2, "xs": 4, "sm": 8, "md": 12, "lg": 16, "xl": 24, "xxl": 32}
RADIUS = {"sm": 4, "md": 7, "lg": 13, "button": 9, "pill": 99}   # inputs 7, buttons 9, cards 13 (reference)
CONTROL_H = {"sm": 29, "md": 36, "lg": 38}              # small button 29, input 36, button 38 (reference)
BAR_H = {"top": 72, "steps": 64, "footer": 58}           # the window's bars (reference)
SIDEBAR_W = 220
ICON = {"sm": 16, "md": 20, "lg": 24}
BORDER_W = {"hair": 1, "focus": 2}
FONT_SIZE = {"caption": 9, "small": 9, "body": 10, "label": 10, "button": 10, "title": 12, "heading": 14,
             "page_title": 18, "display": 24, "minimum": 9}

# font stacks: the first family the computer has wins (Inter / EB Garamond only if they are installed - BookForge does
# not register font files for its own interface in Phase 1)
UI_STACK = {"win32": ["Segoe UI"], "darwin": ["SF Pro Text", "Helvetica Neue", "Helvetica"],
            "linux": ["Inter", "Cantarell", "Noto Sans", "DejaVu Sans", "Liberation Sans"]}
UI_SEMIBOLD = {"win32": "Segoe UI Semibold"}             # elsewhere: the UI family in bold
DISPLAY_STACK = ["Georgia", "Gelasio", "EB Garamond", "DejaVu Serif", "Liberation Serif", "Times New Roman", "Times"]
MONO_STACK = ["Consolas", "Menlo", "DejaVu Sans Mono", "Liberation Mono", "Courier New", "Courier"]


def platform_key():
    return "win32" if sys.platform == "win32" else "darwin" if sys.platform == "darwin" else "linux"


def pick(stack, available):
    have = {f.lower() for f in available}
    for f in stack:
        if f.lower() in have:
            return f
    return stack[-1] if stack else "TkDefaultFont"


def fonts(available):
    """{'ui', 'ui_semibold' (family or None = bold), 'display', 'mono'} for a list of installed font families."""
    pk = platform_key()
    ui = pick(UI_STACK[pk], available) if pk != "win32" else "Segoe UI"
    semi = UI_SEMIBOLD.get(pk) if pk == "win32" else None
    return {"ui": ui, "ui_semibold": semi, "display": pick(DISPLAY_STACK, available) if available else "Georgia",
            "mono": pick(MONO_STACK, available) if available else "Consolas"}


def legacy_palette(mode, colors=None):
    """The colours bf_theme has always handed out (PAPER, CARD, INK...), now taken from the tokens (of `colors`, a
    Custom theme built on `mode`, when given)."""
    c = colors or COLORS[mode]
    return dict(PAPER=c["bg.app"], CARD=c["bg.surface"], INK=c["text.primary"], MUTED=c["text.muted"],
                LINE=c["border.strong"], TROUGH=c["bg.button"], FIELD_OFF=c["bg.input_disabled"], LOG=c["bg.log"],
                BASE=c["bg.surface"], DEEP_MIX="#FFFFFF" if mode == "dark" else "#000000",
                DEEP_T=0.55 if mode == "dark" else 0.18, SCROLL=c["scroll.thumb"], SCROLL_TROUGH=c["scroll.trough"],
                SCROLL_ACT=c["scroll.thumb_active"], DISABLED=c["text.disabled"])


# ---------------------------------------------------------------- contrast (WCAG 2.x)
def _lum(h):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4      # noqa: E731
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(a, b):
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


# (foreground token, background token, minimum ratio, what it is)
AUDIT_PAIRS = [
    ("text.primary", "bg.app", 4.5, "body text on the window"), ("text.primary", "bg.surface", 4.5, "body text on a card"),
    ("text.primary", "bg.input", 4.5, "typed text"), ("text.muted", "bg.app", 4.5, "hints on the window"),
    ("text.muted", "bg.surface", 4.5, "hints on a card"), ("text.accent", "bg.surface", 4.5, "teal text / links"),
    ("text.accent", "bg.app", 4.5, "teal text on the window"), ("text.warm", "bg.surface", 4.5, "warm accent text"),
    ("text.on_button", "accent.button", 4.5, "primary button text"), ("text.primary", "bg.button", 4.5, "secondary button text"),
    ("text.on_accent", "accent.primary", 4.5, "tick mark on a teal box"), ("text.primary", "selection.bg", 4.5, "selected text"),
    ("state.error", "bg.surface", 4.5, "error message"), ("state.warning", "bg.surface", 4.5, "warning message"),
    ("state.success", "bg.surface", 4.5, "success message"), ("state.info", "bg.surface", 4.5, "information message"),
    ("state.error", "state.error_bg", 4.5, "error panel"), ("state.warning", "state.warning_bg", 4.5, "warning panel"),
    ("state.success", "state.success_bg", 4.5, "success panel"), ("state.info", "state.info_bg", 4.5, "information panel"),
    ("nav.active_text", "nav.active_bg", 4.5, "selected step"), ("nav.text", "nav.bg", 4.5, "other steps"),
    ("text.page_ink", "bg.page", 4.5, "book page ink"),
    ("border.strong", "bg.surface", 3.0, "control outline on a card"), ("border.strong", "bg.input", 3.0, "field outline"),
    ("border.strong", "bg.app", 3.0, "control outline on the window"), ("border.focus", "bg.surface", 3.0, "focus ring"),
    ("border.focus", "bg.input", 3.0, "focus ring on a field"), ("accent.primary", "bg.surface", 3.0, "teal tick box / toggle"),
    ("scroll.thumb_active", "scroll.trough", 3.0, "scrollbar (dragged)"), ("text.disabled", "bg.surface", 3.0, "disabled text (readable)"),
    ("text.muted", "bg.head", 4.5, "hints on the bars"), ("text.faint", "bg.head", 4.5, "small labels on the sidebar"),
    ("text.faint", "bg.surface", 4.5, "small labels on a card"), ("text.primary", "bg.selected", 4.5, "selected item"),
    ("text.accent", "bg.selected", 4.5, "teal text on a selected item"), ("text.primary", "bg.surface_alt", 4.5,
                                                                            "text on a raised panel"),
    ("text.muted", "bg.surface_alt", 4.5, "hints on a raised panel"), ("text.warm", "bg.surface", 4.5, "gold text"),
]


def audit(mode):
    c = COLORS[mode]
    return [(fg, bg, round(contrast(c[fg], c[bg]), 2), need, what) for fg, bg, need, what in AUDIT_PAIRS]
