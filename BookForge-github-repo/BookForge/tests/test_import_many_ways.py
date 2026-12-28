"""The same book written in many ways - web page, e-book, plain text, Markdown, Word - must be read as the same book: its parts,
chapters, titles, paragraphs and scene breaks. (Found with books made at random on 2026-12-28; 3.1.0 read about two in five of these
otherwise: chapters lost, a title page as a chapter, a chapter's number at the end of the chapter before, paragraphs run together.)

Each book is made from a number, so a failure can be repeated: python tests/test_import_many_ways.py 123 txt"""
import os
import random
import re
import shutil
import sys
import tempfile
import textwrap
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
HOME = tempfile.mkdtemp(prefix="bf-ways-")
os.environ["HOME"] = os.environ["XDG_CONFIG_HOME"] = os.environ["APPDATA"] = HOME

import bf_core  # noqa: E402

WORDS = ("time year people way day man thing woman life child world school state family student group country problem hand part place "
         "case week company system question work night point home water room mother area money story fact month lot study book eye job "
         "word business side kind head house friend father power hour game line end member car city name team minute idea body back "
         "well-known old-fashioned twenty-one half-open mother-in-law").split()
TITLES = "Road River Hill House Garden Night Sea Letter Key Storm Return Door Island Promise Winter".split()
NAMES = ["One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten"]
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
TITLE, AUTHOR = "A Book of Tests", "Ann Author"


def sentence(r):
    w = [r.choice(WORDS) for _ in range(r.randint(5, 22))]
    for tag, chance in (("i", .2), ("b", .08)):
        k = r.randrange(1, len(w))
        if r.random() < chance and "<" not in w[k]:
            w[k] = f"<{tag}>{w[k]}</{tag}>"
    if r.random() < .1:
        w.insert(r.randrange(1, len(w)), "\u2014")
    s = " ".join(w)
    s = s[0].upper() + s[1:]
    return f"\u201c{s},\u201d she said." if r.random() < .2 else s + r.choice([".", ".", "?", "!"])


def book(r):
    """[(number line, title, [(kind, text)], part)]"""
    n = r.randint(2, 9)
    label = r.choice(["Chapter {n}", "CHAPTER {R}", "{n}", "{R}.", "Chapter {W}", "", ""])
    titled = r.random() < .75 or not label
    parts = r.random() < .2 and n >= 6
    out = []
    for i, name in enumerate(r.sample(TITLES, n)):
        body = []
        for _ in range(r.randint(3, 12)):
            if r.random() < .05 and body and body[-1][0] != "scene":
                body.append(("scene", "* * *"))
            else:
                body.append(("para", " ".join(sentence(r) for _ in range(r.randint(1, 5)))))
        while body[-1][0] == "scene":
            body.pop()
        out.append((label.format(n=i + 1, W=NAMES[i], R=ROMAN[i]), "The " + name if titled else "", body,
                    "Part " + ("One", "Two")[i >= n // 2] if parts and i in (0, n // 2) else ""))
    return out


def page_parts(chapters, r):
    """The book as pieces of a web page: the title page (with its contents list) and the chapters."""
    level, how = r.choice([1, 2, 2, 3]), r.choice(["one", "br", "under", "over", "colon", "span"])
    wrap, div, empty, anchor, rule = (r.random() < x for x in (.3, .2, .2, .4, .5))
    again, part_up = r.random() < .3, r.choice([0, 1])

    def h(k, t):
        return f"<h{k}>{t}</h{k}>"

    def head(num, title):
        if not (num and title):
            return h(level, num or title)
        return {"one": h(level, f"{num} {title}"), "colon": h(level, f"{num.rstrip('.')}: {title}"), "br": h(level, f"{num}<br/>{title}"),
                "span": h(level, f'<span class="n">{num}</span> <span class="t">{title}</span>'),
                "under": h(level, num) + h(level + 1, title), "over": f'<p class="num">{num}</p>' + h(level, title)}[how]
    first = h(1, TITLE) + (h(2, AUTHOR) if r.random() < .2 else f"<p>by {AUTHOR}</p>")
    if r.random() < .4:
        first += (h(2, "Contents") if r.random() < .5 else "<p>Contents</p>") + "<ul>" + "".join(
            f'<li><a href="#c{i}">{(num + " " + title).strip()}</a></li>' for i, (num, title, _b, _p) in enumerate(chapters)) + "</ul>"
    if again:
        first += h(1, TITLE)
    out = [first]
    for i, (num, title, body, part) in enumerate(chapters):
        x = (h(max(1, level - part_up), part) if part else "") + (f'<a id="c{i}"></a>' if anchor else "") + head(num, title)
        for kind, t in body:
            if kind == "scene":
                x += "<hr/>" if rule else f"<p>{t}</p>"
            else:
                x += (f"<div>{t}</div>" if div else f"<p>{t}</p>") + ("\n<p>&#160;</p>" if empty else "\n")
        out.append(f'<div class="chapter">{x}</div>' if wrap else x)
    return out


def write_html(chapters, r, path):
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"<html><head><title>{TITLE}</title></head><body>" + "".join(page_parts(chapters, r)) + "</body></html>")


def write_epub(chapters, r, path):
    files, listed = page_parts(chapters, r), r.random() < .6
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("META-INF/container.xml", '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile '
                   'full-path="c.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr("c.opf", '<package xmlns="http://www.idpf.org/2007/opf"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
                   f"<dc:title>{TITLE}</dc:title><dc:creator>{AUTHOR}</dc:creator></metadata><manifest>" +
                   ('<item id="t" href="t.ncx" media-type="application/x-dtbncx+xml"/>' if listed else "") + "".join(
                       f'<item id="a{i}" href="a{i}.xhtml" media-type="application/xhtml+xml"/>' for i in range(len(files))) +
                   "</manifest><spine>" + "".join(f'<itemref idref="a{i}"/>' for i in range(len(files))) + "</spine></package>")
        if listed:
            z.writestr("t.ncx", "<ncx><navMap>" + "".join(
                f'<navPoint><navLabel><text>{(num + " " + title).strip()}</text></navLabel><content src="a{i}.xhtml"/></navPoint>'
                for i, (num, title, _b, _p) in enumerate(chapters, 1)) + "</navMap></ncx>")
        for i, x in enumerate(files):
            z.writestr(f"a{i}.xhtml", f'<html xmlns="http://www.w3.org/1999/xhtml"><head><title>x</title></head><body>{x}</body></html>')


def write_txt(chapters, r, path):
    how, width = r.choice(["one", "under", "blank", "colon"]), r.choice([0, 0, 65, 72, 76])
    style, caps, listed = r.choice(["blank", "blank", "blank", "indent", "both"]), r.random() < .3, r.random() < .35
    # (titles without a number and without a wider gap over them can't be told from any short line)
    gap = r.choice([1, 2, 4]) if chapters[0][0] else 2

    def fill(t, ind=""):
        t = re.sub(r"</?[ib]>", "", t)
        return "\n".join(textwrap.wrap(t, width, initial_indent=ind, break_long_words=False, break_on_hyphens=False)) if width else ind + t

    def big(t):
        return t.upper() if caps else t
    out = [f"{TITLE}\n\nby {AUTHOR}"] if r.random() < .7 else []
    if listed:
        out.append("Contents\n\n" + "\n".join((num + " " + big(title)).strip() for num, title, _b, _p in chapters) + "\n\n")
    for num, title, body, part in chapters:
        out += [part] if part else []
        out.append({"one": f"{num} {big(title)}", "under": f"{num}\n{big(title)}", "blank": f"{num}\n\n{big(title)}",
                    "colon": f"{num.rstrip('.')}: {big(title)}"}[how] if num and title else num or big(title))
        out.append(("\n" if style == "indent" else "\n\n").join(
            "* * *" if kind == "scene" else fill(t, "    " if style != "blank" else "") for kind, t in body))
    t = ("\n" * (gap + 1)).join(out) + "\n"
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(t.replace("\n", "\r\n") if r.random() < .3 else t)


def write_md(chapters, r, path):
    level, how, wrap = r.choice([1, 2]), r.choice(["one", "under", "colon"]), r.random() < .5
    out = ["# " + TITLE] if r.random() < .6 and level == 2 else []
    h = "#" * level + " "
    for num, title, body, part in chapters:
        out += ["# " + part] if part and level == 2 else []
        if num and title:
            out.append({"one": h + f"{num} {title}", "under": h + num + "\n\n" + h + title, "colon": h + f"{num.rstrip('.')}: {title}"}[how])
        else:
            out.append(h + (num or title))
        for kind, t in body:
            t = re.sub(r"</?i>", "*", re.sub(r"</?b>", "**", t))
            out.append("\n".join(textwrap.wrap(t, 70, break_on_hyphens=False, break_long_words=False)) if wrap and kind == "para" else t)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n\n".join(out) + "\n")
    return level == 2                                        # (are the parts in it?)


def write_docx(chapters, r, path):
    import docx
    d = docx.Document()
    level, how, words, empty = r.choice([1, 1, 2]), r.choice(["one", "br", "under", "over", "colon"]), r.random() < .5, r.random() < .2
    if r.random() < .6:
        d.add_paragraph(TITLE, style="Title")
        d.add_paragraph(AUTHOR)
    for num, title, body, part in chapters:
        if part:
            d.add_heading(part, 1)
        if num and title and how == "under":
            d.add_heading(num, level)
            d.add_heading(title, level + 1)
        elif num and title and how == "over":
            d.add_paragraph(num)
            d.add_heading(title, level)
        elif num and title:
            d.add_heading({"one": f"{num} {title}", "colon": f"{num.rstrip('.')}: {title}", "br": f"{num}\n{title}"}[how], level)
        else:
            d.add_heading(num or title, level)
        for _kind, t in body:
            p = d.add_paragraph()
            for piece in re.split(r"(<[ib]>.*?</[ib]>)", t):
                m = re.fullmatch(r"<([ib])>(.*?)</[ib]>", piece)
                text = m.group(2) if m else piece
                for x in re.findall(r"\S+|\s+", text) if words else [text]:
                    run = p.add_run(x)
                    run.italic, run.bold = (True if m and m.group(1) == k else None for k in "ib")
            if empty:
                d.add_paragraph("")
    d.save(path)


def plainly(t):
    return re.sub(r"\W+", " ", t).strip().lower()


def wanted(chapters, parts=True):
    out = []
    for num, title, body, part in chapters:
        if part and parts:
            out.append((0, plainly(part), []))
        out.append((1, plainly(num + " " + title), [("* * *" if kind == "scene" else bf_core.plain(t)) for kind, t in body]))
    return out


def read(path):
    b = bf_core.load_book(dict(bf_core.DEFAULTS, source_path=path), "", lambda *_a: None)
    return [(c.level, plainly(c.label + " " + c.title), ["* * *" if x.kind == "scene" else bf_core.plain(x.text or "\n".join(x.lines or []))
                                                        for x in c.blocks]) for c in b.chapters]


WAYS = {"html": write_html, "epub": write_epub, "txt": write_txt, "md": write_md, "docx": write_docx}


def one(seed, kind):
    r = random.Random(f"{seed} {kind}")
    chapters = book(r)
    while kind == "txt" and not chapters[0][0] and len(chapters) < 3:         # (two titles without numbers: see write_txt)
        chapters = book(r)
    path = os.path.join(HOME, "book." + kind)
    parts = WAYS[kind](chapters, r, path)
    want, got = wanted(chapters, parts is not False), read(path)
    if want == got:
        return ""
    if [x[:2] for x in want] != [x[:2] for x in got]:
        return f"chapters {[x[:2] for x in want][:8]} read as {[x[:2] for x in got][:8]}"
    a, b = next((a, b) for a, b in zip(want, got) if a != b)
    return f"{a[1]}: {len(a[2])} paragraphs read as {len(b[2])}; first other one: " + repr(next(
        ((x, y) for x, y in zip(a[2], b[2]) if x != y), "at the end"))[:400]


if __name__ == "__main__":
    if len(sys.argv) > 2:
        print(one(int(sys.argv[1]), sys.argv[2]) or "the same")
        sys.exit()
    failures = 0
    for kind in WAYS:
        bad = [(seed, x) for seed, x in ((seed, one(seed, kind)) for seed in range(60)) if x]
        print(("FAIL  " if bad else "PASS  ") + f"60 books as {kind}: {60 - len(bad)} read as they are written")
        for seed, x in bad[:5]:
            print(f"      {seed}: {x}")
        failures += bool(bad)
    shutil.rmtree(HOME, ignore_errors=True)
    print(f"\n{failures} failure(s)")
    sys.exit(1 if failures else 0)
