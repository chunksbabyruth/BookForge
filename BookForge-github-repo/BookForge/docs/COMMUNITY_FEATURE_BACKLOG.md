# BookForge community feature backlog (BF-001 – BF-021)

Development tracker for the Master Development Spec (2026-11-11). Users' own words: GitHub issues #6, #7, #8 and a
Reddit tester's v1.7 report (kept in the project notes, not in the repository).

Baseline: GitHub `main` = `fe3df02` = tag `V1.8.1`, `APP_VERSION = "1.8.1"`, `BUILD_DATE = "2026-10-29"`.
Version 2.0.0 (approved 2026-11-12: this work - 8 phases - is the 2.0 update): `APP_VERSION = "2.0.0"`,
`BUILD_DATE` = the date of the latest phase, `version_info.txt` 2.0.0.0. Not released, not tagged.
Phase 0 (audit): 2026-11-11. Phase 1 (BF-017, BF-021): 2026-11-11, branch `phase1-bf017-reliability`.
Phase 2 (BF-007, BF-008, BF-011, BF-012, BF-013 + the five Phase 1 findings): 2026-11-12, branch
`phase2-ao3-html-notes` (based on the Phase 1 branch).
Phase 3 (BF-014, BF-015, BF-016, BF-018): 2026-11-12, branch `phase3-pdf-ocr-footnotes`.
Phase 4 (BF-001, BF-002 + addendum, BF-009, BF-010): 2026-11-13, `phase4-multilingual-fonts-emoji`.
Phase 5 (BF-003): 2026-11-17, `phase5-page-number-position`. Phase 6 (BF-005, BF-006): 2026-11-17,
`phase6-guillotine-signature-marks`. Phase 7 (BF-004): 2026-11-17, `phase7-number-text-wrap`. Review of Phases 1-7:
2026-11-17, `review-phases-1-7`. Phase 8 (BF-019, BF-020, final quality gate): 2026-11-17,
`phase8-release-readiness`; `bookforge-2.0` = the latest phase. Each branch builds on the one before.

Status words: Not audited / Already works / Bug reproduced / Partial / Feature missing / In progress /
Implemented & tested / Needs approval / Blocked (needs input).

| ID | Item | Phase | Status | Decision needed |
|---|---|---|---|---|
| BF-001 | Own chapter / part keywords, any language | 4 | **Implemented & tested** (Phase 4): "Chapter words" / "Part words" lists (any language; # = the number, * = a word in front), presets for 11 book languages, Auto detection; a sentence on a line of its own is no longer a chapter, a single Part line is kept. Tests: `test_language_chapters_200.py` | — |
| BF-002 | Multilingual support | 4 + review | **Implemented & tested** (Phase 4, completed in the review): the interface in 11 languages (Settings & storage > Interface language; every window, dialog, message, printing note and log line - 1,142 + 343 texts), a book language that also writes the chapter number lines. Limits: machine translations (native review needed); Hindi, Bengali and Shahmukhi are not shaped in the PDF; no CJK line-breaking rules; Arabic not shaped. Tests: `test_i18n_200.py`, `test_review_i18n_200.py`, `test_language_chapters_200.py` | Shaping (new dependency), CJK line breaking, native review, translated book words (Contents, Notes, THE END) |
| BF-003 | Custom page-number position (% from fold / top, mirrored or not) | 5 | **Implemented & tested** (Phase 5): "Custom position" - % of the finished page across from the spine and down from the top, mirrored on facing pages or measured from the left edge; inside the text area only when allowed (then printed over the text). Word keeps its numbers in the header or footer (said in the notes). Tests: `test_page_number_custom_200.py` | "Rule above" with a custom position; Word |
| BF-004 | Text flows around the page number (CSS float) | 7 | **Implemented & tested** (Phase 7, opt-in, approved design): text runs beside the number on the wider side and full width above / below it, a clearance away, same baselines; less than the narrowest width (1.5 in): below it; pictures, tables and drop caps go below it at their size; a page that needs its whole text area has no number there (named in the notes). Print PDF, preview and sheets only. Tests: `test_number_wrap_200.py` | Pages that need the whole text area: no number (now) or a smaller picture? |
| BF-005 | Guillotine mark X pt beyond the last ink | 6 | **Implemented & tested** (Phase 6, approved: rendered ink, whole book): one furthest safe cut per edge, X pt beyond the ink of every page (rendered with pdfium), on the outside of each signature; an edge with no room is left out and named in the notes; the spine is never cut. Tests: `test_guillotine_marks_200.py` | — |
| BF-006 | Horizontal cut marks at the outside edge of each signature | 6 | **Implemented & tested** (Phase 6, both kinds as approved): short fore-edge ticks and/or head and tail lines across the sheet; never on a fold or the paper edge (named in the notes). Tests: `test_guillotine_marks_200.py` | Tick style; marks on folds; the placement window |
| BF-007 | AO3 site chrome leaks into chapters | 1 | **Implemented & tested** (Phase 2): browser-saved AO3 work pages (complete or HTML only) and whole pages pasted as text keep only the work (tags, title, author, summary, notes, chapters, end notes); menus, Actions, kudos, comments, the comment box, bookmark form and footer left out; story text never searched. Follows the existing *Remove … AO3 boilerplate* tick box | — |
| BF-008 | Author notes gathered into an appendix | 2 | **Implemented & tested** (Phase 2, opt-in): *Collect at the end of the book* — an "Author's Notes" section after the story, per chapter, in order, each note once, in the contents; all formats. Existing three choices unchanged | Heading text, placement (after THE END), grouping: confirm |
| BF-009 | Ordered fallback fonts chosen by the user | 4 | **Implemented & tested** (Phase 4): "Fonts for missing characters" (Layout > Text) tried in your order before the computer's own; a font that can't be used is named in the log. Tests: `test_fonts_emoji_200.py` | — |
| BF-010 | Emoji disappearing | 4 | **Implemented & tested** (Phase 4): emoji kept with joining sequences, skin tones, flags and keycaps; "Emoji in the PDF" (Automatic: colour pictures from the computer's colour emoji font when there is one) - no new dependency; joined emoji the font can't draw are drawn as their parts (said in the notes). Tests: `test_fonts_emoji_200.py` | Confirm the Automatic rule |
| BF-011 | Imported images / GIFs omitted | 2 | **Implemented & tested** (Phase 2) for HTML files: local PNG/JPEG/WebP/GIF (saved folder, URL-encoded, file://, data:) in their place in the text; animated GIF = one still frame in print, animated in EPUB/web page; missing / remote / damaged pictures named in a warning, never downloaded; a note when *Include pictures* is off. Paste box stays plain text | Rich (formatted) paste; same handling for EPUB sources? |
| BF-012 | Source text colours lost | 1 | **Implemented & tested** (Phase 2): with *Keep the source's formatting* on, AO3 work-skin and page class colours (also set on message boxes, nested spans) reach preview, PDF, Word, projects; site colours / near-white text / a page's whole-page frame never printed. Off: as before | — |
| BF-013 | Chats / emails / forums flatten | 2 | **Implemented & tested** (Phase 2, readable reading order, not pixel layout): names / times / header lines the stylesheet shows on lines of their own are kept apart; boxes keep their look (keep format on); tables one line per row; nested boxes in order | Anything beyond reading order (bubbles, borders, columns)? |
| BF-014 | Rebuilt PDF: picture duplicates text | 1 | **Implemented & tested** (Phase 3): a scan with an OCR layer (invisible text, or text under the picture) gives its text once and no page picture; cropped pictures come in cropped (no hidden words) and in place; pictures in form XObjects in place; plain page backgrounds left out; pictures with words printed on them kept with a log note; figures and screenshots of words next to real text unchanged. Keep-as-is untouched | Pictures inside scanned pages can't be separated (Keep as is) |
| BF-015 | Scanned-PDF OCR experience | 2, 9 | **Implemented & tested** (Phase 3 guidance; Phase 9 built-in OCR): with *Recognize text in scanned pages (OCR)* the scanned pages of a rebuilt PDF are read with Tesseract when it is installed (never bundled, never required; offered when a scan is met; install help when missing; language from the book; progress, Cancel, cache; the PDF is never changed). Figures inside scans still can't be separated. tests/test_ocr_200.py |
| BF-016 | PDF footnotes placed unpredictably | 2, 9 | **Implemented & tested** (Phase 3 recovery; Phase 9 placement): footnotes of Word files and rebuilt PDFs are kept as footnotes and printed at the foot of the page their paragraph ends on (next page when full; long notes and text flowing around page numbers: after the paragraph). Setting *Footnotes*: Bottom of the page / After their paragraph. tests/test_footnotes_200.py |
| BF-017 | Typesetting "hangs" 20+ min | 1 | **Implemented & tested** (Phase 1): very slow typesetting of long paragraphs fixed (time and memory grew with the square of a paragraph's length); progress (step, page, time) and Cancel added. The tester's own file was never available, so their exact run is not reproduced (see notes) | — |
| BF-018 | DOCX / TXT / Markdown formatting & Unicode | 1 | **Implemented & tested** (Phase 3, with richer fixtures): Word super/subscript, capitals, Insert > Symbol, footnotes / endnotes, text boxes, page breaks; Markdown headings (also underlined), quotes, code blocks, tables, pictures, escapes, links, hard breaks, HTML tags, entities; text files in UTF-16 or Cyrillic / Greek code pages. Unicode was already kept for UTF-8 files; TXT gets no invented styling | Tester's own files would still help |
| BF-019 | Typography presets (optional) | 8 | **Implemented & tested** (Phase 8, approved): File > Save typography preset / Apply typography preset - fonts, sizes, line spacing, alignment, indents, drop caps, chapter and title styles, hyphenation, scene breaks and verse only; nothing else changes (also from a whole-settings preset). Found and fixed: whole-settings presets no longer carry a book's dedication, notes, back-cover text, cover pictures or language into another book (1.8.1 did). Tests: `test_presets_paper_200.py` | — |
| BF-020 | More paper choices / 80 gsm | 8 | **Implemented & tested** (Phase 8, approved): 80 gsm is a weight, not a sheet size (custom printer paper sizes already existed). Added "21 lb / 80 gsm (0.0042 in)" and "Custom thickness" (one sheet, in or mm); the four 1.8.1 papers are unchanged. The spine estimate now counts the blank pages an imposition binds in (padding, flyleafs); a measured spine width always wins. Tests: `test_presets_paper_200.py` | — |
| BF-021 | "Typesetting pages" wording | 1 | **Implemented & tested** (Phase 1): "Typesetting pages (this can take a while for long books)..." | — |
| #11 | Page design for page numbers and page content: one design for chapter title pages, one for odd and one for even pages; the text flows around or goes through the number (GitHub issue #11, Duke-Archibald) | 2.6.0 | **Implemented & tested** (2.6.0, Phases 1-8): Page Design → Page designs; the page designer's Chapter title page / Odd pages / Even pages tabs (the number as an item, fields, layers, Shows on, the text area as the margins), the text flowing around a designed number, Single pages (any one page changed, found again by its words), Book flow (numbers and checks), flow fixes, Save design / Use a saved design. Automatic = 2.4.0 on 183 comparison books. Also in 2.6.0, asked for alongside it: Forgemaster, a no-AI checker that finds and fixes problems across every BookForge setting (49 checks, Finish my book, Make it fit, Print checklist, a spelling check for English books; your own settings locked; Undo). | — |

## Phase 1 notes (BF-017, BF-021)

- Root cause (reproduced, measured on the unchanged 1.8.1 code): ReportLab works out the lines of the whole rest
  of a paragraph again on every page the paragraph continues on, so time and memory grow with the square of its
  length. One paragraph of 80,000 words: 344 s, 2.2 GB. A chat log / poem of 12,000 lines joined with line breaks:
  456 s, 4.8 GB (on a machine with less memory this swaps and takes far longer). A 200,000-letter word without
  spaces: 129 s; 80,000 CJK characters without spaces: 65 s. Normal books are not affected (20,000 paragraphs,
  10,782 pages: 43 s), repeating a build in one session doesn't slow down, and no endless loop or frozen window
  was found (typesetting runs in a thread).
- Fix: `bf_pdf.LongParagraph` continues such a paragraph in pieces of 80 lines made by ReportLab's own split code.
  After: 80,000 words 9.9 s / 92 MB; 12,000 lines 10.3 s / 135 MB; the long word 5.3 s; the CJK text 7.8 s.
  Output checked against the old code on 41 book / settings combinations: books without very long paragraphs
  give the same PDF drawing commands byte for byte; books with them have every character, line and picture at the
  same place (to 0.001 pt) and render the same - except 2 lines in a justified 178-page chat log with wrapped and
  empty lines, which ReportLab's old way had justified 0.73 pt past the right margin and which now end at the
  margin like every other line. Paragraphs whose lines have different heights (words set bigger than the text)
  are continued the old way (not sped up).
- Progress and Cancel: the status line shows the step, the page reached and the time so far; Cancel (shown only
  while a preview or build is made) stops at the next page. A cancelled preview saves nothing (its temporary
  folder is removed); a cancelled build has written nothing to the output folder (a folder made for it is
  removed if still empty). Once the pages are finished the files are saved without stopping. No time limit.
- Tests: `tests/test_typesetting_reliability.py`.

## Found while doing Phase 1 (fixed in Phase 2 at your request)

| Found | What happened | Phase 2 |
|---|---|---|
| PDF engine used from two threads | Reading a PDF source (in the background) while the preview window draws pages can crash BookForge: 1 segmentation fault in 7 stress runs of thousands of overlapping calls | Fixed: every pdfium use goes through one lock (bf_pdfin.PDFIUM_LOCK), a page at a time; 12 stress runs, no crash |
| Long links / words run off the page | A link or word with no spaces longer than a line (e.g. a 150-character URL) is drawn on one line past the page edge, so it is cut off in print; a 100,000-character link took 43 s and 1.8 GB | Fixed: a paragraph with a link wider than a line is set without hyphenation, so the link breaks at each line end; the log says so |
| Empty line at the top of continued poems / chat logs | When a paragraph with line breaks (verse, chat logs) continues on a new page, ReportLab starts that page with an empty line | Fixed: the line break ReportLab put first is dropped; the same lines in the same order (a few pages fewer); the source's own empty lines stay |
| Indent wider than the text | An editor indent (up to 2 in) wider than the text area (e.g. on a very small custom page) puts one word per line: 20 short quotes = 264 pages | Fixed: such indents are made smaller so the text keeps 1 in (20 quotes: 264 -> 47 pages); the log says so; ordinary indents unchanged |
| Chapter title longer than a page | A 2,000-word chapter title stops the build with ReportLab's "LayoutError: Flowable ... too large" (the contents table) | Fixed: the contents page shortens such an entry with "..." (the chapter keeps its whole title); the log says so |

## Phase 2 notes (BF-007, BF-008, BF-011, BF-012, BF-013)

- Four ways an AO3 work arrives, told apart: AO3's own *Download > HTML* (read as before, already clean); a page
  saved with the browser's *Save Page As, complete* (page + `_files` folder: pictures and the site's CSS there) or
  *HTML only* (no folder: pictures named as missing); the whole page copied and pasted (plain text: the site's own
  lines are cut only at its fixed blocks - Actions, Post Comment, Footer - when several of them are there); and
  pasted story text (as before). Rich (formatted) paste isn't possible: the paste box is plain text.
- Pictures (HTML files): *Include pictures from the source* (off as standard, no new toggle) decides; with it off
  the text is exactly as before and a note says how many pictures the page has.
- Colours: AO3 pages use only their work skin (`#workskin ...` rules), never the site's skin (light or dark).
  Other pages: class rules and class rules inside boxes; tag-only rules (`p {color}`), near-white text and a box
  holding most of the page's text (a site's frame) are the page's normal look and are not kept (that rule also
  keeps a frame's margin, centring or font off ordinary text).
- Author's notes collected at the end: the work-level notes stay on the work-info pages; the chapter notes
  (start, end) and the work's end notes (they belong to the last chapter) go to the section; AO3's "(See the
  end of the chapter for more notes)" lines aren't needed there.
- Tests: `tests/test_print_fixes.py`, `test_ao3_pages.py`, `test_source_pictures.py`, `test_source_colours.py`,
  `test_html_layouts.py`, `test_notes_appendix.py`.

### What web pages can't carry over (stays manual)

| Source / CSS | What happens |
|---|---|
| Pixel layout: columns, grids, flex rows, absolute positions, bubbles side by side | Read in reading order, one block after another |
| Borders, backgrounds, rounded boxes, shadows | Not printed (text only) |
| Indentation made of spaces / `&nbsp;` | Collapsed like any spaces |
| `font-weight` / `font-style` set by CSS classes (not `<b>`/`<i>`) | Not kept (tags are) |
| Selectors with attributes, pseudo-classes or pseudo-elements (`[data-x]`, `:hover`, `::before` content) | Ignored |
| Colours from `body`/`p`/`div` tag rules outside an AO3 work skin | Ignored on purpose (site / dark-mode colours) |
| Remote stylesheets, fonts and pictures | Never downloaded |
| Web fonts (`@font-face`) | Not loaded; an installed font with that name is used if there is one |
| Scripts, SVG drawings, MathML | Skipped (scripts never run) |
| iframes, video, audio | Not loaded (only fallback text written inside them is read) |
| Forms on other sites' pages | Labels and button captions are read as text (AO3 pages: left out) |
| EPUB sources | Keep their 1.8.1 handling (class colours; pictures after their paragraph) - see decisions |
| Pasted text | Plain text only (no colours, pictures or styles) |

## Phase 3 notes (BF-014, BF-015, BF-016, BF-018)

- PDFs keep positions, not meaning. BookForge now tells pictures apart by what the PDF itself says: text that is
  invisible or covered by a picture is an OCR layer (the picture is the scan of that text); a picture's clipping
  path says which part shows; a form XObject's matrix says where its pictures are. What it can't know: a figure
  inside a scanned page (it is part of the page picture), words drawn as pictures vs nearby text saying the same
  (both kept), vector drawings (lines and shapes: only their words come in - named in the log).
- Footnotes are recovered by position and size: small type at the page bottom, a marker (number, *, dagger...)
  set smaller and raised in the text. A note is matched to the first unused marker with the same sign on its page
  (or, for a note going on from the page before, the pages before). Ambiguous cases are reported, not guessed:
  unmatched notes stay after their page's text with a WARNING. Notes print as ordinary paragraphs after the
  paragraph with their marker, the number raised.
- Word: footnotes follow their paragraph like PDF notes; endnotes go to the end of the book. Symbol-font
  characters map to Unicode; Wingdings only for common bullets, boxes, ticks and faces; others are named.
- Text files: UTF-8 as before; UTF-16/32 (with or without the mark); an 8-bit file stays Windows Western (as
  before) unless its accented letters only make sense as Cyrillic or Greek (cp1251, KOI8-R, cp1253). The log
  says how a non-UTF-8 file was read.
- Tests: `tests/test_pdf_rebuild_fidelity.py`, `tests/test_docs_fidelity.py`.

### Found while doing Phase 3

| Found | What happened | Done |
|---|---|---|
| pypdf 7 and turned pages | "Keep the pages as they are" with a turned (rotated) page raised pypdf's DeprecationError with pypdf 7.0 (the version the workflows install today) | Fixed (same output with pypdf 6 and 7) |
| Tk 9.0 and the contents editor | 4 checks of test_matter_180 (typing in Specific Text Edit's contents page) fail with Tk 9.0 - also on 1.8.1 | Not changed: the workflows' Python 3.12 has Tk 8.6; needs a look before moving to Tk 9 |

### What stays manual / limits (Phase 3)

| Source | What happens |
|---|---|
| Pictures that are part of a scanned page (OCR'd) | Not separated: the page's text is used; choose Keep the pages as they are to print such pages exactly |
| Vector drawings (charts, diagrams, table borders drawn with lines) | Only their words come in; named in the log |
| PDF footnotes | After the paragraph with their marker, as ordinary paragraphs (no page-bottom footnotes); unmatched ones after their page's text with a warning |
| PDF superscripts that aren't raised (same size, same baseline) | Stay plain text |
| Two-column PDFs | Unchanged (best effort reading order) |
| Word small caps, highlighting, text boxes inside tables, comments, headers / footers | Not kept / not imported (headers and comments on purpose) |
| Wingdings / Webdings symbols without a Unicode letter | Left out, named in a warning |
| Markdown nested quotes, lists inside quotes, indented (4-space) code, footnote syntax [^1] | Read as plain paragraphs |
| Text files in code pages other than Western / Cyrillic / Greek (e.g. Central European cp1250, Japanese Shift-JIS) | Read as Western (as before); save them as UTF-8 |
| Plain text colours / fonts | None (a text file has none) |

## Phases 4-7 and the review (summary)

- Phase 4 (BF-001, BF-002, BF-009, BF-010): chapter / part words in any language, a book language, the interface
  in 11 languages (`bf_i18n`: every text in `locales/en.py`, translations in `locales/<language>.py`), fonts for
  missing characters in your order, colour emoji pictures from the computer's colour emoji font (no new
  dependency). English book models and PDFs unchanged.
- Phase 5 (BF-003): "Custom position" for page numbers. Phase 6 (BF-005, BF-006): guillotine marks from the
  rendered ink of every page; fore-edge ticks and head / tail lines. Phase 7 (BF-004): text flowing around a page
  number inside the text area (opt-in). Each phase: the option off gives exactly the earlier PDFs.
- Review of Phases 1-7: 234 messages, notes and labels that stayed in English were made whole sentences and
  translated; information notes are no longer labelled WARNING; PDFs unchanged.

## Phase 8 notes (BF-019, BF-020, final quality gate)

- BF-019: typography presets are a separate file kind (`"bookforge_typography_preset": 1` plus
  `bf_core.TYPOGRAPHY_KEYS`); applying one sets only those keys, type-checked, through the same path as loading
  settings, so the book, its edits and every other setting stay. Found in the audit: whole-settings presets
  saved the book's dedication, notes, back-cover text, cover pictures and language (1.8.1 too) - now never saved
  or applied (`BOOK_KEYS`).
- BF-020: gsm is a weight; BookForge asks for the thickness (a sheet's caliper), never derives it from gsm.
  The spine is (book pages + blank pages the imposition binds in) / 2 x thickness; small-format layouts count the
  book's pages only; a measured spine width always wins. Projects from before have no custom thickness and keep
  their paper. Measured: a 138-page book in folio with 4 + 4 flyleaf pages and 2 padding pages: 0.276 in
  (1.8.1) -> 0.296 in.
- Final gate (results in the Phase 8 review document): every tests/test_*.py on Linux and Windows Python 3.12;
  40 projects saved by BookForge 1.5.0, 1.6.0, 1.7.0, 1.8.0 and 1.8.1 opened and built by 1.8.1 and by 2.0 and
  compared; source -> model -> edit -> save -> reopen -> preview -> print PDF -> imposed PDF -> EPUB / Word /
  web page / text for 7 kinds of source; the Windows exe and the Linux package built and smoke-tested. macOS
  can't be built or run here (GitHub's macOS runner does it).

## Decision log

| Date | ID | Question | Decision |
|---|---|---|---|
| 2026-11-11 | BF-002 | Documents only or translated interface? Which languages? Arabic shaping (new dependency)? | Phase 4: full interface in 11 languages + book language (approved). Phase 9: shaping (uharfbuzz), bidi (python-bidi), CJK line breaking, book words in the book's language done; native review of translations still pending |
| 2026-11-11 | BF-003 | % of the full physical page or of the text area? Origin = fold (spine) edge, mirrored on left pages? | Phase 5: % of the finished page, from the spine, mirrored or not (approved) |
| 2026-11-11 | BF-004 | Approve a design for text flowing around the number (pagination change) | Phase 7: design approved (wider side, skip under 1.5 in, non-text parts below at their size) |
| 2026-11-11 | BF-005 | "Last coloured pixel" = rendered ink or the content box? Which edges? Full-bleed pages? | Phase 6: rendered ink, whole book, an edge with no room left out and named (approved) |
| 2026-11-11 | BF-006 | Short ticks or a full horizontal rule? Outside edge of the folded signature only? | Phase 6: both - short ticks and head / tail lines (approved) |
| 2026-11-11 | BF-008 | Appendix heading and style; per-chapter grouping? | Phase 2 proposal: heading "Author's Notes", after THE END, a new page, grouped per chapter under its name, notes set apart; opt-in fourth choice. Confirm |
| 2026-11-11 | BF-010 | Keep emoji joining sequences (ZWJ) — changes how text is cleaned | Phase 4: kept (approved); Automatic colour emoji rule to confirm |
| 2026-11-11 | BF-015 | OCR guidance only, or built-in OCR (dependency, licence, size)? | Phase 9: Tesseract when installed, not bundled, never mandatory (approved) |
| 2026-11-11 | BF-017 | Huge paragraphs without line breaks: leave the look as is, or allow splitting? | Resolved in Phase 1 without changing the look (pieces keep the same lines and pages) |
| 2026-11-11 | BF-018 | Need the tester's file or steps | Phase 3 found and fixed real gaps with richer synthetic files; the tester's files would still help |
| 2026-11-11 | BF-019 | Build typography-only presets? | Phase 8: build typography-only presets (approved); fix presets carrying book content (approved) |
| 2026-11-11 | BF-020 | 80 gsm in the list, a custom gsm box, a caliper box, or a sheet size? | Phase 8: 80 gsm in the list + a custom thickness box (approved); count imposition blank pages for the spine (approved) |
| 2026-11-11 | all | Push the feature branch to GitHub (needs your OK and access) or keep delivering patches? | Pending |
| 2026-11-11 | (found) | Lock around pdfium; long links running off the page; empty line atop continued poems: fix in a later phase? | Fixed in Phase 2 (all five) at your request |
| 2026-11-12 | BF-011 | Rich (formatted) paste - a new paste box that keeps colours and pictures from the clipboard? | Pending |
| 2026-11-12 | BF-011/013 | Give EPUB sources the same picture placement and layout handling as HTML files? | Pending |
| 2026-11-12 | BF-008 | Word document: list the collected notes in its contents too (no page reference)? | Pending |
| 2026-11-12 | BF-016 | PDF / Word footnotes: after their paragraph (Phase 3), at the chapter's end, or real page-bottom footnotes (pagination change)? A smaller note style? | Pending |
| 2026-11-12 | BF-014 | Pictures with words printed on them: keep both (now) or one? | Pending |
