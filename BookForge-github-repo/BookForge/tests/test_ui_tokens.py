"""UI redesign Phase 1: the design tokens (bf_ui_tokens) - both themes complete, every text / control colour pair
readable (WCAG AA: text 4.5:1, control outlines and focus 3:1), fonts chosen per platform, and no stray colours left
in the interface code. Run: python tests/test_ui_tokens.py"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import bf_ui_tokens as tk_tokens        # noqa: E402

FAILS = []


def check(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg)
    if not ok:
        FAILS.append(msg)


D, L = tk_tokens.COLORS["dark"], tk_tokens.COLORS["light"]
check(set(D) == set(L), f"dark and light themes define the same {len(D)} colour tokens")
hexre = re.compile(r"^#[0-9A-F]{6}$")
check(all(hexre.match(v) for v in list(D.values()) + list(L.values())), "every colour token is a #RRGGBB value")
for mode in ("dark", "light"):
    for fg, bg, ratio, need, what in tk_tokens.audit(mode):
        check(ratio >= need, f"{mode}: {what} ({fg} on {bg}) {ratio}:1 >= {need}:1")
for mode in ("dark", "light"):
    p = tk_tokens.legacy_palette(mode)
    check(set(p) >= {"PAPER", "CARD", "INK", "MUTED", "LINE", "TROUGH", "FIELD_OFF", "LOG", "BASE", "SCROLL",
                     "SCROLL_TROUGH", "SCROLL_ACT", "DISABLED"}, f"{mode}: every colour name bf_theme used before exists")
# the reference palette (16-screen set, bookforge_reference.html) kept where it was readable (the approved look)
for mode, key, want in (("dark", "bg.app", "#0B141F"), ("dark", "bg.head", "#0F1B28"), ("dark", "bg.surface", "#142332"),
                        ("dark", "bg.surface_alt", "#1B2D3C"), ("dark", "border.card", "#344B58"),
                        ("dark", "text.primary", "#EDF5F4"), ("dark", "text.muted", "#A6BAC3"),
                        ("dark", "accent.primary", "#40D3BA"), ("dark", "bg.selected", "#173F47"),
                        ("dark", "accent.warm", "#E6BC79"), ("light", "bg.app", "#F1F3F0"),
                        ("light", "bg.surface", "#FFFEFB"), ("light", "bg.surface_alt", "#F6F8F5"),
                        ("light", "border.card", "#CBD8D5"), ("light", "text.primary", "#18313D"),
                        ("light", "accent.primary", "#087F75"), ("light", "bg.selected", "#E0F2EA"),
                        ("light", "accent.warm", "#A97734")):
    check(tk_tokens.COLORS[mode][key] == want, f"{mode} {key} = reference {want}")
check(D["bg.page"] == "#FFF8E8" and L["bg.page"] == "#FFF9ED", "book pages stay warm paper in both themes (reference)")
check(all("state.legacy_error" not in tk_tokens.COLORS[m] for m in ("dark", "light")),
      "the old faint red is gone: validation messages use the readable error colour")
# sizes
check(tk_tokens.RADIUS["md"] == 7 and tk_tokens.RADIUS["button"] == 9 and tk_tokens.RADIUS["lg"] == 13,
      "radii: fields 7, buttons 9, cards 13 (reference)")
check(tk_tokens.BAR_H == {"top": 72, "steps": 64, "footer": 58} and tk_tokens.SIDEBAR_W == 220,
      "bars 72 / 64 / 58 px and a 220 px sidebar (reference)")
check(min(tk_tokens.FONT_SIZE.values()) >= 9, "no interface text smaller than 9 pt")
# fonts per platform
f = tk_tokens.fonts(["DejaVu Sans", "DejaVu Serif", "DejaVu Sans Mono"])
check(f["ui"] in ("Segoe UI", "DejaVu Sans", "Helvetica"), f"interface font picked from what is installed ({f['ui']})")
if sys.platform == "win32":
    check(f["ui"] == "Segoe UI" and f["ui_semibold"] == "Segoe UI Semibold", "Windows keeps Segoe UI / Segoe UI Semibold")
check(tk_tokens.pick(["Nope", "DejaVu Sans"], ["dejavu sans"]) == "DejaVu Sans", "font stacks match names case-insensitively")
# no stray colours in the interface code: only the drawings that depict paper / pictures keep literal colours
src = open(os.path.join(ROOT, "BookForge.py"), encoding="utf-8").read()
lits = sorted(set(re.findall(r'"#[0-9A-Fa-f]{6}"', src)))
ALLOWED = {'"#C8C8C8"', '"#8A8A8A"', '"#000000"', '"#FFFFFF"', '"#E3E3E3"', '"#B03A2E"', '"#555555"'}
check(set(lits) <= ALLOWED, f"BookForge.py colour literals are only page/picture drawings ({', '.join(lits)})")
check("Segoe UI" not in re.sub(r'""".*?"""', "", src, flags=re.S).replace("Segoe UI Symbol", "").replace("(Segoe", ""),
      "no hard-coded interface font family in BookForge.py (help text aside)")
print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
