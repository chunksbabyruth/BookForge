"""Forgemaster's spelling check (BookForge 2.6.0, Robert asked): the words of an English book that aren't in BookForge's
English word list (dictionaries/en_words.txt.gz, made from the English Speller Database - see dictionaries/README.txt).

It only lists them, with how often and where each is; it never changes the text. To keep the list short and useful it
looks at words written in small letters only (a capitalised word is usually a name, or begins a sentence), skips words
with digits and words of one or two letters, reads "keeper's" as "keeper", and checks each part of a hyphenated word.
Words you say are right are kept: the book's own (book.forge["words"]) and yours for every book (ui.json).

    unknown_words(book, ok=())   -> {word: {"count", "where": [(chapter number, chapter title, snippet)]}}
    available(lang)              -> whether there is a word list for the language
"""
import gzip
import os
import re
import sys

import bf_core

LISTS = {"en": "en_words.txt.gz"}
# Old and poetic forms the word list doesn't have (public-domain books have them often); BookForge's own.
EXTRA = {"en": ("thee thou thy thine ye hath doth dost didst hast hadst shalt wilt canst couldst wouldst shouldst "
                "mayst mightst wast wert art 'tis 'twas 'twill 'twould e'er ne'er o'er oft ere anon whence thence "
                "hither thither whither wherefore methinks prithee forsooth betwixt amongst whilst unto nigh "
                "spake begat sayest saith goeth cometh knoweth maketh taketh giveth seeth")}
_cache = {}
WORD = re.compile(r"[A-Za-zÀ-ɏ]+(?:['’][A-Za-zÀ-ɏ]+)*(?:-[A-Za-zÀ-ɏ]+"
                  r"(?:['’][A-Za-zÀ-ɏ]+)*)*")


def folder():
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "dictionaries")


def available(lang):
    code = (lang or "").split("-")[0].lower()
    return code in LISTS and os.path.isfile(os.path.join(folder(), LISTS[code]))


def words(lang="en"):
    """The word list for a language (a set), read once."""
    code = (lang or "").split("-")[0].lower()
    if code not in _cache:
        out = set()
        path = os.path.join(folder(), LISTS.get(code, ""))
        if code in LISTS and os.path.isfile(path):
            with gzip.open(path, "rt", encoding="utf-8") as f:
                out = {w.rstrip("\n") for w in f}
        out.update(EXTRA.get(code, "").split())
        _cache[code] = out
    return _cache[code]


def known(word, wl, ok=()):
    """Whether a word written in small letters is in the list (or one you said is right)."""
    w = word.replace("’", "'")
    if w in wl or w in ok:
        return True
    for end in ("'s", "s'", "'"):                 # (keeper's, keepers', huntin')
        if w.endswith(end) and len(w) > len(end) + 1:
            base = w[:-len(end)]
            if base in wl or base in ok or (end == "s'" and base + "s" in wl):
                return True
    if w.startswith("'") and w[1:] in wl:          # ('tis is in the list; 'em, 'bout: the word without it)
        return True
    return False


def _texts(book):
    """(chapter number in the Book Editor's list, its title, text) for each paragraph of the chapters printed."""
    active = {id(c) for c in book.active()} if hasattr(book, "active") else None
    for ci, ch in enumerate(book.chapters):
        if active is not None and id(ch) not in active:
            continue
        title = bf_core.plain(ch.title or ch.label or "")
        for b in ch.blocks:
            if getattr(b, "kind", "") == "image":
                continue
            for t in ([b.text] if b.text else []) + list(b.lines or []):
                yield ci + 1, title, bf_core.plain(t)


def unknown_words(book, lang="en", ok=(), limit=500):
    """The words of the book in small letters that aren't in the word list nor in ok: {word: {"count", "where"}},
    "where" holding up to three places (chapter number, chapter title, the words around it)."""
    wl = words(lang)
    if not wl or book is None:
        return {}
    ok = {w.lower().replace("’", "'") for w in ok}
    out = {}
    for ci, title, text in _texts(book):
        for m in WORD.finditer(text):
            tok = m.group(0)
            elided = text[m.end():m.end() + 1] in "'\u2019"          # (huntin', an' ...)
            for part in tok.split("-"):
                if len(part) < 3 or not part[0].islower() or any(c.isupper() for c in part[1:]):
                    continue
                if known(part, wl, ok) or (elided and part is tok.split("-")[-1] and part + "g" in wl):
                    continue
                key = part.replace("’", "'")
                e = out.setdefault(key, {"count": 0, "where": []})
                e["count"] += 1
                if len(e["where"]) < 3:
                    a, b = max(0, m.start() - 40), min(len(text), m.end() + 40)
                    e["where"].append((ci, title, ("…" if a else "") + text[a:b].strip() +
                                       ("…" if b < len(text) else "")))
    keep = sorted(out, key=lambda w: (out[w]["count"], w))[:limit]
    return {w: out[w] for w in keep}
