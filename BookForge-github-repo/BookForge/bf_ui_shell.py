"""BookForge window shell (UI redesign, 2026-11-18): the drawing pieces of the new interface.

- icons: the reference icon set (24 x 24 line drawings, stroke 1.7) drawn with Pillow at any size and colour;
- rounded panels (cards, notices, the icon box of a step heading), pills and tags, drawn with smooth corners;
- rounded button and field styles for ttk, made per background colour so their corners blend in;
- the steps bar (Stepper: the same select / current / draw API the old tab shelf had), the sidebar, and the step
  page (StagePage: a heading, a scrolling column of cards - .canvas / .inner / .wheel() as before - and a side column).

Only interface drawing lives here: every control still sets the same setting (App.var) as before, and every text goes
through bf_i18n.T. Colours, sizes and fonts come from the design tokens (bf_ui_tokens, via bf_theme).
"""
import collections
import contextlib
import math
import re
import sys
import threading
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

import bf_theme as th
import bf_ui_tokens as tokens
from bf_i18n import T

_IMG = {}            # PhotoImages must stay referenced while Tk uses them
_FONTS = {}          # (2.2.0) Tk fonts made once and kept: (the Tk interpreter, the font's description) -> Font
_WIDTHS = {}         # (2.2.0) text widths already measured: (the font's description, text) -> pixels


# ---------------------------------------------------------------- only the window's thread speaks to the window
_LATER = collections.deque()      # (3.1.0) what another thread found unused: [(its class's __del__, the object)]


def clean_in_window(app):
    """(3.1.0) Python lets go of unused things in whatever thread happens to run then. The variables, pictures and fonts of a
    window that was closed tell the window as they go; from the thread that makes the pages that call waits for the window,
    and when the window was waiting for that thread (to draw a page) BookForge stood still for good. They are kept here instead
    until the window's own thread lets them go."""
    from PIL import ImageTk
    here, window, later = threading.get_ident, threading.main_thread().ident, _LATER      # (still there when BookForge closes)

    def guard(cls):
        old = cls.__dict__.get("__del__")
        if old is None or getattr(old, "_bf_guard", False):
            return

        def __del__(self):
            if here() == window:
                old(self)
            else:
                later.append((old, self))
        __del__._bf_guard = True
        cls.__del__ = __del__
    for cls in (tk.Variable, tk.Image, tkfont.Font, ImageTk.PhotoImage, ImageTk.BitmapImage):
        guard(cls)

    def sweep():
        while later:
            old, thing = later.popleft()
            try:
                old(thing)
            except Exception:                                    # noqa: BLE001  (its window is gone: nothing to tell)
                pass
        app.after(700, sweep)
    app.after(700, sweep)


# ---------------------------------------------------------------- fonts (reference sizes are pixels at 96 dpi)
def pt(px):
    """Points for a reference size in pixels (never below the 9 pt minimum)."""
    return max(tokens.FONT_SIZE["minimum"], int(round(px * 0.75)))


def ui(px, bold=False):
    return th.semi(pt(px)) if bold else (th.UI, pt(px))


def display(px, italic=False):
    return (th.DISPLAY, pt(px), "bold") if not italic else (th.DISPLAY, pt(px), "italic")


def measured_font(widget, **opts):
    """(2.2.0) A Tk font for drawing and measuring text that is made once and kept, and that remembers the widths
    it measured: the steps bar, tags and the sample pages measure the same words every time they are drawn, and
    each measure is a call into Tk (slow on Windows). The same font description always gives the same widths;
    forget_measures() starts again (a theme or language change)."""
    key = (widget.tk, tuple(sorted((k, v if not isinstance(v, list) else tuple(v)) for k, v in opts.items())))
    f = _FONTS.get(key)
    if f is None:
        if len(_FONTS) > 600:
            _FONTS.clear()
        f = _FONTS[key] = _MeasuredFont(widget, key[1], opts)
    return f


def forget_measures():
    _FONTS.clear()
    _WIDTHS.clear()


class _MeasuredFont(tkfont.Font):
    """A Tk font that remembers the widths it measured (see measured_font)."""

    def __init__(self, widget, desc, opts):
        super().__init__(root=widget, **opts)
        self._desc = desc

    def measure(self, text, displayof=None):
        if displayof is not None:
            return super().measure(text, displayof)
        k = (self._desc, text)
        w = _WIDTHS.get(k)
        if w is None:
            if len(_WIDTHS) > 40000:
                _WIDTHS.clear()
            w = _WIDTHS[k] = super().measure(text)
        return w


def fit_text(widget, text, font, room):
    """text shortened with … so it fits room pixels on one line in font (unchanged when it fits)."""
    fnt = measured_font(widget, font=font)
    if fnt.measure(text) <= room:
        return text
    while len(text) > 1 and fnt.measure(text.rstrip() + "…") > room:
        text = text[:-1]
    return text.rstrip() + "…"


# ---------------------------------------------------------------- icons
PATHS = {
    "book": '<path d="M12 6c-3-2-6-2-9-1v14c3-1 6-1 9 1 3-2 6-2 9-1V5c-3-1-6-1-9 1Z"/><path d="M12 6v14"/>',
    "upload": '<path d="M12 16V3m-5 5 5-5 5 5"/><path d="M3 14v6h18v-6"/>',
    "file": '<path d="M7 3h8l5 5v13H7Z"/><path d="M15 3v6h5"/>',
    "monitor": '<rect x="2" y="4" width="20" height="13" rx="2"/><path d="M8 21h8M12 17v4"/>',
    "scissors": '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4 8.1 15.9M14.5 14.5 20 20M8.1 8.1 12 12"/>',
    "layers": '<path d="m12 3-9 5 9 5 9-5-9-5Zm-9 9 9 5 9-5M3 16l9 5 9-5"/>',
    "list": '<path d="M9 6h12M9 12h12M9 18h12"/><path d="M3 6h2M3 12h2M3 18h2"/>',
    "ruler": '<path d="m4 17 13-13 4 4-13 13-4-4Z"/><path d="m12 9 3 3M9 12l2 2M15 6l2 2"/>',
    "edit": '<path d="M3 21h18M5 17l-1 3 3-1L19 7l-3-3Z"/>',
    "printer": '<rect x="6" y="2" width="12" height="6"/><path d="M6 17H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 '
               '2v5a2 2 0 0 1-2 2h-2"/><path d="M6 14h12v8H6z"/>',
    "home": '<path d="m3 11 9-8 9 8v10h-6v-7H9v7H3Z"/>',
    "settings": '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M19 5l-2 2M7 '
                '17l-2 2"/>',
    "help": '<circle cx="12" cy="12" r="10"/><path d="M9.5 9a2.5 2.5 0 0 1 5 0c0 2-2.5 2-2.5 4m0 4v.5"/>',
    "folder": '<path d="M3 5h7l2 3h9v12H3Z"/>',
    "save": '<path d="M4 3h14l3 3v15H3V3Z"/><path d="M7 3v7h10V3M7 21v-7h10v7"/>',
    "eye": '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/>',
    "check": '<path d="m4 12 5 5L20 6"/>',
    "arrow": '<path d="M4 12h16m-6-6 6 6-6 6"/>',
    "back": '<path d="M20 12H4m6-6-6 6 6 6"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="m16 16 5 5"/>',
    "plus": '<path d="M12 4v16M4 12h16"/>',
    "info": '<circle cx="12" cy="12" r="10"/><path d="M12 10v7M12 7v.5"/>',
    "sparkle": '<path d="m12 2 2.4 7.6L22 12l-7.6 2.4L12 22l-2.4-7.6L2 12l7.6-2.4Z"/>',
    "down": '<path d="m5 9 7 7 7-7"/>',
    "up": '<path d="m5 15 7-7 7 7"/>',
    "lock": '<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
    "columns": '<path d="M3 4h18v16H3zM12 4v16"/>',
    "image": '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m3 19 6-6 3 3 3-3 '
             '6 6"/>',
    # (not in the reference set, drawn the same way)
    "moon": '<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5Z"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5 19 19M19 5l-1.5 '
           '1.5M6.5 17.5 5 19"/>',
    "refresh": '<path d="M20 11a8 8 0 1 0-2.3 5.7"/><path d="M20 4v7h-7"/>',
    "x": '<path d="M6 6l12 12M18 6 6 18"/>',
    "warn": '<path d="M12 3 2 20h20Z"/><path d="M12 10v5M12 17.5v.5"/>',
    "download": '<path d="M12 3v13m-5-5 5 5 5-5"/><path d="M3 14v6h18v-6"/>',
    "grip": '<path d="M9 6v.5M15 6v.5M9 12v.5M15 12v.5M9 18v.5M15 18v.5"/>',
    "expand": '<path d="M14 4h6v6M10 20H4v-6M20 4l-7 7M4 20l7-7"/>',          # (2.4.0: a bigger view of a page)
    # (UI Phase 7: Page Design's sections)
    "type": '<path d="M2 19 7.5 5 13 19M4.3 14h6.4"/><circle cx="18" cy="15.5" r="3.2"/><path d="M21.2 11.5V19"/>',
    "align": '<path d="M4 5h16M4 9.5h10M4 14h16M4 18.5h10"/>',
    "hash": '<path d="M10 3 8 21M16 3l-2 18M4 8.5h17M3 15.5h17"/>',
    # (UI Phase 8: the Book Editor's toolbar)
    "bold": '<path d="M7 4h6a4 4 0 0 1 0 8H7Z"/><path d="M7 12h7a4 4 0 0 1 0 8H7Z"/>',
    "italic": '<path d="M10 4h8M6 20h8M14 4l-4 16"/>',
    "underline": '<path d="M7 4v7a5 5 0 0 0 10 0V4"/><path d="M5 21h14"/>',
    "strike": '<path d="M16.5 7c-.7-1.8-2.4-3-4.6-3C9.3 4 7.5 5.4 7.5 7.4c0 1.4.9 2.4 2.4 3"/><path d="M4 12h16"/><path d='
              '"M7.5 17c.7 1.8 2.5 3 4.8 3 2.7 0 4.4-1.4 4.4-3.5 0-.8-.2-1.4-.7-2"/>',
    "sup": '<path d="m4 9 8 10M12 9l-8 10"/><path d="M15.5 6.2a2 2 0 0 1 3.8.8c0 1.5-3.8 2.8-3.8 4.5h4"/>',
    "sub": '<path d="m4 5 8 10M12 5l-8 10"/><path d="M15.5 14.7a2 2 0 0 1 3.8.8c0 1.5-3.8 2.8-3.8 4.5h4"/>',
    "colour": '<path d="m5 16 7-13 7 13M7.6 11h8.8"/><path d="M3 21h18"/>',
    "clear": '<path d="M5 7V4h14v3M9.5 20h4M12 4l-2.5 16"/><path d="m15 15 5 5M20 15l-5 5"/>',
    "al_left": '<path d="M4 6h16M4 10h10M4 14h16M4 18h10"/>',
    "al_center": '<path d="M4 6h16M7 10h10M4 14h16M7 18h10"/>',
    "al_right": '<path d="M4 6h16M10 10h10M4 14h16M10 18h10"/>',
    "al_justify": '<path d="M4 6h16M4 10h16M4 14h16M4 18h16"/>',
    "undo": '<path d="M9 13 4 8l5-5"/><path d="M4 8h10a6 6 0 0 1 0 12h-3"/>',
    "redo": '<path d="m15 13 5-5-5-5"/><path d="M20 8H10a6 6 0 0 0 0 12h3"/>',
    "outdent": '<path d="M21 5H11M21 12H11M21 19H11"/><path d="M7 8l-4 4 4 4"/>',
    "indent": '<path d="M21 5H11M21 12H11M21 19H11"/><path d="m3 8 4 4-4 4"/>',
    "scene": '<path d="M3 5h18M3 19h18"/><path d="M7 12h.5M12 12h.5M17 12h.5"/>',
    "linebreak": '<path d="M20 4v7a4 4 0 0 1-4 4H5"/><path d="m9 11-4 4 4 4"/>',
    "trash": '<path d="M3 6h18M9 6V3h6v3M5.5 6l1 15h11l1-15"/><path d="M10 10.5v6M14 10.5v6"/>',
    "newpage": '<path d="M7 3h10v6H7z"/><path d="M3 12h3M10.5 12h3M18 12h3"/><path d="M7 15h10v6H7z"/>',
}

_NUM = r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?"
_TOK = re.compile(r"[MmLlHhVvCcSsAaZz]|" + _NUM)


def _arc(x1, y1, rx, ry, phi, fa, fs, x2, y2):
    """Points along an SVG elliptical arc (endpoint form), without the start point."""
    if rx == 0 or ry == 0:
        return [(x2, y2)]
    p = math.radians(phi)
    cp, sp = math.cos(p), math.sin(p)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p, y1p = cp * dx + sp * dy, -sp * dx + cp * dy
    rx, ry = abs(rx), abs(ry)
    lam = x1p ** 2 / rx ** 2 + y1p ** 2 / ry ** 2
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    coef = math.sqrt(max(0.0, num / den)) if den else 0.0
    if fa == fs:
        coef = -coef
    cxp, cyp = coef * rx * y1p / ry, -coef * ry * x1p / rx
    cx, cy = cp * cxp - sp * cyp + (x1 + x2) / 2, sp * cxp + cp * cyp + (y1 + y2) / 2

    def ang(ux, uy, vx, vy):
        a = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
        return a
    ux, uy = (x1p - cxp) / rx, (y1p - cyp) / ry
    vx, vy = (-x1p - cxp) / rx, (-y1p - cyp) / ry
    t1 = ang(1, 0, ux, uy)
    dt = ang(ux, uy, vx, vy)
    if not fs and dt > 0:
        dt -= 2 * math.pi
    elif fs and dt < 0:
        dt += 2 * math.pi
    n = max(4, int(abs(dt) / (math.pi / 18)))
    out = []
    for i in range(1, n + 1):
        t = t1 + dt * i / n
        out.append((cx + rx * math.cos(t) * cp - ry * math.sin(t) * sp, cy + rx * math.cos(t) * sp + ry * math.sin(t) * cp))
    return out


def _path(d):
    """[(points, closed)] for an SVG path's d attribute (M L H V C A Z, absolute and relative)."""
    toks = _TOK.findall(d)
    out, pts, cmd, i = [], [], None, 0
    x = y = sx = sy = 0.0
    last_c2 = None                    # the second control point of the last curve (for S / s)

    def num():
        nonlocal i
        v = float(toks[i])
        i += 1
        return v
    while i < len(toks):
        if re.fullmatch(r"[A-Za-z]", toks[i]):
            cmd = toks[i]
            i += 1
            if cmd in "Zz":
                if pts:
                    out.append((pts, True))
                pts = []
                x, y = sx, sy
                continue
        rel = cmd.islower()
        c = cmd.upper()
        if c not in "CS":
            last_c2 = None
        if c == "M":
            nx, ny = num(), num()
            if rel:
                nx, ny = x + nx, y + ny
            if pts:
                out.append((pts, False))
            x, y, sx, sy = nx, ny, nx, ny
            pts = [(x, y)]
            cmd = "l" if rel else "L"
        elif c == "L":
            nx, ny = num(), num()
            x, y = (x + nx, y + ny) if rel else (nx, ny)
            pts.append((x, y))
        elif c == "H":
            nx = num()
            x = x + nx if rel else nx
            pts.append((x, y))
        elif c == "V":
            ny = num()
            y = y + ny if rel else ny
            pts.append((x, y))
        elif c in "CS":
            if c == "C":
                a = [num() for _ in range(6)]
                if rel:
                    a = [a[0] + x, a[1] + y, a[2] + x, a[3] + y, a[4] + x, a[5] + y]
            else:
                b = [num() for _ in range(4)]
                if rel:
                    b = [b[0] + x, b[1] + y, b[2] + x, b[3] + y]
                c1 = (2 * x - last_c2[0], 2 * y - last_c2[1]) if last_c2 else (x, y)
                a = [c1[0], c1[1]] + b
            x0, y0 = x, y
            for k in range(1, 13):
                t = k / 12
                mt = 1 - t
                pts.append((mt ** 3 * x0 + 3 * mt * mt * t * a[0] + 3 * mt * t * t * a[2] + t ** 3 * a[4],
                            mt ** 3 * y0 + 3 * mt * mt * t * a[1] + 3 * mt * t * t * a[3] + t ** 3 * a[5]))
            x, y = a[4], a[5]
            last_c2 = (a[2], a[3])
            continue
        elif c == "A":
            rx, ry, phi, fa, fs, nx, ny = num(), num(), num(), num(), num(), num(), num()
            if rel:
                nx, ny = x + nx, y + ny
            pts += _arc(x, y, rx, ry, phi, int(fa), int(fs), nx, ny)
            x, y = nx, ny
        else:
            i += 1
    if pts:
        out.append((pts, False))
    return out


def _shapes(svg):
    out = []
    for tag, attrs in re.findall(r"<(\w+)([^>]*)/>", svg):
        a = dict(re.findall(r'(\w+)="([^"]*)"', attrs))
        if tag == "path":
            out += _path(a["d"])
        elif tag == "circle":
            cx, cy, r = float(a["cx"]), float(a["cy"]), float(a["r"])
            out.append(([(cx + r * math.cos(t * math.pi / 24), cy + r * math.sin(t * math.pi / 24)) for t in range(48)],
                        True))
        elif tag == "rect":
            x, y, w, h = (float(a[k]) for k in ("x", "y", "width", "height"))
            r = float(a.get("rx", 0))
            if r:
                d = (f"M{x + r} {y}H{x + w - r}A{r} {r} 0 0 1 {x + w} {y + r}V{y + h - r}A{r} {r} 0 0 1 {x + w - r} "
                     f"{y + h}H{x + r}A{r} {r} 0 0 1 {x} {y + h - r}V{y + r}A{r} {r} 0 0 1 {x + r} {y}Z")
                out += _path(d)
            else:
                out.append(([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], True))
    return out


def icon_pil(name, px, color, stroke=1.7):
    """An icon as a Pillow image (transparent background), px wide and high, in one colour."""
    from PIL import Image, ImageDraw
    k = 4
    S = px * k
    sc = S / 24.0
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    w = max(k, int(round(stroke * sc * (1.12 if px <= 16 else 1.0))))
    r = w / 2
    for pts, closed in _shapes(PATHS.get(name, PATHS["book"])):
        P = [(px_ * sc, py_ * sc) for px_, py_ in pts]
        if closed and P:
            P = P + [P[0]]
        if len(P) == 1:
            P = P + [(P[0][0], P[0][1] + 0.5 * sc)]
        d.line(P, fill=color, width=w, joint="curve")
        for qx, qy in (P[0], P[-1]):
            d.ellipse((qx - r, qy - r, qx + r, qy + r), fill=color)
        if not closed:
            for qx, qy in P[1:-1]:
                d.ellipse((qx - r, qy - r, qx + r, qy + r), fill=color)
    return im.resize((px, px), Image.LANCZOS)


def icon(name, px, color):
    """An icon as a Tk image (cached)."""
    key = ("icon", name, px, color)
    if key not in _IMG:
        from PIL import ImageTk
        _IMG[key] = ImageTk.PhotoImage(icon_pil(name, px, color))
    return _IMG[key]


# ---------------------------------------------------------------- rounded shapes
def has_focus(w):
    """Does w have the keyboard focus? (UI Phase 11: Tk's focus_get raises KeyError while a dropdown's list is open -
    its little window isn't one tkinter made - and a control redrawn then was left half drawn.)"""
    try:
        return w.focus_get() is w
    except (KeyError, tk.TclError):
        return False


_ARE_SPECIAL = set("\\^$.|?*+()[]{}")


def text_search(t, pat, start, stop="end", nocase=False):
    """Find the words pat in a Tk Text at or after start: (start index, end index) of the match, or ("", "").
    UI Phase 11 (the Find & replace crash):
    - Tk 8.6's case-insensitive search of plain words (t.search(..., nocase=True)) crashes the whole program (a
      segmentation fault) when the text or the words hold a character outside Unicode's Basic Multilingual Plane - an
      emoji, a flag, a skin tone. Its regular-expression search doesn't: the words are searched as a regular
      expression that matches them literally (every special character escaped).
    - Tk 8.6 keeps such a character as two units: line.column positions and the search's match length count two,
      while "+1c" steps over the whole character (Tk 8.6.14) and Python counts one. So the match's end isn't worked
      out from a length in one of those units and hoped right: the candidates are checked against the text."""
    if not pat:
        return "", ""
    n = tk.IntVar(master=t)
    if nocase:
        lit = "".join("\\" + c if c in _ARE_SPECIAL else c for c in pat)
        pos = t.search(lit, start, stopindex=stop, nocase=True, regexp=True, count=n)
    else:
        pos = t.search(pat, start, stopindex=stop, count=n)
    if not pos or n.get() <= 0:
        return "", ""
    k = n.get()
    line, col = pos.split(".")
    cands = ([f"{line}.{int(col) + k}"] if "\n" not in pat else []) + [f"{pos}+{k}c", f"{pos}+{len(pat)}c"]
    want = pat.casefold() if nocase else pat
    ends = []
    for c in cands:
        end = t.index(c)
        got = t.get(pos, end)
        if (got.casefold() if nocase else got) == want:
            return pos, end
        ends.append(end)
    return pos, ends[0]


def rounded_pil(w, h, r, fill, border=None, outer=None, bw=1.0, bar=None, ring=None):
    """A rounded rectangle (drawn 4x larger, then scaled down for smooth corners). outer: the colour around it
    (None = transparent); bar: a 3 px accent line down the left side; ring: an outer focus line."""
    from PIL import Image, ImageDraw
    k = 4
    im = Image.new("RGBA", (w * k, h * k), outer or (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    inset = 0
    if ring:
        d.rounded_rectangle((0, 0, w * k - 1, h * k - 1), radius=(r + 2) * k, fill=ring)
        inset = int(2 * k)
    box = (inset, inset, w * k - 1 - inset, h * k - 1 - inset)
    d.rounded_rectangle(box, radius=r * k, fill=border or fill)
    if border and bw > 0:
        b = int(round(bw * k))
        d.rounded_rectangle((box[0] + b, box[1] + b, box[2] - b, box[3] - b), radius=max(0, r * k - b), fill=fill)
    if bar:
        mask = Image.new("L", im.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle(box, radius=r * k, fill=255)
        barim = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(barim).rectangle((box[0], box[1], box[0] + 3 * k, box[3]), fill=bar)
        im.paste(barim, (0, 0), Image.composite(barim, Image.new("RGBA", im.size, (0, 0, 0, 0)), mask).split()[3])
    return im.resize((w, h), Image.LANCZOS)


def rounded(w, h, r, fill, border=None, outer=None, bw=1.0, bar=None, ring=None):
    key = ("round", w, h, r, fill, border, outer, bw, bar, ring)
    if key not in _IMG:
        from PIL import ImageTk
        _IMG[key] = ImageTk.PhotoImage(rounded_pil(w, h, r, fill, border, outer, bw, bar, ring))
    return _IMG[key]


def _corners(r, fill, border, outer, bar=None):
    """The four corner pieces (r x r Tk images) of a rounded panel."""
    key = ("corners", r, fill, border, outer, bar)
    if key not in _IMG:
        from PIL import ImageTk
        big = rounded_pil(2 * r + 2, 2 * r + 2, r, fill, border, outer, bar=bar)
        n = 2 * r + 2
        _IMG[key] = {"nw": ImageTk.PhotoImage(big.crop((0, 0, r, r))),
                     "ne": ImageTk.PhotoImage(big.crop((n - r, 0, n, r))),
                     "sw": ImageTk.PhotoImage(big.crop((0, n - r, r, n))),
                     "se": ImageTk.PhotoImage(big.crop((n - r, n - r, n, n)))}
    return _IMG[key]


def scaling(w):
    try:
        return max(1.0, float(w.tk.call("tk", "scaling")) * 72 / 96)
    except Exception:
        return 1.0


# ---------------------------------------------------------------- ttk styles: rounded buttons and fields
def button_style(w, kind="secondary", bg=None, small=False):
    """The name of a rounded button style for this background colour (made the first time it's needed).
    kind: primary (teal), secondary (raised), ghost (no fill), tag (small, flat)."""
    st = ttk.Style(w)
    C = th.C
    bg = bg or C["bg.surface"]
    s = scaling(w)
    name = f"{kind}{'S' if small else ''}{th.KEY}{bg[1:]}"
    style = f"{name}.Bf.TButton"
    if style in _STYLES:
        return style
    R = int((6 if small else 9) * s)
    n = int((30 if small else 40) * s)
    if kind == "primary":
        f = (C["accent.button"], C["accent.button_hover"], C["accent.button_pressed"], C["accent.button_disabled"])
        edge, fg = None, C["text.on_button"]
    elif kind == "ghost":
        f = (bg, C["bg.hover"], C["bg.pressed"], bg)
        edge, fg = C["border.card"], C["text.primary"]
    else:
        f = (C["bg.surface_alt"], C["bg.hover"], C["bg.pressed"], C["bg.input_disabled"])
        edge, fg = C["border.card"], C["text.primary"]
    imgs = [rounded(n, n, R, x, edge, bg) for x in f]
    focus = rounded(n, n, R, f[0], C["border.focus"], bg, bw=2)
    el = f"{name}.bg"
    if el not in st.element_names():
        st.element_create(el, "image", imgs[0], ("disabled", imgs[3]), ("pressed", imgs[2]), ("active", imgs[1]),
                          ("focus", focus), border=R + 2, sticky="nsew", padding=int(2 * s))
    st.layout(style, [(el, {"sticky": "nswe", "children": [
        ("Button.padding", {"sticky": "nswe", "children": [("Button.label", {"sticky": "nswe"})]})]})])
    padx, pady = (int(10 * s), int(5 * s)) if small else (int(15 * s), int(8 * s))
    st.configure(style, foreground=fg, background=bg, font=ui(11 if small else 12.5, True), anchor="center",
                 padding=(padx, pady), focuscolor=bg, width=0)
    st.map(style, foreground=[("disabled", C["text.disabled"] if kind != "primary" else C["text.on_button"])],
           background=[("active", bg)])
    _STYLES.add(style)
    return style


_STYLES = set()


def alias_button(st, w, target, kind, bg, small=False):
    """Give an existing button style name (e.g. "Tool.TButton", "src.TButton") the rounded look of button_style."""
    src = button_style(w, kind, bg, small)
    st.layout(target, st.layout(src))
    opts = {k: st.lookup(src, k) for k in ("foreground", "background", "font", "anchor", "padding", "focuscolor",
                                           "width")}
    st.configure(target, bordercolor=bg, lightcolor=bg, darkcolor=bg, relief="flat", **opts)
    C = th.C
    st.map(target, foreground=[("disabled", C["text.disabled"] if kind != "primary" else C["text.on_button"])],
           background=[("active", bg), ("pressed", bg)], lightcolor=[], darkcolor=[])


def reset_styles():
    """Forget the styles made for the previous theme (bf_theme.apply calls this)."""
    _STYLES.clear()


def field_styles(w, key, bg=None):
    """Rounded input boxes (entries, dropdowns, number boxes) for the cards of a step: the styles key.TEntry,
    key.TCombobox and key.TSpinbox get a rounded field drawn for the card colour."""
    st = ttk.Style(w)
    C = th.C
    bg = bg or C["bg.surface"]
    s = scaling(w)
    R, n = int(7 * s), int(36 * s)
    el = "Bf%s%s.field" % (th.KEY, bg[1:])
    if el not in st.element_names():
        imgs = (rounded(n, n, R, C["bg.input"], C["border.strong"], bg),
                rounded(n, n, R, C["bg.input"], C["border.focus"], bg, bw=2),
                rounded(n, n, R, C["bg.input_disabled"], C["border.subtle"], bg),
                rounded(n, n, R, C["bg.input"], C["accent.primary"], bg))
        st.element_create(el, "image", imgs[0], ("disabled", imgs[2]), ("focus", imgs[1]), ("active", imgs[3]),
                          border=R + 1, sticky="nsew", padding=(int(9 * s), int(6 * s)))
    pad = (int(2 * s), int(1 * s))
    st.layout(f"{key}.TEntry", [(el, {"sticky": "nswe", "children": [
        ("Entry.padding", {"sticky": "nswe", "children": [("Entry.textarea", {"sticky": "nswe"})]})]})])
    st.layout(f"{key}.TCombobox", [(el, {"sticky": "nswe", "children": [
        ("Combobox.downarrow", {"side": "right", "sticky": "ns"}),
        ("Combobox.padding", {"sticky": "nswe", "children": [("Combobox.textarea", {"sticky": "nswe"})]})]})])
    st.layout(f"{key}.TSpinbox", [(el, {"sticky": "nswe", "children": [
        ("null", {"side": "right", "sticky": "", "children": [
            ("Spinbox.uparrow", {"side": "top", "sticky": "e"}),
            ("Spinbox.downarrow", {"side": "bottom", "sticky": "e"})]}),
        ("Spinbox.padding", {"sticky": "nswe", "children": [("Spinbox.textarea", {"sticky": "nswe"})]})]})])
    for wname in ("TEntry", "TCombobox", "TSpinbox"):
        st.configure(f"{key}.{wname}", padding=pad, background=C["bg.input"], bordercolor=C["bg.input"],
                     lightcolor=C["bg.input"], darkcolor=C["bg.input"], arrowcolor=C["text.muted"],
                     arrowsize=int(12 * s), fieldbackground=C["bg.input"], foreground=C["text.primary"],
                     insertcolor=C["text.primary"], font=ui(12.5))
        st.map(f"{key}.{wname}", background=[("active", C["bg.input"]), ("pressed", C["bg.input"])],
               arrowcolor=[("disabled", C["text.disabled"]), ("active", C["accent.primary"])])


# ---------------------------------------------------------------- rounded panel (card, notice, box)
def bg_of(w):
    """The background colour of a widget (ttk: from its style)."""
    try:
        return str(w.cget("background"))
    except tk.TclError:
        pass
    try:
        style = str(w.cget("style")) or w.winfo_class()
        return ttk.Style(w).lookup(style, "background") or th.C["bg.app"]
    except tk.TclError:
        return th.C["bg.app"]


class Panel(tk.Canvas):
    """A rounded panel drawn on a canvas, with a frame inside (.body) for its contents. The panel is as tall as its
    contents; its width follows the space it's given."""

    def __init__(self, master, style, fill=None, border=None, radius=13, pad=(17, 17), outer=None, bar=None,
                 min_height=0, natural=False, stretch=False):
        C = th.C
        self.stretch = stretch            # (stretch: the contents are made as tall as the panel, e.g. a full-height list)
        self.fill, self.border = fill or C["bg.surface"], border if border is not None else C["border.card"]
        self.outer = outer or bg_of(master)
        s = scaling(master)
        self.r, self.px, self.py = int(radius * s), int(pad[0] * s), int(pad[1] * s)
        self.bar, self.min_h, self.natural = bar, min_height, natural
        super().__init__(master, highlightthickness=0, bd=0, background=self.outer, height=2 * self.py + 10, width=50)
        self.body = ttk.Frame(self, style=style)
        self._win = self.create_window(self.px, self.py, window=self.body, anchor="nw")
        self.body.bind("<Configure>", self._body_changed, add="+")
        self.bind("<Configure>", self._changed, add="+")
        self._size = None

    def _body_changed(self, e=None):
        h = max(self.min_h, self.body.winfo_reqheight() + 2 * self.py)
        w = self.body.winfo_reqwidth() + 2 * self.px
        try:
            if int(self.cget("height")) != h:
                self.configure(height=h)
            if int(self.cget("width")) != w:
                self.configure(width=w)
        except tk.TclError:
            pass

    def _changed(self, e):
        if not self.natural:              # (natural: as wide as its contents, which may grow and shrink)
            self.itemconfigure(self._win, width=max(10, e.width - 2 * self.px))
        if self.stretch:
            self.itemconfigure(self._win, height=max(10, e.height - 2 * self.py))
        if self._size != (e.width, e.height):
            self._size = (e.width, e.height)
            self.draw()

    def draw(self):
        W, H = self._size or (self.winfo_width(), self.winfo_height())
        if W < 4 or H < 4:
            return
        self.delete("bg")
        r = min(self.r, W // 2, H // 2)
        if r < 2:
            self.create_rectangle(0, 0, W, H, fill=self.fill, outline=self.border, tags="bg")
        else:
            cor = _corners(r, self.fill, self.border or self.fill, self.outer, self.bar)
            self.create_rectangle(r, 0, W - r, H, fill=self.fill, width=0, tags="bg")
            self.create_rectangle(0, r, W, H - r, fill=self.fill, width=0, tags="bg")
            if self.border:
                self.create_line(r, 0, W - r, 0, fill=self.border, tags="bg")
                self.create_line(r, H - 1, W - r, H - 1, fill=self.border, tags="bg")
                self.create_line(0, r, 0, H - r, fill=self.border, tags="bg")
                self.create_line(W - 1, r, W - 1, H - r, fill=self.border, tags="bg")
            if self.bar:
                self.create_rectangle(0, r, 3, H - r, fill=self.bar, width=0, tags="bg")
            self.create_image(0, 0, image=cor["nw"], anchor="nw", tags="bg")
            self.create_image(W, 0, image=cor["ne"], anchor="ne", tags="bg")
            self.create_image(0, H, image=cor["sw"], anchor="sw", tags="bg")
            self.create_image(W, H, image=cor["se"], anchor="se", tags="bg")
        self.tag_lower("bg")


def label(master, text, style, **kw):
    return ttk.Label(master, text=text, style=style, **kw)


class Card(Panel):
    """A card: an optional heading (icon, title, a tag or a button on the right, a line of description) and a
    content frame (.content) for the controls. collapsible: the heading's right-hand button shows and hides the
    content ("Configure"), and .set_open(bool) does the same from code."""

    def __init__(self, app, master, title=None, icon_name=None, desc=None, tag=None, teal=False, collapsible=False,
                 opened=True, tight=False, outer=None, open_text=None, closed_text=None, fill=None, border=None,
                 pad=None):
        key = app.k
        C = th.C
        pad = pad or ((16, 13) if tight else (17, 17))
        super().__init__(master, f"{key}.Card.TFrame", fill=fill, border=border, pad=pad, outer=outer)
        self.app, self.key = app, key
        self.collapsible, self.opened = collapsible, opened
        self.body.columnconfigure(0, weight=1)
        self.head = None
        self.tag = None
        self._open_text, self._closed_text = open_text or "Hide ⌃", closed_text or "Configure ⌄"
        if title:
            self.head = ttk.Frame(self.body, style=f"{key}.Card.TFrame")
            self.head.grid(row=0, column=0, sticky="we")
            self.head.columnconfigure(1, weight=1)
            self.title_lab = ttk.Label(self.head, text=title, style=f"{key}.CardTitle.TLabel",
                                       image=icon(icon_name, int(18 * scaling(master)), C["accent.primary"]) if icon_name else "",
                                       compound="left")
            self.title_lab.grid(row=0, column=0, sticky="w")
            self.head.bind("<Configure>", self._wrap_title, add="+")
            if collapsible:
                self.toggle_btn = Tag(self.head, self._open_text if opened else self._closed_text, command=self.toggle,
                                      bg=self.fill)
                self.toggle_btn.grid(row=0, column=2, sticky="e")
                self.title_lab.bind("<Button-1>", lambda e: self.toggle())
            elif tag:
                self.tag = Tag(self.head, tag, teal=teal, bg=self.fill)
                self.tag.grid(row=0, column=2, sticky="e")
            if desc:
                # (2.3.1: starts narrow, then takes the heading's width - unwrapped, a longer line in some languages
                # made the heading wider than its card)
                self.desc = ttk.Label(self.head, text=desc, style=f"{key}.CardHint.TLabel", justify="left",
                                      wraplength=int(160 * scaling(master)))
                self.desc.grid(row=1, column=0, columnspan=3, sticky="we", pady=(4, 0))
                wrap(self.desc)
        self.content = ttk.Frame(self.body, style=f"{key}.Card.TFrame")
        self.content.grid(row=1, column=0, sticky="nsew", pady=((12 if not tight else 9) if title else 0, 0))
        self.content.columnconfigure(1, weight=1)
        if collapsible and not opened:
            self.content.grid_remove()

    def _wrap_title(self, _e=None):
        """(2.3.1) The title wraps when it is longer than the heading has room for beside its tag or button (in
        some languages it ran past the card); again when the tag's words change ("Sample" -> "Exact page")."""
        try:
            right = [w for w in self.head.grid_slaves(row=0) if w is not self.title_lab]
            for w in right:
                if not getattr(w, "_bf_title_watch", False):
                    w._bf_title_watch = True
                    w.bind("<Configure>", self._wrap_title, add="+")
            width = self.head.winfo_width()
            if width <= 1:
                return
            room = max(60, width - sum(w.winfo_reqwidth() + 8 for w in right) - 26)
            if int(float(str(self.title_lab.cget("wraplength")) or 0)) != room:
                self.title_lab.configure(wraplength=room, justify="left")
        except (tk.TclError, ValueError):
            pass

    def set_open(self, opened):
        if not self.collapsible or opened == self.opened:
            return
        self.opened = opened
        if opened:
            self.content.grid()
            refit_wrapped_soon(self.content)
        else:
            self.content.grid_remove()
        self.toggle_btn.set_text(self._open_text if opened else self._closed_text)
        self._body_changed()
        cb = getattr(self, "on_toggle", None)          # (e.g. the "changed" badge, shown only while closed)
        if cb:
            cb()

    def toggle(self):
        self.set_open(not self.opened)


def wrap(label_widget, minimum=60):
    """Let a label wrap to the width it really gets."""
    def fit(e=None):
        # (2.5.0) also when Tk calls it with no event, as App.wrap_to_width since 2.4.0 (changing the language
        # while the Preview window was open: "fit() missing 1 required positional argument: 'e'")
        try:
            w = max(minimum, (e.width if e is not None else label_widget.winfo_width()) - 2)
        except (tk.TclError, AttributeError):
            return
        try:
            cur = int(str(label_widget.cget("wraplength")) or 0)
        except (tk.TclError, ValueError):
            cur = 0
        if abs(cur - w) > 2:
            if w > cur and getattr(label_widget, "_bf_last_wrap", None) == w:
                return
            label_widget._bf_last_wrap = cur
            label_widget.configure(wraplength=w)
    label_widget.bind("<Configure>", fit, add="+")
    return label_widget


# ---------------------------------------------------------------- pills and tags
class Tag(tk.Canvas):
    """A small rounded tag ("6 x 9 in Paperback", "Configure ⌄"). With a command it is a button (click, Enter, Space)."""

    def __init__(self, master, text, teal=False, command=None, bg=None, pill=False, icon_name=None, small=True):
        C = th.C
        self.bgc = bg or bg_of(master)
        super().__init__(master, highlightthickness=0, bd=0, background=self.bgc, height=10, width=10,
                         takefocus=1 if command else 0, cursor="hand2" if command else "")
        self.teal, self.command, self.pill, self.icon_name, self.small = teal, command, pill, icon_name, small
        self.hover = False
        self.text = ""
        self.set_text(text)
        if command:
            self.bind("<Button-1>", lambda e: self._run())
            self.bind("<Return>", lambda e: self._run())
            self.bind("<space>", lambda e: self._run())
            self.bind("<Enter>", lambda e: self._hover(True))
            self.bind("<Leave>", lambda e: self._hover(False))
            self.bind("<FocusIn>", lambda e: self.draw())
            self.bind("<FocusOut>", lambda e: self.draw())

    def _run(self):
        if self.command:
            self.command()

    def _hover(self, on):
        self.hover = on
        self.draw()

    def set_text(self, text, icon_name=None):
        """New words (and, given one, a new icon: a tick only when the words report something done)."""
        self.text = T(text) if text else ""
        if icon_name is not None:
            self.icon_name = icon_name
        self.draw()

    def draw(self):
        C = th.C
        s = scaling(self)
        f = ui(11 if not self.small else 10.5, True)
        fnt = measured_font(self, font=f)
        tw = fnt.measure(self.text)
        ic = int(14 * s) if self.icon_name else 0
        padx, h = int((11 if self.pill else 8) * s), int((30 if self.pill else 24) * s)
        w = tw + 2 * padx + (ic + int(6 * s) if ic else 0)
        if self.teal or self.pill:
            fill, edge, fg = C["bg.selected"], C["accent.primary"] if self.teal else C["border.card"], C["text.accent"]
        else:
            fill, edge, fg = C["bg.surface_alt"], C["border.card"], C["text.muted"]
        if self.hover and self.command:
            fill = C["bg.hover"]
        focus = self.command and has_focus(self)
        if focus:
            edge = C["border.focus"]
        r = h // 2 if self.pill else int(6 * s)
        self.configure(width=w, height=h)
        self.delete("all")
        self.create_image(0, 0, image=rounded(w, h, r, fill, edge, self.bgc, bw=2 if focus else 1), anchor="nw")
        x = padx
        if ic:
            self.create_image(x, h // 2, image=icon(self.icon_name, ic, fg), anchor="w")
            x += ic + int(6 * s)
        self.create_text(x, h // 2, text=self.text, anchor="w", fill=fg, font=f)


class Switch(tk.Canvas):
    """An on/off switch bound to a setting's BooleanVar (UI Phase 5): the same setting a check box would change, drawn
    as a switch. Click, Space or Enter turns it over; it shows the keyboard focus; it follows the variable however it
    is changed. setting: the setting's name (for tests and the census)."""

    def __init__(self, master, variable, command=None, bg=None, setting=None):
        self.bgc = bg or bg_of(master)
        super().__init__(master, highlightthickness=0, bd=0, background=self.bgc, width=10, height=10,
                         takefocus=1, cursor="hand2")
        self.var, self.command, self.bf_setting = variable, command, setting
        self.hover = False
        self._tid = variable.trace_add("write", lambda *a: self._redraw())
        self.bind("<Destroy>", self._gone, add="+")
        self.bind("<Button-1>", lambda e: self.invoke())
        self.bind("<space>", lambda e: self.invoke())
        self.bind("<Return>", lambda e: self.invoke())
        self.bind("<Enter>", lambda e: self._hover(True))
        self.bind("<Leave>", lambda e: self._hover(False))
        self.bind("<FocusIn>", lambda e: self.draw())
        self.bind("<FocusOut>", lambda e: self.draw())
        self.draw()

    def _gone(self, e):
        if e.widget is self:
            try:
                self.var.trace_remove("write", self._tid)
            except (tk.TclError, ValueError):
                pass

    def _redraw(self):
        try:
            self.draw()
        except tk.TclError:
            pass

    def _hover(self, on):
        self.hover = on
        self.draw()

    def on(self):
        try:
            return bool(self.var.get())
        except (tk.TclError, ValueError):
            return False

    def invoke(self):
        self.var.set(not self.on())
        if self.command:
            self.command()

    def draw(self):
        C = th.C
        s = scaling(self)
        w, h = int(38 * s), int(22 * s)
        on = self.on()
        focus = has_focus(self)
        fill = C["accent.primary"] if on else (C["bg.hover"] if self.hover else C["bg.surface_alt"])
        edge = C["border.focus"] if focus else (C["accent.primary"] if on else C["border.strong"])
        self.configure(width=w, height=h)
        self.delete("all")
        self.create_image(0, 0, image=rounded(w, h, h // 2, fill, edge, self.bgc, bw=2 if focus else 1), anchor="nw")
        d = h - int(8 * s)
        x = w - d - int(4 * s) if on else int(4 * s)
        knob = C["bg.page"] if on else C["text.muted"]
        self.create_oval(x, (h - d) / 2, x + d, (h + d) / 2, fill=knob, outline="")


def Pill(master, text, icon_name="check", bg=None):
    """The rounded status pill at the right of a step's heading ("Ready to generate")."""
    return Tag(master, text, teal=False, bg=bg, pill=True, icon_name=icon_name)


# ---------------------------------------------------------------- steps bar
class Stepper(tk.Canvas):
    """The seven steps as equal rounded buttons in one row: number, name; the current one is teal. A tick only for
    the steps in done (set by the window from what it really knows - never just "passed"). The same API as the old
    tab shelf: select(i), current, draw(), on_select(i); Left/Right keys."""

    def __init__(self, master, steps, on_select):
        C = th.C
        s = scaling(master)
        super().__init__(master, height=int(tokens.BAR_H["steps"] * s), highlightthickness=0, bd=0,
                         background=C["bg.head"], takefocus=1)
        self.steps, self.on_select = list(steps), on_select
        self.current, self.hover, self.home = 0, None, False
        self.done = set()
        self.boxes = []
        self.cut = set()                   # steps whose name had to be shortened (the tip shows it whole)
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Button-1>", self._click)
        self.bind("<Motion>", self._motion)
        self.bind("<Leave>", lambda e: self._set_hover(None))
        self.bind("<Left>", lambda e: self.select(max(0, self.current - 1)))
        self.bind("<Right>", lambda e: self.select(min(len(self.steps) - 1, self.current + 1)))
        self.bind("<FocusIn>", lambda e: self.draw())
        self.bind("<FocusOut>", lambda e: self.draw())
        self.tip = Tip(self, self._tip_text, at=self._tip_x)       # (after the bindings above: it adds to them)

    def select(self, i):
        self.tip.hide()
        self.home = False
        self.current = i
        self.draw()
        self.on_select(i)

    def set_done(self, done):
        done = set(done)
        if done != self.done:
            self.done = done
            self.draw()

    def _tip_step(self):
        return self.hover if self.hover is not None else (self.current if has_focus(self) else None)

    def _tip_text(self):
        i = self._tip_step()
        return T(self.steps[i]) if i is not None and i in self.cut else ""

    def _tip_x(self):
        i = self._tip_step()
        return (self.boxes[i][0] + self.boxes[i][2]) // 2 if i is not None and i < len(self.boxes) else None

    def _hit(self, x, y):
        for i, (x0, y0, x1, y1) in enumerate(self.boxes):
            if x0 <= x <= x1 and y0 <= y <= y1:
                return i
        return None

    def _click(self, e):
        i = self._hit(e.x, e.y)
        if i is not None:
            self.focus_set()
            self.select(i)

    def _set_hover(self, i):
        if i != self.hover:
            self.hover = i
            self.draw()

    def _motion(self, e):
        i = self._hit(e.x, e.y)
        self.configure(cursor="hand2" if i is not None else "")
        self._set_hover(i)

    def draw(self):
        C = th.C
        s = scaling(self)
        W, H = self.winfo_width(), self.winfo_height()
        if W < 50 or H < int(30 * s):      # (not laid out yet)
            return
        self.delete("all")
        self.create_line(0, H - 1, W, H - 1, fill=C["border.subtle"])
        n = len(self.steps)
        padx, pady, gap = int(24 * s), int(10 * s), int(8 * s)
        bw = (W - 2 * padx - gap * (n - 1)) / n
        bh = H - 2 * pady - 1
        self.boxes = []
        self.cut = set()
        focus = has_focus(self)
        for i, name in enumerate(self.steps):
            x0 = padx + i * (bw + gap)
            box = (int(x0), pady, int(x0 + bw), pady + bh)
            self.boxes.append(box)
            active = i == self.current and not self.home
            done = i in self.done and not active
            fill = C["bg.selected"] if active else (C["bg.hover"] if self.hover == i else C["bg.surface"])
            edge = C["accent.primary"] if active else (C["border.card"] if done else C["border.subtle"])
            if active and focus:
                edge = C["border.focus"]
            w_, h_ = box[2] - box[0], box[3] - box[1]
            self.create_image(box[0], box[1], anchor="nw",
                              image=rounded(w_, h_, int(9 * s), fill, edge, C["bg.head"], bw=2 if active and focus else 1))
            label_ = T(name)
            f = ui(12, True)
            fnt = measured_font(self, font=f)
            d = int(25 * s)
            room = w_ - d - int(9 * s) - int(14 * s)
            while label_ and fnt.measure(label_) > room and len(label_) > 3:
                label_ = label_[:-2].rstrip() + "…" if not label_.endswith("…") else label_[:-2] + "…"
            if label_ != T(name):
                self.cut.add(i)
            tw = fnt.measure(label_)
            cx = box[0] + (w_ - (d + int(9 * s) + tw)) / 2
            cy = box[1] + h_ / 2
            if active:
                self.create_image(cx, cy, anchor="w", image=rounded(d, d, d // 2, C["accent.primary"], None, fill))
                self.create_text(cx + d / 2, cy, text=str(i + 1), fill=C["text.on_accent"], font=ui(12, True))
            elif done:
                self.create_image(cx, cy, anchor="w", image=rounded(d, d, d // 2, C["accent.deep"], C["accent.primary"], fill))
                self.create_image(cx + d / 2, cy, image=icon("check", int(14 * s), C["accent.primary"]))
            else:
                self.create_image(cx, cy, anchor="w", image=rounded(d, d, d // 2, fill, C["text.faint"], fill))
                self.create_text(cx + d / 2, cy, text=str(i + 1), fill=C["text.muted"], font=ui(12, True))
            self.create_text(cx + d + int(9 * s), cy, text=label_, anchor="w", font=f,
                             fill=C["text.primary"] if active or done else C["text.muted"])


# ---------------------------------------------------------------- tips
class Tip:
    """A small label under a control while the pointer rests on it or it has the keyboard focus - only when the
    control can't show its own words (a top bar button showing just its icon in a narrow window, a step name the
    steps bar had to shorten). text(): the words to show now, or "" for none."""

    def __init__(self, widget, text, delay=450, at=None, beside=None):
        self.w, self.text, self.delay, self.at = widget, text, delay, at      # at(): the x to centre on (widget's)
        self.beside = beside        # beside(): (x, y) in the widget for the tip's left middle (else under it)
        self.top = self.job = None
        for seq in ("<Enter>", "<FocusIn>", "<Motion>"):
            widget.bind(seq, self._soon, add="+")
        for seq in ("<Leave>", "<FocusOut>", "<ButtonPress>", "<KeyPress>", "<Destroy>"):
            widget.bind(seq, self.hide, add="+")

    def _soon(self, e=None):
        words = self._words()
        if self.top is not None and self.top.winfo_exists() and words == self.shown:
            return
        self.hide()
        if words:
            self.job = self.w.after(self.delay, self.show)

    def _words(self):
        try:
            return str(self.text() or "")
        except (tk.TclError, AttributeError, IndexError, TypeError):
            return ""

    def show(self):
        self.job = None
        words = self._words()
        try:
            if not words or not self.w.winfo_viewable():
                return
            C, s = th.C, scaling(self.w)
            self.top = tk.Toplevel(self.w)
            self.top.wm_overrideredirect(True)
            try:
                self.top.wm_attributes("-topmost", True)
            except tk.TclError:
                pass
            self.top.configure(background=C["border.strong"])        # (the same look as the ⓘ help tips)
            tk.Label(self.top, text=words, background=C["bg.tooltip"], font=ui(12), padx=int(8 * s), pady=int(4 * s),
                     foreground="#FFFFFF" if th.MODE == "light" else C["text.primary"]).pack(padx=1, pady=1)
            self.shown = words
            self.top.update_idletasks()
            at = self.at() if self.at else None
            x = self.w.winfo_rootx() + (at if at is not None else self.w.winfo_width() // 2)
            x = max(0, min(x - self.top.winfo_reqwidth() // 2,
                           self.w.winfo_screenwidth() - self.top.winfo_reqwidth()))
            y = self.w.winfo_rooty() + self.w.winfo_height() + int(4 * s)
            spot = self.beside() if self.beside else None
            if spot is not None:                        # (to the right of a part of the widget: the sidebar's rail)
                x = self.w.winfo_rootx() + spot[0]
                y = self.w.winfo_rooty() + spot[1] - self.top.winfo_reqheight() // 2
            self.top.wm_geometry(f"+{x}+{y}")
        except tk.TclError:
            self.top = None

    def hide(self, e=None):
        if self.job:
            try:
                self.w.after_cancel(self.job)
            except (tk.TclError, ValueError):
                pass
            self.job = None
        if self.top is not None:
            try:
                self.top.destroy()
            except tk.TclError:
                pass
            self.top = None
        self.shown = None


# ---------------------------------------------------------------- sidebar
class NavList(tk.Canvas):
    """The sidebar's list (UI Phase 11, as in the reference pictures): Home, the open step and that step's sections.
    A page row (Home or the step) has a teal fill and bar while it is open; a section row is a link that scrolls the
    step to that section, and the section in view is marked teal. Up / Down move the keyboard's place in the list,
    Enter or Space opens it, a click opens it at once. When the list is taller than the room it has, it scrolls (the
    mouse wheel, or the keyboard's place).
    items: [(key, label, icon)]; levels: 0 for a page row, 1 for a section row (all 0 if not given)."""

    def __init__(self, master, items, on_pick, levels=None):
        C = th.C
        s = scaling(master)
        self.on_pick = on_pick
        self.notes = {}                                 # {row: a short word under the name, e.g. "optional"}
        self.row_h = int(44 * s)
        self.top, self.max_h = 0, None                  # (scrolled by; the most height the sidebar gives it)
        super().__init__(master, highlightthickness=0, bd=0, background=C["bg.head"], takefocus=1,
                         height=self.row_h * len(items) + 4, width=int(194 * s))
        self.active, self.hover, self.sub, self.cursor = 0, None, None, 0
        self._job, self._fonts, self._fits = None, {}, {}
        self.set_items(items, levels)
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Button-1>", self._click)
        self.bind("<Motion>", self._motion)
        self.bind("<Leave>", lambda e: self._set_hover(None))
        self.bind("<Up>", lambda e: self._key(-1))
        self.bind("<Down>", lambda e: self._key(1))
        self.bind("<Home>", lambda e: self._key(-len(self.items)))
        self.bind("<End>", lambda e: self._key(len(self.items)))
        self.bind("<Return>", lambda e: self.on_pick(self.cursor))
        self.bind("<space>", lambda e: self.on_pick(self.cursor))
        self.bind("<FocusIn>", lambda e: self.draw())
        self.bind("<FocusOut>", lambda e: self.draw())
        self.tip = Tip(self, self._tip_words, delay=300, beside=self._tip_spot)   # (the rail: names on hover)

    def rail(self):
        """A narrow sidebar (collapsed): only the rows' icons, their names in a tip."""
        return 1 < self.winfo_width() < int(100 * scaling(self))

    def _tip_row(self):
        if self.hover is not None:
            return self.hover
        return self.cursor if has_focus(self) else None

    def _tip_words(self):
        i = self._tip_row()
        if i is None or i >= len(self.items) or not (self.rail() or i in getattr(self, "_cut", ())):
            return ""                                   # (a name shown whole needs no tip)
        return T(self.items[i][1])

    def _tip_spot(self):
        i = self._tip_row() or 0
        return self.winfo_width() + int(8 * scaling(self)), i * self.row_h + self.row_h // 2 - self.top

    def set_items(self, items, levels=None, active=None, sub=None):
        """New rows (the open page changed): the list's height follows (up to the room it has)."""
        self.items = list(items)
        self.levels = list(levels) if levels else [0] * len(self.items)
        if active is not None:
            self.active = active
        self.sub = sub
        self.cursor = max(0, min(len(self.items) - 1, self.active if active is not None else self.cursor))
        self.top = 0
        self._resize()
        self.draw()

    def total_h(self):
        return self.row_h * len(self.items) + 4

    def set_room(self, h):
        """The most height the sidebar gives the list (None: as tall as its rows); beyond it, the list scrolls."""
        if h != self.max_h:
            self.max_h = h
            self._resize()
            self.draw()

    def _resize(self):
        want = self.total_h() if not self.max_h else max(self.row_h + 4, min(self.total_h(), self.max_h))
        if int(self.cget("height")) != want:
            self.configure(height=want)
        self.top = max(0, min(self.top, self.total_h() - want))

    def _view_h(self):
        h = self.winfo_height()
        return h if h > 1 else int(self.cget("height"))

    def bf_wheel(self, delta):
        """The mouse wheel over the list: it scrolls when it is taller than its room (else the page scrolls)."""
        spare = self.total_h() - self._view_h()
        if spare <= 0:
            return False
        step = self.row_h if delta < 0 else -self.row_h
        self.top = max(0, min(spare, self.top + step))
        self.draw()
        return True

    def _see(self, i):
        y0, y1 = i * self.row_h, (i + 1) * self.row_h + 4
        if y0 < self.top:
            self.top = y0
        elif y1 > self.top + self._view_h():
            self.top = y1 - self._view_h()
        self.top = max(0, min(self.top, max(0, self.total_h() - self._view_h())))

    def _key(self, d):
        if not self.items:
            return "break"
        self.cursor = max(0, min(len(self.items) - 1, self.cursor + d))
        self._see(self.cursor)
        self.draw()
        return "break"

    def _row(self, y):
        i = int((y + self.top) // self.row_h)
        return i if 0 <= i < len(self.items) else None

    def _click(self, e):
        i = self._row(e.y)
        if i is not None:
            self.cursor = i
            self.on_pick(i)

    def _set_hover(self, i):
        if i != self.hover:
            self.hover = i
            self.draw()

    def _motion(self, e):
        i = self._row(e.y)
        self.configure(cursor="hand2" if i is not None else "")
        self._set_hover(i)

    def set_active(self, i):
        self.active = i
        self.cursor = i
        self.draw()

    def set_sub(self, i):
        """Mark the section row i as the one in view (None: none)."""
        if i != self.sub:
            self.sub = i
            self.draw()

    def set_notes(self, notes):
        """A short muted word under some rows' names (Guided mode: "optional" under an optional step)."""
        if notes != self.notes:
            self.notes = dict(notes)
            self.draw()

    def set_compact(self, on):
        """A short window: rows 32 px instead of 44, so the rest of the sidebar (Guided / Advanced) still fits."""
        h = int((32 if on else 44) * scaling(self))
        if h != self.row_h:
            self.row_h = h
            self._resize()
            self.draw()

    def draw(self):
        """Draw the list when Tk is next idle (several changes at once - rows, notes, the section in view, the
        height - are drawn once)."""
        if getattr(self, "_job", None) is None:
            self._job = self.after_idle(self._paint)

    def _font(self, spec):
        f = self._fonts.get(spec)
        if f is None:
            f = self._fonts[spec] = measured_font(self, font=spec)
        return f

    def _fit(self, label, spec, room, two):
        """The name's lines in the room it has: one line, two (a section's long name) or shortened with …;
        (lines, shortened?). Kept: the same name in the same room is measured once."""
        key = (label, spec, room, two)
        got = self._fits.get(key)
        if got is not None:
            return got
        f = self._font(spec)
        lines = [label]
        if two and f.measure(label) > room:
            words, first = label.split(), ""
            while words and f.measure((first + " " + words[0]).strip()) <= room:
                first = (first + " " + words.pop(0)).strip()
            if first and words:
                lines = [first, " ".join(words)]
        out, cut = [], False
        for line in lines:
            if f.measure(line) > room:
                lo, hi = 0, len(line)              # (the longest start of it that fits with …)
                while lo < hi:
                    mid = (lo + hi + 1) // 2
                    if f.measure(line[:mid].rstrip() + "…") <= room:
                        lo = mid
                    else:
                        hi = mid - 1
                line = line[:max(1, lo)].rstrip() + "…"
                cut = True
            out.append(line)
        if len(self._fits) > 400:
            self._fits.clear()
        self._fits[key] = (out, cut)
        return out, cut

    def _paint(self):
        self._job = None
        try:
            if not self.winfo_exists():
                return
        except tk.TclError:
            return
        C = th.C
        s = scaling(self)
        W = self.winfo_width()
        if W < 20:
            return
        self.delete("all")
        focus = has_focus(self)
        rail = self.rail()
        self._cut = set()                               # (rows whose names had to be shortened: a tip shows them)
        for i, (_k, name, ic) in enumerate(self.items):
            y0 = i * self.row_h + 2 - self.top
            h = self.row_h - 4
            if y0 + h < 0 or y0 > self._view_h():
                continue
            sec = self.levels[i] == 1 if i < len(self.levels) else False
            act = i == self.active and not sec
            cur = sec and i == self.sub                  # (the section in view)
            ring = focus and i == self.cursor            # (the keyboard's place: a focus line round the row)
            if act or self.hover == i or ring:
                fill = C["bg.selected"] if act else (C["bg.hover"] if self.hover == i else C["bg.head"])
                self.create_image(0, y0, anchor="nw", image=rounded(W, h, int(9 * s), fill,
                                                                    C["border.focus"] if ring else None, C["bg.head"],
                                                                    bw=2 if ring else 1,
                                                                    bar=C["accent.primary"] if act else None))
            if cur:
                self.create_rectangle(int(4 * s), y0 + int(9 * s), int(7 * s), y0 + h - int(9 * s),
                                      fill=C["accent.primary"], outline="")
            colour = C["accent.primary"] if (act or cur) else C["text.faint"]
            if rail:                                     # (collapsed: the icon in the middle, nothing else)
                self.create_image(W // 2 + (int(3 * s) if sec else 0), y0 + h / 2, anchor="center",
                                  image=icon(ic, int((15 if sec else 17) * s), colour))
                continue
            self.create_image(int(14 * s), y0 + h / 2, anchor="w", image=icon(ic, int((15 if sec else 17) * s),
                                                                               colour))
            if act:                                      # (the open page: a small dot at the right)
                r = int(3 * s)
                self.create_oval(W - int(16 * s) - r, y0 + h / 2 - r, W - int(16 * s) + r, y0 + h / 2 + r,
                                 fill=C["accent.primary"], outline="")
            note = T(self.notes[i]) if self.notes.get(i) else ""
            ny = y0 + h / 2                                  # (the name's line)
            font = ui(12 if sec else 12.7, act or cur)
            if note:
                nf = ui(9.5)
                nw = self._font(nf).measure(note)
                name_w = self._font(font).measure(T(name))
                if h >= int(36 * s):                                               # under the name, smaller
                    ny = y0 + h / 2 - int(6 * s)
                    self.create_text(int(42 * s), y0 + h / 2 + int(9 * s), anchor="w", text=note,
                                     fill=C["text.faint"], font=nf)
                elif int(42 * s) + name_w + int(10 * s) + nw <= W - int(24 * s):   # short rows: beside it
                    self.create_text(W - int(24 * s), ny, anchor="e", text=note, fill=C["text.faint"], font=nf)
            room = W - int(42 * s) - int(26 * s)
            # (2.4.0) the open step's own row may take two lines too ("Chapters & Conte…" was cut)
            out, cut = self._fit(T(name), font, room, not note and h >= int(36 * s))
            if cut:
                self._cut.add(i)
            step = int(8 * s) if len(out) == 2 else 0
            for n, line in enumerate(out):
                self.create_text(int(42 * s), ny - step + 2 * step * n, anchor="w", text=line,
                                 fill=C["text.accent"] if cur else (C["text.primary"] if act else C["text.muted"]),
                                 font=font)
        spare = self.total_h() - self._view_h()
        if spare > 0:                                     # (it scrolls: a thin bar shows where)
            vh = self._view_h()
            bh = max(int(20 * s), vh * vh / self.total_h())
            by = (vh - bh) * (self.top / spare)
            self.create_rectangle(W - int(3 * s), by, W - 1, by + bh, fill=C["border.strong"], outline="")


class PageList(tk.Canvas):
    """The Book Editor's pages & chapters: section headings (FRONT PAGES, CHAPTERS · 12, BACK PAGES) with the pages
    and chapters under them, the open one highlighted, a short muted note after a name (empty, changed, left out).
    It answers the tk.Listbox calls the editor makes (size, get, curselection, selection_set, selection_clear, see,
    activate) and sends <<ListboxSelect>> when a line is clicked or chosen with the arrow keys,
    Home, End, Page Up and Page Down. Headings can't be chosen. Rows: set_rows([{"text", "note", "head", "count",
    "dim"}])."""

    def __init__(self, master, bg, vsb=None, empty=""):
        s = scaling(master)
        self.empty = empty               # (said in the list while it has no lines)
        super().__init__(master, highlightthickness=0, bd=0, background=bg, takefocus=1, width=int(220 * s),
                         height=int(200 * s), yscrollincrement=int(8 * s))
        self.bg = bg
        self.rows, self.sel, self.hover, self.active = [], None, None, None
        self.row_h, self.head_h = int(31 * s), int(34 * s)
        self.vsb = vsb
        self.ys = []                     # each row's top
        self._job, self._drawn_top, self._fits = None, None, {}
        self.f_item = measured_font(self, font=ui(12.5))
        self.f_sel = measured_font(self, font=ui(12.5, True))
        self.f_head = measured_font(self, font=ui(10.5, True))
        self.f_note = measured_font(self, font=ui(11.5))
        self.configure(yscrollcommand=self._scrolled)
        self.bind("<Configure>", lambda e: self._draw_soon())
        self.bind("<Button-1>", self._click)
        self.bind("<Motion>", self._motion)
        self.bind("<Leave>", lambda e: self._set_hover(None))
        for k, d in (("<Up>", -1), ("<Down>", 1), ("<Prior>", -10), ("<Next>", 10)):
            self.bind(k, lambda e, d=d: self._key(d))
        self.bind("<Home>", lambda e: self._key(-10 ** 6))
        self.bind("<End>", lambda e: self._key(10 ** 6))
        self.bind("<FocusIn>", lambda e: self._draw_soon())
        self.bind("<FocusOut>", lambda e: self._draw_soon())

    # ---- the tk.Listbox calls the editor makes
    def size(self):
        return len(self.rows)

    def get(self, n):
        return self.rows[n]["text"] if 0 <= n < len(self.rows) else ""

    def curselection(self):
        return (self.sel,) if self.sel is not None else ()

    def selection_set(self, n):
        self.sel = n if 0 <= n < len(self.rows) else None
        if self.active == self.sel:
            self.active = None
        self._draw_soon()

    def selection_clear(self, *_a):
        self.sel = None
        self._draw_soon()

    def activate(self, n):
        self.active = n
        self._draw_soon()

    def set_rows(self, rows):
        self.rows = list(rows)
        self.sel = self.sel if self.sel is not None and self.sel < len(self.rows) else None
        self.hover = self.active = None
        self._layout()
        self._draw_soon()

    def see(self, n):
        if len(self.ys) != len(self.rows):
            self._layout()
        if not (0 <= n < len(self.ys)):
            return
        top, bottom = self.ys[n], self.ys[n] + self.row_h
        H = self.winfo_height()
        total = max(1, self._total())
        y0 = self.canvasy(0)
        if top < y0:
            self.yview_moveto(max(0, top - 4) / total)
        elif bottom > y0 + H:
            self.yview_moveto(max(0, bottom - H + 4) / total)

    def show_top(self, n):
        """Scroll so line n is at the top of the list (as far as the list goes): the sidebar's sections."""
        if len(self.ys) != len(self.rows):
            self._layout()
        if 0 <= n < len(self.ys):
            self.yview_moveto(max(0, self.ys[n] - int(4 * scaling(self))) / max(1, self._total()))

    # ---- drawing
    def _total(self):
        return (self.ys[-1] + self.row_h + int(6 * scaling(self))) if self.ys else 0

    def _scrolled(self, a, b):
        try:                             # (only the lines in view are drawn: scrolled, draw the ones now in view)
            if self._drawn_top is not None and abs(self.canvasy(0) - self._drawn_top) >= self.row_h:
                self._draw_soon()
        except tk.TclError:
            pass
        if self.vsb is None:
            return
        self.vsb.set(a, b)
        try:
            if float(a) <= 0.0 and float(b) >= 1.0:
                self.vsb.grid_remove()
            else:
                self.vsb.grid()
        except (tk.TclError, ValueError):
            pass

    def _layout(self):
        s = scaling(self)
        y, self.ys = int(4 * s), []
        for n, r in enumerate(self.rows):
            if r.get("head") and n:
                y += int(10 * s)
            self.ys.append(y)
            y += self.head_h if r.get("head") else self.row_h

    @staticmethod
    def _spaced(t):
        """FRONT PAGES with a little room between the letters (a heading in capitals; other scripts as they are)."""
        return " ".join(t) if t.isascii() and t.upper() == t else t

    def _fit(self, text, font, room):
        key = (text, str(font), room)
        if key in self._fits:
            return self._fits[key]
        t = text
        if font.measure(t) > room:
            while len(t) > 1 and font.measure(t.rstrip() + "…") > room:
                t = t[:-1]
            t = t.rstrip() + "…"
        if len(self._fits) > 4000:
            self._fits.clear()
        self._fits[key] = t
        return t

    def _draw_soon(self):
        """One drawing for all the changes made together (choosing a page changes the list several times)."""
        if self._job is None:
            self._job = self.after_idle(self._draw_now)

    def _draw_now(self):
        self._job = None
        try:
            self.draw()
        except tk.TclError:
            pass

    def draw(self):
        C = th.C
        s = scaling(self)
        W = self.winfo_width()
        if W < 20:
            return
        self._layout()
        self.delete("all")
        focus = has_focus(self)
        top = self.canvasy(0)
        self._drawn_top = top
        lo, hi = top - 4 * self.row_h, top + self.winfo_height() + 4 * self.row_h   # (only the lines in view)
        for n, r in enumerate(self.rows):
            y0 = self.ys[n]
            if y0 + self.head_h < lo or y0 > hi:
                continue
            if r.get("head"):
                h = self.head_h
                text = self._spaced(str(r["text"]))
                if r.get("count"):
                    text += " · " + str(r["count"])
                self.create_text(int(12 * s), y0 + h * 0.62, anchor="w", text=text, fill=C["accent.primary"],
                                 font=self.f_head)
                continue
            h = self.row_h
            on = n == self.sel
            if on or n == self.hover:
                edge = C["border.focus"] if on and focus else None
                self.create_image(0, y0 + 1, anchor="nw", image=rounded(W, h - 2, int(7 * s),
                                                                         C["bg.selected"] if on else C["bg.hover"],
                                                                         edge, self.bg, bw=2 if edge else 1))
            elif n == self.active:            # (the line found by the search box, or reached with the keys)
                self.create_image(0, y0 + 1, anchor="nw", image=rounded(W, h - 2, int(7 * s), self.bg,
                                                                         C["border.focus"], self.bg))
            font = self.f_sel if on else self.f_item
            note = str(r.get("note") or "")
            x, room = int(12 * s), W - int(24 * s)
            nw = self.f_note.measure(" · " + note) if note else 0
            name = self._fit(str(r["text"]), font, max(40, room - min(nw, room // 2)))
            fg = C["accent.primary"] if on else (C["text.muted"] if r.get("dim") else C["text.primary"])
            self.create_text(x, y0 + h / 2, anchor="w", text=name, fill=fg, font=font)
            if note:
                x2 = x + font.measure(name)
                self.create_text(x2, y0 + h / 2, anchor="w", fill=C["accent.primary"] if on else C["text.faint"],
                                 font=self.f_note, text=self._fit(" · " + note, self.f_note, room - (x2 - x)))
        if not self.rows and self.empty:
            self.create_text(int(12 * s), int(14 * s), anchor="nw", text=self.empty, fill=C["text.faint"],
                             font=self.f_note, width=max(60, W - int(24 * s)))
        total = self._total()
        self.configure(scrollregion=(0, 0, W, max(total, self.winfo_height())))

    # ---- mouse and keys
    def _row(self, y):
        y = self.canvasy(y)
        for n in range(len(self.ys) - 1, -1, -1):
            if y >= self.ys[n]:
                h = self.head_h if self.rows[n].get("head") else self.row_h
                return n if y < self.ys[n] + h and not self.rows[n].get("head") else None
        return None

    def _choose(self, n):
        if n is None or self.rows[n].get("head"):
            return
        self.sel, self.active = n, None
        self.see(n)
        self.draw()
        self.event_generate("<<ListboxSelect>>")

    def _click(self, e):
        self.focus_set()
        self._choose(self._row(e.y))

    def _set_hover(self, n):
        if n != self.hover:
            self.hover = n
            self._draw_soon()

    def _motion(self, e):
        n = self._row(e.y)
        self.configure(cursor="hand2" if n is not None else "")
        self._set_hover(n)

    def _key(self, d):
        rows = [n for n, r in enumerate(self.rows) if not r.get("head")]
        if not rows:
            return "break"
        cur = self.sel if self.sel in rows else None
        if cur is None:
            n = rows[0] if d > 0 else rows[-1]
        else:
            i = rows.index(cur)
            n = rows[max(0, min(len(rows) - 1, i + d))]
        if n != self.sel:
            self._choose(n)
        return "break"

    def bf_wheel(self, delta):
        """The mouse wheel over the list scrolls the list (not the page around it)."""
        if self._total() > self.winfo_height():
            self.yview_scroll(int(-delta / 120) * 3 or (-3 if delta > 0 else 3), "units")


class Segmented(tk.Canvas):
    """Two choices side by side in one rounded box (Guided | Advanced). variable: a StringVar holding the value."""

    def __init__(self, master, choices, variable, command=None):
        C = th.C
        s = scaling(master)
        super().__init__(master, highlightthickness=0, bd=0, background=bg_of(master), height=int(40 * s),
                         takefocus=1, width=int(190 * s))
        self.choices, self.var, self.command = choices, variable, command     # [(value, label, icon)]
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Button-1>", self._click)
        self.bind("<Left>", lambda e: self._pick(0))
        self.bind("<Right>", lambda e: self._pick(1))
        self.bind("<FocusIn>", lambda e: self.draw())
        self.bind("<FocusOut>", lambda e: self.draw())
        self._tid = variable.trace_add("write", lambda *a: self.draw())
        self.bind("<Destroy>", lambda e: self._untrace(), add="+")

    def _untrace(self):
        try:
            self.var.trace_remove("write", self._tid)
        except (tk.TclError, ValueError):
            pass

    def _pick(self, i):
        self.var.set(self.choices[i][0])
        if self.command:
            self.command()

    def _click(self, e):
        W = self.winfo_width()
        self.focus_set()
        self._pick(0 if e.x < W / 2 else 1)

    def draw(self):
        C = th.C
        s = scaling(self)
        W, H = self.winfo_width(), self.winfo_height()
        if W < 20 or H < int(12 * s):      # (not laid out yet, e.g. while the window is rebuilt at a new scaling)
            return
        self.delete("all")
        bg = bg_of(self.master)
        focus = has_focus(self)
        self.create_image(0, 0, anchor="nw", image=rounded(W, H, int(8 * s), bg, C["border.focus"] if focus else
                                                           C["border.card"], bg))
        half = (W - int(8 * s)) / 2
        for i, (val, name, ic) in enumerate(self.choices):
            x0 = int(4 * s + i * half)
            on = self.var.get() == val
            if on:
                self.create_image(x0, int(4 * s), anchor="nw", image=rounded(int(half) - int(2 * s), H - int(8 * s),
                                                                         int(6 * s), C["bg.selected"],
                                                                         C["accent.primary"], bg))
            color = C["text.accent"] if on else C["text.muted"]
            f = ui(11.3, True)
            txt = T(name)
            measure = measured_font(self, font=f).measure
            ic_w, gap, room = int(13 * s), int(5 * s), half - int(12 * s)
            if measure(txt) + ic_w + gap > room:          # (a long word in another language: the icon goes,
                ic_w = gap = 0                              #  then the word is shortened with …)
                txt = fit_text(self, txt, f, room)
            tw = measure(txt)
            x = x0 + (half - (ic_w + gap + tw)) / 2
            if ic_w:
                self.create_image(x, H / 2, anchor="w", image=icon(ic, ic_w, color))
            self.create_text(x + ic_w + gap, H / 2, anchor="w", text=txt, fill=color, font=f)


# ---------------------------------------------------------------- a step's page
def flow(frame, widgets, gap=0, row_gap=0, before=None, align="left", same_height=False):
    """(2.3.1) Widgets side by side in `frame`, going on to another row when the frame is narrower than they are
    (button names are longer in some languages, and a smaller screen gives the window less room), so none is cut
    off. A tuple of widgets stays together on one row (Undo and Redo). before: {widget: extra space before it} (none
    at the start of a row). The widgets are children of frame. (2.5.0) align="right": each row ends at the frame's
    right edge (a window's bottom buttons); same_height: the widgets of a row are as tall as its tallest."""
    before = before or {}
    items = [w if isinstance(w, tuple) else (w,) for w in widgets]

    def lay(_e=None):
        try:
            width = frame.winfo_width()
            if width <= 1:
                width = 10 ** 6                      # (not on the screen yet: one row, laid out again when it is)
            x = y = row_h = 0
            rows, row = [], []                       # (each row: [(widget, x, y)], placed once it is complete)
            for group in items:
                need = sum(w.winfo_reqwidth() for w in group) + gap * (len(group) - 1)
                extra = before.get(group[0], 0) if x else 0
                if x and x + extra + need > width:
                    rows.append((row, x - gap, row_h))
                    row = []
                    x, y, extra, row_h = 0, y + row_h + row_gap, 0, 0
                x += extra
                for w in group:
                    row.append((w, x, y))
                    x += w.winfo_reqwidth() + gap
                    row_h = max(row_h, w.winfo_reqheight())
            rows.append((row, x - gap, row_h))
            for row, used, rh in rows:
                shift = max(0, width - used) if align == "right" and width < 10 ** 6 else 0
                for w, wx, wy in row:
                    if same_height:
                        w.place(x=wx + shift, y=wy, height=rh)
                    else:
                        w.place(x=wx + shift, y=wy)
            if int(float(str(frame.cget("height")) or 0)) != y + row_h:
                frame.configure(height=y + row_h)
        except tk.TclError:
            pass
    frame.bind("<Configure>", lay, add="+")
    lay()
    return lay


def split_flow(frame, left, right, gap=8, row_gap=6, first_gap=14):
    """(2.5.0) A row with `left` widgets from the left edge and `right` ones to the right edge when all fit on one
    row; otherwise the left ones wrap from the left and the right ones go on a row of their own (or more),
    right-aligned - never cut off, in every language and window size (a window's bottom row of buttons, the
    Preview window's top row). Returns the function that lays it out (call it when a widget's size changed)."""
    def lay(_e=None):
        try:
            width = frame.winfo_width()
            if width <= 1:
                width = 10 ** 6
            lw = sum(w.winfo_reqwidth() for w in left) + gap * max(0, len(left) - 1) + \
                (first_gap - gap if len(left) > 1 else 0)
            rw = sum(w.winfo_reqwidth() for w in right) + gap * max(0, len(right) - 1)
            spots, y, row_h = [], 0, 0
            if lw + first_gap + rw <= width:
                x = 0
                for i, w in enumerate(left):
                    spots.append((w, x, 0))
                    x += w.winfo_reqwidth() + (first_gap if i == 0 else gap)
                x = width - rw
                for w in right:
                    spots.append((w, x, 0))
                    x += w.winfo_reqwidth() + gap
                y_end = max(w.winfo_reqheight() for w in left + right)
            else:
                x = 0
                for i, w in enumerate(left):          # (the left ones, wrapping)
                    if x and x + w.winfo_reqwidth() > width:
                        x, y, row_h = 0, y + row_h + row_gap, 0
                    spots.append((w, x, y))
                    x += w.winfo_reqwidth() + (first_gap if i == 0 else gap)
                    row_h = max(row_h, w.winfo_reqheight())
                y += row_h + row_gap
                rows, row, x, row_h = [], [], 0, 0  # (the right ones, right-aligned rows)
                for w in right:
                    if row and x + w.winfo_reqwidth() > width:
                        rows.append((row, x - gap, row_h))
                        row, x, row_h = [], 0, 0
                    row.append((w, x))
                    x += w.winfo_reqwidth() + gap
                    row_h = max(row_h, w.winfo_reqheight())
                rows.append((row, x - gap, row_h))
                for row, used, rh in rows:
                    shift = max(0, width - used) if width < 10 ** 6 else 0
                    for w, wx in row:
                        spots.append((w, wx + shift, y))
                    y += rh + row_gap
                y_end = y - row_gap
            for w, wx, wy in spots:
                w.place(x=wx, y=wy)
            if int(float(str(frame.cget("height")) or 0)) != y_end:
                frame.configure(height=y_end)
        except tk.TclError:
            pass
    frame.bind("<Configure>", lay, add="+")
    lay()
    return lay


def chars_for(names, least=11, most=70):
    """(2.5.0) A dropdown's width, in characters, wide enough for its longest choice with room for its arrow and
    padding (the field's own font: TkTextFont), in every language and on every system."""
    import tkinter.font as tkfont
    try:
        f = tkfont.nametofont("TkTextFont")
        px = max((f.measure(str(n)) for n in names), default=0)
        return max(least, min(most, -(-(px + int(44 * f.metrics("linespace") / 15)) // max(1, f.measure("0")))))
    except tk.TclError:
        return max(least, 30)


HOLD_PAINT = True        # (2.4.0) Windows: hold the painting of the pages' area while a step is switched
_HELD = {}               # (window: how many holds are open - only the last one to end paints)
# RedrawWindow: RDW_INVALIDATE | RDW_ALLCHILDREN | RDW_FRAME | RDW_UPDATENOW (painted at once, nothing erased
# first: on Windows the measured best of four ways, 2026-12-09)
HOLD_REDRAW = 0x0001 | 0x0080 | 0x0400 | 0x0100


@contextlib.contextmanager
def paint_held(widget):
    """(2.4.0, Windows only) Nothing in widget's area is painted while the block runs; it is painted once, whole,
    at the end - so switching steps never shows half of the new page over the old one. Elsewhere: nothing.
    (WM_SETREDRAW on the widget's window, switched back on in every case.)"""
    hwnd = None
    if HOLD_PAINT and sys.platform == "win32" and widget is not None:
        try:
            import ctypes
            hwnd = int(widget.winfo_id())
            _HELD[hwnd] = _HELD.get(hwnd, 0) + 1
            if _HELD[hwnd] == 1:                                               # (held already: nothing more)
                ctypes.windll.user32.SendMessageW(hwnd, 0x000B, 0, 0)          # WM_SETREDRAW, off
        except Exception:
            hwnd = None
    try:
        yield
    finally:
        if hwnd:
            _HELD[hwnd] -= 1
        if hwnd and not _HELD[hwnd]:
            try:
                import ctypes
                user32 = ctypes.windll.user32
                user32.SendMessageW(hwnd, 0x000B, 1, 0)                     # WM_SETREDRAW, on
                user32.RedrawWindow(hwnd, None, None, HOLD_REDRAW)            # the whole area painted again, once
            except Exception:
                pass


def refit_wrapped_soon(root):
    """(2.3.1) A step or a card that was hidden is shown: its tick boxes and buttons that wrap their words
    (App.wrap_button) look at their width again - they weren't measured while hidden, and showing them again
    doesn't always tell them (their size is the same)."""
    def go():
        stack = [root]
        try:
            while stack:
                w = stack.pop()
                f = getattr(w, "_bf_refit", None)
                if f:
                    f()
                stack.extend(w.winfo_children())
        except tk.TclError:
            pass
    try:
        root.after_idle(go)
    except tk.TclError:
        pass


class ScrollColumn(tk.Frame):
    """A column of cards that scrolls on its own when they are taller than the room it has (a step's side column
    with more in it than a low window shows): the cards go in .inner. .bf_wheel(delta) scrolls it and returns
    False when everything already fits (the window's wheel handler then scrolls the step's page instead)."""

    def __init__(self, master, bg=None):
        bg = bg or th.C["bg.app"]
        super().__init__(master, background=bg)
        s = scaling(master)
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(self, highlightthickness=0, bd=0, background=bg, width=10, height=10)
        self.vsb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview, style="Bf.Vertical.TScrollbar")
        self.canvas.configure(yscrollcommand=self._set_scroll)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.vsb.grid(row=0, column=1, sticky="ns", padx=(int(4 * s), 0))
        self.vsb.grid_remove()
        self.inner = tk.Frame(self.canvas, background=bg)
        self.inner.columnconfigure(0, weight=1)
        self._win = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda e: self._fit(), add="+")
        self.canvas.bind("<Configure>", lambda e: self._fit(), add="+")

    def _set_scroll(self, a, b):
        self.vsb.set(a, b)
        try:
            if float(a) <= 0.0 and float(b) >= 1.0:
                self.vsb.grid_remove()
            else:
                self.vsb.grid()
        except (tk.TclError, ValueError):
            pass

    def _fit(self):
        try:
            cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()
            need = self.inner.winfo_reqheight()
            self.canvas.itemconfigure(self._win, width=max(10, cw))
            self.canvas.configure(scrollregion=(0, 0, cw, max(ch, need)))
            if need <= ch + 2:
                self.canvas.yview_moveto(0)
        except tk.TclError:
            pass

    def fits(self):
        return self.inner.winfo_reqheight() <= self.canvas.winfo_height() + 2

    def bf_wheel(self, delta):
        if self.fits():
            return False
        self.canvas.yview_scroll(int(-delta / 120) or (-1 if delta > 0 else 1), "units")
        return True

    def see(self, widget):
        """Scroll so a widget inside the column is in view."""
        try:
            self.update_idletasks()
            y = widget.winfo_rooty() - self.inner.winfo_rooty()
            total = max(1, self.inner.winfo_reqheight())
            top, bottom = self.canvas.yview()
            if not (top * total <= y and y + widget.winfo_height() <= bottom * total):
                self.canvas.yview_moveto(max(0.0, y / total))
        except tk.TclError:
            pass


class StagePage(tk.Frame):
    """One step: its heading (icon box, title, one line of explanation, a status pill), a column of cards that
    scrolls (.canvas, .vsb, .inner, .wheel() - as the old ScrollPage) and a side column (.side) for previews and
    summaries that stays in view. The side column is hidden when the window is too narrow for two columns."""

    SIDE_GAP, CARDS_MIN, CARDS_ROOMY, SIDE_MAX = 14, 430, 880, 760

    def __init__(self, master, key, title, subtitle, icon_name, side=True, side_width=390):
        C = th.C
        s = scaling(master)
        super().__init__(master, background=C["bg.app"])
        self.key = key
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        head = tk.Frame(self, background=C["bg.app"])
        head.grid(row=0, column=0, sticky="we", padx=int(22 * s), pady=(int(14 * s), int(9 * s)))
        head.columnconfigure(1, weight=1)
        box = int(47 * s)
        ib = tk.Canvas(head, width=box, height=box, highlightthickness=0, bd=0, background=C["bg.app"])
        ib.create_image(0, 0, anchor="nw", image=rounded(box, box, int(12 * s), C["bg.surface"], C["border.card"],
                                                        C["bg.app"]))
        ib.create_image(box // 2, box // 2, image=icon(icon_name, int(26 * s), C["accent.primary"]))
        ib.grid(row=0, column=0, rowspan=2, sticky="w", padx=(0, int(15 * s)))
        self.title = ttk.Label(head, text=title, style="Stage.Title.TLabel")
        self.title.grid(row=0, column=1, sticky="sw")
        self.subtitle = ttk.Label(head, text=subtitle, style="Stage.Sub.TLabel", justify="left")
        self.subtitle.grid(row=1, column=1, sticky="nwe", pady=(2, 0))
        wrap(self.subtitle)                     # (a narrow window: the line wraps instead of running under the pill)
        self.head_right = tk.Frame(head, background=C["bg.app"])
        self.head_right.grid(row=0, column=2, rowspan=2, sticky="e")
        self.head = head
        body = tk.Frame(self, background=C["bg.app"])
        body.grid(row=1, column=0, sticky="nsew", padx=(int(22 * s), int(22 * s)), pady=(0, int(10 * s)))
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1)
        self.body = body
        left = tk.Frame(body, background=C["bg.app"])
        left.grid(row=0, column=0, sticky="nsew")
        left.rowconfigure(0, weight=1)
        left.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(left, highlightthickness=0, background=C["bg.app"], bd=0)
        self.vsb = ttk.Scrollbar(left, orient="vertical", command=self.canvas.yview, style="Bf.Vertical.TScrollbar")
        self.canvas.configure(yscrollcommand=self._set_scroll)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.vsb.grid(row=0, column=1, sticky="ns", padx=(int(4 * s), 0))
        self.inner = ttk.Frame(self.canvas, padding=(0, 0, int(2 * s), int(6 * s)), style=f"{key}.Page.TFrame")
        self._win = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda e: self._fit())
        self.canvas.bind("<Configure>", lambda e: self._fit())
        self._need = -1
        self.after(300, self._watch)
        self.side_base = int(side_width * s)      # the side column's width as made before 2.4.0: its narrowest
        self.side_width = self.side_base
        self.side_pref = None                    # (2.4.0) a width chosen by dragging its edge (px); None: automatic
        self.on_side_width = None                # f(px or None, done): the window keeps the chosen width
        self.side = None
        self.side_grip = None
        self._side_shown = False
        self.side_listeners = []            # f(shown): told when the side column is shown or hidden (narrow window)
        if side:
            self.side = tk.Frame(body, background=C["bg.app"], width=self.side_width)
            self.side.grid_propagate(False)
            self.side.columnconfigure(0, weight=1)
            # (2.4.0) the gap between the cards and the side column is a handle: drag it to make the side column
            # (and the page previews in it) wider or narrower; a double-click gives it back its automatic width
            g = self.side_grip = tk.Canvas(body, width=int(self.SIDE_GAP * s), highlightthickness=0, bd=0,
                                           background=C["bg.app"], cursor="sb_h_double_arrow", takefocus=0)
            g.bind("<Configure>", lambda e: self._draw_grip())
            g.bind("<Enter>", lambda e: self._draw_grip(True))
            g.bind("<Leave>", lambda e: self._draw_grip(False))
            g.bind("<B1-Motion>", self._grip_drag)
            g.bind("<ButtonRelease-1>", lambda e: self._grip_drag(e, done=True))
            g.bind("<Double-Button-1>", lambda e: self.set_side_pref(None, done=True))
            self._grip_hot = False
            self._body_w = 0
            self.body.bind("<Configure>", self._layout, add="+")

    def _set_scroll(self, a, b):
        self.vsb.set(a, b)
        try:
            if float(a) <= 0.0 and float(b) >= 1.0:
                self.vsb.grid_remove()
            else:
                self.vsb.grid()
        except (tk.TclError, ValueError):
            pass
        for fn in getattr(self, "scroll_listeners", ()):     # (the sidebar marks the section in view - Phase 11)
            fn()

    def side_width_for(self, body_w):
        """(2.4.0) The side column's width in a page body body_w px wide: the width chosen by dragging, else as made
        (390) until the cards have a roomy 880 px, then half of the room beyond that (up to 760) - so a bigger
        window gives bigger previews; never so wide that the cards get less than 430 px."""
        s = scaling(self)
        gap = int(self.SIDE_GAP * s)
        if self.side_pref:
            want = int(self.side_pref)
        else:
            extra = body_w - gap - self.side_base - int(self.CARDS_ROOMY * s)
            want = self.side_base + max(0, extra) // 2
        want = min(want, int(self.SIDE_MAX * s), body_w - gap - int(self.CARDS_MIN * s))
        return max(self.side_base, want)

    def _layout(self, e=None):
        """Two columns when there is room (the cards at least 430 px wide), else the cards only."""
        s = scaling(self)
        bw = e.width if e is not None else self.body.winfo_width()
        self._body_w = bw
        if self.__dict__.get("own_layout") is not None:      # (3.0: Page Design in the Experimental layout)
            self.own_layout(bw)
            return
        room = bw - self.side_base - int(self.SIDE_GAP * s)
        show = room >= int(self.CARDS_MIN * s)
        if show:
            w = self.side_width_for(bw)
            if w != self.side_width:
                self.side_width = w
                try:
                    self.side.configure(width=w)
                except tk.TclError:
                    pass
        if show != self._side_shown:
            self._side_shown = show
            if show:
                self.side_grip.grid(row=0, column=1, sticky="ns")
                self.side.grid(row=0, column=2, sticky="nsew")
            else:
                self.side.grid_remove()
                self.side_grip.grid_remove()
            for f in self.side_listeners:
                f(show)

    def set_side_pref(self, px, done=False):
        """A side column width chosen by dragging (px), or None for the automatic width; tells the window."""
        self.side_pref = int(px) if px else None
        if self._body_w:
            self._layout()
        if self.on_side_width:
            self.on_side_width(self.side_pref, done)

    def _grip_drag(self, e, done=False):
        if not self._side_shown:
            return
        if done and not getattr(self, "_grip_moved", False):
            return                      # (a click or a double-click isn't a drag)
        self._grip_moved = not done
        try:
            right = self.side.winfo_rootx() + self.side.winfo_width()
        except tk.TclError:
            return
        s = scaling(self)
        px = right - e.x_root - int(self.SIDE_GAP * s) // 2
        bw = self._body_w or self.body.winfo_width()
        px = max(self.side_base, min(int(self.SIDE_MAX * s), bw - int((self.SIDE_GAP + self.CARDS_MIN) * s), px))
        self.set_side_pref(px, done=done)

    def _draw_grip(self, hot=None):
        g = self.side_grip
        if g is None:
            return
        if hot is not None:
            self._grip_hot = hot
        try:
            g.delete("all")
            W, H = g.winfo_width(), g.winfo_height()
            if W < 2 or H < 2:
                return
            C = th.C
            s = scaling(self)
            col = C["accent.primary"] if self._grip_hot else C["border.subtle"]
            h = int(44 * s)
            y0 = max(0, H // 2 - h // 2)
            g.create_line(W // 2, y0, W // 2, y0 + h, fill=col, width=max(2, int(3 * s)), capstyle="round")
        except tk.TclError:
            pass

    def _watch(self):
        """The page's content can get taller or shorter without any event (a line wrapping again, a card opened):
        the scrolled area follows it (UI Phase 5: it kept its first height, leaving the end of a page out of reach
        or a long empty space under it)."""
        try:
            if self.winfo_ismapped() and self.inner.winfo_reqheight() != self._need:
                self._fit()
            self.after(300, self._watch)
        except tk.TclError:
            pass

    def _fit(self):
        cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()
        need = self.inner.winfo_reqheight()
        self._need = need
        self.canvas.itemconfigure(self._win, width=cw, height=max(ch, need))
        self.canvas.configure(scrollregion=(0, 0, cw, max(ch, need)))
        if need <= ch + 2:
            self.canvas.yview_moveto(0)

    def wheel(self, delta):
        if self.inner.winfo_reqheight() > self.canvas.winfo_height():
            self.canvas.yview_scroll(int(-delta / 120) or (-1 if delta > 0 else 1), "units")


_ROOT = [None]


def register_styles(st, root):
    """The shell's own label and scrollbar styles for the current theme (bf_theme.apply calls this)."""
    C = th.C
    if _ROOT[0] is not root:          # a new window (Tk interpreter): images of an older one can't be used
        _IMG.clear()
        _ROOT[0] = root
    reset_styles()
    st.configure("Stage.Title.TLabel", background=C["bg.app"], foreground=C["text.primary"], font=display(26))
    st.configure("Stage.Sub.TLabel", background=C["bg.app"], foreground=C["text.muted"], font=ui(12.4))
    # (2.4.0) a heading between groups of cards on the page (Home: "Start another book")
    st.configure("Section.Head.TLabel", background=C["bg.app"], foreground=C["text.primary"], font=ui(14, True))
    # (UI Phase 10) the heading of the smaller windows (Settings, My fonts, Fonts & licences): on the card colour
    st.configure("Dialog.Title.TLabel", background=C["bg.surface"], foreground=C["text.primary"], font=display(21))
    st.configure("Dialog.Sub.TLabel", background=C["bg.surface"], foreground=C["text.muted"], font=ui(11.5))
    st.configure("Head.TFrame", background=C["bg.head"])
    st.configure("Head.TLabel", background=C["bg.head"], foreground=C["text.primary"], font=ui(12.5))
    st.configure("HeadHint.TLabel", background=C["bg.head"], foreground=C["text.muted"], font=ui(11))
    st.configure("HeadSmall.TLabel", background=C["bg.head"], foreground=C["text.faint"], font=ui(10, True))
    st.configure("Brand.TLabel", background=C["bg.head"], foreground=C["text.primary"], font=display(27))
    st.configure("Maker.TLabel", background=C["bg.head"], foreground=C["text.muted"], font=ui(11, True))
    st.configure("Bf.Vertical.TScrollbar", background=C["scroll.thumb"], troughcolor=C["bg.app"],
                 bordercolor=C["bg.app"], arrowcolor=C["text.muted"], lightcolor=C["scroll.thumb"],
                 darkcolor=C["scroll.thumb"], gripcount=0, arrowsize=int(12 * scaling(root)))
    st.map("Bf.Vertical.TScrollbar", background=[("active", C["scroll.thumb_active"])])
    st.configure("Proj.TFrame", background=C["bg.surface"])
    st.configure("Side.TFrame", background=C["bg.surface"])
    st.configure("ProjTitle.TLabel", background=C["bg.surface"], foreground=C["text.primary"], font=ui(13, True))
    st.configure("ProjSub.TLabel", background=C["bg.surface"], foreground=C["text.muted"], font=ui(11))
    st.configure("FootStatus.TLabel", background=C["bg.head"], foreground=C["text.primary"], font=ui(11.5, True))
    st.configure("FootHint.TLabel", background=C["bg.head"], foreground=C["text.muted"], font=ui(11.5))
    st.configure("SideLabel.TLabel", background=C["bg.head"], foreground=C["text.faint"], font=ui(10.5, True))
    st.configure("SideTitle.TLabel", background=C["bg.surface"], foreground=C["text.accent"], font=ui(12.2, True))
    st.configure("SideText.TLabel", background=C["bg.surface"], foreground=C["text.muted"], font=ui(11.5))
    st.configure("HeroTitle.TLabel", background=C["bg.surface"], foreground=C["text.primary"], font=display(34))
    st.configure("HeroText.TLabel", background=C["bg.surface"], foreground=C["text.muted"], font=ui(14))
    st.configure("ModeTitle.TLabel", background=C["bg.surface"], foreground=C["text.primary"], font=display(22))
    st.configure("Idle.Horizontal.TProgressbar", background=C["bg.head"], troughcolor=C["bg.head"],
                 bordercolor=C["bg.head"], lightcolor=C["bg.head"], darkcolor=C["bg.head"], thickness=4)
    st.configure("Thin.Horizontal.TProgressbar", background=C["accent.primary"], troughcolor=C["bg.head"],
                 bordercolor=C["bg.head"], lightcolor=C["accent.primary"], darkcolor=C["accent.primary"],
                 thickness=3)


class ChoiceTile(tk.Canvas):
    """A choice shown as a tile (icon, name, one line under it): teal when chosen. Click, Enter or Space runs
    command; is_on() says whether it is the chosen one (asked every time it is drawn)."""

    def __init__(self, master, title, sub, icon_name, command, is_on, height=58, bg=None, art=None):
        C = th.C
        s = scaling(master)
        self.bgc = bg or bg_of(master)
        super().__init__(master, height=int(height * s), highlightthickness=0, bd=0, background=self.bgc,
                         takefocus=1, cursor="hand2", width=60)
        self.title, self.sub, self.icon_name, self.command, self.is_on = T(title), T(sub), icon_name, command, is_on
        self.art = art          # (in place of the icon: art(canvas, x, y, size, colour) draws a small picture)
        self.hover = False
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Button-1>", lambda e: (self.focus_set(), self._run()))
        self.bind("<Return>", lambda e: self._run())
        self.bind("<space>", lambda e: self._run())
        self.bind("<Enter>", lambda e: self._hov(True))
        self.bind("<Leave>", lambda e: self._hov(False))
        self.bind("<FocusIn>", lambda e: self.draw())
        self.bind("<FocusOut>", lambda e: self.draw())

    def _hov(self, on):
        self.hover = on
        self.draw()

    def _run(self):
        self.command()
        self.draw()

    def draw(self):
        C = th.C
        s = scaling(self)
        W, H = self.winfo_width(), self.winfo_height()
        if W < 20:
            return
        self.delete("all")
        on = bool(self.is_on())
        focus = has_focus(self)
        fill = C["bg.selected"] if on else (C["bg.hover"] if self.hover else C["bg.surface_alt"])
        edge = C["border.focus"] if focus else (C["accent.primary"] if on else C["border.card"])
        self.create_image(0, 0, anchor="nw", image=rounded(W, H, int(10 * s), fill, edge, self.bgc,
                                                           bw=2 if focus else 1))
        y = H * 0.27
        if self.art:
            self.art(self, W / 2, y, int(18 * s), C["accent.primary"])
        elif self.icon_name:
            self.create_image(W / 2, y, image=icon(self.icon_name, int(16 * s), C["accent.primary"]))
        room = W - int(10 * s)              # (one line each: shortened with … when the tile is narrow)
        pic = self.icon_name or self.art
        ty, sy = (H * 0.58, H * 0.82) if pic else (H * 0.38, H * 0.68)   # (no icon: the two lines centred)
        self.create_text(W / 2, ty, text=fit_text(self, self.title, ui(11, True), room),
                         fill=C["text.primary"] if on else C["text.muted"], font=ui(11, True), justify="center")
        if self.sub:
            self.create_text(W / 2, sy, text=fit_text(self, self.sub, ui(10), room), fill=C["text.muted"],
                             font=ui(10), justify="center")
