"""Checks for unusual HTML layouts (BF-013; plain Python - run: python tests/test_html_layouts.py).

Chats, text messages, e-mails, forum threads and social posts made of boxes and spans: every word is kept, in
reading order; names and times that the page's stylesheet shows on lines of their own (display: block, flex,
floats) are no longer glued to the next words ("Bob12:01"); tables keep one line per row with the cells apart;
nested boxes keep their order; with "Keep the source's formatting" the boxes' alignment and colours are kept.
Pixel-exact web layout is not the aim (see the list of what stays manual at the end of the report).
Synthetic pages only. Nothing needs the internet.
"""
import copy
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
TMP = tempfile.mkdtemp(prefix="bf_lay_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.environ["HOME"] = os.path.join(TMP, "home")
os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"
os.makedirs(os.environ["APPDATA"], exist_ok=True)

import pdfplumber                                                     # noqa: E402
from bs4 import BeautifulSoup                                         # noqa: E402

from bf_build import build_preview                                    # noqa: E402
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
             toc=False, title_page=False, fmt_pdf=True, fmt_impose=False, fmt_cover=False, fmt_epub=False,
             fmt_docx=False, fmt_html=False, fmt_txt=False)
    s.update(kw)
    return s


CSS = """<style>
.chat .name { display: block; font-weight: bold; }
.chat .time { float: right; color: #777777; }
.bubble.me { text-align: right; color: #0000aa; }
.bubble.them { color: #aa0000; }
.mail .hdr span { display: block; }
.post .user { display: inline-block; }
.tweet .handle { display: flex; }
.quoted { margin-left: 40px; }
</style>"""

CHAT = """<div class="chat">
<div class="bubble them"><span class="name">Bob</span><span class="time">12:01</span>Are you coming tonight?</div>
<div class="bubble me"><span class="name">Me</span><span class="time">12:02</span>Yes! Leaving now.</div>
<div class="bubble them"><span class="name">Bob</span><span class="time">12:03</span><p>Bring the <b>map</b>.</p><p>And snacks.</p></div>
</div>"""
MAIL = """<div class="mail"><div class="hdr"><span>From: alice@example.org</span><span>To: bob@example.org</span><span>Subject: The plan</span></div>
<div class="body"><p>Dear Bob,</p><p>Meet me at noon.</p><div class="quoted"><p>&gt; earlier message</p></div><p>Alice</p></div></div>"""
FORUM = """<table class="forum"><tr><th>User</th><th>Post</th></tr>
<tr><td><span class="user">grey_owl</span></td><td>First post of the thread.</td></tr>
<tr><td><span class="user">night_fox</span></td><td>Reply with <i>emphasis</i> and a <a href="#">link</a>.</td></tr></table>"""
TWEET = """<div class="tweet"><span class="handle">@sparrow</span><span class="body">Short post about the weather.</span>
<div class="replies"><div class="tweet"><span class="handle">@crow</span><span class="body">A nested reply.</span></div></div></div>"""


def page(body):
    return f"""<html><head><title>Layouts</title>{CSS}</head><body><h1>Layouts</h1>
<h2>Chapter 1: Chat</h2>{CHAT}<h2>Chapter 2: Mail</h2>{MAIL}<h2>Chapter 3: Forum</h2>{FORUM}
<h2>Chapter 4: Posts</h2>{TWEET}{body}</body></html>"""


def write(text):
    d = tempfile.mkdtemp(dir=TMP)
    p = os.path.join(d, "layouts.html")
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    return p


def words(text):
    return re.findall(r"[\w@']+", text)


HTML = page("")
visible = BeautifulSoup(HTML, "html.parser")
for t in visible(["style", "title", "h1", "h2"]):
    t.decompose()
src_words = sorted(words(visible.get_text(" ")))

for kw in ({}, {"keep_format": True}):
    name = "formatting kept" if kw else "standard settings"
    print(f"== {name}")
    s = settings(source_path=write(HTML), **kw)
    b = load_book(s)
    rows = [(ch.title, x.kind, plain(x.text or "")) for ch in b.chapters for x in ch.blocks]
    text = "\n".join(r[2] for r in rows)
    got = sorted(words(text))
    missing = sorted(set(src_words) - set(got))
    check(not missing and len(got) >= len(src_words),
          f"every word of the page is in the book (missing: {missing[:8]})")
    check(not re.search(r"Bob12|Me12|BobAre|12:01Are|grey_owlFirst|@sparrowShort", text.replace(" ", "")
                        .replace("\n", " ")) and re.search(r"Bob\W+12:01", text) and
          re.search(r"12:01\W+Are you coming", text),
          "names and times shown on lines of their own aren't glued to the words after them")
    order = [text.find(x) for x in ("Are you coming", "Leaving now", "Bring the map", "And snacks",
                                    "From: alice", "Subject: The plan", "Dear Bob", "Meet me", "earlier message",
                                    "Alice", "First post", "Reply with", "@sparrow", "Short post", "@crow",
                                    "A nested reply")]
    check(all(i >= 0 for i in order) and order == sorted(order), "reading order kept, nested boxes included")
    mail = [r[2] for r in rows if r[0].endswith("Mail")]
    check(any(r.startswith("From: alice") for r in mail) and any(r.startswith("To: bob") for r in mail) and
          not any("alice@example.orgTo" in r for r in mail),
          "the e-mail's header lines stay separate lines")
    forum = [r[2] for r in rows if r[0].endswith("Forum")]
    check(any("grey_owl" in r and "First post" in r and "grey_owlFirst" not in r for r in forum),
          f"a table row is one line with its cells apart ({forum[:3]})")
    prev = build_preview(apply_info(copy.deepcopy(b), dict(s)), dict(s), log=lambda m: None)
    with pdfplumber.open(prev["pdf"]) as pdf:
        pdf_text = " ".join(pg.extract_text() or "" for pg in pdf.pages)
    check(not (set(src_words) - set(words(pdf_text))), "... and every word is printed")
    if kw:
        me = [x for ch in b.chapters for x in ch.blocks if "Leaving now" in plain(x.text or "")]
        check(me and me[0].align == "right" and "#0000aa" in me[0].text,
              "formatting kept: my bubbles right-aligned and in their colour, from the page's classes")
        them = [x for ch in b.chapters for x in ch.blocks if "Are you coming" in plain(x.text or "")]
        check(them and "#aa0000" in them[0].text, "... the other speaker's bubbles in theirs")
        quoted = [x for ch in b.chapters for x in ch.blocks if "earlier message" in plain(x.text or "")]
        check(quoted and quoted[0].indent >= 1, "... the quoted mail indented")

print("== Pages without such styles")
before = """<html><body><h2>Chapter 1</h2><p><span class="a">Glued</span><span class="b">Together</span> as the page shows them.</p>
<h2>Chapter 2</h2><p>Text.</p></body></html>"""
b = load_book(settings(source_path=write(before)))
check("GluedTogether as the page shows them." in [plain(x.text) for x in b.chapters[0].blocks],
      "spans the page shows side by side stay side by side (unchanged)")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
