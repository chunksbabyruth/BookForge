"""Checks for AO3 work pages (BF-007; plain Python - run: python tests/test_ao3_pages.py).

The site's own parts of an AO3 page - navigation, the work's menus (Share, Download, Entire Work...), Actions,
kudos, comments and the comment box ("10000 characters left"), bookmark controls and the footer (Customize, About
the Archive, Contact Us, Development) - must not reach the book, while everything of the work stays: title,
author, tags, summary, notes, chapters, end notes, pictures, colours. Four ways in:
1. "Save Page As" (complete: the page and a folder of its files), entire work and single chapter, one-shot.
2. "Save Page As" (HTML only).
3. AO3's own Download > HTML (already clean: unchanged).
4. The whole page copied in a browser and pasted (plain text).
Story paragraphs deliberately use the words "comments", "bookmark", "kudos", "Actions" and "Footer"; a page that
isn't AO3's keeps everything. Synthetic pages only (no real AO3 text). Nothing needs the internet.
"""
import copy
import os
import sys
try:
    sys.stdout.reconfigure(errors="backslashreplace")     # (a Windows console can't show every letter printed)
except Exception:
    pass
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
TMP = tempfile.mkdtemp(prefix="bf_ao3_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["HOME"] = os.path.join(TMP, "home")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"
os.makedirs(os.environ["APPDATA"], exist_ok=True)

import pdfplumber                                                     # noqa: E402

from bf_build import build_preview, run_build                         # noqa: E402
from bf_core import DEFAULTS, apply_info, load_book, plain            # noqa: E402

FAILS = []
DIGEST = "Half Letter / Digest (5.5 x 8.5 in)"


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


def settings(**kw):
    s = copy.deepcopy(DEFAULTS)
    s.update(open_when_done=False, out_dir=tempfile.mkdtemp(dir=TMP), source_mode="file", page_size=DIGEST,
             toc=True, title_page=True, fmt_pdf=True, fmt_impose=False, fmt_cover=False, fmt_epub=False,
             fmt_docx=False, fmt_html=False, fmt_txt=False, fic_info="Add a work info page")
    s.update(kw)
    return s


def story(n, k=4):
    return "".join(f"<p>Chapter {n} paragraph {i}: Mara read the comments on the old letter, marked her place with a "
                   f"paper bookmark and gave the baker her kudos for the bread.</p>\n" for i in range(1, k + 1))


STORY_EXTRA = ("<p>Actions</p><p>Footer</p><p>She left a comment: Post Comment was the button's name.</p>"
               '<p>The <span style="color:#c00000">red</span> lamp.</p>')

HEADER = """<ul id="skiplinks"><li><a href="#main">Main Content</a></li></ul>
<header id="header" class="region"><h1 class="heading"><a href="/"><span>Archive of Our Own</span><sup> beta</sup></a></h1>
<div id="login" class="dropdown"><p class="user actions"><a href="/users/login">Log In</a></p></div>
<nav aria-label="Site"><ul class="primary navigation actions"><li class="dropdown"><a href="/menu/fandoms">Fandoms</a>
<ul class="menu"><li><a href="/media">All Fandoms</a></li></ul></li><li class="dropdown"><a href="/menu/browse">Browse</a>
<ul class="menu"><li><a href="/works">Works</a></li><li><a href="/bookmarks">Bookmarks</a></li></ul></li>
<li class="search"><form class="search" id="search"><fieldset><p><label>Work Search</label><input type="text">
<span class="tip">tip: buffy (sort by: kudos)</span></p></fieldset></form></li></ul></nav></header>"""

WORK_NAV = """<ul class="work navigation actions" role="menu"><li class="share"><a href="#">Share</a></li>
<li class="download"><a href="#">Download</a><ul class="expandable secondary"><li><a href="#">EPUB</a></li>
<li><a href="#">HTML</a></li></ul></li><li class="chapter entire"><a href="#">Entire Work</a></li>
<li class="chapter next"><a href="#">Next Chapter &rarr;</a></li><li class="chapter bychapter"><a href="#">Chapter Index</a></li>
<li class="bookmark"><a href="#bookmark-form">Bookmark</a></li><li class="mark"><a href="#">Mark for Later</a></li></ul>"""

META = """<div class="wrapper"><dl class="work meta group">
<dt class="rating tags">Rating:</dt><dd class="rating tags"><ul class="commas"><li><a class="tag">General Audiences</a></li></ul></dd>
<dt class="fandom tags">Fandom:</dt><dd class="fandom tags"><ul class="commas"><li><a class="tag">Original Work</a></li><li><a class="tag">Glass Trees</a></li></ul></dd>
<dt class="freeform tags">Additional Tags:</dt><dd class="freeform tags"><ul class="commas"><li><a class="tag">Comments Section</a></li><li><a class="tag">Bookmarks</a></li></ul></dd>
<dt class="language">Language:</dt><dd class="language">English</dd>
<dt class="stats">Stats:</dt><dd class="stats"><dl class="stats"><dt class="published">Published:</dt><dd class="published">2026-01-02</dd>
<dt class="words">Words:</dt><dd class="words">1,234</dd><dt class="chapters">Chapters:</dt><dd class="chapters">{chapters}</dd>
<dt class="comments">Comments:</dt><dd class="comments">5</dd><dt class="kudos">Kudos:</dt><dd class="kudos">42</dd>
<dt class="bookmarks">Bookmarks:</dt><dd class="bookmarks"><a href="#">3</a></dd><dt class="hits">Hits:</dt><dd class="hits">900</dd></dl></dd></dl></div>"""

PREFACE = """<div class="preface group"><h2 class="title heading">The Glass Orchard</h2>
<h3 class="byline heading"><a rel="author" href="#">Example Author</a></h3>
<div class="summary module" role="complementary"><h3 class="heading">Summary:</h3><blockquote class="userstuff"><p>A synthetic test summary about an orchard of glass trees.</p></blockquote></div>
<div class="notes module" role="complementary"><h3 class="heading">Notes:</h3><blockquote class="userstuff"><p>A synthetic work note from the author.</p></blockquote></div></div>"""

FEEDBACK = """<div id="feedback" class="feedback" role="complementary"><h3 class="landmark heading">Actions</h3>
<ul class="actions" role="menu"><li><a href="#">&uarr; Top</a></li><li><form id="new_kudo"><input type="submit" value="Kudos &#9829;"></form></li>
<li><a href="#bookmark-form">Bookmark</a></li><li><a href="#comments">Comments (5)</a></li></ul>
<div id="kudos"><p class="kudos">Kudos from <a href="#">alpha</a>, <a href="#">beta</a> and 40 more as well as guests left kudos on this work!</p></div>
<div id="bookmark-form"><form><fieldset><legend>Bookmark</legend><label>Notes</label><textarea></textarea><label>Your tags</label><input type="text"><input type="submit" value="Create"></fieldset></form></div>
<div id="comments_placeholder"><div id="add_comment"><h3 class="heading">Post Comment</h3><form class="new_comment"><fieldset><legend>Post Comment</legend>
<p class="footnote">Note: All fields are required. Your email address will not be published.</p><label>Guest name</label><input type="text">
<label>Comment</label><textarea></textarea><p class="character_counter"><span class="value">10000</span> characters left</p>
<p class="submit actions"><input type="submit" value="Comment"></p></fieldset></form></div>
<div class="comment"><p>A reader's comment that must not be printed.</p></div></div></div>"""

FOOTER = """<div id="footer" role="contentinfo" class="region"><h3 class="landmark heading">Footer</h3><ul class="navigation actions">
<li class="module group"><h4 class="heading">Customize</h4><ul class="menu"><li><a href="#">Default</a></li><li><a href="#">Reversi</a></li></ul></li>
<li class="module group"><h4 class="heading">About the Archive</h4><ul class="menu"><li><a href="#">Site Map</a></li><li><a href="#">Terms of Service</a></li></ul></li>
<li class="module group"><h4 class="heading">Contact Us</h4><ul class="menu"><li><a href="#">Policy Questions &amp; Abuse Reports</a></li></ul></li>
<li class="module group"><h4 class="heading">Development</h4><ul class="menu"><li><a href="#">otwarchive v0.9.999</a></li><li><a href="#">Known Issues</a></li></ul></li></ul></div>"""

CHROME = ["Log In", "Fandoms", "All Fandoms", "Work Search", "tip: buffy", "Share", "Entire Work", "Next Chapter",
          "Chapter Index", "Mark for Later", "Kudos ♥", "Kudos from", "Comments (5)", "Guest name",
          "characters left", "All fields are required", "A reader's comment", "Your tags", "Customize", "Reversi",
          "About the Archive", "Site Map", "Terms of Service", "Contact Us", "Abuse Reports", "otwarchive",
          "Known Issues", "Main Content", "↑ Top", "Comments: 5", "Kudos: 42", "Hits: 900", "Bookmarks: 3"]


def chapter(n, title, start_note="", end_note="", extra=""):
    pre = (f'<div class="notes module"><h3 class="heading">Notes:</h3><blockquote class="userstuff"><p>{start_note}'
           f'</p></blockquote></div>') if start_note else ""
    end = (f'<div class="chapter preface group"><div class="end notes module"><h3 class="heading">Notes:</h3>'
           f'<blockquote class="userstuff"><p>{end_note}</p></blockquote></div></div>') if end_note else ""
    return (f'<div class="chapter" id="chapter-{n}" role="article"><div class="chapter preface group">'
            f'<h3 class="title"><a href="#">Chapter {n}</a>: {title}</h3>{pre}</div>'
            f'<div class="userstuff module" role="article"><h3 class="landmark heading">Chapter Text</h3>'
            f'{story(n)}{extra}</div>{end}</div>')


def page(chapters_html, n_chapters="2/2", skin=""):
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>The Glass Orchard - Example Author - Original Work [Archive of Our Own]</title>
<link rel="stylesheet" href="The Glass Orchard_files/site.css">{skin}</head>
<body class="logged-out"><div id="outer" class="wrapper">{HEADER}
<div id="inner" class="wrapper"><div id="main" class="works-show region" role="main"><div class="work">{WORK_NAV}
{META.format(chapters=n_chapters)}
<div id="workskin">{PREFACE}<div id="chapters" role="article">{chapters_html}</div>
<div class="afterword preface group"><div id="work_endnotes" class="end notes module"><h3 class="heading">Notes:</h3>
<blockquote class="userstuff"><p>A synthetic work end note.</p></blockquote></div>
<div id="series" class="series module"><ul class="series"><li><a class="previous" href="#">&larr; Previous Work</a> Part 2 of <a href="#">a series</a> <a class="next" href="#">Next Work &rarr;</a></li></ul></div></div></div>
{FEEDBACK}</div></div></div>{FOOTER}</div></body></html>"""


def write(name, text, assets=True):
    d = tempfile.mkdtemp(dir=TMP)
    if assets:
        os.makedirs(os.path.join(d, "The Glass Orchard_files"))
        from PIL import Image
        Image.new("RGB", (60, 40), (200, 50, 50)).save(os.path.join(d, "The Glass Orchard_files", "pic.png"))
        with open(os.path.join(d, "The Glass Orchard_files", "site.css"), "w") as f:
            f.write("body{background:#222;color:#dddddd} .userstuff p{color:#e0e0e0} #workskin{color:#cccccc}")
    p = os.path.join(d, name)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    return p


def book_rows(b):
    rows = [("META", m) for m in b.fic_meta] + [("SUMMARY", plain(x.text)) for x in b.fic_summary] + \
           [("WNOTE", plain(x.text)) for x in b.fic_notes] + [("FRONT", plain(x.text or "")) for x in b.front_blocks]
    for ch in b.chapters:
        rows.append(("CHAPTER", ch.title))
        rows += [(x.kind, plain(x.text or "") if x.kind != "image" else f"<image {len(x.image or b'')}>")
                 for x in ch.blocks]
    return rows


def leaks(text):
    import re
    return [c for c in CHROME if re.search(r"(?<![\w])" + re.escape(c) + r"(?![\w])", text)]


def pdf_text(b, s):
    prev = build_preview(apply_info(copy.deepcopy(b), dict(s)), dict(s), log=lambda m: None)
    with pdfplumber.open(prev["pdf"]) as pdf:
        return "\n".join(pg.extract_text() or "" for pg in pdf.pages), prev


ENTIRE = page(chapter(1, "First Light", "Chapter one opening note.", "Chapter one closing note.",
                      '<p><img src="The%20Glass%20Orchard_files/pic.png" alt="red"></p>' + STORY_EXTRA) +
              chapter(2, "Second Light"))

print("== 1. Save Page As, complete (entire work)")
for kw in ({}, {"keep_format": True, "include_images": True}):
    log = []
    s = settings(source_path=write("The Glass Orchard.html", ENTIRE), **kw)
    b = load_book(s, log=log.append)
    rows = book_rows(b)
    allt = "\n".join(" | ".join(map(str, r)) for r in rows)
    chs = [r[1] for r in rows if r[0] == "CHAPTER"]
    check(chs == ["Chapter 1: First Light", "Chapter 2: Second Light"],
          f"{kw or 'standard settings'}: exactly the two chapters, no false ones from the site ({chs})")
    check(not leaks(allt), f"... no site parts in the book {leaks(allt)}")
    check(all(f"Chapter {n} paragraph {k}:" in allt for n in (1, 2) for k in range(1, 5)) and
          "Post Comment was the button" in allt and ("para", "Actions") in rows and ("para", "Footer") in rows,
          "... every story paragraph kept, also ones saying Actions, Footer, comments, bookmark, kudos")
    check(b.title == "The Glass Orchard" and b.author == "Example Author",
          f"... title and author from the work ({b.title!r}, {b.author!r})")
    check(any("Rating: General Audiences" in plain(m) for m in b.fic_meta) and
          any("Original Work, Glass Trees" in plain(m) for m in b.fic_meta) and
          any("Comments Section, Bookmarks" in plain(m) for m in b.fic_meta) and
          any("Words: 1,234" in plain(m) for m in b.fic_meta),
          f"... the work's tags and stats kept as work info ({[plain(m) for m in b.fic_meta][:6]})")
    check([x.text for x in b.fic_summary] and "orchard of glass" in plain(b.fic_summary[0].text) and
          any("work note" in plain(x.text) for x in b.fic_notes),
          "... summary and the work's notes kept")
    ch1 = [plain(x.text) for x in b.chapters[0].blocks if x.kind == "anote"]
    check(ch1 == ["Chapter one opening note.", "Chapter one closing note."] and
          any("work end note" in plain(x.text) for x in b.chapters[-1].blocks if x.kind == "anote"),
          f"... chapter notes and the work's end notes kept as author's notes ({ch1})")
    check(any("AO3 work page" in m for m in log), "... the log says only the work was read")
    if kw:
        imgs = [x for x in b.chapters[0].blocks if x.kind == "image"]
        check(len(imgs) == 1 and imgs[0].image, "... its picture (from the page's folder, URL-encoded name) kept")
        txt, prev = pdf_text(b, s)
        check(not leaks(txt) and "Chapter 2 paragraph 4:" in txt and "Work Info" in txt or "WORK INFO" in txt,
              f"... the preview / PDF: the work only {leaks(txt)}")
        with pdfplumber.open(prev["pdf"]) as pdf:
            cols = {str(c.get("non_stroking_color")) for pg in pdf.pages for c in pg.chars}
        check(any("0.75" in c for c in cols) and not any(c.startswith("(0.8") or "0.86" in c or "0.87" in c
                                                         for c in cols),
              f"... the story's red word stays red; the site's own (dark-mode) colours are never used {sorted(cols)}")

print("== 1b. A single chapter page and a one-shot")
single = page(chapter(3, "Third Light", "A note for chapter three."), n_chapters="3/5")
b = load_book(settings(source_path=write("ch3.html", single)))
rows = book_rows(b)
allt = "\n".join(" | ".join(map(str, r)) for r in rows)
check(not leaks(allt) and "Chapter 3 paragraph 4:" in allt and "A note for chapter three." in allt,
      f"one chapter's page: its text and note, no site parts {leaks(allt)}")
oneshot = page('<h3 class="landmark heading" id="work">Work Text:</h3><div class="userstuff module">' + story(1) +
               "</div>", n_chapters="1/1")
b = load_book(settings(source_path=write("one.html", oneshot)))
rows = book_rows(b)
allt = "\n".join(" | ".join(map(str, r)) for r in rows)
chs = [r[1] for r in rows if r[0] == "CHAPTER"]
check(not leaks(allt) and len(chs) == 1 and all(f"paragraph {k}:" in allt for k in range(1, 5)) and
      "Work Text" not in allt, f"a one-shot: one chapter with all its text, no site parts ({chs}) {leaks(allt)}")

print("== 2. Save Page As, HTML only (no folder)")
b = load_book(settings(source_path=write("only.html", ENTIRE, assets=False), include_images=True),
              log=(said := []).append)
allt = "\n".join(" | ".join(map(str, r)) for r in book_rows(b))
check(not leaks(allt) and "Chapter 2 paragraph 4:" in allt, "the work without its folder: same text, no site parts")
check(any("couldn't be included" in m and "pic.png" in m for m in said),
      f"... the picture that isn't there is named in a warning {said[-1:]}")

print("== 3. AO3's own Download > HTML (unchanged)")
dl = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><title>The Glass Orchard</title></head><body>
<div id="preface"><p class="message"><b>The Glass Orchard</b></p><div class="meta"><dl class="tags"><dt>Rating:</dt><dd>General Audiences</dd>
<dt>Fandom:</dt><dd>Original Work</dd><dt>Stats:</dt><dd>Published: 2026-01-02 Words: 1,234 Chapters: 2/2</dd></dl>
<h1>The Glass Orchard</h1><div class="byline">by <a rel="author" href="#">Example Author</a></div><p>Summary</p>
<blockquote class="userstuff"><p>A synthetic test summary.</p></blockquote></div></div>
<div id="chapters" class="userstuff"><div class="meta group"><h2 class="heading">Chapter 1: First Light</h2></div><div class="userstuff">{story(1)}</div>
<div class="meta group"><h2 class="heading">Chapter 2: Second Light</h2></div><div class="userstuff">{story(2)}</div></div>
<div id="afterword"><p class="message">End Notes</p><blockquote class="userstuff"><p>A synthetic work end note.</p></blockquote>
<p class="message">Please <a href="#">drop by the Archive and comment</a> to let the creator know if you enjoyed their work!</p></div></body></html>"""
log = []
b = load_book(settings(source_path=write("dl.html", dl, assets=False)), log=log.append)
rows = book_rows(b)
chs = [r[1] for r in rows if r[0] == "CHAPTER"]
check(chs == ["Chapter 1: First Light", "Chapter 2: Second Light"] and not any("AO3 work page" in m for m in log) and
      "Chapter 2 paragraph 4:" in "\n".join(map(str, rows)), f"the download is read as before ({chs})")

print("== 4. The whole page copied in a browser and pasted")
PASTE = "\n".join([
    "Main Content", "Archive of Our Own beta", "", "Log In", "", "Fandoms", "All Fandoms", "Browse", "Works",
    "Bookmarks", "Search", "About", "", "Work Searchtip: buffy (sort by: kudos) words>10000", "", "Share",
    "Download", "EPUB", "HTML", "Entire Work", "Next Chapter →", "Chapter Index", "Rating:",
    "General Audiences", "Fandom:", "Original Work", "Language:", "English", "Stats:", "Published:", "2026-01-02",
    "Words:", "1,234", "Chapters:", "2/2", "Comments:", "5", "Kudos:", "42", "Bookmarks:", "3", "Hits:", "900",
    "The Glass Orchard", "Example Author", "Summary:", "", "A synthetic test summary about an orchard of glass trees.",
    "", "Notes:", "", "A synthetic work note from the author.", "", "Chapter 1: First Light", "Notes:", "",
    "Chapter one opening note.", "", "Chapter Text", ""] +
    [x for k in range(1, 5) for x in (f"Chapter 1 paragraph {k}: Mara read the comments on the old letter, marked "
                                      "her place with a paper bookmark and gave the baker her kudos.", "")] +
    ["Actions", "", "Footer", "", "Notes:", "", "Chapter one closing note.", "", "Chapter 2: Second Light",
     "Chapter Text", ""] +
    [x for k in range(1, 5) for x in (f"In chapter 2, paragraph {k}: Mara read the comments on the old letter.",
                                      "")] +
    ["Notes:", "", "A synthetic work end note.", "", "Actions", "↑ Top", "Bookmark", "Comments (5)", "",
     "Kudos from alpha, beta and 40 more as well as guests left kudos on this work!", "", "Post Comment",
     "Post Comment", "", "Note: All fields are required. Your email address will not be published.", "",
     "Guest nameGuest email Comment", "", "10000 characters left", "", "Footer", "Customize", "Default", "Reversi",
     "About the Archive", "Site Map", "Terms of Service", "Contact Us", "Policy Questions & Abuse Reports",
     "Development", "otwarchive v0.9.999", "Known Issues", "GPL by the OTW"])
log = []
b = load_book(settings(source_mode="paste"), PASTE, log=log.append)
rows = book_rows(b)
allt = "\n".join(" | ".join(map(str, r)) for r in rows)
chs = [r[1] for r in rows if r[0] == "CHAPTER"]
check(chs == ["Chapter 1: First Light", "Chapter 2: Second Light"], f"pasted page: the two chapters ({chs})")
check(not leaks(allt), f"... no site parts {leaks(allt)}")
check(all(f"Chapter 1 paragraph {k}:" in allt and f"In chapter 2, paragraph {k}:" in allt for k in range(1, 5)) and
      ("para", "Actions") in rows and ("para", "Footer") in rows,
      "... every story paragraph kept (also the ones saying Actions and Footer)")
check(b.title == "The Glass Orchard" and b.author == "Example Author" and
      any("Rating: General Audiences" in plain(m) for m in b.fic_meta) and
      "orchard of glass" in " ".join(plain(x.text) for x in b.fic_summary),
      f"... title, author, tags and summary ({b.title!r}, {b.author!r})")
notes1 = [plain(x.text) for x in b.chapters[0].blocks if x.kind == "anote"]
check(notes1 == ["Chapter one opening note.", "Chapter one closing note."] and
      any("work end note" in plain(x.text) for x in b.chapters[-1].blocks if x.kind == "anote"),
      f"... notes stay notes ({notes1})")
check(any("AO3 work page" in m for m in log), "... the log says only the work was read")
plain_story = "Chapter 1\n\nShe pressed Post Comment and read: 10000 characters left.\n\nFooter\n\nThe end of the Footer."
b = load_book(settings(source_mode="paste"), plain_story)
allt = "\n".join(" | ".join(map(str, r)) for r in book_rows(b))
check("10000 characters left" in allt and "The end of the Footer." in allt,
      "ordinary pasted text that mentions such words: nothing left out")

print("== 5. Pages that aren't AO3's")
other = """<html><head><title>A blog</title></head><body><div id="header"><h1>My blog</h1></div>
<div id="workskin"><h2>Chapter 1</h2><p>Kudos to everyone. Post Comment below.</p><h2>Chapter 2</h2><p>Footer text of mine.</p></div>
<div id="footer"><p>My own footer line.</p></div></body></html>"""
log = []
b = load_book(settings(source_path=write("blog.html", other, assets=False)), log=log.append)
allt = "\n".join(" | ".join(map(str, r)) for r in book_rows(b))
check("My own footer line." in allt and "Post Comment below" in allt and not any("AO3" in m for m in log),
      "a page with #workskin and #footer but no AO3 work parts: read whole, as before")

print("== 5b. \u201cRemove ... AO3 boilerplate\u201d unticked: the page is read whole, as before")
log = []
b = load_book(settings(source_path=write("whole.html", ENTIRE), strip_gutenberg=False), log=log.append)
allt = "\n".join(" | ".join(map(str, r)) for r in book_rows(b))
check(not any("AO3 work page" in m for m in log) and "Terms of Service" in allt and "Chapter 2 paragraph 4:" in allt,
      "a saved page: nothing left out")
log = []
b = load_book(settings(source_mode="paste", strip_gutenberg=False), PASTE, log=log.append)
allt = "\n".join(" | ".join(map(str, r)) for r in book_rows(b))
check(not any("AO3 work page" in m for m in log) and "Terms of Service" in allt, "a pasted page: nothing left out")

print("== 6. Projects keep the cleaned work")
import bf_edit                                                         # noqa: E402
b = load_book(settings(source_path=write("p.html", ENTIRE), include_images=True))
proj = os.path.join(TMP, "ao3.bookforge")
bf_edit.save_project(proj, b, settings(), "test")
b2, _s2 = bf_edit.load_project(proj)
check(book_rows(b2) == book_rows(b), "saved in a project and opened again: the same book")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
