"""BookForge's interface languages (BF-002 addendum).

How it works
- Every interface text is written in English in the code, as before; the English text is the message, and its
  stable ID is "s" + the first 10 hex digits of its SHA-1 (msg_id). locales/en.py lists them all (made by
  tools/i18n_extract.py from the code), and locales/<language>.py has the translations by ID.
- T("English text") gives the text in the chosen interface language, or the English text when there is no
  translation yet (and notes it as missing: missing() / BOOKFORGE_I18N_DEBUG=1 prints it).
- The interface language is an application preference (preferences.json in BookForge's folder), never part of
  the settings, presets or projects, so opening a book or project never changes it. English is the default.
- Setting values stay English inside BookForge (settings files, projects): only what is shown is translated.

Status: every locale but English is machine-drafted and needs review by a native speaker (see each file's META).
"""
import hashlib
import json
import os
import sys

from locales import en as _en_mod
from locales import zh_Hans, es, hi, pt, bn, ru, ja, pa_Arab_PK, tr, vi

# (tag, name in that language, module)
UI_LANGUAGES = (("en", "English", _en_mod), ("zh-Hans", "简体中文", zh_Hans),
                ("es", "Español", es), ("hi", "हिन्दी", hi),
                ("pt", "Português (Brasil)", pt), ("bn", "বাংলা", bn),
                ("ru", "Русский", ru), ("ja", "日本語", ja),
                ("pa-Arab-PK", "پنجابی (شاہمکھی)",
                 pa_Arab_PK),
                ("tr", "Türkçe", tr), ("vi", "Tiếng Việt", vi))
CODES = tuple(c for c, _n, _m in UI_LANGUAGES)
RTL = {"pa-Arab-PK"}                 # written right to left
_MODULES = {c: m for c, _n, m in UI_LANGUAGES}
_lang = "en"
_strings = {}
_missing = set()
_unlisted = set()
_known = None
DEBUG = os.environ.get("BOOKFORGE_I18N_DEBUG") == "1"


def msg_id(text):
    """The stable ID of an English interface text."""
    return "s" + hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]


def english():
    """{ID: English text} of every interface text listed in locales/en.py."""
    return dict(_en_mod.STRINGS)


def catalog(code):
    """{ID: translation} of a language (English: the English texts)."""
    return dict(getattr(_MODULES.get(code), "STRINGS", {}) or {})


def meta(code):
    return dict(getattr(_MODULES.get(code), "META", {}) or {})


def language():
    return _lang


def name_of(code):
    return next((n for c, n, _m in UI_LANGUAGES if c == code), code)


def is_rtl(code=None):
    return (code or _lang) in RTL


_templates_tr = {}
_missing_t = set()


def set_language(code):
    """Use this interface language from now on (an unknown one = English)."""
    global _lang, _strings, _templates_tr
    _lang = code if code in _MODULES else "en"
    _strings = {} if _lang == "en" else catalog(_lang)
    _templates_tr = {} if _lang == "en" else dict(getattr(_MODULES[_lang], "TEMPLATES", {}) or {})
    _missing.clear()
    _missing_t.clear()
    _unlisted.clear()
    _cache.clear()
    return _lang


_cache = {}
_tmpl = None


def _templates():
    """[(compiled English pattern, ID, literal length)] of the texts made while BookForge runs (locales/en.py
    TEMPLATES: "Found {0} chapters..."), most specific first."""
    global _tmpl
    if _tmpl is None:
        import re
        import string
        out = []
        for key, tpl in getattr(_en_mod, "TEMPLATES", {}).items():
            parts, lit, chars = [], 0, 0
            try:
                for literal, field, _spec, _conv in string.Formatter().parse(tpl):
                    parts.append(re.escape(literal))
                    lit += sum(c.isalpha() for c in literal)
                    chars += len(literal)
                    if field is not None:
                        parts.append("(.*?)")
            except ValueError:
                continue
            if lit >= 2:
                out.append((re.compile("".join(parts) + r"\Z", re.S), key, lit, chars))
        # most specific first: the most letters, then the most fixed characters ("You have BookForge {0}. {1}"
        # before "You have BookForge {0}.", which would otherwise take the whole message as its value)
        out.sort(key=lambda x: (-x[2], -x[3]))
        _tmpl = out
    return _tmpl


def _from_template(text, depth):
    """A text made while running ("Found 12 chapters...") in the interface language, from its template and its
    values (each value translated too: a value can be a text of its own), or None."""
    if len(text) > 4000:
        return None
    for rx, key, _lit, _chars in _templates():
        m = rx.match(text)
        if not m:
            continue
        tr = _templates_tr.get(key)
        if not tr:
            if key not in _missing_t:
                _missing_t.add(key)
                _missing.add(getattr(_en_mod, "TEMPLATES", {}).get(key, text))
            return None
        vals = [(_T(v, depth + 1) if depth < 3 and v and any(c.isalpha() for c in v) else v) for v in m.groups()]
        try:
            return tr.format(*vals)
        except (IndexError, KeyError, ValueError):
            return None
    return None


# How a list is written in each language (Phase 9): Chinese and Japanese list with 、 and ；, Shahmukhi with ، and ؛
SEPARATORS = {"zh-Hans": {", ": "\u3001", "; ": "\uff1b"}, "ja": {", ": "\u3001", "; ": "\uff1b"},
              "pa-Arab-PK": {", ": "\u060c ", "; ": "\u061b "}}


def list_join(items, sep=", "):
    """Items (already in the interface language) joined the way the interface language writes a list."""
    return SEPARATORS.get(_lang, {}).get(sep, sep).join(items)


def T(text):
    """text (English) in the interface language; English when it has no translation (noted as missing)."""
    if _lang == "en" or not isinstance(text, str) or not text:
        return text
    return _T(text, 0)


def T_lines(text):
    """A text of several lines (a printing note: a first line, then indented lines), each line translated on its
    own (keeping its indent), so a note made of whole lines is translated whole."""
    if _lang == "en" or not isinstance(text, str) or "\n" not in text:
        return T(text)
    out = []
    for line in text.split("\n"):
        body = line.lstrip(" ")
        out.append(line[:len(line) - len(body)] + (T(body) if body else ""))
    return "\n".join(out)


def _pieces(text, depth):
    """A text made of whole pieces that each have a translation, or None: paragraphs (a message with a paragraph
    added), and in a value: clauses with "; " or items with ", " between them (a list of facts in a note), or
    "name: reason" (a file name, then why). Only when every piece with letters is translated, so nothing else is
    cut into pieces."""
    seps = ("\n\n", "; ", ", ") if depth else ("\n\n",)
    for sep in seps:
        if sep not in text:
            continue
        parts = text.split(sep)
        tr = [_T(x, depth + 1) for x in parts]
        if all(a != b or not any(c.isalpha() for c in a) for a, b in zip(parts, tr)):
            return SEPARATORS.get(_lang, {}).get(sep, sep).join(tr)
    if depth and ": " in text:
        head, tail = text.split(": ", 1)
        if len(head) <= 80 and "\n" not in head:
            tr = _T(tail, depth + 1)
            if tr != tail:
                return head + ": " + tr
    return None


def N_(text):
    """text unchanged: marks a text for the translation catalog where it is made (it is translated where it is
    shown, by T)."""
    return text


def _T(text, depth):
    global _known
    if text in _cache:
        return _cache[text]
    key = msg_id(text)
    out = _strings.get(key)
    if out:
        _cache[text] = out
        return out
    if _known is None:
        _known = set(_en_mod.STRINGS)
    if key not in _known and any(c.isalpha() for c in text):
        out = _from_template(text, depth)
        if out is None and depth < 4 and len(text) <= 4000:
            out = _pieces(text, depth)
        if out is not None:
            if len(_cache) < 20000:
                _cache[text] = out
            return out
    if key in _known:                     # an interface text with no translation yet
        if text not in _missing:
            _missing.add(text)
            if DEBUG:
                print(f"[i18n {_lang}] missing: {text[:80]!r}", file=sys.stderr)
    elif len(_unlisted) < 5000:
        _unlisted.add(text)               # (a font name, a file name, or a text made while running)
    return text


def has(text):
    """Whether an English text has a translation in the interface language."""
    return _lang == "en" or bool(_strings.get(msg_id(text)))


def missing():
    """The interface texts (listed in locales/en.py) shown since the language was chosen that have no
    translation yet - shown in English."""
    return sorted(_missing)


def unlisted():
    """Texts shown since the language was chosen that aren't listed interface texts (names, numbers, texts made
    while running): left as they are."""
    return sorted(_unlisted)


def coverage(code):
    """(translated, total) of the texts in locales/en.py (fixed texts and texts made while running)."""
    en = english()
    tp = dict(getattr(_en_mod, "TEMPLATES", {}) or {})
    if code == "en":
        return len(en) + len(tp), len(en) + len(tp)
    cat = catalog(code)
    tt = dict(getattr(_MODULES.get(code), "TEMPLATES", {}) or {})
    return sum(1 for k in en if cat.get(k)) + sum(1 for k in tp if tt.get(k)), len(en) + len(tp)


# ---------------------------------------------------------------------- the help
def help_blocks(text):
    """The help split into its paragraphs (each one translated on its own; see locales/en.py)."""
    import re
    blocks, cur = [], []
    for line in text.split("\n"):
        starts = bool(re.match(r"^(\d+\. [A-Z]|- |[A-Z][A-Z0-9 &/,'()-]{3,}$)", line)) or not line.strip()
        if starts and cur:
            blocks.append("\n".join(cur))
            cur = []
        if line.strip():
            cur.append(line)
    if cur:
        blocks.append("\n".join(cur))
    return blocks


def help_text(text):
    """The help in the interface language: each paragraph translated, or in English when it isn't yet."""
    if _lang == "en":
        return text
    out = []
    for b in help_blocks(text):
        tr = T(b)
        head = "\n" not in b and b.isupper()
        out.append(("\n" if head else "") + tr)
    return "\n\n".join(out)


# ---------------------------------------------------------------------- every Tk widget, dialog and menu
def install_tk_hooks():
    """Texts given to Tk - labels, buttons, frames, tick boxes, menus, table headings, tabs, window titles,
    drawn texts, file dialogs - go through T, wherever and whenever they are made or changed. In English T gives
    every text back unchanged, so nothing changes. Combobox choices are not touched here: BookForge's own
    dropdowns translate what they show and keep the setting's English value (BookForge.App.combo)."""
    import tkinter as tk
    from tkinter import ttk, filedialog
    if getattr(tk, "_bf_i18n_hooks", False):
        return
    tk._bf_i18n_hooks = True

    def fix(d, keys=("text",)):
        if isinstance(d, dict):
            for k in keys:
                if isinstance(d.get(k), str):
                    d[k] = T(d[k])
                elif isinstance(d.get("-" + k), str):
                    d["-" + k] = T(d["-" + k])
        return d

    base_init = tk.BaseWidget.__init__

    def init(self, master, widgetName, cnf={}, kw={}, extra=()):
        if _lang != "en":
            cnf, kw = fix(dict(cnf) if cnf else {}), fix(dict(kw) if kw else {})
        base_init(self, master, widgetName, cnf, kw, extra)
    tk.BaseWidget.__init__ = init

    conf = tk.Misc.configure

    def configure(self, cnf=None, **kw):
        if _lang != "en":
            fix(kw)
            if isinstance(cnf, dict):
                cnf = fix(dict(cnf))
        return conf(self, cnf, **kw)
    tk.Misc.configure = tk.Misc.config = configure
    setitem = tk.Misc.__setitem__

    def __setitem__(self, key, value):
        if _lang != "en" and key == "text" and isinstance(value, str):
            value = T(value)
        return setitem(self, key, value)
    tk.Misc.__setitem__ = __setitem__

    madd, mconf = tk.Menu.add, tk.Menu.entryconfigure

    def add(self, itemType, cnf={}, **kw):
        if _lang != "en":
            kw = fix(kw, ("label",))
            cnf = fix(dict(cnf), ("label",)) if cnf else cnf
        return madd(self, itemType, cnf, **kw)

    def entryconfigure(self, index, cnf=None, **kw):
        if _lang != "en":
            fix(kw, ("label",))
        return mconf(self, index, cnf, **kw)
    tk.Menu.add = add
    tk.Menu.entryconfigure = tk.Menu.entryconfig = entryconfigure

    head = ttk.Treeview.heading

    def heading(self, column, option=None, **kw):
        if _lang != "en":
            fix(kw)
        return head(self, column, option, **kw)
    ttk.Treeview.heading = heading
    nadd, ntab = ttk.Notebook.add, ttk.Notebook.tab

    def nb_add(self, child, **kw):
        if _lang != "en":
            fix(kw)
        return nadd(self, child, **kw)

    def nb_tab(self, tab_id, option=None, **kw):
        if _lang != "en":
            fix(kw)
        return ntab(self, tab_id, option, **kw)
    ttk.Notebook.add, ttk.Notebook.tab = nb_add, nb_tab
    wtitle = tk.Wm.wm_title

    def wm_title(self, string=None):
        return wtitle(self, T(string) if _lang != "en" and isinstance(string, str) else string)
    tk.Wm.wm_title = tk.Wm.title = wm_title
    ctext = tk.Canvas.create_text

    def create_text(self, *args, **kw):
        if _lang != "en":
            fix(kw)
        return ctext(self, *args, **kw)
    tk.Canvas.create_text = create_text
    for name in ("askopenfilename", "askopenfilenames", "asksaveasfilename", "askdirectory", "askopenfile",
                 "asksaveasfile"):
        fn = getattr(filedialog, name, None)
        if fn is None:
            continue

        def wrap(*a, _fn=fn, **kw):
            if _lang != "en":
                if isinstance(kw.get("title"), str):
                    kw["title"] = T(kw["title"])
                if kw.get("filetypes"):
                    kw["filetypes"] = [(T(d), p) if isinstance(d, str) else (d, p) for d, p in kw["filetypes"]]
            return _fn(*a, **kw)
        setattr(filedialog, name, wrap)


# ---------------------------------------------------------------------- the preference (not a setting)
def pref_path(folder):
    return os.path.join(folder, "preferences.json")


def read_pref(folder):
    """The interface language saved in folder/preferences.json ("en" when there is none)."""
    try:
        with open(pref_path(folder), encoding="utf-8") as f:
            code = json.load(f).get("ui_language", "en")
        return code if code in _MODULES else "en"
    except Exception:
        return "en"


def save_pref(folder, code):
    data = {}
    try:
        with open(pref_path(folder), encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        data = {}
    data["ui_language"] = code if code in _MODULES else "en"
    tmp = pref_path(folder) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    os.replace(tmp, pref_path(folder))


# ---------------------------------------------------------------------- widgets
def translate_tree(root):
    """Translate the texts of a window's widgets that were made with English texts (labels, buttons, frames,
    tick boxes, table headings, menus). Each widget remembers its English text, so it can be done again."""
    import tkinter as tk
    if _lang == "en" or getattr(tk, "_bf_i18n_hooks", False):
        return                              # (with the hooks every text is translated when it is set)
    stack = [root]
    while stack:
        w = stack.pop()
        try:
            stack.extend(w.winfo_children())
        except Exception:
            pass
        _translate_widget(w)


def _translate_widget(w):
    import tkinter as tk
    try:
        cls = w.winfo_class()
    except Exception:
        return
    try:
        if cls == "Menu":
            n = w.index("end")
            for i in range(0 if n is None else n + 1):
                try:
                    lab = w.entrycget(i, "label")
                except tk.TclError:
                    continue
                if lab:
                    w.entryconfigure(i, label=T(lab))
            return
        if cls == "Treeview":
            for c in ("#0",) + tuple(w["columns"]):
                txt = w.heading(c, "text")
                if txt:
                    w.heading(c, text=T(txt))
            return
        if "text" in w.keys():
            txt = w.cget("text")
            if isinstance(txt, str) and txt:
                eng = getattr(w, "_bf_en", None) or txt
                w._bf_en = eng
                new = T(eng)
                if new != txt:
                    w.configure(text=new)
                if _lang in RTL and cls in ("TLabel", "Label") and new != eng:
                    try:
                        w.configure(justify="right")
                    except tk.TclError:
                        pass
    except Exception:
        pass


class Choices:
    """A read-only dropdown that shows its choices in the interface language while its variable keeps the English
    value the settings, projects and code use (BF-002). In English it is the plain dropdown, as before.
    set_values() changes the choices later. The translation runs before the dropdown's own "selected" handlers
    (its own bind tag comes first), so they already see the English value in the variable."""
    _n = 0

    def __init__(self, cb, var, values):
        self.cb, self.var, self.disp = cb, var, None
        self.to_val, self.to_disp = {}, {}
        if _lang == "en":
            cb.configure(textvariable=var, values=list(values))
            return
        import tkinter as tk
        self.disp = tk.StringVar(master=cb)
        cb.configure(textvariable=self.disp)
        Choices._n += 1
        tag = f"BFChoice{Choices._n}"
        cb.bind_class(tag, "<<ComboboxSelected>>", self._chosen)
        cb.bindtags((tag,) + tuple(cb.bindtags()))
        self._tid = var.trace_add("write", self._show)
        cb.bind("<Destroy>", self._gone, add="+")
        self.set_values(values)

    def set_values(self, values):
        values = list(values)
        if self.disp is None:
            self.cb.configure(values=values)
            return
        shown = [T(v) for v in values]
        self.to_val, self.to_disp = dict(zip(shown, values)), dict(zip(values, shown))
        self.cb.configure(values=shown)
        self._show()

    def _chosen(self, _e=None):
        self.var.set(self.to_val.get(self.disp.get(), self.disp.get()))

    def _show(self, *_a):
        try:
            v = self.var.get()
            self.disp.set(self.to_disp.get(v, T(v) if isinstance(v, str) else v))
        except Exception:
            pass

    def _gone(self, _e=None):
        try:
            self.var.trace_remove("write", self._tid)
        except Exception:
            pass
