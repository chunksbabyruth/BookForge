"""UI redesign safety net (Phase 1): build representative books with the command line (no window) and record a
content-aware manifest of every output, so later phases can prove the output did not change.

    python tools/ui_golden.py make  OUT_DIR          # fixtures + builds + OUT_DIR/manifest.json
    python tools/ui_golden.py check OUT_DIR NEW_DIR  # build again into NEW_DIR and compare with OUT_DIR/manifest.json

Hashes are taken of what a reader sees (text per page, page sizes, fonts, page count, sheet order), not of the files,
because PDFs, EPUBs and Word files carry dates and random ids. Everything is written under the folders given; nothing
goes into the user's BookForge folder (HOME/APPDATA are pointed at a scratch folder for the builds).
"""
import hashlib
import io
import json
import os
import random
import re
import subprocess
import sys
import warnings
import zipfile

warnings.filterwarnings("ignore", message=".*looks like you.re using an HTML parser.*")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

WORDS = ("the of and a to in is was that it he she for on with as his her they at by this from or had not but what "
         "all were when we there can an your which their said if do will each about how up out them then many some "
         "so these would other into has more two like him see time could no make than first been its who now people "
         "my made over did down only way find use may water long little very after words called just where most know "
         "lantern harbour keeper letter morning river bridge garden window candle quiet ship sail stone road hill").split()


def _text(seed, n):
    r = random.Random(seed)
    out = []
    for _ in range(n):
        s = " ".join(r.choice(WORDS) for _ in range(r.randint(8, 18)))
        out.append(s[0].upper() + s[1:] + ".")
    return " ".join(out)


def _png(path, colour=(40, 110, 120), size=(300, 200)):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", size, colour)
    d = ImageDraw.Draw(im)
    d.rectangle((20, 20, size[0] - 20, size[1] - 20), outline=(240, 230, 200), width=6)
    im.save(path)


def make_fixtures(d):
    os.makedirs(d, exist_ok=True)
    f = {}
    # EPUB: dedication-like opening, 4 chapters, a picture, italics and a scene break
    img = os.path.join(d, "pic.png")
    _png(img)
    chapters = []
    for i in range(1, 5):
        paras = "".join(f"<p>{_text(i * 10 + k, 5)}</p>" for k in range(6))
        extra = "<p><em>An italic line.</em></p><p>***</p>" if i == 2 else ""
        pic = '<p><img src="pic.png" alt="picture"/></p>' if i == 3 else ""
        chapters.append(f'<?xml version="1.0" encoding="utf-8"?><html xmlns="http://www.w3.org/1999/xhtml"><head>'
                        f'<title>Chapter {i}</title></head><body><h1>Chapter {i}</h1>{paras}{extra}{pic}{paras}</body></html>')
    p = os.path.join(d, "sample.epub")
    with zipfile.ZipFile(p, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip")
        z.writestr("META-INF/container.xml", '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:'
                   'tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="'
                   'application/oebps-package+xml"/></rootfiles></container>')
        man = "".join(f'<item id="c{i}" href="c{i}.xhtml" media-type="application/xhtml+xml"/>' for i in range(1, 5))
        spine = "".join(f'<itemref idref="c{i}"/>' for i in range(1, 5))
        nav = "".join(f'<li><a href="c{i}.xhtml">Chapter {i}</a></li>' for i in range(1, 5))
        z.writestr("OEBPS/content.opf", f'<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" '
                   f'unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="id">'
                   f'golden-1</dc:identifier><dc:title>The Lantern Keeper</dc:title><dc:creator>Test Author</dc:creator>'
                   f'<dc:language>en</dc:language></metadata><manifest><item id="nav" href="nav.xhtml" media-type="'
                   f'application/xhtml+xml" properties="nav"/>{man}<item id="pic" href="pic.png" media-type="image/png"/>'
                   f'</manifest><spine>{spine}</spine></package>')
        z.writestr("OEBPS/nav.xhtml", f'<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="'
                   f'http://www.idpf.org/2007/ops"><body><nav epub:type="toc"><ol>{nav}</ol></nav></body></html>')
        for i, c in enumerate(chapters, 1):
            z.writestr(f"OEBPS/c{i}.xhtml", c)
        z.write(img, "OEBPS/pic.png")
    f["epub"] = p
    # Word
    import docx
    doc = docx.Document()
    doc.core_properties.title = "Word Sample"
    for i in range(1, 4):
        doc.add_heading(f"Chapter {i}", level=1)
        for k in range(5):
            para = doc.add_paragraph(_text(100 + i * 7 + k, 4))
            if k == 1:
                para.add_run(" Bold words.").bold = True
            if k == 2:
                para.alignment = 1
    p = os.path.join(d, "sample.docx")
    doc.save(p)
    f["docx"] = p
    # Markdown with verse and section breaks
    md = "# A Book of Small Things\n\n"
    for i in range(1, 4):
        md += f"# Chapter {i}\n\n" + "\n\n".join(_text(200 + i * 5 + k, 4) for k in range(5))
        md += "\n\n***\n\n" + _text(300 + i, 3) + "\n\n"
    p = os.path.join(d, "sample.md")
    open(p, "w", encoding="utf-8").write(md)
    f["md"] = p
    # Plain text, Chapter lines
    txt = "".join(f"Chapter {i}\n\n" + "\n\n".join(_text(400 + i * 9 + k, 5) for k in range(6)) + "\n\n"
                  for i in range(1, 6))
    p = os.path.join(d, "sample.txt")
    open(p, "w", encoding="utf-8").write(txt)
    f["txt"] = p
    # Plain text in Russian with chapter words
    ru = "".join(f"Глава {i}\n\n" + "Тихое утро над рекой. Хранитель маяка читал письмо. " * 30 + "\n\n" for i in range(1, 4))
    p = os.path.join(d, "russian.txt")
    open(p, "w", encoding="utf-8").write(ru)
    f["ru"] = p
    # HTML with a picture
    _png(os.path.join(d, "html_pic.png"), (120, 60, 50))
    html = "<html><head><title>Web Sample</title></head><body>" + "".join(
        f"<h2>Part {i}</h2>" + "".join(f"<p>{_text(500 + i * 3 + k, 4)}</p>" for k in range(5)) +
        ('<p><img src="html_pic.png"></p>' if i == 1 else "") for i in range(1, 4)) + "</body></html>"
    p = os.path.join(d, "sample.html")
    open(p, "w", encoding="utf-8").write(html)
    f["html"] = p
    # PDF with real text (keep pages / rebuild)
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    p = os.path.join(d, "sample.pdf")
    cv = canvas.Canvas(p, pagesize=letter)
    for pg in range(1, 13):
        cv.setFont("Times-Roman", 12)
        y = 720
        if pg in (1, 5, 9):
            cv.setFont("Times-Bold", 18)
            cv.drawString(72, y, f"Chapter {(pg + 3) // 4}")
            y -= 36
            cv.setFont("Times-Roman", 12)
        for line in re.findall(".{1,80}(?:\\s|$)", _text(600 + pg, 12)):
            cv.drawString(72, y, line.strip())
            y -= 16
            if y < 72:
                break
        cv.drawString(300, 40, str(pg))
        cv.showPage()
    cv.save()
    f["pdf"] = p
    _png(os.path.join(d, "front.png"), (30, 60, 90), (600, 900))
    _png(os.path.join(d, "back.png"), (90, 60, 30), (600, 900))
    f["front_img"] = os.path.join(d, "front.png")
    f["back_img"] = os.path.join(d, "back.png")
    return f


ALL_FORMATS = dict(fmt_pdf=True, fmt_impose=True, fmt_cover=True, fmt_epub=True, fmt_docx=True, fmt_html=True, fmt_txt=True)
PRINT_ONLY = dict(fmt_pdf=True, fmt_impose=True, fmt_cover=False, fmt_epub=False, fmt_docx=False, fmt_html=False, fmt_txt=False)


def scenarios(f):
    S = []
    add = lambda name, src, **kw: S.append((name, f[src], kw))         # noqa: E731
    add("01_epub_defaults_all_formats", "epub", **ALL_FORMATS)
    add("02_epub_6x9_quarto_perfect", "epub", page_size="Trade Paperback (6 x 9 in)", imp_layout="Quarto - 4 pages per side",
        sig_format="Perfect bound (every sheet separate)", drop_cap=True, ornament=True, running_heads=True,
        pn_mode="Roman front matter, 1 on first chapter", toc_dots=True, **PRINT_ONLY)
    add("03_epub_a5_octavo_booklet_matter", "epub", page_size="A5 (5.83 x 8.27 in)", imp_layout="Octavo - 8 pages per side",
        sig_format="Booklet (one signature)", chapter_label="CHAPTER I", title_case="UPPERCASE", chapter_start="Right-hand page",
        notes_pages=2, the_end=True, blank_pages_start=1, blank_pages_end=2, **PRINT_ONLY)
    add("04_txt_16mo_custom_sigs_marks", "txt", imp_layout="Sextodecimo - 16 pages per side", sig_format="Custom signature sizes",
        sig_custom="1, 1", flyleafs=1, sig_marks=True, sewing_marks=True, fold_side="Both sides", cut_marks=True,
        edge_marks=True, guillotine_marks=True, fore_edge_ticks=True, fore_edge_lines=True, **PRINT_ONLY)
    add("05_txt_small6_single_sided_rotate", "txt", imp_layout="Small book: 6 per side (3-folio signature)",
        printer_type="Single-sided (fronts and backs files)", rotate_paper=True, rotate_back=True, **PRINT_ONLY)
    add("06_md_zine", "md", imp_layout="Single-sheet zine: 8 pages, one side", page_size="Pocket (4 x 6 in)", **PRINT_ONLY)
    for n, lay in (("07a_petite", "Petite: 16 per side (4-folio signatures x 2)"), ("07b_small18", "Small: 18 per side (3-folio strips x 3)"),
                   ("07c_little20", "Little: 20 per side (3/3/4-folio signatures)"), ("07d_tiny32", "Tiny: 32 per side (4-folio strips x 4)"),
                   ("07e_mini60", "Mini: 60 per side (folio strips x 6)")):
        add(f"{n}_md", "md", imp_layout=lay, page_size="Pocket (4 x 6 in)", **PRINT_ONLY)
    add("08_epub_custom_size_number_wrap", "epub", page_size="Custom", custom_w=5.0, custom_h=7.0, pn_position="Custom position",
        pn_custom_x=50.0, pn_custom_y=50.0, pn_custom_over_text=True, pn_custom_wrap=True, **PRINT_ONLY)
    add("09_txt_range_rotation_both_files", "txt", imp_range="1-8", imp_source_rot="Rotate 90° clockwise",
        imp_files="Both aggregated & per-signature files", **PRINT_ONLY)
    add("10_epub_a4_placement", "epub", sheet_size="A4", sheet_unit="mm", imp_scaling="Stretch to fit",
        imp_position="Snug against binding edge", imp_fore=18.0, imp_binding=9.0, imp_top=12.0, imp_bottom=6.0,
        imp_offset_x=-3.0, imp_offset_y=4.0, **PRINT_ONLY)
    add("11_epub_cover_custom_paper", "epub", fmt_cover=True, fmt_pdf=True, fmt_impose=False, paper="Custom thickness (type it below)",
        paper_thickness=0.12, paper_thickness_unit="mm", cover_front_image=f["front_img"], cover_back_image=f["back_img"],
        cover_text_over_art=True, cover_align="Left", cover_pos=20.0, blurb="A short back-cover text for the golden test.")
    add("12_docx_keep_format", "docx", keep_format=True, fn_place="After their paragraph", **PRINT_ONLY)
    add("13_md_verse_breaks", "md", verse_style="Indented", scene_break="~ ~ ~", preserve_breaks=True, **PRINT_ONLY)
    add("14_txt_each_line", "txt", line_paragraphs="Each line is a paragraph", align="Left", hyph_lang="Off", **PRINT_ONLY)
    add("15_ru_chapter_words", "ru", book_language="ru", chapter_words="Глава", **PRINT_ONLY)
    add("16_pdf_keep_quarto", "pdf", pdf_mode="Keep the pages as they are", imp_layout="Quarto - 4 pages per side", **PRINT_ONLY)
    add("17_pdf_rebuild", "pdf", pdf_mode="Rebuild as an editable book", **PRINT_ONLY)
    add("18_html_pictures", "html", include_images=True, **ALL_FORMATS)
    add("19_epub_fonts_titles", "epub", font_family="EB Garamond", heading_font="Cinzel", body_size=11.0, line_spacing=1.5,
        tp_align="Left", ch_align="Right", chapter_sink=1.0, toc=True, toc_numbers="Chapter N:", toc_case="UPPERCASE",
        bookplate="Separate page", **PRINT_ONLY)
    add("20_epub_page_numbers_roman_top", "epub", pn_position="Top outside", pn_style="Dashes",
        pn_numerals="Uppercase Roman (I, II, III)", pn_hide_openers=True, running_heads=True, **PRINT_ONLY)
    return S


def _norm(t):
    return re.sub(r"\s+", " ", t or "").strip()


def _h(t):
    return hashlib.sha1(t.encode("utf-8")).hexdigest()[:16]


def describe(path):
    ext = os.path.splitext(path)[1].lower()
    d = {"kind": ext[1:]}
    if ext == ".pdf":
        from pypdf import PdfReader
        r = PdfReader(path)
        d["pages"] = len(r.pages)
        d["sizes"] = sorted({f"{round(float(p.mediabox.width), 1)}x{round(float(p.mediabox.height), 1)}" for p in r.pages})
        texts = []
        fonts = set()
        for p in r.pages:
            try:
                texts.append(_h(_norm(p.extract_text())))
            except Exception as e:                              # (recorded, not hidden)
                texts.append(f"ERR:{type(e).__name__}")
            try:
                res = p.get("/Resources") or {}
                for _k, fo in (res.get("/Font") or {}).items():
                    nm = str(fo.get_object().get("/BaseFont", ""))
                    fonts.add(re.sub(r"^/?[A-Z]{6}\+", "", nm).lstrip("/"))
            except Exception:
                pass
        d["page_text"] = texts
        d["fonts"] = sorted(fonts)
    elif ext in (".epub", ".docx"):
        from bs4 import BeautifulSoup
        parts = {}
        with zipfile.ZipFile(path) as z:
            for n in sorted(z.namelist()):
                if n.endswith((".xhtml", ".html", ".htm")) or n == "word/document.xml":
                    txt = BeautifulSoup(z.read(n), "html.parser").get_text(" ")
                    parts[re.sub(r"[0-9a-f]{8,}", "#", n)] = _h(_norm(txt))
                elif n.endswith((".png", ".jpg", ".jpeg", ".gif")):
                    parts[n] = "img:" + hashlib.sha1(z.read(n)).hexdigest()[:12]
        d["parts"] = parts
    elif ext in (".html", ".htm"):
        from bs4 import BeautifulSoup
        raw = open(path, "rb").read()
        d["text"] = _h(_norm(BeautifulSoup(raw, "html.parser").get_text(" ")))
    elif ext == ".txt":
        d["text"] = _h(_norm(open(path, encoding="utf-8", errors="replace").read()))
    else:
        d["bytes"] = os.path.getsize(path)
    return d


def build_all(out_dir):
    fx = make_fixtures(os.path.join(out_dir, "fixtures"))
    scratch = os.path.join(out_dir, "scratch_home")
    os.makedirs(scratch, exist_ok=True)
    env = dict(os.environ, HOME=scratch, APPDATA=scratch, BOOKFORGE_NO_UPDATE_CHECK="1", PYTHONUTF8="1")
    man = {}
    for name, src, preset in scenarios(fx):
        od = os.path.join(out_dir, "builds", name)
        os.makedirs(od, exist_ok=True)
        pp = os.path.join(out_dir, "builds", name + ".preset.json")
        json.dump(preset, open(pp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        r = subprocess.run([sys.executable, os.path.join(ROOT, "BookForge.py"), "--cli", src, od, pp], env=env,
                           capture_output=True, text=True, timeout=1800)
        files = {}
        for base, _dirs, fs in os.walk(od):
            for fn in sorted(fs):
                if fn.endswith("log.txt"):
                    continue
                full = os.path.join(base, fn)
                files[os.path.relpath(full, od).replace(os.sep, "/")] = describe(full)
        log = ""
        lp = os.path.join(od, "BookForge log.txt")
        if os.path.exists(lp):
            log = open(lp, encoding="utf-8", errors="replace").read()
        man[name] = {"exit": r.returncode, "files": files, "log_errors": [l for l in log.splitlines() if "Traceback" in l or "Error" in l][:5]}
        print(f"{name}: exit {r.returncode}, {len(files)} files", flush=True)
    return man


def compare(a, b):
    diffs = []
    for name in sorted(set(a) | set(b)):
        if name not in a or name not in b:
            diffs.append(f"{name}: only in {'new' if name in b else 'baseline'}")
            continue
        x, y = a[name], b[name]
        if x["exit"] != y["exit"]:
            diffs.append(f"{name}: exit {x['exit']} -> {y['exit']}")
        for fn in sorted(set(x["files"]) | set(y["files"])):
            if fn not in x["files"] or fn not in y["files"]:
                diffs.append(f"{name}/{fn}: file {'added' if fn in y['files'] else 'missing'}")
            elif x["files"][fn] != y["files"][fn]:
                fx, fy = x["files"][fn], y["files"][fn]
                keys = [k for k in set(fx) | set(fy) if fx.get(k) != fy.get(k)]
                diffs.append(f"{name}/{fn}: differs in {sorted(keys)}")
    return diffs


if __name__ == "__main__":
    sys.path.insert(0, ROOT)
    mode, out = sys.argv[1], sys.argv[2]
    if mode == "make":
        m = build_all(out)
        json.dump(m, open(os.path.join(out, "manifest.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(f"{len(m)} scenarios; {sum(len(v['files']) for v in m.values())} output files described")
    elif mode == "check":
        base = json.load(open(os.path.join(out, "manifest.json"), encoding="utf-8"))
        new = build_all(sys.argv[3])
        json.dump(new, open(os.path.join(sys.argv[3], "manifest.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        d = compare(base, new)
        print("\n".join(d) if d else "IDENTICAL: every scenario's outputs match the baseline manifest")
        sys.exit(1 if d else 0)
