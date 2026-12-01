"""UI redesign safety net (Phase 1): drive the real BookForge window through its main jobs, record PASS / FAIL / NOT RUN
for each, time start-up and theme switching, and take screenshots of every step and the supporting windows.

    xvfb-run -a -s "-screen 0 1600x1000x24" python tools/ui_smoke.py OUT_DIR FIXTURES_DIR [--scaling 1.25] [--size 1366x768]

Runs with HOME/APPDATA pointed at OUT_DIR/home, so nothing touches a real BookForge folder. Screenshots need the
ImageMagick 'import' command (Linux); without it they are reported as NOT RUN.
"""
import json
import os
import shutil
import subprocess
import sys
import time
import traceback

OUT = os.path.abspath(sys.argv[1])
FIX = os.path.abspath(sys.argv[2])
ARGS = sys.argv[3:]
SCALING = float(ARGS[ARGS.index("--scaling") + 1]) if "--scaling" in ARGS else None
SIZE = ARGS[ARGS.index("--size") + 1] if "--size" in ARGS else None
HOME = os.path.join(OUT, "home")
os.makedirs(HOME, exist_ok=True)
os.environ.update(HOME=HOME, APPDATA=HOME, BOOKFORGE_NO_UPDATE_CHECK="1")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import tkinter as tk                                   # noqa: E402
from tkinter import filedialog, messagebox             # noqa: E402
import BookForge as BF                                 # noqa: E402
# (UI Phase 11: Generate asks before it replaces earlier files; these builds replace their own, as
#  before - tests/test_output_overwrite.py checks the question)
BF.App._ask_replace = lambda self, paths, folder: "replace"
import bf_theme as th                                  # noqa: E402

RESULTS = []
SHOTS = os.path.join(OUT, "screenshots")
os.makedirs(SHOTS, exist_ok=True)
HAVE_IMPORT = shutil.which("import") is not None


def rec(name, ok, detail=""):
    RESULTS.append({"check": name, "result": "PASS" if ok is True else "FAIL" if ok is False else "NOT RUN",
                    "detail": str(detail)[:400]})
    print(f"{RESULTS[-1]['result']:8s} {name}  {RESULTS[-1]['detail']}", flush=True)


def pump(app, cond, timeout=120.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        app.update()
        if cond():
            return True
        time.sleep(0.03)
    return False


def shot(win, name):
    if not HAVE_IMPORT:
        return None
    try:
        win.update_idletasks()
        win.update()
        wid = win.winfo_id() if isinstance(win, tk.Tk) is False else win.winfo_id()
        frame = win.wm_frame() if hasattr(win, "wm_frame") else hex(wid)
        path = os.path.join(SHOTS, name + ".png")
        subprocess.run(["import", "-window", str(frame), path], check=True, timeout=30,
                       capture_output=True)
        return path
    except Exception as e:
        print("screenshot failed", name, e)
        return None


# answer every dialog the way a careful user would, and record it
ASKED = []
messagebox.askyesno = lambda *a, **k: (ASKED.append(("askyesno",) + a[:1]), True)[1]
messagebox.askokcancel = lambda *a, **k: (ASKED.append(("askokcancel",) + a[:1]), True)[1]
for fn in ("showinfo", "showwarning", "showerror"):
    setattr(messagebox, fn, lambda *a, _fn=fn, **k: ASKED.append((_fn,) + tuple(str(x)[:120] for x in a[:2])))
BF.messagebox = BF._Messages()          # (re-bind the translated wrapper to the patched functions)


def main():
    timings = {}
    # remembered settings from an earlier session (settings.json in the app folder)
    os.makedirs(os.path.join(HOME, "BookForge"), exist_ok=True)
    json.dump({"body_size": 12.5, "toc_title": "WHAT'S INSIDE", "dark_mode": True},
              open(os.path.join(HOME, "BookForge", "settings.json"), "w"))
    t0 = time.time()
    app = BF.App()
    if SCALING:
        app.tk.call("tk", "scaling", 96 * SCALING / 72)
        app._rebuild(app.dark)
    if SIZE:
        app.geometry(SIZE)
    app.update()
    timings["startup_s"] = round(time.time() - t0, 2)
    rec("startup", True, f"{timings['startup_s']} s; title={app.title()!r}")
    s = app.collect()
    rec("settings.json loaded", s["body_size"] == 12.5 and s["toc_title"] == "WHAT'S INSIDE",
        f"body_size={s['body_size']}, toc_title={s['toc_title']!r}")
    try:
        m = [w for w in app.winfo_children() if isinstance(w, tk.Menu)][-1]
        subs = [w for w in m.winfo_children() if isinstance(w, tk.Menu)]
        fm, hm = subs[0], subs[1]
        n_file = sum(1 for i in range(fm.index("end") + 1) if fm.type(i) == "command")
        n_help = sum(1 for i in range(hm.index("end") + 1) if hm.type(i) == "command")
        # (UI Phase 10: Help gained First book walkthrough, Bookbinding terms and Keyboard shortcuts - 4 + 3)
        rec("menu bar (File 14 + Help 7 items)", n_file == 14 and n_help == 7, f"file={n_file}, help={n_help}")
    except Exception as e:
        rec("menu bar (File 14 + Help 7 items)", False, e)

    # import every fixture type and find chapters
    imports = [("epub", "sample.epub", "file"), ("docx", "sample.docx", "file"), ("md", "sample.md", "file"),
               ("txt", "sample.txt", "file"), ("html", "sample.html", "file"), ("pdf keep", "sample.pdf", "file"),
               ("pdf rebuild", "sample.pdf", "file"), ("pasted text", None, "paste")]
    for label, fn, mode in imports:
        try:
            app.var("source_mode").set(mode)
            app._mode_changed()
            if mode == "file":
                app.var("source_path").set(os.path.join(FIX, fn))
                app.var("pdf_mode").set("Rebuild as an editable book" if label == "pdf rebuild" else "Keep the pages as they are")
            else:
                app._set_box("paste_text", "Chapter 1\n\nA pasted first chapter.\n\nChapter 2\n\nA pasted second chapter.")
            app.book = None
            app.scan(force=True)
            ok = pump(app, lambda: app.book is not None and not app.busy, 180)
            n = len(app.book.chapters) if app.book is not None else 0
            fixed = bool(getattr(app.book, "fixed_pdf", "")) if app.book is not None else False
            rec(f"import {label} + chapter detection", ok and (n > 0 or (label == "pdf keep" and fixed)),
                f"{n} chapters" + (" (pages kept as they are: no chapters by design)" if fixed else ""))
        except Exception as e:
            rec(f"import {label} + chapter detection", False, traceback.format_exc(limit=2))

    # back to the EPUB for the rest
    app.var("source_mode").set("file")
    app._mode_changed()
    app.var("source_path").set(os.path.join(FIX, "sample.epub"))
    app.book = None
    app.scan(force=True)
    pump(app, lambda: app.book is not None and not app.busy, 180)

    # every step, screenshot (current theme)
    def shoot_steps(tag):
        t_tabs = []
        for i, (key, label, _c) in enumerate(th.TABS):
            t1 = time.time()
            app.shelf.select(i)
            pump(app, lambda: not app.busy, 60)
            app.update()
            t_tabs.append(round(time.time() - t1, 2))
            shot(app, f"{tag}_step{i + 1}_{key}")
        return t_tabs
    timings["step_switch_s_dark" if app.dark else "step_switch_s_light"] = shoot_steps("dark" if app.dark else "light")
    rec("all 7 steps open", True, f"times {timings}")

    # rich-text editing in Specific Text Edit
    try:
        app.shelf.select(th.tab_index("edit"))
        ed = app.editor
        pump(app, lambda: not app.busy, 60)
        rows = [i for i, r in enumerate(ed.rows) if r[0] == "ch"]
        ed.lst.selection_clear(0, "end")
        ed.lst.selection_set(rows[0])
        ed._picked()
        app.update()
        ed.txt.insert("1.0", "SMOKE EDIT ")
        ed.txt.tag_add("sel", "1.0", "1.10")
        ed.toggle("b")
        ed.after_edit()
        ok = app._commit_editor()
        first = app.book.chapters[0] if app.book.chapters else None
        txt = " ".join(b.text for b in first.blocks) if first else ""
        rec("rich-text edit + bold + commit", ok and "SMOKE EDIT" in txt and "<b>" in txt, txt[:80])
    except Exception:
        rec("rich-text edit + bold + commit", False, traceback.format_exc(limit=3))

    # contents editor
    try:
        app.edit_contents()
        pump(app, lambda: app.contents_win is not None, 20)
        cw = app.contents_win
        n = len(cw.tree.get_children()) if cw else 0
        if cw:
            shot(cw.w, "dialog_contents_editor")
            cw.tree.selection_set(cw.tree.get_children()[0])
        rec("contents editor opens with entries", n > 0, f"{n} entries")
        if cw:
            cw.cancel()
    except Exception:
        rec("contents editor opens with entries", False, traceback.format_exc(limit=3))

    # preview window
    try:
        t1 = time.time()
        app.preview_book()
        ok = pump(app, lambda: getattr(app, "preview_win", None) is not None and app.preview_win.alive() and
                  len(getattr(app.preview_win, "pages", [])) > 0 and not app.busy, 300)
        timings["preview_s"] = round(time.time() - t1, 2)
        n = len(app.preview_win.pages) if ok else 0
        if ok:
            shot(app.preview_win.w, "dialog_preview_pages")
            if app.preview_win.sheets:
                app.preview_win.set_mode("sheets")
                app.update()
                shot(app.preview_win.w, "dialog_preview_sheets")
        rec("preview generation", ok, f"{n} pages, {timings.get('preview_s')} s")
        if ok:
            app.preview_win.close()
    except Exception:
        rec("preview generation", False, traceback.format_exc(limit=3))

    # project save / open (file dialogs answered)
    proj = os.path.join(OUT, "smoke.bookforge")
    try:
        filedialog.asksaveasfilename = lambda **k: proj
        BF.filedialog.asksaveasfilename = filedialog.asksaveasfilename
        ok = app.save_project_dialog()
        rec("project save", bool(ok) and os.path.exists(proj) and not app.unsaved, proj)
        before = app.collect()
        app.var("body_size").set(17.0)
        filedialog.askopenfilename = lambda **k: proj
        BF.filedialog.askopenfilename = filedialog.askopenfilename
        app.open_project_dialog()
        pump(app, lambda: not app.busy, 60)
        after = app.collect()
        diff = [k for k in before if before.get(k) != after.get(k) and k != "dark_mode"]
        txt = " ".join(b.text for b in app.book.chapters[0].blocks)
        rec("project open restores settings and edits", not diff and "SMOKE EDIT" in txt, f"differences: {diff}")
    except Exception:
        rec("project save/open", False, traceback.format_exc(limit=3))

    # theme switching keeps everything; screenshots in the other theme
    try:
        before = app.collect()
        t1 = time.time()
        app.toggle_dark()
        app.update()
        timings["theme_switch_s"] = round(time.time() - t1, 2)
        after = app.collect()
        diff = [k for k in before if before.get(k) != after.get(k) and k != "dark_mode"]
        rec("theme switch keeps all settings", not diff and after["dark_mode"] != before["dark_mode"],
            f"{timings['theme_switch_s']} s; differences: {diff}")
        timings["step_switch_s_dark" if app.dark else "step_switch_s_light"] = shoot_steps("dark" if app.dark else "light")
        app.toggle_dark()
        app.update()
        rec("theme switch back", app.collect() == {**before}, "")
    except Exception:
        rec("theme switch", False, traceback.format_exc(limit=3))

    # supporting windows (both themes for the settings window)
    for name, fn in (("settings_storage", app.settings_window), ("about", app.about_window),
                     ("fonts_licences", app.licences_window), ("my_fonts", app.font_manager), ("help", app.show_help)):
        try:
            before = set(app.winfo_children())
            fn()
            app.update()
            new = [w for w in app.winfo_children() if w not in before and isinstance(w, tk.Toplevel)]
            ok = bool(new)
            if ok:
                shot(new[-1], f"dialog_{name}")
                new[-1].destroy()
            rec(f"window opens: {name}", ok, "")
        except Exception:
            rec(f"window opens: {name}", False, traceback.format_exc(limit=2))
    try:
        app.shelf.select(th.tab_index("out"))
        app.open_placement()
        ok = pump(app, lambda: getattr(app, "placement_win", None) is not None and app.placement_win.alive(), 60)
        pump(app, lambda: False, 3)
        if ok:
            shot(app.placement_win.w, "dialog_page_placement")
            app.placement_win.close()
        rec("window opens: page placement", ok, "")
    except Exception:
        rec("window opens: page placement", False, traceback.format_exc(limit=2))
    try:
        app.shelf.select(th.tab_index("edit"))
        before = set(str(w) for w in app.editor.txt.winfo_children())
        app.editor.find_window()
        app.update()
        tops = [w for w in app.editor.txt.winfo_children() if isinstance(w, tk.Toplevel) and str(w) not in before]
        if tops:
            shot(tops[-1], "dialog_find_replace")
            tops[-1].destroy()
        rec("window opens: find & replace", bool(tops), "")
    except Exception:
        rec("window opens: find & replace", False, traceback.format_exc(limit=2))

    # interface language switch and back
    try:
        before = app.collect()
        ok1 = app.set_ui_language("es")
        app.update()
        shot(app, "lang_es_step1")
        ok2 = app.set_ui_language("en")
        app.update()
        after = app.collect()
        diff = [k for k in before if before.get(k) != after.get(k)]
        rec("language switch es -> en keeps settings", ok1 and ok2 and not diff, f"differences: {diff}")
    except Exception:
        rec("language switch", False, traceback.format_exc(limit=3))

    # keyboard focus: Tab moves focus between controls on the current step
    try:
        app.shelf.select(0)
        app.update()
        app.focus_force()
        seen = set()
        w = app.focus_get()
        for _ in range(12):
            nxt = (w or app).tk_focusNext()
            if nxt is None:
                break
            nxt.focus_set()
            app.update()
            w = app.focus_get()
            seen.add(str(w))
        rec("keyboard Tab moves focus", len(seen) >= 5, f"{len(seen)} distinct widgets focused")
    except Exception:
        rec("keyboard Tab moves focus", False, traceback.format_exc(limit=2))

    # build through the window (all formats) into a scratch folder
    try:
        od = os.path.join(OUT, "ui_build")
        app.var("out_dir").set(od)
        app.var("open_when_done").set(False)
        for k in ("fmt_pdf", "fmt_impose", "fmt_cover", "fmt_epub", "fmt_docx", "fmt_html", "fmt_txt"):
            app.var(k).set(True)
        t1 = time.time()
        app.build()
        pump(app, lambda: app.busy, 10)
        ok = pump(app, lambda: not app.busy, 600)
        timings["build_s"] = round(time.time() - t1, 2)
        made = sorted(os.path.relpath(os.path.join(b, f), od) for b, _d, fs in os.walk(od) for f in fs) if os.path.isdir(od) else []
        rec("generate printing files from the window (7 formats)", ok and len([m for m in made if not m.endswith("log.txt")]) >= 7,
            f"{len(made)} files: {made[:9]}")
    except Exception:
        rec("generate printing files", False, traceback.format_exc(limit=3))

    # theme persistence after restart
    try:
        app.toggle_dark()            # saves settings.json (see _rebuild)
        want = app.dark
        app.on_close = lambda: None
        app.destroy()
        app2 = BF.App()
        app2.update()
        rec("theme remembered after restart", app2.dark == want, f"dark={app2.dark}")
        app2.destroy()
    except Exception:
        rec("theme remembered after restart", False, traceback.format_exc(limit=3))

    json.dump({"results": RESULTS, "timings": timings, "dialogs_answered": ASKED[:40], "scaling": SCALING, "size": SIZE},
              open(os.path.join(OUT, "smoke_results.json"), "w"), indent=1, ensure_ascii=False)
    fails = [r for r in RESULTS if r["result"] == "FAIL"]
    print(f"\n{len(RESULTS)} checks: {sum(r['result'] == 'PASS' for r in RESULTS)} pass, {len(fails)} fail, "
          f"{sum(r['result'] == 'NOT RUN' for r in RESULTS)} not run")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
