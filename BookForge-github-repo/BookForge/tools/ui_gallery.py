"""Component gallery (UI redesign, Phase 1): every reusable component of bf_ui_kit in one window, in the dark or light
theme, for review and screenshots. Not part of the app's menus.

    python tools/ui_gallery.py dark|light [SCREENSHOT.png] [--scaling 1.5]
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import tkinter as tk                       # noqa: E402
from tkinter import ttk                    # noqa: E402

import bf_theme as th                      # noqa: E402
import bf_ui_kit as kit                    # noqa: E402


def build(root):
    root.configure(background=th.C["bg.app"])
    outer = ttk.Frame(root, style="Kit.App.TFrame", padding=16)
    outer.pack(fill="both", expand=True)
    ttk.Label(outer, text="BookForge", style="Kit.Title.TLabel").grid(row=0, column=0, sticky="w")
    ttk.Label(outer, text=f"Component gallery · {th.MODE} theme · UI font {th.UI}",
              style="Kit.Hint.TLabel").grid(row=0, column=1, sticky="e")
    st = kit.Stepper(outer, ["Import Book", "Book Details", "Book Structure", "Chapters & Contents", "Page Design",
                             "Book Editor", "Print & Export"], on_select=None)
    st.grid(row=1, column=0, columnspan=2, sticky="we", pady=(10, 10))
    st.done = {0, 1}
    st.current = 2
    left = kit.Card(outer, "Buttons & fields", "Primary, secondary, inputs")
    left.grid(row=2, column=0, sticky="nsew", padx=(0, 8))
    b = left.body
    row = ttk.Frame(b, style="Kit.Plain.TFrame")
    row.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
    kit.primary_button(row, "Continue →").pack(side="left")
    kit.secondary_button(row, "Preview book").pack(side="left", padx=8)
    dis = kit.secondary_button(row, "Disabled")
    dis.state(["disabled"])
    dis.pack(side="left")
    v_text, v_num, v_drop = tk.StringVar(value="The Lantern Keeper"), tk.DoubleVar(value=11.0), tk.StringVar(value="Normal")
    root._keep = [v_text, v_num, v_drop]          # (Tk variables must stay referenced)
    kit.form_label(b, "Title").grid(row=1, column=0, sticky="w", pady=3)
    kit.text_input(b, v_text, 28).grid(row=1, column=1, sticky="we", pady=3)
    kit.form_label(b, "Body size (pt)").grid(row=2, column=0, sticky="w", pady=3)
    kit.numeric_input(b, v_num, 6, 30, 0.5).grid(row=2, column=1, sticky="w", pady=3)
    kit.form_label(b, "Contents spacing").grid(row=3, column=0, sticky="w", pady=3)
    kit.dropdown(b, v_drop, ["Automatic (avoid a nearly empty last page)", "Normal", "Compact"], 28).grid(
        row=3, column=1, sticky="we", pady=3)
    v_off = tk.StringVar(value="Disabled field")
    root._keep.append(v_off)
    off = kit.text_input(b, v_off, 28)
    off.state(["disabled"])
    kit.form_label(b, "Disabled").grid(row=4, column=0, sticky="w", pady=3)
    off.grid(row=4, column=1, sticky="we", pady=3)
    vm = kit.ValidationMessage(b)
    vm.grid(row=5, column=1, sticky="w")
    vm.show("Type a number between 0 and 500.", "error")
    hrow = ttk.Frame(b, style="Kit.Plain.TFrame")
    hrow.grid(row=6, column=0, columnspan=2, sticky="w", pady=(6, 0))
    kit.hint(hrow, "Help is opened by click or keyboard:").pack(side="left")
    kit.HelpTip(hrow, "Inside = the side you see while folding.").pack(side="left", padx=4)

    right = kit.Card(outer, "Choices & sections")
    right.grid(row=2, column=1, sticky="nsew")
    r = right.body
    vb1, vb2, vr, vt1, vt2 = (tk.BooleanVar(value=True), tk.BooleanVar(value=False), tk.StringVar(value="file"),
                              tk.BooleanVar(value=True), tk.BooleanVar(value=False))
    root._keep += [vb1, vb2, vr, vt1, vt2]
    kit.checkbox(r, "Remove Gutenberg / Standard Ebooks / AO3 boilerplate", vb1).grid(row=0, column=0, sticky="w")
    kit.checkbox(r, "Drop empty chapters", vb2).grid(row=1, column=0, sticky="w")
    kit.radio(r, "A file (EPUB, PDF, Word .docx, TXT, Markdown, HTML)", vr, "file").grid(row=2, column=0, sticky="w")
    kit.radio(r, "Text I paste or type below", vr, "paste").grid(row=3, column=0, sticky="w")
    kit.toggle(r, "Title page", vt1).grid(row=4, column=0, sticky="w", pady=(6, 0))
    kit.toggle(r, "Print “THE END” after the last chapter", vt2).grid(row=5, column=0, sticky="w")
    sec = kit.Section(r, "Advanced: page placement", open=True, badge="2 changed")
    sec.grid(row=6, column=0, sticky="we", pady=(8, 0))
    kit.form_label(sec.body, "Fore-edge margin (pt)").grid(row=0, column=0, sticky="w")
    v_fore = tk.DoubleVar(value=18.0)
    root._keep.append(v_fore)
    kit.numeric_input(sec.body, v_fore, 0, 10000).grid(row=0, column=1, sticky="w", padx=6)
    kit.Section(r, "Advanced: marks", open=False).grid(row=7, column=0, sticky="we", pady=(4, 0))

    msgs = ttk.Frame(outer, style="Kit.App.TFrame")
    msgs.grid(row=3, column=0, columnspan=2, sticky="we", pady=(10, 0))
    for i, (kind, text) in enumerate((("info", "BookForge reads your file, finds chapters and pictures."),
                                      ("warning", "2 blank pages are added to complete the last signature."),
                                      ("error", "That file is the book's source, so it can't be replaced."),
                                      ("success", "Printing files made."))):
        kit.InfoPanel(msgs, text, kind, wrap=230).grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 8, 0))
        msgs.columnconfigure(i, weight=1)
    empty = kit.Card(outer)
    empty.grid(row=4, column=0, columnspan=2, sticky="we", pady=(10, 0))
    kit.EmptyState(empty.body, "This page is empty", "Add a dedication, or leave it blank: a dedication with no text "
                   "is not printed.", "Start writing", lambda: None).pack()
    outer.columnconfigure(0, weight=1)
    outer.columnconfigure(1, weight=1)
    return root


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "dark"
    shot = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else None
    root = tk.Tk()
    if "--scaling" in sys.argv:
        root.tk.call("tk", "scaling", 96 * float(sys.argv[sys.argv.index("--scaling") + 1]) / 72)
    th.set_mode(mode == "dark")
    th.apply(root)
    root.title("BookForge component gallery")
    build(root)
    root.geometry("1200x860")
    root.update()
    if shot:
        root.after(300, lambda: (subprocess.run(["import", "-window", root.wm_frame(), shot], check=False), root.destroy()))
        root.mainloop()
    else:
        root.mainloop()


if __name__ == "__main__":
    main()
