"""Check that a PyInstaller-built BookForge contains every Python module the app needs at run time.

usage: python tools/check_packaged_modules.py PATH_TO_PACKAGED_EXECUTABLE

The modules are looked up inside the executable's own archive (the same place the frozen app imports them
from), so this catches modules PyInstaller silently left out, such as PIL._tkinter_finder, without which
the preview window opens empty on macOS and Linux.
"""
import os
import sys
import tempfile

REQUIRED = [
    # BookForge itself
    "bf_build", "bf_core", "bf_edit", "bf_export", "bf_fonts", "bf_impose", "bf_pdf", "bf_theme",
    "bf_pictures", "bf_pdfin", "bf_keepfmt", "bf_update", "bf_placement", "bf_matter", "bf_folio",
    "bf_emoji", "bf_i18n", "bf_script", "bf_ocr",
    # the UI redesign: design tokens, components (Phase 1) and the window shell (redesign)
    "bf_ui_tokens", "bf_ui_kit", "bf_ui_shell",
    # the help: bookbinding terms, the ? explanations, the Help window (UI Phase 10)
    "bf_help",
    # your own colours: the Custom appearance and the Customize colours window (2.1.0)
    "bf_colors", "bf_ui_colors", "bf_design", "bf_ui_design",
    # (2.6.0) Book flow, Forgemaster and its spelling check
    "bf_flow", "bf_ui_flow", "bf_forge", "bf_ui_forge", "bf_spell",
    # the interface languages (2.0)
    "locales", "locales.en", "locales.zh_Hans", "locales.es", "locales.hi", "locales.pt", "locales.bn",
    "locales.ru", "locales.ja", "locales.pa_Arab_PK", "locales.tr", "locales.vi",
    # PDF reading and the update check (secure connections in the packaged app)
    "pypdfium2.raw", "certifi", "urllib.request", "ssl", "webbrowser",
    # window, preview and the link between Pillow and Tk
    "tkinter", "tkinter.ttk", "tkinter.filedialog", "tkinter.messagebox", "tkinter.colorchooser",
    "PIL.Image", "PIL.ImageTk", "PIL._tkinter_finder", "pypdfium2",
    # typesetting, imposition and exports
    "reportlab.platypus", "reportlab.pdfbase.ttfonts", "pypdf", "bs4", "docx", "pyphen",
    "fontTools.ttLib", "fontTools.varLib.instancer",
    # shaping (Hindi, Bengali, Arabic...) and right-to-left order in the PDF (2.0, Phase 9)
    "uharfbuzz", "bidi.algorithm",
    # dropping a file on the Import Book step (UI Phase 3); its tkdnd library is checked below
    "tkinterdnd2", "tkinterdnd2.TkinterDnD",
]


def tkdnd_files(exe, toc_names):
    """The tkdnd library (drag and drop) that tkinterdnd2's PyInstaller hook bundles: in the folder next to the
    executable (--onedir; on macOS in the app's Resources / Frameworks) or inside a --onefile executable."""
    names = [n.replace("\\", "/") for n in toc_names]
    found = [n.split("tkinterdnd2/tkdnd/")[1].split("/")[0] for n in names if "tkinterdnd2/tkdnd/" in n]
    base = os.path.dirname(os.path.abspath(exe))
    for root in (base, os.path.join(base, "_internal"), os.path.join(base, "..", "Resources"),
                 os.path.join(base, "..", "Frameworks")):
        d = os.path.join(root, "tkinterdnd2", "tkdnd")
        if os.path.isdir(d):
            found += [f for f in os.listdir(d) if os.path.isdir(os.path.join(d, f))]
    return sorted(set(f for f in found if f))


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    from PyInstaller.archive.readers import CArchiveReader, ZlibArchiveReader
    exe = sys.argv[1]
    candidates = [exe]
    # some PyInstaller versions keep the archive next to the executable instead of inside it (.pkg)
    for root in (os.path.dirname(exe), os.path.join(os.path.dirname(exe), "..", "Frameworks"),
                 os.path.join(os.path.dirname(exe), "..", "Resources")):
        if os.path.isdir(root):
            candidates += [os.path.join(root, f) for f in os.listdir(root) if f.endswith(".pkg")]
    arch, pyz_name = None, None
    for c in candidates:
        try:
            a = CArchiveReader(c)
        except Exception:                 # noqa: BLE001 - not an archive, try the next place
            continue
        name = next((n for n in a.toc if n.endswith("PYZ.pyz") or n.endswith(".pyz")), None)
        if name:
            arch, pyz_name = a, name
            break
    if pyz_name is None:
        raise SystemExit(f"FAIL: no Python archive found inside {exe}")
    with tempfile.TemporaryDirectory() as tmp:
        pyz = os.path.join(tmp, "PYZ.pyz")
        with open(pyz, "wb") as f:
            f.write(arch.extract(pyz_name))
        modules = set(ZlibArchiveReader(pyz).toc)
    missing = [m for m in REQUIRED if m not in modules]
    if missing:
        raise SystemExit("FAIL: modules missing from the packaged app: " + ", ".join(missing))
    print(f"PASS: all {len(REQUIRED)} required modules are inside the packaged app ({len(modules)} modules in total)")
    dnd = tkdnd_files(exe, list(arch.toc))
    if not dnd:
        raise SystemExit("FAIL: the tkdnd library (dropping files on the Import Book step) is missing from the "
                         "packaged app - is tkinterdnd2 installed where PyInstaller ran?")
    print(f"PASS: the drag-and-drop library (tkdnd) is inside the packaged app ({', '.join(dnd)})")
    if not data_file(exe, list(arch.toc), "dictionaries/en_words.txt.gz"):
        raise SystemExit("FAIL: the English word list (Forgemaster's spelling check) is missing from the packaged app "
                         "- was it built with --add-data for the dictionaries folder?")
    print("PASS: the English word list (dictionaries/en_words.txt.gz) is inside the packaged app")


def data_file(exe, toc_names, rel):
    """(2.6.0) A data file added with --add-data: inside a --onefile executable, or in the folder next to it
    (--onedir; on macOS in the app's Resources / Frameworks)."""
    if rel in [n.replace("\\", "/") for n in toc_names]:
        return True
    base = os.path.dirname(os.path.abspath(exe))
    return any(os.path.isfile(os.path.join(root, *rel.split("/")))
               for root in (base, os.path.join(base, "_internal"), os.path.join(base, "..", "Resources"),
                            os.path.join(base, "..", "Frameworks")))


if __name__ == "__main__":
    main()
