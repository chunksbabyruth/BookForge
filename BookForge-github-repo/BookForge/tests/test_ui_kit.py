"""UI redesign Phase 1: the reusable components (bf_ui_kit) behave like the widgets they are - in both themes and when
scaled. Buttons call their command, toggles and check boxes set their variable (mouse or Space), dropdowns store the
English value while showing the interface language, sections open and close without losing their contents, help opens
by click or keyboard and closes with Escape, dialogs close with Escape and run the default button with Enter.
Run: python tests/test_ui_kit.py   (needs a display; skips without one)"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
TMP = tempfile.mkdtemp(prefix="bf_kit_")
os.environ.update(APPDATA=TMP, HOME=TMP, BOOKFORGE_NO_UPDATE_CHECK="1")
FAILS = []


def check(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg)
    if not ok:
        FAILS.append(msg)


try:
    import tkinter as tk
    from tkinter import ttk
    root = tk.Tk()
except Exception as e:
    print(f"SKIP  no display ({e})\n\n0 failure(s)")
    sys.exit(0)

import bf_i18n          # noqa: E402
import time             # noqa: E402


def give_focus(w):
    """The keyboard focus to w (key presses go to the focused window): after a dialog closes, Windows and macOS may
    activate another program's window, and then refuse it for a moment - try again, bringing the window to the
    front. False if the system never gives it."""
    top = w.winfo_toplevel()
    for _n in range(20):
        top.lift()
        top.attributes("-topmost", True)
        top.update()
        top.attributes("-topmost", False)
        w.focus_force()
        top.update()
        if w.focus_get() is w:
            return True
        time.sleep(0.05)
    return False
import bf_theme as th   # noqa: E402
import bf_ui_kit as kit  # noqa: E402

for mode, scaling in (("dark", None), ("light", None), ("dark", 1.5)):
    if scaling:
        root.tk.call("tk", "scaling", 96 * scaling / 72)
    th.set_mode(mode == "dark")
    th.apply(root)
    tag = f"{mode}{' @' + str(int(scaling * 100)) + '%' if scaling else ''}"
    f = ttk.Frame(root, style="Kit.App.TFrame")
    f.pack()
    hits = []
    b = kit.primary_button(f, "Continue", lambda: hits.append("p"))
    b2 = kit.secondary_button(f, "Preview book", lambda: hits.append("s"))
    b.pack()
    b2.pack()
    root.update()
    b.invoke()
    b2.invoke()
    check(hits == ["p", "s"], f"{tag}: primary and secondary buttons call their command")
    b.state(["disabled"])
    b.invoke()
    check(hits == ["p", "s"] and b.instate(["disabled"]), f"{tag}: a disabled button does nothing")
    v = tk.BooleanVar(value=False)
    t = kit.toggle(f, "Title page", v)
    t.pack()
    root.update()
    t.invoke()
    check(v.get() is True and isinstance(t, ttk.Checkbutton), f"{tag}: toggle is a Checkbutton that sets its variable")
    t.focus_force()
    root.update()
    t.event_generate("<KeyPress-space>")
    t.event_generate("<KeyRelease-space>")
    root.update()
    check(v.get() is False, f"{tag}: Space switches the toggle")
    cv, rv = tk.BooleanVar(), tk.StringVar(value="file")
    c = kit.checkbox(f, "Drop empty chapters", cv)
    r1 = kit.radio(f, "Paste", rv, "paste")
    c.pack()
    r1.pack()
    c.invoke()
    r1.invoke()
    check(cv.get() is True and rv.get() == "paste", f"{tag}: check box and radio option set their variables")
    sv, nv = tk.StringVar(value="abc"), tk.DoubleVar(value=11.0)
    e = kit.text_input(f, sv)
    n = kit.numeric_input(f, nv, 6, 30, 0.5)
    e.pack()
    n.pack()
    root.update()
    check(e.get() == "abc" and float(n.get()) == 11.0, f"{tag}: text and number inputs show their variables")
    n.tk.call("ttk::spinbox::Spin", n._w, 1)          # what the up arrow / Up key does
    check(nv.get() == 11.5, f"{tag}: number input steps by its increment")
    sec = kit.Section(f, "Advanced: marks", open=False)
    sec.pack(fill="x")
    inner = kit.checkbox(sec.body, "Fold lines", tk.BooleanVar(value=True))
    inner.pack()
    root.update()
    check(not sec.is_open and not sec.body.winfo_ismapped(), f"{tag}: a closed section hides its body")
    sec.header.invoke()
    root.update()
    check(sec.is_open and sec.body.winfo_ismapped() and inner.winfo_exists(), f"{tag}: opening shows the same controls")
    sec.set_badge("2 changed")
    check("2 changed" in sec.header.cget("text"), f"{tag}: a section shows its badge")
    tip = kit.HelpTip(f, "Inside = the side you see while folding")
    tip.pack()
    root.update()
    tip.focus_force()
    root.update()
    tip.invoke()
    root.update()
    shown = tip.tip is not None and tip.tip.winfo_exists()
    tip.event_generate("<Escape>")
    root.update()
    check(shown and tip.tip is None, f"{tag}: help opens on click/keyboard and closes with Escape")
    vm = kit.ValidationMessage(f)
    vm.pack()
    for kind in ("error", "warning", "success", "info"):
        vm.show("Message", kind)
        root.update()
        check(ttk.Style(root).lookup(vm.cget("style"), "foreground") == th.C[f"state.{kind}"],
              f"{tag}: {kind} message uses the {kind} colour")
    vm.clear()
    check(vm.cget("text") == "", f"{tag}: a message can be cleared")
    for kind in ("info", "warning", "error", "success"):
        p = kit.InfoPanel(f, "Text", kind)
        p.pack()
    card = kit.Card(f, "Book information", "Shown on the title page")
    card.pack()
    es_hits = []
    es = kit.EmptyState(card.body, "This page is empty", "Nothing yet.", "Start writing", lambda: es_hits.append(1))
    es.pack()
    es.action.invoke()
    check(es_hits == [1], f"{tag}: the empty state's action is a real button")
    d = kit.Dialog(root, "Test dialog", modal=False)
    done = []
    d.add_button("Cancel", d.cancel)
    d.add_button("OK", lambda: (done.append("ok"), d.destroy()), primary=True, default=True)
    root.update()
    d.focus_force()
    root.update()
    d.event_generate("<Return>")
    root.update()
    check(done == ["ok"] and not d.winfo_exists(), f"{tag}: Enter runs the dialog's default button")
    d2 = kit.Dialog(root, "Test dialog 2", modal=False)
    root.update()
    d2.focus_force()
    root.update()
    d2.event_generate("<Escape>")
    root.update()
    check(not d2.winfo_exists(), f"{tag}: Escape closes a dialog")
    picked = []
    stp = kit.Stepper(f, ["Import Book", "Book Details", "Book Structure"], picked.append)
    stp.pack(fill="x")
    root.update()
    stp.select(2)
    check(stp.current == 2 and 0 in stp.done and picked == [2], f"{tag}: stepper selects a stage and marks the visited one")
    if give_focus(stp):
        stp.event_generate("<Left>")
        root.update()
        check(stp.current == 1, f"{tag}: Left arrow moves to the previous stage")
    else:
        print(f"SKIP  {tag}: Left arrow moves to the previous stage - the system didn't give this window the "
              "keyboard focus again after the dialog closed, so no key can be pressed in it (GitHub's Windows and "
              "macOS machines)")
    f.destroy()

# dropdown: shows the interface language, stores English (the contract of App.combo)
th.set_mode(True)
th.apply(root)
bf_i18n.set_language("es")
var = tk.StringVar(value="Normal")
cb = kit.dropdown(root, var, ["Automatic (avoid a nearly empty last page)", "Normal", "Compact"])
cb.pack()
root.update()
shown = cb.get()
cb.current(2)
cb.event_generate("<<ComboboxSelected>>")
root.update()
check(var.get() == "Compact", "dropdown stores the English value")
check(shown != "Normal" or bf_i18n.T("Normal") == "Normal", f"dropdown shows the interface language ({shown!r})")
bf_i18n.set_language("en")
print(f"\n{len(FAILS)} failure(s)")
root.destroy()
sys.exit(1 if FAILS else 0)
