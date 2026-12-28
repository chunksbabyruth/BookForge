# BookForge — task tracker & resume notes

Spec: "BookForge — Fold-Line Bug, Feature Parity Audit, Chapter UI, Fonts, and Full Regression Testing"
(user-supplied, 7 sections + non-negotiable rules). Follow phases IN ORDER. Ask before any substantial
chapter-UI redesign.

Status legend: [ ] todo  [~] in progress  [x] done  [!] blocked / needs user

## Resume instructions (for Claude, if a session ends mid-way)
- Source of truth for code: latest repo zip delivered = BookForge-github-repo.zip (v1.3).
  Sandbox copies (may be lost between sessions): /home/claude/bookforge (dev), /tmp/repo/BookForge (repo copy).
  If lost: unzip BookForge-github-repo.zip from the user (ask them to re-upload) into /home/claude/bookforge.
- Windows build: Wine + standalone CPython 3.12 at /opt/winpy (python-build-standalone), PyInstaller.
  Recreate: apt install wine64; download cpython-3.12.x-x86_64-pc-windows-msvc-install_only from
  github.com/astral-sh/python-build-standalone releases; pip install pyinstaller reportlab pypdf
  beautifulsoup4 pillow python-docx pyphen fonttools. Build flags: see build_exe.bat / workflow.
- Test inputs uploaded by user: End_of_the_Line.epub (AO3), a reference imposed PDF,
  On_the_Making_of_Man_-_Imposed_for_binding.pdf (BookForge output).

## Phase 1 — Inspection
- [x] T1.1 Repo state: sandbox code == delivered v1.3 zip (all 8 .py identical). User's LOCAL git status is not visible from here -> ask user to run `git status` before applying changes.
- [x] T1.2 Fold lines: ROOT CAUSE found (see findings log F1)
- [x] T1.3 Imposition parity audit: see F2 (live app UI + its source)
- [x] T1.4 Chapter workflow: bugs B1-B3 (EPUB) and P1-P3 (pasted text) found, see F3. [!] AO3 85682851 unreachable (HTTP 525) -> need user's local copy
- [x] T1.5 Fonts: see F4
- [x] T1.6 No automated test suite exists (only ad-hoc scripts); packaging = PyInstaller (build_exe.bat, GitHub Actions workflow, Wine locally)

## Phase 2 — Report findings, ask approval for chapter UI
- [x] T2.1 Findings report delivered. User reply: repo re-uploaded (IDENTICAL to v1.3, no local changes); AO3 85682851 supplied as HTML; UI change approved IN PRINCIPLE but user wants options presented if there are several -> present options before building UI (T3.4).

## Phase 3 — Implementation (after approval where needed)
- [x] T3.1 Fold-line fix DONE: bf_impose.fold_plan records per-fold guides (face on top before each fold), _fold_line draws them; new setting fold_side (Inside default/Outside/Both) in Output > Marks. Verified: tests/test_impose.py (37/37 PASS) + visual compare with reference sheet 1.
- [x] T3.2 Parity fixes DONE: D2 rotate paper = re-layout on turned paper; D3 edge marks outermost folio only; D4 page range sorted/dedup/reversed/fallback; D5 57 reference paper sizes (+A2) and cm unit. (bf_build flip note adjusted.)
- [x] T3.3 Chapter-detection fixes DONE (bf_core.py), all verified:
      EotL EPUB 35->28, Ulmo HTML 1->22, Ulmo paste 24->22, EotL paste 81->28; Grimms 62 / Gregory 33 unchanged.
      Fixes: AO3 labels not chapters (AO3_LABEL_RE); number-words-only chapter labels; "Chapter N." paragraphs
      when headings give <=1 chapter (PARA_CHAPTER_RE); EPUB toc.ncx/nav check demotes in-story headings;
      see-end-notes line (+label) -> note; AO3 Preface/title pages -> work info/summary/notes; long tag lists
      kept as work info; "Rating:"+value lines joined in pasted text; pasted note labels open notes (front:
      until next label/heading; chapter-start: 1 paragraph unless a "Chapter Text" line exists; end notes:
      to next chapter); un-numbered "Chapter ..." lines ignored when most chapters are numbered;
      text-loss edge case fixed (one-line chapter swallowed as a title - pre-existing in v1.3).
      Text preservation: Ulmo story 23,166 words identical & in order; EotL: no duplicated words (only AO3
      chrome/labels removed or turned into note headings).
- [x] T3.4 Chapter UI = option B (user chose): new "2 Chapters" tab (bf_theme TABS + BookForge._tab_chapters).
      Plain-language "How are chapters marked?" (same internal split_mode values), table (Print tick, #, title,
      Starts with..., Words), inline rename, skip, move, NEW Merge into previous (heading goes back into the text
      as heading or line, Chapter.heading_kind), Undo all changes, preview pane, summary line. Edits protected:
      re-detect asks; build asks when source/settings changed after edits (was: silently discarded).
      Source tab now = input + cleanup + section breaks + "Next" button. Verified gui_test5 (xvfb): auto-detect,
      edits reach the PDF Contents.
- [x] T3.5 Fonts DONE: 12 OFL families bundled UNMODIFIED in fonts/<folder>/ with OFL.txt (EB Garamond, Crimson Pro,
      Source Serif 4, Libre Baskerville, Libre Caslon Text*, Literata, Lora, Alegreya | display: Cormorant Garamond,
      Cinzel, IM Fell English, Playfair Display). Static Regular/Bold instances generated locally on first use
      (bf_fonts._static, cached in %APPDATA%/BookForge/fontcache) with proper style names. BUG FOUND+FIXED during
      verification: instances kept the Regular PostScript name -> PDF merged them -> bold printed as regular.
      Genuine gaps reported, not faked: Cinzel no italic, IM Fell English no bold. RFN fonts (Lora, Libre
      Baskerville, Playfair Display): originals shipped unmodified; instances only made locally.
      Not includable (commercial/system): Garamond, Palatino Linotype, Book Antiqua, Georgia, Baskerville, Caslon,
      Minion Pro, Bembo, Sabon -> selectable when installed (existing scan) or via My fonts. *Libre Caslon Text
      offered as a free Caslon alternative, labelled as itself.
      Packaging: --add-data "fonts;fonts" added to build_exe.bat + workflow.

## Phase 4 — Verification
- [x] T4.1 tests/test_impose.py 37/37, tests/test_chapters.py 16/16, tests/test_build.py 21/21 (final code)
- [x] T4.2 Word-for-word: Grimms 100,836 + Gregory 39,644 words, 0 differences; Ulmo story 23,166 words in order
- [x] T4.3 GUI (xvfb): Chapters step auto-detect, edit/merge/skip/rename, edit protection, edits reach PDF contents
- [x] T4.4 Windows build (Wine): folder + single-file v1.4; CLI build of Ulmo with included fonts -> genuine
       bold embedded, fold lines on inside faces; window opens with 6 steps
- [x] T4.5 Found+fixed during verification: bold instances printed as regular (font naming); single-file app
       re-prepared fonts every run (cache key); AO3 HTML title had author/fandom appended

## Phase 5 — Final report
- [x] T5.1 delivered with v1.4 (BookForge-github-repo.zip, BookForge-Windows.zip, BookForge.exe)

## Findings log
(appended as work proceeds)

F1 Fold lines (verified by measuring both PDFs with pdfplumber):
- Reference (portrait 612x792, content rotated): fold line y=396 drawn on PDF pages 1,3,... = the
  INSIDE face of each folio (pages that meet at the fold, e.g. contents 2|3). Outside faces have none.
- BookForge v1.3 (landscape 792x612): fold line x=396 on PDF pages 1,3,... = BookForge's "front" side, which is
  the OUTSIDE face (title page + last page of the signature).
- Code: bf_impose.py marks loop: `if s["fold_marks"] and side["front"]:` draws EVERY internal cell boundary on the
  front side. fold_plan() lays sheets printed-first-side DOWN, so "front" = outside of every fold.
- So root cause is not a left/right coordinate slip: fold lines are tied to the wrong FACE, and for multi-fold
  layouts all folds are drawn full-length on one face although each fold is made with a different face on top.
- Reference rule: 1st fold on inside face full length; later folds on the
  other face, only over the half that is showing, distinct dash patterns per fold.
- Planned fix: derive fold-guide segments from the fold simulation (for fold k: crease segment on the face that is
  on top of the packet just before fold k, only across the top layer's cells), convert to each face's print
  coordinates; add setting "Fold lines on: Inside (recommended) / Outside / Both". Rotations (/Rotate) are applied
  after the overlay merge, so lines follow rotate_back / rotate_paper automatically (verify in testing).


F2 Imposition parity (against a reference imposer; BookForge v1.3):
 OK (implemented; verify output in Phase 4): folio/quarto/octavo/sextodecimo; 7 small layouts incl. 8-page zine;
   booklet/perfect/standard/custom signatures; flyleafs; 5 source-rotation styles; duplex/single-sided split files;
   alternate page rotation (= BookForge "rotate back sides"); keep proportional/stretch/original; centered/binding-
   aligned; fore/binding/top/bottom margins; packed/distributed + small-layout fore-edge padding; cut lines;
   signature order marks; sewing marks (4 placements, margin A, stations B, tape C); aggregated/signatures/both.
 DIFFERENT / INCORRECT:
   D1 fold lines on wrong face (F1) + all folds drawn full length on one face (reference: per fold, per face).
   D2 "Rotate paper 90" - reference swaps paper orientation and re-lays out (proportions change);
      BookForge only sets /Rotate 90 on output pages.
   D3 PDF bounds indicators - reference: only on the OUTERMOST folio of each signature; BookForge: every page.
   D4 Page range - reference sorts + de-duplicates, accepts reversed ranges (6-4), falls back to ALL pages on
      invalid input; BookForge keeps typed order, duplicates allowed, reversed range = empty, invalid = error.
   D5 Paper sizes - reference has 65 named sizes; BookForge 15 + custom. Custom units: reference display units
      in/cm/mm/pt (custom entered in pt); BookForge in/mm/pt (no cm).
 INTENTIONALLY DIFFERENT (keep): landscape sheets instead of portrait-with-rotated-pages (prints identically);
   BookForge prints the outside face first, reference the inside face first (duplex pairs either way); extra
   "backs in reverse order" option; marks also on small layouts (reference: not supported there).
 MISSING: reference "Preview" button (BookForge opens the output folder instead) - propose: not needed / optional.

F3 Chapter detection (End_of_the_Line.epub = AO3 work 84070831 by Ally_Kats, Calibre-processed; NOT 85682851):
 EPUB: 35 "chapters" detected vs 28 real.
   B1 AO3 preface becomes 2 chapters ("Preface", and work title "End of the Line" holding summary/notes);
      summary not moved to the summary page; meta (8 lines) was harvested correctly.
   B2 "Chapter Notes" label + "See the end of the chapter for notes" (no parentheses, no blockquote after it)
      are printed as story paragraphs.
   B3 5 false chapters: the author used <h2 class="heading"> inside story text (e.g. "Chase's eyes were wide...",
      "anditsacitywithnoone..."). Real chapters are the ones listed in the EPUB's own table of contents
      (toc.ncx). Proposed fix: when an EPUB TOC exists and matches most chapter-level headings, headings missing
      from the TOC become in-chapter sub-headings (guarded; Grimms/Gregory regression must stay 62/33).
 Pasted text (stand-in: same story converted to plain text; real AO3 85682851 not reachable):
   81 "chapters" vs 28.
   P1 KEYWORD_RE treats any line starting with "Chapter" as a heading -> "Chapter Summary", "Chapter Notes",
      "Chapter End Notes" (and AO3's "Chapter Text") become chapters.
   P2 LABEL_RE accepts any word after "Chapter" ([a-z-]+), so "Chapter Notes" is taken as a chapter LABEL and
      merged with the next line as a title.
   P3 Author's notes in plain text have no blockquote, so label lines can't delimit notes; needs the real AO3
      paste to design boundaries (AO3 page may contain a "Chapter Text" line usable as delimiter).
 UI problems (Source tab): see report; awaiting approval of the proposed design (D-UI).

F4 Fonts (official Google Fonts repo, ofl/<name>/OFL.txt = HTTP 200 => SIL OFL, redistributable):
   EB Garamond, Crimson Pro, Source Serif 4, Libre Baskerville, Literata, Lora, Alegreya, Cormorant Garamond,
   Cinzel, IM Fell English, Playfair Display (+ Libre Caslon Text as a free Caslon alternative).
   TODO before bundling: read each OFL.txt for Reserved Font Names; many are VARIABLE fonts -> need static
   Regular/Italic/Bold/BoldItalic files (prefer upstream static TTFs; instancing = modified version, RFN rules).
   Genuine-style gaps to report, never fake: IM Fell English (no Bold), Cinzel (no Italic).
 Commercial / not redistributable -> selectable only when installed (existing installed-font scan + My fonts):
   Garamond (Monotype; ships with MS Office), Palatino Linotype (Windows), Baskerville (commercial; Office has
   "Baskerville Old Face"), Caslon (commercial), Minion Pro (Adobe), Bembo (Monotype), Sabon (Linotype),
   Book Antiqua (Office), Georgia (Windows).

F5 AO3 work 85682851 = "Of the Tales of Ulmo's Daughter" by Nyeni (AO3 HTML download, Of_the_Tales_of_Ulmos.html).
   AO3 treats it as ONE chapter; the 22 chapters are plain <p>Chapter N.</p> paragraphs inside #chapters.
   Baseline v1.3: HTML import -> 1 chapter (H1 bug: paragraph chapter markers ignored when headings give <=1
   chapter); meta 7 / summary 2 / notes 1 harvested OK. Simulated paste (browser-style text from the same HTML,
   /tmp/ulmo_paste.txt) -> 24 = Preface + 22 + Afterword (P4: AO3 Preface/Afterword pages become chapters;
   meta lines split "Rating:" / value on separate lines). Real AO3 web-page paste may differ (not available).

CHANGED FILES so far (sandbox /home/claude/bookforge): bf_impose.py, BookForge.py (fold_side combo, units), bf_build.py
  (flip note), NEW tests/test_impose.py. Backup of v1.3 bf_impose: /tmp/bf_impose_v13.py.

TESTS (no new framework; plain python):  python tests/test_impose.py  (37 checks)  /  python tests/test_chapters.py (16)
  test books go in tests/inputs/ (gitignored, not redistributed). Last run: 0 failures both.
WIP SNAPSHOT for the user: BookForge-WIP-repo.zip (NOT a release; version still 1.3).
DONE (v1.4). Was remaining: T3.4, T3.5, Phase 4 (full regression incl. PDFs w/ an_mode x3, fic pages, TOC/page
  numbers, all exports, GUI screenshots, EXE rebuild under Wine + CLI test), Phase 5 final report.

OPEN / NOT VERIFIED (carry forward):
- Real printer test of the new fold-line placement (only PDFs inspected).
- Real Windows (not Wine) run; first-use font preparation time on real PC.
- Pasted text taken from AO3's WEB PAGE (tested with text derived from the HTML download only).
- Small layouts: marks drawn by BookForge (reference doesn't support marks there) - not compared.
- Reference "Preview" button: not implemented (BookForge opens the output folder instead).

## v1.5 batch (requested after v1.4)
- [x] T6.1 Don't restore book-specific fields at startup (source, pasted text, title, subtitle, author, credit,
       dedication, extra page, back-cover text); keep layout/font/binding/output settings
- [x] T6.2 Auto-fill fix: a new source replaces an auto-filled title/author, never one the user typed
- [x] T6.3 File > New book (clears the book-specific fields, chapters and preview)
- [x] T6.4 Full regression PASS: test_chapters 16/16, test_impose 37/37, test_build 21/21, gui_test6 14/14 (new
       behaviour), gui_test5 chapters workflow unchanged, Grimms+Gregory 0 word differences. (BookForge.py only changed.)
- [!] T6.5 App icon: 5 options drawn (generator /home/claude/icons/make_icons.py; A Midnight Grimoire, B Teal
       Bookcloth, C Spines on a Shelf, D Ember Forge, E Binder's Needle). WAITING for user's pick -> then replace
       bookforge.ico (+ window icon uses it), bump to v1.5, rebuild repo zip.

## v1.4 (final) batch — user: "this is just going to be v1.4 again"
- [x] T7.1 Version back to 1.4 (APP_VERSION + version_info); icon A kept
- [x] T7.2 All 14 OFL.txt fetched (HTTP 200) from the exact URLs; 12 byte-identical to bundled; Baskervville +
       Gelasio added (fonts + OFL). RFN declared by: Libre Baskerville, Lora, Playfair Display (NOT Source Serif 4).
- [x] T7.3 Help > Fonts & licences viewer (each OFL.txt verbatim), About window + Settings & storage link to it
- [x] T7.4 Static files preferred; generated instances get neutral names 'BFInst<hash>' (never an RFN)
- [x] T7.5 Settings & storage: app data path (open, clear settings, clear prepared fonts); fonts folder
       (default Documents/BookForge Fonts, Change..., Open) scanned like Windows Fonts; setting 'fonts_dir'
- [x] T7.6 Dark mode (default ON), header button 'Light mode'/'Dark mode' + Settings window; switch rebuilds
       the window keeping all input, chapters, edits and tab; remembered in settings ('dark_mode'). gui_test7 12/12
- [x] T7.7 'Fonts not in the app': in every build I tested they are in the font lists; likely the user ran an
       older .exe or the fonts/ folder wasn't uploaded/committed. Now also visible in Help > Fonts & licences.
- [x] T7.8 Full regression PASS: test_chapters 16/16, test_impose 37/37, test_build 22/22 (font check now verifies
       the exact prepared fonts + no Reserved Font Name), gui_test5 OK, gui_test6 14/14, gui_test7 12/12,
       Grimms/Gregory 0 word differences. Packaging check (Wine, not delivered): 14 OFL.txt inside the program,
       byte-identical to official; Gelasio/Baskervville/Playfair embedded by the built program. Repo zip built.

## User's Google Drive fonts (folder 1yIdCAM3pyPnAZknCo41KztqYLOLXNkh0) — checked, NOT copied
- 14 family folders (Google Fonts website downloads): variable files + static/ folder + OFL.txt + README.txt each.
- All 14 have an OFL.txt. Same text as bundled (CRLF): Lora, Cormorant Garamond, Baskervville, EB Garamond,
  Gelasio, Libre Baskerville, Playfair Display. Differ: IM Fell English, Libre Caslon Text, Source Serif 4
  (website copy has NO copyright line - fails OFL condition 2; bundled GitHub copy is correct), others unmatched.
- Their variable files are a different release (e.g. Lora 210,884 vs bundled 212,196 bytes).
- Binary fonts cannot be pulled through the Drive connector (content passes through the chat as text; ~50 files
  of 100-700 KB is far too large). Static files can be added on the user's PC with add_static_fonts.ps1
  (-Fonts = local copy of that folder) or in a Claude Code / Cowork session with folder access.
- No repo files changed this session -> previous full regression + BookForge-github-repo.zip remain current.

## User's font zip added (Alegreya_..._etc.zip)
- [x] 49 original static files (Regular/Italic/Bold/Bold Italic) for 13 families copied unchanged into fonts/<font>/;
      all verified genuine (weight 400/700, italic flags, not variable). Literata + Source Serif 4: default text size.
      IM Fell English: user's files are a different release -> kept the bundled originals. Libre Caslon Text has no
      Bold Italic static -> still generated (neutral name). Cinzel: no italic (none exists).
- [x] Licences: 10 download licences differ from the repo copies -> shipped verbatim as OFL-static-files.txt beside
      OFL.txt (viewer shows both); 3 identical apart from line endings. Source Serif 4 download licence lacks a copyright
      line; notice is embedded in the font files (Adobe, RFN 'Source') and the bundled OFL.txt has one.
- [x] Full regression PASS: chapters 16/16, impose 37/37, build 22/22 (reserved-name test now checks only fonts
      BookForge generates), gui_test5 OK, gui_test6 14/14, gui_test7 12/12, classics 0 word differences.
      Packaging check: program contains 76 font files + 14 OFL.txt + 10 OFL-static-files.txt, identical to repo;
      built program embeds original Lora / Playfair / Cinzel with no font preparation.

## "Font lists only show the same 4" (user report)
- Diagnosis: a 4-entry headings list = no included AND no installed fonts found by the copy the user runs.
  Current code, frozen with PyInstaller (Wine), finds all 14 included + installed fonts (--font-report).
  Likely causes: user runs an older .exe (all builds said "1.4"), or the GitHub copy lacks fonts/ (100-file upload
  limit) so GitHub's build fails / has no fonts. NOT reproducible with the current code.
- Added: BUILD_DATE shown in title + About; live font count under the Layout font lists (red warning if no
  included fonts); Settings & storage > Fonts: counts, Rescan fonts, Font report; CLI: BookForge.exe
  --font-report out.txt; bf_fonts.font_report()/SCAN_REPORT records folders, files, errors.
- Regression PASS (chapters 16/16, impose 37/37, build 22/22, gui5 OK, gui6 14/14, gui7 12/12, gui8 5/5).
- Delivered: BookForge-Windows.zip (verification build, folder version) + BookForge-github-repo.zip.

## 2026-10-19 — macOS/Linux builds + full 1.5.0 bug check (Cowork session)
Rules: user's "BookForge — Mandatory Development Rules for Claude" (saved in the Book Forge folder and the Project).
Source of truth: GitHub main @ 682481c (= uploaded BookForge-1.5.0-complete-source.zip + cross-platform commits).
Reference copy of the 1.5.0 source: Book Forge\Source backups\BookForge-1.5.0-complete-source.zip.

The "SKIP gutenberg.epub / ao3_story.epub / ao3_oneshot.html / standard_ebooks.epub" lines in CI are the optional
real-book tests: tests/inputs/ is gitignored (books can't be redistributed), so on GitHub those checks skip. Not
needed for the build. tests/test_regressions.py (new) makes its own books so it always runs.

Bug check done (Linux, Python 3.12 + Tk 8.6 like the runners): 2,396 real builds of every option value on EPUB/TXT/
HTML(AO3)/DOCX (all 7 outputs + preview each); ~75,000 imposition checks (every layout x signature format x printer
x rotate back/paper x page counts, flyleafs, ranges, sheet sizes, source rotations: every page printed once, every
recto backs onto its verso the right way up); option-by-option output checks (page sizes, margins, fonts, sizes,
spacing, alignment, indents, page numbers x4 positions x3 styles x3 modes, hide options, running heads, chapter
starts/labels/case, drop caps x quote modes, section breaks, THE END, notes pages, front matter order, bookplate,
contents x18 variants with real page numbers, hyphenation, runts, verse, AO3 options x18, cover widths, every word
kept in PDF/TXT/HTML/EPUB/DOCX); a GUI walkthrough of every tab/control/window/editor tool (83 checks, xvfb).

CONFIRMED BUGS FIXED (each has a regression test in tests/test_regressions.py or a CI packaged-app check):
- B1 Linux/macOS packaged preview window empty: PIL._tkinter_finder not bundled (confirmed in the user's own Linux
  download). BookForge.py imports it in PreviewWindow.render; workflow adds --hidden-import; preview shows a message
  instead of a blank window if a page can't be drawn.
- B2 BookForge.py poll(): if handling one queued message raised, polling stopped for good (later builds never
  "finished"). Now always reschedules (finally).
- B3 bf_pdf: mirrored margins swapped on every other pair of pages (ReportLab autoNextPageTemplate kept each template
  for 2 pages). BookDoc.handle_pageBegin picks odd/even frame from the page number. Invisible with the default equal
  inside/outside margins; output pixel-identical when margins are equal (66 builds compared).
- B4 bf_pdf: text under a Part heading (epigraph/intro) was dropped from the print PDF (other formats had it).
- B5 bf_pdf DropLetter: missing _unRestrictSize -> build crashed when a drop-cap paragraph was laid out again
  (~10% of drop-cap builds in a sweep: small pages, big text, Continuous chapters, AO3 notes).
- B6 bf_core parse_docx: words inside Word hyperlinks were dropped (python-docx p.runs skips links).
- B7 Packaged Linux/macOS Word export failed (python-docx opens docx/parts/../templates/...; folder missing in the
  bundle; POSIX needs it, Windows doesn't). Workflow adds docx/parts to the bundle. Found by the new packaged
  full-book CI check; also present in the user's Oct 18 Linux download.
- B8 Linux mouse wheel did nothing (X11 sends Button-4/5); macOS preview wheel did nothing (small deltas). Wheel over
  another window no longer scrolls the hidden settings page.
- B9 macOS: Cmd+Q / app-menu Quit skipped the "Save your edits?" prompt -> tk::mac::Quit -> on_close. (NOT testable
  here: no Mac.) Linux/macOS window icon via iconphoto (Tk can't use .ico there).
BUILD_DATE -> 2026-10-19 (version still 1.5.0 - ask user if this should be 1.5.1).

NOT CHANGED (reported, need the user's decision):
- "Rotate back sides 180" has no effect with the two single-sided printer types (backs file never rotated).
- One-sheet zine silently uses only the first 8 pages of a longer book (no warning).
- Word import ignores tables, pictures and tracked insertions (text in tables is lost).
- Contents "Chapter N:" prefix isn't uppercased with Contents case = UPPERCASE.
- Running heads on lined Notes pages show the last chapter's title.
- A book-title <h1> at the same level as Part headings becomes a Part page; pasted text with Parts that have
  fewer than 2 chapters each makes Parts the chapters (heuristic counts >= 2x).
- A single "Chapter 1" line in pasted text isn't a chapter (needs 2+).
- AO3 HTML author isn't auto-filled (seen with a synthetic AO3 file only - check with a real one).

WORKFLOW (.github/workflows/build-cross-platform.yml) rewritten to mirror main.yml step for step; main.yml untouched.
macOS: inside-out signing (tools/macos_sign_and_package.sh): Developer ID + hardened runtime + notarytool + staple when
secrets exist (MACOS_CERTIFICATE_P12_BASE64, MACOS_CERTIFICATE_PASSWORD, [MACOS_SIGNING_IDENTITY], APPLE_ID,
APPLE_TEAM_ID, APPLE_APP_SPECIFIC_PASSWORD), otherwise correct ad-hoc signing; DMG (with "How to open" note) + ZIP;
Info.plist version; icon. "Damaged"/"Open Anyway" can only be removed with a paid Apple Developer ID ($99/yr).
Linux: folder zip (top folder BookForge/, like Windows) + single-file tar.gz (like BookForge.exe).
New CI gates: tools/check_packaged_modules.py, BookForge --preview-window-check (real preview window inside the
packaged app), full book with every format + included fonts made by the packaged app.
Verified here: Linux steps of the workflow run locally exactly as written (all pass); negative control (bug
reintroduced) makes both new gates fail. Windows: folder + single-file exe rebuilt under Wine with main.yml's exact
command from the fixed code: full book (7 outputs, EB Garamond/Cinzel embedded, margins mirrored correctly),
--preview-check and --preview-window-check pass. NOT verified: real macOS run, real Windows (only Wine), printer.

## 2026-10-19 (later) — 1.5.1: the five reported items + imposition parity (Cowork session)
User asked: make the binding settings work like the reference imposer (reference URL: aggregated, LETTER, fold lines,
stretch, perfect, flyleafs 0), check every other option against it, fix the five "NOT CHANGED" items above, and
bump the version to 1.5.1. For the convention questions the user asked for my recommendations ("ease of use and
results comparable to the reference imposer"): match print order + octavo, keep the even signature split, keep the extras.
The reference imposer was only run for comparison; none of its code is in BookForge.

FIXED / CHANGED
- bf_impose emit(): "Rotate back sides 180" now also turns the backs file for both single-sided printer types.
- bf_impose 8_zine: warning in the log, info["warning"] and the READ ME notes when book pages don't fit (counts
  flyleafs). Layout unchanged (the reference imposer also drops pages after 8).
- bf_core parse_docx: body read in document order (paragraphs AND tables; each table row -> one paragraph, cells
  joined by an em space like the HTML/EPUB importer; merged cells once; nested tables go with their cell); runs
  read through w:ins / w:moveTo / smartTag / customXml / fldSimple / sdt (tracked deletions and moveFrom left
  out); pictures (a:blip, VML imagedata) imported when Include pictures is on, in place (text before / picture /
  text after). Documents without these import exactly as before (corpus + round-tripped exports compared).
- bf_pdf contents: "Chapter N:" prefix and a chapter's own label follow UPPERCASE (Title Case leaves them, so
  roman numerals in labels survive).
- bf_pdf Notes pages: a Marker sets the running head to "Notes".
- Version 1.5.1: APP_VERSION, version_info.txt (1.5.1.0), README (tag example + corrected release text: the
  active workflows don't check tag vs APP_VERSION, Run workflow on Windows publishes to the tag you type, no
  custom-compiled launcher), root main.yml dispatch default v1.5.1, cross-platform example tag + v1.5.1 notes.
PARITY CHANGES
- Folio/quarto/octavo/16mo printing order: each signature's innermost sheet first, inside face ("B") first.
  Sides carry side["face"]; fold guides use the face, crop marks stay on the outside face. Folding notes: "lay it
  with the side that printed FIRST facing UP", "put sheet 1 into the centre of sheet 2 ...". GUI help text too.
- Octavo folds "vHV": fold 1 right edge over to the left (fold_plan supports "v"); layout now = the reference imposer.
- Paper: Ledger/ID-1/ID-2/ID-3 stored landscape like the reference imposer; a landscape entry (or custom w > h) lays out
  like the upright size with Rotate paper 90 (turn = rotate_paper XOR w > h).
- Small layouts: drop_blank_rows() leaves out first-sheet rows that are blank on BOTH sides (the reference imposer drops
  per side, which misaligns fronts/backs when a row is blank on one side only - BookForge keeps that row).
KEPT ON PURPOSE (differences from the reference imposer; the reference imposer drops pages or ignores the setting)
- Standard signature split: identical whenever the reference imposer's own plan adds up (all sizes 2-12 x 1-40 sheets);
  differs only where its formula plans more sheets than exist (e.g. 9 sheets at 8 -> 7+2; BookForge 5+4).
- Custom signature list repeats its last size (the reference imposer drops the remaining pages); open-ended ranges "12-";
  flyleafs also on small layouts; one-sided zine writes no empty backs file; rotate back also on small layouts.
- Mark styles: BookForge "Cut lines / crop marks" = trim marks around each page on the outside face; the reference imposer
  "Cutlines" = short marks at the sheet's cut folds on every face. Not changed (ask the user if wanted).
TESTS (all on this code): parity.py 184/193 SAME (9 = the kept differences above; 0 order/face notes);
impose_check 84,199 checks, 145 = 144 by-design (alternating source rotation turns versos 180, identical before
the change) + zine-flyleaf checker artifact; repo tests 0 failures incl. new tests/test_regressions_151.py (32
checks, 20 fail on the old code); test_impose.py: 5 order checks updated to the new convention; matrix 2396 builds,
12 intended "margins too large" errors, 0 output problems; semantic 2 failures (same as before, checker
heuristics; the 2 contents-UPPERCASE failures are fixed); GUI 83/83; old vs new renders: print PDFs and covers
identical in 66 builds, imposed folio/quarto = same sheets reordered; local Linux workflow run all green;
Windows (Wine): all test_*.py pass with Windows Python, folder + single-file exe rebuilt with main.yml's command,
version resource 1.5.1.0, CLI books from a Word file (tables/pictures/insertions, EB Garamond/Cinzel), octavo
single-sided rotate back, Ledger folio, zine warning, preview + preview-window checks pass.
NOT VERIFIED: real Windows/macOS hardware, a real printer and hand folding of the new octavo steps.

## 2026-10-19 (evening) — 1.6.0: PDFs, pictures, contents editing, update check (Cowork session)
User asked for (spec followed as written): no mention of the reference imposer anywhere (UI, help, docs,
changelogs, release notes; functionality kept); PDF import in two modes (default "Keep the pages as they are",
or "Rebuild as an editable book"), plus keeping the source's own formatting for all formats where possible;
pictures and cover art; an editable contents page with page numbers on every page and no stranded last
entries; the dark-mode dropdown turning white; a "Check for updates" button with a quiet startup check
(GitHub releases of chunksbabyruth/BookForge, latest published only, never download or run anything).

DONE
- Mentions removed everywhere (BookForge.py help + marks hint, bf_impose docstring/comments/fold notes,
  README, tests, this tracker, release notes). Behaviour unchanged (same imposition results as 1.5.1).
- Contents (bf_pdf): continuation pages are Table flowables, which were treated as blank pages, so their
  page numbers were hidden -> now counted as content. "Contents spacing": Automatic (default) tightens the
  spacing step by step, never below 8 pt type, when the last page would hold only a few entries; Normal;
  Compact. Contents numbers are the printed labels (1, 2... / i, ii...). Chapters have stable ids (Chapter.uid)
  so "Edit contents..." changes (Book.toc) survive renames/moves and are saved in projects. Typed page numbers
  are never replaced; the log says when one doesn't match the real page. EPUB/HTML/TXT contents follow edits.
- Pictures (bf_pictures, bf_edit, BookForge editor, bf_pdf, bf_export): Insert picture..., thumbnail in the
  text, double-click dialog (size % of text width, alignment, in text / own page / full page edge to edge,
  replace, remove, print size + dpi). Other formats converted to PNG/JPEG; EXIF rotation applied. Block fields
  img_width / img_place. Full-page pictures: no folio or running head; own-page pictures: no running head.
- Cover: front/back pictures (fill or fit), title over art optional, measured spine width (0 = estimate),
  optional front picture as page 1 (back left blank), EPUB cover image, Cover view in the preview, Preview
  cover button. Picture copies saved in projects (Book.cover_front/back) for when the files move.
- PDF input (bf_pdfin): keep mode copies pages (pypdf) at the most common size, upright (rotation baked in),
  cropped areas stay hidden, other sizes fitted and centred; preview/imposition/cover/notes use it; text
  formats are skipped with a log note. Rebuild mode reads characters with pdfium (fonts, sizes, positions,
  hyphen marks), drops running heads/page numbers (lines set apart at the page edges that repeat or are
  numbers), rebuilds paragraphs (gaps, indents, short last lines, centring), headings by size or bookmarks,
  lists, footnote lines, pictures; scanned pages kept as pictures; a scanned PDF explains OCR.
- Keep the source's look (bf_keepfmt, optional): Word, EPUB/HTML (style sheets + inline styles) and rebuilt
  PDFs keep other fonts (only fonts BookForge can use), relative sizes (%), colours, centred/right/indented
  paragraphs. Sizes in % are turned into points when typeset; paragraphs with bigger words get autoLeading.
- Dark-mode dropdown: the theme's selection colour was the light-mode tint and the clam theme shows unfocused
  selections on light grey; fixed in bf_theme for "." and every combobox/entry (both modes).
- Update check (bf_update): urllib + certifi (new small dependency, needed for secure connections in the
  packaged macOS/Linux apps) with the system certificates as fallback; header button, Help menu, Settings &
  storage toggle; startup check is silent unless a newer release exists. BOOKFORGE_NO_UPDATE_CHECK=1 turns
  the startup check off (tests).
- Version 1.6.0 (APP_VERSION, version_info.txt 1.6.0.0, README, main.yml default, cross-platform tags v*).
TESTS (all on this code): new tests/test_regressions_160.py (58 checks, no internet needed); all repo tests
0 failures (Linux and Windows Python under Wine); GUI test 0 failures + new GUI tests for contents editing,
pictures/cover, PDF modes and the update window; dropdown colours: 64 dropdowns, 0 wrong in both modes;
66 before/after builds identical; imposition checker identical to 1.5.1 (145 by-design); parity 184/193
(unchanged); semantic: same 2 checker-heuristic failures as 1.5.1; matrix 2412 builds, 12 intended "margins
too large", 0 output problems; local Linux workflow run all green; Windows folder + single-file exe rebuilt
under Wine with main.yml's commands, all required modules + certifi inside, app launches, CLI books from PDF
(kept and rebuilt), scanned PDF, Word with kept look, cover pictures + measured spine, preview checks pass.
NOT VERIFIED: real Windows/macOS hardware; a live update check against GitHub (blocked in the build
environment; tested against a local stand-in server); HTTPS from the packaged apps; OCR is not built in.

## 2026-10-20 — 1.6.0 additions: step order, paper presets and units, blank pages (Cowork session)
User asked (added to the 1.6.0 build, Windows workflow main.yml left exactly as it was):
1. Steps in this order: 1 Source, 2 Book info, 3 Front & back, 4 Chapters, 5 Layout, 6 Specific Text Edit (the
   old "Edit"), 7 Output; internal keys unchanged (src, info, front, chap, lay, edit, out).
2. Every paper preset on the requested list, the selected paper's size shown next to it, a "Display unit for
   paper selection" (inches, millimeters, centimeters, points) and a checked custom size typed in that unit.
3. "Blank pages at beginning" / "Blank pages at end": real, empty pages of the book, before imposition.

DONE
- bf_theme.TABS holds the order (key, label, colour) and tab_index(key); every place that selected a tab by
  number now uses the key (Next button, Edit chapter, editor commit on leaving the step). Ctrl+1..7 follow
  the new order. Opening Book info / Front & back / Chapters / Specific Text Edit reads the source first.
  The Shelf tab strip shrinks the tabs to fit narrow windows. Projects don't store tab numbers.
- Paper: bf_impose.SHEETS already had all 57 names on the requested list (56 sizes: Tabloid and 11x17 are the same
  sheet, merged as "Tabloid / 11x17"; Large Crown Octavo and Penguin Large Paperback share a size and keep
  both names) plus A2; nothing added, nothing duplicated. Sizes stay in points. Display units:
  in / mm / cm / pt (the requested four; no other units were asked for). New: UNIT_CHOICES, to_points / from_points,
  fmt_length, paper_label ("Letter (8.5 × 11.0 inches)"), custom_sheet_points (1 pt .. 14,400 pt = 200 in
  each side, finite numbers only, plain messages), sheet_points (Custom checked, never silently replaced).
  Output tab: "Paper size: ..." line, display unit dropdown, custom W x H in that unit. Changing the unit
  converts the stored custom size exactly (no rounding stored; 120 switches leave it unchanged); typing an
  invalid size keeps the last valid one and says so; preview/build refuse an invalid size. The sheet
  (printer paper) is separate from the book's page size; printing notes name the paper with its size.
- Blank pages (bf_core.parse_blank_count / blank_pages, 0..500 whole numbers): bf_pdf adds them before
  everything (title page, cover picture page) and after everything (notes pages, THE END); they carry no
  folio or running head (Marker -> doc.bf["userblank"]), and page labels skip the front ones, so the book's
  numbering is unchanged in every page-number style and the contents shows the printed labels. A kept PDF
  gets them through add_blank_pages (pypdf). Imposition treats them as ordinary pages; padding to fill the
  last signature and flyleafs are added on top as before. Word/EPUB/web/text files leave them out.
  Odd front counts swap left/right pages, so running heads alternate accordingly (physical parity).
  Saved in projects; older projects open with 0. bf_build.check_settings refuses an invalid blank count or
  custom paper before any file is written (CLI too).
- Fixes found on the way: the back of a front cover picture page is always blank now (it wasn't without a
  title page); bf_export's cover trim fallback used a short paper table and failed for most presets.
- GUI: hints under the new boxes wrap to the column's real width (narrow windows), errors show in red.
TESTS (on this code): new tests/test_steps_paper_blanks.py (108 checks: step order, all 57 presets and their
labels in 4 units, conversions, 342 real imposed PDFs for every preset x 3 layouts x rotation, custom sizes in
every unit, all 11 layouts x duplex/single x rotate-back x marks, signature formats, blank pages in every page
number style, blank pages imposed like marked pages in 92 layout/signature/count combinations, kept PDFs,
projects, the window); all 9 repo tests 0 failures on Linux and with Windows Python under Wine; GUI test 83
checks 0 failures; dropdown colours 88 dropdowns (incl. the unit dropdown) 0 wrong in both modes; 66
before/after builds identical to 1.6.0; imposition checker and parity identical to 1.6.0; semantic same as
1.6.0; matrix 2412 builds (12 "margins too large" + 8 refused 2000-inch custom paper, both intended) and a
176-build blank-page/paper matrix with 0 problems; Linux workflow steps run locally; Windows exes rebuilt with
main.yml's commands under Wine and used for books with blank pages and preset/custom paper.
NOT VERIFIED: real Windows/macOS hardware, real printing and folding.
LATER THE SAME DAY (reported: "the custom paper size is auto used"): the custom size was only applied when Paper size
was Custom, but its boxes were always editable and showed red messages, so it looked active. Now a "Use a custom
paper size" tick box (off by default) turns it on: ticking sets Paper size to Custom and opens the boxes, unticking
goes back to the paper chosen before (Letter if none) and greys the boxes out; choosing Custom or a preset in the
list ticks or unticks it. No new setting: the box follows sheet_size, so projects and settings are unchanged.
Text typed while unticked is never used. Tests added to tests/test_steps_paper_blanks.py (GUI section).
Released to Robert's folders as 1.6.1 (APP_VERSION 1.6.1, version_info.txt 1.6.1.0, BUILD_DATE 2026-10-20; the
v1.6.1 release notes in build-cross-platform.yml cover everything since 1.5.1, as 1.6.0 was never published).
main.yml was left exactly as it was: its manual "Run workflow" default tag still says v1.6.0, so type v1.6.1 there
(pushing the tag v1.6.1 needs nothing typed).

## 2026-10-20 — 1.7.0: paper sizes, page scaling and positioning audit, live page placement view (Cowork session)

Request: audit the paper sizes, scaling, positioning and live preview, trace every dimension from the window to
the PDF, make the preview and the PDF share one geometry, add a live "Adjust page placement" window with
diagnostics, test it all with real PDFs. Never name the reference imposer anywhere (it was used as a local
reference only; nothing copied).

- [x] Paper catalogue (bf_impose.SHEETS): exact sizes (ISO/JIS/ID/book sizes from millimetres, US/Arch from
      inches; before, they were whole points from a rounded list, up to 0.5 pt off). "Large Crown Octavo" and
      "Penguin Large Paperback" (the same size) merged into "Large Crown Octavo / Penguin Large Paperback";
      SHEET_ALIASES keeps old names (and Tabloid/11x17) opening the same paper. New: A10, JIS B8-B10, ANSI C/D/E,
      Arch D, Arch E1, SRA3, SRA4, Super B / A3+. 68 presets + Custom. Postcard kept at 283 x 416 pt (no single
      standard has that size; unchanged so old projects print the same).
- [x] Finished page sizes (bf_core.PAGE_SIZES, inches): A4/A5 exact (were 8.27 x 11.69 / 5.83 x 8.27 in);
      26 new presets (US trade, square, A6, ISO B4-B6, JIS B5/B6, British octavo/quarto, A/B-format paperbacks);
      34 + Custom. Every preset typesets with the default margins. Custom page size checked (0.1-200 in, finite)
      in core and in the window (typed text, never silently replaced). Dead bf_export.impose()/SHEET_SIZES removed.
- [x] One geometry: bf_impose.place_page / plan_imposition / Placement. impose() (the PDF) and the new
      bf_placement.PlacementWindow both use plan_imposition; the window only converts points to pixels.
      Formulas: area = cell - margins (from the page's own spine/fore-edge/head/foot); Keep proportional
      s = min(aw/w, ah/h); Stretch sx = aw/w, sy = ah/h; Original 1; Centered / Snug (against the spine-side
      margin); offsets + toward fore-edge / head. A page bigger than its cell is clipped to its cell (cropbox
      on the source page before merging) and the notes/window warn. Each page is fitted by its own size.
- [x] Offsets imp_offset_x / imp_offset_y (points, -10000..10000; margins 0..10000), checked by
      bf_impose.placement_settings (finite numbers, decimal comma, unicode minus); bf_build.check_settings
      refuses bad values before writing anything; settings_problem in the window; collect() reads the typed text.
      Old projects/settings: offsets 0; old paper names mapped in App._apply.
- [x] Marks: signature-order and sewing marks drawn on the fold (the cell's spine edge), not the page edge.
- [x] Output tab: offsets rows, hint/validation message, "Adjust page placement..." button. Window: sheet to scale,
      real typeset pages (typeset in a thread with the same bf_build.typeset), placeholders while setting,
      margins shaded, spine red, diagnostics (points), drag/arrow keys set offsets, Reset offsets, Escape closes.
      Live on every setting (var traces), 1.5 s watch for text boxes/book edits (App.book_rev counts edits).
      Its timers are cancelled when it closes.
- [x] Project switching: open project / new book / new source mark an open Preview window "Out of date" and make
      it again (when there is a book); the placement window sets the new pages.
- [x] tests/test_page_placement.py (new): catalogues, every finished preset typeset + imposed, every paper preset
      imposed (matrix and drawn content), the worked example (612 x 792 in 2004 x 2834: 3.27451, 2004 x 2593.41,
      120.29; stretch 3.27451 x 3.57828), a landscape page with margins, 360 scaling/position/margin/offset
      combinations on 4 fold layouts x 5 page shapes, source rotations, turned paper, large B sheets, clipping
      (rendered), mixed sizes, 96 imposition paths with all marks, marks on the fold, small layouts, typed-value
      checks, notes, projects, kept/rebuilt PDFs, and the window (8 configurations compared side by side with
      the preview/build PDF on every side, worked example in the window, live updates, drag, keys, reset,
      invalid values, project switching, new book, light/dark). About 900 PDFs per run.
- Version 1.7.0 (APP_VERSION, version_info 1.7.0.0); v1.7.0 release notes in build-cross-platform.yml.
  main.yml NOT changed (its manual-run default tag still says v1.6.0: type v1.7.0 there).
- After the first 1.7.0 upload (still 1.7.0, unreleased): the Windows CI run failed 2 window checks in
  tests/test_page_placement.py - the test clicked New book while BookForge was still remaking the open preview
  (slow runner; New book is ignored while busy, as always). The test now waits for BookForge to finish and for
  redraws instead of fixed pauses (reproduced and verified with a deliberately slow preview). Reported by Robert:
  (1) empty pages in the print PDF - in "Continuous" mode a part with its own text ends with a page break and the
  next part added another (bf_pdf: no second break); (2) scrolling with a dropdown list open moved the page under
  the list (App._wheel ignores the wheel while a ...popdown window is mapped). tests/test_regressions_170.py.

## 1.8.0 - core reliability fixes (Phase 2, 2026-10-27; unreleased, more phases to come)
Found in the Phase 1 audit (reproduced in the real window), fixed with tests/test_regressions_180.py:
- [x] Pictures in Specific Text Edit: a picture is now the embedded small copy named bfpic<key> (BookEditor._pics),
      not its label text or line tags. read() keeps every picture; text that ends up on a picture's line becomes
      its own paragraph (never dropped); the label (tag "pl") is never book text. normalise_pictures() puts a
      picture back on its own line after joins/typing/pastes and repairs or removes labels. Keys (Backspace,
      Delete, Enter, typing) never join or type into a picture line; styles skip picture lines; find & replace
      skips labels; cut/copy/paste carry the picture itself (BookEditor.clip). A picture whose small copy can't
      be made shows as a grey box and keeps its bytes. Picture settings find the picture by key when OK/Remove.
- [x] Source and book rules (App.changes_text / reread_source / update_source_note): the source is never changed;
      reading it makes the book; edits change only the book; an edited book is replaced only after asking.
      "Re-read source" button on the Source tab (with what would be lost). scan() clears `edited` only after a
      successful read, so a failed read keeps the book and its edits. "Keep your chapter changes?" -> Yes is
      remembered for that source. A preview that fails marks the open preview out of date. A failed editor
      commit keeps you in Specific Text Edit. "Undo all changes" keeps the book if reading fails.
- [x] Nothing to print (bf_build.book_problem / check_book / NothingToPrint): preview and build (GUI and run_build)
      refuse a book with no chapters, all left out, or no text/pictures left, with what to do; empty chapters are
      named in the log. Front text, pictures-only and poem-only chapters and kept PDFs are fine.
- [x] Titles & headings font: the PDF engine was already right for every title element (now checked from the PDF
      font resources: included/installed/custom/built-in, bold on/off, Same as body). What made it look broken:
      an open preview kept old pages (App._check_preview_current marks it out of date on any setting change),
      the editor showed headings in the body font (now the heading font), and a heading made from a paragraph
      set in one font kept that font (Heading style now clears a font set on the whole paragraph).
      Unchanged on purpose: chapter subtitles (body italic) and contents entries (body font).
- [x] Edit contents typed page numbers: Preview and Make the book use the window's changes even while it is open
      (App._apply_contents_window); its close button asks; Cancel goes back to how it was. The window says a typed
      number only changes the printed number. tests: 28 chapters, 1-14 -> 2 and 15-28 -> 3, preview, Print PDF,
      project reopen, clearing one.

## 1.8.0 - title and heading placement (Phase 3, 2026-10-27; unreleased)
- [x] Settings (bf_core.DEFAULTS, TITLE_LAYOUT_KEYS): tp_align / tp_pos (% down the text area, 20) / tp_title_size
      (0 = automatic, 1.5 x chapter title size, min 30), ch_align, part_align / part_pos (30) / part_size (0 = 1.2 x).
      chapter_sink ("Drop chapter start down") is reused for the chapter titles' position, unchanged, and moved into
      the new Layout group "Titles: alignment & position". Defaults print exactly as before (33 of 36 typeset
      configurations identical to the character; the other 3 are books that used to get an empty page, see below).
      Old projects open with the defaults (open_project_dialog setdefault). bf_pdf.title_layout checks and clamps
      every value (positions 0-90 %, sizes 0 or 6-144 pt, drop 0-12 in); text typed into a box counts as the default.
- [x] bf_pdf: styles btitle/bsub/bauth/bcred follow tp_align; label/ctitle/csub/toct and the new gsub (Contents,
      Work info, Summary/Notes, extra page and Notes headings) follow ch_align; plabel/part follow part_align; Rule
      (ornament) takes an alignment. In-text headings ("head" blocks, style sub) keep their own editor alignment.
      Title page and part blocks start at their % but are moved up just enough never to spill onto another page.
- [x] Fixed: a chapter title (and THE END) took the alignment/indent/space of the last paragraph before it
      (fmt_now was not reset between chapters).
- [x] Fixed (Phase 1 issue 8a): an empty page before a chapter whose first paragraph is longer than the rest of
      the page, with "Drop chapter start down" > 0 or after a part page in Continuous mode. KeepTop + AtTopAgain keep
      the page counted as "at the top" (ReportLab's KeepTogether otherwise breaks to the next frame); every line
      stays where it was. tests/test_titles_180.py.

## 1.8.0 - editable front & back matter and contents (Phase 4, 2026-10-28; unreleased)
- [x] Model (new bf_matter.py): Book.matter = {key: {"blocks": [Block] or None, "title": heading or None}} for 13
      pages: title, bookplate, dedication, note (extra front page), work_info, summary, work_notes, contents,
      front_text, the_end, end_matter (new: end pages after THE END), notes_page, blurb. Empty = automatic: the page is
      made from the settings/source exactly as before (auto_blocks; saving a page unchanged prints identically, all
      13 checked). Same Block/markup model as chapters; projects store it (PROJECT_FORMAT unchanged; older projects
      have no "matter" and open with every page automatic; older BookForge versions ignore the field).
- [x] One source of truth: title page and bookplate words = Book info fields / Bookplate wording (an edited page
      keeps its lines, order and formatting and shows the current words: bf_matter._synced); dedication, extra
      front page, blurb = the edited page, its plain words mirrored into the old settings, whose boxes become
      read-only while the page is edited (sync_matter_ui); fanfic pages and contents = edits kept beside what was
      read from the source (fic_meta/fic_summary/fic_notes/front_blocks/toc never changed).
- [x] Specific Text Edit: list = FRONT PAGES / CHAPTERS / BACK PAGES; select_section, _commit_section,
      Back to automatic, page heading field (note -> note_title, contents -> toc_title, others -> matter title),
      styles per page (bf_edit.MATTER_STYLES: Book title, Book subtitle, Author line, Credit line, Bookplate line,
      Dedication, Work info line, Text no indent, Closing line, Contents entry), pictures only on note, front_text,
      end_matter. Front & back tab: buttons opening each page; Book info / Output: "Edit with formatting...".
- [x] Contents as text: one line per shown entry; a page-number mark (embedded label, not text) at the end of each
      line identifies its entry (Chapter.uid) and opens the typed-page prompt. New line = custom entry, removed
      line = hidden entry, Indent = level, Space above = space, formatting = markup (words follow a renamed
      chapter: bf_matter.restyle in apply_contents_edits), Move up/down = reorder. Saved as Book.toc (same format
      as Edit contents, plus "markup"/"space"); the Edit contents window and the text never edit at the same time.
- [x] PDF (bf_pdf.matter_flowables + section()), cover blurb, EPUB / Word / web page / text exports all read
      bf_matter.section_blocks. Web page and text now also include the dedication and extra front page (they
      were missing there before).
- [x] Re-read source / preview / build re-reading the source keep the user's own pages (user_pages /
      restore_user_pages); edits to pages read from the source are listed in the "will be lost" question.
- [x] Fixed on the way (each reproduced on the Phase 3 code first): after switching light/dark on Specific Text
      Edit the text box was empty (typing there would have replaced the chapter); closing BookForge right after
      typing in Specific Text Edit closed without asking to save (the typing was lost); New book right after typing
      didn't ask either. Also select() now stays on the text when its edits can't be applied.
- [x] tests/test_matter_180.py (engine + window); tests/test_regressions_180.py list-size check follows the new list.


## 1.8.0 - blank pages and custom signature padding (Phase 5, 2026-10-28; unreleased)
Investigated with scans of the typesetter (14,224 books on the final code, 0 unexplained blank pages: every
chapter start mode, drop 0/1 in, long/short first paragraphs, headings, untitled chapters, parts with/without
text, pictures inline/own page/full page, author's notes, fanfic pages, dedication, extra page, contents, THE
END, end pages, Notes pages, blank pages, cover picture, many-chapter books, and boundary sweeps where a
chapter's text ends on every line of a page in turn before each kind of follower) and of the imposition (32,400
plans + 480 real imposed outputs rendered and checked side by side, every file). BookForge's own empty-page
check agreed with the rendered pages in every scan.
- [x] Cause 1 (typesetting): space after something (the 8 pt after an inline picture or a dedication-style line,
      the 14 pt after the fanfic summary/notes, the 8 pt after a run of author's notes, the 1 pt of an empty
      chapter) was a ReportLab Spacer. When it didn't fit below the last line it moved to the top of the next page
      on its own; the next chapter / contents / page picture then started a page later, leaving a page with
      nothing on it. Also when a line's own space after had already reached below the bottom. Fix: bf_pdf.Gap
      (a frame action: takes only the room left, none at the top of a page; where it fits it is exactly a Spacer).
- [x] Cause 2 (typesetting): a chapter with no title that opens with a picture on a page of its own (or edge to
      edge): ReportLab's PageBreakIfNotEmpty counted the chapter's invisible marks (contents link, drop space) as
      content and broke anyway. Fix: bf_pdf.PageForPicture (breaks only when something is printed on the page;
      otherwise the picture takes the page from its top), and such a chapter's contents link goes on the
      picture's page (Continuous mode pointed at the page before).
- [x] Cause 4 (typesetting): the 4 pt of space before a run of author's notes was a ReportLab Spacer too. When
      the page above was already full (a picture on a page of its own / edge to edge ending a chapter; or the
      chapter's text ending on the last line of a page when the line spacing leaves less than the paragraph
      space + 4 pt below it, as on the default Letter page) it moved to the next page alone; the note's label is
      kept with the note, and a label + note taller than a page then broke to a new page because that page was
      no longer "at the top" - leaving it empty. Fix: Gap(1, 4).
- [x] Cause 5 (typesetting): THE END emptied in Specific Text Edit with "Print THE END" still on printed its
      24 pt of space and nothing else; after a book whose text ended near the bottom of a page that space moved
      to a last page of its own. Now an emptied THE END prints nothing in the PDF either (as in EPUB/Word/HTML/TXT).
- [x] "Drop chapter start down" + long first paragraph (Phase 1 issue 8a): fixed in Phase 3 (KeepTop/AtTopAgain);
      re-checked here in 96 + 1,152 combinations with headings, untitled chapters, pictures, parts, every start mode.
- [x] Cause 3 (imposition, Phase 1 issue 8b): signature_plan used every custom size in the list, so a list longer
      than the book made whole signatures of nothing but blank pages (12-page book, folio, "4, 4, 6, 6": 68
      blanks, 3 empty signature files). Now the sizes are used in order, only as many as the book needs (the last
      repeats when the list runs out); each signature keeps its size; only the last is completed with padding.
      bf_impose.custom_sizes / signature_plan.
- [x] Printing notes (bf_build.padding_note): "N blank page(s) added after the book's last page to complete the
      last sheet/signature" (was always "to fill the last sheet", wrong for custom sizes), flyleafs counted
      apart, custom sizes not needed / repeated, signatures holding only flyleaf pages named as blank on purpose.
      plan_imposition records per_sheet, flyleaf_pages, flyleaf_only, custom, empty_spaces (small layouts).
- [x] Safety net: bf_pdf.empty_pages / empty_pages_note - after every typeset, pages with nothing printed that no
      setting asked for (planned: blank pages at beginning/end, left-hand page before a right-hand start, back of
      the front cover picture; marked with Marker(mark_planned) / userblank / fullpage) are reported: log
      WARNING, preview window line, printing notes, build_preview result "empty_pages".
- [x] Not changed (checked, correct): no padding during typesetting; flyleafs and padding counted once; plans
      and notes come from the current files (no stale counts); Standard/Perfect/Booklet plans identical.
- [x] Layout compared with Phase 4 (36 unedited test books: novel, parts, pictures, fanfic x 3 chapter starts x
      3 option sets): 21 identical; in the other 15 the only change is on a page where Phase 4 had moved a space
      to its top (8 pt after a picture, 14 pt after the fanfic summary + the heading's own 12 pt): that page now
      starts at the normal top margin. Same lines on every page, same page count, same page numbers.
- [x] Review fixes: merging a chapter now says when its contents entry had a typed page number / text / was hidden
      (C14); the headless build stops with the plain "Nothing to print" message (no traceback).
- [x] tests/test_blanks_180.py (78 checks; each bug check fails on the code before its fix - the Phase 4 code, or
      for causes 4 and 5 the Phase 5 code with only that fix undone).

## 1.8.0 - page size labels, contents page numbers kept when merging (Phase 6, 2026-10-28; unreleased)
- [x] Labels: "Book page size" (Layout step, the finished page of the book; group "Book page & margins (inches)",
      custom size hint "used when Book page size = Custom") and "Printer paper size" (Output step, the sheet that
      goes through the printer; "Use a custom printer paper size", "Custom printer paper size", the size line
      "Printer paper size: ..."). The cover's paper list is "Paper weight (sets spine width)" so it isn't read
      as a size (its hint now wraps to its column). Same names in Help, README, error messages ("Custom book
      page width/height", "Custom printer paper width/height", "(Layout step, Book page size.)"), the printing
      notes ("book page size W x H in", "sheet(s) of ... printer paper") and the placement window. Setting keys
      unchanged (page_size, custom_w/h, sheet_size, sheet_unit, sheet_w/h, paper): settings, presets and projects
      from every version load as before (old paper names still mapped). Tests updated to the new wording only.
- [x] Root cause (merge): contents edits (Book.toc) are keyed by chapter uid. "Merge into previous" deleted the
      absorbed chapter, so its entry - with a page number typed in Edit contents - pointed at a chapter that no
      longer existed and contents_rows dropped it (Phase 5 only said so in the status line). The surviving
      chapter keeps its uid, so its own entry was never the problem.
- [x] Fix (BookForge.App.merge_ch, bf_pdf.merged_contents_page / merge_contents_edits): the absorbed chapter's
      typed number moves to the surviving chapter's entry when that one has none; when both have different
      numbers the user chooses (Yes = keep the surviving chapter's, No = keep the absorbed chapter's, Cancel =
      no merge, nothing changed). The absorbed entry's other changes (typed text, formatting, hidden) go with it,
      and the status line says so. The rule is applied to an open Edit contents window too (its pending changes
      are used, as Preview does, and its Cancel goes back to the merged pre-window contents); Specific Text Edit
      loads its contents page again when a typed number changed elsewhere, so saving it can't restore old numbers.
      A typed number stays only a printed label: the chapter starts where the layout puts it (log note as before).
- [x] Unchanged: chapter ids; renaming / moving chapters (the number stays with the surviving chapter's id);
      projects without typed numbers or without contents edits merge exactly as before (contents stay automatic).
      Note (existing design, not changed here): once the contents were edited, their order is the order kept in
      Edit contents, so moving a chapter on the Chapters step didn't move its contents entry (changed in Phase 8:
      the two chapters' entries now swap too).
- [x] tests/test_contents_merge_180.py (new): merge rules; merge into an entry without a number; conflicting
      numbers (Cancel, keep absorbed, keep surviving); save/reopen; rename + move after merging; open Edit
      contents window; Specific Text Edit's contents page; an older project without contents edits or chapter
      ids; labels bound to the same setting keys, presets and older settings files; messages and printing notes.
      22 checks fail on the Phase 5 code. tests/test_blanks_180.py: the Phase 5 merge check now expects the
      number to be kept.

## 1.8.0 - drop chapter start down, custom signature sizes (Phase 7, 2026-10-28; unreleased)
Both reported defects were first reproduced on the original code (GitHub main 70839fc): "Drop chapter start
down" 1 in + long first paragraphs left an empty page before every chapter (Digest: pages 1, 8, 15), and "4, 4,
6, 6" padded a 1-page folio book with 79 blank pages (2,674 of 7,956 plans wrong). Both were already fixed in
Phases 3 and 5 and stay fixed (checked again below). Tracing them further found these, fixed now:
- [x] Drop bigger than the page has room for (bf_pdf.build_pdf): the drop was a fixed space before the title
      block, whatever the page size. On small pages (Pocket, A6, Mass Market with 3-4 in), or before a tall opening
      picture (any page size), the title block or the picture couldn't follow it: the page was left with only the
      drop space on it (an empty page), or the number line stayed alone at the bottom with the title on the next
      page, or the opening heading / drop cap lines went to the next page. A drop typed above the room of the page
      (e.g. 6 in on Mass Market; the field takes up to 12) stopped the book with a ReportLab LayoutError. Now the
      drop is never so low that the title block and what the chapter starts with (two lines of text, as many as a
      drop cap spans, an opening heading and two lines, or the opening picture) can't follow it on the page - the
      same rule as title and part pages. Where it fits, the drop is exactly as set (unchanged books).
- [x] Continuous: a titled chapter whose first paragraph didn't fit in the rest of the page moved (title and
      paragraph together, ReportLab keepWithNext) to the next page, but its contents link stayed behind: the
      contents gave the page before the one the chapter starts on (also the opening-page number hiding and the
      running head). The link now moves with the title (Anchor keepWithNext in Continuous). The text layout is
      unchanged; only those contents numbers change (to the right page).
      Not changed (existing Continuous behaviour): such a chapter still starts on the next page instead of under
      the end of the previous chapter.
- [x] Custom signature sizes were read leniently (bf_impose.custom_sizes): "4.5, 6" became three signatures of 4,
      5 and 6 sheets, "0" / "-4" / a word were skipped, and a list without a number (or "Custom" with an empty box)
      quietly used the standard size. Now only whole numbers 1-200 separated by commas (spaces / semicolons) are
      accepted; anything else stops the preview / build with a plain message (window: Output step, Binding layout;
      headless: the log), checked before anything is written (bf_build.check_settings). Small layouts don't use
      the sizes, so they aren't checked there.
- [x] Printing notes: the pages the layout leaves blank on purpose are listed apart from padding, flyleafs and
      the blank pages you added - "Blank pages in the book on purpose: page 3 (the back of the front cover picture);
      pages 6, 10 (left-hand pages left blank so the next chapter starts on a right-hand page)". bf_pdf records why
      each planned page is blank (book._planned_blanks; build_preview result "planned_blanks").
- [x] Checked, not changed: no padding before imposition (the print PDF has only the book's pages); flyleafs and
      padding counted once; nothing carried over between builds/previews (plans and notes come from the current
      files); Standard / Perfect bound / Booklet plans unchanged; padding only completes the last signature.
- [x] Headless build: an unusable setting is logged as a plain message (no traceback).

## 1.8.0 - complete front & back editing (Phase 8, 2026-10-28; unreleased)
Inspected first: the page model (bf_matter, Book.matter, Book.toc), Specific Text Edit (select / commit /
_commit_section / _commit_contents), project save/load, and every output. Every page was edited with its own
words (and a picture where pictures go) and every format made from it, then saved and reopened. The preview, the
print PDF and the imposed PDF had every edit; the gaps were in the other outputs and around them:
- [x] Text before chapter 1 (read from the source or edited) was only in the PDFs: the EPUB, Word document, web
      page and text file left it out. Now in all of them, after the contents and the extra front page, as in the
      PDF (bf_export.front_text_blocks: an edited page, or the paragraphs read from the source; edited to nothing
      = none anywhere; a picture alone counts). It also has its own button on Front & back ("Text before chapter
      1", with the other pages) and a hint saying where its text comes from.
- [x] Word: an edited contents (Edit contents or the contents page in Specific Text Edit) was ignored - the Word
      file always had Word's own contents field, listing every chapter under its original title. Now it lists the
      edited entries in their order (renamed, formatted, indented, space above, added; hidden ones left out), a
      typed page number as typed, otherwise a PAGEREF field to a bookmark on the chapter's heading (Word fills in
      the real page when it updates its fields; LibreOffice does it on opening). An unedited contents is still
      Word's own contents field (same XML as before).
- [x] Same order in every format: the Word document had the contents before the work info / summary / notes
      pages (the PDF has them before the contents); the EPUB always put the extra front page before the contents;
      the web page and text file put an extra front page set "Before contents" ahead of the work info. All now
      follow the PDF: title page, bookplate, dedication, work info, summary, notes, extra front page (before or
      after the contents, as set), contents, text before chapter 1, chapters, THE END, end pages, Notes pages.
- [x] Making the book could overwrite its own source: with the source file kept in the book's output folder
      under the name BookForge gives a file (e.g. "My Book.txt" with plain text on, or BookForge's own "My Book -
      Print.pdf" used again as a source) the source was replaced. Now such a file gets " (BookForge)" added
      (bf_core.not_the_source; run_build, the imposition, the READ ME, the headless log) and the printing notes say
      so. Save project... refuses to save onto the source file.
- [x] Contents vs chapters: moving a chapter (Chapters step, or Move up / down on a chapter in Specific Text Edit)
      left an edited contents in the old order, so it no longer matched the book. The two chapters' entries now
      swap too (App.swap_chapters, bf_pdf.swap_contents_entries), including changes still open in the Edit
      contents window. Editing the contents while a chapter was left out (unticked) dropped that chapter's entry,
      so putting it back lost its typed page number and words; those entries are now kept in place
      (bf_pdf.keep_left_out; Edit contents' Undo all still drops everything).
- [x] What a format can't hold is said in the printing notes and the log instead of being left out quietly
      (bf_build.format_limits): the edited bookplate (a print page: print PDF and Word only), edited Notes pages
      (lined pages for printing only), typed contents page numbers and contents entry formatting (the EPUB, web
      page and text file reflow and have no page numbers: print PDF and Word), pictures on edited pages (the text
      file has none), edited back-cover text when the cover isn't being made. The help text, the README and the
      Specific Text Edit hints say the same.
- [x] Checked, not changed: typing on a page is kept when another page, a chapter or another step is opened, and
      Preview, Make the book, Save project, Re-read source and closing all take the latest typing first; edits go
      to the page being edited (never a chapter); save / reopen brings back every page, heading, picture and the
      contents edits and makes the same files; Re-read source names the edited pages read from the source and
      keeps the user's own pages; the source file is never written to.
- [x] Unedited books: the print PDF is identical to Phase 7 (36 test books, every character and picture
      position); the EPUB, Word, web page and text files differ only by the order fixes above and the text before
      chapter 1.
- [x] tests/test_front_back_180.py (every page x every format, pictures, order, notes, Word contents incl. a
      LibreOffice check where installed, EPUB placement, save/reopen, source never overwritten, contents
      following chapters, window checks). Its bug checks fail on the Phase 7 code.

## 1.8.0 - title and heading settings in every format (Phase 9, 2026-10-28; unreleased)
Traced first: the Layout tab's "Titles: alignment & position" settings (tp_align, tp_pos, tp_title_size, ch_align,
chapter_sink, part_align, part_pos, part_size; checked by bf_pdf.title_layout) were used only by bf_pdf (print PDF,
preview, imposed sheets). The EPUB and web page centred every title in a fixed stylesheet, Word centred its
Heading styles and title paragraphs and put the title page title a fixed 140 pt down (its book title size ignored
"Book title size"), and the cover drew its own centred title at a fixed height. Chapter title size and the titles
font were already used by Word (Heading styles) and the PDFs; the EPUB and web page have no font settings
(unchanged).
- [x] One source of truth: bf_export.title_look reads the same checked values as the PDF (title_layout); no new
      Layout controls. What each setting moves is kept apart as in the PDF: title page (title, subtitle, author,
      credit; the bookplate stays centred), chapter titles (number line, title, chapter subtitles) and the
      headings BookForge adds (Contents, Work info, Summary, Notes, extra front page, end pages) = ch_align,
      parts = part_*. Headings typed in the text, the dedication, THE END and section breaks keep their own look.
- [x] EPUB and web page (bf_export.title_css, added after the fixed stylesheet so it wins; the chapter number line
      and title in a div "chead", parts in a div "part" in the web page too): text-align for each title; positions
      as space above (a screen has no fixed page): title page margin = 1.25 x its % (20 % -> 25 %, the old margin),
      part margin = its % (30 % = the old EPUB margin; the web page's part titles now get it too), chapter drop =
      padding in ems (drop / text size, none in Continuous, as in the PDF); Book title / part title sizes in ems of
      the text size (0 = automatic keeps the old sizes). The number line has no first-line indent any more, so it
      lines up with its title.
- [x] Word: Heading styles carry the alignment (Heading 1 = parts when the book has parts, else chapters) and the
      part size (part_size, or 1.2 x the chapter title size as in the PDF); title page paragraphs follow tp_align
      and Book title size; positions are the PDF's on Word's real pages: space above the title page title =
      tp_pos % of the text area, part titles part_pos %, chapter titles + the drop (never so much that the block
      leaves its page, estimated); generated headings and chapter subtitles follow ch_align. With the standard
      settings the title page title and part titles move to the PDF's places (Robert chose "Match the PDF").
- [x] Cover: the cover is laid out apart from the title page, so it gets its own settings (Robert's choice):
      cover_align ("Same as title page" (standard) / Centered / Left / Right: title, subtitle and author lines) and
      cover_pos (% down the front panel where the title line sits, 5-85, standard 32 = where it always was), Output
      tab, Cover group. Standard values draw the cover exactly as before; the title never leaves the cover and the
      subtitle never runs into the author line. Both are in TITLE_LAYOUT_KEYS (older projects get the standard
      values) and bf_placement.SHEET_ONLY_KEYS.
- [x] Not changed: the PDFs (print, preview, imposed: identical to Phase 8 for every setting); the plain text file
      (no layout); EPUB/web page fonts.
- [x] tests/test_title_exports_180.py: PDF positions; preview = print = imposed (rendered); EPUB and web page read
      with a small CSS cascade (specificity, order, inline styles, inheritance) on the real files; Word styles and
      paragraphs (and, where LibreOffice is installed, the Word file laid out and measured); cover on its own;
      what keeps its own look; plain text unchanged; project save/reopen; older projects; window checks. 14 of its
      checks fail on the Phase 8 code (which then stops at the missing cover settings). Also checked in Chromium
      (not part of the tests): every title's alignment, size and position in the EPUB pages and the web page.

## 1.8.1 - "Fit contents on one page" (2026-10-28; unreleased)
Traced first: the contents page is one ReportLab table (bf_pdf.BookTOC, a TableOfContents) made from
contents_entries + the Edit contents changes (apply_contents_edits), with the paragraph and table styles of
contents_styles(variant). "Contents spacing" only ever picks one of those fixed looks: Normal, Compact, or
Automatic, which tightens the spacing (type never below 8 pt) only when the last contents page would hold just a
few entries. Nothing aimed at one page: a list taller than the text area is split over as many pages as it needs
(the table splits; every page gets its page number). So there was no way to ask for one page.
- [x] Setting toc_one_page ("Fit contents on one page", Front & back -> Contents page), off as standard; in
      DEFAULTS, saved in projects; projects and presets without it open with it off (open_project_dialog's
      setdefault list too). Off: the contents are made exactly as in 1.8.0 (same code path).
- [x] bf_pdf.fit_contents: measures the contents list with the paragraphs, styles and table the contents page
      draws (contents_height = BookTOC.wrap's table) against the room under the heading, and uses the first look
      that fits, in this order: 0. the look the contents have without the option (Normal, Compact or what
      Automatic chose; unchanged if it fits); 1. no space between entries, less above
      part entries; 2. tighter line spacing (down to 1.15 x the type); 3. smaller contents type in 0.25 pt steps,
      never below max(8 pt, 0.7 x the body text size); 4. less space under the contents heading (20 -> 6 pt).
      Only the contents list's own styles change: the heading, the body text, chapter titles, margins and page
      size are not touched. Long titles wrap; page numbers stay in their own right-hand column (so the height
      doesn't depend on them and the multi-pass build can't loop: the look is chosen once, before the passes).
- [x] Can't fit at a readable size: the contents are made exactly as with the option off (all entries, normal
      look, Automatic/Compact as set) and a WARNING (log, printing notes, preview window info line) says how
      many pages it needs and what to do (shorten titles, hide entries, bigger page / smaller margins, or untick).
      Decided by the measured layout, not a chapter count. Safety net: if the contents still ran onto a second
      page (BookTOC counts its splits), the result is reported as not fitted.
- [x] Front & back shows a line under the option, worked out before any preview (contents_fit_estimate: the
      same measurement without typesetting the book): "The contents take about N pages. Tick to fit them on one
      page.", "The contents fit on one page (...)", or the warning. The "Automatic" spacing decision moved into
      automatic_contents_variant (used by build_pdf and the estimate; same logic as before).
- [x] Unchanged: Edit contents (rename, reorder, hide, add, typed page numbers = only the printed label, Indent +,
      space above, formatted entries), chapter order, pagination of the chapters (the chapters start earlier
      when the contents take fewer pages; the contents numbers are their real pages), EPUB / Word / web page /
      text files (they have no fixed pages; Word keeps its own contents).
- [x] tests/test_contents_one_page_181.py: reads the contents pages of the real PDFs (every word and its
      position): off / older settings identical; short list unchanged with the option on; 30, 46 and long
      wrapping titles on one page with nothing missing, cut, overlapping or below the text area, page numbers on
      the right, type above the limit; 120 chapters and 14 very long titles: normal contents + warnings; edited
      contents with parts; preview = print = imposed sheets with right-hand starts and blank pages; projects;
      on/off; the estimate = the PDF; window checks. On the 1.8.0 code it stops at the missing option.

## 1.8.1 - page numbers: numerals, number pictures, positions (2026-10-29; unreleased)
Traced first: page numbers are drawn only by bf_pdf's page furniture (onPageEnd of both page templates) from
BookDoc.page_label (pn_mode decides which pages count and where 1 is; "Roman front matter" uses roman().lower()
before chapter 1); the same labels go to the contents (TOCEntry) and to Edit contents (toc_labels). Positions
were "Bottom center" (default), "Bottom outside", "Top outside", "None"; pn_style (Rule above / Plain / Dashes) is
the decoration. The preview and imposed sheets are made from that PDF (imposition only places pages; its tiny
signature numbers are marks, not page numbers), so no second number can come from imposition. Word: a centred
PAGE field in the footer (header for Top...), nothing else. EPUB / web page / text: no page numbers.
- [x] bf_folio.py (new): numerals Arabic (standard) / lowercase / uppercase Roman (roman_numeral: subtractive
      forms, 1-3999, None outside - printed in Arabic with a note) / custom digit images / custom whole-number
      images; file-name patterns ({number}, {number:N} zero-padded; detect_pattern works it out from the files);
      folder checks (digit_files / check_digits / check_pack: missing, damaged, non-picture, > 4000 px); Folio =
      one book's numbers: text labels, pictures read when a page needs them (cached, each file once), the
      warnings (missing pictures by page number, Roman range, shrunk to fit, wider than the margin); anchor() =
      where a number goes (the four old positions computed exactly as before); drawing incl. contents numbers;
      Word format/alignment/notes.
- [x] Settings (bf_core DEFAULTS + PAGE_NUMBER_KEYS for older projects): pn_numerals (Arabic), pn_digits_dir,
      pn_glyphs_dir, pn_glyph_pattern ({number}.png), pn_img_height (0 = automatic: text size for digits, 2x for
      whole-number glyphs), pn_img_gap (1 pt). pn_position gains Top left / center / right, Bottom left / right,
      Middle outside edge (by the page's place in the book: odd = right-hand).
- [x] bf_pdf: BookDoc.page_value / page_label (numerals for the main sequence; the Roman front matter keeps i, ii,
      iii); furniture draws text through anchor() (old positions identical) or the pictures, kept inside the
      margin band (made smaller and said when too big); contents numbers drawn as the same pictures (typed numbers
      stay text: apply_contents_edits marks typed_page); notes -> log, printing notes, preview info line.
- [x] Projects: the ten digit pictures are kept in the book (Book.pn_digits, like the cover pictures) and used when
      the folder is gone; whole-number folders are only referenced; save_project also stores each folder relative
      to the project file and load_project uses that when a project was moved with its folders (moved_folders);
      otherwise the warning says the folder isn't there and the numbers print as 1, 2, 3.
- [x] Layout step: Numerals box; the picture settings (folder + Choose..., file names, picture height, space
      between digits, a status line with the numbers covered / problems, and a sample) appear only for the
      picture numerals; folders are refused (with the reason) unless usable; hints for Roman front matter, the
      Roman range, running headers at the top centre, the middle of the edge.
- [x] Word: Roman numerals as Word's own page-number format (w:pgNumType), left / centre / right; pictures and
      the middle / outside edge are said in the printing notes (bf_folio.word_note).
- [x] Checked: settings from before 1.8.1 and the standard print exactly as 1.8.0 (36 combinations of the old
      positions, styles and numbering modes: every character and line identical). tests/test_page_numbers_181.py
      (Cistercian numerals drawn as the codepo8 generator draws them - checked against the generator itself and
      against Robert's pictures of 1-20, not kept in the repository).
- [x] Found while checking (not new in 1.8.1, also in 1.8.0): with the window at 1400 x 1000, switching light/dark
      on the Output tab froze BookForge - two wrapping hint labels side by side kept changing each other's column
      width (BookForge.wrap_to_width rewrapped them back and forth forever). wrap_to_width no longer goes back up
      to the width a label just left (it keeps the narrower wrapping). Checked at 19 window sizes.

## Master Development Spec, Phase 1 (BF-017, BF-021) — feature branch phase1-bf017-reliability (not released)
Spec: BookForge Master Development Spec BF-001 - BF-021 (2026-11-11). Tracker: docs/COMMUNITY_FEATURE_BACKLOG.md.
- [x] BF-017 investigated (UI -> worker thread -> load_book -> build_preview / run_build -> bf_pdf.build_pdf ->
      ReportLab multiBuild): no infinite loop and no blocked window found (the work runs in a thread and the window
      stays responsive). Reproduced: a very slow operation on long paragraphs - ReportLab re-wraps the whole rest of
      a paragraph on every page it continues on (Paragraph.split -> P2 re-broken), so time AND memory grow with the
      square of the paragraph's length: one paragraph of 80,000 words 344 s / 2.2 GB; a chat log of 12,000 lines
      joined with <br/> 456 s / 4.8 GB (verse blocks are such paragraphs too); a 200,000-letter word with no spaces
      129 s; 80,000 CJK characters without spaces 65 s. Normal books are linear (20,000 paragraphs, 10,782 pages:
      43 s). Repeating a build in one session doesn't slow down.
- [x] Fix: bf_pdf.LongParagraph (paragraphs with more than 3,000 characters of markup). When it continues on a new
      page, its rest is handed on as pieces of 80 lines made by ReportLab's own split code from the lines it has
      just worked out (only at the text frame's width; not for paragraphs whose lines have different heights -
      words set bigger than the text - which stay as before). Pieces from the middle have no space above/below,
      no widow/orphan rule at their joins, and justify their last line; the line break ReportLab puts at the start
      of a continued rest is kept only where that rest would start (the top of a page). Result: every character,
      line and picture at the same place (to 0.001 pt) and the same rendered pages; 80,000 words 9.9 s / 92 MB,
      12,000 lines 10.3 s / 135 MB, the long word 5.3 s, the CJK text 7.8 s. Books without such paragraphs: the
      same PDF drawing commands byte for byte.
- [x] Progress and Cancel: bf_pdf.Progress (ReportLab's progress callback) -> the status line shows the step, the
      page reached ("page 120", "page 7 of 120 (pass 2: ...)") and the time so far; a Cancel button (only while a
      preview or build runs) stops typesetting at the next page (Cancelled). A cancelled preview removes its
      temporary folder; a cancelled build has written nothing (ReportLab writes the PDF only when all pages are
      done; a temporary print PDF and a folder made for the build are removed). Once the pages are finished
      (progress.lock()) the files are saved without stopping. The worker only puts messages on the queue; poll()
      changes the window. No time limit for real books.
- [x] BF-021: "Typesetting pages (this can take a while for long books)...".
- [x] tests/test_typesetting_reliability.py.
- [!] Found, not changed in this phase (need a decision): pdfium used by the preview window and a PDF being read at
      the same time can crash (1 of 7 stress runs); a link / word with no spaces longer than a line runs off the
      page (pre-existing); continued line-break paragraphs (poems, chat logs) start each new page with an empty
      line (pre-existing ReportLab behaviour, kept exactly); an editor indent wider than the text area puts one
      word per line (thousands of pages); a chapter title longer than a page stops the build with ReportLab's
      LayoutError.

## Master Development Spec, Phase 2 (BF-007, BF-008, BF-011, BF-012, BF-013) + the five Phase 1 findings — feature branch phase2-ao3-html-notes (not released)
Based on phase1-bf017-reliability. Tracker: docs/COMMUNITY_FEATURE_BACKLOG.md.
- [x] Version 2.0.0 (approved: the 8 phases are the 2.0 update): APP_VERSION "2.0.0", BUILD_DATE "2026-11-12",
      version_info.txt 2.0.0.0, README's version notes. Not released or tagged. The release notes written into
      build-cross-platform.yml still describe v1.8.1 (workflows unchanged; to be updated at release time).
- [x] Phase 1 findings fixed (tests/test_print_fixes.py):
      pdfium only through bf_pdfin.PDFIUM_LOCK (open_pdf / render_page / page_count / close_pdf; the PDF source
      reader a page at a time; bitmaps copied and freed under the lock) - the preview and page-placement windows
      use it; 12 stress runs of thousands of overlapping calls without a crash (before: 1 crash in 7).
      A link wider than a line: its paragraph is set without hyphenation (with it, ReportLab broke the link once
      at "/" and left the rest on one line past the margin); the log says so. Ordinary paragraphs unchanged.
      A paragraph with line breaks (poem, chat log) continued on a new page no longer starts it with an empty line
      (BookParagraph drops the break ReportLab puts first); the source's own empty lines stay. The same lines in
      the same order; such books get a few pages fewer (3,000-line chat log: 118 -> 114 pages).
      Indents leaving less than 1 in of text (or the whole frame when it is narrower) are made smaller in
      proportion (20 quotes: 264 -> 47 pages); the log says so. Ordinary indents unchanged.
      A contents entry taller than a third of the page is shortened with "..." on the contents page (the chapter
      keeps its whole title) instead of ReportLab's LayoutError stopping the build; the log says so.
- [x] BF-007: bf_core.ao3_work_page (browser-saved AO3 work page: keep dl.work.meta as AO3's download has it,
      #workskin and the afterword; leave out navigation, work menus, Actions, kudos, comments, the comment box,
      bookmark form, series navigation and the footer; nothing inside .userstuff is touched; one-shots get one
      chapter named as the work) and ao3_page_text (a whole page pasted as text: cut only at the site's own
      blocks, recognised by several fixed lines). AO3's Download > HTML and ordinary pages are read as before.
      Both follow the existing "Remove Gutenberg / Standard Ebooks / AO3 boilerplate" tick box (no new toggle).
      Pasted text: a note sentence starting "Chapter one ..." stays in the note; "Notes:" under a chapter line
      is not its subtitle.
- [x] BF-011: bf_core.html_picture (relative / URL-encoded / file:// paths, data: URIs; remote pictures never
      fetched); every picture normalised like other sources (WebP -> PNG/JPEG; GIF kept); pictures between the
      words of a paragraph stay in their place (only with "Include pictures from the source" on - off, the
      paragraph stays one paragraph as before); one WARNING names missing / remote / damaged pictures; with the
      option off a note says how many pictures the page has. bf_pictures.is_animated / print_still: the print PDF
      uses an animated picture's first frame that shows something; EPUB / web page keep the animation.
- [x] BF-012: bf_keepfmt.css_selectors (class rules inside boxes, AO3 #workskin rules), Context.block_font /
      inherited colours for boxes, the inner span's colour wins; a site's own colours (tag-only rules outside
      #workskin, near-white text, an AO3 page's site skin) are never printed. Keep the source's formatting off:
      no colours, typography as before.
- [x] BF-013: layout-only CSS (display: block / flex / inline-block, float) separates names, times and header
      lines shown on lines of their own (no more "Bob12:01Are you"); loose text in boxes keeps the box's look;
      tables one line per row; nested boxes in order; inherited alignment and indents (keep format on).
- [x] BF-008: Author's notes "Collect at the end of the book" (bf_matter.AN_COLLECT, notes_appendix): an
      "Author's Notes" section after THE END (or the last chapter), each chapter's notes under its name, in book
      order, labels and formatting kept, each note once; AO3's "See the end of the chapter" pointers left out
      there; contents entry with its page (Edit contents can rename / hide it); chapters left out leave their
      notes out. EPUB (own file, nav entry), Word, web page and text file the same; Word's contents list leaves
      the entry out (no page reference). The three existing choices and the standard (Set apart) unchanged.
- [x] Tests: test_print_fixes, test_ao3_pages, test_source_pictures, test_source_colours, test_html_layouts,
      test_notes_appendix.
- [!] Not done (decisions): rich clipboard paste (the paste box is plain text); EPUB sources don't get the new
      layout / picture-placement handling (HTML files only); appendix heading, placement and grouping as
      proposed; Word contents without the appendix entry.

## Master Development Spec, Phase 3 (BF-014, BF-015, BF-016, BF-018) — feature branch phase3-pdf-ocr-footnotes (not released)
Based on bookforge-2.0 (Phases 1-2, version 2.0.0). Tracker: docs/COMMUNITY_FEATURE_BACKLOG.md.
- [x] Audit first (synthetic PDFs, Word, Markdown and text files; the code before Phase 3): OCR-layer scans
      imported the page picture AND its text (also when the text is drawn under the picture); a picture cropped
      in the PDF came in whole - the words hidden around it included - and split the paragraph above it; a picture
      in a form XObject landed after the page's text; a pale page background came in as a full-page picture;
      pages without text were dropped silently with pictures off; footnote markers stayed plain digits glued to
      words, pdfium's line break after a raised marker split paragraphs (and moved text after the notes), notes
      waited for the end of whatever paragraph was open, a note's second line became its own paragraph. Word:
      superscript / subscript lost, w:caps text lowercase, Insert > Symbol characters (w:sym) dropped, footnotes,
      endnotes and text boxes dropped silently, a page break glued two paragraphs. Markdown: underlined
      headings, quotes, links, code, escapes, hard breaks, tables, code blocks, inline HTML and pictures printed
      as raw markup. Text: UTF-16 files (Notepad "Unicode") read as NUL-filled garbage; Cyrillic / Greek code
      page files as accented-Latin gibberish. Keep-as-is: fine (unchanged).
- [x] BF-014 (bf_pdfin): _page_objects - every picture's box on the page (through form XObject matrices), the
      part its clipping path shows, drawing order; text objects with their render mode; drawings. A picture with
      hidden text over it (invisible OCR text, or text drawn before and covered by it) is a scan with OCR: its
      text is read, the picture left out. Pictures are cropped to what shows and placed by their visible top. A
      plain pale picture under most of a page with visible text on it is a page background (left out). Pictures
      with words printed on them: both kept, a log note.
- [x] BF-015: OCR text layers reported (check the text; pictures inside scans can't be separated: Keep as is);
      text-less pages named in a WARNING with pictures off (before: silent), kept as pictures with them on (also
      vector drawings); pages with vector drawings named (only their words come in). No OCR engine added.
- [x] BF-016: raised smaller runs are superscripts (<super>); a line pdfium split after one is joined again;
      notes at the page bottom are grouped (a note's next lines, a note going on to the next page) and each goes
      right after the paragraph with its marker (same sign, this page first, then the pages before); a note
      whose marker isn't found stays after its page's text with a WARNING.
- [x] BF-018 (bf_core): Word - run text read with w:sym (Symbol font table, common Wingdings; others named in a
      WARNING), footnote / endnote references (numbers raised; footnotes after their paragraph, endnotes at the
      end; Word's number formats), page breaks (new paragraph), w:caps, superscript / subscript; text boxes after
      their paragraph (not the old-Word copy). Markdown - setext headings, quotes, fenced code (verse lines,
      indents kept), tables, pictures on a line of their own (BF-011 rules), hard breaks, escapes, code spans,
      links' words, autolinks, simple HTML tags, entities, ***both***. Text - decode_text: UTF-16/32 with or
      without BOM, cp1251 / KOI8-R / cp1253 when the Western reading is accent-only gibberish; the log says which.
- [x] Keep the pages as they are: unchanged output (identical page streams). Found with the newest packages: pypdf
      7 raises DeprecationError when a turned page's rotation is moved into its content (copy_pages) - the
      GitHub workflows install the newest pypdf, so test_regressions_160 (and real turned pages) would fail. The
      turn is now made on the page's copy in a writer of its own: identical streams with pypdf 6 and 7.
- [x] Tests: test_pdf_rebuild_fidelity.py, test_docs_fidelity.py. Docs: help text, README (both).
- [!] Found, not changed: with Tk 9.0 (newest standalone Python builds) 4 checks of test_matter_180 (typing in
      Specific Text Edit's contents page) fail - also on 1.8.1; the workflows' Python 3.12 has Tk 8.6.
- [!] Not done (decisions / limits): footnotes as true page-bottom notes or chapter endnotes (a choice); notes
      print as ordinary paragraphs; pictures inside a scanned page; vector drawings (only words); small caps;
      Word text boxes inside tables; Markdown nested quotes / lists inside quotes, indented code; other code pages.

## 2.0.0 - Master Spec Phases 4-9, the UI redesign (UI Phases 0-11) and release preparation (2026-11-13 to 2026-11-30)
- [x] Master Spec Phases 4-9: languages and writing systems (BF-001, BF-002, BF-009, BF-010), custom page-number
      position and text flowing around it (BF-003, BF-004), guillotine and fore-edge marks (BF-005, BF-006),
      typography presets and paper (BF-019, BF-020), drop-cap tails, shaping / right-to-left / CJK line breaking,
      book words in the book's language, OCR with Tesseract, footnotes at the foot of the page. Status of every BF
      item: docs/COMMUNITY_FEATURE_BACKLOG.md.
- [x] UI redesign, branch ui-redesign from tag ui-baseline-2.0.0: design tokens and dark / light themes
      (bf_ui_tokens, bf_theme, bf_ui_kit, bf_ui_shell), the window shell, the seven steps rebuilt (Import Book,
      Book Details, Book Structure, Chapters & Contents, Page Design, Book Editor, Print & Export), Guided /
      Advanced, the first-book walkthrough and help (bf_help), drag and drop (tkinterdnd2), the sidebar's sections,
      the Find & replace emoji crash, printing files made all or nothing with a question before replacing files.
      Engine logic unchanged apart from the approved bf_build.py change (tests/test_ui_freeze.py).
- [x] Every 2.0 control kept on the same setting key; each screen compared with the 2.0 window by its own
      test (tests/test_ui_*.py, records in tests/fixtures_ui/), including 40 projects saved by 1.5 to 1.8.1.
- [x] Release preparation: tests print safely on a Windows console (cp1252); BUILD_DATE 2026-11-30; README,
      docs/UI_DESIGN_GUIDE.md, docs/BUILD_INSTRUCTIONS.md, docs/KNOWN_ISSUES.md; the release text in
      build-cross-platform.yml.
- [!] Open: Windows / macOS checks listed in docs/KNOWN_ISSUES.md; Guided mode at first start (decision);
      native review of the translations.
- [x] 2026-12-01, Robert's request (three open known issues): File > Open project while BookForge is busy asks (in
      BookForge's own question window, centred, like Replace existing files?) to stop the preview / printing files
      and opens the project when stopped (tests/test_open_while_busy_200.py);
      Title Case keeps Roman numerals and works in every alphabet (bf_pdf.title_case; tests/test_title_case_200.py);
      the book's earlier extra signature files are removed with Replace existing files, put back if anything
      fails (bf_build.stale_signatures; tests/test_output_overwrite.py). New texts translated; BUILD_DATE
      2026-12-01; approved engine changes recorded in tests/ui_engine_hashes.json.
- [x] 2026-12-01, the GitHub release: the tests pass on GitHub's Windows, macOS and Linux machines (screens set to
      1920 x 1080, records compared without paths / line endings / picture bytes / fonts that differ by computer,
      steady typesetting for job tests); Chinese and Japanese hanging punctuation fixed (bf_script.py).

## 2.0.1 - GitHub issue #9 and the contents page's sizes (2026-12-01)

- [x] Version 2.0.1 (Robert, 2026-12-01: a bug-fix and small feature update): APP_VERSION "2.0.1",
      version_info.txt 2.0.1.0, the README's tag example, the known-issues title and the macOS / Linux
      workflow's release notes. The tests' "2.0.0" records stay as they are (they are what 2.0.0 gave).
- [x] 2026-12-01, GitHub issue #9: "Custom position" with "Text flows around the number" and "Start at 1 on first
      chapter" printed the first chapter's page number over the text - the page's number zone is made when the
      page begins, before this pass knows the numbering starts there; it now uses where the first chapter began
      in the pass before (bf_pdf zone_frames; ZoneSettle makes another pass if that changes). Checked in
      tests/test_number_wrap_200.py (fails on 2.0.0, passes now).
- [x] 2026-12-01, Robert's request: the contents page's "Entry text size (pt)" and "Page number size (pt)" (Book
      Structure > Contents page; 0 = automatic, as before). The numbers - text or number pictures - at their own
      size, centred on the entry's line when they are pictures; the lines get taller and the number column wider
      so nothing overlaps; Automatic spacing and Fit contents on one page count them. PDF only (the e-book, Word
      and web contents keep their own look). Checked in tests/test_page_numbers_181.py.

## 2.1.0 - your own colours (2026-12-07)

- [x] Robert's brief "Appearance Section: Custom Color Management" (2026-12-01) with his additions: Light
      mode, Dark mode and Custom colours; a diagram that shows in real time what a colour changes.
      Settings > Appearance: Dark mode / Light mode (BookForge's own colours, unchanged) / Custom colours, and
      Customize colours... (bf_ui_colors.py): the ten colours in groups, 15 swatches each (bf_colors.swatches:
      BookForge's colour first, then 14 picked as far apart as the colour allows while text stays readable),
      a Custom colour HEX box (6 digits, # optional, checked; invalid never applied), More colours... (the
      computer's picker), a live diagram of the window with the chosen colour's parts outlined and named, a
      readability note below 4.5:1, Reset to Default Colors (asks first; the set being edited only).
      Custom keeps one set built on Dark and one on Light ("Colours based on"); a change switches to Custom.
      Every other token follows one of the ten (bf_colors._FOLLOW); text on the action colour picks the more
      readable ink. Saved in ui.json (interface preference: never in settings.json, projects or presets).
      Live: the window is rebuilt (as for dark / light, ~0.6-0.9 s) and the colour window stays open.
      bf_theme.KEY names the ttk images by the exact colours. Texts in the 11 languages; Help paragraph.
      Checked in tests/test_colors_210.py (93 checks).
- [x] Version 2.1.0 (Robert, 2026-12-01: a minor update): APP_VERSION "2.1.0", BUILD_DATE 2026-12-07,
      version_info.txt 2.1.0.0, README tag example, known-issues title, workflow release notes (V2.1).

## 2.2.0 - the title page and the contents page your way (2026-12-07)

- [x] Robert's request (2026-12-07): the title page under his full control - override the other settings, delete
      all the text, a picture over the whole page, laid out how he wants. Book Structure > Title page:
      Automatic (from the settings, as before) or Designed, which opens the page designer (bf_ui_design.py;
      "Design the title page..." opens it again): the page at its trim size with the margins shown; text boxes (any words with {title},
      {subtitle}, {author}, {credit} filled in from Book Details; font, size, bold, italic, colour, alignment,
      line spacing), pictures (fit, fill the whole page edge to edge, or stretch), lines and boxes; drag to move
      (snaps to the edges, the centre and the margins), handles to resize, arrow keys (Shift = 10 pt), exact
      sizes in inches, order, duplicate, delete, undo / redo, the page's colour, start from the automatic page or
      a clear one. The designer draws the page with the same code as the PDF (bf_design.py), so it shows what
      prints. The design is kept with the book and in projects (pictures inside), not in presets. A designed
      title page has no page number; a bookplate "On title page" isn't printed with it (Book Structure says so).
      The e-book, Word document and web page get the designed title page as a picture, the text file its words.
- [x] Robert (11:03): the contents page can be designed too. A designed contents page has a contents list (its
      entries and page numbers filled in by the typesetting, so the numbers are the real pages; font, size, bold,
      colour, line spacing, space between entries, indent, numbers shown or not, number font / size / bold,
      leader dots / line / own character / none, number at the edge or after the title, links to the chapters),
      single entries placed anywhere, and one entry's own look (size, bold, italic, colour, space above, indent,
      no number). A list longer than its box continues on more pages with the same design, or is made smaller
      to fit (never under 4 pt, and never losing an entry). Edit contents' changes (renamed, hidden, added, typed
      numbers) are used. Text marked "only on the first page" stays on the first one.
- [x] Robert (11:42): the Automatic contents page under exact control too. Book Structure > Contents page >
      Your own look: entry font, page number font, space between entries (pt), indent for each level (in),
      heading font, heading size, space under the heading, leader (dots, line, own character) and the page
      number's place (right edge or after the title). Every one starts at automatic, which prints exactly as
      2.1 (checked page by page against the 2.1 code); "Fit contents on one page" and the page count worked out
      before a preview count them. PDF and its preview only.
- [x] Projects: format 2 only when a design is used (older BookForge versions then say the project is newer);
      every other project is written exactly as by 2.1.
- [x] Bugs found in the review: Title Case capitalises the first word after a colon, a dash, ? ! or a numbered
      full stop, and keeps acronyms and names with capitals inside them (NASA, McDonald's, O'Neill, iPhone) in a
      title that isn't all capitals ("Chapter Mix" stays read as a Roman numeral, as before); the Customize
      colours window fits a 1366-wide screen at 100 % and a 1920 one at 150 %; Settings & storage scrolls and
      fits a 768-high screen; the first window fits a 1366 x 768 screen above the taskbar; Settings > Appearance
      while a preview or printing files are being made says to wait instead of doing nothing.
- [x] Robert's choices from the review: the window remembers its size, place and maximized state (ui.json);
      Chapters & Contents opens with the first chapter selected; a busy message for light / dark and appearance.
      Releases are named "Release Vx" by the workflows.
- [x] Robert (evening): "the pages take a second or so". Measured on GitHub's Windows machine: the first visit to
      a step 0.3-1.3 s (Tk makes all its controls then), later visits about 0.1 s. Each step's page is now laid
      out in the background in the first seconds after start (and after a theme / language change; never while
      busy), behind the page in view, then taken away (App._warm_pages_soon / _warm_next): first visits about
      0.15 s. Fonts of the steps bar, sidebar, tags and sample pages are made once and keep their measured widths
      (bf_ui_shell.measured_font); the sample page is drawn once its size has settled. The remembered window size
      is checked again once the window is shown (Windows took the menu's height from it). Checked in
      tests/test_fixes_220.py.
- [x] Version 2.2.0 (Robert, 2026-12-07): APP_VERSION "2.2.0", BUILD_DATE 2026-12-07, version_info.txt 2.2.0.0,
      README tag example, known-issues title, workflow release notes (V2.2).

## 2.3.0 - fixes after 2.2 (2026-12-08)

- [x] Robert (2026-12-07, 21:39): "Chapter Mix" printed "Chapter MIX" (read as the numeral 1009): after a number word a word
      of ROMAN_WORDS worth 500 or more is a word now ("Chapter Mix", "Part Di"; "Chapter LI" / "Liv" / "CIV" stay
      numerals, "Book MIX" written in capitals is kept). A designer text box grows to fit its words (typing, font,
      size, bold / italic, line spacing, a narrower box; downwards, upwards at the foot of the page; a design
      started from the automatic page too); a box made smaller than its words keeps its size and the words print
      smaller to fit it (bf_design.fitted_text; never under 4 pt) - nothing runs past a box. Checked in
      tests/test_title_case_200.py and tests/test_designs_220.py.
- [x] Bug check (2026-12-07 night): every setting control in the window (145 settings, 726 values) set in turn in
      the window with no window error, then a whole book (print PDF, imposed PDF, cover, EPUB, Word, web page,
      text) made with each value, and again with a designed title page and contents page: no errors, no broken
      files; the only refusals are impossible values with their message (sheet margins of 5000 / 10000 pt,
      Custom signature sizes with none typed). Script: kept with the 2.2 work files (sweep_220.py).
- [x] Texts in the 11 languages (machine-drafted, like the rest); Help paragraph; engine record (designs and the
      contents look approved; bf_design.py recorded from now on). Checked in tests/test_fixes_220.py,
      tests/test_designs_220.py and tests/test_contents_look_220.py.
- [x] The steps are made ready in the background only while nobody is switching steps and no side panel is due
      (App._warm_next); tests/test_i18n_200.py waits for each step's side panel after a language change (Print &
      Export's was not redrawn within 0.4 s on GitHub's Intel Mac).
- [x] Version 2.3.0 (Robert, 2026-12-08: "LETS DO V2.3" - the fixes after 2.2 as their own release; V2.2 stays as
      it was): APP_VERSION "2.3.0", BUILD_DATE 2026-12-08, version_info.txt 2.3.0.0, README tag example,
      known-issues title, workflow release notes (V2.3).

## 2.3.1 - nothing cut off in any language (2026-12-08)

- [x] Robert (2026-12-08): "take a look at all recently implemented things and verify all the features and
      translations work". Every 2.2 / 2.3 feature used in the window with the example book (the window's size kept,
      the first chapter chosen, Title Case and "Chapter Mix", the contents page's own look in the PDF, both
      designers - typing, dragging, resizing, undo, pictures, lines, boxes, a single entry, an entry's own look, a
      list continuing on two pages - the page numbers against the pages the chapters start on, the seven kinds of
      file, the busy messages, the colours and settings windows, the steps made ready in the background): all as
      designed. Then every step and window in the 11 languages, on a 1440 x 900 and a 1366 x 768 screen.
- [x] Found and fixed (2.2 / 2.3 windows): the designer's top row of buttons ran off the window - Undo and Redo cut
      off or hidden (the contents page's in English too) - it goes on to a second row now, Undo and Redo together;
      the {title} ... {credit} buttons, Duplicate / Delete and the Order buttons wrap the same way; the place and
      size fields' names were cut to 7 letters ("По горизонтали"); the notes about the page were cut to one or two
      lines (they are under the page and the panel now, across the window, with as many lines as they need, and the
      page's picture is made a little smaller when the window would be taller than the screen); "Delete" and "Down"
      were left in English (key names, so not listed: marked as texts now, 10 translations) and the font list
      showed "Times (built-in)" untranslated. Book Structure: the line under Automatic / Designed ran off the card
      in 5 languages and pushed the Design... button off it; the overview's rows ("Title page · designed", long
      chapter names) ran under the column on the right - both wrap now.
- [x] Older, found on the way: the colour names in Customize colours (2.1) were cut in 5 languages (now as wide as
      the longest name; English unchanged); the window's title stayed in the language BookForge started in after
      choosing another one. Checked in tests/test_fixes_231.py (every language, both screen sizes: 373 checks,
      200 of them fail on the 2.3.0 code).
- [x] Robert (2026-12-08): "Yes, fix them too" - the older labels of the steps (the same in 2.1) cut off in some
      languages or on a 1366 x 768 screen: the sidebar's "YOUR WORKSPACE" and "New to bookbinding?" (wrap; its two
      buttons on two rows when needed); Import Book's tick boxes (App.wrap_button: a ttk tick box or choice wraps at
      its width), the second source choice (under the first when there's no room), the section-break markers hint;
      Chapters & Contents' six buttons (two lines in a button when needed) and "use its chapter words" (under the
      language list); hints beside a number box (Print & Export's offsets, paper thickness, Page Design's font
      files: App._hint_beside); the sample page's One page / Spread (under the page counter when needed); Book
      Structure's row names; the cards' headings (bf_ui_shell.Card: a title wraps beside its tag, again when the
      tag's words change, e.g. "Exact page"); the Book Editor's chapter buttons (Add chapter on a row of its own when
      needed); the Book Editor's "(default)" size translated; Import Book's "What happens next?" no longer stays
      hidden after a preview and a language change on a 1366 x 768 screen (App._fit_import_side). Rows of buttons
      use bf_ui_shell.flow (moved there from bf_ui_design). English looks as before (Linux's fonts: the help card's
      Help button goes under Walkthrough - it was cut off). Checked: every step and window in the 11 languages on a
      1440 x 900 and a 1366 x 768 screen, no text cut off; tests/test_fixes_231.py (441 checks).
- [x] Version 2.3.1 (Robert, 2026-12-08: "New release V2.3.1" - V2.3 stays as it was): APP_VERSION "2.3.1",
      BUILD_DATE 2026-12-08, version_info.txt 2.3.1.0, README tag example and "New in 2.3.1", known-issues title,
      workflow release notes (V2.3.1).

## 2.4.0 - quality of life: Home, bigger previews, snap lines, no flashing (2026-12-09)

- [x] Robert (2026-12-09): the preview can't be made bigger. All three places: a step's side column (the page
      previews) was a fixed 390 px - it now grows with the window (390 until the cards have 880 px, then half of the
      rest, up to 760; bf_ui_shell.StagePage.side_width_for) and its edge is a handle (drag; double-click: automatic
      again; the width is the same on every step, ui.json "side_col_w"); every page preview has a Bigger view button
      (and double-click on the page): the page in its own window that grows with it and follows the card (PageZoom);
      the Preview window opened at 1000 x 920 (under the taskbar on a 768 or 900 px high screen) - it fits the screen
      now and opens at the size it was closed at, or maximised (ui.json "preview_size", "preview_zoomed"); the page
      designer's page now grows and shrinks with its window (bf_ui_design: ox / oy, _canvas_resized).
- [x] Robert: Home "reverts you all the way back". Chose option 1, the book overview: with a book open, Home shows
      Continue where you left off (the step you were on, a line of what it holds now, Continue: <step>, Preview book,
      Save project, Generate printing files), Your book (title, author, source, chapters, pages from the last
      preview, page size, the project) and The seven steps (each with a line of what it holds now - only real
      states - and Open); no book: the welcome as before. BookForge opens at Home. On Home with a book the footer's
      Continue goes back to the step (it said New project). The overview follows the book while it is shown. Ctrl+0
      opens Home. Kept in the sidebar ("leave it at the side bar unless you can find a better place").
- [x] Robert: the contents page designer's "invisible line". Root cause: snap_move drew the line tagged "ov" and
      _motion then called draw_overlay, which deletes "ov" - every line was wiped the moment it was drawn. The lines
      are drawn last now, with their names (Centre, Margin, Page edge, Lined up with another item); every line the
      box touches is shown; resized edges and the ends of a line snap too; boxes snap to each other.
- [x] Robert: switching steps froze and flashed the old screen. Measured on GitHub's Windows machine (screen grabs
      every 30-40 ms during 12 switches, 2.3.1 against 2.4.0, temporary branch probe-switch-240): 2.3.1 showed 3-50
      blank or part-drawn frames per switch and up to 2.3 s before the final page. Causes: the old page was taken
      away before the new one was laid out, the step's words, panels and chapter preview were brought up to date
      after it was shown, Chapters & Contents filled a hidden 16 px wide copy of the chapter preview with a whole
      chapter (Tk then worked out its lines for about a second), wrapped tick boxes measured their words again on
      every resize, and Book Structure made its overview anew (about 80 controls) every time. Now: a step is made
      ready - words, layout, side panels - before it is shown, on Windows behind a held paint of the pages' area
      (WM_SETREDRAW, then one RedrawWindow), one step at a time; the hidden chapter preview stays empty and the
      shown one has at most 3000 letters; tick boxes measure each word once; the overview is made again only when
      it changed. Result on GitHub's Windows machine: 0-4 part-drawn frames per switch (2.3.1: 3-50) and the final page
      sooner (out of Print & Export to Home 1.9 s -> 0.7 s, Page Design -> Book Editor 1.5 s -> 0.8 s), except the
      first time Book Structure is opened after starting: its many controls are painted for the first time then,
      about 0.7 s of drawing on that machine (later visits 0.35-0.4 s, 2.3.1: 1.1-1.3 s every time).
- [x] Review of every feature (Robert: "fix everything ... without breaking things"), found and fixed: the Preview
      window's note ran under its buttons (it wraps at its own width now); the Preview window gets Two pages side by
      side (1 alone, then 2-3...; kept in ui.json), Ctrl + mouse wheel zoom and Escape; Book Structure had no
      picture of the contents page its settings make (a Contents page preview under the overview, when there is
      room); Selected chapter's text didn't fill its card; the sidebar cut the open step's name ("Chapters &
      Conte...": two lines now); the smaller windows (Settings & storage, My fonts, Fonts & licences, About...)
      close with Escape; Home lists the last four projects (was one); chapters can be dragged to a new place in
      the Chapters & Contents list (as Move up / Move down, the contents follow), and entries in Edit table of contents; the new keys in Help → Keyboard
      shortcuts. Older, 2.3.1: wrap_to_width's function could be called with no event (test_ui_layout failed on
      2.3.1: "fit() missing 1 required positional argument").
- [x] Tests: tests/test_qol_240.py (each change above); test_ui_sidebar updated for Home's overview sections and
      "Recent projects". 51 new texts in the 10 languages (machine-drafted, need a native speaker's review).
- [x] Version 2.4.0 (Robert, 2026-12-09: "2.4.0 and push to GitHub"): APP_VERSION "2.4.0", BUILD_DATE 2026-12-09,
      version_info.txt 2.4.0.0, README "New in 2.4" and tag example, known issues, workflow release notes (V2.4).

## 2.5.0 - GitHub issue #11: page designs for odd, even and chapter title pages, single pages, Book flow; then Forgemaster

Plan (Robert, 2026-12-14, version 3): Book Forge\BookForge 2.5.0 (planned)\BookForge 2.5.0 plan - issue 11 page designer.md
(also in the Project), and Book Forge\BookForge 2.6.0 (planned)\BookForge 2.6.0 plan - Forgemaster.md (the wizard, built
after the page designs). Robert (2026-12-14): everything ships together, as one release; nothing goes to GitHub until
all of it is finished, then the branch is pushed and the release published (Windows, macOS and Linux downloads, full
notes) in one go. He first numbered it 2.6.0 ("these will all be 2.6.0"), then on 2026-12-15 made it 2.5.0 ("make it all
2.5"): the V2.6 release published that evening was taken down and V2.5 published instead. Until then: local commits on
branch bookforge-2.6.0 and a checkpoint per phase in his Book Forge folder (BookForge 2.6.0 (in progress)). The plan's recommended choices (the "(a)" of each decision) are used until he
answers them.

- [x] Phase 0 - baseline: GitHub main = 3b77a25 = the 2.4.0 source in Robert's folder; full suite run on it before
      any change (Linux, Python 3.12.3, Tk 8.6, xvfb, the workflow's packages incl. pdfplumber; results in the
      Phase 1 report). The comparison PDF sets for "Automatic = 2.4.0" are made at the start of Phase 2.
- [x] Phase 1 - "text flows around the number, or goes through it" made easy to find (window only; bf_pdf,
      bf_folio and bf_core untouched, so the engine-hash record is unchanged). Page Design > Page numbers & headers:
      - the Custom position box's two ticks ("Allow it inside the text area", "Text flows around the number") are
        one choice, "When the number is inside the text area": Not allowed: keep it in a margin / The text goes
        through it (the number prints over the text) / The text flows around it. It is kept in the same two
        settings (around = pn_custom_wrap, which always overruled the other; over = pn_custom_over_text; margin =
        neither): projects and presets of every version load and print as before; choosing "around" leaves
        pn_custom_over_text as it was; a combination is never rewritten just by being shown (App.pn_inside_choice,
        _pn_inside_chosen, _pn_inside_shown).
      - Clearance and Narrowest text beside it only show for "flows around".
      - The small two-page picture draws the text as grey lines: around the number (the zone from
        bf_folio.wrap_zone, as the PDF makes it) or under it.
      - Under Position, for the other positions: "Custom position: put the number anywhere on the page, even inside
        the text - the text can flow around it or go through it." (hidden once Custom position is chosen).
      - The two messages that named the old tick (the box's message and the preview's refusal in settings_problem)
        name the new choice; the help's two paragraphs and both READMEs too.
      - 9 new texts (6 retired) in the 10 languages (machine-drafted; the help paragraphs keep each language's 2.4
        wording with only the changed sentence replaced).
      - Not changed on purpose: bf_pdf's own refusal (only reached when building from the command line, the window
        refuses first) still names the old tick; it changes in Phase 2, when bf_pdf changes anyway.
      - Tests: tests/test_number_choice_250.py (28 checks, new); test_ui_census and test_ui_layout told about the
        approved change (MIRRORS; D2 for the refusal's wording; the two old tick boxes are the one choice). Full
        suite on the final code (Linux, Python 3.12.3, Tk 8.6, 1920 x 1200): 73 files, 4,804 passed, 0 failed,
        8 skipped (2.4.0 baseline: 72 files, 4,773 passed, 8 skipped; its 2 test_qol_240 failures at 1600 x 1000
        are the screen size - 71/71 at 1920 x 1200).
- [x] Phase 2 - odd and even page designs (engine + designer tabs).
      - book.designs["page_odd"] (its "use": odd AND even pages designed) and ["page_even"]: the page number item
        (font, size, bold / italic, colour, alignment, words before / after, a line above it, how the text meets it,
        Numerals and Numbering from Page numbers & headers, pictures fitted to its box), text boxes with {chapter}
        {part} {page} besides the Book Details fields, pictures, lines, boxes, a background colour; each item "front"
        or "behind" the text (behind = a form placed at the page's start and always defined at its end) and "Shows
        on" the title page / pages before the first chapter / blank pages / pages with a placed picture / chapter
        openings (an ordinary text page shows every item).
      - bf_pdf: the page furniture draws the page's design instead of the automatic number and running header; with
        Automatic the old code runs (onPageEnd=auto_furniture). Comparison books (work/compare_sets.py: 183 books,
        3,184 print and imposed pages - positions x styles x numerals, running headers, New / Right-hand / Continuous,
        numbering modes, Quarto / rotated Folio / Octavo, pictures, parts, notes pages, footnotes): identical to 2.4.0.
      - "Start from my current settings" (bf_design.auto_sides) = Automatic: 66 configurations, every word, picture
        and line at 0.00 pt.
      - Word: odd / even headers and footers (PAGE, STYLEREF for {chapter} / {part}); projects: format 3 only with
        these designs; printing notes for Word and the reflowing formats.
      - Window: Page Design > Page designs (first section, open in Guided mode); the page designer's Odd / Even tabs
        over a page of the book's own text; the text area's edges are the margins (mirrored on even pages, undo);
        Add page number, Shows on, Layer, Copy the odd page (mirrored / as is); the settings the designs replace are
        greyed with a line saying so; the side preview sketches the design; three small pictures.
- [x] Phase 3 - chapter title page design.
      - book.designs["chapter"] (use, items, text_top = "Text starts here", mirror_even): {chapter_label}
        {chapter_title} {chapter_subtitle} {chapter_number}; a line item can carry the ornament's diamond.
      - bf_pdf: for New page / Right-hand page and a chapter with a number line or title, ChapterPageStart (before
        the chapter's Anchor) marks the page and gives it a text frame from "Text starts here" (the template's own
        frames come back on the next page); the automatic heading isn't printed; contents numbers, bookmarks and
        running heads still point at the page; mirrored on even pages; titles made smaller to fit are named in the
        notes; Continuous mode keeps automatic headings (a note says so); parts unchanged.
      - "Start from my current settings" (bf_design.auto_chapter) = Automatic: 9 heading configurations (number line
        styles, ornament, Drop chapter start down, alignments, sizes, bold off, sub-headings, drop caps, Right-hand
        page starts, contents, Roman front matter): every word of the book at 0.00 pt.
      - Window: the Chapter title page tab (only its "Text starts here" line moves; mirrored on even pages; the
        chapter's words on the sample), its own Automatic / Designed choice; Drop chapter start down and Hide number
        on chapter opening pages greyed (Chapter styling's sizes, ornament and alignment are not: they also style
        parts, the contents title and other headings - a line says so).
      - Tests: tests/test_page_designs_250.py, tests/test_chapter_designs_250.py, tests/test_ui_page_designs_250.py;
        test_ui_layout (nine sections). 74 new texts in the 10 languages (machine-drafted).
- [x] Phase 4 - the text flows around (or goes through) a designed number.
      - BF-004's zones (zone_frames, ZoneFrame, ZoneSettle) around the number the page's design draws
        (bf_design.number_rect: its width and height for that page's label, words before / after, pictures), with
        the item's own clearance and narrowest text; odd and even pages each around their own number, decided at the
        page's start as before; a designed chapter page around its number in the same pass (BookDoc._chapter_page,
        under "Text starts here"); pages where the number doesn't show (Shows on, no number) get no zone, from the
        pass before, as BF-004 does. "Goes through it" (on top / behind) makes no zone. Fit contents on one page
        counts the odd design's number. The designer's page of text flows around the number (sample_frames).
      - Automatic and Custom position's own "text flows around": the same code (183 comparison books identical to
        2.4.0; tests/test_number_wrap_200.py passes unchanged).
      - Tests: tests/test_designed_number_wrap_250.py (odd / even places, clearance, words, Roman, digit pictures,
        Shows on, chapter pages, all three together, goes through, the designer's sample).
- [x] Phase 5 - Book flow checks.
      - bf_flow (new): after each build, a record of the book's flow (bf_pdf keeps where each page's text ends, its
        pictures, tables and drop caps, hyphen ladders, chapter pages, blanks and dropped numbers; nothing drawn
        changes). The numbers: pages, sheets of paper, signatures, blank padding for the last sheet ("N fewer or M
        more pages and none would be needed"), the spine. The checks: Sheet fill, Short last page, Uneven spread,
        Nearly empty page, Empty page, Blank pages from chapter starts, Number on a picture or table, Design item on
        the text, Number left out, Title made smaller, Header cut, Field empty, Hyphen ladder - each with its pages
        and what to do; thresholds and on / off are the window's preferences (ui.json "flow"), never the book's.
      - Window: Book flow... (Page Design > Page designs, and a Book flow row in Home's Your book): the numbers, what
        changed since the last preview, a strip of the book's spreads (signature bounds, chapter starts, blanks,
        padding, checks; a click opens that page in the Preview window), the checks with Go to page. The Print step's
        notes and the preview carry a "Book flow:" line. Nothing in it changes the book.
      - Automatic = 2.4.0: 183 comparison books identical (the record only adds data after the build).
      - Tests: tests/test_book_flow_250.py, tests/test_ui_book_flow_250.py; test_colors_210 knows bf_ui_flow.py is a
        window. 67 new texts of Phases 4-5 in the 10 languages (machine-drafted).
- [x] Phase 6 - Single pages.
      - bf_pdf: with page designs, every page's anchor is worked out as the page begins, from the story waiting to
        be typeset (story_start; BookDoc keeps the story each pass): the 8 words after its first word (the nth page
        of the book starting with them), a chapter's or section's own first page by its id, a page without words as
        the nth page after one with words; a DocIf (the blank page before a right-hand start) is decided for the
        page. A change (book.designs["changes"]) is found by its anchor in the same pass, never by page number, used
        only on the side it was made on, never on two pages; a chapter-wide change on its chapter's odd or even
        pages; chapter ids that changed (the source read again) are matched by the chapter's title. The page's own
        changes go into its zones and its furniture; the page's design is drawn in a form of its own (bfdf<page>).
        After the build: each page's anchor, what became of each change (on its page / moved / other side / lost,
        with the page that holds its words), what each page's design printed; the notes say which changes aren't
        used. bf_design: with_changes, change_of, carry_change (Apply mirrored / as it is, by id, twin or the only
        item of its kind), the anchors' words; bare_page / page_over_pdf (the page as printed without its design,
        the design over it); auto_sides's even items are their odd items' twins.
      - The page designer's Single pages tab: the last preview's real pages with the design (and the page's
        changes) over them as items; ‹ › and a page box, Two facing pages, Show only (changed, needs checking, flow
        checks, no number, design item on the text), Update the pages, the strip of pages; This change applies to
        (this page / every page of its kind / this chapter's pages on this side); Hide the number, Nothing on this
        page, Reset this page, Copy this page's changes (to the facing page, mirrored, or any page); the changed
        pages list with each change's state and Go / Apply mirrored / Apply as it is / Attach to page / Remove;
        Undo. The Preview window's Edit this page...; Page designs' line (changes, how many need a look) and Go
        through the pages...; Book flow's Fix it in Single pages...
      - Automatic = 2.4.0: 183 comparison books, 3,184 pages identical.
      - Tests: tests/test_single_pages_250.py (anchors = the pages' real first words in 4 layouts; changes on
        their pages only; moved / other side / lost; chapter pages by their chapter; nth; chapter-wide; nothing;
        the form; 200 reflows, never on another page; Automatic untouched), tests/test_ui_single_pages_250.py.
- [x] Phase 7 - flow fixes (Decision 13, recommended (a): Robert asked for everything).
      - One line long / short (at most 2 either way) for a page, or for a spread (kept on its left page, both pages
        stay level): the page's text area ends lower or higher (its last frame, zone frames and designed chapter
        pages too; back as it was when the next page begins); measured: exactly one or two lines more or fewer,
        the pages before unchanged, every word once and in order.
      - Start a new page before this paragraph: Block.page_before (projects: format 3), a new page unless the page
        is still empty (NewPageBefore); Word's page break before, the web page's / e-book's CSS. The Book Editor's
        New page before button (a framed paragraph with space above it); the designer's Start a new page before a
        paragraph... (the paragraphs that start on the page).
      - Tests: in tests/test_single_pages_250.py and tests/test_ui_single_pages_250.py. 94 new texts of Phases 6-7
        in the 10 languages (machine-drafted).
- [x] Phase 8 - finish (2.5.0's page-design part).
      - Help: a topic "Page designs, Single pages and Book flow" (6 paragraphs). README: "New in 2.5", Page Design,
        What it does. docs/KNOWN_ISSUES.md (5 lines), docs/COMMUNITY_FEATURE_BACKLOG.md (the #11 row).
      - Decision 9: Save design... / Use a saved design... in the page designer (a .bfdesign file: the three
        designs with their pictures and the margins; the margins are used only if you say so; Undo takes it back).
      - The printing notes: single-page changes and flow fixes are in the print PDF and the sheets only.
      - 21 new texts in the 10 languages. The full suite, GitHub Actions, the packaged apps and the release notes
        come once Forgemaster is done (one release: 2.5.0).
- [x] Forgemaster (2.5.0's second part; Robert's choices 2026-12-14: name Forgemaster, part of 2.5.0, fixes safe
      and unsafe settings after reading the code, a disclaimer that explains what it does).
      - bf_forge.py (no Tk): 49 checks over every BookForge setting (Book Details to Print & Export, the last
        preview's pages and Book flow's checks), each with why, where, and the changes a fix makes; must / should /
        could / note. Settings the user changed are locked (book.forge, saved in projects as settings["_forge"]);
        Unlock and fix. Finish my book (kind, binding, printer, paper: the settings shown before they are used), Make it
        fit (pages, signatures, spine, no blank last-sheet pages: small moves of type size, line spacing, margins and
        chapter starts, tried on real previews in the background), Print checklist, Your settings, the printing
        notes (what it left and why).
      - bf_ui_forge.py: the Forgemaster window (Fix / Unlock and fix / Go there / Leave as it is, Run Forgemaster:
        up to three rounds, a report, Undo the last run), the disclaimer (Continue / Save a copy first... / Cancel,
        once per book). Buttons: Home, File menu, beside Book flow..., the Preview window's Check this book....
      - Robert (2026-12-15), from the limitations: "Tier 3" only. Flow fixes without page designs: the engine
        keeps page anchors and flow fixes on any book (bf_pdf flow_changes; Automatic books without fixes print as
        2.4.0); a fix whose words no longer start a page is named in the printing notes. Spelling (bf_spell.py):
        the English words in small letters not in the word list (dictionaries/en_words.txt.gz: 261,924 words from
        the English Speller Database, size 80, all spellings; its notice in dictionaries/README.txt, bundled by
        build_exe.bat and both workflows, checked by tools/check_packaged_modules.py), where each is (Go there opens
        the Book Editor), Right in this book / in all my books; advice only, never changes the text.
      - Tests: tests/test_forgemaster_250.py, tests/test_ui_forgemaster_250.py. Texts in the 10 languages
        (machine-drafted). Help topic Forgemaster; README, KNOWN_ISSUES, COMMUNITY_FEATURE_BACKLOG.
- [x] Robert's report on the published build (2026-12-15): "when fixing a issue all issues disapear and also some
      issues getting fixed cause other issues". Reproduced (tests run the Fix button item after item on a book set up
      with problems) and fixed:
      - All the page checks went from the list after any Fix, Leave as it is or Check it again: a fix makes the
        preview out of date, and Leave as it is / Check it again / the run's report / words marked right / the
        disclaimer's tick counted as an edit of the book (book_rev), which also marked the preview out of date. Now
        Forgemaster's own record doesn't count as an edit (bf_ui_forge.keep_unsaved); after a real change the page
        checks are listed from the last preview, greyed, with Update preview (no Fix: they may be fixed already);
        and a Fix made with an up-to-date preview makes the preview again, then checks again.
      - A fix causing another problem (10 pt text on a Letter page made the lines too long, and the spacing too
        tight; a smaller page made them too short): bf_forge.follow_on tries each fix on a copy of the settings and
        makes the fixes of what it would cause with it (never a locked setting), up to three rounds; the row lists
        every change and says they are set together; when nothing prevents it, the row says what may need a look.
        Run Forgemaster: of two fixes setting one setting differently, the more important is made and the other is
        checked again next round (before, both were left).
      - "Must fix: 1 page(s) have nothing on them" after a flow fix: an engine bug 2.4.0 had too - a chapter whose
        last paragraph ended within its space after (6 pt) of the text area's bottom left an empty page before the
        next chapter, and after the last one (bf_pdf.FootnoteFlush found no room even for nothing). FootnoteFlush
        now always fits when it has nothing to print. The 183 comparison books are unchanged; 5 of tests/
        test_ui_layout.py's 149 cases had such empty pages in 2.0.0-2.4.0 (2.4.0 and 2.5.0 compared: the same text
        without them) and are compared with tests/fixtures_ui/layout_changes_2.5.0.json.
      - A page size or type size fix left Forgemaster's own flow fixes on pages that moved ("2 single-page
        change(s) aren't used"): when they are all its own (only lines long or short, nothing of yours on them),
        that item's Fix removes them and the next preview suggests new ones where needed.
      - Tests: tests/test_forgemaster_250.py (no fix causes something new without saying so, the Letter case, no
        empty page in 14 chapter lengths with and without a flow fix, the unused flow fixes), tests/
        test_ui_forgemaster_250.py (the page checks stay listed, greyed after a change, the preview made again
        after a Fix, two fixes for one setting in a run). 8 new texts and the Help paragraph in the 10 languages.

**3.1.0 (Robert, 2026-12-23, the published 3.0.0 on his PC)**

(Called 3.0.1 until 2026-12-24; Robert then chose 3.1 for the release. The branch keeps the name fix/3.0.1.)
- [x] "doesnt look like i can drag anything around"; "some of the picture changes and settings they just froze and I cant
      do anything with the picture now". Seen on his PC: a "Top of the chapter" picture in a book whose chapters run on.
      - The live page lost track of every picture that printed in the text because its type couldn't be used
        (bf_picflow.plain), of a picture across two pages and of a frame: no click, drag, double-click or menu. They
        all note their place now; the style of a picture's place (Pages.places) is its type.
      - "Top of the chapter" works in the first chapter of a Continuous book (it starts a page); a later chapter's
        settings window says at the top that it prints in the text.
      - Dragging: the picture goes along under the mouse; left / middle / right, the side of the text, top or bottom half
        by where it is let go; types with a place of their own print in the text once dragged into it; the page goes on
        scrolling at its edges; Escape; each drop says what it did or why nothing changed (LivePage.tell).
      - The strip of pictures follows Undo, inserting and removing; double-click: settings, right click: the menu.
      - Behind the text: a second click goes to the words.
      - Freezes: (1) Python let go of a closed window's variables in the thread that makes the pages, which then waited
        for the window while the window waited for it (bf_ui_shell.clean_in_window keeps them for the window's thread);
        (2) a big photo held the window up to 2 s for each change: pages made only for the screen leave out ReportLab's
        ASCII 85 step (bf_pdf._PdfConfig). The files you get are byte for byte as in 3.0.0.
      - Tests: tests/test_pictures_310.py. 8 texts in the 10 languages (machine-drafted).
- [x] "The books kinda looked different in the last update ... off center & off to the right". His remembered settings: margins
      3.4 in inside, 1.87 in outside / top / bottom, 9 pt text; paper Legal and a sheet margin (Advanced output settings, Top) of
      400 pt. The sheet margin prints the pages at 27 %; Forgemaster made the book's margins big enough on paper at that size
      (0.5 / 0.268 = 1.87, 0.91 / 0.268 = 3.4) and the type smaller to fit the lines; every later book started with them.
      - bf_forge: such a margin is advice only when it would leave the text less than 55 % of the page; two checks more: the
        sheets' own margins that shrink the pages (sheet_margins), margins that leave less than half of the page (text_block).
      - A new book with remembered margins like those: asked once whether to use the standard page (App._page_as_remembered).
      - The mouse wheel no longer changes a number box or a dropdown it passes over (Tk's own behaviour; every version so far):
        it scrolls the page.
      - Tests: tests/test_page_310.py. 15 texts in the 10 languages (machine-drafted).
- [x] "I need you to test for every kind of bug before we do the next release test everything on both legacy and experimental
      mode." Random books x random settings through every output with each word followed; messy files in six formats; every
      imposition layout; projects of 2.5.0 and 3.0.0; random editing with layout swaps; huge books; 11 languages at two window
      sizes; Forgemaster on random settings. Found and fixed (most of them older than 3.0):
      - Reading (bf_core, bf_pdfin): e-book files by any spelling of their names (%20, %D0..., NFC / NFD, capitals), SVG and data:
        pictures, missing parts said (_EpubNames); web pages without closing tags (_Page), inline tags round blocks, layout
        tables, lists in lists, captions, <dl><div>, pictures in headings / tables, MathML, ruby; Word content controls;
        prologues under another heading size (_openings) and a note when text before chapter 1 is left out; "Chapter N"
        headings with sections aren't parts; drop caps in rebuilt PDFs (_join_drop_caps).
      - Making (bf_pdf): a title taller than the page before a drop cap never ended (handle_keepWithNext), and a stop for any
        page that is never finished (_in_circles); endless words (BookParagraph.breakLines / split); running heads that wrap; a
        shaped picture with a wide indent; giant type; ReportLab's LayoutError in plain words; lines with emoji (wordCount);
        the empty line beside a drop cap (splitOn).
      - Letters a font hasn't got: Coverage.whole (drop caps, page numbers), Coverage._styled (bold / italic), DrawnWords (the
        cover), fonts whose letters are empty; converted fonts saved whole (bf_fonts).
      - The window with long books: shorter turns for the page-making thread (sys.setswitchinterval), the chapter cards read
        the list in one call, the contents estimate is remembered.
      - Tests: tests/test_bughunt_310.py, tests/test_import_310.py. 8 texts in the 10 languages (machine-drafted).

**3.2.0 (Robert, 2026-12-25 to 28)**

- [x] "i need you to do a 6 hour bug hunt on the app find any issues and fix them", made 9 hours on 2026-12-25 (3 h on Friday, 6 h on
      Monday 2026-12-28). 48 batches of fixes, roughly 100 separate faults, nearly all older than 3.2; every one is listed in CHANGELOG.md.
      - Reading: real books (Project Gutenberg texts and web pages, Standard Ebooks, IDPF's samples, AO3 and FanFicFare files), the same books
        printed to PDF by a browser and converted by other programs, 1,300 random books in five formats that must read the same.
      - Making: 400 books with random settings with every word followed, 220 random books compared with 3.1.0 page by page (218 the same,
        2 changed on purpose), covers and designed pages in 13 scripts, right-to-left lines compared with a browser.
      - Files: Word files against the official schema, e-books with the official checker, 107 books written in every format and read back.
      - The window: robots in both layouts (66,000 steps on the last day).
      - Tests: tests/test_bughunt2_import.py, test_bughunt2_pages.py, test_bughunt2_window.py, test_import_many_ways.py (253 checks and more).
        6 new texts and one corrected Help paragraph in the 10 languages (machine-drafted).
- [x] "I want to convert bookforge to have this as a option for people who dont want to download the app": BookForge Web, web/ in the repository.
      The app's own engine files run in the browser (Pyodide); nothing is copied, a GitHub job builds the page from them, tests it in Chrome and
      publishes it with GitHub Pages (https://chunksbabyruth.github.io/BookForge/). The first version: open or paste a book, chapters, page and
      sheet settings, the real pages, sheets and cover as a preview, the PDFs to download.
