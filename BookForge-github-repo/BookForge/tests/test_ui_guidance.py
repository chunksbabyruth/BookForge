"""UI Phase 10: Guided / Advanced mode, the first book walkthrough, contextual help (the bookbinding terms), themes,
languages and accessibility.

Checked:
- Guided and Advanced change the same settings and the same book: a complex project (settings on every step, renamed /
  skipped chapter, edited text, cover, printing) switched 12 times between the modes and steps keeps collect(), the
  chapters and the text identical; saved before and after, the two project files are identical; reopened, the same.
  Guided closes the "advanced" cards and shows the step guidance (step N of 7, required / recommended / optional,
  what to do, the next step) and "optional" beside the optional steps in the sidebar; Advanced opens every card and
  hides the guidance. A closed card or part that holds changed settings says "N changed" (click: it opens); a mode
  switch never changes a setting.
- The walkthrough: 8 stages, each on its own step; walking all of them changes no setting and runs no action (its
  buttons do what they say only when clicked); its place is kept in the interface preferences (ui.json, never in a
  project); Close / carry on / Start again / Finish; Escape closes it; a theme switch keeps it open.
- Help: the 15 terms the brief names (and Sextodecimo) each have a title, a short text, a longer one and where they
  are in BookForge; every "?" opens its explanation with Enter, Space and a click, Escape closes it and gives the
  focus back; the Page layout "?" follows the chosen layout; F1 explains the focused setting (else opens Help); the
  Help window holds every paragraph of the guide exactly once, every term (with its diagram), the shortcuts and the
  walkthrough, and its search finds and marks words; the diagrams of pages on sheets are the imposition engine's own
  plan, and the signature diagrams the engine's signature plan.
- A theme or language switch keeps unsaved edits (settings, chapter names, unsaved state).
- Accessibility: text contrast of every label and button style in both themes (WCAG AA 4.5:1; the large display
  titles 3:1); every custom control takes the keyboard focus; the "?" buttons are in the Tab order; moving with Tab
  brings the focused control into view.
Run: python tests/test_ui_guidance.py   (needs a display; skips without one)"""
import json
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
TMP = tempfile.mkdtemp(prefix="bf_guidance_")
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

from tkinter import ttk                # noqa: E402
import BookForge as BF                 # noqa: E402
import bf_help                         # noqa: E402
import bf_i18n                         # noqa: E402
import bf_impose                       # noqa: E402
import bf_theme as th                  # noqa: E402
import bf_ui_shell as shell            # noqa: E402
import bf_ui_tokens as tokens          # noqa: E402

BF.messagebox.showinfo = BF.messagebox.showwarning = BF.messagebox.showerror = lambda *a, **k: None
BF.messagebox.askyesno = lambda *a, **k: True
src = os.path.join(TMP, "book.txt")
with open(src, "w", encoding="utf-8") as f:
    for i in range(1, 6):
        f.write(f"Chapter {i}\n\n" + "The lantern burned all night by the harbour wall. " * 60 + "\n\n")

app = BF.App()
app._no_save = True
app.geometry("1500x950+0+0")
errors = []
app.report_callback_exception = lambda *a: errors.append("".join(__import__("traceback").format_exception(*a))[-500:])


def pump(t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.update()
        time.sleep(0.02)


def idle(limit=120):
    pump(0.2)
    end = time.time() + limit
    while app.busy and time.time() < end:
        app.update()
        time.sleep(0.05)
    pump(0.3)


def walk(w):
    yield w
    for c in w.winfo_children():
        yield from walk(c)


BF.filedialog.askopenfilename = lambda *a, **k: src
app.browse_source()
idle()
app.auto_scan() if hasattr(app, "auto_scan") else None
idle()
check(app.book is not None and len(app.book.chapters) >= 5, "the test book is read (5 chapters)")

# ================================================================ 1. Guided / Advanced: one project, the same data
print("== Guided / Advanced ==")
SET = {"page_size": "Digest (5.5 x 8.5 in)" if "Digest (5.5 x 8.5 in)" in BF.PAGE_SIZES else list(BF.PAGE_SIZES)[2],
       "margin_inner": 0.9, "margin_outer": 0.6, "body_size": 11.5, "chapter_start": "Right-hand page",
       "pn_mode": "Roman front matter, 1 on first chapter", "pn_hide_blank": False, "hyph_min": 7,
       "running_heads": False, "imp_layout": "Quarto - 4 pages per side", "sig_format": "Custom signature sizes",
       "sig_custom": "2, 3", "flyleafs": 1, "printer_type": "Single-sided (fronts and backs files)",
       "rotate_back": True, "fmt_cover": True, "spine_width": 0.4, "bookplate": "Separate page",
       "bookplate_text": "From the library of", "title": "The Harbour Book", "author": "A. Keeper",
       "toc_title": "WHAT'S INSIDE", "fmt_epub": True, "cut_marks": True}
for k, v in SET.items():
    app.var(k).set(v)
ch = app.book.chapters
ch[0].title = "A Renamed Chapter"
ch[-1].include = False
blk = next(b for b in ch[1].blocks if b.kind == "para")
blk.text = "An edited paragraph, <i>in italics</i> too, that must come back."
app.edited, app.unsaved = True, True
pump(0.5)


def book_state():
    return [(c.title, c.include, [(b.kind, b.text) for b in c.blocks]) for c in app.book.chapters]


base, base_book = app.collect(), book_state()
check(all(base.get(k) == v or str(base.get(k)) == str(v) for k, v in SET.items()),
      "the complex project's settings are in place")


def save(path):
    orig = BF.filedialog.asksaveasfilename
    BF.filedialog.asksaveasfilename = lambda **k: path
    try:
        return app.save_project_dialog()
    finally:
        BF.filedialog.asksaveasfilename = orig


pa, pb = os.path.join(TMP, "a.bookforge"), os.path.join(TMP, "b.bookforge")
check(save(pa) is True, "project saved before switching")
same = True
for n in range(12):
    mode = "guided" if n % 2 == 0 else "advanced"
    app.experience.set(mode)
    app._experience_changed()
    app.shelf.select(n % len(th.TABS))
    pump(0.25)
    if mode == "guided" and app.adv_cards:
        app.adv_cards[n % len(app.adv_cards)].set_open(True)      # (opening a card by hand changes nothing either)
    if app.collect() != base or book_state() != base_book:
        same = False
check(same, "12 switches between Guided and Advanced (with step changes and a card opened by hand): every setting, "
            "chapter name, skipped chapter and edited text identical")
check(save(pb) is True, "project saved after switching")
ja, jb = json.load(open(pa, encoding="utf-8")), json.load(open(pb, encoding="utf-8"))
check(ja == jb, "the projects saved before and after the switching are identical")
check(not any(k in ja["settings"] for k in ("experience", "walkthrough", "ui_language")),
      "no mode, walkthrough or interface language value in the project")
app.open_project(pb, ask=False)
idle()
check(app.collect() == base and book_state() == base_book, "reopened: the same settings and the same book")

app.experience.set("advanced")
app._experience_changed()
pump(0.3)
check(all(c.opened for c in app.adv_cards), f"Advanced: all {len(app.adv_cards)} cards and parts open")
check(all(getattr(p, "guide", None) is not None and not p.guide.winfo_manager() for p in app.pages),
      "Advanced: no step guidance shown")
check(not app.nav.notes, "Advanced: no 'optional' notes in the sidebar")
app.experience.set("guided")
app._experience_changed()
pump(0.4)
check(not any(c.opened for c in app.adv_cards), "Guided: the advanced cards and parts are closed")
check(all(p.guide.winfo_manager() == "grid" for p in app.pages), "Guided: every step shows its guidance")
opt = []                    # (Phase 11: the sidebar shows the open step - its row says "optional" when it is)
for k, _l, _c in th.TABS:
    app.shelf.select(th.tab_index(k))
    pump(0.2)
    if app.nav.notes:
        opt.append((k, sorted(app.nav.notes)))
app.shelf.select(0)
pump(0.2)
check(opt == [("front", [1]), ("edit", [1])],
      f"Guided: 'optional' under Book Structure and Book Editor in the sidebar ({opt})")
kinds = [app.GUIDE[k][0] for k, _l, _c in th.TABS]
check(kinds == ["required", "recommended", "optional", "recommended", "recommended", "optional", "required"],
      f"each step says required / recommended / optional ({kinds})")


def texts(w):
    out = []
    for x in walk(w):
        try:
            if x.winfo_class() in ("TLabel", "TButton"):
                out.append(str(x.cget("text")))
            if isinstance(x, shell.Tag):
                out.append(x.text)
        except tk.TclError:
            pass
    return out


g0 = texts(app.pages[0].guide)
check(any("Step 1 of 7" in t for t in g0) and any(t.startswith("Next: Book Details") for t in g0),
      f"the guidance names the step and the next step ({[t[:30] for t in g0]})")
app.shelf.select(0)
pump(0.3)
nb = [x for x in walk(app.pages[0].guide) if isinstance(x, ttk.Button)]
nb[0].invoke()
pump(0.3)
check(app.cur_page == 1, "the guidance's Next button opens the next step")
check(not [x for x in walk(app.pages[-1].guide) if isinstance(x, ttk.Button)],
      "the last step's guidance has no Next button")

# badges
for k in SET:                                      # (back to the standard values: no badge anywhere)
    app.var(k).set(BF.DEFAULTS[k])
app._badges_now()
pump(0.3)
check(not any(getattr(c, "_bf_changed", 0) for c in app.adv_cards), "standard settings: no card says changed")
before = app.collect()
app.var("hyph_min").set(9)
app.var("imp_range").set("1-8")
app._badges_now()
pump(0.3)
hy = app.lay_cards["hyph"]
check(getattr(hy, "_bf_changed", 0) == 1 and hy._bf_badge.winfo_manager() == "grid" and
      hy._bf_badge.text == "1 changed", "a changed setting in a closed card: the card says '1 changed'")
more = app.out_more["bind_more"]
check(getattr(more, "_bf_changed", 0) == 1 and more._bf_badge.winfo_manager() == "grid",
      "a changed setting in a closed part (More binding options): it says '1 changed'")
hy._bf_badge._run()
pump(0.3)
check(hy.opened and not hy._bf_badge.winfo_manager(), "clicking the badge opens the card (and the badge goes)")
app.experience.set("advanced")
app._experience_changed()
app.experience.set("guided")
app._experience_changed()
pump(0.3)
check(hy._bf_badge.winfo_manager() == "grid", "closed again (Guided): the badge is back")
check("closed section(s) hold settings you changed" in str(app.status.cget("text")),
      "switching to Guided says which closed sections hold changed settings")
after = app.collect()
check({k for k in after if after[k] != before.get(k)} == {"hyph_min", "imp_range"},
      "the modes and the badges changed no setting (only the two set by the test differ)")
app.var("hyph_min").set(BF.DEFAULTS["hyph_min"])
app.var("imp_range").set(BF.DEFAULTS["imp_range"])

# ================================================================ 2. the walkthrough
print("== walkthrough ==")
check(len(app.WALK) == 8, "8 stages")
check([s["step"] for s in app.WALK] == ["src", "info", "front", "chap", "lay", "lay", "out", "out"],
      "the stages follow the steps: import, details, front/back pages, chapters, page size, preview, printing, "
      "generate")
check(all(hasattr(app, s["action"][1]) for s in app.WALK if s.get("action")), "every stage button calls a real command")
RAN = []
for name in ("browse_source", "preview_book", "binding_guide", "build"):
    setattr(app, name, (lambda n: lambda *a, **k: RAN.append(n))(name))
before = app.collect()
app.start_walkthrough(restart=True)
pump(0.4)
ok_steps = True
for i, stage in enumerate(app.WALK):
    app._walk_go(i)
    pump(0.4)
    if th.TABS[app.cur_page][0] != stage["step"] or app._walk_panel is None or not app._walk_panel.winfo_ismapped():
        ok_steps = False
    if app._walk_stage() != i or app._walk_prefs().get("stage") != i:
        ok_steps = False
check(ok_steps, "each stage opens its own step, shows its panel and keeps its place")
check(app.collect() == before, "walking all 8 stages changed no setting")
check(not RAN, f"walking the stages ran no action by itself ({RAN})")
app._walk_go(5)
pump(0.3)
acts = [x for x in walk(app._walk_panel) if isinstance(x, ttk.Button) and str(x.cget("text")) == "Preview book"]
acts[0].invoke() if acts else None
check(RAN == ["preview_book"], "its Preview book button previews the book - only when clicked")
app._walk_go(3)
pump(0.2)
app._walk_panel.event_generate("<Escape>")
pump(0.2)
check(app._walk_panel is None and not app._walk_on, "Escape closes the walkthrough")
app.start_walkthrough()
pump(0.3)
check(app._walk_stage() == 3, "opened again: it carries on at the same stage")
app._no_save = False
app._save_ui_prefs()
app._no_save = True
uij = json.load(open(os.path.join(BF.app_dir(), "ui.json"), encoding="utf-8"))
check(uij.get("walkthrough", {}).get("stage") == 3, "its place is kept in the interface preferences (ui.json)")
app._rebuild(not app.dark)
pump(0.8)
check(app._walk_panel is not None and app._walk_panel.winfo_exists(), "a theme switch keeps the walkthrough open")
app._rebuild(not app.dark)
pump(0.6)
app._walk_go(7)
pump(0.3)
fin = [x for x in walk(app._walk_panel) if isinstance(x, ttk.Button) and str(x.cget("text")) == "Finish"]
fin[0].invoke() if fin else None
pump(0.2)
check(app._walk_prefs().get("finished") is True and app._walk_panel is None, "Finish closes it and marks it finished")
app.start_walkthrough()
pump(0.3)
check(app._walk_stage() == 0, "after finishing, it starts again from the beginning")
app.start_walkthrough(restart=True)
check(app._walk_stage() == 0, "Start again goes back to stage 1")
app._walk_close()
check(app.collect() == before, "no setting changed by the walkthrough at all")

# ================================================================ 3. help: terms, ? buttons, F1, Help window
print("== help ==")
WANT = {"imposition", "signature", "folio", "quarto", "octavo", "flyleaf", "bookplate", "inside_margin", "bleed_trim",
        "duplex", "page_numbering", "hyphenation", "recto_verso", "chapter_starts", "custom_signatures"}
check(WANT <= set(bf_help.TERM), "all 15 terms the brief names are explained")
check(all(t["title"] and t["short"] and t["more"] and t["where"] for t in bf_help.TERMS),
      f"every one of the {len(bf_help.TERMS)} terms has a title, a short text, a longer one and where it is")
check("does not add bleed" in bf_help.TERM["bleed_trim"]["more"], "Bleed and trim says BookForge adds no bleed")
app.experience.set("advanced")
app._experience_changed()
seen, bad = set(), []
for step in ("front", "lay", "out"):
    app.shelf.select(th.tab_index(step))
    pump(0.5)
    for b in [w for w in walk(app.pages[th.tab_index(step)]) if isinstance(w, bf_help.HelpButton)]:
        key = b.term()
        seen.add(key)
        app._scroll_to(b)
        pump(0.2)
        b.focus_set()
        pump(0.1)
        for how in ("<Return>", "<space>"):
            b.event_generate(how)
            pump(0.15)
            if not (bf_help.popover_open() and getattr(bf_help._POP["frame"], "_bf_key", None) == key):
                bad.append(f"{key} {how}")
            bf_help._POP["frame"].event_generate("<Escape>") if bf_help.popover_open() else None
            pump(0.1)
            if bf_help.popover_open() or app.focus_get() is not b:
                bad.append(f"{key} Escape")
        b.open()
        pump(0.1)
        b.open()                                   # (a second click closes it)
        pump(0.1)
        if bf_help.popover_open():
            bad.append(f"{key} second click")
check(not bad, f"every ? opens its term with Enter and Space, Escape closes it and gives the focus back, a second "
               f"click closes it ({bad[:4]})")
check(len(seen) >= 13 and {"imposition", "folio", "signature", "flyleaf", "custom_signatures", "duplex", "bleed_trim",
                           "inside_margin", "page_numbering", "recto_verso", "hyphenation", "chapter_starts",
                           "bookplate"} <= seen, f"the ? buttons are beside the settings that use the terms ({sorted(seen)})")
app.shelf.select(th.tab_index("out"))
pump(0.3)
lay_btn = [w for w in walk(app.pages[th.tab_index("out")]) if isinstance(w, bf_help.HelpButton) and
           callable(w._term)][0]                   # (the Page layout field's ?: its term follows the setting)
res = []
for v in ("Quarto - 4 pages per side", "Octavo - 8 pages per side", "Folio - 2 pages per side",
          "Single-sheet zine: 8 pages, one side"):
    app.var("imp_layout").set(v)
    res.append(lay_btn.term())
check(res == ["quarto", "octavo", "folio", "imposition"], f"the Page layout ? explains the chosen layout ({res})")
app.var("imp_layout").set(BF.DEFAULTS["imp_layout"])
cb = next(w for w in walk(app.pages[th.tab_index("out")]) if isinstance(w, ttk.Combobox) and
          getattr(w.master, "_bf_term", None) == "duplex")
app._scroll_to(cb)
pump(0.2)
cb.focus_set()
pump(0.1)
app._f1()
pump(0.2)
check(bf_help.popover_open() and bf_help._POP["frame"]._bf_key == "duplex", "F1 in the Printer box explains duplex printing")
bf_help.close_popover()
app.next_btn.focus_set() if app.next_btn.winfo_ismapped() else app.build_btn.focus_set()
pump(0.1)
app._f1()
pump(0.6)
hw = getattr(app, "_help_win", None)
check(hw is not None and hw.w.winfo_exists(), "F1 where no term applies opens the Help window")
blocks = bf_i18n.help_blocks(BF.HELP)
got = [b for _t, _s, bl, _k in bf_help.help_topics(BF.HELP, {k: n for k, n, _c in th.TABS}) for b in bl]
check(got == blocks, f"the Help window's topics hold every paragraph of the guide exactly once ({len(got)}/{len(blocks)})")
kinds = {}
for it in hw.rows_items:
    if it["kind"] != "head":
        kinds[it["kind"]] = kinds.get(it["kind"], 0) + 1
        hw._render(it)
        pump(0.08)
check(kinds.get("term") == len(bf_help.TERMS) and kinds.get("topic", 0) >= 15 and kinds.get("keys") == 1 and
      kinds.get("walk") == 1, f"Help lists the topics, every term, the shortcuts and the walkthrough ({kinds})")
drawn = []
for t in bf_help.TERMS:
    if not t["diagram"]:
        continue
    hw.select("term", t["key"])
    pump(0.35)
    cv = hw._diag[0] if hw._diag else None
    drawn.append((t["key"], bool(cv and cv.find_all())))
check(all(d for _k, d in drawn), f"every term's diagram is drawn ({[k for k, d in drawn if not d]})")
hw.q.set("spine")
pump(0.3)
check(all("spine" in it["search"] for it in hw.rows_items if it["kind"] != "head") and len(hw.rows_items) > 2 and
      hw.txt.tag_ranges("match"), "search keeps the topics with the word and marks it in the text")
hw.search.event_generate("<Escape>")
pump(0.2)
check(hw.q.get() == "", "Escape in the search box clears it")
hw.select("keys", None)
pump(0.2)
body = hw.txt.get("1.0", "end")
check(all(k in body for _a, rows in bf_help.SHORTCUTS for k, _d in rows), "the shortcuts page lists every shortcut")
hw.close()

# the diagrams are the engine's own plan
print("== diagrams = the engine ==")
eng_ok = []
for key, n in bf_help.LAYOUT_PAGES.items():
    over = {"imp_layout": bf_help.LAYOUT_OF[key], "sig_format": "Booklet (one signature)", "flyleafs": 0,
            "imp_range": "", "imp_source_rot": "No rotation"}
    info, sides, err = app._term_plan(over, n)
    s2 = dict(BF.DEFAULTS)
    s = app.collect()
    for k in ("sheet_size", "sheet_w", "sheet_h", "sheet_unit", "printer_type"):
        s2[k] = s.get(k, BF.DEFAULTS.get(k))
    s2.update(over)
    pw, ph = app._term_page_size()
    i2, sd2 = bf_impose.plan_imposition([(pw * 72, ph * 72)] * n, s2, log=lambda m: None)
    a = [[(it["r"], it["c"], it["ref"], it["rot"]) for it in sd["items"]] for sd in sides[:2]]
    b = [[(it["r"], it["c"], it["ref"], it["rot"]) for it in sd["items"]] for sd in sd2[:2]]
    eng_ok.append(a == b and info["sheet"] == i2["sheet"] and err is None)
    c = tk.Canvas(app, width=520, height=200)
    c.place(x=0, y=0)
    pump(0.1)
    app._term_sheet(c, "layout:" + key, 220)
    labels = sorted(int(c.itemcget(x, "text")) for x in c.find_all() if c.type(x) == "text" and
                    c.itemcget(x, "text").isdigit())
    want = sorted(it["ref"][1] + 1 for sd in sides[:2] for it in sd["items"] if it["ref"][0] == "p")
    eng_ok.append(labels == want)
    c.destroy()
check(all(eng_ok), "Folio / Quarto / Octavo / Sextodecimo diagrams: the engine's own sheet, and the page numbers "
                   "drawn are the pages the engine puts on it")
info, words = app._term_signatures("custom")
check(info["plan"] == bf_impose.signature_plan(10, {"sig_format": "Custom signature sizes", "sig_custom": "4, 4, 6"}),
      f"the custom signature diagram is the engine's signature plan ({info['plan']})")
info, words = app._term_signatures("signature")
check(info["plan"] == [4, 4], f"the signature diagram: 32 pages in folio, 4 sheets each = 2 signatures ({info['plan']})")

# ================================================================ 4. themes and languages keep unsaved edits
print("== themes and languages ==")
app.var("body_size").set(12.25)
app.book.chapters[0].title = "Not Saved Yet"
app.unsaved = True
def collect_ui():
    s = app.collect()
    s.pop("dark_mode", None)                       # (the theme itself is the one setting a theme switch changes)
    return s


st, bk = collect_ui(), book_state()
app._rebuild(not app.dark)
pump(0.6)
check(collect_ui() == st and book_state() == bk and app.unsaved, "a theme switch keeps unsaved settings and edits")
bf_i18n.set_language("es")
app._rebuild(app.dark, keep_status=False)
pump(0.6)
check(collect_ui() == st and book_state() == bk and app.unsaved, "a language switch keeps unsaved settings and edits")
check(app.pages[0].guide is not None and any("Paso 1 de 7" in t for t in texts(app.pages[0].guide)),
      "the guidance is in the interface language (Spanish)")
bf_i18n.set_language("en")
app._rebuild(app.dark, keep_status=False)
pump(0.6)
check(collect_ui() == st, "back in English: still the same settings")

# ================================================================ 5. accessibility
print("== accessibility ==")
st_obj = ttk.Style(app)


def colour(w, opt):
    try:
        v = w.cget(opt) if not isinstance(w, ttk.Widget) else (st_obj.lookup(w.cget("style") or w.winfo_class(), opt))
        return app.winfo_rgb(v) and v if v else None
    except tk.TclError:
        return None


PRIMARY = ("Build.TButton", "CardPrimary.TButton", "AppPrimary.TButton")


def button_fill(style):
    """The colour a rounded button draws behind its words (its style's background is the colour around it)."""
    C = th.C
    if style.startswith("primary") or style in PRIMARY:
        return C["accent.button"]
    if style.startswith("ghost") or style == "Ghost.TButton":
        return None
    keys = {k for k, _n, _c in th.TABS}
    if style.endswith(".TButton") and (".Bf." in style or style in shell._STYLES or "Page.TButton" in style or
                                       style.split(".")[0] in keys or
                                       style in ("Tool.TButton", "Header.TButton", "Footer.TButton",
                                                 "CardSecondary.TButton")):
        return C["bg.surface_alt"]
    return None


def hexof(v):
    r, g, b = (x // 257 for x in app.winfo_rgb(v))
    return f"#{r:02x}{g:02x}{b:02x}"


low = {}
for dark in (True, False):
    if app.dark != dark:
        app._rebuild(dark)
        pump(0.5)
    for i in range(len(th.TABS)):
        app.shelf.select(i)
        pump(0.3)
    app.show_home()
    pump(0.3)
    for w in walk(app):
        try:
            cls = w.winfo_class()
            if cls not in ("TLabel", "TButton", "TCheckbutton", "TRadiobutton", "Label"):
                continue
            if not str(w.cget("text")).strip() or "disabled" in str(w.cget("state")):
                continue
            fg, bg = colour(w, "foreground"), colour(w, "background")
            if cls == "TButton":
                bg = button_fill(str(w.cget("style"))) or bg
            if not fg or not bg:
                continue
            ratio = tokens.contrast(hexof(fg), hexof(bg))
            style = w.cget("style") if isinstance(w, ttk.Widget) else cls
            big = "Title" in str(style) or "Brand" in str(style)
            if ratio < (3.0 if big else 4.5):
                low.setdefault(("dark" if dark else "light", str(style) or cls), round(ratio, 2))
        except tk.TclError:
            continue
check(not low, f"every label and button style passes WCAG AA contrast in both themes ({dict(list(low.items())[:6])})")
custom = [w for w in walk(app) if isinstance(w, (bf_help.HelpButton, shell.ChoiceTile, shell.Switch, shell.Segmented,
                                                 shell.NavList, shell.PageList, shell.Stepper))]
custom += [w for w in walk(app) if isinstance(w, shell.Tag) and w.command]
check(custom and all(str(w.cget("takefocus")) in ("1", "True") for w in custom),
      f"every custom control ({len(custom)}) takes the keyboard focus")
app.shelf.select(th.tab_index("out"))
pump(0.4)
page = app.pages[th.tab_index("out")]
helps = set()
end = time.time() + 15                             # (a slow machine shows the step a little later: GitHub's Mac, 2.2.0)
while time.time() < end:
    helps = {str(w) for w in walk(page) if isinstance(w, bf_help.HelpButton) and w.winfo_viewable()}
    if helps:
        break
    pump(0.2)
w0, reached = page.inner, set()
w = w0
for _n in range(3000):
    w = w.tk_focusNext()
    if w is None:
        break
    if str(w) in helps:
        reached.add(str(w))
check(helps and reached == helps, f"the ? buttons are in the Tab order ({len(reached)}/{len(helps)})")
page.canvas.yview_moveto(0)
pump(0.2)
far = [w for w in walk(page.inner) if isinstance(w, bf_help.HelpButton) and w.term() == "duplex"][0]
app._focus_into_view(far)                          # (what Tab / Shift+Tab call for the control that gets the focus)
pump(0.2)
y = far.winfo_rooty() - page.canvas.winfo_rooty()
check(0 <= y <= page.canvas.winfo_height() - far.winfo_height(), f"Tab to a control below the fold: it is scrolled "
                                                                 f"into view (y={y})")
check(not errors, f"no window error ({errors[:1]})")
print(f"\n{len(FAILS)} failure(s)")
app.destroy()
sys.exit(1 if FAILS else 0)
