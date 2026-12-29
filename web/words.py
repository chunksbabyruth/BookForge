"""The page's own words: which of them BookForge's interface translations already have, and which only the page uses (web/lang/own.json).

    python web/words.py            lists the words that have no translation"""
import ast
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(os.path.dirname(HERE), "BookForge-github-repo", "BookForge")
sys.path.insert(0, APP)
STR = r'"((?:[^"\\]|\\.)*)"'


def js(name):
    with open(os.path.join(HERE, "src", name), encoding="utf-8") as f:
        return f.read()


def said():
    """Every English text the page's scripts can show (each once, in order)."""
    out = {}

    def add(t):
        t = json.loads('"' + t + '"')
        if re.search(r"[A-Za-z]{2}", t) and not re.fullmatch(r"[a-z0-9_.,#:\-]+|[a-z_]*\{number.*|OK|use strict", t):
            out.setdefault(t)
    for n in ("app.js", "editor.js", "extras.js", "designer.js"):
        code = js(n)
        for m in re.finditer(r"\bT\(", code):                       # T("..."), T(a ? "..." : "...")
            depth, i, q = 1, m.end(), ""
            while depth and i < len(code):
                c = code[i]
                if q:
                    if c == "\\":
                        i += 1
                    elif c == q:
                        q = ""
                elif c in "\"'`":
                    q = c
                elif c in "([{":
                    depth += 1
                elif c in ")]}":
                    depth -= 1
                i += 1
            for s in re.findall(STR, code[m.end():i - 1]):
                add(s)
        for pat in (r'\btb\("\w+", (?:[^"]|"[^"]*")*?, ' + STR, r'\bsel\("\w+", ' + STR, r'\bb\("\w+", (?:"[^"]*", )?' + STR, r'(?:num|sl|ck|col)\("\w+", ' + STR):
            for s in re.findall(pat, code):
                add(s if isinstance(s, str) else s[-1])
        for block in re.findall(r"(?:const|let) (?:ABOUT|designWords|LEVELS|DESIGN_NAMES|KINDS|NAMES) = \{.*?\n?\};", code, re.S) + re.findall(r"overBox\(.*", code) + re.findall(r"askOver\(\[.*?\]", code) + re.findall(r"function lines\(it\).*", code):
            for s in re.findall(STR, block):
                add(s)
    code = js("steps.js")
    for s in re.findall(STR, code):
        add(s)
    for s in re.findall(STR, js("worker.js")):
        if " " in s and "import" not in s and "<" not in s:
            add(s)
    with open(os.path.join(HERE, "src", "web_engine.py"), encoding="utf-8") as f:
        for x in ast.walk(ast.parse(f.read())):
            if isinstance(x, ast.Call) and getattr(x.func, "id", "") in ("T", "say", "N_") and x.args and isinstance(x.args[0], ast.Constant) and isinstance(x.args[0].value, str):
                add(json.dumps(x.args[0].value)[1:-1])
    return list(out)


def known():
    from locales import en
    return set(en.STRINGS.values()) | set(en.TEMPLATES.values())


def own():
    """The texts only the page has."""
    k = known()
    return [t for t in said() if t not in k]


if __name__ == "__main__":
    l = own()
    print(len(said()), "texts,", len(l), "only here")
    for t in l:
        print(json.dumps(t, ensure_ascii=False))
