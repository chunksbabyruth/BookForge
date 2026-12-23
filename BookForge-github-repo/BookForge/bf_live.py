"""The live page (BookForge 3.0, Experimental layout): one chapter, typeset by the real page maker in the background, with
the place of everything printed on it - so the window can show the real page and tell what is under the mouse.

No window code here. Live runs in a thread of its own; the newest request wins (an older one still being made is stopped)."""
import atexit
import dataclasses
import os
import queue
import shutil
import tempfile
import threading

import bf_edit
from bf_core import Chapter

# what a paragraph's style means to somebody looking at the page
TITLE = {"ctitle", "label", "csub", "part", "plabel"}
FRONT = {"btitle", "bsub", "bauth", "bcred", "plate", "ded", "tt", "ta"}


def lines_to_blocks(paras):
    """bf_edit.paras_to_blocks, and which editor lines each block came from: (blocks, [[line, ...], ...]). Every paragraph
    knows its line (Para.line, set by the editor's read())."""
    blocks, lines, i = [], [], 0
    while i < len(paras):
        p, j = paras[i], i + 1
        if p.style == "verse":
            while j < len(paras) and paras[j].style == "verse" and paras[j].group == p.group:
                j += 1
        got = bf_edit.paras_to_blocks(paras[i:j])
        if got:
            blocks += got
            lines.append([getattr(q, "line", 0) for q in paras[i:j]])
        i = j
    return blocks, lines


def job(book, s, chapter, blocks=None, lines=None, title=None, front=False, start=None):
    """What Live makes: the chapter (its place in book.chapters) with these blocks (else its own), with the settings s.
    front: the title page too. start: (page it starts on, number printed there) from the last whole preview, or None."""
    ch = book.chapters[chapter]
    ch = dataclasses.replace(ch, blocks=list(ch.blocks) if blocks is None else blocks, title=ch.title if title is None else title)
    before = [c for c in book.chapters[:chapter] if c.include]
    s = dict(s)
    s.update(toc=False, note_text="", note_title="", the_end=False, notes_pages=0, blank_pages_start=0, blank_pages_end=0,
             cover_art_in_book=False)
    if not front:
        s.update(title_page=False, bookplate="None", dedication="")
    parts = sum(1 for c in before if c.level == 0)
    s["_counted"] = (len(before) - parts, parts)
    s["_later"] = bool(before)                    # (3.0.1: not the book's first chapter, though it is made alone here)
    b = dataclasses.replace(book, chapters=[ch], toc=[], fic_meta=[], fic_summary=[], fic_notes=[],
                            front_blocks=[], matter=dict(book.matter) if front else {})
    if front:
        b.matter = {k: v for k, v in b.matter.items() if k in ("title", "bookplate", "dedication")}
    return {"book": b, "s": s, "uid": ch.uid, "blocks": ch.blocks, "lines": lines, "start": start, "chapter": chapter}


class Pages:
    """The finished pages: data (a PDF), n, size (points), places [(page, x, y, w, h, kind, block, style)], first (the first
    page to show). block: the place in the job's blocks, or None; style: a picture's type, or the words' style."""

    def __init__(self, data, n, size, places, first, job):
        self.data, self.n, self.size, self.places, self.first, self.job = data, n, size, places, first, job
        self._doc = None
        self.lock = threading.Lock()

    def of_block(self, i):
        return [p for p in self.places if p[6] == i]

    def on_page(self, p):
        return [x for x in self.places if x[0] == p]

    def picture(self, page, scale):
        """Page (from 1) as a Pillow image."""
        import bf_pdfin
        import pypdfium2 as pdfium
        with bf_pdfin.PDFIUM_LOCK:
            if self._doc is None:
                self._doc = pdfium.PdfDocument(self.data)
            return self._doc[page - 1].render(scale=scale).to_pil().convert("RGB")

    def close(self):
        import bf_pdfin
        with bf_pdfin.PDFIUM_LOCK:
            if self._doc is not None:
                self._doc.close()
                self._doc = None


def make(j, folder, stop=None):
    """Typeset a job. Returns Pages (raises what the page maker raises, bf_pdf.Cancelled when stop() says so)."""
    import gc
    on = gc.isenabled()
    gc.disable()                          # (a fraction of a second: quicker, and the window's old variables aren't let go here)
    try:
        return _make(j, folder, stop)
    finally:
        if on:
            gc.enable()


def _make(j, folder, stop):
    import bf_pdf
    out = os.path.join(folder, "live.pdf")
    add, blank = 0, 0
    for turn in range(3):
        places = []
        s = dict(j["s"], _places=places, _page_add=add, blank_pages_start=blank, _screen=True)
        book = dataclasses.replace(j["book"])
        n = bf_pdf.build_pdf(book, s, out, log=lambda *a: None, progress=bf_pdf.Progress(stop=stop))
        mine = [p for p in places if p[5][0] == "pic" or (len(p[5]) > 3 and p[5][3] == j["uid"])]
        first = min([p[0] for p in mine], default=1)
        want = j["start"]
        if not want or turn == 2:
            break
        page, label = want
        now = (getattr(book, "_toc_labels", None) or {}).get(j["uid"], "")
        new_blank = blank
        if page and (page - first) % 2:                       # (it starts on the other side of the sheet)
            new_blank = 1 - blank
        new_add = add
        if new_blank == blank and str(label).isdigit() and str(now).isdigit():
            new_add = add + int(label) - int(now)
        if (new_add, new_blank) == (add, blank):
            break
        add, blank = new_add, new_blank
    with open(out, "rb") as f:
        data = f.read()
    where = {id(b): i for i, b in enumerate(j["blocks"])}
    seen, got = set(), []
    for p, x, y, w, h, what in places:
        if what[0] == "pic":
            kind, style, i = "pic", what[1].img_place, where.get(id(what[1]))
        else:
            style = what[1].split("_")[0]
            i = where.get(id(what[2])) if what[2] is not None else None
            kind = "title" if style in TITLE and i is None else "front" if style in FRONT and i is None else "text"
            if what[3] != j["uid"] and i is None and kind == "text":
                kind = "front"
        key = (p, round(x), round(y), round(w), round(h), kind, i)
        if key not in seen:
            seen.add(key)
            got.append((p, x, y, w, h, kind, i, style))
    size = _size(data)
    shown = 1 if j["s"].get("title_page") else first
    return Pages(data, n, size, got, max(1, shown), j)


def _size(data):
    import bf_pdfin
    import pypdfium2 as pdfium
    with bf_pdfin.PDFIUM_LOCK:
        d = pdfium.PdfDocument(data)
        try:
            return d[0].get_width(), d[0].get_height()
        finally:
            d.close()


class Live:
    """ask(job) from the window; poll() there later gives the newest result: Pages, an Exception, or None."""

    def __init__(self):
        self.q, self.out = queue.Queue(), queue.Queue()
        self.folder = tempfile.mkdtemp(prefix="BookForge live ")
        self._tidy = lambda f=self.folder: shutil.rmtree(f, ignore_errors=True)
        atexit.register(self._tidy)          # (BookForge closed while a page was being made)
        self.asked = self.done = 0
        self.closed = False
        self.thread = threading.Thread(target=self._work, daemon=True)
        self.thread.start()

    def ask(self, j):
        self.asked += 1
        self.q.put((self.asked, j))

    @property
    def busy(self):
        return self.done < self.asked

    def poll(self):
        got = None
        try:
            while True:
                n, got = self.out.get_nowait()
                self.done = n
        except queue.Empty:
            pass
        return got

    def _work(self):
        import bf_pdf
        while True:
            n, j = self.q.get()
            try:
                while True:
                    n, j = self.q.get_nowait()
            except queue.Empty:
                pass
            if j is None or self.closed:
                break
            try:
                got = make(j, self.folder, stop=lambda n=n: self.closed or n < self.asked)
            except bf_pdf.Cancelled:
                continue
            except Exception as e:                            # noqa: BLE001  (shown by the window; never stops it)
                got = e
            self.out.put((n, got))
        shutil.rmtree(self.folder, ignore_errors=True)
        atexit.unregister(self._tidy)

    def close(self):
        self.closed = True
        self.asked += 1
        self.q.put((self.asked, None))
