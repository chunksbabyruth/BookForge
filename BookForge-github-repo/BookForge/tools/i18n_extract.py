"""List every interface text of BookForge (English) in locales/en.py, keyed by its stable ID (bf_i18n.msg_id).

Run from the app folder:  python tools/i18n_extract.py          (writes locales/en.py)
                          python tools/i18n_extract.py --check  (exit code 1 when locales/en.py is out of date)

Two kinds of texts:
- STRINGS: fixed texts ("Find chapters again", a help paragraph, a dropdown choice).
- TEMPLATES: texts made while BookForge runs, from f-strings and joined strings, with {0}, {1}... where the values
  go ("Found {0} chapters. Check the list, then click Preview book."). bf_i18n.T recognises the finished text and
  puts the values into the translated template (each value is translated too when it is a text of its own).

Where they are found:
- BookForge.py, bf_placement.py, bf_theme.py (the windows): the texts given to widgets, menus, dialogs and window
  titles (text=, label=, title=, message=), the label / hint arguments of BookForge's control helpers, message
  boxes, the step names (bf_theme.TABS), the chapter-finding choices, status-line texts, log lines, and any other
  sentence passed to a call;
- every module: log lines (log(...)), error messages (raise ...Error("...")), printing notes (notes.append(...)),
  progress texts (report(...)), the texts of the functions that make notes and warnings (*_note, *_problem,
  format_limits ...), texts given to T(...);
- the dropdown choices BookForge's settings use (page and paper sizes, layouts, units ...);
- the help, paragraph by paragraph (bf_i18n.help_blocks).
"""
import ast
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.environ.setdefault("BOOKFORGE_NO_UPDATE_CHECK", "1")
from bf_i18n import msg_id, help_blocks      # noqa: E402

UI_FILES = ("BookForge.py", "bf_placement.py", "bf_theme.py", "bf_ui_shell.py", "bf_help.py", "bf_ui_colors.py",
            "bf_ui_design.py", "bf_ui_flow.py", "bf_ui_forge.py", "bf_ui_pictures.py",
            "bf_ui_exp.py", "bf_ui_exp_chap.py", "bf_ui_exp_check.py", "bf_ui_exp_design.py", "bf_ui_exp_edit.py",
            "bf_ui_exp_looks.py", "bf_ui_exp_print.py", "bf_ui_live.py")
HELPERS = {"lab": [2], "group": [1], "check": [2], "entry": [2], "combo": [2], "spin": [2, 7],
           "_blank_pages_row": [3, 4],
           # the redesigned window (2026-11-18): label-above fields, hints, cards, tags and tiles
           "fentry": [3], "fcombo": [3], "fspin": [3], "hint": [2], "summary_row": [2], "stage_pill": [0],
           "notice": [1, 2], "PagePanel": [4, 5], "ChoiceTile": [1, 2], "Tag": [1], "Pill": [1]}
# where a helper's list of dropdown choices is (those choices are interface texts too)
CHOICES_ARG = {"combo": 4, "fcombo": 5}
KW = {"text", "label", "title", "message", "detail", "desc", "tag", "open_text", "closed_text", "hint"}
MESSAGEBOX = {"showerror", "showinfo", "showwarning", "askyesno", "askokcancel", "askyesnocancel", "askquestion",
              "askretrycancel"}
MESSAGE_CALLS = {"log", "_log", "report", "_start", "_stop", "_book_switched", "T", "warn", "note", "say",
                 "_say", "set_status", "_status", "put_log", "showerror", "showinfo", "showwarning", "askyesno",
                 "askokcancel", "askyesnocancel"}
ERRORS = {"ValueError", "RuntimeError", "OSError", "NothingToPrint", "FileNotFoundError", "Exception",
          "PdfProblem", "OcrProblem", "UpdateError", "ImportError", "TypeError", "OutputCheckFailed"}
NOTE_FUNCS = re.compile(r"(_note|_notes|_problem|_warning|format_limits|_limits|describe\w*|_summary|_report|"
                        r"_hint|_message|_text_for|explain|_update_label|dims_text|paper_label|_instructions|padding_lines|report|"
                        r"digit_files|_to_print|_problems|html_picture|font_file_info|check_pack|picture_label|changes_text|"
                        r"section_off|page_text)$")
# functions whose names look like note functions but make a technical report kept in English (support)
NOT_NOTES = {"font_report"}
# local names / keys that hold a message which is shown later (msg = "...", info["warning"] = f"...")
MSG_VARS = {"msg", "problem", "instead", "so", "fix", "tightened"}
MSG_KEYS = {"warning", "note", "problem"}
# module-level names holding texts that are shown (help texts, labels used in messages)
SHOWN_NAMES = {"EPUB_PROBLEM", "DOCX_PROBLEM", "KIND_PROBLEM", "CUSTOM_SIG_HELP", "WACKY_HELP", "_MARGIN_LABELS", "_OFFSET_LABELS"}
NOT_UI_CALLS = {"compile", "match", "search", "sub", "split", "findall", "finditer", "fullmatch", "join", "get",
                "startswith", "endswith", "replace", "bind", "bind_all", "tag_configure", "tag_add", "tag_remove",
                "tag_names", "style", "configure_style", "S", "var", "open", "path", "exists", "makedirs", "call",
                "after", "encode", "decode", "strftime", "getattr", "setattr", "hasattr", "isinstance", "index",
                "lower", "upper", "strip", "format", "rstrip", "lstrip", "write", "read", "Font", "font",
                "PhotoImage", "registerFont", "ParagraphStyle", "Paragraph", "translate", "normalize", "event_add",
                "tk_call", "eval", "winfo_class", "cget", "keys", "trace_add", "pop", "setdefault", "remove", "nametofont",
                "count", "find", "rfind", "zfill", "add_separator", "grid", "pack", "place", "columnconfigure",
                "rowconfigure", "geometry", "iconbitmap", "iconphoto", "Image", "new", "truetype", "save",
                "listdir", "walk", "isdir", "isfile", "dirname", "basename", "splitext", "abspath", "expanduser",
                "environ", "print", "append_text", "insert_markup"}
TK_NOISE = re.compile(r"^note\{0\}$|^::bf_|display lines$|^[a-z]{2}\|\{|^(insert|end|sel)\b|\.end$|line(end|start)|^\w+_\{\d+\}(_\w+)?$|OFL\.txt|^\{\d+\}\.\w+$")
# a sentence or label written in the windows' code: a capital letter (or a quote / icon), then at least two words
SENTENCE = re.compile(r"^[\s\u2190-\u27bf\u201c\"(]*([A-Z]|\d+ [a-z])[^\n]*?[a-z]{2,}[^\w]+\w")
CODEISH = re.compile(r"[<>{}\[\]=]|\.T[A-Z]|\\[a-z]|^\s*[-\w.]+$|%\(|\b(def|self|lambda|return)\b")
# not texts: font names, key names, colour keys and ttk classes that sit in lists
LIST_NOISE = re.compile(r"^(Segoe UI( Semibold)?|Georgia|Times New Roman|DejaVu Serif|Liberation Serif|Consolas|Up|Down|"
                        r"Home|End|Prior|Next|BackSpace|Delete|Return|[A-Z]{1,6}|T[A-Z][a-z]+)$")
SKIP = {"BookForge", "OK", "\u2014", "TkDefaultFont", "tk::mac::Quit", "scan", "Treeview", "RGB", "NFC", "Segoe UI", "Segoe UI Semibold", "Times New Roman", "Liberation Serif",
        "Courier New", "BookForge log.txt", "R", "Consolas", "Leave",
        "READ ME - printing notes.txt", "Signature files",      # (file names and a setting's start: never shown)
        # (UI Phase 10) the starts of help paragraphs the Help window finds its topics by (bf_help.TOPICS): never shown
        "READING SCANNED PDFS", "COVER PAPER", "PRESETS", "AUTHOR'S NOTES", "GUIDED OR ADVANCED", "PREVIEW BOOK",
        "TEXT IS KEPT WORD FOR WORD", "PICTURES", "THE EXPERIMENTAL LAYOUT",
        # (3.0) font names, folder names, key names and Tk words in the Experimental layout's code: never shown
        "Nimbus Roman", "FreeSerif", "Liberation Sans", "Nimbus Sans", "Helvetica", "Liberation Mono", "Nimbus Mono PS", "Courier",
        "Source Serif 4", "IM Fell English", "Cormorant Garamond", "Playfair Display", "Crimson Pro", "Escape", "Tab", "experimental",
        "exp", "i", "BookForge styles ", "BookForge compare ", "BookForge live ", "BookForge printer test", "BookForge printer test ",
        "BookForge printer test.pdf"}
# settings whose dropdown choices come from these lists
CHOICE_LISTS = (("bf_core", ("PAGE_SIZES", "PAPERS", "PDF_MODES")), ("bf_impose", (
    "LAYOUT_NAMES", "SHEETS", "SIG_FORMATS", "SOURCE_ROT", "SEWING_WHERE", "FOLD_SIDES", "UNITS", "UNIT_CHOICES")),
    ("bf_pdf", ("HYPH_LANGS", "TOC_SPACING", "TOC_LEADERS", "TOC_NUM_POS", "TOC_SAME_ENTRIES")), ("bf_emoji", ("EMOJI_MODES",)), ("bf_folio", ("NUMERALS", "POSITIONS",
                                                                                           "STYLES")),
    ("bf_matter", ("SECTIONS",)), ("bf_edit", ("STYLES", "MATTER_STYLES")), ("bf_pictures", ("ALIGNS", "PLACES", "TYPES", "FADES", "FRAMES")),
    ("bf_impose", ("SCALINGS", "POSITIONS", "UNIT_WORDS")))


def _items(v):
    """The texts in a list / tuple / dict of choices: its strings, the words of its tuples, a dict's keys and
    the words of its values."""
    if isinstance(v, str):
        return [v] if wordy(v) and v[:1].isupper() else []
    out = []
    seq = list(v.values()) if isinstance(v, dict) else list(v) if isinstance(v, (list, tuple)) else []
    if isinstance(v, dict):
        out += [k for k in v if isinstance(k, str) and wordy(k) and k[:1].isupper()]
    for it in seq:
        if isinstance(it, str) and wordy(it) and (it[:1].isupper() or " " in it):
            out.append(it)
        elif isinstance(it, (tuple, list)):
            out += [x for x in it if isinstance(x, str) and x[:1].isupper() and wordy(x)]
    return [x for x in out if any(c.isalpha() for c in x)]


def wordy(s):
    """A sentence or a label someone reads (not a key, a pattern, a style or a file name)."""
    t = s.strip()
    if not t or s in SKIP or not any(c.isalpha() for c in t):
        return False
    if re.search(r"[<>]|^#[0-9A-Fa-f]{3,8}$|\.T[A-Z]|^[\w.-]+\.(py|png|json|txt|pdf|ttf|otf|epub|docx|html)$", t):
        return False
    if " " not in t:
        if "_" in t or "." in t.strip(".") or "/" in t or "\\" in t:
            return False
        if t.islower() and len(t) < 12:
            return False                                 # ("normal", "disabled", "end": Tk words)
    return True


def literal_text(node):
    """(text, is_template, nested nodes) for a string-making expression, or None."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value, False, []
    if isinstance(node, ast.JoinedStr):
        out, nested, n = [], [], 0
        for v in node.values:
            if isinstance(v, ast.Constant):
                out.append(str(v.value).replace("{", "{{").replace("}", "}}"))
            else:
                out.append("{%d}" % n)
                n += 1
                nested.append(v.value)
        return "".join(out), n > 0, nested
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        parts = []

        def flat(x):
            if isinstance(x, ast.BinOp) and isinstance(x.op, ast.Add):
                flat(x.left)
                flat(x.right)
            else:
                parts.append(x)
        flat(node)
        out, nested, n, tmpl = [], [], 0, False
        for x in parts:
            r = literal_text(x)
            if r is not None and not r[1]:
                out.append(r[0].replace("{", "{{").replace("}", "}}"))
            elif r is not None and r[1]:
                # an f-string inside a joined string: its own placeholders, renumbered
                txt = re.sub(r"\{(\d+)\}", lambda m: "{%d}" % (n + int(m.group(1))), r[0])
                n += len(re.findall(r"(?<!\{)\{\d+\}", r[0]))
                out.append(txt)
                nested.extend(r[2])
                tmpl = True
            else:
                out.append("{%d}" % n)
                n += 1
                nested.append(x)
                tmpl = True
        return "".join(out), tmpl, nested
    return None


def extract(folder=HERE):
    strings, templates = {}, {}
    choice_names = set()

    def add(node, where, force=False):
        if node is None:
            return
        if isinstance(node, ast.IfExp):
            add(node.body, where, force)
            add(node.orelse, where, force)
            return
        if isinstance(node, ast.BoolOp):
            for v in node.values:
                add(v, where, force)
            return
        r = literal_text(node)
        if r is None:
            for sub in ast.walk(node):            # strings deeper inside (a list of choices, a call's argument)
                if sub is not node and (isinstance(sub, ast.JoinedStr) or (isinstance(sub, ast.Constant) and
                                                                         isinstance(sub.value, str))) and force and \
                        not isinstance(getattr(sub, "_bf_parent", None), ast.JoinedStr):   # (not a piece of an f-string)
                    add(sub, where, False)
            return
        text, is_t, nested = r
        plain = re.sub(r"\{\d+\}", "", text)
        if re.search(r"<[A-Za-z/!]", text):
            return                                  # (markup made for a file: never a text someone reads)
        if is_t:
            if sum(c.isalpha() for c in plain) >= 2 and not re.search(r"\.T[A-Z]|^(PASS|FAIL|SKIP)\b", text) and \
                    not TK_NOISE.search(text):
                templates.setdefault(text, where)
        elif wordy(text) or (force and text.strip() and any(c.isalpha() for c in text) and text not in SKIP):
            strings.setdefault(text, where)
        for x in nested:
            add(x, where, False)

    files = sorted(f for f in os.listdir(folder) if f.endswith(".py") and (f.startswith("bf_") or f == "BookForge.py")
                   and f != "bf_i18n.py")
    for fn in files:
        src = open(os.path.join(folder, fn), encoding="utf-8").read()
        tree = ast.parse(src)
        ui = fn in UI_FILES
        funcs = []

        class V(ast.NodeVisitor):
            def visit_FunctionDef(self, n):
                funcs.append(n.name)
                self.generic_visit(n)
                funcs.pop()
            visit_AsyncFunctionDef = visit_FunctionDef

            def visit_Return(self, n):
                if funcs and NOTE_FUNCS.search(funcs[-1]) and funcs[-1] not in NOT_NOTES:
                    add(n.value, f"{fn}:{n.lineno}", True)
                self.generic_visit(n)

            def visit_Yield(self, n):
                if funcs and NOTE_FUNCS.search(funcs[-1]) and funcs[-1] not in NOT_NOTES:
                    add(n.value, f"{fn}:{n.lineno}", True)
                self.generic_visit(n)

            def visit_Raise(self, n):
                e = n.exc
                if isinstance(e, ast.Call):
                    name = e.func.id if isinstance(e.func, ast.Name) else getattr(e.func, "attr", "")
                    if name in ERRORS and e.args:
                        add(e.args[0], f"{fn}:{n.lineno}", True)
                self.generic_visit(n)

            def visit_Expr(self, n):
                if isinstance(n.value, ast.Constant):
                    return                          # (a docstring)
                self.generic_visit(n)

            def visit_Constant(self, n):
                if ui and isinstance(n.value, str) and SENTENCE.match(n.value) and wordy(n.value) and \
                        not isinstance(getattr(n, "_bf_parent", None), (ast.BinOp, ast.JoinedStr, ast.Compare)) and \
                        not re.match(r"^(PASS|FAIL|SKIP)\b", n.value):
                    add(n, f"{fn}:{n.lineno}", False)

            def visit_JoinedStr(self, n):
                if ui:
                    r = literal_text(n)
                    plain = re.sub(r"\{\d+\}", " ", r[0]) if r else ""
                    if r and len(re.findall(r"[^\W\d_]{2,}", plain)) >= 2 and not CODEISH.search(plain):
                        add(n, f"{fn}:{n.lineno}", False)
                self.generic_visit(n)

            def visit_List(self, n):
                if ui:                              # labels kept in lists: [("Rename", fn), ("Skip / include", fn)]
                    for e in n.elts:
                        first = e.elts[0] if isinstance(e, ast.Tuple) and e.elts else e
                        if isinstance(first, ast.Constant) and isinstance(first.value, str) and \
                                re.match(r"^[A-Z\u2190-\u27bf]", first.value.strip()) and wordy(first.value) and \
                                not LIST_NOISE.search(first.value):
                            add(first, f"{fn}:{n.lineno}", False)
                self.generic_visit(n)
            visit_Tuple = visit_List

            def visit_AugAssign(self, n):
                if isinstance(n.target, ast.Name) and n.target.id in MSG_VARS:
                    add(n.value, f"{fn}:{n.lineno}", True)
                self.generic_visit(n)

            def visit_Assign(self, n):
                if funcs and NOTE_FUNCS.search(funcs[-1]) and funcs[-1] not in NOT_NOTES:     # a note function: the texts it puts together
                    v = n.value
                    if isinstance(v, (ast.List, ast.Tuple)):
                        add(v, f"{fn}:{n.lineno}", True)
                    elif isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute) and v.func.attr == "get" and \
                            isinstance(v.func.value, ast.Dict):       # {"page": "on its own page", ...}.get(...)
                        add(v.func.value, f"{fn}:{n.lineno}", True)
                    elif isinstance(v, (ast.Constant, ast.JoinedStr, ast.BinOp, ast.IfExp, ast.BoolOp)):
                        add(v, f"{fn}:{n.lineno}", False)
                for t in n.targets:
                    if (isinstance(t, ast.Name) and (t.id in MSG_VARS or (not funcs and t.id in SHOWN_NAMES))) or \
                            (isinstance(t, ast.Subscript) and isinstance(t.slice, ast.Constant) and
                             t.slice.value in MSG_KEYS):
                        add(n.value, f"{fn}:{n.lineno}", True)
                        break
                if ui and any(isinstance(t, ast.Name) and t.id in ("TABS", "SPLIT_LABELS") for t in n.targets):
                    for e in getattr(n.value, "elts", []):
                        if isinstance(e, ast.Tuple) and len(e.elts) >= 2:
                            add(e.elts[1], f"{fn}:{n.lineno}", True)
                self.generic_visit(n)

            def visit_Call(self, n):
                f = n.func
                name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""
                where = f"{fn}:{n.lineno}"
                owner = (f.value.id if isinstance(f.value, ast.Name) else f.value.attr
                         if isinstance(f.value, ast.Attribute) else "") if isinstance(f, ast.Attribute) else ""
                in_note = bool(funcs) and bool(NOTE_FUNCS.search(funcs[-1])) and funcs[-1] not in NOT_NOTES
                if name in MESSAGE_CALLS or name.endswith("log") or (name == "append" and (
                        owner in ("notes", "warnings", "problems", "lines") or (in_note and owner in ("out", "bits")))):
                    for a in n.args[:2]:
                        add(a, where, True)
                    for k in n.keywords:
                        if k.arg in ("text", "detail", "message", "title"):
                            add(k.value, where, True)
                if name == "note_once" and len(n.args) > 1:      # a note for the log / printing notes
                    add(n.args[1], where, True)
                if name == "N_" and n.args:                     # marked for the catalog (bf_i18n.N_)
                    add(n.args[0], where, True)
                if name == "parse_points" and len(n.args) > 1:   # its label starts its messages
                    add(n.args[1], where, True)
                if ui:
                    for k in n.keywords:
                        if k.arg in KW:
                            add(k.value, where, True)
                    if name in HELPERS:
                        for i in HELPERS[name]:
                            if i < len(n.args):
                                add(n.args[i], where, True)
                        ci = CHOICES_ARG.get(name, 99)
                        if name in CHOICES_ARG and len(n.args) > ci and isinstance(n.args[ci], (ast.List, ast.Tuple)):
                            for e in n.args[ci].elts:
                                add(e, where, True)
                                if isinstance(e, ast.Attribute) and e.attr.isupper():
                                    choice_names.add(e.attr)
                                elif isinstance(e, ast.Name) and e.id.isupper():
                                    choice_names.add(e.id)
                        elif name in CHOICES_ARG and len(n.args) > ci:
                            for sub in ast.walk(n.args[ci]):
                                if isinstance(sub, ast.Name) and sub.id.isupper():
                                    choice_names.add(sub.id)
                                elif isinstance(sub, ast.Attribute) and sub.attr.isupper():
                                    choice_names.add(sub.attr)
                    if name not in NOT_UI_CALLS and name not in HELPERS:
                        for a in n.args:
                            if isinstance(a, (ast.Constant, ast.JoinedStr, ast.BinOp)):
                                add(a, where, False)
                self.generic_visit(n)
        for parent in ast.walk(tree):
            for child in ast.iter_child_nodes(parent):
                child._bf_parent = parent
        V().visit(tree)
        if fn == "BookForge.py":
            m = re.search(r'^HELP = """(.*?)"""', src, re.S | re.M)
            if m:
                for b in help_blocks(m.group(1)):
                    strings.setdefault(b, "BookForge.py:HELP")
    import importlib
    extra = tuple(sorted(choice_names))
    for mod in ("bf_core", "bf_impose", "bf_pdf", "bf_folio", "bf_emoji", "bf_fonts", "bf_pictures", "bf_matter"):
        try:
            m = importlib.import_module(mod)
        except Exception:
            continue
        for nm in extra:
            for it in _items(getattr(m, nm, None)):
                strings.setdefault(it, f"{mod}.py:{nm}")
    for mod, names in CHOICE_LISTS:
        try:
            m = importlib.import_module(mod)
        except Exception:
            continue
        for nm in names:
            v = getattr(m, nm, None)
            items = [x for x in v.values() if isinstance(x, str) and x.isalpha() and len(x) > 2] \
                if nm == "UNIT_WORDS" and isinstance(v, dict) else _items(v)
            for it in items:
                strings.setdefault(it, f"{mod}.py:{nm}")
    for t in list(templates):
        if t in strings:
            del templates[t]
    return strings, templates


def render(strings, templates):
    def sort(d):
        return sorted(d.items(), key=lambda kv: (kv[1].split(":")[0], kv[1].split(":")[1].isdigit(),
                                                 int(kv[1].split(":")[1]) if kv[1].split(":")[1].isdigit() else 0))
    lines = ['"""BookForge interface texts in English - the source for every translation (made by '
             'tools/i18n_extract.py; do not edit by hand). STRINGS: fixed texts; TEMPLATES: texts made while '
             'BookForge runs, with {0}, {1}... where the values go ({{ and }} are a plain { and })."""', "",
             'META = {"language": "English", "tag": "en", "status": "source"}', "", "STRINGS = {"]
    for s, where in sort(strings):
        lines.append(f"    {msg_id(s)!r}: {s!r},  # {where}")
    lines.append("}")
    lines.append("")
    lines.append("TEMPLATES = {")
    for s, where in sort(templates):
        lines.append(f"    {msg_id(s)!r}: {s!r},  # {where}")
    lines.append("}")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    strings, templates = extract()
    out = render(strings, templates)
    path = os.path.join(HERE, "locales", "en.py")
    if "--check" in sys.argv:          # (the texts and their IDs; the line numbers in the comments may move)
        def pairs(src):
            return sorted(re.findall(r"^    '(s[0-9a-f]{10})': (.*?),  # ", src, re.M))
        old = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
        sys.exit(0 if pairs(old) == pairs(out) else 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(out)
    print(f"{len(strings)} fixed texts and {len(templates)} texts made while running written to locales/en.py "
          f"({sum(len(s) for s in strings) + sum(len(s) for s in templates)} characters).")
