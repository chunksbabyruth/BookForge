"""BookForge - one-click book maker (Windows GUI)."""
import copy
import dataclasses
import hashlib
import json
import errno
import os
import queue
import math
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback

import tkinter as tk
from tkinter import ttk, filedialog
from tkinter import messagebox as _tk_messagebox


class _Messages:
    """tkinter.messagebox with the title and message in the interface language (BF-002); each call looks the
    function up when it is made."""

    def __getattr__(self, name):
        fn = getattr(_tk_messagebox, name)
        if name.startswith("_") or not callable(fn):
            return fn

        def call(*a, **kw):
            a = tuple(T(x) if i < 2 and isinstance(x, str) else x for i, x in enumerate(a))
            for k in ("title", "message"):
                if isinstance(kw.get(k), str):
                    kw[k] = T(kw[k])
            return getattr(_tk_messagebox, name)(*a, **kw)
        return call


messagebox = _Messages()

from bf_core import (DEFAULTS, PAGE_SIZES, PAPERS, PDF_MODES, BLANK_PAGES_MAX, parse_blank_count,
                     PAPER_CHOICES, PAPER_CUSTOM, PAPER_UNITS, paper_thickness_in, TYPOGRAPHY_KEYS, TYPOGRAPHY_MARK,
                     TITLE_ALIGNS, TITLE_LAYOUT_KEYS, PAGE_NUMBER_KEYS, COVER_ALIGNS,
                     APP_NAME, APP_VERSION, APP_AUTHOR, BUILD_DATE,
                     load_book, apply_info, plain, esc, Block, Chapter, page_size_inches, custom_page_inches,
                     not_the_source, swap_in)
import bf_fonts
from bf_fonts import SAME_BODY, SAME_HEAD
from bf_pdf import (HYPH_LANGS, TOC_SPACING, TOC_LEADERS, TOC_NUM_POS, TOC_SAME_ENTRIES, TOC_NUM_SIZE_MAX,
                    TOC_ENTRY_SIZE_RANGE, FN_PLACES, contents_entries,
                    contents_rows, rows_to_edits, empty_pages_note, contents_fit_estimate, contents_fit_note,
                    merged_contents_page, merge_contents_edits, swap_contents_entries, keep_left_out)
from bf_impose import LAYOUT_NAMES, SHEETS, SIG_FORMATS, SOURCE_ROT, SEWING_WHERE, FOLD_SIDES, UNITS, UNIT_CHOICES
from bf_impose import MARK_KEYS
import bf_impose
import bf_ocr
import bf_pdfin
import bf_placement
import bf_build
from bf_build import (run_build, stage_build, commit_build, discard_build, build_conflicts, build_step, default_out_dir, build_preview, book_problem, nothing_to_print, NothingToPrint,
                      check_settings, Cancelled, Progress)
import bf_edit
try:                                    # drag and drop of files (tkinterdnd2 + the tkdnd library); optional:
    from tkinterdnd2 import TkinterDnD as _dnd     # without it, Browse... and the path box work as before
except Exception:
    _dnd = None
import bf_folio
import bf_flow
import bf_matter
import bf_pictures
import bf_update
import bf_theme as th
import bf_colors
import bf_design
import bf_ui_colors
import bf_ui_design
import bf_ui_exp
import bf_ui_exp_check
import bf_ui_exp_looks
import bf_ui_exp_print
import bf_ui_flow
import bf_forge
import bf_ui_forge
import bf_ui_shell as shell
import bf_ui_tokens as tokens
import bf_help
import bf_i18n
from bf_i18n import T, N_
import bf_emoji
from bf_core import CONTENT_LANGUAGES, CHAPTER_WORD_PRESETS, keyword_list

SHEET_CUSTOM_HINT = "Width \u00d7 height of your printer paper, in the display unit above."
PLACEMENT_BOXES = bf_placement.PLACEMENT_KEYS        # margins and offsets, in points
PLACEMENT_HINT = ("Margins keep white space inside each page's space on the sheet; offsets then move every page "
                  "(points, 72 pt = 1 inch).")
TEXT_KEYS = ("paste_text", "dedication", "note_text", "blurb", "hyph_words")
# Fields that belong to one particular book. They are NOT remembered between sessions, so a new
# session never starts with the previous book's file, text, title or author.
BOOK_KEYS = ("source_path", "paste_text", "title", "subtitle", "author", "credit", "dedication",
             "note_title", "note_text", "blurb", "cover_front_image", "cover_back_image", "book_language")
# Settings of this computer, not of a book: a project that doesn't have one leaves it as it is
COMPUTER_KEYS = ("out_dir", "open_when_done", "check_updates", "ocr_path", "fonts_dir", "custom_font_path", "dark_mode")
PARSE_KEYS = ("source_mode", "source_path", "split_mode", "custom_regex", "chapter_words", "part_words",
              "book_language", "lang_words", "strip_gutenberg",
              "skip_contents", "skip_cover", "include_images", "keep_front_text", "drop_empty",
              "line_paragraphs", "preserve_breaks", "pdf_mode", "keep_format", "pdf_ocr", "ocr_lang")

HELP = """HOW TO USE BOOKFORGE

The seven steps are the bar along the top, in order (Ctrl+1 ... Ctrl+7). The
sidebar on the left shows the open step and its sections: click a section to
go straight to it. Back and Continue at the bottom go from one step to the next:

1. IMPORT BOOK: pick an EPUB, PDF, Word (.docx), TXT, Markdown or HTML file, or
   choose "Text I paste or type below" and paste your writing.
   PDF files can be used two ways (choose next to "PDF files"):
   - Keep the pages as they are: the PDF's own pages are printed and arranged
     for binding, exactly as they look. Works for any PDF, scans included.
   - Rebuild as an editable book: the text is read out of the PDF so you can
     edit it and change fonts, sizes and layout like any other book. PDFs
     store lines, not paragraphs, so check the chapters and text afterwards.
     Scanned PDFs have no text to read; run them through an OCR program first.
     A PDF that already has OCR text (a hidden layer over scanned pages) is
     read from that text, without the page pictures (so nothing prints
     twice); a picture cropped in the PDF comes in cropped. Footnotes follow
     the paragraph with their (raised) number; the log names any note whose
     number it couldn't find. Pages without text are named in the log.
   "Keep the source's own fonts, sizes, colours and alignment" carries the
   source's own look over (Word, EPUB/HTML and rebuilt PDFs) where it can,
   speakers' colours from an AO3 work skin included.
   An AO3 work page saved from the browser ("Save Page As") or copied whole
   and pasted is read without the site around the work (menus, kudos,
   comments, the comment box, the footer); untick "Remove Gutenberg /
   Standard Ebooks / AO3 boilerplate" to read such a page whole.
   "Include pictures from the source" prints a web page's pictures where
   they are in the text: the ones saved with the page (its "_files" folder)
   or inside it. Pictures on the internet are never downloaded; the log
   names any picture that couldn't be included. An animated GIF prints one
   still frame (the EPUB and web page keep the animation).

READING SCANNED PDFS (OCR)
BookForge can read the words of scanned pages itself, with Tesseract - a free
OCR program - when it is installed on your computer. Choose "Rebuild as an
editable book" and tick "Recognize text in scanned pages (OCR)" on the Import Book
step (BookForge also offers it when it meets a scanned PDF). Language:
Automatic reads in the book's language (English when it isn't chosen); choose
another if the scan is in another language. The PDF itself is never changed,
nothing is downloaded, and OCR can misread letters, so check the text.
To install Tesseract: Windows - the installer from
github.com/UB-Mannheim/tesseract/wiki (tick your languages under "Additional
language data"); Mac - in Terminal, brew install tesseract tesseract-lang;
Linux - the tesseract-ocr package and the data for your languages.

2. BOOK DETAILS: title, subtitle and author for the title page (left blank, the
   source's own details are used), dedication and an extra front page.
3. BOOK STRUCTURE: title page, bookplate, the contents page ("Edit contents..."
   lets you rename, reorder, hide or add entries and fix page numbers), "THE
   END", lined notes pages, and blank pages at the beginning and end of the
   book (they are part of the printed book, have no page number and are
   folded into the signatures like any other page; the EPUB, Word, web page
   and text files leave them out).
   "Fit contents on one page" (Contents page box, off as standard) puts a
   long contents list on one page: first less space between the entries,
   then tighter lines, then slightly smaller contents type (never below
   8 pt or 70 % of the body text size), then less space under the heading.
   Every entry stays, long titles wrap, and the page numbers stay on the
   right. If the list still doesn't fit, nothing is left out or cut: the
   contents take the pages they need, as without the option, and BookForge
   says so (the line under the option tells you before you make the book).
   It changes the contents page of the print PDF, the preview and the
   printing sheets only; the chapters and their text are not touched (they
   just start earlier if the contents take fewer pages).
4. CHAPTERS & CONTENTS: check that the chapters were found correctly. You can rename,
   skip, reorder or merge chapters in the list. Merging keeps a page number
   you typed for the merged chapter's contents entry (it goes to the chapter
   it joins); if both chapters have a different typed number, BookForge asks
   which one to keep, or you can cancel the merge.
   Books in other languages: "Book language" (Auto-detect, or one of English,
   Chinese, Spanish, Hindi, Portuguese, Bengali, Russian, Japanese, Western
   Punjabi (Shahmukhi), Turkish, Vietnamese) adds that language's chapter
   and part words (Глава / Часть, Capítulo / Parte, 第#章, अध्याय, অধ্যায়,
   Bölüm / Kısım, Chương / Phần, باب / حصہ ...). "My chapter words" and "My
   part words" take your own, in any language, separated by commas; # stands
   for the number (第#章, #. Kapitel) and * for a word in front (* Bölüm =
   Birinci Bölüm). Only a line of its own that starts with one of the words
   and then has a number, a word or a title is a chapter - a sentence that
   just starts with the word is not, and "Chapter Notes" never is. Native
   digits (१, ১, ۱), full-width digits (１２) and Chinese numerals (十二)
   count as numbers. English books are read as before. A chosen (not Auto)
   language also names the chapter number lines ("Глава 1", "第一章"); old
   projects and Auto keep the English ones. Click "Find chapters again"
   after changing the words.
5. PAGE DESIGN: book page size (the size of each finished page of the book),
   fonts, margins, chapter style, page numbers and so on.
   "Title alignment & position" sets where the title page, chapter and part titles
   (and the headings BookForge adds, such as Contents) sit. The PDFs and
   the Word document put them in the same places on the page; the EPUB and
   web page use the same alignment and sizes, with the positions turned
   into space above the title (a screen has no fixed page). The front
   cover has its own title alignment and position (Print & Export → Book cover;
   standard: the title page's alignment, 32 % down the front).
   Page numbers: "Position" (bottom or top: left, centre, right or the
   outside edge; the middle of the outside edge - on the left of left-hand
   pages, on the right of right-hand pages; or none). "Numerals": Arabic
   1, 2, 3 (standard), lowercase or uppercase Roman numerals (up to 3999;
   a bigger number prints as 1, 2, 3), or pictures: "Custom digit images"
   takes a folder with a picture for each digit (0.png ... 9.png) and puts
   them side by side (128 = 1, 2, 8); "Custom whole-number images" takes a
   folder with one picture per page number, e.g. Cistercian numerals, named
   by a pattern such as {number}.png or {number:4}.png (0001.png), numbers
   1 to 9999. BookForge checks a folder when you choose it and shows a
   sample; only the pictures of the pages being printed are read. A page
   whose picture is missing or damaged gets its number as 1, 2, 3 and the
   preview, the log and the printing notes say which. "Picture height" (0 =
   automatic) and "Space between digits" set their size; they always stay
   inside the margin. With "Roman front matter" the pages before chapter 1
   keep i, ii, iii. The contents page shows the same numerals (numbers you
   typed in Edit contents print as typed). The ten digit pictures are kept
   in a saved project; a whole-number folder is not, so keep it (or move it
   together with the project). Word uses Roman numerals and left / centre /
   right too, but not pictures or the middle of the edge (the printing
   notes say so); the EPUB, web page and text file have no page numbers.
6. BOOK EDITOR: change the text, styles and fonts of any chapter.
   "Insert picture..." adds a picture where the cursor is; double-click a
   picture to set its size, alignment and whether it sits in the text, on a
   page of its own or fills the whole page.
   The list also has the FRONT PAGES (title page, bookplate, dedication,
   extra front page, work info, summary, author's notes, contents, text
   before chapter 1) and BACK PAGES ("THE END", end pages such as an
   afterword, the Notes pages and the back-cover text). Edit them like a
   chapter: words, fonts, sizes, bold, italics, underline, colours,
   alignment, indents and space above (pictures too on the extra front
   page, the text before chapter 1 and the end pages). A page
   you haven't changed is made from the settings as before; "Back to
   automatic" undoes your changes to a page. The title page's words are the
   Book Details fields (change them in either place). The contents show one
   line per entry: rename or format a line, add a line for a new entry,
   remove a line to hide an entry, and click a page number to type your own
   (the chapter itself never moves). Pages read from the source (work info,
   summary, notes, contents) go back to the source's version when the source
   is read again; your own pages (title page, dedication, end pages...) stay.
   Edited pages go into the preview, the print PDF, the printing sheets and
   every other file you make. What a file can't hold is said in the printing
   notes: the bookplate is a print page (print PDF and Word), the Notes pages
   are lined pages for printing only, the EPUB, web page and text file have
   no page numbers (typed contents numbers: print PDF and Word) and the text
   file has no pictures.
7. PRINT & EXPORT: tick the formats you want, choose the layout in
   Binding & imposition and the printer paper size (the sheets of paper that
   go through your printer, shown in the unit you choose; tick
   "Use a custom printer paper size" to type your own), and click
   GENERATE PRINTING FILES.
   Everything is saved in one folder, together with a "READ ME - printing
   notes.txt" file. Book cover takes front and back cover pictures and
   your measured spine width. BookForge never writes over the book's source
   file: a file that would get the source's name is saved with
   " (BookForge)" added. If files of the same names are already in the
   folder, BookForge lists them and asks first (Replace existing files,
   Choose another folder or Cancel). The book's signature files from an
   earlier build that this build doesn't make are listed too and removed;
   nothing else in the folder is changed, and a build that fails or is
   cancelled leaves the earlier files as they were.

COVER PAPER (Print & Export → Book cover): the spine width is worked out from the paper
weight in the list, or - with "Custom thickness" - from the thickness of one
sheet that you type (in inches or mm: measure ten sheets together and divide
by ten). gsm is a weight, not a thickness, so only the thickness is asked for.
When the pages are imposed, the blank pages the imposition binds in (padding
and flyleafs) count too. A spine width you measured always wins.

PRESETS (File menu): "Save settings as preset" keeps every setting to use
again for another book - never the book's text, title, author, pictures or
language - and "Load preset" puts them back. "Save typography preset" keeps
only how the text looks (fonts, sizes, line spacing, alignment, indents, drop
caps, chapter and title styles, hyphenation, scene breaks and verse), and
"Apply typography preset" changes only those, nothing else.

AUTHOR'S NOTES (Book Structure → Special source options): "Collect at the end of the
book" prints every chapter's notes together after the story, under "Author's
Notes", each chapter's under its own name and in book order (in the contents
too); the chapters then print without them. The other choices are as before.

GUIDED OR ADVANCED (on the left): Guided shows the main settings of each step,
with the rest behind Configure; Advanced shows every setting. Both change the
same settings, so switching never changes your book. The page shown beside the
settings is a Sample drawn from your settings; Update preview shows the Exact
page, as it will print.

PREVIEW BOOK shows the book exactly as it will print (and, with imposition on,
the printing sheets, and with a cover, the cover). Nothing is saved. Change
settings and click Update preview as often as you like.

WHILE A PREVIEW OR THE PRINTING FILES ARE BEING MADE, the line at the bottom
of the window says what BookForge is doing, the page it has reached and the time so
far. CANCEL stops it at the next page: a cancelled preview saves nothing, and
a cancelled build leaves the output folder as it was. Once the pages are
finished and the files are being saved, the build can't be cancelled any more
(so Cancel never leaves the folder with some new files and some older ones).

TEXT IS KEPT WORD FOR WORD. Only spacing used for line-wrapping in the source
file is tidied; italics, bold and line breaks in poems are carried over.

PRINTING THE "IMPOSED FOR BINDING" PDF
- The Print & Export step has every binding option: folio, quarto, octavo or
  sextodecimo layouts, small "wacky" layouts and a one-sheet zine, booklet /
  perfect bound / standard / custom signatures, flyleafs, page range, page
  rotation, scaling, margins, fold/cut/spine/signature/sewing marks, and
  duplex or single-sided printing.
- CUSTOM SIGNATURE SIZES (e.g. 4, 4, 6, 6) are sheets per signature, used in
  that order and only as many as the book needs; when the list runs out, the
  last size is used again. Type whole numbers (1 to 200) separated by commas;
  anything else is pointed out before a preview or build, never guessed.
  Each signature keeps its size, so only the last one is completed with
  blank pages. The printing notes say how many blank pages complete the last
  sheet or signature, and list apart the flyleafs, the blank pages you added
  and the pages the layout leaves blank on purpose (the left-hand page before
  a right-hand chapter start, the back of the cover picture).
- BookForge checks every book it makes: if a page ends up with nothing on it
  that you didn't ask for (blank pages at the beginning/end, the left-hand
  page before a right-hand start), the preview, the log and the printing
  notes name the page so you can check it before printing.
- PAGE PLACEMENT (Print & Export step): how each page sits in its space on the sheet.
  Page scaling: "Keep proportional" makes the page as large as fits inside
  the margins without changing its shape; "Stretch to fit" fills the space
  inside the margins (width and height scaled separately, so the shape can
  change); "Original size" never scales (a page bigger than its space is cut
  off at the edge of its space, and the printing notes say so).
  Page position: "Centered", or "Snug against binding edge" (against the
  binding margin, at the spine). Margins (fore-edge, binding, top, bottom)
  keep white space inside each page's space; the offsets then move every
  page: positive toward the fore-edge / toward the top, negative toward the
  spine / toward the bottom. All in points: 72 pt = 1 inch.
  "Adjust page placement..." opens a live view of a sheet drawn to scale,
  with the real pages, the margins, the spine and the measurements of the
  page you click. It changes as you change any setting, and you can drag a
  page (or use the arrow keys) to set the offsets. The printing files use
  exactly the same placement.
- Print at Actual size / 100% (never "Fit"). The printing notes file says
  which edge to flip on for your layout. If your printer can only flip on the
  other edge, tick "Rotate back sides 180" and rebuild.
- Print ONE test sheet first and fold it: page numbers should run in order.
- The notes file also has the folding steps for your layout. Each
  signature's innermost sheet prints first. For folio:
  fold every sheet in half, then nest sheet 1 inside sheet 2, those inside
  sheet 3, and so on. "Perfect bound" signatures are single sheets: just
  fold and stack them in order.
- Stack the signatures in order. The small black marks on the folds make a
  staircase when they're in the right order.

PERFECT BINDING
- Clamp each signature and shave/cut off the folded edge so every page is a
  loose leaf (skip this if you plan to sew the signatures instead).
- Jog the whole stack square, clamp it with the spine edge sticking out 1/8".
- Rough up the spine lightly, brush on flexible PVA glue in two thin coats.
  A strip of mull/cloth pressed into the glue makes it much stronger.
- Wrap the cover (Cover PDF, printed on cardstock, folded on the dashed lines)
  around the glued spine, clamp, and leave overnight.
- Trim the three open edges with a guillotine or a sharp blade + straightedge.

PICTURES
- Right-click a picture in Book Editor, or double-click it, for its settings:
  how it sits on the page, its size, words on it, and its edges and looks
  (fades, soft, rounded or oval edges, a line, paler, black and white, white
  becomes paper). The window shows your own page with it as you change it.
- A picture can be in the text, with the text beside it or following its own
  shape, half a page, a page of its own, to the edges, across two pages, at
  the top of a chapter, facing it or at its end, a small decoration, a frame
  round every page, behind the text or in front of it. Word, e-books and web
  pages get the nearest they can do.

THE EXPERIMENTAL LAYOUT
- Settings & storage > Layout changes between the Experimental layout and
  Legacy, the layout of 2.5, whenever you like. Your books, settings and
  projects are the same in both. Please report anything broken or confusing
  on BookForge's GitHub Issues page.
- Page Design shows your real pages: click the title, the words, the page
  number or a margin to get its settings, or pick a style from the pictures.
  In Book Editor click a paragraph and type on the page itself; drag a
  picture to move it, or drag one from the tray beside the page. The page
  shows the chapter you are in; its numbers come from the last preview.
- Type what you want to change in the box at the top (Ctrl+K) to go straight
  to it. The button beside it counts what Forgemaster finds; click it to see
  each fix before you keep it. Print & Export starts with three questions, can
  check your printer with one test sheet, and can add a printed folding and
  binding guide to the book's folder.

PAGE DESIGNS, SINGLE PAGES AND BOOK FLOW
- Page designs (Page Design → Page designs): choose Designed for "Odd and
  even pages" or "Chapter title pages" and open the page designer. Its tabs
  show a real page of your book: Odd pages (right-hand), Even pages
  (left-hand) and Chapter title page. Every page of that kind prints with
  its design, so you make it once. "Start from my current settings" gives
  exactly what the automatic page prints now, to change from there.
- The page number is an item ("Add page number"): drag it anywhere, choose
  its font, size, words before and after it (such as "Page ") and a line
  above it. The numerals and numbering still come from Page numbers &
  headers. Inside the text area, choose whether the text flows around it or
  goes through it (the number on top or behind the text). Text boxes can
  print {chapter} (as the running header does), {part} and {page}; on the
  chapter tab also {chapter_label}, {chapter_title}, {chapter_subtitle} and
  {chapter_number}. Each item has a Layer (in front of the text or behind
  it) and "Shows on" ticks: the title page, the pages before the first
  chapter, blank pages, pages with a placed picture and chapter openings.
- The dashed box is the text area: the book's margins, mirrored on even
  pages so the inside margin is always at the spine. Drag its edges or type
  them. On the chapter tab, "Text starts here" sets where the chapter's text
  begins under its heading boxes; the page is mirrored on even pages unless
  you untick it. The Even pages tab can start as a copy of the odd page,
  mirrored or as it is.
- Single pages (the fourth tab, "Go through the pages..." in Page designs,
  or "Edit this page..." in the Preview window) shows the book's real pages
  from the last preview. Click something to change it on that page only, or
  choose what the change applies to: this page, every page of its kind (the
  design itself) or this chapter's pages on this side. "Hide the number on
  this page", "Nothing on this page", "Reset this page" and "Copy this
  page's changes" (to the facing page, mirrored, or to any page) are one
  click. A changed page is remembered by its words, never by its number, so
  when the book reflows the change follows its words. When its words now
  start a page on the other side, or no page, the change isn't used (it is
  never printed on the wrong page): the list of changed pages says so, with
  Apply mirrored, Apply as it is, Attach to page or Remove, and so do the
  printing notes. "Two facing pages" shows the page beside its facing page;
  "Show only" steps through the pages with their own changes, those that
  need checking, the pages with a flow check and more.
- Flow fixes (Single pages): make a page, or a spread (both pages, so they
  stay level), one or two lines long or short - the typesetter's way to take
  a short last page away or to level two facing pages - or start a new page
  before a paragraph (also the Book Editor's "New page before" button; the
  Word file and e-books break the page there too).
- Book flow (Page designs, and Home's "Your book"): the book in numbers from
  the last preview (pages, sheets of paper, signatures, the blank pages that
  finish the last sheet, the spine) and the flow checks: short last pages,
  uneven spreads, nearly empty or empty pages, blank pages from chapter
  starts, a number on a picture or table, a design item on the text, a
  number left out, titles made smaller, headers cut, empty fields and hyphen
  ladders. "Book flow..." shows every page in spreads with the signatures,
  and each check with Go to page (and Fix it in Single pages...). "Checks and
  their numbers..." turns checks on or off and sets their limits (kept for
  this computer, not in the book). Nothing in Book flow changes the book.
- Page designs, single-page changes and flow fixes are for the print PDF,
  its preview and the printing sheets. The Word file gets the odd and even
  designs as its headers and footers (it lays out its own pages); the
  e-book, web page and text file have no fixed pages.

FORGEMASTER
- Forgemaster (Home, File menu, Page Design → Page designs, and "Check this
  book..." in the Preview window) checks the whole book with BookForge's own
  rules, without AI and the same way every time: the source, the book's
  details and structure, the chapters, the page design, the pictures, and the
  printing and binding setup. Each thing it finds says why it matters and
  where it is: Must fix (it would print wrong), Should fix (it looks wrong in
  print), Could improve (polish) and Note (just so you know).
- Each one has Fix (the setting it changes is listed), Go there (the step
  and its box, outlined) and Leave as it is. Run Forgemaster fixes
  everything it can (not the notes), makes the preview and checks again, up
  to three times, then shows a report: what it changed and what it left, and
  why. Undo the last run puts the settings back. The page checks (short last
  pages, uneven spreads, blank pages...) use the last preview. A short last
  page is fixed by running the page before it a line or two long (a flow fix,
  with or without page designs; with them, Single pages lists it).
- A fix sets what it needs with it, so it doesn't cause another problem
  (a bigger type size and more line spacing, say), but never a setting you
  set yourself; when nothing can prevent it, the fix says what may need a
  look. After a change, the page checks of the last preview stay listed,
  greyed, until the preview is made again (Update preview); a Fix made with
  an up-to-date preview makes it again. Flow fixes Forgemaster made on pages
  that moved can be removed by its Fix, and the next preview suggests new
  ones.
- Forgemaster changes settings only. It never changes the words of the book
  or anything you made: page designs, single-page changes, Edit contents and
  the Book Editor's changes. A setting you change yourself is locked: it is
  left as you set it, and its item says so (Unlock and fix, or Your
  settings..., to let Forgemaster change it). Projects keep the locks.
- Finish my book asks what kind of book it is, how you will bind it, print
  it and on what paper, sets the recommended settings for those answers (not
  the locked ones) and runs. Make it fit finds the smallest change for a goal
  (a page count, no blank pages on the last sheet, a number of signatures, a
  spine width) by making up to eight previews of a copy of the book; nothing
  changes until you click Use these settings. Print checklist says how to
  print, fold and sew this book.
- Spelling... (English books) lists the words in small letters that aren't
  in BookForge's word list, with where each is: Go there opens it in the
  Book Editor. Some are typos, others rare, old or made-up words: mark those
  Right in this book or Right in all my books. Nothing is ever changed.
- Its fixes follow general rules, so try it on a new book or a copy first
  (the first window offers to save a copy), and look at the preview before
  printing. What the last run did is in the printing notes too.

TIPS
- A Half Letter (5.5 x 8.5) book page size fits two pages to a side of
  Letter printer paper exactly. Letter-size book pages are shrunk to fit,
  so pick a bigger font size if you use them.
- Characters your chosen font doesn't have (Greek with accents, Hebrew,
  symbols, Chinese...) are drawn automatically with another installed font
  that has them. The status log says which font was borrowed, and warns if
  something isn't in any font on your PC. "Fonts for missing characters"
  (Page Design, Text) lists fonts to try first, in your order, e.g. "Noto Serif
  CJK SC, Segoe UI Symbol"; your chosen fonts still draw everything they
  have, and a font's real bold / italic is used when it has one (nothing is
  faked). Big OpenType fonts (Chinese, Japanese, Korean) are converted for
  PDFs once, which can take a minute or two the first time.
- Emoji: in the print PDF an emoji can be a one-colour shape from a font or
  a small colour picture made from your computer's colour emoji font (Segoe
  UI Emoji, Apple Color Emoji, Noto Color Emoji). "Emoji in the PDF":
  Automatic keeps the one-colour shapes unless some emoji need pictures -
  joined emoji (families, skin tones, flags, keycaps) or emoji no font has
  - then all of the book's emoji are pictures, so they look alike. "Colour
  pictures" always uses pictures; "One colour (from a font)" never does
  (joined emoji then print as their parts). The e-book, Word file, web page
  and text file keep the emoji as text. Running heads and the cover show
  emoji only as plain characters.
- Scripts that need shaping (Hindi, Bengali, Arabic-script Punjabi or Urdu)
  have their letters joined in the print PDF, and Arabic, Urdu and Hebrew
  lines run from right to left. Such books are bound on the left like other
  books: the printing sheets can't be made for binding on the right yet.
  See docs/LANGUAGE_SUPPORT.md.
- Page numbers anywhere: Page Design → Page numbers & headers → Position →
  "Custom position" puts the
  middle of the number at a point you give in percent of the whole finished
  page - across from the spine (fold) edge, down from the top (50 across, 96
  down = centred near the bottom). "Mirror on facing pages" measures from the
  spine on every page, so left and right pages mirror each other; without it
  the point is measured from the left edge of every page. For a point inside
  the text area, choose under "When the number is inside the text area":
  "The text goes through it" prints the number over the text; "The text
  flows around it" moves the text out of its way (below). Left / right is the
  page's place in the book, also on the printing sheets. The Word file keeps
  its numbers in the header or footer.
- Text around the page number: with a custom position inside the text area,
  choose "The text flows around it" and the text runs beside the number
  (on the wider side) and at full width above and below it, kept the
  clearance you set away from it - like a picture in a magazine. Where less
  than "Narrowest text beside it" is left, the text goes below the number.
  Pictures, tables and drop capitals never go beside a number (they keep
  their size and go below it). A picture on a page of its own, or anything
  that can't be split and is taller than the room above and below the
  number, keeps the whole text area: that page has no number (the printing
  notes name it). Only the print PDF and the printing sheets have it.
- Guillotine marks (Print & Export → Advanced output settings →
  Folding and cutting marks): BookForge measures the ink of every
  page (text, page numbers, pictures, colour) and marks the furthest you can
  cut the sewn book at the fore-edge, head and tail while staying the
  clearance you set away from the ink of every page (one cut for the whole
  book; the spine is never cut). The marks are small ticks in the strip the
  cut removes, on the outside of each signature's outer sheet. Cut on or
  outside the marks. An edge where some page's ink is closer to the paper
  edge than the clearance gets no mark, and the printing notes name the
  pages. "Page edge marks at the fore-edge" and "Head and tail cut lines
  across the sheet" mark the page's own head and tail edges.
- Designed pages (Book Structure → Title page or Contents page →
  Designed): the page designer opens ("Design the title page..." or "Design
  the contents page..." opens it again). It shows the page at its trim size
  with its margins. Add text ({title}, {subtitle}, {author} and
  {credit} are filled in from Book Details), pictures (one can fill the
  whole page edge to edge), lines and boxes; drag them, pull the handles,
  nudge with the arrow keys (Shift: 10 pt) or type exact sizes. A designed
  contents page has a contents list whose page numbers BookForge fills in,
  and you choose its fonts, sizes, spacing, indent, numbers and leader; one
  entry can have a look of its own. What the designer shows is what prints.
  A designed page replaces that page's settings; Automatic puts them back
  (the design is kept). The e-book, Word document and web page get a
  designed title page as a picture.
- The contents page's own look (Book Structure → Contents page → Your own
  look): the entries' and page numbers' fonts, the space between entries,
  the indent under a part, the heading's font, size and space under it, a
  line or a character of your own instead of the dots, and the number at
  the right edge or just after the title. 0 and "Same as..." keep the
  automatic look. The print PDF and its preview only.
- Interface language: Settings & storage > Interface language (also File >
  Interface language...). The translations are machine-drafted and need
  checking by native speakers; texts not translated yet stay in English.
- Colours: Settings & storage > Appearance has Dark mode and Light mode
  (BookForge's own colours) and Custom colours. "Customize colours..." changes
  the ten colours of the window, each from 15 swatches or your own HEX value,
  shows every change at once and has a picture of what each colour changes.
  Custom colours keeps one set built on dark and one on light; "Reset to
  Default Colors" puts a set back. Your colours are kept for next time and
  never change your book.
- Invisible typesetting characters (word joiners, hair spaces) and the little
  return-arrows after e-book footnotes are left out; note numbers are printed
  as superscripts. The words themselves are never changed.
"""


def tk_photo(im):
    """A PIL image -> Tk image (keeps Pillow's Tk link working in the packaged app on macOS and Linux)."""
    from PIL import ImageTk
    try:
        from PIL import _tkinter_finder  # noqa: F401
    except ImportError:
        pass
    return ImageTk.PhotoImage(im)


class BookEditor:
    """The Specific Text Edit step: the book's pages and chapters on the left, a Word-style editor on the right.

    The text box holds one chapter, or one of the front & back pages (title page, dedication, contents,
    THE END...: see bf_matter). The list shows "Front pages", the chapters, then "Back pages". Paragraph styles, alignment etc. are tags on whole lines; bold, italic,
    fonts, sizes and colours are tags on characters. bf_edit converts to and from the book model, which the
    preview and every output are made from, so edits always appear exactly as they will print."""

    SIZES = [N_("(default)")] + [str(n) for n in (8, 9, 10, 11, 12, 13, 14, 16, 18, 20, 24, 28, 32, 36, 48, 60)]
    SPACES = ["0", "6", "12", "18", "24", "36"]
    PAPER_W = 700             # the page's widest (at 100 %): the text keeps a comfortable reading width
    STYLE_SIZE = {"head": 16, "subtitle": 13, "anote": 10, "image": 11, "btitle": 24, "bsub": 15, "bauth": 13,
                  "bcred": 11, "plate": 13, "meta": 11}
    CENTRED = ("btitle", "bsub", "bauth", "bcred", "plate", "ded", "endline")     # front/back page styles

    def __init__(self, app, parent, head=None):
        self.app, self.cur, self.cur_obj = app, None, None
        self.sec = None           # the front/back page shown instead of a chapter (a bf_matter key)
        self.loaded = None        # what the text box holds: a Chapter, ("sec", key) or None
        self.rows = []            # what each line of the list is (see items)
        self.marks = {}           # contents: page-number marks in the text -> the entry they belong to
        self.toc_rows, self.toc_auto = [], []
        self.loading, self.dirty, self.title_dirty = False, False, False
        self.images, self.fontcache, self.undo_stack, self.redo_stack = {}, {}, [], []
        self.live_k = None                 # (3.0) (pixels a point, the body size) while typing on the live page
        self.kept_undo = None              # (3.0) from the window this one takes the place of (undo_kept)
        self.thumbs = {}          # small pictures shown in the text (kept so Tk doesn't drop them)
        self.last_snap = 0.0
        S = app.S
        C = th.C
        sc = self.sc = shell.scaling(parent)
        self._empty_kind_shown, self._empty_dismissed, self._pics_n, self._size_text = None, None, None, ""
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(0, weight=1)
        # the step's heading: Preview this chapter (Preview the book on a front or back page), on the right
        self.prev_btn = ttk.Button(head or parent, text="Preview this chapter", command=self.preview_here,
                                   style=shell.button_style(head or parent, "secondary", C["bg.app"]),
                                   image=shell.icon("eye", int(16 * sc), C["text.primary"]), compound="left")
        if head is not None:
            self.prev_btn.pack(side="right", padx=(int(10 * sc), 0))
        # two panes: the book's pages & chapters, and the editor; the line between them can be dragged
        self.pane = pw = tk.PanedWindow(parent, orient="horizontal", sashwidth=int(14 * sc), sashpad=0, bd=0,
                                        background=C["bg.app"], opaqueresize=True, sashrelief="flat",
                                        sashcursor="sb_h_double_arrow")
        pw.grid(row=0, column=0, sticky="nsew")
        nav = self.nav = shell.Panel(pw, S("Card.TFrame"), radius=12, pad=(10, 12), stretch=True, outer=C["bg.app"])
        nb = nav.body
        nb.columnconfigure(0, weight=1)
        nb.rowconfigure(2, weight=1)
        hd = ttk.Frame(nb, style=S("Card.TFrame"))
        hd.grid(row=0, column=0, sticky="we", padx=(6, 0), pady=(0, 6))
        hd.columnconfigure(0, weight=1)
        ttk.Label(hd, text="Pages & chapters", style=S("CardTitle.TLabel")).grid(row=0, column=0, sticky="w")
        self.search_btn = ttk.Button(hd, text="Find a page or chapter", style="Tool.TButton", compound="image",
                                     image=shell.icon("search", int(15 * sc), C["text.primary"]),
                                     command=self._toggle_search)
        self.search_btn.grid(row=0, column=1, sticky="e")
        shell.Tip(self.search_btn, lambda: T("Find a page or chapter"))
        self.find_var = tk.StringVar()
        fe = self.find_entry = ttk.Entry(nb, textvariable=self.find_var, style=S("TEntry"), width=10)
        fe.grid(row=1, column=0, sticky="we", pady=(0, 8))
        fe.grid_remove()                  # (shown by the search button, or while it holds words)
        self.find_var.trace_add("write", lambda *a: self._jump_to_match())
        fe.bind("<Return>", lambda e: self._jump_to_match(nxt=True))
        fe.bind("<Escape>", lambda e: self._toggle_search(False))
        lf = ttk.Frame(nb, style=S("Card.TFrame"))
        lf.grid(row=2, column=0, sticky="nsew")
        lf.rowconfigure(0, weight=1)
        lf.columnconfigure(0, weight=1)
        lvs = ttk.Scrollbar(lf, orient="vertical", style="Bf.Vertical.TScrollbar")
        self.lst = shell.PageList(lf, C["bg.surface"], vsb=lvs,
                                  empty=T("The book's pages and chapters are listed here once a book is imported."))
        lvs.configure(command=self.lst.yview)
        self.lst.grid(row=0, column=0, sticky="nsew")
        lvs.grid(row=0, column=1, sticky="ns", padx=(3, 0))
        self.lst.bind("<<ListboxSelect>>", lambda e: self._picked())
        tk.Frame(nb, background=C["border.subtle"], height=1).grid(row=3, column=0, sticky="we", pady=(8, 10))
        bf_ = ttk.Frame(nb, style=S("Card.TFrame"))
        bf_.grid(row=4, column=0, sticky="we")
        self.ch_buttons = []              # (2.0.0's order: Add chapter, Delete chapter, Move up, Move down)
        for txt, fn, ic, shown in (("Add chapter", self.add_chapter, "plus", True),
                                   ("Delete chapter", self.delete_chapter, "trash", False),
                                   ("Move up", lambda: self.move_chapter(-1), "up", False),
                                   ("Move down", lambda: self.move_chapter(1), "down", False)):
            b = ttk.Button(bf_, text=txt, style="Tool.TButton", command=fn, compound="left" if shown else "image",
                           image=shell.icon(ic, int(15 * sc), C["text.primary"]))
            if not shown:
                shell.Tip(b, (lambda t=txt: T(t)))
            self.ch_buttons.append(b)
        add, delete, up, down = self.ch_buttons

        def lay(_e=None):
            """Add chapter, Move up, Move down on the left and Delete chapter on the right; (2.3.1) when they
            don't fit beside each other (a longer "Add chapter" in some languages squeezed Delete to a sliver),
            Add chapter on a row of its own and the three icons under it."""
            try:
                W = bf_.winfo_width()
                if W <= 1:
                    W = 10 ** 6
                aw, uw, dw, xw = (b.winfo_reqwidth() for b in (add, up, down, delete))
                h = max(b.winfo_reqheight() for b in self.ch_buttons)
                if aw + 6 + uw + 3 + dw + 2 + xw <= W:
                    x, y, total = aw + 6, 0, h
                    add.place(x=0, y=0)
                else:
                    x, y, total = 0, h + 4, 2 * h + 4
                    add.place(x=0, y=0)
                up.place(x=x, y=y)
                down.place(x=x + uw + 3, y=y)
                delete.place(x=max(x + uw + 3 + dw + 6, W - xw), y=y)
                if int(float(str(bf_.cget("height")) or 0)) != total:
                    bf_.configure(height=total)
            except tk.TclError:
                pass
        bf_.bind("<Configure>", lay, add="+")
        lay()
        pw.add(nav, minsize=int(190 * sc), width=app.__dict__.get("_ed_nav_w") or int(252 * sc), stretch="never")
        pw.bind("<ButtonRelease-1>", lambda e: self._remember_width(), add="+")

        # the editor: the toolbar, the chapter title, the page, the status line
        card = self.card = shell.Panel(pw, S("Card.TFrame"), radius=12, pad=(12, 10), stretch=True, outer=C["bg.app"])
        pw.add(card, minsize=int(400 * sc), stretch="always")
        cb = card.body
        cb.columnconfigure(0, weight=1)
        cb.rowconfigure(4, weight=1)
        self.style_var, self.font_var, self.size_var, self.space_var = (tk.StringVar() for _ in range(4))
        ink = C["text.primary"]

        ttk.Style(parent).configure("Icon.Tool.TButton", padding=(int(5 * sc), int(3 * sc)))   # (an icon only)

        self._worded = []                  # buttons showing their words, which show just the icon in a narrow editor

        def tool(bar, label, fn, ic, text=False, tip=None, side="left", padl=0):
            b = ttk.Button(bar, text=label, style="Tool.TButton" if text else "Icon.Tool.TButton", command=fn,
                           compound="left" if text else "image",
                           image=shell.icon(ic, int(15 * sc), ink))
            b.pack(side=side, padx=(padl, 3))
            shell.Tip(b, (lambda t=tip or label: T(t)))
            if text:
                self._worded.append(b)
            return b

        def sep(bar):
            tk.Frame(bar, background=C["border.subtle"], width=1, height=int(22 * sc)).pack(side="left", padx=(5, 8))

        def group(bar, text):
            ttk.Label(bar, text=text, style=S("CardHint.TLabel")).pack(side="left", padx=(0, 6))

        tcb, tfont = S("TCombobox"), shell.ui(11.5)     # (the toolbar's lists: a smaller size of the step's own)
        bar1 = ttk.Frame(cb, style=S("Card.TFrame"))
        bar1.grid(row=0, column=0, sticky="we", padx=2)
        names = [lab for _k, lab in bf_edit.STYLES]
        cbx = self.style_cb = ttk.Combobox(bar1, state="readonly", width=12, style=tcb, font=tfont)
        self.style_choices = bf_i18n.Choices(cbx, self.style_var, names)
        cbx.pack(side="left")
        cbx.bind("<<ComboboxSelected>>", lambda e: self.set_style(
            {v: k for k, v in bf_edit.STYLE_NAMES.items()}.get(self.style_var.get(), "para")))
        shell.Tip(cbx, lambda: T("Paragraph style"))
        self.font_cb = ttk.Combobox(bar1, state="readonly", width=13, style=tcb, font=tfont)
        self.font_choices = bf_i18n.Choices(self.font_cb, self.font_var, ["(default font)"])
        self.font_cb.pack(side="left", padx=(6, 0))
        self.font_cb.bind("<<ComboboxSelected>>", lambda e: self.set_value("ff|", "" if self.font_var.get().startswith("(") else self.font_var.get()))
        shell.Tip(self.font_cb, lambda: T("Font"))
        # (2.3.1: "(default)" in the interface language - it was left in English - and the box wide enough for it)
        sz = self.size_cb = ttk.Combobox(bar1, state="readonly", width=max(8, len(T(self.SIZES[0])) - 1),
                                         style=tcb, font=tfont)
        self.size_choices = bf_i18n.Choices(sz, self.size_var, self.SIZES)
        sz.pack(side="left", padx=(6, 0))
        sz.bind("<<ComboboxSelected>>", lambda e: self.set_value("fs|", "" if self.size_var.get().startswith("(") else self.size_var.get()))
        shell.Tip(sz, lambda: T("Size (points)"))
        sep(bar1)
        for txt, flag, ic, tip in (("B", "b", "bold", "Bold (Ctrl+B)"), ("I", "i", "italic", "Italic (Ctrl+I)"),
                                   ("U", "u", "underline", "Underline (Ctrl+U)"), ("S", "s", "strike", "Strikethrough"),
                                   ("x²", "sup", "sup", "Superscript"), ("x₂", "sub", "sub", "Subscript")):
            tool(bar1, txt, lambda f=flag: self.toggle(f), ic, tip=tip)       # (2.0.0's words: B, I, U, S, x², x₂)
        tool(bar1, "Colour", self.pick_color, "colour", tip="Text colour")
        tool(bar1, "Clear", self.clear_format, "clear", tip="Clear character formatting")
        sep(bar1)
        tool(bar1, "Undo", self.undo, "undo", tip="Undo (Ctrl+Z)")
        tool(bar1, "Redo", self.redo, "redo", tip="Redo (Ctrl+Y)")
        sep(bar1)
        self.pic_btn = tool(bar1, "Insert picture...", self.insert_picture, "image", text=True)
        tool(bar1, "Find & replace", self.find_window, "search", text=True, tip="Find & replace (Ctrl+F)")

        bar2 = ttk.Frame(cb, style=S("Card.TFrame"))
        bar2.grid(row=1, column=0, sticky="we", padx=2, pady=(8, 0))
        group(bar2, "Paragraph")
        for txt, al, ic, tip in (("Left", "left", "al_left", "Align left"), ("Centre", "center", "al_center", "Centre"),
                                 ("Right", "right", "al_right", "Align right"), ("Justify", "justify", "al_justify", "Justify")):
            tool(bar2, txt, lambda a=al: self.set_line("al|", a), ic, tip=tip)
        b = ttk.Button(bar2, text="Auto", style="Tool.TButton", command=lambda: self.set_line("al|", ""))
        b.pack(side="left", padx=(0, 3))
        shell.Tip(b, lambda: T("Alignment of the paragraph style"))
        tool(bar2, "Indent −", lambda: self.indent(-1), "outdent", padl=6)
        tool(bar2, "Indent +", lambda: self.indent(1), "indent")
        ttk.Label(bar2, text="Space above", style=S("CardHint.TLabel")).pack(side="left", padx=(8, 4))
        sp = self.space_cb = ttk.Combobox(bar2, textvariable=self.space_var, values=self.SPACES, state="readonly",
                                          width=4, style=tcb, font=tfont)
        sp.pack(side="left")
        sp.bind("<<ComboboxSelected>>", lambda e: self.set_line("sp|", "" if self.space_var.get() == "0" else self.space_var.get()))
        sep(bar2)
        group(bar2, "Insert")
        tool(bar2, "Section break", self.insert_break, "scene", text=True)
        tool(bar2, "Line break", self.insert_linebreak, "linebreak", text=True)
        # (2.5.0) a flow fix: the print PDF starts a new page before the paragraph
        tool(bar2, "New page before", self.toggle_page_before, "newpage", text=True,
             tip="Start a new page before this paragraph (the print PDF; Word and e-books too)")
        proj = ttk.Frame(bar2, style=S("Card.TFrame"))       # (one item on the right, so it stays there)
        proj.pack(side="right")
        tool(proj, "Save project...", app.save_project_dialog, "save", tip="Save project... (Ctrl+S)")
        tool(proj, "Open project...", app.open_project_dialog, "folder")
        self._compact, self._bar_frames = None, (bar1, bar2)
        self._bars = [self._flow(bar, sc) for bar in (bar1, bar2)]   # (a narrow window: the controls flow onto
        cb.bind("<Configure>", lambda e: self._toolbar_width(e.width), add="+")   # more rows - none is cut off)
        for bar in (bar1, bar2):
            bar.bind("<Configure>", lambda e: self._fit_height_soon(), add="+")
        tk.Frame(cb, background=C["border.subtle"], height=1).grid(row=2, column=0, sticky="we", pady=(10, 10))

        # the chapter title (or the page's heading), Back to automatic, what the page is
        tb = ttk.Frame(cb, style=S("Card.TFrame"))
        tb.grid(row=3, column=0, sticky="we", padx=2, pady=(0, 10))
        tb.columnconfigure(1, weight=1)
        self.title_lab = ttk.Label(tb, text="Chapter title", style=S("Card.TLabel"))
        self.title_lab.grid(row=0, column=0, sticky="w", padx=(0, 10))
        self.title_var = tk.StringVar()
        self.title_entry = ttk.Entry(tb, textvariable=self.title_var, style=S("TEntry"), width=22)
        self.title_entry.grid(row=0, column=1, sticky="we")
        self.title_var.trace_add("write", lambda *a: self._title_changed())
        self.auto_btn = ttk.Button(tb, text="Back to automatic", style="Tool.TButton", command=self.back_to_automatic,
                                   image=shell.icon("refresh", int(15 * sc), ink), compound="left")
        self.auto_btn.grid(row=0, column=2, sticky="e", padx=(10, 0))
        self.sec_hint = ttk.Label(tb, style=S("CardHint.TLabel"), justify="left", wraplength=400)
        self.sec_hint.grid(row=1, column=0, columnspan=3, sticky="we", pady=(6, 0))
        app.wrap_to_width(self.sec_hint)

        # the page: on paper, at about a printed page's width, in the middle of the space it has
        desk = self.desk = tk.Frame(cb, background=C["bg.surface_alt"], highlightthickness=0, bd=0)
        desk.grid(row=4, column=0, sticky="nsew")
        desk.rowconfigure(0, weight=1)
        desk.columnconfigure(0, weight=1)
        desk.columnconfigure(2, weight=1)
        desk.columnconfigure(3, minsize=int(16 * sc))
        self.paper = tk.Frame(desk, background=C["bg.page"], highlightthickness=1, highlightbackground=C["bg.page_edge"],
                              width=int(self.PAPER_W * sc), height=int(180 * sc), bd=0)   # (a short window: the
        #                     step scrolls rather than the page getting too short to write on)
        self.paper.grid(row=0, column=1, sticky="ns", pady=(int(16 * sc), 0))
        self.paper.grid_propagate(False)
        self.paper.rowconfigure(0, weight=1)
        self.paper.columnconfigure(0, weight=1)
        self.txt = tk.Text(self.paper, wrap="word", undo=False, padx=int(56 * sc), pady=int(36 * sc), spacing3=6,
                           height=20, width=60, bd=0)
        th.style_text(self.txt, app.k)
        self.txt.configure(background=C["bg.page"], foreground=C["text.page_ink"], insertbackground=C["text.page_ink"],
                           highlightthickness=0, selectbackground=C["page.selection"],
                           selectforeground=C["page.selection_text"], relief="flat")
        self.txt.grid(row=0, column=0, sticky="nsew")
        self.vs = ttk.Scrollbar(desk, command=self.txt.yview, style="Bf.Vertical.TScrollbar")
        self.vs.grid(row=0, column=3, sticky="ns", padx=(0, 3), pady=3)
        self.txt.configure(yscrollcommand=self._text_scrolled)
        desk.bind("<Configure>", lambda e: self._fit_paper(), add="+")
        self._empty_ui()
        st = ttk.Frame(cb, style=S("Card.TFrame"))
        st.grid(row=5, column=0, sticky="we", padx=2, pady=(8, 0))
        st.columnconfigure(0, weight=1)
        self.status = ttk.Label(st, style=S("CardHint.TLabel"), justify="left", wraplength=500,
                                text="Pick a source on the Import Book step, then edit its chapters here.")
        self.status.grid(row=0, column=0, sticky="we")
        app.wrap_to_width(self.status)
        self.info = ttk.Label(st, style=S("CardHint.TLabel"))
        self.info.grid(row=0, column=1, sticky="ne", padx=(14, 0))

        t = self.txt
        for seq, fn in (("<Control-b>", lambda: self.toggle("b")), ("<Control-i>", lambda: self.toggle("i")),
                        ("<Control-u>", lambda: self.toggle("u")), ("<Control-z>", self.undo), ("<Control-y>", self.redo),
                        ("<Control-f>", self.find_window), ("<Control-h>", self.find_window)):
            t.bind(seq, lambda e, fn=fn: (fn(), "break")[1])
        t.bind("<KeyPress>", self._keypress, add="+")
        t.bind("<KeyRelease>", lambda e: self._key_released(), add="+")
        t.bind("<ButtonRelease-1>", lambda e: self._update_toolbar(), add="+")
        t.bind("<<Paste>>", self._paste, add="+")
        t.bind("<<Copy>>", self._clip_record, add="+")
        t.bind("<<Cut>>", lambda e: (self._snap(force=True), self.sec == "contents" and self._keep_marks(),
                                     self._clip_record(), self.after_edit())[2], add="+")
        self.clip = None
        t.bind("<Double-1>", self._double_click, add="+")
        for ev in ("<Button-3>",) + (("<Button-2>", "<Control-Button-1>") if sys.platform == "darwin" else ()):
            t.bind(ev, self._right_click, add="+")     # (3.0) a picture's menu
        muted = th.MUTED
        t.tag_configure("f_u", underline=True)
        t.tag_configure("f_s", overstrike=True)
        t.tag_configure("f_sup", offset=5)
        t.tag_configure("f_sub", offset=-3)
        t.tag_configure("st|quote", lmargin1=36, lmargin2=36, rmargin=36)
        t.tag_configure("st|item", lmargin1=18, lmargin2=34)
        t.tag_configure("st|verse", lmargin1=30, lmargin2=30)
        t.tag_configure("st|head", spacing1=12)
        t.tag_configure("st|subtitle", justify="center")
        t.tag_configure("st|anote", lmargin1=24, lmargin2=24, foreground=muted)
        t.tag_configure("st|scene", justify="center", foreground=muted)
        t.tag_configure("st|image", justify="center", foreground=muted)
        for st in self.CENTRED:                    # title page, bookplate, dedication, THE END
            t.tag_configure(f"st|{st}", justify="center")
        t.tag_configure("st|meta", lmargin1=0, lmargin2=18)
        t.tag_configure("al|left", justify="left")
        t.tag_configure("al|center", justify="center")
        t.tag_configure("al|right", justify="right")
        t.tag_configure("al|justify", justify="left")
        for n in range(1, 9):
            t.tag_configure(f"in|{n}", lmargin1=24 * n, lmargin2=24 * n)
        for v in self.SPACES[1:]:
            t.tag_configure(f"sp|{v}", spacing1=int(v))
        t.tag_configure("pb|1", spacing1=14, relief="groove", borderwidth=1)    # (2.5.0) a new page before it
        for tg in ("al|left", "al|center", "al|right", "al|justify"):
            t.tag_raise(tg)
        import tkinter.font as tkfont
        self.families = {f.lower() for f in tkfont.families()}
        self.fallback = next((f for f in ("Georgia", "Times New Roman", "DejaVu Serif", "Liberation Serif")
                              if f.lower() in self.families), "TkDefaultFont")
        self.update_fonts(app.fonts if hasattr(app, "fonts") else [])
        self._mode_ui()

    def _jump_to_match(self, nxt=False):
        """The search box above the list: shows the first page or chapter whose name has the words typed (Enter
        opens it; Enter again goes on to the next one)."""
        q = " ".join(self.find_var.get().lower().split())
        if not q:
            return
        rows = [n for n in range(self.lst.size()) if q in self.lst.get(n).lower()]
        if not rows:
            return
        cur = self.lst.curselection()
        start = cur[0] if cur else -1
        n = next((r for r in rows if r > start), rows[0]) if nxt else rows[0]
        self.lst.see(n)
        self.lst.activate(n)
        if nxt:
            self.lst.selection_clear(0, "end")
            self.lst.selection_set(n)
            self._picked()

    def _fit_paper(self):
        """The page at about a printed page's width (PAPER_W at 100 %), in the middle of the space it has; a
        narrow window gets a narrower page with smaller side margins, never a cut-off one."""
        sc = self.sc
        try:
            W = self.desk.winfo_width()
            if W < 60:
                return
            gap = int(26 * sc) if W > int(760 * sc) else int(10 * sc)
            w = max(int(240 * sc), min(W - 2 * gap - int(16 * sc), int(self.PAPER_W * sc)))
            if int(self.paper.cget("width")) != w:
                self.paper.configure(width=w)
            pad = int(max(16 * sc, min(56 * sc, (w - 470 * sc) / 2)))
            if int(str(self.txt.cget("padx"))) != pad:
                self.txt.configure(padx=pad)
        except (tk.TclError, ValueError):
            pass

    def _text_scrolled(self, a, b):
        self.vs.set(a, b)
        try:
            if float(a) <= 0.0 and float(b) >= 1.0:
                self.vs.grid_remove()
            else:
                self.vs.grid()
        except (tk.TclError, ValueError):
            pass

    def _toggle_search(self, show=None):
        """The search button above the list: shows (or hides) the box that finds a page or chapter by its name."""
        shown = bool(self.find_entry.winfo_manager())
        show = (not shown) if show is None else show
        if show:
            self.find_entry.grid()
            self.find_entry.focus_set()
        else:
            self.find_var.set("")
            self.find_entry.grid_remove()
            self.lst.focus_set()

    def _fit_height_soon(self):
        if not getattr(self, "_height_job", None):
            self._height_job = self.card.after_idle(self._fit_height)

    def _fit_height(self):
        """The two panes ask for the editor's whole height (toolbar rows, title, a page tall enough to write on):
        a short window scrolls the step instead of squeezing the page (a paned window doesn't ask by itself)."""
        self._height_job = None
        try:
            h = self.card.body.winfo_reqheight() + 2 * self.card.py
            if str(self.pane.cget("height")) != str(h):
                self.pane.configure(height=h)
        except tk.TclError:
            pass

    def _remember_width(self):
        """The list's width after dragging the line between the panes (kept when the window is made again)."""
        try:
            self.app._ed_nav_w = self.nav.winfo_width()
        except tk.TclError:
            pass

    # ------------------------------------------------------------ empty pages and other empty states
    EMPTY = {
        "no_book": (N_("Import a book to begin editing"),
                    N_("Its chapters, and the pages BookForge makes for it (title page, contents, THE END...), are "
                       "edited here.")),
        "fixed": (N_("This PDF is printed as it is"),
                  N_("Its pages are printed as they are, so there is no text to edit here. Choose “Rebuild as an "
                     "editable book” for PDF files on the Import Book step to edit it.")),
        "no_chapters": (N_("This book has no chapters"),
                        N_("Add a chapter to start writing, or read the source again on the Import Book step.")),
    }
    PAGE_HOME = {"title": "info", "dedication": "info", "note": "info", "bookplate": "front", "work_info": "front",
                 "summary": "front", "work_notes": "front", "contents": "front", "the_end": "front",
                 "notes_page": "front", "front_text": "src", "blurb": "out"}
    GO_TO = {"src": N_("Go to Import Book"), "info": N_("Go to Book Details"), "front": N_("Go to Book Structure"),
             "out": N_("Go to Print & Export")}

    def _empty_ui(self):
        """What the page shows instead of the text when there is nothing to edit yet (made once, filled in by
        _show_empty)."""
        C, sc = th.C, self.sc
        page = C["bg.page"]
        e = self.empty = tk.Frame(self.paper, background=page)
        e.columnconfigure(0, weight=1)
        e.rowconfigure(0, weight=2)
        e.rowconfigure(5, weight=3)
        n = int(76 * sc)
        ic = tk.Canvas(e, width=n, height=n, background=page, highlightthickness=0, bd=0)
        ic.create_oval(2, 2, n - 2, n - 2, outline=C["page.muted"], dash=(3, 4), width=1)
        ic.create_image(n // 2, n // 2, image=shell.icon("edit", int(30 * sc), C["page.muted"]))
        ic.grid(row=1, column=0, pady=(0, int(14 * sc)))
        self.empty_title = tk.Label(e, background=page, foreground=C["text.page_ink"], font=shell.display(30))
        self.empty_title.grid(row=2, column=0, padx=int(24 * sc))
        self.empty_msg = tk.Label(e, background=page, foreground=C["page.muted"], font=shell.ui(14), justify="center",
                                  wraplength=int(440 * sc))
        self.empty_msg.grid(row=3, column=0, padx=int(28 * sc), pady=(int(8 * sc), int(18 * sc)))
        bb = tk.Frame(e, background=page)
        bb.grid(row=4, column=0)
        self.empty_go = ttk.Button(bb, style=shell.button_style(bb, "primary", page), compound="left",
                                   image=shell.icon("edit", int(15 * sc), C["text.on_button"]))
        self.empty_go.pack(side="left")
        self.empty_alt = ttk.Button(bb, style=shell.button_style(bb, "secondary", page))
        self.empty_alt.pack(side="left", padx=(int(8 * sc), 0))
        e.bind("<Configure>", lambda ev: self.empty_msg.configure(wraplength=max(160, min(int(460 * sc),
                                                                                           ev.width - int(60 * sc)))))
        for w in (e, ic, self.empty_title, self.empty_msg):
            w.bind("<Button-1>", lambda ev: self._dismiss_empty() if self._empty_kind_shown == "empty_page" else None)

    def _empty_kind(self):
        book = self.app.book
        if book is None:
            return "no_book"
        if getattr(book, "fixed_pdf", ""):
            return "fixed"
        if self.sec is None and not self.chapters():
            return "no_chapters"
        if self.loaded is None or self._locked():
            return None
        d = self._empty_dismissed
        if d is self.loaded or (isinstance(d, tuple) and d == self.loaded):
            return None
        if self.txt.get("1.0", "end-1c").strip() or self._pics() or self.marks:
            return None
        return "empty_page"

    def _show_empty(self):
        """Show what to do on an empty page (or with no book): a title, a line of help and the next step. Typing,
        clicking the page or Start writing goes on to the text box; every other action stays where it is."""
        kind = self._empty_kind()
        self._empty_kind_shown = kind
        if kind is None:
            self.empty.place_forget()
            return
        go, alt = None, None
        app = self.app
        if kind == "empty_page":
            title = T("This page is empty") if self.sec is not None else T("This chapter is empty")
            msg = T(self.app.section_hint(self.sec)) if self.sec is not None else \
                T("Type its text here, or paste it in.")
            if self.sec is not None and app.section_off(self.sec) == "it has no text":
                msg += "\n\n" + T("While it has no text, it isn't printed.")
            go = (T("Start writing"), self._dismiss_empty, "edit")
            home = self.PAGE_HOME.get(self.sec) if self.sec is not None else None
            if home:
                alt = (T(self.GO_TO[home]), lambda h=home: app.shelf.select(th.tab_index(h)))
        else:
            title, msg = (T(x) for x in self.EMPTY[kind])
            if kind == "no_book":
                go = (T("Go to Import Book"), lambda: app.shelf.select(th.tab_index("src")), "upload")
                alt = (T("Open project..."), app.open_project_dialog)
            elif kind == "fixed":
                alt = (T("Go to Import Book"), lambda: app.shelf.select(th.tab_index("src")))
            else:
                go = (T("Add chapter"), self.add_chapter, "plus")
                alt = (T("Go to Import Book"), lambda: app.shelf.select(th.tab_index("src")))
        self.empty_title.configure(text=title)
        self.empty_msg.configure(text=msg)
        for b, what in ((self.empty_go, go), (self.empty_alt, alt)):
            if what:
                b.configure(text=what[0], command=what[1])
                if len(what) > 2:
                    b.configure(image=shell.icon(what[2], int(15 * self.sc), th.C["text.on_button"]))
                b.pack(side="left")
            else:
                b.pack_forget()
        if alt and go:
            self.empty_alt.pack_configure(padx=(int(8 * self.sc), 0))
        elif alt:
            self.empty_alt.pack_configure(padx=0)
        self.empty.place(in_=self.paper, x=0, y=0, relwidth=1, relheight=1)
        self.empty.lift()

    def _dismiss_empty(self):
        """Start writing (or a key typed, or a click on the empty page): the text box, ready to type in."""
        if self._empty_kind_shown != "empty_page":
            return
        self._empty_dismissed = self.loaded
        self._empty_kind_shown = None
        self.empty.place_forget()
        self.txt.mark_set("insert", "1.0")
        self.txt.focus_set()

    def _update_info(self, size=False):
        """The status line's right side: the pictures on the page shown and the book's page size."""
        try:
            if size or not self._size_text:
                try:
                    w, h = page_size_inches(self.app.collect())
                    self._size_text = T("Book page {0}").format(f"{w:g} × {h:g} in")
                except Exception:
                    self._size_text = ""
            n = len(self._pics()) if self.loaded is not None else 0
            pics = "" if not n else (T("1 picture") if n == 1 else T("{0} pictures").format(n))
            text = "  ·  ".join(x for x in (pics, self._size_text) if x)
            if str(self.info.cget("text")) != text:
                self.info.configure(text=text)
        except tk.TclError:
            pass

    # ------------------------------------------------------------ the list: front pages, chapters, back pages
    def chapters(self):
        return self.app.book.chapters if self.app.book is not None else []

    def _listed(self, key):
        """The front/back pages in the list. Pages read from the source are listed when the book has them."""
        book = self.app.book
        if bf_matter.is_edited(book, key):
            return True
        return {"work_info": bool(book.fic_meta), "summary": bool(book.fic_summary),
                "work_notes": bool(book.fic_notes),
                "front_text": any(b.kind == "para" for b in book.front_blocks)}.get(key, True)

    def items(self):
        """What each line of the list is: ("head", text), ("sec", page key) or ("ch", chapter index)."""
        book = self.app.book
        if book is None or getattr(book, "fixed_pdf", ""):
            return [("ch", i) for i in range(len(self.chapters()))]
        out = [("head", N_("FRONT PAGES"))] + [("sec", k) for k in bf_matter.FRONT if self._listed(k)]
        out += [("head", N_("CHAPTERS"))] + [("ch", i) for i in range(len(book.chapters))]
        return out + [("head", N_("BACK PAGES"))] + [("sec", k) for k in bf_matter.BACK if self._listed(k)]

    def chapter_rows(self):
        return [it for it in self.rows if it[0] == "ch"]

    def _item_text(self, it):
        if it[0] == "head":                     # (a list box isn't translated by itself - BF-002)
            return T(it[1])
        if it[0] == "ch":
            ch = self.chapters()[it[1]]
            return "   " + ch.display() + ("" if ch.include else "   " + T("(left out)"))
        return "   " + self.app.section_label(it[1])

    def _shown_item(self):
        if self.sec is not None:
            return ("sec", self.sec)
        return ("ch", self.cur) if self.cur is not None else None

    def _item_row(self, it):
        """How the list shows a line: a heading (with the number of chapters), or a name and a short note."""
        if it[0] == "head":
            return {"text": T(it[1]), "head": True,
                    "count": len(self.chapters()) if it[1] == "CHAPTERS" else ""}
        if it[0] == "ch":
            ch = self.chapters()[it[1]]
            return {"text": ch.display(), "note": "" if ch.include else T("left out"), "dim": not ch.include}
        bits = self.app.section_bits(it[1])
        return {"text": T(bf_matter.SECTIONS[it[1]][0]), "note": ", ".join(T(b) for b in bits), "dim": "off" in bits}

    def refresh_list(self):
        self.rows = self.items()
        self.lst.set_rows([self._item_row(it) for it in self.rows])
        self._reselect()

    def _reselect(self):
        it = self._shown_item()
        self.lst.selection_clear(0, "end")
        if it in self.rows:
            n = self.rows.index(it)
            self.lst.selection_set(n)
            self.lst.see(n)
        spy = getattr(self.app, "_side_spy_soon", None)
        if spy is not None:                         # (the sidebar marks the open page's part - UI Phase 11)
            spy()

    def on_show(self):
        """The Edit tab was opened: show the book (it may have changed on other tabs)."""
        paths = []
        for root, _d, files in os.walk(bf_fonts.included_dir()):
            paths += [os.path.join(root, f) for f in files if f.lower().endswith((".ttf", ".otf"))]
        for c in self.app.custom_fonts:
            paths += [c[k] for k in ("R", "I", "B", "BI") if c.get(k)]
        if bf_edit.load_fonts_for_editor(paths):
            import tkinter.font as tkfont
            self.families = {f.lower() for f in tkfont.families()}
        if (self.cur_obj is not None or self.sec is not None) and \
                getattr(self, "shown_fonts", None) != self._layout_fonts():
            self.refresh()                           # the Layout fonts changed: show them
        chs = self.chapters()
        self.refresh_list()
        self._update_info(size=True)
        if self.app.book is not None and getattr(self.app.book, "fixed_pdf", ""):
            self.txt.delete("1.0", "end")
            self._status("This PDF's pages are printed as they are, so there is no text to edit here. Choose "
                         "“Rebuild as an editable book” for PDF files on the Import Book step to edit it.")
            self._show_empty()
            return
        if self.sec is not None and self.app.book is not None:
            # a front/back page: its words may have changed on other tabs (Book info, Front & back...)
            if self.loaded != ("sec", self.sec):
                self.select_section(self.sec)
            elif not (self.dirty or self.txt.edit_modified()) and self._section_changed():
                self._load_section(keep_place=True)
            self._mode_ui()
            return
        if not chs:
            self._show_empty()
            return
        idx = next((i for i, c in enumerate(chs) if c is self.cur_obj), None)
        if idx is None:
            self.cur = None
            self.select(0)
        elif self.loaded is not self.cur_obj:    # the window was made again (light/dark): show its text again
            self.cur = None
            self.select(idx)
        elif idx != self.cur:
            self.cur = idx
            self.refresh_list()

    def reset(self):
        """The book was replaced (scanned again, new book, project opened)."""
        self.cur, self.cur_obj, self.sec, self.loaded = None, None, None, None
        self.undo_stack, self.redo_stack, self.last_snap = [], [], 0
        self._clear_marks()
        self.txt.configure(state="normal")
        self.txt.delete("1.0", "end")
        self.refresh_list()
        self._mode_ui()
        if self.app.book is not None and th.TABS[self.app.cur_page][0] == "edit":
            self.select(0)

    def _picked(self):
        sel = self.lst.curselection()
        it = self.rows[sel[0]] if sel and sel[0] < len(self.rows) else None
        if it is None or it[0] == "head":
            self._reselect()
        elif it[0] == "ch" and (self.sec is not None or it[1] != self.cur):
            self.select(it[1])
        elif it[0] == "sec" and it[1] != self.sec:
            self.select_section(it[1])

    def select(self, i):
        if not self.chapters():
            return
        if not self.commit():
            self._reselect()                  # the edits couldn't be applied: stay with them
            return
        i = max(0, min(i, len(self.chapters()) - 1))
        self.sec = None
        self.cur, self.cur_obj = i, self.chapters()[i]
        self.undo_stack, self.redo_stack, self.last_snap = [], [], 0
        self._load(bf_edit.blocks_to_paras(self.cur_obj.blocks))
        self.loaded = self.cur_obj
        self._take_undo(self.cur_obj)
        self.loading = True
        self.title_var.set(self.cur_obj.title)
        self.loading = False
        self.title_dirty = False
        self.refresh_list()
        self._mode_ui()
        self.txt.mark_set("insert", "1.0")
        self.txt.see("1.0")
        self._status()
        self._update_toolbar()

    def select_section(self, key):
        """Show a front or back page (title page, dedication, contents, THE END...) in the text box."""
        if self.app.book is None or key not in bf_matter.SECTIONS:
            return
        if not self.commit():
            self._reselect()
            return
        self.cur, self.cur_obj, self.sec = None, None, key
        self.undo_stack, self.redo_stack, self.last_snap = [], [], 0
        self._load_section()
        self._take_undo(key)
        self.loading = True
        self.title_var.set(self.app.section_heading(key))
        self.loading = False
        self.title_dirty = False
        self.refresh_list()
        self._mode_ui()
        self.txt.mark_set("insert", "1.0")
        self.txt.see("1.0")
        self._status()
        self._update_toolbar()

    def _default_style(self):
        """The style of text typed where there is no style yet (an empty page)."""
        if self.sec is None or self.sec == "title":
            return "para"
        return bf_matter.SECTIONS[self.sec][3][0]

    def _section_paras(self):
        if self.sec == "contents":
            return self._contents_paras()
        return bf_edit.blocks_to_paras(self.app.section_blocks(self.sec))

    def _section_changed(self):
        """True when the page shown is no longer what the book holds (changed on another tab)."""
        try:
            if self.sec == "contents":
                now = [(p.label, p.runs, p.indent, p.space) for p in self._contents_paras(keep=True)]
                if now != [(p.label, p.runs, p.indent, p.space) for p in self.read()]:
                    return True
                # the same lines, but a typed page number changed elsewhere (e.g. moved by merging chapters):
                # load it again, so saving this page can't put back the old numbers
                book = self.app.book
                rows = contents_rows(contents_entries(book, self.app.collect()), book.toc)
                return [(r["uid"], r["page"]) for r in rows] != \
                    [(r["uid"], r["page"]) for r in getattr(self, "toc_rows", [])]
            return bf_edit.paras_to_blocks(self.read()) != self.app.section_blocks(self.sec)
        except Exception:
            return True

    def _load_section(self, keep_place=False):
        ins, top = self.txt.index("insert"), self.txt.yview()[0]
        tl = {"Left": "left", "Right": "right"}.get(self.app.var("tp_align").get(), "center")
        for st in ("btitle", "bsub", "bauth", "bcred"):       # the title page's alignment (Layout tab)
            self.txt.tag_configure(f"st|{st}", justify=tl)
        self._load(self._section_paras())
        self.loaded = ("sec", self.sec)
        if keep_place:
            self.txt.mark_set("insert", ins)
            self.txt.yview_moveto(top)

    def _mode_ui(self):
        """The buttons and hints for what is shown: a chapter, or a front/back page."""
        try:
            if hasattr(self.app, "edit_pill"):
                self.app._refresh_edit_pill()      # (the heading's pill names the page shown)
            self._fit_height_soon()                # (the page's note under the title may come or go)
        except tk.TclError:
            pass                                   # (the window being made again: the old pill is gone)
        sec = self.sec
        if sec is None:
            self.title_lab.configure(text="Chapter title")
            self.title_entry.configure(state="normal")
            for b in self.ch_buttons:
                b.state(["!disabled"])
            self.auto_btn.grid_remove()
            self.sec_hint.grid_remove()
            self.style_choices.set_values([lab for _k, lab in bf_edit.STYLES])
            self.pic_btn.state(["!disabled"])
            self.prev_btn.configure(text="Preview this chapter")
            self._show_empty()
            return
        _name, _side, head, styles, pics, _src = bf_matter.SECTIONS[sec]
        has_head = head is not None or sec == "contents"
        self.title_lab.configure(text="Page heading" if has_head else "Page heading (this page has none)")
        self.title_entry.configure(state="normal" if has_head else "disabled")
        for n, b in enumerate(self.ch_buttons):
            b.state(["!disabled"] if n == 0 or (sec == "contents" and n >= 2) else ["disabled"])
        self.auto_btn.grid()
        self.auto_btn.state(["!disabled"] if self.app.section_edited(sec) else ["disabled"])
        self.sec_hint.configure(text=self.app.section_hint(sec))
        self.sec_hint.grid()
        self.style_choices.set_values([bf_edit.STYLE_NAMES[k] for k in styles])
        self.pic_btn.state(["!disabled"] if pics else ["disabled"])
        self.prev_btn.configure(text="Preview the book")
        self._show_empty()

    def _title_changed(self):
        if self.loading:
            return
        if self.sec is not None:
            self.app.set_section_heading(self.sec, self.title_var.get())
            self._mode_ui()
            return
        if self.cur_obj is None:
            return
        self.cur_obj.title = self.title_var.get()
        self.title_dirty = True
        self.app.unsaved = True
        it = ("ch", self.cur)
        if it in self.rows:
            n = self.rows.index(it)
            self.lst.rows[n] = self._item_row(it)
            self.lst.selection_set(n)

    def back_to_automatic(self):
        """Forget the changes made to the page shown: it is made from the settings (and the source) again."""
        key = self.sec
        if key is None or not self.app.section_edited(key):
            return
        name = bf_matter.SECTIONS[key][0]
        if bf_matter.SECTIONS[key][5]:          # (whole sentences, so each can be translated - BF-002)
            msg = (f"Make “{name}” automatically again, as BookForge makes it from your settings and the source?"
                   "\n\nThe text and formatting you changed here are lost (Undo can't bring them back).")
        else:
            msg = (f"Make “{name}” automatically again, as BookForge makes it from your settings?"
                   "\n\nThe text and formatting you changed here are lost (Undo can't bring them back).")
        if key == "contents":
            msg = (T(msg) + "\n\n" + T("This also undoes the changes made in Edit contents (renamed, hidden or added "
                                        "entries and typed page numbers)."))
        if not messagebox.askyesno("Back to automatic", msg):
            return
        self.dirty, self.title_dirty = False, False
        self.txt.edit_modified(False)
        self.app.clear_section(key)
        self.undo_stack, self.redo_stack, self.last_snap = [], [], 0
        self._load_section()
        self.loading = True
        self.title_var.set(self.app.section_heading(key))
        self.loading = False
        self.refresh_list()
        self._mode_ui()
        self._status(f"“{name}” is automatic again.")

    def add_chapter(self):
        if self.app.book is None:
            return
        self.commit()
        ch = Chapter(title="New chapter", blocks=[Block("para", text="Type the new chapter here.")])
        at = (self.cur + 1) if self.cur is not None else len(self.chapters())
        self.chapters().insert(at, ch)
        self._structure_changed()
        self.cur = None
        self.select(at)

    def delete_chapter(self):
        if self.cur_obj is None:
            return
        if not messagebox.askyesno("Delete chapter", f"Delete \u201c{self.cur_obj.display()}\u201d and all its text from "
                                                     "this book?\n\n(Your source file is not changed.)"):
            return
        i = self.cur
        del self.chapters()[i]
        self.cur, self.cur_obj = None, None
        self._structure_changed()
        if self.chapters():
            self.select(min(i, len(self.chapters()) - 1))
        else:
            self.txt.delete("1.0", "end")
            self.loaded = None
            self.refresh_list()
            self._show_empty()

    def move_chapter(self, d):
        if self.sec == "contents":
            self.move_entry(d)
            return
        if self.cur is None:
            return
        self.commit()
        chs, i, j = self.chapters(), self.cur, self.cur + d
        if 0 <= j < len(chs):
            self.app.swap_chapters(i, j)              # (an edited contents follows)
            self.cur = j
            self._structure_changed()
            self.refresh_list()

    def _structure_changed(self):
        self.app.edited = True
        self.app.unsaved = True
        self.app.fill_list()

    # ------------------------------------------------------------ text box <-> paragraphs
    def _line_tags(self, p, n):
        tags = [f"st|{p.style}"]
        if p.align:
            tags.append(f"al|{p.align}")
        if p.indent:
            tags.append(f"in|{max(1, min(int(p.indent), 8))}")
        if p.space:
            tags.append(f"sp|{p.space}")
        if getattr(p, "page_before", False):
            tags.append("pb|1")
        if p.label and p.style != "tocentry":
            tags.append(f"lb|{p.label}")
        if p.style == "item":
            tags.append(f"bl|{p.bullet if p.bullet is not None else chr(0x2022)}|{p.depth}")
        if p.style == "verse":
            tags.append(f"vg|{p.group}")
        if p.note and p.style == "para":
            tags.append(f"fn|{p.note}")                 # (a footnote: stays one in the book - Phase 9)
        if p.style in ("image", "scene") and p.block is not None:
            self.images[n] = p.block
            tags.append(f"ob|{n}")
        return tags

    def _color_tag(self, color):
        tag = f"fc|{color}"
        try:
            self.txt.tag_configure(tag, foreground=color)
        except tk.TclError:
            pass
        return tag

    def _load(self, paras):
        self.loading = True
        t = self.txt
        t.configure(state="normal")
        self._clear_marks()
        t.delete("1.0", "end")
        self.images, self.thumbs = {}, {}
        for n, p in enumerate(paras):
            start = t.index("end-1c")
            pic = p.style == "image" and p.block is not None and p.block.kind == "image"
            if pic:
                p = dataclasses.replace(p, runs=[(bf_edit.picture_label(p.block), {"pl": True})])
                self._thumb_at(start, n, p.block)
            for text, f in p.runs:
                tags = [f"f_{k}" for k in bf_edit.FLAGS if f.get(k)] + (["pl"] if f.get("pl") else [])
                if f.get("font"):
                    tags.append("ff|" + f["font"])
                if f.get("size"):
                    tags.append("fs|" + str(f["size"]))
                if f.get("color"):
                    tags.append(self._color_tag(f["color"]))
                t.insert("end", text, tuple(tags))
            if p.style == "tocentry" and self.sec == "contents":
                self._add_mark("end", p.label)            # the entry's page number, at the end of its line
            t.insert("end", "\n")
            for tg in self._line_tags(p, n):
                t.tag_add(tg, start, "end-1c")
        self.refresh()
        t.edit_modified(False)
        self.dirty = False
        self.loading = False
        if self._locked():
            t.configure(state="disabled")

    def _runs(self, s, e):
        """Formatted text runs between s and e. A picture's label (tag "pl") is not text of the book."""
        t = self.txt
        cuts = {t.index(s), t.index(e)}
        for _kind, _val, idx in t.dump(s, e, tag=True):
            cuts.add(t.index(idx))
        cuts = sorted(cuts, key=lambda x: tuple(int(v) for v in x.split(".")))
        runs = []
        for a, b in zip(cuts, cuts[1:]):
            text = t.get(a, b)
            if not text or "pl" in t.tag_names(a):
                continue
            f = {}
            for tg in t.tag_names(a):
                if tg.startswith("f_") and tg[2:] in bf_edit.FLAGS:
                    f[tg[2:]] = True
                elif tg.startswith("ff|"):
                    f["font"] = tg[3:]
                elif tg.startswith("fs|"):
                    f["size"] = tg[3:]
                elif tg.startswith("fc|"):
                    f["color"] = tg[3:]
            runs.append((text, f))
        return bf_edit.merge(runs)

    @staticmethod
    def _vals(tags):
        """The paragraph settings carried by a set of tags: {"st": style, "al": ..., "ob": ...}."""
        return {tg.split("|", 1)[0]: tg.split("|", 1)[1] for tg in tags
                if "|" in tg and not tg.startswith(("ff|", "fs|", "fc|", "df|"))}

    def _para(self, style, runs, val, block=None):
        bullet, depth = None if style == "item" else "", 0     # (None: a list item made here, without a mark yet)
        if "bl" in val:
            bullet, _, d = val["bl"].rpartition("|")
            depth = int(d) if d.isdigit() else 0
        return bf_edit.Para(style, runs, align=val.get("al", ""), indent=int(val.get("in", 0) or 0),
                            space=int(val.get("sp", 0) or 0), label=val.get("lb", ""), bullet=bullet, depth=depth,
                            group=val.get("vg"), block=block, note=val.get("fn", ""),
                            page_before=val.get("pb") == "1")

    def _text_part(self, a, b, paras):
        """Text that shares a line with a picture (typed next to it, or joined onto its line): its own
        paragraph, in the style it had - never thrown away, never part of the picture."""
        t = self.txt
        if not t.compare(a, "<", b):
            return
        runs = self._runs(a, b)
        if not "".join(x for x, _f in runs).strip():
            return
        val = self._vals(t.tag_names(a))
        style = val.get("st", "para")
        if style in ("image", "scene"):
            style = "para"
        paras.append(self._para(style, runs, val))

    def read(self):
        """The text box as editor paragraphs.

        A picture is the small copy of it shown in the text (an embedded image named after its key in
        self.images) - not its label or the line's tags, which typing, joining lines, styles or find & replace
        can change. Text on the same line as a picture becomes a paragraph of its own; the label is never
        book text."""
        t, paras, used = self.txt, [], set()
        last = int(t.index("end-1c").split(".")[0])
        by_line = {}
        for idx, key in self._pics():
            by_line.setdefault(int(idx.split(".")[0]), []).append((idx, key))
        counted = 0
        for ln in range(1, last + 1):
            for q in paras[counted:]:
                q.line = ln - 1                 # (3.0: the line each paragraph is on, for the live page)
            counted = len(paras)
            s, e = f"{ln}.0", f"{ln}.end"
            pics = by_line.get(ln)
            if pics:
                pos = s
                for idx, key in pics:
                    self._text_part(pos, idx, paras)
                    block = self.images[key]
                    if key in used:                          # the same picture twice: a copy of it
                        block = dataclasses.replace(block)
                    used.add(key)
                    paras.append(self._para("image", [(bf_edit.picture_label(block), {})],
                                            self._vals(t.tag_names(idx)), block))
                    pos = f"{idx}+1c"
                self._text_part(pos, e, paras)
                continue
            runs = self._runs(s, e)
            text = "".join(x for x, _f in runs)
            tags = set(t.tag_names(e) if t.compare(e, "<", "end-1c") else t.tag_names(s))
            val = self._vals(tags)
            if self.sec == "contents":
                val["lb"] = self._mark_on_line(ln)          # "" = a line typed here: a new entry
            style = val.get("st", self._default_style())
            ob = val.get("ob")
            block = self.images.get(int(ob)) if ob is not None and ob.isdigit() else None
            if style == "image":
                style, block = "para", None                 # no picture on this line (any more): ordinary text
            elif style == "scene":
                if block is None or ob in used:
                    style, block = "para", None             # a copy made by pressing Enter: ordinary text
                else:
                    used.add(ob)
            if not text and style not in ("scene", "verse"):   # (an empty line of a poem is the space between two stanzas:
                continue                                          # they were gone after any change to the chapter)
            paras.append(self._para(style, runs, val, block))
        for q in paras[counted:]:
            q.line = last
        return paras

    def commit(self):
        """Write the text box back into the book (only if something changed)."""
        if self.loading:
            return True
        if self.sec is not None:
            return self._commit_section()
        if self.cur_obj is None:
            return True
        changed = self.dirty or self.txt.edit_modified()
        if changed:
            try:
                self.cur_obj.blocks = bf_edit.paras_to_blocks(self.read())
            except Exception as e:
                messagebox.showerror("Edit", f"Your edits to this chapter couldn't be applied ({e}).\n\n"
                                             "They are still in the editor - nothing has been lost.")
                return False
            self.txt.edit_modified(False)
            self.dirty = False
        if changed or self.title_dirty:
            self.title_dirty = False
            self.app.edited = True
            self.app.unsaved = True
            self.app.fill_list()
        return True

    def _commit_section(self):
        """Write a front/back page back into the book (bf_matter), its words into the settings they belong to."""
        key = self.sec
        if self.app.book is None or self._locked():
            return True
        changed = self.dirty or self.txt.edit_modified()
        if not changed:
            return True
        try:
            paras = self.read()
            if key == "contents":
                note = self._commit_contents(paras)
            else:
                blocks = bf_edit.paras_to_blocks(paras)
                note = ""
                if not bf_matter.SECTIONS[key][4] and any(b.kind == "image" for b in blocks):
                    blocks = [b for b in blocks if b.kind != "image"]
                    note = "Pictures can't go on this page, so the picture was left out."
                self.app.set_section(key, blocks)
        except Exception as e:
            messagebox.showerror("Edit", f"Your edits to this page couldn't be applied ({e}).\n\n"
                                         "They are still in the editor - nothing has been lost.")
            return False
        self.txt.edit_modified(False)
        self.dirty = False
        self.refresh_list()
        self._mode_ui()
        if note:
            self._status(note)
        return True

    # ------------------------------------------------------------ the contents page as text
    # One line per entry shown on the contents page, in order. Each line ends with a small page-number mark
    # (not text: typing and Backspace next to it go to the words before it, Delete doesn't remove it) that also
    # tells which entry the line is, so the entry keeps its chapter however its words change. A line without a mark is a new entry; an entry whose
    # line is gone is hidden (Edit contents... can show it again). Chapters are never changed from here.
    def _locked(self):
        """The contents are open in the Edit contents window: they are changed there until it is closed."""
        cw = getattr(self.app, "contents_win", None)
        return self.sec == "contents" and cw is not None and cw.alive()

    def contents_window(self, opened):
        """The Edit contents window was opened or closed."""
        if self.sec != "contents" or self.app.book is None:
            return
        if opened:
            self.txt.configure(state="disabled")
            self._status("The contents are open in the Edit contents window: change them there, or close it to "
                         "edit them here.")
        else:
            self._load_section(keep_place=True)
            self._mode_ui()
            self._status()

    def _clear_marks(self):
        for w in list(self.__dict__.get("mark_widgets", {}).values()):
            try:
                w.destroy()
            except tk.TclError:
                pass
        self.marks, self.mark_widgets = {}, {}

    @staticmethod
    def _toc_id(r, n):
        return f"u:{r['uid']}" if not r["custom"] else f"c:{n}"

    def _toc_row(self, ident):
        return next((r for n, r in enumerate(self.toc_rows) if self._toc_id(r, n) == ident), None)

    def _page_text(self, r):
        if r is None:
            return "new entry"
        if r["page"]:
            return f"p. {r['page']} (typed)"
        lab = self.app.toc_labels.get(r["uid"]) if r["uid"] else None
        return f"p. {lab}" if lab else ("p. auto" if r["uid"] else "no page")

    def _add_mark(self, index, ident):
        r = self._toc_row(ident) if ident else None
        w = tk.Label(self.txt, text=self._page_text(r), font=(th.UI, 9), cursor="hand2", padx=8, pady=0, bd=0,
                     background=self.txt.cget("background"), foreground=th.MUTED)
        w.bind("<Button-1>", lambda e, w=w: self.contents_page(w))
        w.bind("<Enter>", lambda e: self._status("Click a page number to type the number printed for that entry "
                                                 "(the chapter stays where it is in the book)."))
        self.txt.window_create(index, window=w, align="baseline")
        self.marks[str(w)] = ident
        self.mark_widgets[str(w)] = w

    def _mark_on_line(self, ln):
        for _k, name, _idx in self.txt.dump(f"{ln}.0", f"{ln}.end", window=True):
            if str(name) in self.marks:
                return self.marks[str(name)]
        return ""

    def _contents_paras(self, keep=False):
        """The contents entries shown on the contents page, as editor lines (hidden entries aren't shown)."""
        book, s = self.app.book, self.app.collect()
        if not keep:
            self.toc_auto = contents_entries(book, s)
            self.toc_rows = contents_rows(self.toc_auto, book.toc)
        auto = contents_entries(book, s) if keep else self.toc_auto
        rows = contents_rows(auto, book.toc)
        paras = []
        for n, r in enumerate(rows):
            if not r["show"]:
                continue
            words = r["title"] or r["auto"]
            markup = bf_matter.restyle(r["markup"], words) if r.get("markup") else esc(words)
            paras.append(bf_edit.Para("tocentry", bf_edit.parse_markup(markup), indent=1 if r["level"] >= 1 else 0,
                                      space=int(r.get("space") or 0), label=self._toc_id(r, n)))
        return paras

    def _commit_contents(self, paras):
        """The lines -> the book's contents changes (Book.toc, as Edit contents keeps them)."""
        old = self.toc_rows
        by_id = {self._toc_id(r, n): r for n, r in enumerate(old)}
        new, ids, seen = [], [], set()
        for p in paras:
            if p.style in ("image", "scene"):
                continue
            markup = bf_edit.runs_to_markup(p.runs)
            words = " ".join(plain(markup).split())
            if not words:
                continue
            r = by_id.get(p.label) if p.label and p.label not in seen else None
            lvl = 1 if p.indent >= 1 else 0
            if r is None:
                r = {"uid": None, "custom": True, "auto": "", "title": words, "page": "", "show": True,
                     "level": lvl, "auto_level": lvl, "markup": None, "space": 0}
            else:
                r = dict(r)
                seen.add(p.label)
            r["show"], r["level"] = True, lvl
            if r["custom"]:
                r["title"], r["auto_level"] = words, lvl
            else:
                r["title"] = None if words == " ".join(r["auto"].split()) else words
            r["space"] = max(0, min(int(p.space or 0), 72))
            formatted = any(f for x, f in p.runs if x.strip())
            r["markup"] = markup if formatted else None
            new.append(r)
            ids.append(p.label if p.label in by_id else None)
        gone = 0
        for n, r in enumerate(old):            # entries whose line was removed: hidden, in their place
            ident = self._toc_id(r, n)
            if ident in seen:
                continue
            if r["show"]:
                gone += 1
            if r["custom"]:
                continue                        # a typed entry is removed
            at = 0
            for k in range(n - 1, -1, -1):
                prev = self._toc_id(old[k], k)
                if prev in ids:
                    at = ids.index(prev) + 1
                    break
            new.insert(at, dict(r, show=False))
            ids.insert(at, ident)
        book = self.app.book
        edits = keep_left_out(rows_to_edits(new, self.toc_auto), book.toc, book)   # (left-out chapters' entries stay)
        if edits != (book.toc or []):
            book.toc = edits
            self.app.edited = True
            self.app.unsaved = True
        self.app.contents_changed_in_editor()
        self._load_section(keep_place=True)      # the marks follow the entries as they are now
        if gone:
            if gone == 1:                       # (whole sentences, so each can be translated - BF-002)
                return ("1 entry was taken off the contents page. Chapters stay in the book; Edit contents... "
                        "(Book Structure) can show them again.")
            return (f"{gone} entries were taken off the contents page. Chapters stay in the book; Edit contents... "
                    "(Book Structure) can show them again.")
        return ""

    def move_entry(self, d):
        """Contents: Move up / Move down move the entry the cursor is on (it stays linked to its chapter)."""
        if self._locked():
            return
        t = self.txt
        ln = int(t.index("insert").split(".")[0])
        if not t.get(f"{ln}.0", f"{ln}.end"):
            return
        i = sum(1 for k in range(1, ln) if t.get(f"{k}.0", f"{k}.end"))      # its place among the entries
        paras = self.read()
        j = i + d
        if not (0 <= i < len(paras) and 0 <= j < len(paras)):
            return
        self._snap(force=True)
        paras[i], paras[j] = paras[j], paras[i]
        self._load(paras)
        self.dirty = True
        self.app.unsaved = True
        t.mark_set("insert", f"{j + 1}.end")
        t.see("insert")

    def contents_page(self, w):
        """A click on an entry's page number: type the number the contents prints for it."""
        if self._locked():
            return
        r = self._toc_row(self.marks.get(str(w)))
        if r is None:
            self._status("This is a new entry: its page number can be typed once the page has been saved "
                         "(switch to another page or preview the book first).")
            return
        new = self.app.ask_text(self.txt.winfo_toplevel(), "Page number",
                                "Page number to print beside this entry on the contents page (it doesn't move the "
                                "chapter). Leave it empty to use the number worked out from the layout.", r["page"])
        if new is None:
            return
        self._snap(force=True)
        r["page"] = new.strip()
        w.configure(text=self._page_text(r))
        self.dirty = True
        self.app.unsaved = True

    # ------------------------------------------------------------ display
    def update_fonts(self, names):
        vals = ["(default font)"] + [n for n in names if n not in (SAME_BODY, SAME_HEAD)]
        self.font_choices.set_values(vals)

    def _tk_family(self, fam):
        fam = fam or self.app.var("font_family").get()
        fam = {"Times (built-in)": "Times New Roman", "Helvetica (built-in)": "Arial",
               "Courier (built-in)": "Courier New"}.get(fam, fam)
        if self.live_k and fam.lower() not in self.families:      # (3.0, on the live page: the nearest letters there are)
            near = {"Times New Roman": ("Nimbus Roman", "Liberation Serif", "FreeSerif", "Times"), "Arial": ("Liberation Sans",
                    "Nimbus Sans", "Helvetica"), "Courier New": ("Liberation Mono", "Nimbus Mono PS", "Courier")}.get(fam, ())
            return next((f for f in near if f.lower() in self.families), self.fallback)
        return fam if fam.lower() in self.families else self.fallback

    def _layout_fonts(self):
        """(body font, Titles & headings font or "", bold headings) chosen on the Layout tab."""
        app = self.app
        try:
            hf = app.var("heading_font").get()
            return app.var("font_family").get(), ("" if hf in ("", SAME_BODY) else hf), bool(app.var("heading_bold").get())
        except (tk.TclError, AttributeError):
            return "", "", True

    def refresh(self, start="1.0", end="end"):
        t = self.txt
        _body, heading_fam, heading_bold = self.shown_fonts = self._layout_fonts()
        for name in self.fontcache.values():
            t.tag_remove(name, start, end)
        cuts = {t.index(start), t.index(end)}
        for _k, _v, idx in t.dump(start, end, tag=True):
            cuts.add(t.index(idx))
        cuts = sorted(cuts, key=lambda x: tuple(int(v) for v in x.split(".")))
        for a, b in zip(cuts, cuts[1:]):
            tags = set(t.tag_names(a))
            style = next((x[3:] for x in tags if x.startswith("st|")), "para")
            fam = next((x[3:] for x in tags if x.startswith("ff|")), "")
            if not fam and style in ("head", "btitle", "bsub"):
                fam = heading_fam                    # headings show in the Layout tab's Titles & headings font
            size = next((x[3:] for x in tags if x.startswith("fs|")), "")
            try:
                base = self.STYLE_SIZE.get(style, 12)
                if size.endswith("%"):                     # kept from the source, relative to the text size
                    size = base * float(size[:-1]) / 100
                else:
                    size = float(size) if size else base
            except ValueError:
                size = 12
            if "f_sup" in tags or "f_sub" in tags:
                size *= 0.7
            if self.live_k:                                # (3.0, typing on the live page: as big as on the page, in pixels)
                k, body = self.live_k
                own = next((x for x in tags if x.startswith("fs|") and not x.endswith("%")), None)
                size = min(-4.0, -size * (1.0 if own else body / 12) * k)
            bold = "f_b" in tags or (style in ("head", "btitle") and heading_bold)
            italic = "f_i" in tags or style in ("subtitle", "anote", "image", "bsub", "plate", "ded")
            key = (self._tk_family(fam), int(round(size)), bold, italic)
            if key not in self.fontcache:
                name = "df|%s|%d|%d|%d" % key
                t.tag_configure(name, font=(key[0], key[1], ("bold " if bold else "") + ("italic" if italic else "")))
                self.fontcache[key] = name
                t.tag_lower(name)
            t.tag_add(self.fontcache[key], a, b)

    def _status(self, msg=None):
        self._update_info()
        if msg:
            self.status.configure(text=msg)
            return
        if self.sec is not None and self.app.book is not None:
            if self._locked():
                self.contents_window(True)
                return
            words = len(self.txt.get("1.0", "end").split())
            how = N_("changed by you" if self.app.section_edited(self.sec) else
                     "automatic: made from your settings and the source" if bf_matter.SECTIONS[self.sec][5] else
                     "automatic: made from your settings")
            off = self.app.section_off(self.sec)
            self.status.configure(text=f"{bf_matter.SECTIONS[self.sec][0]}  \u00b7  {words:,} words  \u00b7  {how}"
                                       + (f"  \u00b7  not printed now: {off}" if off else ""))
            return
        if self.cur_obj is None:
            return
        words = len(self.txt.get("1.0", "end").split())
        self.status.configure(text=f"Chapter {self.cur + 1} of {len(self.chapters())}  \u00b7  {words:,} words  \u00b7  "
                                   "Fonts show in their printed shape in the preview")

    def _update_toolbar(self):
        t = self.txt
        tags = set(t.tag_names("insert-1c" if t.compare("insert", ">", "insert linestart") else "insert"))
        line = set(t.tag_names("insert lineend"))
        style = next((x[3:] for x in line if x.startswith("st|")), "para")
        self.style_var.set(bf_edit.STYLE_NAMES.get(style, "Normal text"))
        if style == "image":
            self._status("Picture: double-click it to change its size, alignment or placement.")
        self.font_var.set(next((x[3:] for x in tags if x.startswith("ff|")), "(default font)"))
        self.size_var.set(next((x[3:] for x in tags if x.startswith("fs|")), "(default)"))
        self.space_var.set(next((x[3:] for x in line if x.startswith("sp|")), "0"))

    # ------------------------------------------------------------ undo / redo (covers formatting too)
    def undo_kept(self):
        """(3.0) What Undo and Redo can bring back, for the editor of the window that takes this one's place."""
        what = self.sec if self.sec is not None else self.cur_obj
        if self.kept_undo is not None and self.kept_undo[0] is what and self.loaded is not self.cur_obj:
            return self.kept_undo                    # (made again before this editor was shown)
        if what is None or not (self.undo_stack or self.redo_stack):
            return None
        return what, self.undo_stack, self.redo_stack

    def _take_undo(self, what):
        """(3.0) The chapter or page Undo was kept for shows again: it goes on from there."""
        kept, self.kept_undo = self.kept_undo, None
        if kept is not None and kept[0] is what:
            self.undo_stack, self.redo_stack = kept[1], kept[2]

    def _state(self):
        return (self.read(), self.txt.index("insert"))

    def _snap(self, force=False):
        import time
        now = time.time()
        if not force and now - self.last_snap < 1.2:
            self.last_snap = now
            return
        self.last_snap = now
        self.undo_stack.append(self._state())
        del self.undo_stack[:-100]
        self.redo_stack.clear()

    def _keypress(self, e):
        if self._empty_kind_shown == "empty_page" and not e.keysym.startswith(("Shift_", "Control_", "Alt_", "ISO_")) \
                and e.char != "\t":
            self._dismiss_empty()
        if e.keysym in ("Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R", "Left", "Right", "Up",
                        "Down", "Home", "End", "Prior", "Next"):
            return None
        self._snap()
        return self._guard_key(e)

    def _key_released(self):
        if self._pics() or self.txt.tag_ranges("pl"):
            self.normalise_pictures()
        self._update_toolbar()
        if self._pics_n != len(self._pics()):
            self._pics_n = len(self._pics())
            self._update_info()

    def _restore(self, state):
        paras, ins = state
        self._load(paras)
        self.dirty = True
        self.txt.mark_set("insert", ins)
        self.txt.see(ins)

    def undo(self):
        if self.undo_stack:
            self.redo_stack.append(self._state())
            self._restore(self.undo_stack.pop())
            self.last_snap = 0

    def redo(self):
        if self.redo_stack:
            self.undo_stack.append(self._state())
            self._restore(self.redo_stack.pop())
            self.last_snap = 0

    # ------------------------------------------------------------ formatting
    def _sel(self):
        try:
            return self.txt.index("sel.first"), self.txt.index("sel.last")
        except tk.TclError:
            self._status("Select some text first, then choose the formatting.")
            return None

    def _lines(self):
        try:
            a, b = self.txt.index("sel.first"), self.txt.index("sel.last")
        except tk.TclError:
            a = b = self.txt.index("insert")
        return range(int(a.split(".")[0]), int(b.split(".")[0]) + 1)

    def _after_format(self, a, b):
        self.dirty = True
        self.refresh(a, b)
        self.app.unsaved = True
        self._update_toolbar()

    @staticmethod
    def _flow(bar, sc, optional=()):
        """Lay a toolbar row's controls out left to right, wrapping onto a new row when the bar is too narrow
        (the controls keep their order; the one packed on the right stays at the right when it fits). optional:
        hint labels that are left out when showing them would need one more row."""
        items = []
        for w in bar.pack_slaves():
            info = w.pack_info()
            px = info.get("padx", 0)
            pad = [int(float(x)) for x in (px if isinstance(px, (tuple, list)) else str(px).split())] or [0]
            items.append((w, pad[0], pad[-1], info.get("side") == "right"))
            w.pack_forget()
        bar._bf_items = items
        gap = int(6 * sc)

        def arrange(W, skip):
            rows, row, x = [], [], 0
            for w, pl, pr, right in items:
                if w in skip:
                    continue
                ww = w.winfo_reqwidth()
                if row and x + pl + ww > W:
                    rows.append(row)
                    row, x = [], 0
                row.append((w, x + pl, ww, right))
                x += pl + ww + pr
            if row:
                rows.append(row)
            return rows

        def layout(_e=None):
            W = bar.winfo_width()
            if W <= 1:
                return
            rows = arrange(W, ())
            if optional and len(arrange(W, optional)) < len(rows):
                rows = arrange(W, optional)
                for w in optional:
                    w.place_forget()
            y = 0
            for r_ in rows:
                h = max(w.winfo_reqheight() for w, _x, _ww, _r in r_)
                ends = [x_ + ww for _w, x_, ww, right in r_ if right]        # (3.0: several on the right keep together)
                push = max(0, W - max(ends)) if ends else 0
                for w, x_, ww, right in r_:
                    if right and r_ is rows[-1]:
                        x_ += push
                    w.place(x=x_, y=y + (h - w.winfo_reqheight()) // 2)
                y += h + gap
            height = max(1, y - gap)
            if int(float(bar.cget("height") or 0)) != height:
                bar.configure(height=height)
        bar.bind("<Configure>", layout, add="+")
        bar.after_idle(layout)
        return layout

    def _toolbar_width(self, width):
        """A narrow editor: Insert picture..., Find & replace, Section break and Line break show just their icons
        (their words in a tip), so the toolbar keeps to two rows and the page keeps its height."""
        if not getattr(self, "_wide_w", None):
            self._wide_w = {b: b.winfo_reqwidth() for b in self._worded}     # (each one showing its words)
        need = max(sum(self._wide_w.get(w, w.winfo_reqwidth()) + pl + pr for w, pl, pr, _r in bar._bf_items)
                   for bar in self._bar_frames)
        compact = width < need + int(4 * self.sc)
        if compact == self._compact:
            return
        self._compact = compact
        for b in self._worded:
            b.configure(compound="image" if compact else "left",
                        style="Icon.Tool.TButton" if compact else "Tool.TButton")
        sw = max(8, len(T(self.SIZES[0])) - 1)          # (2.3.1: room for "(default)" in the language)
        for cbx, wide, narrow in ((self.style_cb, 12, 10), (self.font_cb, 13, 11), (self.size_cb, sw, sw - 1)):
            cbx.configure(width=narrow if compact else wide)
        for layout in self._bars:
            self.card.after_idle(layout)

    def toggle(self, flag):
        r = self._sel()
        if not r:
            return
        self._snap(force=True)
        tag = f"f_{flag}"
        on = all(f.get(flag) for _t, f in self._runs(*r))
        (self.txt.tag_remove if on else self.txt.tag_add)(tag, *r)
        if flag in ("sup", "sub") and not on:
            self.txt.tag_remove("f_sub" if flag == "sup" else "f_sup", *r)
        self._after_format(*r)

    def set_value(self, prefix, value):
        r = self._sel()
        if not r:
            return
        self._snap(force=True)
        for tg in self.txt.tag_names():
            if tg.startswith(prefix):
                self.txt.tag_remove(tg, *r)
        if value:
            tag = self._color_tag(value) if prefix == "fc|" else prefix + value
            self.txt.tag_add(tag, *r)
        self._after_format(*r)

    def pick_color(self):
        from tkinter import colorchooser
        if not self._sel():
            return
        c = colorchooser.askcolor(title="Text colour", parent=self.txt)
        if c and c[1]:
            self.set_value("fc|", c[1].lower())

    def clear_format(self):
        r = self._sel()
        if not r:
            return
        self._snap(force=True)
        for tg in self.txt.tag_names():
            if tg.startswith(("f_", "ff|", "fs|", "fc|")):
                self.txt.tag_remove(tg, *r)
        self._after_format(*r)

    def set_line(self, prefix, value):
        if self.sec == "contents" and prefix == "al|":
            self._status("Contents entries are always left-aligned, with their page numbers on the right.")
            return
        self._snap(force=True)
        self.normalise_pictures()
        lines = self._lines()
        for ln in lines:
            if prefix in ("st|", "bl|", "lb|", "vg|") and self._is_pic_line(ln):
                continue                    # a paragraph style never turns a picture into text
            a, b = f"{ln}.0", f"{ln}.end+1c"
            for tg in self.txt.tag_names():
                if tg.startswith(prefix):
                    self.txt.tag_remove(tg, a, b)
            if value:
                self.txt.tag_add(prefix + value, a, b)
        self._after_format(f"{lines[0]}.0", f"{lines[-1]}.end+1c")

    def toggle_page_before(self):
        """(2.5.0) Start a new page before this paragraph (or not any more): the print PDF breaks the page there,
        unless the paragraph is at the top of a page already."""
        if self.sec is not None or self.cur_obj is None:
            self._status("A new page before a paragraph is for the chapters' text.")
            return
        on = "pb|1" in self.txt.tag_names("insert linestart")
        self.set_line("pb|", "" if on else "1")
        self._status(T("This paragraph no longer starts a new page.") if on else
                     T("This paragraph starts a new page in the print PDF (unless it is at the top of a page "
                       "already)."))

    def set_style(self, style):
        if style == "image":
            self._status("To add a picture, click Insert picture... (double-click a picture to change it).")
            self._update_toolbar()
            return
        self.set_line("st|", style)
        if style == "head":
            # Like a word processor: a paragraph style replaces a font set on the whole paragraph (for
            # example one kept from the source), so the heading uses the Titles & headings font from Layout.
            # A font set on some words only stays.
            t, cleared = self.txt, False
            for ln in self._lines():
                a, b = f"{ln}.0", f"{ln}.end"
                runs = self._runs(a, b)
                faces = {f.get("font") for x, f in runs if x.strip()}
                if len(faces) == 1 and None not in faces:
                    for tg in t.tag_names():
                        if tg.startswith("ff|"):
                            t.tag_remove(tg, a, b)
                    cleared = True
            if cleared:
                self._after_format(f"{self._lines()[0]}.0", f"{self._lines()[-1]}.end+1c")
                self._status("Heading: printed in the Titles & headings font chosen on the Page Design step.")
        if style == "item":
            for ln in self._lines():
                if self._is_pic_line(ln):
                    continue
                if not any(tg.startswith("bl|") for tg in self.txt.tag_names(f"{ln}.end")):
                    self.txt.tag_add("bl|\u2022|0", f"{ln}.0", f"{ln}.end+1c")

    def indent(self, d):
        cur = next((int(x[3:]) for x in self.txt.tag_names("insert lineend") if x.startswith("in|")), 0)
        n = max(0, min(cur + d, 1 if self.sec == "contents" else 8))     # contents: an entry or a sub-entry
        self.set_line("in|", str(n) if n else "")

    def insert_break(self):
        self._snap(force=True)
        ln = int(self.txt.index("insert").split(".")[0])
        self.txt.insert(f"{ln}.end", "\n* * *")
        a, b = f"{ln + 1}.0", f"{ln + 1}.end+1c"
        for tg in self.txt.tag_names(a):
            self.txt.tag_remove(tg, a, b)
        self.txt.tag_add("st|scene", a, b)
        self._after_format(f"{ln}.0", b)

    def insert_linebreak(self):
        self._snap(force=True)
        self.txt.insert("insert", bf_edit.BR, self.txt.tag_names("insert-1c"))
        self._after_format("insert linestart", "insert lineend")

    # ------------------------------------------------------------ pictures
    PIC = "bfpic"            # embedded pictures are named bfpic<key> (Tk may add "#2" to a second copy)
    LINE_TAGS = ("st", "al", "in", "sp", "lb", "bl", "vg", "ob")

    def _thumb_at(self, index, key, block):
        """Show a small copy of the picture at the start of its line in the text box. The small copy is only
        for the screen (the book keeps the picture's own bytes); when it can't be made, a grey box stands in,
        so the picture is never lost because it can't be shown."""
        ph = None
        im = bf_pictures.thumbnail(block.image, 220, 130) if block.image else None
        if im is not None:
            try:
                ph = tk_photo(im)
            except Exception:
                ph = None
        if ph is None:
            ph = tk.PhotoImage(width=90, height=60)
            ph.put("#C8C8C8", to=(0, 0, 90, 60))
            ph.put("#8A8A8A", to=(0, 0, 90, 2))
            ph.put("#8A8A8A", to=(0, 58, 90, 60))
        self.thumbs[key] = ph
        self.txt.image_create(index, image=ph, padx=6, pady=4, name=f"{self.PIC}{key}")

    def _pic_key(self, name):
        name = str(name).split("#")[0]
        if name.startswith(self.PIC) and name[len(self.PIC):].isdigit():
            key = int(name[len(self.PIC):])
            if key in self.images and self.images[key] is not None and self.images[key].kind == "image":
                return key
        return None

    def _pics(self, start="1.0", end="end"):
        """[(index, key)] of the pictures shown between start and end."""
        out = []
        for _kind, name, idx in self.txt.dump(start, end, image=True):
            key = self._pic_key(name)
            if key is not None:
                out.append((self.txt.index(idx), key))
        return out

    def _pic_index(self, key):
        return next((idx for idx, k in self._pics() if k == key), None)

    def _line_vals_tags(self, index):
        """The paragraph-level tags (style, alignment, indent...) at index."""
        return [tg for tg in self.txt.tag_names(index) if tg.split("|", 1)[0] in self.LINE_TAGS and "|" in tg]

    def _picture_line(self, ln):
        """(key, Block) of the picture on text line ln, or None."""
        pics = self._pics(f"{ln}.0", f"{ln}.end")
        if not pics:
            return None
        key = pics[0][1]
        return key, self.images[key]

    def _is_pic_line(self, ln):
        return bool(self._pics(f"{ln}.0", f"{ln}.end"))

    def _label_range(self, idx):
        """(start, end) of the label right after the picture at idx (its end is idx+1c when there's none)."""
        t = self.txt
        a = t.index(f"{idx}+1c")
        r = t.tag_nextrange("pl", a, f"{a} lineend")
        if r and t.compare(r[0], "==", a):
            return a, t.index(r[1])
        return a, a

    def _text_tags(self, tags):
        """Tags for a paragraph of ordinary text made from tags that may be a picture's."""
        out = [tg for tg in tags if not tg.startswith(("ob|", "st|"))]
        st = next((tg for tg in tags if tg.startswith("st|")), "st|para")
        return out + ["st|para" if st in ("st|image", "st|scene") else st]

    def normalise_pictures(self):
        """Keep every picture on a line of its own, with its own label: text that ended up on a picture's line
        (typed, pasted, a line joined onto it) is moved to a line of its own, a damaged label is written
        again, and a label left behind by a deleted picture is removed. Nothing the user typed is lost."""
        t = self.txt
        if self.loading:
            return False
        changed = False
        pics = self._pics()
        for idx, key in reversed(pics):
            ln = int(idx.split(".")[0])
            pic_tags = self._line_vals_tags(idx)
            la, lb = self._label_range(idx)
            want = bf_edit.picture_label(self.images[key])
            if t.get(la, lb) != want:
                t.delete(la, lb)
                t.mark_set("bf_label", la)          # (the label's end, as Tk counts it: an emoji in a picture's
                t.insert(la, want, tuple(pic_tags + ["pl"]))     # name is two of Tk's characters - UI Phase 11)
                lb = t.index("bf_label")
                t.mark_unset("bf_label")
                changed = True
            if t.compare(lb, "<", f"{ln}.end"):            # something after the label: its own line
                rest_tags = self._text_tags(self._line_vals_tags(lb))
                t.insert(lb, "\n", tuple(pic_tags))
                a, b = f"{ln + 1}.0", f"{ln + 1}.end+1c"
                for tg in self._line_vals_tags(a) + self._line_vals_tags(f"{ln + 1}.end"):
                    t.tag_remove(tg, a, b)
                for tg in rest_tags:
                    t.tag_add(tg, a, b)
                changed = True
            if t.compare(idx, ">", f"{ln}.0"):              # something before the picture: its own line
                before = self._text_tags(self._line_vals_tags(f"{ln}.0"))
                for tg in self._line_vals_tags(f"{ln}.0"):
                    t.tag_remove(tg, f"{ln}.0", idx)
                for tg in before:
                    t.tag_add(tg, f"{ln}.0", idx)
                t.insert(idx, "\n", tuple(before))
                changed = True
        # labels whose picture was deleted (e.g. only the small picture was selected and deleted)
        attached = {self._label_range(i)[0] for i, _k in self._pics()}
        ranges = t.tag_ranges("pl")
        for a, b in reversed(list(zip(ranges[0::2], ranges[1::2]))):
            a, b = t.index(a), t.index(b)
            if a in attached:
                continue
            ln = int(a.split(".")[0])
            t.delete(a, b)
            if not t.get(f"{ln}.0", f"{ln}.end") and not self._is_pic_line(ln) and t.compare(f"{ln}.end", "<", "end-1c"):
                t.delete(f"{ln}.0", f"{ln + 1}.0")
            changed = True
        if changed:
            self.dirty = True
            self.refresh()
        return changed

    # ---- keys, cut/copy/paste: pictures stay whole
    def _new_line(self, ln, above):
        """An empty paragraph above or below picture line ln; the cursor goes there."""
        t = self.txt
        if above:
            t.insert(f"{ln}.0", "\n", ("st|para",))
            t.mark_set("insert", f"{ln}.0")
        else:
            pic_tags = self._line_vals_tags(f"{ln}.0")
            t.insert(f"{ln}.end", "\n", tuple(pic_tags))
            a, b = f"{ln + 1}.0", f"{ln + 1}.end+1c"
            for tg in self._line_vals_tags(a):
                t.tag_remove(tg, a, b)
            t.tag_add("st|para", a, b)
            t.mark_set("insert", a)
        self.dirty = True

    def _hint(self):
        self._status("A picture keeps a line of its own. Double-click it to change or remove it "
                     "(or select its whole line and press Delete).")

    def _guard_key(self, e):
        """Keys that would type into a picture's line or join it to the next/previous line. Returns "break"
        when the key has been handled here."""
        t = self.txt
        ks = e.keysym
        if self.sec == "contents" and t.tag_ranges("sel") and not e.state & (0x4 | 0x8) and (
                (e.char and e.char.isprintable()) or ks in ("BackSpace", "Delete", "Return", "KP_Enter")):
            self._keep_marks()                  # typing over a selection: see _keep_marks
        if self.sec == "contents" and not t.tag_ranges("sel") and not e.state & (0x4 | 0x8):
            return self._guard_mark(e)
        if t.tag_ranges("sel") or (e.state & (0x4 | 0x8) and ks not in ("BackSpace", "Delete")):
            return None                     # selections and shortcuts (Ctrl, Alt/Command): see normalise_pictures
        ln = int(t.index("insert").split(".")[0])
        at_start = t.compare("insert", "==", f"{ln}.0")
        typing = bool(e.char) and (e.char.isprintable() or e.char in "\t") and ks not in ("BackSpace", "Delete")
        if self._is_pic_line(ln):
            idx = self._pics(f"{ln}.0", f"{ln}.end")[0][0]
            before_pic = t.compare("insert", "<=", idx)
            if ks in ("Return", "KP_Enter") or typing:
                self._snap(force=True)
                self._new_line(ln, above=before_pic)
                return "break" if ks in ("Return", "KP_Enter") else None
            if ks == "BackSpace":
                if before_pic or t.compare("insert", "==", f"{idx}+1c"):
                    if ln > 1 and not t.get(f"{ln - 1}.0", f"{ln - 1}.end") and not self._is_pic_line(ln - 1):
                        self._snap(force=True)
                        t.delete(f"{ln - 1}.0", f"{ln}.0")          # an empty line above: just remove it
                        self.dirty = True
                    elif ln > 1:
                        t.mark_set("insert", f"{ln - 1}.end")
                    return "break"
                self._hint()
                return "break"
            if ks == "Delete":
                if before_pic:                                     # Delete right before the picture removes it
                    self._snap(force=True)
                    t.delete(f"{ln}.0", f"{ln + 1}.0" if t.compare(f"{ln}.end", "<", "end-1c") else f"{ln}.end")
                    self.dirty = True
                    self._status("Picture removed (Undo brings it back).")
                    return "break"
                if t.compare("insert", ">=", f"{ln}.end") and t.compare(f"{ln}.end", "<", "end-1c") and \
                        not t.get(f"{ln + 1}.0", f"{ln + 1}.end") and not self._is_pic_line(ln + 1):
                    self._snap(force=True)
                    t.delete(f"{ln + 1}.0", f"{ln + 2}.0")          # an empty line below: just remove it
                    self.dirty = True
                    return "break"
                self._hint()
                return "break"
            return None
        if ks == "BackSpace" and at_start and ln > 1 and self._is_pic_line(ln - 1):
            if not t.get(f"{ln}.0", f"{ln}.end") and t.compare(f"{ln}.end", "<", "end-1c"):
                self._snap(force=True)
                t.delete(f"{ln}.0", f"{ln + 1}.0")
                t.mark_set("insert", f"{ln - 1}.end")
                self.dirty = True
            else:
                self._hint()
            return "break"
        if ks == "Delete" and t.compare("insert", "==", f"{ln}.end") and self._is_pic_line(ln + 1):
            if not t.get(f"{ln}.0", f"{ln}.end"):
                self._snap(force=True)
                t.delete(f"{ln}.0", f"{ln + 1}.0")
                self.dirty = True
            else:
                self._hint()
            return "break"
        return None

    def _mark_at(self, index):
        return any(str(name) in self.marks for _k, name, _i in self.txt.dump(index, f"{index}+1c", window=True))

    def _keep_marks(self):
        """Contents: a selection within one entry's line never takes its page-number mark (or the line's end)
        with it, so retyping an entry's words keeps it linked to its chapter."""
        t = self.txt
        try:
            a, b = t.index("sel.first"), t.index("sel.last")
        except tk.TclError:
            return
        la, lb = int(a.split(".")[0]), int(b.split(".")[0])
        if not (la == lb or (lb == la + 1 and b == f"{lb}.0")):
            return                                       # several lines: removing lines hides their entries
        for _k, name, idx in t.dump(a, b, window=True):
            if str(name) in self.marks:
                t.tag_remove("sel", idx, b)
                if t.compare("insert", ">", idx):
                    t.mark_set("insert", idx)          # (Tk replaces a selection only around the cursor)
                break

    def _guard_mark(self, e):
        """Contents: keys next to an entry's page-number mark work on the entry's words, never on the mark."""
        t, ks = self.txt, e.keysym
        typing = bool(e.char) and e.char.isprintable() and ks not in ("BackSpace", "Delete")
        if t.compare("insert", ">", "insert linestart") and self._mark_at("insert-1c") and (typing or ks == "BackSpace"):
            t.mark_set("insert", "insert-1c")                 # the words are before the mark
            if ks == "BackSpace":
                if t.compare("insert", ">", "insert linestart"):
                    t.delete("insert-1c")
                    self.dirty = True
                return "break"
            return None
        if ks == "Delete" and self._mark_at("insert"):
            self._status("The page number belongs to its entry: to take an entry off the contents page, delete "
                         "its whole line.")
            return "break"
        # Within an entry's line, Backspace and Delete take exactly one character here: Tk 9's own keys delete a
        # whole "cluster" worked out from the line's text without its page-number mark, so next to the mark they
        # took the mark (and a letter) too (Phase 9; Tk 8.6 deletes one character, as here)
        if ks == "BackSpace" and t.compare("insert", ">", "insert linestart"):
            t.delete("insert-1c")
            self.dirty = True
            return "break"
        if ks == "Delete" and t.compare("insert", "<", "insert lineend"):
            t.delete("insert")
            self.dirty = True
            return "break"
        return None

    def _clip_record(self, _e=None):
        """Copy / cut: remember the pictures in the selection, so pasting brings them back as pictures
        (the system clipboard only holds text)."""
        t = self.txt
        self.clip = None
        try:
            a, b = t.index("sel.first"), t.index("sel.last")
        except tk.TclError:
            return None
        if not self._pics(a, b):
            return None
        items, pos = [], a
        for idx, key in self._pics(a, b):
            if t.compare(pos, "<", idx):
                items.append(("text", self._raw_runs(pos, idx)))
            items.append(("pic", self.images[key], self._line_vals_tags(idx)))
            pos = self._label_range(idx)[1]
        if t.compare(pos, "<", b):
            items.append(("text", self._raw_runs(pos, b)))
        self.clip = (t.get(a, b), items)
        return None

    def _raw_runs(self, a, b):
        """[(text, tags)] between a and b, all tags kept (for pasting them back exactly)."""
        t = self.txt
        cuts = {t.index(a), t.index(b)}
        for _k, _v, idx in t.dump(a, b, tag=True):
            cuts.add(t.index(idx))
        cuts = sorted(cuts, key=lambda x: tuple(int(v) for v in x.split(".")))
        out = []
        for x, y in zip(cuts, cuts[1:]):
            text = t.get(x, y)
            tags = tuple(tg for tg in t.tag_names(x) if tg not in ("sel", "pl") and not tg.startswith("df|"))
            if text and "pl" not in t.tag_names(x):
                out.append((text, tags))
        return out

    def _paste(self, _e=None):
        t = self.txt
        self._snap(force=True)
        try:
            data = t.clipboard_get()
        except tk.TclError:
            data = None
        if self.sec == "contents":
            self._keep_marks()
        try:                                               # a selection is replaced by what is pasted
            a = t.index("sel.first")
            t.delete("sel.first", "sel.last")
            t.mark_set("insert", a)
        except tk.TclError:
            pass
        ln = int(t.index("insert").split(".")[0])
        if self._is_pic_line(ln):                         # never paste into a picture's line
            idx = self._pics(f"{ln}.0", f"{ln}.end")[0][0]
            self._new_line(ln, above=t.compare("insert", "<=", idx))
        clip = getattr(self, "clip", None)
        if not (clip and data is not None and data == clip[0]):
            self.after_edit()
            return None                                     # ordinary text: Tk pastes it
        broke = False                                       # a line break was just put after a picture
        for item in clip[1]:
            if item[0] == "text":
                for text, tags in item[1]:
                    if broke and text.startswith("\n"):
                        text = text[1:]
                    broke = False
                    if text:
                        t.insert("insert", text, tags)
                continue
            _k, block, tags = item
            if t.compare("insert", ">", "insert linestart"):
                t.insert("insert", "\n", tuple(self._line_vals_tags("insert-1c")))
            key = max(self.images, default=-1) + 1
            self.images[key] = dataclasses.replace(block)
            tags = [tg for tg in tags if not tg.startswith("ob|")] + [f"ob|{key}"]
            start = t.index("insert")
            label = bf_edit.picture_label(block)
            t.insert("insert", label, tuple(tags + ["pl"]))
            self._thumb_at(start, key, self.images[key])
            for tg in tags:
                t.tag_add(tg, start, f"{start}+1c")
            if t.compare("insert", "<", "insert lineend"):
                t.insert("insert", "\n", tuple(tags))
                t.mark_set("insert", "insert linestart")
                broke = True
        self.dirty = True
        self.after_edit()
        return "break"

    def after_edit(self):
        """After typing, pasting or replacing: keep pictures whole (see normalise_pictures)."""
        self.txt.after_idle(lambda: (self.normalise_pictures(), self._update_toolbar()))

    def _set_picture(self, ln, key, block):
        """Replace the picture on line ln (its label and small copy follow)."""
        t = self.txt
        idx = self._pic_index(key)
        if idx is not None:                 # a picture already in the text: tidy its line first, then find it
            self.normalise_pictures()
            idx = self._pic_index(key)
        if idx is not None:
            ln = int(idx.split(".")[0])
            tags = self._line_vals_tags(idx)
        else:
            tags = [tg for tg in t.tag_names(f"{ln}.end") if not tg.startswith("df|") and tg != "pl"]
        self.images[key] = block
        t.delete(f"{ln}.0", f"{ln}.end")
        t.insert(f"{ln}.0", bf_edit.picture_label(block), ("pl",))
        self._thumb_at(f"{ln}.0", key, block)
        for tg in tags:
            t.tag_add(tg, f"{ln}.0", f"{ln}.end+1c")      # the small picture too, so it lines up the same way
        self._after_format(f"{ln}.0", f"{ln}.end+1c")

    def _double_click(self, e):
        ln = int(self.txt.index(f"@{e.x},{e.y}").split(".")[0])
        if self._picture_line(ln):
            self.txt.mark_set("insert", f"{ln}.0")
            self.picture_settings(ln)
            return "break"
        return None

    def insert_picture(self):
        if self.cur_obj is None and self.sec is None:
            self._status("Pick a chapter first.")
            return
        if self.sec is not None and not bf_matter.SECTIONS[self.sec][4]:
            self._status("Pictures can go in chapters, the extra front page, the text before chapter 1 and the end "
                         "pages - not on this page.")
            return
        if self._locked():
            return
        path = filedialog.askopenfilename(title="Insert picture", filetypes=bf_pictures.PICTURE_FILES,
                                          parent=self.txt.winfo_toplevel())
        if not path:
            return
        try:
            data, name = bf_pictures.read_picture(path)
        except ValueError as e:
            messagebox.showerror("Insert picture", f"That picture can't be used: {e}.")
            return
        self._snap(force=True)
        t = self.txt
        self.normalise_pictures()
        ln = int(t.index("insert").split(".")[0])
        t.insert(f"{ln}.end", "\n")
        a, b = f"{ln + 1}.0", f"{ln + 1}.end+1c"
        for tg in t.tag_names(a):
            t.tag_remove(tg, a, b)
        key = max(self.images, default=-1) + 1
        block = Block("image", image=data, image_name=name)
        t.tag_add("st|image", a, b)
        t.tag_add(f"ob|{key}", a, b)
        self._set_picture(ln + 1, key, block)
        t.mark_set("insert", f"{ln + 1}.end")
        t.see(f"{ln + 1}.0")
        self._status("Picture added. Double-click it to change its size, alignment or placement.")

    def picture_settings(self, ln=None):
        t = self.txt
        if ln is None:
            ln = int(t.index("insert").split(".")[0])
        self.normalise_pictures()
        found = self._picture_line(ln)
        if not found:
            self._status("Click a picture first (or use Insert picture...).")
            return
        key, block = found
        import bf_ui_pictures                         # (3.0) the window of both interface layouts
        old = self.__dict__.get("picture_win")
        if old is not None:
            try:
                old.destroy()                         # (one at a time)
            except tk.TclError:
                pass
        self.picture_ui = bf_ui_pictures.PictureWindow(self, key, block)
        self.picture_win = self.picture_ui.w

    def picture_line_of(self, key):
        """The line of the picture now (the text may have moved while its window was open), or None."""
        idx = self._pic_index(key)
        return int(idx.split(".")[0]) if idx is not None else None

    def change_picture(self, key, new):
        """Give the picture new settings, or another file (Undo takes it back). False: it isn't in the text now."""
        t = self.txt
        ln = self.picture_line_of(key)
        if ln is None:
            return False
        self._snap(force=True)
        for tg in t.tag_names(f"{ln}.end"):
            if tg.startswith("al|"):
                t.tag_remove(tg, f"{ln}.0", f"{ln}.end+1c")
        if new.align in ("left", "right"):
            t.tag_add(f"al|{new.align}", f"{ln}.0", f"{ln}.end+1c")
        self._set_picture(ln, key, new)
        return True

    def remove_picture(self, key):
        t = self.txt
        ln = self.picture_line_of(key)
        if ln is None:
            return
        self._snap(force=True)
        last = not t.compare(f"{ln}.end", "<", "end-1c")
        t.delete(f"{ln - 1}.end" if last and ln > 1 else f"{ln}.0", f"{ln}.end" if last else f"{ln}.end+1c")
        self._after_format(f"{max(1, ln - 1)}.0", f"{max(1, ln - 1)}.end+1c")
        self._status("Picture removed (Undo brings it back).")

    def _right_click(self, e):
        """(3.0) A right click on a picture: its menu (the line under the pointer, on the picture or its words)."""
        t = self.txt
        idx = t.index(f"@{e.x},{e.y}")
        ln = int(idx.split(".")[0])
        if not self._picture_line(ln):
            return None
        t.mark_set("insert", f"{ln}.0")
        import bf_ui_pictures
        bf_ui_pictures.picture_menu(self, ln, e)
        return "break"

    # ------------------------------------------------------------ find & replace
    def find_window(self):
        w = tk.Toplevel(self.txt)
        w.title("Find & replace")
        w.configure(background=th.CARD)
        w.transient(self.txt.winfo_toplevel())
        fr = ttk.Frame(w, padding=12, style=self.app.S("Card.TFrame"))
        fr.pack(fill="both", expand=True)
        fv, rv, case = tk.StringVar(), tk.StringVar(), tk.BooleanVar(value=False)
        for r, (lab, var) in enumerate((("Find", fv), ("Replace with", rv))):
            ttk.Label(fr, text=lab, style=self.app.S("Card.TLabel")).grid(row=r, column=0, sticky="w", pady=2)
            e = ttk.Entry(fr, textvariable=var, width=36, style=self.app.S("TEntry"))
            e.grid(row=r, column=1, columnspan=3, sticky="we", pady=2)
            if r == 0:
                e.focus_set()
        ttk.Checkbutton(fr, text="Match capitals", variable=case, style=self.app.S("Card.TCheckbutton")).grid(
            row=2, column=1, sticky="w")
        msg = ttk.Label(fr, style=self.app.S("CardHint.TLabel"))
        msg.grid(row=4, column=0, columnspan=4, sticky="w", pady=(6, 0))
        t = self.txt

        def in_label(a, b):
            """Is any of a..b a picture's label (not text: never found, never replaced)?"""
            return "pl" in t.tag_names(a) or bool(t.tag_nextrange("pl", a, b))

        def search(pat, start):
            """The next match at or after start that isn't inside a picture's label: (start, end) or ("", "").
            UI Phase 11: shell.text_search - Tk's own case-insensitive search crashed on an emoji, and the match's
            end came from Python's length (an emoji is one of Python's characters, two of Tk's), cutting emoji."""
            while True:
                pos, end = shell.text_search(t, pat, start, nocase=not case.get())
                if not pos:
                    return "", ""
                if not in_label(pos, end):
                    return pos, end
                start = end

        def find(start=None):
            pat = fv.get()
            if not pat:
                return None
            pos, end = search(pat, start or "insert")
            if not pos:
                pos, end = search(pat, "1.0")
            if not pos:
                msg.configure(text="Not found in this chapter.")
                return None
            t.tag_remove("sel", "1.0", "end")
            t.tag_add("sel", pos, end)
            t.mark_set("insert", end)
            t.see(pos)
            msg.configure(text="")
            return pos

        def replace():
            try:
                a, b = t.index("sel.first"), t.index("sel.last")
            except tk.TclError:
                find()
                return
            if t.get(a, b).lower() != fv.get().lower() and fv.get():
                find()
                return
            if in_label(a, b):
                find()                      # a picture's label is not text: never replaced
                return
            self._snap(force=True)
            tags = tuple(x for x in t.tag_names(a) if x != "sel")
            t.delete(a, b)
            t.insert(a, rv.get(), tags)
            self._after_format(f"{a} linestart", f"{a} lineend+1c")
            find()

        def replace_all():
            if not fv.get():
                return
            self._snap(force=True)
            n, pos = 0, "1.0"
            while True:
                pos, end = search(fv.get(), pos)
                if not pos:
                    break
                tags = tuple(x for x in t.tag_names(pos) if x != "sel")
                t.delete(pos, end)
                t.mark_set("bf_found", pos)         # (a mark moves past what is inserted at it: the next search
                t.insert(pos, rv.get(), tags)       #  starts after the new words, however Tk counts them)
                pos = t.index("bf_found")
                n += 1
            t.mark_unset("bf_found")
            self._after_format("1.0", "end")
            msg.configure(text=f"Replaced {n} time(s) in this chapter.")
        for c, (lab, fn) in enumerate((("Find next", find), ("Replace", replace), ("Replace all", replace_all))):
            ttk.Button(fr, text=lab, style=self.app.S("TButton"), command=fn).grid(row=3, column=c + 1, sticky="we",
                                                                                  padx=1, pady=(8, 0))
        self.find_win = w
        self.find_funcs = (fv, rv, find, replace, replace_all)

    # ------------------------------------------------------------ preview link
    def preview_here(self):
        if self.cur_obj is None and self.sec is None:
            return
        if not self.commit():
            return
        self.app._preview_target = id(self.cur_obj) if self.cur_obj is not None else None
        self.app.preview_book()


def _prefs_of(app):
    """The window's ui.json settings, or nothing when the preview is opened by something that isn't BookForge's own
    window (the packaged-app checks open it on a plain Tk window)."""
    try:
        return app._ui_prefs()
    except AttributeError:
        return {}


class PreviewWindow:
    """Shows the preview: the book's pages and, when imposition is on, the printing sheets."""

    ZOOMS = ["Fit page", "Fit width", "Actual size"]

    def __init__(self, app, result):
        self.app, self.result, self.docs, self.i, self.mode = app, None, {}, 0, "pages"
        self.w = w = tk.Toplevel(app)
        w.title("Preview")
        # (2.4.0) opens at the size it was closed at (ui.json), never taller or wider than the screen (it opened at
        # 1000 x 920 - on a 768 or 900 pixel high screen its buttons were under the taskbar); maximised again if it
        # was maximised; the pages grow with the window
        sw, sh = app.winfo_screenwidth(), app.winfo_screenheight()
        want = _prefs_of(app).get("preview_size") or "1000x920"
        try:
            pw_, ph_ = (int(v) for v in str(want).lower().split("x"))
        except (TypeError, ValueError):
            pw_, ph_ = 1000, 920
        pw_, ph_ = max(min(600, sw - 40), min(pw_, sw - 40)), max(min(480, sh - 80), min(ph_, sh - 80))
        w.geometry(f"{pw_}x{ph_}+{max(0, (sw - pw_) // 2)}+{max(0, (sh - ph_) // 2 - 30)}")
        w.minsize(min(560, sw - 40), min(420, sh - 80))
        if _prefs_of(app).get("preview_zoomed"):
            try:
                w.state("zoomed")
            except tk.TclError:
                try:
                    w.attributes("-zoomed", True)
                except tk.TclError:
                    pass
        w.configure(background=th.PAPER)
        w.protocol("WM_DELETE_WINDOW", self.close)
        outer = ttk.Frame(w, padding=(10, 8, 10, 2), style="Paper.TFrame")
        outer.pack(fill="x")
        top = ttk.Frame(outer, style="Paper.TFrame")      # (2.5.0: the row inside the padding, laid out by split_flow)
        top.pack(fill="x")
        self.modes = ttk.Frame(top, style="Paper.TFrame")
        self.zoom = tk.StringVar(value=self.ZOOMS[0])
        zw = shell.chars_for([T(n) for n in self.ZOOMS], 11, 30)   # (2.5.0) its longest choice (was 11 letters)
        z = ttk.Combobox(top, state="readonly", width=zw, style=app.S("TCombobox"))
        z.bind("<<ComboboxSelected>>", lambda e: self.render())
        z._bf_choices = bf_i18n.Choices(z, self.zoom, self.ZOOMS)
        zl = ttk.Label(top, text="Zoom", style="Paper.TLabel")
        # (2.4.0) the book's pages as they face each other in the bound book: 1 alone (a right-hand page), then
        # 2-3, 4-5...; kept for the next preview
        self.spread = tk.BooleanVar(value=bool(_prefs_of(app).get("preview_spread")))
        self.spread_btn = ttk.Checkbutton(top, text="Two pages side by side", variable=self.spread,
                                          style="Paper.TCheckbutton", command=self._spread_changed)
        # (2.5.0) the views on the left, Two pages side by side and Zoom on the right, when they fit on one row; in a
        # narrower window or a longer language the right ones go on a second row (the tick box was cut off)
        self._top_lay = shell.split_flow(top, [self.modes], [self.spread_btn, zl, z], gap=6, row_gap=4,
                                         first_gap=16)
        navrow = ttk.Frame(w, padding=(10, 2, 10, 8), style="Paper.TFrame")
        navrow.pack(fill="x")
        nav = ttk.Frame(navrow, style="Paper.TFrame")
        nav.pack()
        for txt, fn in (("\u23EE", lambda: self.go(0)), ("\u25C0  Previous", lambda: self.step(-1))):
            ttk.Button(nav, text=txt, style="Header.TButton", command=fn).pack(side="left", padx=2)
        self.page_var = tk.StringVar()
        ent = ttk.Entry(nav, textvariable=self.page_var, width=5, justify="center", style=app.S("TEntry"))
        ent.pack(side="left", padx=(8, 4))
        ent.bind("<Return>", lambda e: self._jump())
        self.of = ttk.Label(nav, style="Paper.TLabel")
        self.of.pack(side="left", padx=(0, 8))
        for txt, fn in (("Next  \u25B6", lambda: self.step(1)), ("\u23ED", lambda: self.go(len(self.items) - 1))):
            ttk.Button(nav, text=txt, style="Header.TButton", command=fn).pack(side="left", padx=2)
        bot = ttk.Frame(w, padding=(10, 8), style="Paper.TFrame")
        bot.pack(side="bottom", fill="x")
        self.info = ttk.Label(bot, style="PaperHint.TLabel", wraplength=420, justify="left")
        # (2.5.0) the note has a row of its own above the buttons (with Edit this page... and Check this book... the
        # buttons left it a narrow column), and the buttons go on to a second row, right-aligned, when the window is
        # too narrow for them
        acts = ttk.Frame(bot, style="Paper.TFrame")
        acts.pack(side="bottom", fill="x", pady=(6, 0))
        sc = shell.scaling(app)
        # (2.5.0) Forgemaster's button only with the whole BookForge window behind it (the packaged-app check opens
        # the Preview window on a plain Tk window)
        forge = getattr(app, "forgemaster", None) if hasattr(type(app), "forgemaster") else None
        btns = [ttk.Button(acts, text="Check this book...", style="Header.TButton", command=forge)] if forge else []
        btns += [ttk.Button(acts, text="Edit this page...", style="Header.TButton",      # (2.5.0) Single pages
                            command=self.edit_page),
                ttk.Button(acts, text="\u270E  Edit this chapter", style="Header.TButton",
                           command=self.edit_here),
                ttk.Button(acts, text="\u25C0  Back to settings", style="Header.TButton",
                           command=self.close),
                ttk.Button(acts, text="\u21BB  Update preview", style="Header.TButton",
                           command=app.preview_book),
                ttk.Button(acts, text="Generate printing files  \u25B6", style="Build.TButton",
                           command=self.generate)]
        shell.flow(acts, btns, gap=int(8 * sc), row_gap=int(6 * sc), align="right", same_height=True)
        self.info.pack(side="top", fill="x", expand=True)
        # (2.4.0) the line wraps at the room it really has (it wrapped at 420 px and ran under the buttons)
        self.info.bind("<Configure>", lambda e: self.info.configure(wraplength=max(120, e.width - 4))
                       if abs(int(float(str(self.info.cget("wraplength")) or 0)) - max(120, e.width - 4)) > 2 else None,
                       add="+")
        body = tk.Frame(w, background=th.PAPER)
        body.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(body, background=th.TROUGH, highlightthickness=0)
        vs = ttk.Scrollbar(body, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=vs.set)
        vs.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self.render())
        # Windows sends wheel steps of 120, macOS small steps (1, 2, 3...); Linux (X11) sends Button-4/5 instead.
        self.canvas.bind("<MouseWheel>", lambda e: self.canvas.yview_scroll(
            int(-e.delta / 120) or (-1 if e.delta > 0 else 1 if e.delta < 0 else 0), "units"))
        self.canvas.bind("<Button-4>", lambda e: self.canvas.yview_scroll(-1, "units"))
        self.canvas.bind("<Button-5>", lambda e: self.canvas.yview_scroll(1, "units"))
        for key, d in (("<Left>", -1), ("<Right>", 1), ("<Prior>", -1), ("<Next>", 1)):
            w.bind(key, lambda e, d=d: self.step(d))
        w.bind("<Home>", lambda e: self.go(0))
        w.bind("<End>", lambda e: self.go(len(self.items) - 1))
        w.bind("<Escape>", lambda e: self.close())               # (2.4.0)
        # (2.4.0) Ctrl + the mouse wheel: the next / the previous zoom
        for seq, d in (("<Control-MouseWheel>", None), ("<Control-Button-4>", 1), ("<Control-Button-5>", -1)):
            self.canvas.bind(seq, lambda e, d=d: self._wheel_zoom(d if d is not None else (1 if e.delta > 0 else -1)))
        self.load(result)

    # ---- data
    def alive(self):
        try:
            return bool(self.w.winfo_exists())
        except tk.TclError:
            return False

    def _doc(self, path):
        if path not in self.docs:
            self.docs[path] = bf_pdfin.open_pdf(path)     # (pdfium only through bf_pdfin's lock)
        return self.docs[path]

    def _release(self):
        for d in self.docs.values():
            try:
                bf_pdfin.close_pdf(d)
            except Exception:
                pass
        self.docs = {}
        if self.result:
            shutil.rmtree(self.result["dir"], ignore_errors=True)

    def load(self, result):
        keep = self.i
        self._release()
        self.result = result
        self.covers = []
        self.pages = [(result["pdf"], k, f"page {k + 1} of the book")
                      for k in range(bf_pdfin.page_count(self._doc(result["pdf"])))]
        self.sheets = []
        for f in result["sheets"]:
            n = bf_pdfin.page_count(self._doc(f))
            for k in range(n):
                if result["duplex"]:
                    lab = f"sheet {k // 2 + 1}, first side" if k % 2 == 0 else f"sheet {k // 2 + 1}, second side"
                else:
                    lab = f"sheet {k + 1}, front (print first)" if "fronts" in f else f"sheet {k + 1}, back (print second)"
                self.sheets.append((f, k, lab))
        self.covers = [(result["cover"], 0, N_("wraparound cover (back, spine, front)"))] if result.get("cover") else []
        if not self.items:
            self.mode = "pages"
        self._mode_buttons()
        import time
        # (each part translated on its own: the line is made of several whole texts - BF-002)
        parts = [T(f"\u201c{result['title']}\u201d typeset with your current settings at "
                   f"{result.setdefault('made_at', time.strftime('%H:%M'))} \u2014 exactly as the printing files will be. Nothing has been saved yet.")]
        if self.sheets:
            parts.append(T("Printing sheets show how pages are arranged and folded."))
        if result.get("empty_pages"):
            parts.append(" " + T("WARNING: " + empty_pages_note(result["empty_pages"])))
        if result.get("contents_fit") and not result["contents_fit"]["fits"]:
            parts.append(" " + T("WARNING: " + contents_fit_note(result["contents_fit"])))
        parts += [" " + T("WARNING: " + n) for n in result.get("folio_notes") or []]
        parts += [" " + T(n) for n in result.get("folio_infos") or []]
        self.info.configure(text=" ".join(parts))
        self.i = min(keep, len(self.items) - 1)
        self.w.title(f"Preview \u2014 {result['title']}")
        self.w.lift()
        self.render()

    @property
    def items(self):
        return {"sheets": self.sheets, "cover": getattr(self, "covers", [])}.get(self.mode, self.pages)

    def _mode_buttons(self):
        for c in self.modes.winfo_children():
            c.destroy()
        views = [("pages", f"Book pages ({len(self.pages)})")]
        if self.sheets:
            views.append(("sheets", f"Printing sheets ({len(self.sheets)} sides)"))
        if getattr(self, "covers", None):
            views.append(("cover", "Cover"))
        if len(views) == 1:
            ttk.Label(self.modes, text=views[0][1], style="Paper.TLabel",
                      font=th.semi(11)).pack(side="left")
        else:
            for key, txt in views:
                ttk.Button(self.modes, text=("\u25CF  " if self.mode == key else "") + T(txt),
                           style="Header.TButton", command=lambda k=key: self.set_mode(k)).pack(side="left",
                                                                                                padx=(0, 6))
        self._relay_top()

    def _relay_top(self):
        """(2.5.0) The top row laid out again once the views' buttons changed (their width)."""
        lay = self.__dict__.get("_top_lay")
        if lay is not None:
            try:
                self.w.after(30, lay)      # (after the views' buttons are measured)
            except tk.TclError:
                pass

    def set_mode(self, m):
        self.mode, self.i = m, 0
        self._mode_buttons()
        self.render()

    # ---- drawing
    def _wheel_zoom(self, d):
        try:
            i = self.ZOOMS.index(self.zoom.get())
        except ValueError:
            i = 0
        # Fit page < Fit width < Actual size (bigger to the right)
        i = max(0, min(len(self.ZOOMS) - 1, i + d))
        if self.ZOOMS[i] != self.zoom.get():
            self.zoom.set(self.ZOOMS[i])
            self.render()
        return "break"

    def _spreads(self):
        return bool(self.spread.get()) and self.mode == "pages" and len(self.items) > 1

    def _spread_changed(self):
        try:
            p = _prefs_of(self.app)
            if self.spread.get():
                p["preview_spread"] = True
            else:
                p.pop("preview_spread", None)
            self.app._save_ui_prefs()
        except (tk.TclError, AttributeError):
            pass
        self.render()

    def _pair(self, i):
        """The two facing pages (from 0) shown with page i: (left or None, right or None)."""
        if i <= 0:
            return None, 0
        left = i if i % 2 == 1 else i - 1
        return left, (left + 1 if left + 1 < len(self.items) else None)

    def step(self, d):
        """Previous / Next (and the arrow keys): one page, or one pair of facing pages."""
        if not self._spreads():
            self.go(self.i + d)
            return
        left, right = self._pair(self.i)
        if d > 0:
            self.go((right if right is not None else left) + 1)
        else:
            self.go((left if left is not None else 0) - 1)

    def go(self, i):
        if self.items:
            self.i = max(0, min(i, len(self.items) - 1))
            self.render()

    def _jump(self):
        try:
            self.go(int(self.page_var.get()) - 1)
        except ValueError:
            self.render()

    def render(self):
        if not self.alive() or not self.items:
            return
        from PIL import ImageTk
        try:
            # Pillow finds Tk through this module on macOS and Linux. Importing it here also makes
            # PyInstaller bundle it; without it the packaged app's preview window stays empty.
            from PIL import _tkinter_finder  # noqa: F401
        except ImportError:
            pass
        path, idx, label = self.items[self.i]
        c = self.canvas
        try:
            cw, ch = max(200, self.canvas.winfo_width() - 30), max(200, self.canvas.winfo_height() - 30)
            z = self.zoom.get()
            pair = self._pair(self.i) if self._spreads() else None
            if pair:
                cw = max(100, cw // 2)
                pages = []
                for k in pair:
                    if k is None:
                        pages.append(None)
                        continue
                    p_, ix_, _l = self.items[k]
                    pages.append(bf_pdfin.render_page(
                        self._doc(p_), ix_, lambda pw, ph: min(cw / pw, ch / ph) if z == "Fit page" else (
                            cw / pw if z == "Fit width" else 96 / 72), may_draw_forms=False)[0])
                ref = next(im for im in pages if im is not None)
                from PIL import Image as _Image
                img = _Image.new("RGB", (ref.width * 2, max(im.height for im in pages if im is not None)),
                                 th.TROUGH if str(th.TROUGH).startswith("#") else "#8A8A8A")
                for n_, im in enumerate(pages):
                    if im is not None:
                        img.paste(im.convert("RGB"), (n_ * ref.width + (ref.width - im.width if n_ == 0 else 0), 0))
                nums = [k + 1 for k in pair if k is not None]
                label = (T("pages {0}-{1} of the book").format(nums[0], nums[-1]) if len(nums) > 1 else
                         T("page {0} of the book").format(nums[0]))
            else:
                img = bf_pdfin.render_page(
                    self._doc(path), idx, lambda pw, ph: min(cw / pw, ch / ph) if z == "Fit page" else (
                        cw / pw if z == "Fit width" else 96 / 72), may_draw_forms=False)[0]
            self.photo = ImageTk.PhotoImage(img)
        except Exception as e:
            # Say so in the window instead of leaving it blank (details go to last_error.txt).
            try:
                with open(os.path.join(app_dir(), "last_error.txt"), "w", encoding="utf-8") as f:
                    f.write(traceback.format_exc())
            except Exception:
                pass
            c.delete("all")
            c.create_text(20, 20, anchor="nw", width=max(300, c.winfo_width() - 40), fill=th.INK,
                          font=(th.UI, 11),
                          text=f"This page couldn't be drawn in the preview ({type(e).__name__}: {e}).\n\n"
                               "The printing files are not affected. Details were saved to last_error.txt in "
                               + app_dir())
            self.page_var.set(str(self.i + 1))
            self.of.configure(text=T(f"of {len(self.items)}") + "   —   " + T(label))
            return
        c.delete("all")
        x = max(15, (c.winfo_width() - img.width) // 2)
        c.create_rectangle(x + 4, 19, x + img.width + 4, 19 + img.height, fill="#000000", outline="", stipple="gray25")
        c.create_image(x, 15, anchor="nw", image=self.photo)
        if self._spreads():                         # (the fold between the two pages)
            c.create_line(x + img.width // 2, 15, x + img.width // 2, 15 + img.height, fill="#8A8A8A")
        c.configure(scrollregion=(0, 0, max(c.winfo_width(), img.width + 30), img.height + 30))
        self.page_var.set(str(self.i + 1))
        self.of.configure(text=f"of {len(self.items)}   \u2014   {label}")
        try:                                        # (2.4.0) Two pages side by side: only for the book's pages
            if self.mode == "pages" and len(self.items) > 1:
                if not self.spread_btn.winfo_manager():
                    self.spread_btn.pack(side="right", padx=(0, 16))
            elif self.spread_btn.winfo_manager():
                self.spread_btn.pack_forget()
        except tk.TclError:
            pass

    # ---- buttons
    def mark_stale(self, why):
        """A different book was opened: the old book's pages must not stay on screen as if they were current."""
        self._release()
        self.result = None
        self.pages, self.sheets, self.covers, self.i, self.mode = [], [], [], 0, "pages"
        for c in self.modes.winfo_children():
            c.destroy()
        ttk.Label(self.modes, text="Out of date", style="Paper.TLabel",
                  font=th.semi(11)).pack(side="left")
        self._relay_top()
        c = self.canvas
        c.delete("all")
        c.create_text(20, 20, anchor="nw", width=max(300, c.winfo_width() - 40), fill=th.INK,
                      font=(th.UI, 11), text=why)
        self.page_var.set("")
        self.of.configure(text="")
        self.info.configure(text=why)
        self.w.title("Preview \u2014 out of date")

    def chapter_at_page(self):
        """Id of the chapter shown on the current page (the last chapter starting on or before it)."""
        if not self.result:
            return None
        page = self.i + 1 if self.mode == "pages" else 1
        starts = sorted((pg, cid) for cid, pg in self.result.get("chapter_pages", []) if pg)
        cid = None
        for pg, c in starts:
            if pg <= page:
                cid = c
        return cid if cid is not None else (starts[0][1] if starts else None)

    def edit_here(self):
        cid = self.chapter_at_page()
        self.close()
        self.app.edit_chapter(cid)

    def edit_page(self):
        """(2.5.0) The page designer's Single pages tab on the page shown (the left one of two side by side)."""
        page = self.i + 1 if self.mode == "pages" else 1
        if self._spreads():
            page = next((k + 1 for k in self._pair(self.i) if k is not None), page)
        self.app.design_page("pages", bf_ui_design.SINGLE, page=page)

    def generate(self):
        self.close()
        self.app.build()

    def _remember_size(self):
        """(2.4.0) The size (or maximised) is kept in ui.json for the next preview."""
        try:
            p = _prefs_of(self.app)
            zoomed = self.w.wm_state() == "zoomed"
            try:
                zoomed = zoomed or bool(int(self.w.attributes("-zoomed")))
            except (tk.TclError, ValueError):
                pass
            if zoomed:
                p["preview_zoomed"] = True
            else:
                p.pop("preview_zoomed", None)
                if self.w.winfo_width() > 200 and self.w.winfo_height() > 200:
                    p["preview_size"] = f"{self.w.winfo_width()}x{self.w.winfo_height()}"
            self.app._save_ui_prefs()
        except (tk.TclError, AttributeError):
            pass

    def close(self):
        self._remember_size()
        self._release()
        try:
            self.w.destroy()
        except tk.TclError:
            pass
        if getattr(self.app, "preview_win", None) is self:
            self.app.preview_win = None

    def hand_over(self):
        """(3.0) The main window is being made again (dark / light, language): close this window but keep the preview
        it shows, and where it was, for the one that takes its place (take_over). None: it shows nothing any more."""
        if self.result is None:
            self.close()
            return None
        got = {"result": self.result, "mode": self.mode, "i": self.i, "zoom": self.zoom.get(),
               "geometry": self.w.winfo_geometry(), "state": self.w.wm_state()}
        self.result = None                    # (so its files stay)
        self.close()
        return got

    def take_over(self, got):
        self.zoom.set(got["zoom"])
        if got["state"] == "normal":
            self.w.geometry(got["geometry"])
        elif got["state"] == "iconic":
            self.w.iconify()
        if got["mode"] != self.mode:
            self.set_mode(got["mode"])
        self.go(got["i"])


class ContentsEditor:
    """"Edit contents": change what the contents page lists - rename, reorder, hide, add or remove entries
    and type page numbers - before the book is made. The changes are kept with the book (and in projects);
    page numbers that are not typed are worked out from the real layout every time the book is typeset.

    UI Phase 6: the same window and the same actions (each still a button), laid out as in the reference: the
    entries with their tools, a preview of the contents page (your entries as edited here, or the page from the
    last preview), keys for every action, and Apply / OK / Cancel. A typed number and a worked-out number stay
    apart as before; opening the window doesn't change any entry."""

    K = "front"

    def __init__(self, app):
        self.app = app
        self.auto = contents_entries(app.book, app.collect())
        self.rows = contents_rows(self.auto, app.book.toc)
        self.book_ref, self.orig = app.book, list(app.book.toc or [])     # what Cancel goes back to
        C = th.C
        s = shell.scaling(app)
        w = self.w = tk.Toplevel(app)
        w.title(T("Edit contents"))
        w.configure(background=C["bg.app"])
        w.transient(app)
        # (fits the screen it opens on: 1366 x 768 and up)
        sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
        ww, wh = min(int(1120 * s), sw - 60), min(int(720 * s), sh - 90)
        w.geometry(f"{ww}x{wh}+{max(0, (sw - ww) // 2)}+{max(0, (sh - wh) // 3)}")
        w.minsize(min(int(720 * s), sw - 40), min(int(460 * s), sh - 60))
        w.protocol("WM_DELETE_WINDOW", self.close_asking)
        S = lambda n: f"{self.K}.{n}"                     # noqa: E731
        fr = ttk.Frame(w, padding=(int(18 * s), int(14 * s)), style=S("Page.TFrame"))
        fr.pack(fill="both", expand=True)
        fr.columnconfigure(0, weight=3, uniform="halves")       # (the same widths whatever the notes say)
        fr.columnconfigure(1, weight=2, uniform="halves", minsize=int(330 * s))
        fr.rowconfigure(1, weight=1)
        self.frame = fr
        # ---- heading
        hd = self.head = ttk.Frame(fr, style=S("Page.TFrame"))
        hd.grid(row=0, column=0, columnspan=2, sticky="we", pady=(0, int(12 * s)))
        hd.columnconfigure(0, weight=1)
        ttk.Label(hd, text=T("Edit table of contents"), style="Stage.Title.TLabel").grid(row=0, column=0, sticky="w")
        sub = ttk.Label(hd, style="Stage.Sub.TLabel", justify="left",
                        text=T("Rename, reorder, hide and add entries, and type your own page numbers. The chapters "
                               "themselves don't change, and a typed number doesn't move a chapter."))
        sub.grid(row=1, column=0, sticky="we", pady=(2, 0))
        app.wrap_to_width(sub)
        # ---- the entries and their tools
        ent = shell.Card(app, fr, title=T("Contents entries"), icon_name="list", tag=" ", teal=True, tight=False)
        ent.grid(row=1, column=0, sticky="nsew", padx=(0, int(12 * s)))
        self.count_tag = ent.tag
        e = ent.content
        e.columnconfigure(0, weight=1)
        e.rowconfigure(2, weight=1)
        tools = ttk.Frame(e, style=S("Card.TFrame"))
        tools.grid(row=0, column=0, sticky="we", pady=(0, 6))
        self.buttons = {}
        self.tools = tools
        for n, (text, fn, ic) in enumerate((("Add entry...", self.add, "plus"), ("Rename...", self.rename, "edit"),
                                            ("Page number...", self.set_page, "list"),
                                            ("Show / hide", self.toggle, "eye"),
                                            ("Move up", lambda: self.move(-1), "up"),
                                            ("Move down", lambda: self.move(1), "down"),
                                            ("Indent / outdent", self.indent, "columns"),
                                            ("Remove entry", self._remove_asking, "x"),
                                            ("Undo all changes", self.reset, "refresh"))):
            b = ttk.Button(tools, text=T(text), style=S("TButton"), command=fn, compound="left",
                           image=shell.icon(ic, int(14 * s), C["text.muted"]))
            self.buttons[text] = b
        self._tool_cols = 0
        tools.bind("<Configure>", lambda ev: self._flow_tools())
        self._flow_tools(5)
        keys = ttk.Label(e, style=S("CardHint.TLabel"), justify="left",
                         text=T("Keys: F2 rename, F3 page number, Space show / hide, Alt+↑ / Alt+↓ move, "
                                "Alt+→ / Alt+← indent / outdent, Insert add, Delete remove. Double-click "
                                "an entry or its page number to type in the list."))
        keys.grid(row=1, column=0, sticky="we", pady=(0, 8))
        app.wrap_to_width(keys)
        box = self.tree_box = ttk.Frame(e, style=S("Card.TFrame"), height=int(300 * s))
        box.grid(row=2, column=0, sticky="nsew")
        box.grid_propagate(False)                    # (its height follows the window: see _fit)
        box.columnconfigure(0, weight=1)
        box.rowconfigure(0, weight=1)
        tv = self.tree = ttk.Treeview(box, columns=("show", "entry", "page"), show="headings", selectmode="browse")
        for col, text, wd, anchor in (("show", "Show", 56, "center"), ("entry", "Entry on the contents page", 360, "w"),
                                      ("page", "Page", 120, "e")):
            tv.heading(col, text=T(text))
            tv.column(col, width=wd, minwidth=wd if col != "entry" else 160, anchor=anchor, stretch=col == "entry")
        tv.tag_configure("hidden", foreground=th.MUTED)
        tv.tag_configure("edited", font=(th.UI, 10, "italic"))
        sb = ttk.Scrollbar(box, command=tv.yview, style="Bf.Vertical.TScrollbar")
        tv.configure(yscrollcommand=sb.set)
        tv.grid(row=0, column=0, sticky="nsew")
        sb.grid(row=0, column=1, sticky="ns")
        tv.bind("<Double-1>", self._double)
        tv.bind("<<TreeviewSelect>>", lambda e: self._selected())
        # (2.4.0) drag an entry up or down to move it (as Move up / Move down)
        tv.tag_configure("droptarget", background=th.C["bg.selected"])
        tv.bind("<Button-1>", self._drag_start, add="+")
        tv.bind("<B1-Motion>", self._drag_move)
        tv.bind("<ButtonRelease-1>", self._drag_end, add="+")
        for key, fn in (("<F2>", lambda: self._edit_inline("entry")), ("<F3>", lambda: self._edit_inline("page")),
                        ("<space>", self.toggle), ("<Alt-Up>", lambda: self.move(-1)),
                        ("<Alt-Down>", lambda: self.move(1)), ("<Control-Up>", lambda: self.move(-1)),
                        ("<Control-Down>", lambda: self.move(1)), ("<Alt-Right>", lambda: self._indent_to(1)),
                        ("<Alt-Left>", lambda: self._indent_to(0)), ("<Insert>", self.add),
                        ("<Delete>", self._remove_asking)) + (
                (("<BackSpace>", self._remove_asking),) if sys.platform == "darwin" else ()):  # (a Mac's delete key)
            tv.bind(key, lambda ev, fn=fn: (fn(), "break")[1])
        self.legend = ttk.Label(e, style=S("CardHint.TLabel"), justify="left")
        self.legend.grid(row=3, column=0, sticky="we", pady=(8, 0))
        app.wrap_to_width(self.legend)
        # ---- the contents page: your entries as edited here, or the page from the last preview
        pv = shell.Card(app, fr, title=T("Contents page preview"), icon_name="eye", tag=T("Sample"),
                        tight=False)
        pv.grid(row=1, column=1, sticky="nsew")
        self.pv_card = pv
        p = pv.content
        p.columnconfigure(0, weight=1)
        p.rowconfigure(1, weight=1)
        bar = ttk.Frame(p, style=S("Card.TFrame"))
        bar.grid(row=0, column=0, sticky="w", pady=(0, 8))
        self.pv_mode = "entries"
        self.pv_pick = {}
        for i, (k, text) in enumerate((("entries", N_("Your entries")), ("exact", N_("Last preview")))):
            tg = shell.Tag(bar, text, teal=k == self.pv_mode, command=lambda k=k: self.show_page(k), bg=C["bg.surface"])
            tg.grid(row=0, column=i, padx=(0, 6))
            self.pv_pick[k] = tg
        self.canvas = tk.Canvas(p, background=C["bg.surface"], highlightthickness=0, width=240, height=300)
        self.canvas.grid(row=1, column=0, sticky="nsew")
        self.canvas.bind("<Configure>", lambda ev: self.draw_page())
        foot = ttk.Frame(p, style=S("Card.TFrame"))
        foot.grid(row=2, column=0, sticky="we", pady=(8, 0))
        foot.columnconfigure(0, weight=1)
        self.pv_note = ttk.Label(foot, style=S("CardHint.TLabel"), justify="left")
        self.pv_note.grid(row=0, column=0, sticky="we")
        app.wrap_to_width(self.pv_note)
        ttk.Button(foot, text=T("Update preview"), style="Tool.TButton", command=self._update_preview,
                   image=shell.icon("refresh", int(14 * s), C["text.muted"]), compound="left").grid(
            row=0, column=1, sticky="e", padx=(8, 0))
        self._photo = None
        # ---- what the numbers are, and Apply / OK / Cancel (Preview book as before)
        bot = self.bottom = ttk.Frame(fr, style=S("Page.TFrame"))
        bot.grid(row=2, column=0, columnspan=2, sticky="we", pady=(int(12 * s), 0))
        bot.columnconfigure(0, weight=1)
        self.info = ttk.Label(bot, style=S("PageHint.TLabel"), justify="left")
        self.info.grid(row=0, column=0, sticky="we")
        app.wrap_to_width(self.info)
        for i, (text, fn, kind) in enumerate((("Preview book", self.preview, S("TButton")),
                                              ("Cancel", self._cancel_asking, S("TButton")),
                                              ("Apply", self._apply_now, S("TButton")),
                                              ("OK", self.ok, "AppPrimary.TButton"))):
            style = kind if self._has_style(kind) else S("TButton")
            b = ttk.Button(bot, text=T(text), style=style, command=fn)
            b.grid(row=0, column=1 + i, padx=(8, 0))
            self.buttons[text] = b
        w.bind("<Escape>", lambda ev: self._cancel_asking())
        self.ent_card = ent
        self._fit_job = None
        w.bind("<Configure>", lambda ev: self._fit_soon() if ev.widget is w else None, add="+")
        for card in (ent, pv):                       # (a line wrapping again inside a card changes what is left)
            card.body.bind("<Configure>", lambda ev: self._fit_soon(), add="+")
        self.fill()
        tv.focus_set()
        ed = getattr(app, "editor", None)
        if ed is not None:
            app.contents_win = self
            ed.contents_window(True)          # Specific Text Edit waits while the contents are changed here

    def _fit_soon(self):
        try:
            if self._fit_job:
                self.w.after_cancel(self._fit_job)
            self._fit_job = self.w.after(40, self._fit)
        except (AttributeError, tk.TclError):
            pass

    def _fit(self):
        """The list and the page preview take the height the window has for the two cards (worked out from the
        window, so the cards' own sizes don't feed back into it; sizes are settled first, then measured)."""
        self._fit_job = None
        try:
            self.w.update_idletasks()
            k = shell.scaling(self.app)
            room = (self.w.winfo_height() - 2 * int(14 * k) - self.head.winfo_reqheight() -
                    self.bottom.winfo_reqheight() - 2 * int(12 * k))     # (the frame's padding, the gaps)
            for card, part in ((self.ent_card, self.tree_box), (self.pv_card, self.canvas)):
                other = card.body.winfo_reqheight() - int(part.cget("height"))
                want = max(120, room - 2 * card.py - other)
                if abs(want - int(part.cget("height"))) > 2:
                    part.configure(height=want)
        except (AttributeError, tk.TclError, ValueError, IndexError):
            pass

    def _flow_tools(self, cols=None):
        """The entry tools in as many columns as the card is wide enough for (no word is cut off)."""
        try:
            bs = list(self.buttons.values())[:9]
            if cols is None:
                width = self.tools.winfo_width()
                need = max(b.winfo_reqwidth() for b in bs) + 6
                cols = max(2, min(5, width // max(1, need)))
            if cols == self._tool_cols:
                return
            self._tool_cols = cols
            for n, b in enumerate(bs):
                b.grid(row=n // cols, column=n % cols, sticky="we", padx=(0, 6), pady=3)
            for c in range(5):
                self.tools.columnconfigure(c, weight=1 if c < cols else 0, uniform="tools" if c < cols else "")
            self._fit_soon()
        except (AttributeError, tk.TclError, ValueError):
            pass

    @staticmethod
    def _has_style(name):
        try:
            return bool(ttk.Style().layout(name))
        except tk.TclError:
            return False

    def alive(self):
        try:
            return bool(self.w.winfo_exists())
        except tk.TclError:
            return False

    def refresh(self):
        """After a preview, build or a new chapter scan: show the current chapters and page numbers.
        Changes not yet confirmed with OK are kept if the chapters are the same."""
        book = self.app.book
        if book is None:
            self.close()
            return
        if book is not self.book_ref:                     # another book now (read again, project opened)
            self.book_ref, self.orig = book, list(book.toc or [])
        pending = rows_to_edits(self.rows, self.auto)
        self.auto = contents_entries(book, self.app.collect())
        known = {a["uid"] for a in self.auto}
        same = all(r["custom"] or r["uid"] in known for r in self.rows)
        self.rows = contents_rows(self.auto, pending if same else book.toc)
        self.fill(self._sel())
        try:
            self.w.after(250, self.draw_page)             # (the preview's pages are kept a moment later)
        except tk.TclError:
            pass

    def page_text(self, r):
        if r["page"]:
            return f"{r['page']}   (typed)"
        lab = self.app.toc_labels.get(r["uid"]) if r["uid"] else None
        return lab or "auto"

    def fill(self, select=None):
        tv = self.tree
        tv.delete(*tv.get_children())
        for i, r in enumerate(self.rows):
            text = ("      " if r["level"] >= 1 else "") + (r["title"] or r["auto"])
            tags = []
            if not r["show"]:
                tags.append("hidden")
            if r["custom"] or r["title"] or r["page"] or r.get("markup") or r.get("space"):
                tags.append("edited")
            tv.insert("", "end", iid=str(i), values=("✓" if r["show"] else "—", text, T(self.page_text(r))),
                      tags=tuple(tags))
        if select is not None and 0 <= select < len(self.rows):
            tv.selection_set(str(select))
            tv.focus(str(select))
            tv.see(str(select))
        known = any(self.app.toc_labels.get(r["uid"]) for r in self.rows if r["uid"])
        self.info.configure(text=T("Page numbers shown are from the last preview or build."
                                   if known else "Page numbers appear here after you preview the book.")
                            + "  " + T("Italic = changed by you."))
        shown = sum(1 for r in self.rows if r["show"])
        try:
            self.count_tag.set_text(str(shown))
            typed = sum(1 for r in self.rows if r["page"])
            self.legend.configure(text=T("“(typed)”: a page number you typed - it stays as it is. The "
                                         "others are worked out from the finished layout each time the book is "
                                         "made.") + (" " + T("{0} typed.").format(typed) if typed else ""))
        except (AttributeError, tk.TclError):
            pass
        self._selected()
        self.draw_page()

    def _selected(self):
        """The tools that can do something for the selected entry (the others are greyed)."""
        i = self._sel()
        r = self.rows[i] if i is not None and i < len(self.rows) else None
        for text, b in self.__dict__.get("buttons", {}).items():
            on = True
            if text in ("Rename...", "Page number...", "Show / hide", "Indent / outdent", "Remove entry"):
                on = r is not None
            elif text == "Move up":
                on = r is not None and i > 0
            elif text == "Move down":
                on = r is not None and i < len(self.rows) - 1
            try:
                b.state(["!disabled"] if on else ["disabled"])
            except tk.TclError:
                pass

    def _sel(self):
        s = self.tree.selection()
        return int(s[0]) if s else None

    def _double(self, e):
        col = self.tree.identify_column(e.x)
        if not self.tree.identify_row(e.y):
            return
        self.tree.selection_set(self.tree.identify_row(e.y))
        if col == "#1":
            self.toggle()
        else:
            self._edit_inline("page" if col == "#3" else "entry")

    def _edit_inline(self, col):
        """Type an entry's words (or its page number) in the list itself: Enter keeps it, Escape doesn't."""
        i = self._sel()
        if i is None:
            return
        tv = self.tree
        tv.see(str(i))
        tv.update_idletasks()
        x, y, w, h = tv.bbox(str(i), col) or (0, 0, 0, 0)
        if not w:
            return
        r = self.rows[i]
        ent = ttk.Entry(tv, style=f"{self.K}.TEntry")
        ent.insert(0, (r["title"] or r["auto"]) if col == "entry" else r["page"])
        ent.select_range(0, "end")
        ent.place(x=x, y=y, width=max(w, 80), height=h)
        ent.focus_set()
        done = []

        def finish(save):
            if done:
                return
            done.append(1)
            val = ent.get()
            ent.destroy()
            if save:
                (self._put_title if col == "entry" else self._put_page)(i, val)
            tv.focus_set()
        ent.bind("<Return>", lambda ev: (finish(True), "break")[1])
        ent.bind("<Escape>", lambda ev: (finish(False), "break")[1])
        ent.bind("<FocusOut>", lambda ev: finish(True))

    def _put_title(self, i, new):
        r = self.rows[i]
        new = " ".join((new or "").split())
        if r["custom"]:
            if new:
                r["title"] = new
        else:
            r["title"] = new if new and new != r["auto"] else None
        self.fill(i)

    def _put_page(self, i, new):
        self.rows[i]["page"] = (new or "").strip()
        self.fill(i)

    def rename(self):
        i = self._sel()
        if i is None:
            return
        r = self.rows[i]
        new = self.app.ask_text(self.w, "Rename entry", "Text on the contents page (leave it empty to use the "
                                "chapter's own title):", r["title"] or r["auto"])
        if new is None:
            return
        self._put_title(i, new)

    def set_page(self):
        i = self._sel()
        if i is None:
            return
        r = self.rows[i]
        new = self.app.ask_text(self.w, "Page number", "Page number to print beside this entry in the contents "
                                "(it doesn't move the chapter). Leave it empty to use the number worked out from "
                                "the layout.", r["page"])
        if new is not None:
            self._put_page(i, new)

    def toggle(self):
        i = self._sel()
        if i is not None:
            self.rows[i]["show"] = not self.rows[i]["show"]
            self.fill(i)

    def move(self, d):
        i = self._sel()
        if i is None or not 0 <= i + d < len(self.rows):
            return
        self.rows[i], self.rows[i + d] = self.rows[i + d], self.rows[i]
        self.fill(i + d)

    # ---- (2.4.0) dragging an entry to another place
    def _drag_start(self, e):
        tv = self.tree
        row = tv.identify_row(e.y) if tv.identify_region(e.x, e.y) == "cell" else ""
        self._drag = {"row": row, "y": e.y, "on": False, "to": None} if row else None

    def _drag_move(self, e):
        dr = self.__dict__.get("_drag")
        if not dr:
            return None
        tv = self.tree
        if not dr["on"]:
            if abs(e.y - dr["y"]) < 8:
                return None
            dr["on"] = True
            tv.configure(cursor="sb_v_double_arrow")
        to = tv.identify_row(e.y)
        if not to:
            kids = tv.get_children()
            to = (kids[0] if e.y < 10 else kids[-1]) if kids else None
        if to != dr["to"]:
            for r in (dr["to"],):
                if r and tv.exists(r):
                    tv.item(r, tags=tuple(t for t in tv.item(r, "tags") if t != "droptarget"))
            if to and to != dr["row"]:
                tv.item(to, tags=tuple(tv.item(to, "tags")) + ("droptarget",))
            dr["to"] = to
        if e.y < 24:
            tv.yview_scroll(-1, "units")
        elif e.y > tv.winfo_height() - 12:
            tv.yview_scroll(1, "units")
        return "break"

    def _drag_end(self, e):
        dr = self.__dict__.get("_drag")
        self._drag = None
        if not dr or not dr["on"]:
            return None
        tv = self.tree
        try:
            tv.configure(cursor="")
            i, j = int(dr["row"]), int(dr["to"]) if dr["to"] is not None else None
        except (tk.TclError, TypeError, ValueError):
            return "break"
        if j is None or i == j or not (0 <= i < len(self.rows) and 0 <= j < len(self.rows)):
            self.fill(i if 0 <= i < len(self.rows) else None)
            return "break"
        self.rows.insert(j, self.rows.pop(i))
        self.fill(j)
        return "break"

    def indent(self):
        i = self._sel()
        if i is not None:
            self.rows[i]["level"] = 0 if self.rows[i]["level"] else 1
            self.fill(i)

    def _indent_to(self, level):
        """Alt+Right / Alt+Left: indent / outdent (Indent / outdent turns it over, as before)."""
        i = self._sel()
        if i is not None and bool(self.rows[i]["level"]) != bool(level):
            self.indent()

    def add(self):
        i = self._sel()
        text = self.app.ask_text(self.w, "Add an entry", "Text of the new entry (for example “Map” or "
                                 "“Afterword”):", "")
        if not text or not text.strip():
            return
        page = self.app.ask_text(self.w, "Page number", "Page number to show (optional):", "") or ""
        lvl = self.rows[i]["level"] if i is not None else 0
        at = (i + 1) if i is not None else len(self.rows)
        self.rows.insert(at, {"uid": None, "custom": True, "auto": "", "title": " ".join(text.split()),
                              "page": page.strip(), "show": True, "level": lvl, "auto_level": lvl})
        self.fill(at)

    def remove(self):
        i = self._sel()
        if i is None:
            return
        if self.rows[i]["custom"]:
            del self.rows[i]
            self.fill(min(i, len(self.rows) - 1))
            return
        messagebox.showinfo("Remove entry", "Chapters stay in the book, so their entry is hidden from the contents "
                            "instead (Show / hide brings it back). To take a chapter out of the book, untick it "
                            "on the Chapters & Contents step.", parent=self.w)
        self.rows[i]["show"] = False
        self.fill(i)

    def _remove_asking(self):
        """Remove entry (the button, the Delete key): an entry you added is gone after this, so it asks first."""
        i = self._sel()
        if i is None:
            return
        r = self.rows[i]
        if r["custom"] and not messagebox.askyesno("Remove entry", f"Remove “{r['title']}” from the "
                                                   "contents?", parent=self.w):
            return
        self.remove()

    def reset(self):
        if messagebox.askyesno("Undo all changes", "Go back to the automatic contents?", parent=self.w):
            self.rows = contents_rows(self.auto, [])
            self.undo_all = True                  # (left-out chapters' changes go too)
            self.fill()

    def edits(self):
        """What the window's entries mean for the book (Book.toc): the entries shown, plus those of chapters left
        out for now (unticked on the Chapters step), which come back with their changes when put back."""
        new = rows_to_edits(self.rows, self.auto)
        book = self.app.book
        if getattr(self, "undo_all", False) or book is None:
            return new
        return keep_left_out(new, book.toc, book)

    def pending(self):
        """True when the window holds changes the book doesn't have yet."""
        book = self.app.book
        return book is not None and book is self.book_ref and self.edits() != (book.toc or [])

    def apply(self):
        book = self.app.book
        if book is None or book is not self.book_ref:
            return
        new = self.edits()
        if new != (book.toc or []):
            book.toc = new
            self.app.edited = True
            self.app.unsaved = True

    def _apply_now(self):
        """Apply (the button): the changes go to the book now; the window stays open (Cancel still goes back to
        the contents as they were when it was opened)."""
        self.apply()
        try:
            self.app._refresh_toc_state()
        except (AttributeError, tk.TclError):
            pass
        self.draw_page()

    def preview(self):
        self.apply()
        self.app.preview_book()

    def _update_preview(self):
        """Update preview (in this window): the changes are applied and the contents page is made again with the
        book (the same preview the steps use), then shown under Last preview."""
        self.apply()
        self.show_page("exact")
        self.app.panel_preview()

    def ok(self):
        self.apply()
        self.close()

    def cancel(self):
        """Back to the contents as they were when the window was opened (changes already used by a preview
        are undone too)."""
        book = self.app.book
        if book is not None and book is self.book_ref and (book.toc or []) != self.orig:
            book.toc = list(self.orig)
            self.app.unsaved = True
        self.close()

    def _cancel_asking(self):
        """Cancel (the button, Escape): changes made in this window are thrown away - after asking."""
        book = self.app.book
        changed = self.pending() or (book is not None and book is self.book_ref and (book.toc or []) != self.orig)
        if changed and not messagebox.askyesno("Edit contents", "Throw away the changes made in this window?",
                                               parent=self.w):
            return
        self.cancel()

    def close_asking(self):
        """The window's close button: never throw typed changes away without asking."""
        book = self.app.book
        changed = self.pending() or (book is not None and book is self.book_ref and (book.toc or []) != self.orig)
        if changed:
            ans = messagebox.askyesnocancel("Edit contents", "Keep the changes you made to the contents?",
                                            parent=self.w)
            if ans is None:
                return
            if not ans:
                self.cancel()
                return
            self.apply()
        self.close()

    def close(self):
        self.app.contents_win = None
        self.w.destroy()
        ed = getattr(self.app, "editor", None)
        if ed is not None:
            ed.contents_window(False)        # Specific Text Edit shows the contents as they are now

    # ---- the contents page preview
    def show_page(self, mode):
        self.pv_mode = mode
        for k, tg in self.pv_pick.items():
            tg.teal = k == mode
            tg.draw()
        self.draw_page()

    def draw_page(self):
        """Your entries: the contents page drawn from the entries as they are in this window (a sample: fonts and
        spacing are close, not exact; page numbers are the typed ones and those from the last preview - never
        made up). Last preview: the contents page of the last preview, as it printed."""
        try:
            c = self.canvas
            W, H = c.winfo_width(), c.winfo_height()
        except (AttributeError, tk.TclError):
            return
        if W < 60 or H < 60:
            return
        app, C = self.app, th.C
        c.delete("all")
        c.create_image(0, 0, anchor="nw", image=shell.rounded(W, H, 11, C["bg.surface_alt"], C["border.subtle"],
                                                               C["bg.surface"]))
        s = app.collect()
        try:
            pw, ph = page_size_inches(s)
        except Exception:
            pw, ph = 6.0, 9.0
        exact, fresh, why = (None, False, "")
        if self.pv_mode == "exact":
            exact, fresh, why = app.exact_page("contents", s)
        ar = exact.width / exact.height if exact is not None else pw / ph
        pad = 16
        h = min(H - 2 * pad - 7, (W - 2 * pad - 7) / ar)
        w = h * ar
        x0, y0 = (W - w - 7) / 2, (H - h - 7) / 2
        c.create_rectangle(x0 + 7, y0 + 7, x0 + w + 7, y0 + h + 7, fill=th.mix(C["bg.page_edge"], C["bg.surface_alt"],
                                                                                0.35), outline="")
        tag = self.pv_card.tag
        if self.pv_mode == "exact":
            if exact is not None:
                from PIL import ImageTk
                self._photo = ImageTk.PhotoImage(exact.resize((max(1, int(w)), max(1, int(h)))))
                c.create_image(x0, y0, anchor="nw", image=self._photo)
                c.create_rectangle(x0, y0, x0 + w, y0 + h, outline=C["bg.page_edge"])
                stale = not fresh or self.pending()
                tag.teal = not stale
                tag.set_text("Out of date" if stale else "Exact page")
                self.pv_note.configure(text=T("The contents page of your last preview, as it printed.") if not stale
                                       else T("Changed since your last preview: click Update preview to see it "
                                              "again."))
            else:
                c.create_rectangle(x0, y0, x0 + w, y0 + h, fill=C["bg.page"], outline=C["bg.page_edge"])
                c.create_text(x0 + w / 2, y0 + h / 2, text=T(why) if why else
                              T("No preview yet. Click Update preview to make the contents page."),
                              fill=C["text.page_ink"], width=w * 0.75, justify="center",
                              font=shell.display(11, italic=True))
                tag.teal = False
                tag.set_text("No preview yet")
                self.pv_note.configure(text=T("The page as it prints appears here after a preview."))
            return
        # your entries, as edited here
        c.create_rectangle(x0, y0, x0 + w, y0 + h, fill=C["bg.page"], outline=C["bg.page_edge"])
        tag.teal = False
        tag.set_text("Sample")
        import tkinter.font as tkfont
        k = h / (ph * 72.0)
        ink = C["text.page_ink"]
        fams = {f.lower() for f in tkfont.families(c)}
        fam = s.get("font_family") or th.DISPLAY
        body = fam if fam.lower() in fams else th.DISPLAY

        def font(size, style=""):
            return shell.measured_font(c, family=body, size=-max(4, int(round(size))),
                                       weight="bold" if "b" in style else "normal")
        m = {key: float(s.get(key) or 0.75) * 72 * k for key in ("margin_top", "margin_bottom", "margin_inner",
                                                                  "margin_outer")}
        left, right = x0 + m["margin_inner"], x0 + w - m["margin_outer"]
        top, bottom = y0 + m["margin_top"], y0 + h - m["margin_bottom"]
        if not s.get("toc"):
            c.create_text(x0 + w / 2, y0 + h / 2, text=T("the contents page is off (Book Structure)"), fill=ink,
                          width=w * 0.8, justify="center", font=font(9 * max(1.0, k * 1.6)))
            self.pv_note.configure(text=T("Turn the contents page on in the Book Structure step."))
            return
        fsize = max(4.0, float(s.get("body_size") or 11) * k)
        tt = s.get("toc_title") or "CONTENTS"
        def _bt(x, y, **kw):
            # the book's own words as they are (create_text would put them through the interface translation);
            # tagged "bookwords" so they are told apart from the window's own texts
            kw.setdefault("tags", ("bookwords",))
            return c._create("text", (x, y), kw)
        it = _bt(x0 + w / 2, top + 12 * k, text=tt, anchor="n", fill=ink, font=font(fsize * 1.6, "b"),
                 width=right - left)
        y = c.bbox(it)[3] + 18 * k
        ef = font(fsize)
        step = fsize * {"Compact": 1.25, "Normal": 1.7}.get((s.get("toc_spacing") or "").split(" ")[0], 1.55)
        labels = getattr(app, "toc_labels", {}) or {}
        shown = [r for r in self.rows if r["show"]]
        more = 0
        for n, r in enumerate(shown):
            if y + step > bottom:
                more = len(shown) - n
                break
            text = r["title"] or r["auto"]
            num = r["page"] or (labels.get(r["uid"], "") if r["uid"] else "")
            x = left + (fsize * 1.8 if r["level"] >= 1 else 0)
            item = _bt(x, y, text=text, anchor="nw", font=ef, fill=ink, width=(right - x) * 0.85)
            tall = max(step, (c.bbox(item) or (0, 0, 0, y + step))[3] - y + step - fsize * 1.2)
            if num:
                _bt(right, y, text=str(num), anchor="ne", font=ef, fill=ink)
            if s.get("toc_dots"):
                tx = x + ef.measure(text) + 4
                if tx < right - 30:
                    c.create_line(tx, y + fsize * 0.85, right - ef.measure(num or "00") - 4, y + fsize * 0.85,
                                  fill=ink, dash=(1, 3))
            y += tall
        if more:
            c.create_text(x0 + w / 2, bottom, text=T("… and {0} more entries").format(more), fill=ink,
                          anchor="s", font=font(fsize * 0.9))
        known = any(labels.get(r["uid"]) for r in shown if r["uid"])
        self.pv_note.configure(text=T("Your entries as edited here (fonts and spacing are close, not exact).") + " " +
                               (T("Numbers: typed ones and those from your last preview.") if known else
                                T("Only typed numbers are shown until you preview the book.")))


def app_dir():
    d = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), APP_NAME)
    os.makedirs(d, exist_ok=True)
    return d


def resource(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def _hero_font():
    """A bundled serif for drawings in the window (the Home page's book)."""
    for name in ("LibreBaskerville-Bold.ttf", "EBGaramond-Bold.ttf", "Lora-Bold.ttf"):
        for root, _d, files in os.walk(bf_fonts.included_dir()):
            if name in files:
                return os.path.join(root, name)
    return "DejaVuSerif-Bold.ttf"


# Page Design: what each book page size is often used for (UI Phase 7; the sizes themselves are bf_core.PAGE_SIZES)
SIZE_NOTES = {
    "Letter (8.5 x 11 in)": N_("US Letter paper: prints on a home printer with nothing to trim. Often used for "
                               "workbooks, manuals and large-print books."),
    "Half Letter / Digest (5.5 x 8.5 in)": N_("Half a Letter sheet. Often used for digests, booklets and small "
                                              "paperbacks."),
    "Trade Paperback (6 x 9 in)": N_("The most common trade paperback size: novels, memoirs and non-fiction."),
    "Paperback (5 x 8 in)": N_("A compact paperback size, often used for novels."),
    "Mass Market (4.25 x 6.87 in)": N_("The small pocket paperback sold in supermarkets and airports."),
    "A4 (8.27 x 11.69 in)": N_("The standard sheet outside North America. Often used for workbooks and manuals."),
    "A5 (5.83 x 8.27 in)": N_("Half an A4 sheet. Often used for novels, notebooks and booklets, especially in "
                              "Europe."),
    "Legal (8.5 x 14 in)": N_("US Legal paper: tall pages, seldom used for books."),
    "Pocket (4 x 6 in)": N_("A small pocket book: journals, poetry, gifts."),
    "Trade (5.25 x 8 in)": N_("A slim trade paperback size, often used for fiction."),
    "Textbook (7 x 10 in)": N_("Often used for textbooks, workbooks and manuals."),
    "Large (8 x 10 in)": N_("Large pages: photo, art and children's books."),
    "Square (8 x 8 in)": N_("Square pages: picture, photo and children's books."),
    "Square (8.5 x 8.5 in)": N_("Square pages: picture, photo and children's books."),
    "5.06 x 7.81 in": N_("A print-on-demand size close to the UK B-format paperback, often used for fiction."),
    "6.69 x 9.61 in": N_("A print-on-demand size (170 × 244 mm), often used for non-fiction."),
    "7.5 x 9.25 in": N_("A print-on-demand size, often used for cookbooks, textbooks and workbooks."),
    "8.25 x 11 in": N_("A print-on-demand size a little narrower than Letter: workbooks and manuals."),
    "A6 (105 x 148 mm)": N_("Postcard size: a small pocket book."),
    "B4 (250 x 353 mm)": N_("A large ISO size between A4 and A3: art books and portfolios."),
    "B5 (176 x 250 mm)": N_("An ISO size between A5 and A4: textbooks, journals and notebooks."),
    "B6 (125 x 176 mm)": N_("An ISO size between A6 and A5: small paperbacks."),
    "JIS B5 (182 x 257 mm)": N_("The Japanese B5: magazines, textbooks and notebooks in Japan."),
    "JIS B6 (128 x 182 mm)": N_("The Japanese B6: paperbacks and manga in Japan."),
    "A-format Paperback (111 x 178 mm)": N_("The UK mass-market paperback."),
    "Penguin Small Paperback (111 x 181 mm)": N_("The classic small Penguin paperback."),
    "Crown Octavo (123 x 186 mm)": N_("A traditional British book size, often used for fiction."),
    "Large Crown Octavo / B-format (129 x 198 mm)": N_("The UK B-format paperback: literary fiction and "
                                                       "non-fiction."),
    "Demy Octavo (138 x 216 mm)": N_("A traditional British size, often used for hardback fiction and "
                                     "non-fiction."),
    "Royal Octavo (156 x 234 mm, 6.14 x 9.21 in)": N_("A traditional British size, often used for hardbacks and "
                                                      "non-fiction."),
    "Crown Quarto (189 x 246 mm, 7.44 x 9.69 in)": N_("A large traditional British size: illustrated books."),
    "Large Crown Quarto (201 x 258 mm)": N_("A large traditional British size: illustrated books."),
    "Demy Quarto (219 x 276 mm)": N_("A large traditional British size: art and illustrated books."),
    "Royal Quarto (237 x 312 mm)": N_("The largest traditional British size here: art books and portfolios."),
    "Custom": N_("Your own size: type its width and height in inches (each from 0.1 to 200)."),
}


class PagePanel:
    """A preview card in a step's side column: one page of the book (title page, contents page or a chapter's first
    page). After a preview has been made it shows that exact page, rendered from the preview's PDF, as long as
    nothing has changed since; otherwise a sample drawn from the settings and the book's own words (labelled
    "Sample" - the exact pages are made with Preview book / Update preview)."""

    # what a page that is only made when it has words is called (the Book Details preview's other pages)
    OPTIONAL = {"dedication": (N_("Dedication Preview"), "dedication"),
                "note": (N_("Extra Page Preview"), "note")}

    def __init__(self, app, parent, step, kind, title, desc, row=0, choices=None, min_h=240):
        C = th.C
        self.app, self.step, self.kind, self.title = app, step, kind, title
        self.min_h = min_h                          # (2.4.0) the smallest the page's picture gets
        g = app.group(parent, title, icon="eye", desc=desc, row=row, column=0, pady=(0, 14), tight=False, cols=1)
        self.card = g.card
        self.tag = shell.Tag(self.card.head, "Sample", bg=C["bg.surface"])
        self.tag.grid(row=0, column=2, sticky="e")
        # (2.4.0) the page in its own window, as big as you like (also: double-click the page)
        sc = shell.scaling(app)
        self.big_btn = ttk.Button(self.card.head, style="Tool.TButton", command=self.open_big, width=2,
                                  image=shell.icon("expand", int(14 * sc), C["text.muted"]))
        self.big_btn.grid(row=0, column=3, sticky="e", padx=(int(6 * sc), 0))
        shell.Tip(self.big_btn, lambda: T("Bigger view"))
        self.zoom = None
        g.columnconfigure(0, weight=1)
        top = 0
        self.pick = {}
        if choices:                                 # which page to show: one small button per page
            bar = ttk.Frame(g, style=app.S("Card.TFrame"))
            bar.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
            for i, (k, text) in enumerate(choices):
                tg = shell.Tag(bar, text, teal=k == kind, command=lambda k=k: self.show(k), bg=C["bg.surface"])
                tg.grid(row=0, column=i, padx=(0, 6))
                self.pick[k] = tg
            top = 1
        self.canvas = tk.Canvas(g, background=C["bg.surface"], highlightthickness=0, height=300, width=200)
        self.canvas.grid(row=top, column=0, columnspan=2, sticky="nsew")
        self.canvas_home = self.canvas
        self.canvas.bind("<Double-Button-1>", lambda e: self.open_big())
        foot = ttk.Frame(g, style=app.S("Card.TFrame"))
        foot.grid(row=top + 1, column=0, columnspan=2, sticky="we", pady=(10, 0))
        foot.columnconfigure(0, weight=1)
        self.note = ttk.Label(foot, style=app.S("CardHint.TLabel"), justify="left")
        self.note.grid(row=0, column=0, sticky="we")
        app.wrap_to_width(self.note)
        self.btn = ttk.Button(foot, text="Update preview", style="Tool.TButton", command=app.panel_preview,
                              image=shell.icon("refresh", int(14 * shell.scaling(app)), C["text.muted"]), compound="left")
        self.btn.grid(row=0, column=1, sticky="e", padx=(8, 0))
        self.card.bind("<Configure>", self._fit, add="+")
        self.note.bind("<Configure>", self._note_grew, add="+")
        self.canvas.bind("<Configure>", lambda e: self._draw_soon())
        self._photo = None
        self._draw_job = None
        app.panel(step, self.draw)

    def open_big(self):
        """(2.4.0) Bigger view: this page in its own window that you can make as big as the screen."""
        if self.zoom is not None and self.zoom.alive():
            self.zoom.w.deiconify()
            self.zoom.w.lift()
            self.zoom.w.focus_force()
            return
        self.zoom = PageZoom(self)

    def draw_on(self, canvas):
        """Draw this page on another canvas (the Bigger view) exactly as on the card's own; the card keeps its own
        picture. Returns the pictures the other canvas now shows (they must be kept while it shows them)."""
        home, photo, photos = self.canvas, self._photo, list(self.__dict__.get("_photos", []))
        self.canvas = canvas
        try:
            self.draw()
            return [self._photo] + list(self.__dict__.get("_photos", []))
        finally:
            self.canvas = home
            self._photo = photo
            if "_photos" in self.__dict__:
                self._photos = photos

    def _backdrop(self, c, W, H):
        """The rounded panel behind the page (2.4.0: kept by the card for its own size only - the shared cache kept
        one picture for every size the window was ever dragged to); the Bigger view has a plain backdrop."""
        C = th.C
        if c is not self.canvas_home:
            c.configure(background=C["bg.surface_alt"])
            return
        key = (W, H, C["bg.surface_alt"], C["border.subtle"], C["bg.surface"])
        if self.__dict__.get("_bg_key") != key:
            from PIL import ImageTk
            self._bg_img = ImageTk.PhotoImage(shell.rounded_pil(W, H, 11, key[2], key[3], key[4]))
            self._bg_key = key
        c.create_image(0, 0, anchor="nw", image=self._bg_img)

    def _draw_soon(self):
        """(2.2.0) Draw the page once its size has settled: a step shown for the first time resizes the picture a
        few times in a row, and each drawing measures the page's words again."""
        if self._draw_job is not None:
            try:
                self.canvas.after_cancel(self._draw_job)
            except (tk.TclError, ValueError):
                pass
        try:
            self._draw_job = self.canvas.after(30, self._draw_settled)
        except tk.TclError:
            self._draw_job = None

    def _draw_settled(self):
        self._draw_job = None
        try:
            if self.canvas.winfo_exists():
                self.draw()
        except tk.TclError:
            pass

    def show(self, kind):
        """Show another page (Title page / Dedication / Extra page)."""
        self.kind = kind
        for k, tg in self.pick.items():
            tg.teal = k == kind
            tg.draw()
        try:
            self.card.title_lab.configure(text=T(self.OPTIONAL[kind][0] if kind in self.OPTIONAL else self.title))
        except (AttributeError, tk.TclError):
            pass
        self.draw()

    def _fit(self, e):
        self._fit_h(e.height)

    def _note_grew(self, e):
        """The note under the page wrapped to more lines (a longer message, a translation): in the side column,
        whose height is fixed, the page gets smaller so the note isn't cut off."""
        def later():
            try:
                if self.card.winfo_height() < self.card.winfo_reqheight():
                    self._fit_h(self.card.winfo_height())
            except tk.TclError:
                pass
        self.app.after_idle(later)

    def _fit_h(self, height):
        try:
            other = self.card.body.winfo_reqheight() - int(self.canvas.cget("height"))
            want = max(self.min_h, height - 2 * self.card.py - other)
            if abs(int(self.canvas.cget("height")) - want) > 3:
                self.canvas.configure(height=want)
        except tk.TclError:
            pass

    def draw(self):
        c, app, C = self.canvas, self.app, th.C
        W, H = c.winfo_width(), c.winfo_height()
        if W < 60 or H < 60:
            return
        c.delete("all")
        self._backdrop(c, W, H)
        if c is self.canvas_home and self.zoom is not None:
            self.zoom.draw_soon()                   # (2.4.0) the Bigger view follows the card
        s = app.collect()
        try:
            pw, ph = page_size_inches(s)
        except Exception:
            pw, ph = 6.0, 9.0
        off = ""
        if self.kind in self.OPTIONAL:              # (a page that won't be printed: no old picture of it)
            off = app.section_off(self.OPTIONAL[self.kind][1]) if app.book is not None else "it has no text"
            if app.book is not None and getattr(app.book, "fixed_pdf", ""):
                off = "fixed"
        exact, fresh, why = app.exact_page(self.kind, s) if not off else (None, False, "")
        pad = 16
        avail_w, avail_h = W - 2 * pad - 7, H - 2 * pad - 7
        if exact is not None:
            ar = exact.width / exact.height
        else:
            ar = pw / ph
        h = min(avail_h, avail_w / ar)
        w = h * ar
        x0, y0 = (W - w - 7) / 2, (H - h - 7) / 2
        c.create_rectangle(x0 + 7, y0 + 7, x0 + w + 7, y0 + h + 7, fill=th.mix(C["bg.page_edge"], C["bg.surface_alt"], 0.35),
                           outline="")
        if exact is not None:
            from PIL import ImageTk
            img = exact.resize((max(1, int(w)), max(1, int(h))))
            self._photo = ImageTk.PhotoImage(img)
            c.create_image(x0, y0, anchor="nw", image=self._photo)
            c.create_rectangle(x0, y0, x0 + w, y0 + h, outline=C["bg.page_edge"])
        elif self.kind in self.OPTIONAL:
            # no sample is drawn for these pages: an empty page that says what it is waiting for
            c.create_rectangle(x0, y0, x0 + w, y0 + h, fill=C["bg.page"], outline=C["bg.page_edge"])
            msg = (T("Not printed: a PDF kept as it is gets no added pages.") if off == "fixed"
                   else T("No dedication page: type one in Dedication to add it.") if off and self.kind == "dedication"
                   else T("No extra page: give it a heading or some text to add it.") if off
                   else T("Click Update preview to see this page as it will print."))
            c.create_text(x0 + w / 2, y0 + h / 2, text=msg, fill=C["text.page_ink"], width=w * 0.75, justify="center",
                          font=shell.display(12, italic=True))
            self.tag.teal = False
            self.tag.set_text("Not printed" if off else "No preview yet")
            self.note.configure(text=T("To add pages, choose “Rebuild as an editable book” on the Import Book "
                                       "step.") if off == "fixed" else T("Only printed when it has words.") if off else
                                T("This page is shown as it prints once a preview has been made."))
            return
        else:
            c.create_rectangle(x0, y0, x0 + w, y0 + h, fill=C["bg.page"], outline=C["bg.page_edge"])
            try:
                draw_sample_page(c, app, s, self.kind, x0, y0, w, h, pw, ph)
            except Exception:
                pass
        if exact is not None and fresh:
            self.tag.teal = True
            self.tag.set_text("Exact page")
            self.note.configure(text=T("The page as it will print, from your last preview."))
        elif exact is not None:
            self.tag.teal = False
            self.tag.set_text("Out of date")
            self.note.configure(text=T(why) + " " + T("Click Update preview to see your changes."))
        else:
            self.tag.teal = False
            self.tag.set_text("Sample")
            self.note.configure(text=T(why) if why else
                                T("A sample drawn from your settings. Update preview makes the exact page."))


class DesignPreview(PagePanel):
    """Page Design's preview card: a chapter's first page, a page of running text or the title page - a sample
    drawn from the settings (labelled "Sample"), or that exact page of the last preview - and, once a preview has
    been made, any page of it with the arrows, alone or with the page facing it (Spread). The pages are rendered
    from the preview's own PDF, nothing else is drawn as if it were the printed page."""

    def __init__(self, app, parent, step, kind, title, desc, row=0, choices=None):
        self.at, self.spread = None, False          # a page chosen with the arrows (from 0); two facing pages
        self._photos = []
        super().__init__(app, parent, step, kind, title, desc, row=row, choices=choices)
        C = th.C
        s = shell.scaling(app)
        g = self.canvas.master
        top = int(self.canvas.grid_info()["row"])
        foot = self.note.master
        foot.grid_configure(row=top + 2)
        bar = ttk.Frame(g, style=app.S("Card.TFrame"))
        bar.grid(row=top + 1, column=0, columnspan=2, sticky="we", pady=(8, 0))
        bar.columnconfigure(1, weight=1)
        self.prev = ttk.Button(bar, style="Tool.TButton", command=lambda: self.step_page(-1), width=2,
                               image=shell.icon("back", int(14 * s), C["text.muted"]))
        self.prev.grid(row=0, column=0, sticky="w")
        self.where = ttk.Label(bar, style=app.S("CardHint.TLabel"), anchor="center")
        self.where.grid(row=0, column=1, sticky="we", padx=6)
        self.next = ttk.Button(bar, style="Tool.TButton", command=lambda: self.step_page(1), width=2,
                               image=shell.icon("arrow", int(14 * s), C["text.muted"]))
        self.next.grid(row=0, column=2, sticky="e", padx=(0, 10))
        views = ttk.Frame(bar, style=app.S("Card.TFrame"))
        views.grid(row=0, column=3, sticky="e")
        self.view_tags = {}
        for i, (k, text) in enumerate((("page", "One page"), ("spread", "Spread"))):
            tg = shell.Tag(views, text, teal=k == "page", command=lambda k=k: self.set_view(k == "spread"),
                           bg=C["bg.surface"])
            tg.grid(row=0, column=i, padx=(0 if i == 0 else 4, 0))
            self.view_tags[k] = tg

        def fit_bar(_e=None):
            """(2.3.1) One page / Spread under the arrows when the row is too narrow for all of it (longer words in
            some languages squeezed "Page 3 of 13" to a few letters)."""
            try:
                W = bar.winfo_width()
                need = (self.prev.winfo_reqwidth() + self.where.winfo_reqwidth() + 12 + self.next.winfo_reqwidth()
                        + 10 + views.winfo_reqwidth())
                two = W > 1 and need > W
                if two != (int(views.grid_info().get("row", 0)) == 1):
                    if two:
                        views.grid_configure(row=1, column=0, columnspan=4, sticky="e", pady=(4, 0))
                    else:
                        views.grid_configure(row=0, column=3, columnspan=1, sticky="e", pady=0)
            except (tk.TclError, ValueError):
                pass
        self._fit_bar = fit_bar
        bar.bind("<Configure>", fit_bar, add="+")
        for w_ in (self.canvas,):
            w_.bind("<Left>", lambda e: self.step_page(-1))
            w_.bind("<Right>", lambda e: self.step_page(1))
        self._bar()

    def _fit_h(self, height):
        """As PagePanel's, but the page may get smaller (to 140 px): on a short screen (1366 x 768) the arrows, One
        page / Spread and Update preview stay in view under it."""
        try:
            other = self.card.body.winfo_reqheight() - int(self.canvas.cget("height"))
            want = max(140, height - 2 * self.card.py - other)
            if abs(int(self.canvas.cget("height")) - want) > 3:
                self.canvas.configure(height=want)
        except tk.TclError:
            pass

    def show(self, kind):
        """A page choice (Chapter opening / Text page / Title page): back to that page of the book."""
        self.at = None
        super().show(kind)

    def set_view(self, spread):
        self.spread = bool(spread)
        for k, tg in self.view_tags.items():
            tg.teal = (k == "spread") == self.spread
            tg.draw()
        self.draw()

    def _index(self):
        """The page shown (from 0) in the last preview, or None when there is no such page there."""
        if self.at is not None:
            return self.at
        return self.app.exact_index(self.kind)

    def step_page(self, d):
        """The arrows: the page before / after (a spread before / after) in the last preview."""
        n = self.app.exact_count()
        if not n:
            return
        cur = self._index()
        cur = 0 if cur is None else cur
        if self.spread:
            left = cur if cur % 2 == 1 else cur - 1              # (page 1 stands alone, then 2-3, 4-5...)
            cur = left + 2 * d if left >= 0 else (1 if d > 0 else 0)
        else:
            cur += d
        self.at = max(0, min(n - 1, cur))
        for tg in self.pick.values():                            # (no longer one of the named pages)
            tg.teal = False
            tg.draw()
        self.draw()

    def _bar(self, idx=None, n=0):
        try:
            on = n > 0 and idx is not None
            for b in (self.prev, self.next):
                b.state(["!disabled"] if on else ["disabled"])
            self.view_tags["spread"].configure(cursor="hand2" if n else "")
            if on and self.spread:
                left = idx if idx % 2 == 1 else idx - 1
                pair = [p + 1 for p in (left, left + 1) if 0 <= p < n]
                text = T("Pages {0}-{1} of {2}").format(pair[0], pair[-1], n) if len(pair) > 1 else \
                    T("Page {0} of {1}").format(pair[0], n)
            elif on:
                text = T("Page {0} of {1}").format(idx + 1, n)
            else:
                text = T("Pages: after a preview")
            self.where.configure(text=text)
            fit = self.__dict__.get("_fit_bar")
            if fit:
                fit()
        except (tk.TclError, AttributeError):
            pass

    def draw(self):
        app = self.app
        n = app.exact_count()
        idx = self._index() if n else None
        if not n or idx is None or not (0 <= idx < n):
            if self.spread and n:
                self.spread = False                 # (no page of the preview to pair: the sample, alone)
                for k, tg in self.view_tags.items():
                    tg.teal = k == "page"
                    tg.draw()
            super().draw()
            self._bar(None, n)
            return
        c, C = self.canvas, th.C
        W, H = c.winfo_width(), c.winfo_height()
        if W < 60 or H < 60:
            return
        s = app.collect()
        if self.spread:
            left = idx if idx % 2 == 1 else idx - 1
            want = [left if left >= 0 else None, left + 1 if left + 1 < n else None]
        else:
            want = [idx]
        imgs, fresh, why = [], True, ""
        for i in want:
            if i is None:
                imgs.append(None)
                continue
            img, fr, wy = app.exact_page_at(i, s)
            imgs.append(img)
            fresh, why = fresh and fr, why or wy
        c.delete("all")
        self._backdrop(c, W, H)
        if c is self.canvas_home and self.zoom is not None:
            self.zoom.draw_soon()                   # (2.4.0) the Bigger view follows the card
        ref = next((im for im in imgs if im is not None), None)
        if ref is None:
            super().draw()
            self._bar(None, n)
            return
        ar = ref.width / ref.height
        pad = 16
        cols = len(imgs)
        h = min(H - 2 * pad - 7, (W - 2 * pad - 7) / (ar * cols))
        w = h * ar
        x0, y0 = (W - w * cols - 7) / 2, (H - h - 7) / 2
        self._photos = []
        from PIL import ImageTk
        for k, im in enumerate(imgs):
            x = x0 + k * w
            if im is None:                          # (the page before page 1: nothing - a book opens on page 1)
                continue
            c.create_rectangle(x + 7, y0 + 7, x + w + 7, y0 + h + 7, fill=th.mix(C["bg.page_edge"],
                                                                                  C["bg.surface_alt"], 0.35), outline="")
            ph = ImageTk.PhotoImage(im.resize((max(1, int(w)), max(1, int(h)))))
            self._photos.append(ph)
            c.create_image(x, y0, anchor="nw", image=ph)
            c.create_rectangle(x, y0, x + w, y0 + h, outline=C["bg.page_edge"])
        if cols == 2:
            c.create_line(x0 + w, y0, x0 + w, y0 + h, fill=C["bg.page_edge"])
        self._photo = self._photos[0] if self._photos else None
        if fresh:
            self.tag.teal = True
            self.tag.set_text("Exact page")
            self.note.configure(text=T("The page as it will print, from your last preview."))
        else:
            self.tag.teal = False
            self.tag.set_text("Out of date")
            self.note.configure(text=T(why) + " " + T("Click Update preview to see your changes."))
        self._bar(idx, n)


class PageZoom:
    """(2.4.0) Bigger view: a side panel's page (sample or exact) in a window of its own that can be made as big as
    the screen - the page grows with the window. It shows exactly what the card shows, drawn by the same code, and
    follows the card (a setting changed, Update preview, another page chosen); the arrows and One page / Spread of
    Page Design's preview work here too."""

    def __init__(self, panel):
        self.panel = panel
        app = panel.app
        C = th.C
        s = shell.scaling(app)
        self._job = None
        self._keep = []
        w = self.w = tk.Toplevel(app)
        try:
            title = str(panel.card.title_lab.cget("text"))
        except (AttributeError, tk.TclError):
            title = T(panel.title)
        w.title(title)
        w.configure(background=C["bg.surface"])
        w.protocol("WM_DELETE_WINDOW", self.close)
        sw, sh = app.winfo_screenwidth(), app.winfo_screenheight()
        try:
            pw, ph = page_size_inches(app.collect())
        except Exception:
            pw, ph = 6.0, 9.0
        H = max(int(420 * s), min(sh - int(120 * s), int(sh * 0.86)))
        cols = 2 if getattr(panel, "spread", False) else 1
        W = max(int(420 * s), min(sw - int(80 * s), int((H - int(110 * s)) * pw / ph * cols) + int(60 * s)))
        x, y = max(0, (sw - W) // 2), max(0, (sh - H) // 2 - int(20 * s))
        w.geometry(f"{W}x{H}+{x}+{y}")
        w.minsize(int(320 * s), int(360 * s))
        bar = tk.Frame(w, background=C["bg.surface"])
        bar.pack(side="top", fill="x", padx=int(14 * s), pady=(int(10 * s), int(6 * s)))
        small = shell.button_style(app, "secondary", C["bg.surface"], small=True)
        ttk.Button(bar, text="Close", style=small, command=self.close).pack(side="right")
        ttk.Button(bar, text="Update preview", style=small, command=app.panel_preview).pack(
            side="right", padx=(0, int(6 * s)))
        if hasattr(panel, "step_page"):
            for txt, d in (("\u203A", 1), ("\u2039", -1)):
                ttk.Button(bar, text=txt, width=3, style=small, command=lambda d=d: self.step(d)).pack(
                    side="right", padx=(0, int(6 * s)))
        self.what = tk.Label(bar, background=C["bg.surface"], foreground=C["text.muted"], font=shell.ui(11),
                             anchor="w", justify="left")
        self.what.pack(side="left", fill="x", expand=True)
        self.what.bind("<Configure>", lambda e: self.what.configure(wraplength=max(100, e.width - 4)), add="+")
        self.canvas = tk.Canvas(w, background=C["bg.surface_alt"], highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True, padx=int(14 * s), pady=(0, int(14 * s)))
        self.canvas.bind("<Configure>", lambda e: self.draw_soon())
        w.bind("<Escape>", lambda e: self.close())
        for key, d in (("<Left>", -1), ("<Right>", 1), ("<Prior>", -1), ("<Next>", 1)):
            w.bind(key, lambda e, d=d: self.step(d))
        w.after(50, self._focus)

    def _focus(self):
        try:
            self.w.focus_force()
        except tk.TclError:
            pass

    def alive(self):
        try:
            return bool(self.w.winfo_exists())
        except tk.TclError:
            return False

    def step(self, d):
        if hasattr(self.panel, "step_page"):
            self.panel.step_page(d)

    def draw_soon(self):
        if not self.alive():
            return
        if self._job is not None:
            try:
                self.w.after_cancel(self._job)
            except (tk.TclError, ValueError):
                pass
        try:
            self._job = self.w.after(40, self.draw)
        except tk.TclError:
            self._job = None

    def draw(self):
        self._job = None
        if not self.alive():
            return
        try:
            self._keep = self.panel.draw_on(self.canvas)
            parts = [str(self.panel.tag.text)]
            try:
                where = str(self.panel.where.cget("text"))
                if where and where != T("Pages: after a preview"):
                    parts.append(where)
            except (AttributeError, tk.TclError):
                pass
            note = str(self.panel.note.cget("text"))
            self.what.configure(text=" \u00B7 ".join(p for p in parts if p) + ("\n" + note if note else ""))
        except tk.TclError:
            pass

    def close(self):
        try:
            self.w.destroy()
        except tk.TclError:
            pass
        if self.panel.zoom is self:
            self.panel.zoom = None


def _wrap_words(text, fnt, first_w, rest_w):
    """Lines of words that fit (the first line may be shorter: indent, drop cap)."""
    lines, cur, room = [], [], first_w
    space = fnt.measure(" ")
    width = 0
    for word in text.split():
        ww = fnt.measure(word)
        if cur and width + space + ww > room:
            lines.append((cur, room))
            cur, width, room = [word], ww, rest_w
        else:
            width = width + (space if cur else 0) + ww
            cur.append(word)
    if cur:
        lines.append((cur, room))
    return lines


def draw_sample_page(c, app, s, kind, x0, y0, w, h, pw, ph):
    """A sample of one book page on a canvas, in proportion: the page size, margins, font size, line spacing,
    indent, alignment, chapter heading and page-number settings, with the book's own words where it has them."""
    import tkinter.font as tkfont
    import bf_pdf                     # (Title Case as the book prints it: "Chapter III", not "Chapter Iii")

    def _bt(*args, **kw):
        # the book's own words are drawn as they are: Tk's create_text would put them through the interface
        # translation (a chapter called "Contents", the number line "Chapter 1"...) in a non-English window;
        # tagged "bookwords" (as the contents preview's are) so they are told apart from the window's own texts
        kw.setdefault("tags", ("bookwords",))
        return c._create("text", args, kw)
    k = h / (ph * 72.0)                                     # canvas pixels per point
    ink = th.C["text.page_ink"]
    fam = s.get("font_family") or th.DISPLAY
    fams = {f.lower() for f in tkfont.families(c)}
    body = fam if fam.lower() in fams else th.DISPLAY
    hf = s.get("heading_font")
    head = hf if hf and hf.lower() in fams else body
    fsize = max(4, float(s.get("body_size") or 11) * k)
    lead = fsize * float(s.get("line_spacing") or 1.3)
    m = {key: float(s.get(key) or 0.75) * 72 * k for key in ("margin_top", "margin_bottom", "margin_inner", "margin_outer")}
    left, right = x0 + m["margin_inner"], x0 + w - m["margin_outer"]      # a right-hand page: the spine is on the left
    top, bottom = y0 + m["margin_top"], y0 + h - m["margin_bottom"]
    tw = max(20, right - left)

    def font(size, style="", fam_=None):           # (2.2.0: made once, and the widths of its words remembered)
        return shell.measured_font(c, family=fam_ or body, size=-max(4, int(round(size))),
                                   weight="bold" if "b" in style else "normal",
                                   slant="italic" if "i" in style else "roman")

    def anchor_for(align):
        a = (align or "Centered")[0]
        return {"L": ("w", left), "R": ("e", right)}.get(a, ("center", (left + right) / 2))

    book = app.book
    chs = [ch for ch in (book.chapters if book is not None else []) if ch.include and ch.level == 1]
    if kind in ("title", "contents") and book is not None and s.get("title_page" if kind == "title" else "toc") and \
            bf_design.in_use(book, kind) is not None:
        _bt((x0 + x0 + w) / 2, y0 + h / 2, text=T("Designed in the page designer (Book Structure). Preview book "
                                                  "shows it as it prints."), fill=ink, font=font(9, "i"),
            width=w * 0.8, justify="center")
        return
    if kind == "title":
        if not s.get("title_page"):
            _bt((x0 + x0 + w) / 2, y0 + h / 2, text=T("Title page is off (Book Structure)"), fill=ink,
                          font=font(9, "i"), width=w * 0.8, justify="center")
            return
        title = s.get("title") or (book.title if book is not None else "") or T("Your book's title")
        size = float(s.get("tp_title_size") or 0) or max(18.0, float(s.get("title_size") or 24) * 1.25)
        an, ax = anchor_for(s.get("tp_align"))
        y = top + (bottom - top) * float(s.get("tp_pos") or 20) / 100.0
        tf = font(size * k, "b" if s.get("heading_bold", True) else "", head)
        j = {"w": "left", "e": "right"}.get(an, "center")
        it = _bt(ax, y, text=title, font=tf, fill=ink, anchor="n" + (an if an != "center" else ""),
                           width=tw, justify=j)
        y = c.bbox(it)[3] + 14 * k
        for txt, st, sz in ((s.get("subtitle"), "i", 15), (s.get("author") or (book.author if book is not None else ""),
                                                           "", 14), (s.get("credit"), "i", 11)):
            if txt:
                it = _bt(ax, y + 10 * k, text=txt, font=font(sz * k, st), fill=ink, width=tw, justify=j,
                                   anchor="n" + (an if an != "center" else ""))
                y = c.bbox(it)[3] + 8 * k
        if s.get("bookplate") == "On title page" and s.get("bookplate_text"):
            _bt((left + right) / 2, bottom - 20 * k, text=s["bookplate_text"], font=font(10 * k, "i"),
                          fill=ink, width=tw, justify="center")
        return
    if kind == "contents":
        if not s.get("toc"):
            _bt((x0 + x0 + w) / 2, y0 + h / 2, text=T("the contents page is off (Book Structure)"),
                          fill=ink, font=font(9, "i"), width=w * 0.8, justify="center")
            return
        y = top + 18 * k
        tt = s.get("toc_title") or "CONTENTS"
        it = _bt((left + right) / 2, y, text=tt, anchor="n", fill=ink,
                           font=font(float(s.get("title_size") or 20) * k * 0.9, "b" if s.get("heading_bold", True) else
                                     "", head), width=tw, justify="center")
        y = c.bbox(it)[3] + 24 * k

        def pt(key):                                # (the contents' own sizes, 0 = automatic)
            try:
                v = float(s.get(key) or 0)
            except (TypeError, ValueError):
                return 0.0
            return v if v == v and v > 0 else 0.0
        esize = max(4, pt("toc_entry_size") * k) if pt("toc_entry_size") else fsize
        ef = font(esize)
        nf = font(max(4, pt("toc_num_size") * k)) if pt("toc_num_size") else ef
        labels = getattr(app, "toc_labels", {}) or {}
        names = chs or [None] * 6
        step = lead * esize / fsize * {"Compact": 1.1, "Roomy": 1.9}.get((s.get("toc_spacing") or "").split(" ")[0],
                                                                         1.45)
        step = max(step, pt("toc_num_size") * k + esize * 0.25)
        for n, ch in enumerate(names, 1):
            if y + lead > bottom - 20 * k:
                break
            t = ch.display() if ch is not None else T("Chapter title")
            case = s.get("toc_case")
            t = t.upper() if case == "UPPERCASE" else (bf_pdf.title_case(t) if case == "Title Case" else t)
            # (book text, not interface text: the contents page says "Chapter" whatever the window's language,
            #  as bf_pdf writes it - UPPERCASE follows the contents case)
            word = "CHAPTER" if case == "UPPERCASE" else "Chapter"
            pre = {"Number (1.)": f"{n}. ", "Chapter N:": f"{word} {n}: "}.get(s.get("toc_numbers"), "")
            num = str(labels.get(ch.uid, "")) if ch is not None else ""
            _bt(left, y, text=pre + t, anchor="nw", font=ef, fill=ink, width=tw * 0.82)
            if num:                                 # (on the entry's baseline, whatever its size)
                _bt(right, y + ef.metrics("ascent") - nf.metrics("ascent"), text=num, anchor="ne", font=nf, fill=ink)
            if s.get("toc_dots"):
                tx = left + ef.measure(pre + t) + 4
                if tx < right - 30:
                    c.create_line(tx, y + esize * 0.85, right - nf.measure(num or "00") - 4, y + esize * 0.85,
                                  fill=ink, dash=(1, 3))
            y += step
        return
    # a chapter's first page - or (Page Design, kind "body") a later page of its text: no heading, the running
    # header when it is on, the page number wherever it prints
    body_page = kind == "body"
    ch = chs[0] if chs else None
    pdes = bf_design.page_designs(book) if book is not None else None       # (2.5.0) designed odd / even pages
    cdes = bf_design.chapter_design(book) if book is not None and s.get("chapter_start") != "Continuous" else None
    if body_page:
        y = top
        if s.get("running_heads") and pdes is None:
            rh = ch.display() if ch is not None else T("Chapter title")      # (a right-hand page: the chapter)
            _bt((left + right) / 2, y0 + m["margin_top"] * 0.45, text=rh[:70], anchor="center", fill=ink,
                font=font(fsize * 0.85, "i"), width=tw, justify="center")
    elif cdes is not None:                   # (2.5.0) a designed chapter page: its text starts at its line
        y = y0 + bf_design.num(cdes.get("text_top"), 0, 1, bf_design.TEXT_TOP_STANDARD) * h
    else:
        y = top + float(s.get("chapter_sink") or 0) * 72 * k + 24 * k
        an, ax = anchor_for(s.get("ch_align"))
        j = {"w": "left", "e": "right"}.get(an, "center")
        anc = "n" + (an if an != "center" else "")
        lab = s.get("chapter_label") or "None"
        # the number line exactly as the typesetter writes it (in the book's language, never the window's)
        import bf_core
        import bf_pdf
        lab_txt = bf_pdf.auto_label(lab, 1, bf_core.label_language(s)) if lab != "None" else ""
        if lab_txt:
            it = _bt(ax, y, text=lab_txt, anchor=anc, fill=ink, font=font(10.5 * k, "", head), width=tw, justify=j)
            y = c.bbox(it)[3] + 8 * k
        title = ch.display() if ch is not None else T("Chapter title")
        case = s.get("title_case")
        title = title.upper() if case == "UPPERCASE" else (bf_pdf.title_case(title) if case == "Title Case" else title)
        it = _bt(ax, y, text=title, anchor=anc, fill=ink, justify=j, width=tw,
                 font=font(float(s.get("title_size") or 22) * k, "b" if s.get("heading_bold", True) else "", head))
        y = c.bbox(it)[3] + 10 * k
        if s.get("ornament"):
            cx = (left + right) / 2 if an == "center" else (left + 30 * k if an == "w" else right - 30 * k)
            orn, r = th.C["page.ornament"], 4 * k
            c.create_polygon(cx, y + 6 * k - r, cx + r, y + 6 * k, cx, y + 6 * k + r, cx - r, y + 6 * k, fill=orn,
                             outline="")
            c.create_line(cx - 50 * k, y + 6 * k, cx - 12 * k, y + 6 * k, fill=orn)
            c.create_line(cx + 12 * k, y + 6 * k, cx + 50 * k, y + 6 * k, fill=orn)
            y += 20 * k
        y += 22 * k
    paras = []
    if ch is not None:
        for b in ch.blocks:
            if b.kind in ("para", "quote") and plain(b.text).strip():
                paras.append(plain(b.text))
            if len(paras) >= (14 if body_page else 8):
                break
        if body_page and len(paras) > 3:
            paras = paras[3:]                       # (later words of the chapter)
    if not paras:
        paras = [T("Your book's text will appear here, set in the font, size and line spacing you choose. Pick a "
                   "source on the Import Book step to see your own pages here.")] * 3
    bf = font(fsize)
    indent = float(s.get("indent") or 0) * 72 * k
    justified = s.get("align", "Justified") == "Justified"
    space = bf.measure(" ")
    para_gap = float(s.get("para_space") or 0) * k
    num_lines_bottom = bottom - (lead if s.get("pn_position", "").startswith("Bottom") else 0)
    for pi, text in enumerate(paras):
        first_indent = indent if (pi > 0 or s.get("first_para_indent") or body_page) else 0
        cap_lines, cap_w = 0, 0
        if pi == 0 and s.get("drop_cap") and text and not body_page:
            cap_lines = int(s.get("drop_cap_lines") or 3)
            cf = font(lead * cap_lines * 0.95, "", head)
            _bt(left, y - lead * 0.15, text=text[0], anchor="nw", font=cf, fill=ink)
            cap_w = cf.measure(text[0]) + 3 * k
            text = text[1:]
            first_indent = 0
        lines = []
        words = text.split()
        n = 0
        while words and len(lines) < 200:
            room = tw - (cap_w if n < cap_lines else 0) - (first_indent if n == 0 else 0)
            cur, wsum = [], 0
            while words:
                ww = bf.measure(words[0])
                if cur and wsum + space * len(cur) + ww > room:
                    break
                cur.append(words.pop(0))
                wsum += ww
            lines.append((cur, room, wsum, (cap_w if n < cap_lines else 0) + (first_indent if n == 0 else 0)))
            n += 1
        for li, (ws, room, wsum, off) in enumerate(lines):
            if y + lead > num_lines_bottom:
                break
            last = li == len(lines) - 1
            gap = (room - wsum) / (len(ws) - 1) if justified and not last and len(ws) > 1 else space
            x = left + off
            for wd in ws:
                _bt(x, y, text=wd, anchor="nw", font=bf, fill=ink)
                x += bf.measure(wd) + gap
            y += lead
        y += para_gap
        if y + lead > num_lines_bottom:
            break
    pos = s.get("pn_position") or "Bottom center"
    if cdes is not None and not body_page:   # (2.5.0) the chapter design's items, with the chapter's words
        title = ch.title if ch is not None else T("Chapter title")
        _sketch_design(c, _bt, font, cdes, None, x0, y0, w, h, k, ink, "1", title[:70], book,
                       {"chapter_label": (ch.label if ch is not None else "") or "", "chapter_title": title,
                        "chapter_subtitle": "", "chapter_number": "1"})
        return
    if pdes is not None:                     # (2.5.0) the odd page design's items, sketched where they print
        _sketch_design(c, _bt, font, pdes[0], set() if body_page else {"openers"}, x0, y0, w, h, k, ink,
                       "3" if body_page else "1", (ch.display() if ch is not None else T("Chapter title"))[:70], book)
        return
    if pos != "None" and (body_page or not s.get("pn_hide_openers")):
        num = "3" if body_page else "1"
        nf = font(fsize * 0.9)
        if pos.startswith("Top"):
            py = y0 + m["margin_top"] * 0.5
        elif pos.startswith("Middle"):
            py = y0 + h / 2
        else:
            py = y0 + h - m["margin_bottom"] * 0.5
        if "left" in pos:
            px_, anc2 = left, "w"
        elif "right" in pos or "outside" in pos:
            px_, anc2 = right, "e"
        else:
            px_, anc2 = (left + right) / 2, "center"
        _bt(px_, py, text=num, anchor=anc2, font=nf, fill=ink)


def _sketch_design(c, _bt, font, design, kinds, x0, y0, w, h, k, ink, number, chapter, book, more=None):
    """(2.5.0) A page design's items on the sample page sketch: the number and text boxes as words where they print
    (in proportion: k = pixels per point), lines and boxes as lines, pictures as grey boxes. Preview book shows the
    exact page."""
    fields = dict(bf_design.fields_of(book), chapter=chapter, part="", page=number, **(more or {}))
    for it in design.get("items") or []:
        if kinds is not None and not bf_design.shows_here(it, kinds):
            continue
        bx, by = x0 + bf_design.num(it.get("x"), -1, 2, 0) * w, y0 + bf_design.num(it.get("y"), -1, 2, 0) * h
        bw, bh = bf_design.num(it.get("w"), -2, 3, 0) * w, bf_design.num(it.get("h"), -2, 3, 0) * h
        kind = it.get("kind")
        if kind in ("number", "text"):
            size = bf_design.num(it.get("size"), bf_design.MIN_SIZE, bf_design.MAX_SIZE, 10.0)
            style = ("b" if it.get("bold") else "") + ("i" if it.get("italic") else "")
            if kind == "number":
                text = str(it.get("before") or "") + number + str(it.get("after") or "")
                yy = by + bh / 2
            else:
                text = bf_design.fill_fields(it.get("text", ""), fields)
                yy = by + (bh / 2 if it.get("valign") == "middle" else (bh if it.get("valign") == "bottom" else 0))
            al = it.get("align")
            anc = {"left": "w", "right": "e"}.get(al, "center")
            xx = bx if al == "left" else (bx + bw if al == "right" else bx + bw / 2)
            if kind == "text":
                anc = {"w": "nw", "e": "ne", "center": "n"}[anc] if it.get("valign", "top") == "top" else \
                    ({"w": "sw", "e": "se", "center": "s"}[anc] if it.get("valign") == "bottom" else anc)
            col = bf_design.color(it.get("color"))
            _bt(xx, yy, text=text, anchor=anc, font=font(max(4.0, size * k), style),
                fill=col.hexval().replace("0x", "#") if col is not None else ink, width=max(10, abs(bw)))
        elif kind == "line":
            c.create_line(bx, by, bx + bw, by + bh, fill=ink)
        elif kind == "box":
            c.create_rectangle(bx, by, bx + bw, by + bh, outline=ink)
        elif kind == "picture":
            c.create_rectangle(bx, by, bx + bw, by + bh, outline=ink, fill="#C8C8C8", stipple="gray25")


# the names run_build and bf_impose.impose give the files (kept here only to say which are there already)
_OUT_NAMES = {"fmt_pdf": " - Print.pdf", "fmt_cover": " - Cover.pdf", "fmt_epub": ".epub", "fmt_docx": ".docx",
              "fmt_html": ".html", "fmt_txt": ".txt", "imposed": " - Imposed for binding", "pdf": ".pdf",
              "fronts": " - fronts (print first).pdf", "backs": " - backs (print second).pdf",
              "sigdir": "Signatures", "sig": " - signature ", "notes": "READ ME - printing notes.txt",
              "sigmode": "Signature files", "aggmode": "Aggregated"}


class _SubSection:
    """A part of a card that opens and closes (Print & Export's "More binding options", "More printer options"): a
    line, its title and a Show / Hide button, a sentence, and its controls (.content). It follows Guided /
    Advanced mode as the cards that open and close do (set_open)."""

    def __init__(self, app, parent, row, title, desc, opened):
        C = th.C
        s = shell.scaling(app)
        self.opened = opened
        f = self.head = ttk.Frame(parent, style=app.S("Card.TFrame"))
        f.grid(row=row, column=0, columnspan=2, sticky="we", pady=(int(10 * s), 0))
        f.columnconfigure(0, weight=1)
        tk.Frame(f, background=C["border.subtle"], height=1).grid(row=0, column=0, columnspan=3, sticky="we",
                                                                  pady=(0, int(10 * s)))
        self.title_lab = ttk.Label(f, text=title, style=app.S("CardStrong.TLabel"))
        self.title_lab.grid(row=1, column=0, sticky="w")
        self.title_lab.bind("<Button-1>", lambda e: self.toggle())
        self.btn = shell.Tag(f, self.OPEN if opened else self.CLOSED, command=self.toggle)
        self.btn.grid(row=1, column=1, sticky="e")
        if desc:
            d = ttk.Label(f, text=desc, style=app.S("CardHint.TLabel"), justify="left")
            d.grid(row=2, column=0, columnspan=3, sticky="we", pady=(2, 0))
            app.wrap_to_width(d)
        self.content = ttk.Frame(f, style=app.S("Card.TFrame"))
        self.content.grid(row=3, column=0, columnspan=3, sticky="we", pady=(int(8 * s), 0))
        self.content.columnconfigure(1, weight=1)
        if not opened:
            self.content.grid_remove()

    OPEN, CLOSED = N_("Hide ⌃"), N_("Show ⌄")

    def set_open(self, opened):
        if opened == self.opened:
            return
        self.opened = opened
        (self.content.grid if opened else self.content.grid_remove)()
        self.btn.set_text(self.OPEN if opened else self.CLOSED)
        cb = getattr(self, "on_toggle", None)          # (the "changed" badge, shown only while closed)
        if cb:
            cb()

    def toggle(self):
        self.set_open(not self.opened)


def sheet_side_labels(st):
    """The two sides of a printer sheet, as the printing files name them."""
    if st["duplex"]:
        return T("First side"), T("Second side")
    return T("Front (fronts file)"), T("Back (backs file)")


def draw_sheet_sides(c, info, sides, sheet, labels, max_h=260):
    """Both sides of one printer sheet (sheet: in printing order, from 0) exactly as the imposition engine places
    the pages (bf_impose.plan_imposition): each page's space, its page number turned as the page is printed (upside
    down where it prints upside down), the blank spaces, and - folded layouts - the folds (every line between the
    spaces is folded). Nothing here works out a position of its own."""
    C = th.C
    W = c.winfo_width()
    if W < 60:
        return
    c.delete("all")
    SW, SH = info["sheet"]
    pair = sides[2 * sheet: 2 * sheet + 2]
    gap = 14
    box_w = (W - 10 - gap) / 2
    k = min(box_w / SW, (max_h - 34) / SH)
    c.configure(height=int(SH * k + 34))
    fold = info.get("fold")
    for si, side in enumerate(pair):
        x0 = 5 + si * (box_w + gap) + (box_w - SW * k) / 2
        y0 = 6
        c.create_rectangle(x0 + 3, y0 + 3, x0 + SW * k + 3, y0 + SH * k + 3,
                           fill=th.mix(C["bg.page_edge"], C["bg.surface"], 0.4), outline="")
        c.create_rectangle(x0, y0, x0 + SW * k, y0 + SH * k, fill=C["bg.page"], outline=C["bg.page_edge"])

        def label(cx, cy, w, h, text, ang):
            size = max(7, min(22, int(min(w, h) * k / 4)))
            c.create_text(cx, cy, text=text, fill=C["text.page_ink"], font=(th.DISPLAY, size, "bold"),
                          angle=ang % 360)

        if fold:
            cw, ch = info["cell"]
            for it in side["items"]:
                rx0, ry0 = x0 + it["c"] * cw * k, y0 + it["r"] * ch * k
                blank = it["ref"][0] != "p"
                c.create_rectangle(rx0 + 1, ry0 + 1, rx0 + cw * k - 1, ry0 + ch * k - 1, outline=C["page.cell"],
                                   fill=th.mix(C["bg.page_edge"], C["bg.page"], 0.35) if blank else "")
                if blank:
                    if cw * k > 34 and ch * k > 20:
                        c.create_text(rx0 + cw * k / 2, ry0 + ch * k / 2, text=T("blank"), fill=C["page.muted"],
                                      font=shell.ui(9), angle=it["rot"] % 360)
                else:
                    label(rx0 + cw * k / 2, ry0 + ch * k / 2, cw, ch, str(it["ref"][1] + 1), it["geo"].ang)
            rows, cols = (int(round(SH / ch)), int(round(SW / cw)))
            for i in range(1, cols):
                c.create_line(x0 + i * cw * k, y0, x0 + i * cw * k, y0 + SH * k, fill=C["page.accent"], dash=(3, 3))
            for i in range(1, rows):
                c.create_line(x0, y0 + i * ch * k, x0 + SW * k, y0 + i * ch * k, fill=C["page.accent"], dash=(3, 3))
        else:
            for (x, y, w, h, _b, _it) in side["rects"]:
                c.create_rectangle(x0 + x * k + 1, y0 + (SH - y - h) * k + 1, x0 + (x + w) * k - 1,
                                   y0 + (SH - y) * k - 1, outline=C["page.cell"],
                                   fill=th.mix(C["bg.page_edge"], C["bg.page"], 0.35))
            for idx, pl in side["places"]:
                x, y, w, h = pl.cell
                c.create_rectangle(x0 + x * k + 1, y0 + (SH - y - h) * k + 1, x0 + (x + w) * k - 1,
                                   y0 + (SH - y) * k - 1, outline=C["page.cell"], fill=C["bg.page"])
                label(x0 + (x + w / 2) * k, y0 + (SH - y - h / 2) * k, w, h, str(idx + 1), pl.ang)
        c.create_text(x0 + SW * k / 2, y0 + SH * k + 14, text=labels[si] if si < len(labels) else "",
                      fill=C["text.muted"], font=shell.ui(10.5))


class PrintSummary:
    """Print & Export's preview of the printer sheets and the checks before generating. Two are made: one in the
    side column, one at the end of the page for a window too narrow for the side column (only the one in view is
    filled in). Everything shown comes from App._print_state: the settings, the book read, the last preview's page
    count and the imposition engine's plan - a count that isn't known yet says so."""

    ROWS = (("source", N_("Source")), ("chapters", N_("Chapters to print")), ("pages", N_("Book pages")),
            ("files", N_("Files to make")), ("binding", N_("Binding")), ("sheets", N_("Printer sheets")),
            ("printing", N_("Printing")), ("spine", N_("Cover spine")), ("folder", N_("Saved in")))

    def __init__(self, app, parent, row, side=True):
        C = th.C
        s = shell.scaling(app)
        self.app, self.side, self.at, self.st, self.shown = app, side, 0, None, side
        grid = {"row": row, "column": 0} if side else {"row": row, "column": 0, "columnspan": 2}
        g = app.group(parent, "Print preview", icon="eye", tag=" ", tight=False, cols=1, **grid)
        self.card = g.card
        self.desc = ttk.Label(g, style=app.S("CardHint.TLabel"), justify="left")
        self.desc.grid(row=0, column=0, sticky="we", pady=(0, 8))
        app.wrap_to_width(self.desc)
        self.canvas = tk.Canvas(g, height=150, highlightthickness=0, background=C["bg.surface"], width=200)
        self.canvas.grid(row=1, column=0, sticky="we")
        self.canvas.bind("<Configure>", lambda e: self.draw())
        bar = ttk.Frame(g, style=app.S("Card.TFrame"))
        bar.grid(row=2, column=0, sticky="we", pady=(6, 0))
        bar.columnconfigure(1, weight=1)
        self.bar = bar
        self.prev = ttk.Button(bar, style="Tool.TButton", command=lambda: self.step(-1), width=2,
                               image=shell.icon("back", int(14 * s), C["text.muted"]))
        self.prev.grid(row=0, column=0, sticky="w")
        shell.Tip(self.prev, lambda: T("Previous sheet"))
        self.where = ttk.Label(bar, style=app.S("CardHint.TLabel"), anchor="center")
        self.where.grid(row=0, column=1, sticky="we", padx=6)
        self.next = ttk.Button(bar, style="Tool.TButton", command=lambda: self.step(1), width=2,
                               image=shell.icon("arrow", int(14 * s), C["text.muted"]))
        self.next.grid(row=0, column=2, sticky="e")
        shell.Tip(self.next, lambda: T("Next sheet"))
        self.note = ttk.Label(g, style=app.S("CardHint.TLabel"), justify="left")
        self.note.grid(row=3, column=0, sticky="we", pady=(4, 0))
        app.wrap_to_width(self.note)
        hint = ttk.Label(g, text="Open the full preview, made with your current settings:",
                         style=app.S("CardHint.TLabel"), justify="left")
        hint.grid(row=4, column=0, sticky="we", pady=(10, 4))
        app.wrap_to_width(hint)
        btns = tk.Frame(g, background=C["bg.surface"], height=int(30 * s))
        btns.grid(row=5, column=0, sticky="we")
        btns.grid_propagate(False)
        flow = []
        for view, text, ic in ((None, "Book pages", "book"), ("sheets", "Printing sheets", "layers"),
                               ("cover", "Cover", "file")):
            bt = ttk.Button(btns, text=text, style=shell.button_style(app, "secondary", C["bg.surface"], small=True),
                            image=shell.icon(ic, int(13 * s), C["text.muted"]), compound="left",
                            command=lambda v=view: app.preview_book(view=v))
            flow.append(bt)
            app.job_buttons.append(bt)
        btns.bind("<Configure>", lambda e: app._flow_chips(btns, flow, e.width), add="+")   # (a second line if need be)
        v = app.group(parent, "Ready to generate", icon="check", tight=False, cols=1,
                      **dict(grid, row=row + 1))
        self.vcard = v.card
        self.rows = {k: app.summary_row(v, i, txt, last=i == len(self.ROWS) - 1)
                     for i, (k, txt) in enumerate(self.ROWS)}
        self.status = app.notice(v, "", "", row=len(self.ROWS), column=0, columnspan=2, pady=(10, 0))
        self.warn_box = ttk.Frame(v, style=app.S("Card.TFrame"))
        self.warn_box.grid(row=len(self.ROWS) + 1, column=0, columnspan=2, sticky="we")
        self.warn_box.columnconfigure(0, weight=1)
        self._warns = None
        self.gen = None
        if side:
            self.gen = ttk.Button(parent, text="Generate printing files",
                                  style=shell.button_style(app, "primary", C["bg.app"]),
                                  image=shell.icon("printer", int(17 * s), C["text.on_button"]), compound="left",
                                  command=app.build)
            self.gen.grid(row=row + 2, column=0, sticky="we", pady=(0, 14))
            app.job_buttons.append(self.gen)
        if not side:
            self.show(False)

    def show(self, on):
        """The copy at the end of the page: shown only while the side column is hidden."""
        self.shown = on
        for w in (self.card, self.vcard):
            (w.grid if on else w.grid_remove)()
        if on and self.st is not None:
            self.update(self.st)

    def step(self, d):
        self.at += d
        self.draw()

    def update(self, st):
        self.st = st
        if not self.shown:
            return
        app = self.app
        vals = app._summary_values(st)
        for k, lab in self.rows.items():
            lab.configure(text=vals[k])
        s = st["s"]
        if st["problem"]:
            self.status.title.configure(text=T("⚠ Check a setting"))
            self.status.text.configure(text=T(st["problem"]).split("\n\n")[0])
        elif st["book"] is None:
            self.status.title.configure(text=T("Almost ready"))
            self.status.text.configure(text=T("The source is read when you preview or generate the files."))
        else:
            self.status.title.configure(text=T("✓ Ready for output"))
            self.status.text.configure(text=T("No blocking problems found in your settings."))
        warns = app._summary_warnings(st)
        if warns != self._warns:
            self._warns = warns
            for w in self.warn_box.winfo_children():
                w.destroy()
            for i, (title, text) in enumerate(warns):
                app.notice(self.warn_box, title, text, kind="warn", row=i, column=0, pady=(8, 0))
        if s.get("fmt_impose") and st["info"]:
            info = st["info"]
            short = dict((v, n) for v, n, _s in app.LAYOUT_TILES).get(info["layout"])
            self.card.tag.set_text(T(short) + " · " + (T("two-sided") if st["duplex"] else T("one-sided"))
                                   if short else T("Small layout"))
        else:
            self.card.tag.set_text("Reading order")
        self.draw()

    def draw(self):
        st = self.st
        if st is None or not self.shown:
            return
        c = self.canvas
        C = th.C
        s = st["s"]
        W = c.winfo_width()
        if W < 60:
            return
        if not s.get("fmt_impose") or not st["info"]:
            c.delete("all")
            c.configure(height=60)
            text = T("Imposed PDF for binding isn't ticked: the pages print in reading order.") \
                if not s.get("fmt_impose") else "⚠ " + T(st["imp_error"]) if st["imp_error"] else \
                T("Preview the book to see its printing sheets.")
            c.create_text(W / 2, 30, text=text, fill=C["text.muted"] if not st["imp_error"] else C["state.warning"],
                          font=shell.ui(11.5), width=W - 20, justify="center")
            self.desc.configure(text="")
            self.bar.grid_remove()
            self.note.configure(text="")
            return
        self.bar.grid()
        info, sides = st["info"], st["sides"]
        total = (len(sides) + 1) // 2
        self.at = max(0, min(self.at, total - 1))
        draw_sheet_sides(c, info, sides, self.at, sheet_side_labels(st))
        self.prev.configure(state="normal" if self.at > 0 else "disabled")
        self.next.configure(state="normal" if self.at < total - 1 else "disabled")
        first = sides[2 * self.at]
        where = T(f"Sheet {self.at + 1} of {total}")
        if info.get("signatures"):
            where += " · " + T(f"signature {first['sig'] + 1} of {info['signatures']}")
        self.where.configure(text=where)
        if st["example"]:
            self.desc.configure(text=T("An example: a 32-page book with your settings. Preview your book to see its "
                                       "own sheets."))
        else:
            self.desc.configure(text=T(f"Your {st['pages']} pages on the printer sheets, in printing order.") +
                                ("" if st["fresh"] else " " + T("(Counted in your last preview: settings changed "
                                                                "since.)")))
        note = ""
        if info.get("signatures"):
            nsh = info["plan"][first["sig"]]
            sh = first["sheet"]
            if nsh > 1 and sh == nsh - 1:
                note = T("The innermost sheet of its signature: it prints first and goes in the middle.")
            elif nsh > 1 and sh == 0:
                note = T("The outermost sheet of its signature: it prints last and goes outside.")
            elif nsh > 1:
                note = T(f"Sheet {nsh - sh} of {nsh} in its signature, counted from the middle.")
            else:
                note = T("Each folded sheet is a signature of its own.")
        if any(abs(pl.ang) % 360 == 180 for side in sides[2 * self.at: 2 * self.at + 2] for _i, pl in side["places"]):
            note += (" " if note else "") + T("Numbers upside down print upside down: folding brings those pages "
                                              "the right way up.")
        self.note.configure(text=note)


class App(tk.Tk):
    # Every edit to the book marks it unsaved; book_rev counts those edits, so views of the typeset pages
    # (the page placement window) know when to set the pages again.
    @property
    def unsaved(self):
        return self.__dict__.get("_unsaved", False)

    @unsaved.setter
    def unsaved(self, value):
        self.__dict__["_unsaved"] = value
        if value:
            self.__dict__["book_rev"] = self.__dict__.get("book_rev", 0) + 1
            if "vars" in self.__dict__:
                self._setting_changed()        # an open preview may not show this edit yet

    def __init__(self):
        bf_i18n.set_language(bf_i18n.read_pref(app_dir()))      # the interface language (a preference, BF-002)
        bf_i18n.install_tk_hooks()          # every widget, menu, dialog and title text goes through T
        super().__init__()
        self.title(f"{APP_NAME} {APP_VERSION} (build {BUILD_DATE}) \u2014 one-click book maker by {APP_AUTHOR}")
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        # (2.2.0) never taller than the screen leaves room for (a 1366 x 768 laptop used to get 760 px, which put the
        # Back / Continue bar under the taskbar); BookForge then reopens at the size it was closed at
        self.geometry(f"{min(1600, max(min(1100, sw - 40), sw - 80))}x{min(940, max(min(560, sh - 80), sh - 120))}")
        self.minsize(min(900, sw - 40), min(560, sh - 80))
        try:
            self.iconbitmap(resource("bookforge.ico"))
        except Exception:
            try:                      # macOS / Linux: Tk can't use .ico files directly
                from PIL import Image, ImageTk
                self._icon = ImageTk.PhotoImage(Image.open(resource("bookforge.ico")))
                self.iconphoto(True, self._icon)
            except Exception:
                pass
        if sys.platform == "darwin":
            # Quit from the macOS menu / Cmd+Q / Dock goes through the same "save your edits?" check
            self.createcommand("tk::mac::Quit", self.on_close)
        self.dnd = self._load_dnd()           # files can be dropped on the Import Book step (UI Phase 3)
        self.dark = self._saved_dark()
        self.colors_win = None        # the Customize colours window while it is open (2.1.0)
        self.design_win = None        # the page designer while it is open (2.2.0)
        if self.appearance()["mode"] == "custom":
            self.dark = self.appearance()["base"] == "dark"
        if bf_ui_exp_looks.dark(self) is not None:        # (3.0)
            self.dark = bf_ui_exp_looks.dark(self)
        bf_ui_exp_looks.fit_scale(self)
        th.set_mode(self.dark, self._theme_colors())
        th.apply(self)
        self.k = "src"
        self.vars, self.texts = {}, {}
        self.book, self.book_sig, self.busy, self.mode = None, None, False, ""
        self.edited = False
        self.unsaved = False          # edits not yet saved in a project file
        self._preview_target = None   # chapter to show when the next preview opens
        self.autofilled = {}          # title/author values BookForge filled in itself from a source
        self.forge_yours = set()      # (2.5.0) the settings you changed yourself: Forgemaster leaves them as they are
        self._forge_quiet = False     # (set while BookForge or Forgemaster changes a setting itself)
        self.toc_labels = {}          # chapter -> page number on the contents page, from the last preview/build
        self.contents_win = None      # the "Edit contents" window while it is open
        self.update_info = None       # the newer release found by the update check, if any
        self.q = queue.Queue()
        self._cancel = threading.Event()   # Cancel pressed while a preview / build is being made
        self._job = None                   # what the status line shows while one is made (see _job_status)
        self.custom_fonts = []
        self.font_combos = []
        self.fonts = bf_fonts.list_families(installed=False)
        th.tr = T
        self.experience = tk.StringVar(value="guided" if self._ui_prefs().get("experience") == "guided" else "advanced")
        self.project_path, self.exact, self._last_pages = None, None, 0
        self._menu()
        self._restore_window()        # (after the menu: on Windows a menu added later takes its height from the window)
        self._ui()
        bf_i18n.translate_tree(self)
        self.load_settings(os.path.join(app_dir(), "settings.json"), quiet=True, skip_book=True)
        self._remembered = {k: self._raw(k) for k in bf_forge.MARGINS}       # (3.1.0: see _page_as_remembered)
        bf_fonts.set_user_fonts_dir(self.var("fonts_dir").get())
        self.var("dark_mode").set(self.dark)
        self._mode_changed()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.bind("<Configure>", self._window_moved, add="+")
        self._poll_id = self.after(120, self.poll)
        shell.clean_in_window(self)
        # (3.1.0) While a book is being made, everything the window does waits for its turn - up to 5 ms for every label it
        # changes: with a very long book it stood still for many seconds. Shorter turns keep it quick; the book takes no longer.
        sys.setswitchinterval(0.0005)
        self._warm_pages_soon()
        threading.Thread(target=lambda: self.q.put(("fonts", bf_fonts.scan_installed())), daemon=True).start()
        if self.var("check_updates").get() and not os.environ.get("BOOKFORGE_NO_UPDATE_CHECK"):
            self.after(2500, self._startup_update_check)

    # ------------------------------------------------------------ helpers
    def var(self, key):
        if key not in self.vars:
            self.after_idle(lambda k=key: self._watch_var(k))
            d = DEFAULTS[key]
            if isinstance(d, bool):
                v = tk.BooleanVar(value=d)
            elif isinstance(d, int):
                v = tk.IntVar(value=d)
            elif isinstance(d, float):
                v = tk.DoubleVar(value=d)
            else:
                v = tk.StringVar(value=d)
            self.vars[key] = v
            v.trace_add("write", lambda *a: self._setting_changed())
            v.trace_add("write", lambda *a, k=key: self._forge_touch(k))      # (2.5.0) Forgemaster's locks
        return self.vars[key]

    def S(self, name):
        return f"{self.k}.{name}"

    def _trace_once(self, key, fn, tag=""):
        """Run fn() when a setting changes (registered once, although the window is rebuilt for dark mode).
        tag: a second function for the same setting (each tag is registered once too)."""
        done = self.__dict__.setdefault("_traced", set())
        if (key + "|" + tag if tag else key) not in done:
            done.add(key + "|" + tag if tag else key)
            self.var(key).trace_add("write", lambda *a: fn())

    def lab(self, p, r, text, c=0, term=None):
        """A label in column c; term: a bookbinding term (bf_help) - a "?" beside the label explains it. Returns
        the "?" (or None)."""
        if not term:
            ttk.Label(p, text=T(text), style=self.S("Card.TLabel")).grid(row=r, column=c, sticky="w",
                                                                        padx=6, pady=3)
            return None
        f = ttk.Frame(p, style=self.S("Card.TFrame"))
        f.grid(row=r, column=c, sticky="w", padx=6, pady=3)
        ttk.Label(f, text=T(text), style=self.S("Card.TLabel")).pack(side="left")
        btn = bf_help.HelpButton(f, self, term)
        btn.pack(side="left", padx=(5, 0))
        return bf_help.attach(f, term, btn) and btn

    def combo(self, p, r, text, key, values, width=30, cmd=None, term=None):
        btn = self.lab(p, r, text, term=term)
        cb = ttk.Combobox(p, state="readonly", width=width, style=self.S("TCombobox"))
        cb._bf_choices = bf_i18n.Choices(cb, self.var(key), values)   # (shown translated, kept in English)
        cb.grid(row=r, column=1, sticky="we", padx=6, pady=3)
        if cmd:
            cb.bind("<<ComboboxSelected>>", cmd, add="+")
        if term:
            bf_help.attach(cb, term, btn)
        return cb

    @staticmethod
    def _untrace(var, tid):
        try:
            var.trace_remove("write", tid)
        except (tk.TclError, ValueError):
            pass

    def _paper_thickness_state(self):
        """The paper-thickness box (BF-020) can be typed in only when "Custom thickness" is chosen."""
        on = self.var("paper").get() == PAPER_CUSTOM
        for w in getattr(self, "_thickness_widgets", ()):
            try:
                w.configure(state=("readonly" if isinstance(w, ttk.Combobox) else "normal") if on else "disabled")
            except tk.TclError:
                pass

    def spin(self, p, r, text, key, lo, hi, inc, hint="", term=None):
        btn = self.lab(p, r, text, term=term)
        f = ttk.Frame(p, style=self.S("Card.TFrame"))
        f.grid(row=r, column=1, sticky="we" if hint else "w", padx=6, pady=3)
        if term:
            bf_help.attach(f, term, btn)
        ttk.Spinbox(f, textvariable=self.var(key), from_=lo, to=hi, increment=inc,
                    width=8, style=self.S("TSpinbox")).pack(side="left")
        if hint:
            self._hint_beside(f, T(hint))

    def _hint_beside(self, f, text, padx=6):
        """(2.3.1) A hint beside a control that wraps when the row is too narrow for it (it was cut off in some
        languages and on a small screen). The frame should fill its cell."""
        lab = ttk.Label(f, text=text, style=self.S("CardHint.TLabel"), justify="left",
                        wraplength=int(150 * shell.scaling(self)))
        lab.pack(side="left", fill="x", expand=True, padx=padx)
        self.wrap_to_width(lab)
        gone = []

        def room(e=None):              # (3.0: not even room for its longest word: the control alone, not a cut-off word)
            try:
                width = e.width if e is not None else f.winfo_width()
                fnt = shell.measured_font(lab, font=ttk.Style(lab).lookup(str(lab.cget("style")), "font"))
                word = max(fnt.measure(w) for w in str(lab.cget("text")).split() or [""])
                if gone and width <= gone[0] + word:           # (it doesn't come and go for what its going changed)
                    return
                others = sum(w.winfo_reqwidth() for w in f.pack_slaves() if w is not lab)
                fits = width - others - 2 * padx >= word
                if fits and gone:
                    lab.pack(side="left", fill="x", expand=True, padx=padx)
                elif not fits and not gone:
                    lab.pack_forget()
                gone[:] = [] if fits else [width]
            except (tk.TclError, AttributeError):
                pass
        f.bind("<Configure>", room, add="+")
        return lab

    def entry(self, p, r, text, key, width=40, term=None):
        btn = self.lab(p, r, text, term=term)
        e = ttk.Entry(p, textvariable=self.var(key), width=width, style=self.S("TEntry"))
        e.grid(row=r, column=1, sticky="we", padx=6, pady=3)
        if term:
            bf_help.attach(e, term, btn)
        return e

    def check(self, p, r, text, key, c=0, span=2):
        cb = ttk.Checkbutton(p, text=T(text), variable=self.var(key), style=self.S("Card.TCheckbutton"))
        cb.grid(row=r, column=c, columnspan=span, sticky="we", padx=6, pady=2)
        self.wrap_button(cb)            # (2.3.1: wraps instead of being cut off)

    def _raw(self, key):
        """What is typed in a setting's box, as text (a number box may hold something that isn't a number)."""
        try:
            return str(self.tk.globalgetvar(str(self.var(key))))
        except tk.TclError:
            return ""

    def _typed_number(self, key, standard):
        """What is typed in a number box Tk can't read as a number: "1,25" is 1.25 (it was the standard value, without a word);
        an empty box is the standard value; so is anything else, and settings_problem says so."""
        try:
            v = float(re.sub(r"\s", "", self._raw(key)).replace("\u2212", "-").replace(",", "."))
            return type(standard)(v) if math.isfinite(v) and v == type(standard)(v) else standard
        except (ValueError, OverflowError):
            return standard

    def _not_a_number(self):
        """The first number box holding something that isn't a number: its name and what is typed there, or None."""
        for k, d in DEFAULTS.items():
            if isinstance(d, (bool, str, list)) or k in PLACEMENT_BOXES or k.startswith(("blank_pages_", "custom_", "pn_custom_")) \
                    or k in ("paper_thickness", "guillotine_clear", "sheet_w", "sheet_h"):      # (these say so themselves)
                continue
            raw = self._raw(k).strip()
            try:
                ok = not raw or math.isfinite(float(re.sub(r"\s", "", raw).replace("\u2212", "-").replace(",", ".")))
            except ValueError:
                ok = False
            if not ok:
                return f"{T(bf_forge.LABELS.get(k, k))}\n\n" + T(f"\u201c{raw}\u201d isn't a number")
        return None

    def _blank_pages_typed(self, which):
        msg = getattr(self, "blank_msgs", {}).get(which)
        if msg is None:
            return
        try:
            parse_blank_count(self._raw(f"blank_pages_{which}"),
                              "Blank pages at beginning" if which == "start" else "Blank pages at end")
            text, colour = self.blank_hints.get(which, ""), ""          # "" = the hint colour of the theme
        except ValueError as e:
            text, colour = str(e), th.C["state.error"]
        try:
            msg.configure(text=text, foreground=colour)
        except tk.TclError:
            pass

    def _placement_values(self):
        """The page margins and offsets as typed, checked (ValueError with a plain message)."""
        return bf_impose.placement_settings({k: self._raw(k) for k in PLACEMENT_BOXES})

    def _placement_typed(self):
        msg = getattr(self, "placement_msg", None)
        if msg is None:
            return
        try:
            self._placement_values()
            text, colour = PLACEMENT_HINT, ""
        except ValueError as e:
            text, colour = str(e), th.C["state.error"]
        try:
            msg.configure(text=text, foreground=colour)
        except tk.TclError:
            pass

    def open_placement(self):
        """The live page placement view (one window; brought to the front if it's already open)."""
        win = getattr(self, "placement_win", None)
        if win is not None and win.alive():
            win.w.deiconify()
            win.w.lift()
            win.w.focus_force()
            return
        self.placement_win = bf_placement.PlacementWindow(self)

    def _placement_book_changed(self):
        win = getattr(self, "placement_win", None)
        if win is not None and win.alive():
            win.book_changed()

    def _book_switched(self, why, update=True):
        """Another book is open now (a project, a new book or a newly read source): the page placement view
        sets the new pages, and an open preview is marked out of date and - when there is a book - made
        again, so no window keeps showing the previous book."""
        self._placement_book_changed()
        pw = getattr(self, "preview_win", None)
        if pw is not None and pw.alive():
            pw.mark_stale(why)
            if update and self.book is not None:
                self.after(60, self._auto_preview)

    # Settings that don't change what the preview shows (where files go, which other formats are made...)
    PREVIEW_IGNORE = {"out_dir", "open_when_done", "fmt_pdf", "fmt_epub", "fmt_docx", "fmt_html", "fmt_txt",
                      "imp_files", "check_updates", "dark_mode", "sheet_unit", "sheet_w", "sheet_h"}

    def _preview_key(self, s):
        """The settings as the preview sees them (the paper as its size in points, whatever unit it's typed in)."""
        out = {k: v for k, v in s.items() if k not in self.PREVIEW_IGNORE}
        try:
            out["_sheet"] = tuple(round(x, 3) for x in bf_impose.sheet_points(s))
        except Exception:
            out["_sheet"] = (s.get("sheet_w"), s.get("sheet_h"), s.get("sheet_unit"))
        return out

    def _setting_changed(self):
        """A setting was changed: when a preview is open, check (shortly, once typing stops) whether it still
        shows the book as it will print."""
        self._set_n = self.__dict__.get("_set_n", 0) + 1       # (3.0: the live page is made again)
        self._toc_fit_soon()
        self._number_pictures_soon()
        self._custom_position_soon()
        if "panels" in self.__dict__:
            self._panels_soon()
        if getattr(self, "_loading_settings", False):
            return
        pw = getattr(self, "preview_win", None)
        if pw is None or not pw.alive():
            return
        job = getattr(self, "_stale_job", None)
        if job:
            try:
                self.after_cancel(job)
            except (tk.TclError, ValueError):
                pass
        self._stale_job = self.after(500, self._check_preview_current)

    def _toc_fit_soon(self):
        """Work out again (shortly, once typing stops) whether the contents fit on one page."""
        if "toc_fit_label" not in self.__dict__:
            return
        job = self.__dict__.get("_toc_fit_job")
        if job:
            try:
                self.after_cancel(job)
            except (tk.TclError, ValueError):
                pass
        self._toc_fit_job = self.after(400, self.update_toc_fit)

    def update_toc_fit(self):
        """The line under "Fit contents on one page": whether the contents fit on one page (an estimate made
        the way the PDF is made; the preview and the printing notes say what was actually done)."""
        self._toc_fit_job = None
        lab = self.__dict__.get("toc_fit_label")
        if lab is None:
            return
        text = ""
        try:
            s = self.collect()
            if not s.get("toc"):
                text = ""
            elif self.book is None:
                text = ("When the source has been read, this says whether the contents fit on one page." if
                        s.get("toc_one_page") else "")
            elif getattr(self.book, "fixed_pdf", ""):
                text = ""
            else:
                fit = contents_fit_estimate(self.book, s)
                if fit is None:
                    text = ""
                elif not s.get("toc_one_page"):
                    text = (f"The contents take about {fit['pages']} pages." + (
                        " Tick to fit them on one page." if fit["fits"] else
                        " They are too long to fit on one page at a readable size.")) if fit["pages"] > 1 else ""
                elif fit["fits"]:
                    text = (f"The contents fit on one page ({contents_fit_note(fit)})." if fit["step"] else
                            "The contents fit on one page as they are.")
                else:
                    text = "\u26a0 " + contents_fit_note(fit, ahead=True)
        except Exception as e:                         # (an estimate: never in the way of the settings)
            text = f"(Couldn't work out whether the contents fit: {e})"
        try:
            lab.configure(text=text)
        except tk.TclError:
            pass

    def _check_preview_current(self):
        """Mark an open preview "Out of date" when the settings changed after it was made, so a font (or any
        other) change never looks as if it did nothing."""
        self._stale_job = None
        pw = getattr(self, "preview_win", None)
        snap = getattr(self, "_preview_snapshot", None)
        if pw is None or not pw.alive() or pw.result is None or snap is None or self.busy:
            return False
        if self.__dict__.get("book_rev", 0) != getattr(self, "_preview_rev", None):
            what = "The book was changed"
        elif self._preview_key(self.collect()) != self._preview_key(snap):
            what = "Settings were changed"
        else:
            return False
        pw.mark_stale(what + " after this preview was made, so these pages no longer show the book as it will "
                      "print. Click \u201cUpdate preview\u201d (or Preview book) to see your changes.")
        return True

    def _preview_failed(self, why, always=False):
        """A preview couldn't be made: an open preview window must not keep showing older pages as if they were
        the result."""
        pw = getattr(self, "preview_win", None)
        if (always or self.mode == "preview") and pw is not None and pw.alive():
            pw.mark_stale(why)

    def _auto_preview(self):
        pw = getattr(self, "preview_win", None)
        if pw is not None and pw.alive() and not self.busy and self.book is not None:
            self.preview_book()

    def _close_placement(self):
        win = getattr(self, "placement_win", None)
        if win is not None:
            win.close()
        self.placement_win = None

    def settings_problem(self, s):
        """A plain message if a setting can't be used for a preview or build (else None)."""
        typed = self._not_a_number()
        if typed:
            return typed
        for which, label in (("start", "Blank pages at beginning"), ("end", "Blank pages at end")):
            try:
                parse_blank_count(self._raw(f"blank_pages_{which}"), label)
            except ValueError as e:
                return f"{e}\n\n(On the Book Structure step.)"
        try:
            if s.get("page_size") not in PAGE_SIZES or PAGE_SIZES[s["page_size"]] is None:   # custom: as typed
                custom_page_inches(self._raw("custom_w"), self._raw("custom_h"))
            page_size_inches(s)
        except ValueError as e:
            return f"{e}\n\n(Page Design → Book size & pages)"
        if s.get("fmt_impose"):
            try:
                self._placement_values()
            except ValueError as e:
                return f"{e}\n\n(Print & Export → Advanced output settings → Page placement)"
            if s.get("sig_format", "").startswith("Custom") and s.get("imp_layout") not in bf_impose.WACKY:
                try:
                    bf_impose.custom_sizes(s)
                except ValueError as e:
                    return f"{e}\n\n(Print & Export → Binding & imposition)"
            if s.get("guillotine_marks"):                           # (BF-005) the clearance as typed
                try:
                    bf_impose.guillotine_clearance({"guillotine_clear": self._raw("guillotine_clear")})
                except (ValueError, tk.TclError, KeyError) as e:
                    return f"{e}\n\n(Print & Export → Advanced output settings → Folding and cutting marks)"
        if s.get("fmt_cover") and s.get("paper") == PAPER_CUSTOM and not float(s.get("spine_width") or 0) > 0:
            try:                                                    # (BF-020) the thickness as typed
                paper_thickness_in(s, self._raw("paper_thickness"))
            except ValueError as e:
                return f"{e}\n\n(Print & Export → Book cover)"
        designed = self.book is not None and bf_design.page_designs(self.book) is not None
        if s.get("pn_position") == bf_folio.CUSTOM and not designed:   # (BF-003; 2.5.0: not with page designs)
            vals, problem, _W, _H, _m, inside = self.custom_position_state(s)
            if problem:
                return f"{problem}\n\n(Page Design → Page numbers & headers)"
            if inside and not s.get("pn_custom_over_text") and not s.get("pn_custom_wrap"):
                return ("The custom page-number position is inside the text area, so the numbers would print over "
                        "the text. Move it into a margin, or choose how the text meets it under \u201cWhen the "
                        "number is inside the text area\u201d: it goes through the number, or flows around it."
                        "\n\n(Page Design → Page numbers & headers)")
        if s.get("sheet_size") == "Custom" and s.get("fmt_impose"):
            if getattr(self, "_sheet_error", ""):
                return f"The custom printer paper size can't be used yet: {self._sheet_error}\n\n(Print & Export → Printer & paper)"
            try:
                bf_impose.sheet_points(s)
            except ValueError as e:
                return f"{e}\n\n(Print & Export → Printer & paper)"
        return None

    def textbox(self, p, key, height=4, width=50):
        f = ttk.Frame(p, style=self.S("Card.TFrame"))
        t = tk.Text(f, height=height, width=width, wrap="word", font=(th.UI, 10),
                    undo=True, padx=6, pady=4)
        th.style_text(t, self.k)
        sb = ttk.Scrollbar(f, command=t.yview)
        t.configure(yscrollcommand=sb.set)
        t.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.texts[key] = t
        t.bind("<KeyRelease>", lambda e: self._setting_changed(), add="+")
        t.bind("<KeyRelease>", lambda e, k=key: self._forge_touch(k) if e.char or e.keysym in ("BackSpace", "Delete")
               else None, add="+")                                           # (2.5.0) Forgemaster's locks
        return f

    @staticmethod
    def settled_wrap(label, cur, w):
        """(3.0) The width a label should wrap to now: w, unless it keeps going to and fro at one window width. Labels
        side by side can make each other's columns wider and narrower in turn without end (a narrow window and a
        language's long words, or another computer's font), which keeps the window busy: after a few turns the label
        stays at the narrowest width it had, which always fits, until the window's width changes or it has been quiet."""
        now, tw = time.monotonic(), label.winfo_toplevel().winfo_width()
        st = label.__dict__.get("_bf_turns")
        if st is None or st["tw"] != tw or now - st["t"] > 4:
            st = label._bf_turns = {"tw": tw, "up": None, "turns": 0, "low": w}
        st["t"], st["low"] = now, min(st["low"], w, cur or w)
        up = w > cur
        if st["up"] is not None and up != st["up"]:
            st["turns"] += 1
        st["up"] = up
        return st["low"] if st["turns"] > 4 else w

    @staticmethod
    def wrap_to_width(label):
        """Let a hint/message label wrap to the width its column really gets (narrow windows included)."""
        def fit(e=None):
            # (2.4.0) also when Tk calls it with no event (2.3.1: "fit() missing 1 required positional argument")
            try:
                w = max(40, (e.width if e is not None else label.winfo_width()) - 4)
                cur = int(float(str(label.cget("wraplength")) or 0))
            except (tk.TclError, ValueError, AttributeError):
                return
            if cur == w:
                return
            # Two labels side by side can make each other's columns wider and narrower in turn (each new
            # wrapping changes how much room the other gets), which kept the window busy forever (seen after
            # switching light/dark at 1400 x 1000). Going back up to the width just left: keep the narrower
            # wrapping, which always fits.
            if w > cur and getattr(label, "_bf_last_wrap", None) == w:
                return
            w = App.settled_wrap(label, cur, w)
            if w == cur:
                return
            label._bf_last_wrap = cur
            label.configure(wraplength=w)
        label.bind("<Configure>", fit, add="+")
        return label

    @staticmethod
    def wrap_button(btn):
        """(2.3.1) A tick box, choice or button (ttk) whose words go on more lines at the width it gets, instead of
        being cut off - in some languages, or a narrow window. Grid or pack it to fill its cell ("we"). The line
        breaks are put in its words only when they don't fit (no style is changed: changing a ttk style redraws
        every widget of the window, which made changing the colours or the language slow)."""
        import tkinter.font as tkfont
        state = {}

        def width_of(font, text):
            """(2.4.0) The width of a word, measured once (measuring every growing line again on each resize took
            about a quarter of a second when Page Design was opened)."""
            cache = state.setdefault("widths", {})
            if text not in cache:
                cache[text] = font.measure(text)
            return cache[text]

        def lines(font, text, room):
            out, cur, cur_w = [], "", 0
            space = width_of(font, " ")
            for word in text.split(" "):
                ww = width_of(font, word)
                trial_w = cur_w + space + ww if cur else ww
                # (a word's width added to the line's: 2 px kept free for the letters' fitting between words)
                if trial_w + (2 if cur else 0) <= room or not cur:
                    cur, cur_w = ((cur + " " + word) if cur else word), trial_w
                else:
                    out.append(cur)
                    cur, cur_w = word, ww
                while len(cur) > 1 and cur_w > room:                   # (a word longer than the room: Chinese...)
                    lo, hi = 1, len(cur) - 1                           # (the most letters that fit)
                    while lo < hi:
                        mid = (lo + hi + 1) // 2
                        if font.measure(cur[:mid]) <= room:
                            lo = mid
                        else:
                            hi = mid - 1
                    out.append(cur[:lo])
                    cur = cur[lo:]
                    cur_w = font.measure(cur)
            out.append(cur)
            return "\n".join(out)

        def soon(_e=None):
            """(after the layout has settled: the widths a window goes through while it is being laid out are
            skipped)"""
            job = state.pop("job", None)
            if job:
                try:
                    btn.after_cancel(job)
                except tk.TclError:
                    pass
            try:
                state["job"] = btn.after(60, fit)
            except tk.TclError:
                pass

        def fit():
            state.pop("job", None)
            try:
                width = btn.winfo_width()
                if not btn.winfo_viewable():
                    state["w"] = None              # (a step not shown, or being made ready behind the one shown:
                    return                         # its widths aren't the real ones - again when it is shown)
            except tk.TclError:
                return
            if width == state.get("w"):
                return
            state["w"] = width
            try:
                shown = str(btn.cget("text"))
                if shown != state.get("shown"):            # (its words, as set: again if they were changed)
                    state.update(words=shown, shown=shown)
                    state.pop("room", None)
                    state.pop("need", None)
                    state.pop("widths", None)
                words = state["words"]
                if "font" not in state:
                    state.pop("widths", None)
                    st = ttk.Style(btn)
                    state["font"] = tkfont.Font(root=btn, font=st.lookup(str(btn.cget("style")) or btn.winfo_class(),
                                                                        "font") or "TkDefaultFont")
                font = state["font"]
                if "room" not in state:                    # (the box or picture and the padding beside the words)
                    state["room"] = max(0, btn.winfo_reqwidth() - font.measure(words)) + 4 \
                        if "\n" not in shown else state.get("pad", 30)
                    state["pad"] = state["room"]
                room = width - state["room"]
                if room < 40:
                    return                                 # (not laid out yet)
                if "need" not in state:
                    state["need"] = font.measure(words)
                want = words if state["need"] <= room else lines(font, words, room)
                if want != shown:
                    state["shown"] = want
                    btn.configure(text=want)
            except (tk.TclError, KeyError):
                pass
        btn.bind("<Configure>", soon, add="+")
        btn._bf_refit = lambda: None if state.get("w") else soon()      # (shown again: bf_ui_shell.refit_wrapped)
        return btn

    def group(self, parent, text, icon=None, desc=None, tag=None, teal=False, collapsible=False, advanced=False,
              opened=True, tight=True, outer=None, open_text=None, closed_text=None, cols=2, term=None, **grid):
        """A card with a heading (rounded, as in the reference); returns its content frame, where the controls go
        (labels in column 0, controls in column 1, as before). advanced=True: a card that is closed in Guided mode
        and open in Advanced mode (its heading button opens and closes it either way)."""
        if advanced:
            collapsible, opened = True, self.experience.get() == "advanced"
        card = shell.Card(self, parent, title=text or None, icon_name=icon, desc=desc, tag=tag, teal=teal,
                          collapsible=collapsible, opened=opened, tight=tight, outer=outer,
                          open_text=open_text or self.OPEN_TEXT, closed_text=closed_text or self.CLOSED_TEXT)
        grid.setdefault("sticky", "nsew")
        grid.setdefault("pady", (0, 14))
        card.grid(**grid)
        if advanced:
            self.adv_cards.append(card)
            card.on_toggle = lambda c=card: self._set_badge(c, getattr(c, "_bf_changed", 0))
        g = card.content
        g.card = card
        page = self.__dict__.get("_sec_build")
        if page is not None and text:       # (the sidebar lists a step's sections: its cards - UI Phase 11)
            w, where = parent, None
            while w is not None and where is None:
                where = "main" if w is page.inner else ("side" if w is page.side else None)
                w = getattr(w, "master", None)
            if where:
                self.__dict__.setdefault("_page_cards", {}).setdefault(page.key, []).append(
                    (where, text, icon, card, parent is page.inner))
        if term and card.head is not None:  # a "?" after the title explains the card's bookbinding term (F1 too)
            card.help_btn = bf_help.HelpButton(card.head, self, term, bg=card.fill)
            card.help_btn.grid(row=0, column=1, sticky="w", padx=(int(6 * shell.scaling(self)), 0))
            bf_help.attach(g, term, card.help_btn)
        if cols == 1:                       # one column of content (lists, previews, summaries)
            g.columnconfigure(0, weight=1)
            g.columnconfigure(1, weight=0)
        return g

    OPEN_TEXT, CLOSED_TEXT = N_("Hide ⌃"), N_("Configure ⌄")

    # label-above fields (the headline cards of each step): a small frame with the label over the control
    def _field(self, p, r, c, text, colspan=1, pad=True, hint=None, term=None):
        """A field: its label above the box; hint: a short unit or note at the label's right (as 2.0.0 had);
        term: a bookbinding term (bf_help) - a "?" right after the label explains it, and so does F1 in the box."""
        f = ttk.Frame(p, style=self.S("Card.TFrame"))
        f.grid(row=r, column=c, columnspan=colspan, sticky="swe", padx=(0, 11) if pad else 0, pady=(0, 11))
        lab = ttk.Label(f, text=text, style=self.S("Card.TLabel"), justify="left")
        hl = ttk.Label(f, text=hint, style=self.S("CardHint.TLabel")) if hint else None
        if not term:
            f.columnconfigure(0, weight=1)
            lab.grid(row=0, column=0, sticky="we", pady=(0, 5))
            self.wrap_to_width(lab)         # (a long label wraps in a narrow window; the fields stay in line)
            if hl is not None:
                hl.grid(row=0, column=1, sticky="se", padx=(6, 0), pady=(0, 5))

                def room(e=None, lab=lab, hl=hl):  # (3.0: no room for both: the field's name, not the note)
                    gone = hl.__dict__.setdefault("_bf_gone", [])
                    try:
                        note, width = hl.winfo_reqwidth(), e.width if e is not None else f.winfo_width()
                        if gone and width <= gone[0] + note:       # (taking the note away can make the field itself
                            return                                   # narrower or wider: it doesn't come and go for that)
                        fnt = shell.measured_font(lab, font=ttk.Style(lab).lookup(str(lab.cget("style")), "font"))
                        word = max(fnt.measure(w) for w in str(lab.cget("text")).split() or [""])
                        gone[:] = [] if width - note - 10 >= word else [width]
                        hl.grid_remove() if gone else hl.grid()
                    except (tk.TclError, AttributeError):
                        pass
                f.bind("<Configure>", room, add="+")
            return f
        # with a "?": label, "?" right after it, the hint at the right; the label wraps to the room left
        f.columnconfigure(2, weight=1)
        lab.grid(row=0, column=0, sticky="sw", pady=(0, 5))
        btn = bf_help.HelpButton(f, self, term)
        btn.grid(row=0, column=1, sticky="sw", padx=(5, 0), pady=(0, 3))
        if hl is not None:
            hl.grid(row=0, column=2, sticky="se", padx=(6, 0), pady=(0, 5))

        def fit(e=None, lab=lab, btn=btn, hl=hl):
            try:
                width = e.width if e is not None else f.winfo_width()
                room = max(60, width - btn.winfo_reqwidth() - (hl.winfo_reqwidth() + 6 if hl is not None else 0) - 12)
                cur = int(str(lab.cget("wraplength")) or 0)
                room = App.settled_wrap(lab, cur, room) if room != cur else cur
                if room != cur:
                    lab.configure(wraplength=room)
            except (tk.TclError, ValueError, AttributeError):
                pass
        f.bind("<Configure>", fit, add="+")
        bf_help.attach(f, term, btn)
        return f

    def fentry(self, p, r, c, text, key, colspan=1, pad=True, hint=None, term=None):
        f = self._field(p, r, c, text, colspan, pad, hint, term)
        e = ttk.Entry(f, textvariable=self.var(key), style=self.S("TEntry"), width=8)
        e.grid(row=1, column=0, columnspan=3, sticky="we")
        return e

    def fcombo(self, p, r, c, text, key, values, colspan=1, pad=True, cmd=None, hint=None, term=None):
        f = self._field(p, r, c, text, colspan, pad, hint, term)
        cb = ttk.Combobox(f, state="readonly", width=8, style=self.S("TCombobox"))
        cb._bf_choices = bf_i18n.Choices(cb, self.var(key), values)
        cb.grid(row=1, column=0, columnspan=3, sticky="we")
        if cmd:
            cb.bind("<<ComboboxSelected>>", cmd, add="+")
        return cb

    def fspin(self, p, r, c, text, key, lo, hi, inc, colspan=1, pad=True, hint=None, term=None):
        f = self._field(p, r, c, text, colspan, pad, hint, term)
        sp = ttk.Spinbox(f, textvariable=self.var(key), from_=lo, to=hi, increment=inc, width=6,
                         style=self.S("TSpinbox"))
        sp.grid(row=1, column=0, columnspan=3, sticky="we")
        return sp

    @staticmethod
    def columns(frame, n, first=0):
        for i in range(first, first + n):
            frame.columnconfigure(i, weight=1, uniform="fields")

    def hint(self, p, r, text, c=0, span=2, pady=(0, 4)):
        lab = ttk.Label(p, text=text, style=self.S("CardHint.TLabel"), justify="left")
        lab.grid(row=r, column=c, columnspan=span, sticky="we", pady=pady)
        self.wrap_to_width(lab)
        return lab

    def notice(self, parent, title, body, kind="info", **grid):
        """A soft panel with a teal (or gold) line down its left side: a short title and a sentence."""
        C = th.C
        bar = C["accent.primary"] if kind != "warn" else C["accent.warm"]
        pnl = shell.Panel(parent, f"{self.k}.Notice.TFrame", fill=C["bg.selected"], border=C["border.card"],
                          radius=9, pad=(14, 11), bar=bar)
        grid.setdefault("sticky", "we")
        pnl.grid(**grid)
        pnl.body.columnconfigure(0, weight=1)
        pnl.title = ttk.Label(pnl.body, text=title, style=f"{self.k}.NoticeTitle.TLabel", justify="left")
        pnl.title.grid(row=0, column=0, sticky="w")
        pnl.text = ttk.Label(pnl.body, text=body, style=f"{self.k}.NoticeText.TLabel", justify="left")
        pnl.text.grid(row=1, column=0, sticky="we", pady=(2, 0))
        self.wrap_to_width(pnl.text)
        return pnl

    def summary_row(self, parent, r, text, last=False):
        """A "name ........ value" row of a summary card; returns the value label."""
        f = ttk.Frame(parent, style=self.S("Card.TFrame"))
        f.grid(row=r, column=0, columnspan=2, sticky="we")
        f.columnconfigure(0, weight=1)
        ttk.Label(f, text=text, style=self.S("CardHint.TLabel")).grid(row=0, column=0, sticky="w", pady=7)
        v = ttk.Label(f, style=self.S("CardStrong.TLabel"), anchor="e", justify="right", wraplength=210)
        v.grid(row=0, column=1, sticky="e", pady=7)
        if not last:
            tk.Frame(f, background=th.C["border.subtle"], height=1).grid(row=1, column=0, columnspan=2, sticky="we")
        return v

    def stage_pill(self, text, icon_name="check"):
        page = self._page
        pill = shell.Pill(page.head_right, text, icon_name, bg=th.C["bg.app"])
        pill.pack(side="right")
        return pill

    # ------------------------------------------------------------ layout
    STAGE_INFO = {
        "src": (N_("Import your book"), N_("Choose your source file and let BookForge prepare the text, images and "
                                           "chapters."), "upload"),
        "info": (N_("Book Details"), N_("Set the title, author, credits and optional introductory pages."), "book"),
        "front": (N_("Book Structure"), N_("Choose which pages come before and after the chapters, and how the "
                                           "contents page looks."), "layers"),
        "chap": (N_("Chapters & Contents"), N_("Review chapter detection, organize your text and customize the table "
                                               "of contents."), "list"),
        "lay": (N_("Page Design"), N_("Set your trim size, margins, typefaces, chapter headings and page numbering."),
                "ruler"),
        "edit": (N_("Book Editor"), N_("Edit individual chapters and special pages without losing the original book "
                                       "structure."), "edit"),
        "out": (N_("Print & Export"), N_("Create reading-order PDFs, imposed sheets for binding, covers or digital "
                                         "files."), "printer"),
    }

    def _menu(self):
        m = tk.Menu(self)
        f = tk.Menu(m, tearoff=0)
        f.add_command(label="New book", command=self.new_book)
        f.add_command(label="Open project...", command=self.open_project_dialog)
        f.add_command(label="Save project...", command=self.save_project_dialog, accelerator="Ctrl+S")
        self.bind_all("<Control-s>", lambda e: self.save_project_dialog())
        f.add_command(label="Open source file...", command=self.browse_source)
        f.add_separator()
        f.add_command(label="Preview book", command=self.preview_book, accelerator="Ctrl+P")
        f.add_command(label="▶  Generate printing files", command=self.build, accelerator="Ctrl+G")
        f.add_command(label="Forgemaster: check and finish the book...", command=self.forgemaster)   # (2.5.0)
        self.bind_all("<Control-p>", lambda e: self.preview_book())
        self.bind_all("<Control-g>", lambda e: self.build())
        self.bind_all("<F1>", self._f1)
        # (UI Phase 10) moving with Tab / Shift+Tab brings the control that gets the focus into view
        self.bind_all("<Tab>", self._tab_seen, add="+")
        self.bind_all("<<PrevWindow>>", self._tab_seen, add="+")
        f.add_separator()
        f.add_command(label="Save settings as preset...", command=self.save_preset)
        f.add_command(label="Load preset...", command=self.load_preset)
        f.add_command(label="Save typography preset...", command=self.save_typography_preset)
        f.add_command(label="Apply typography preset...", command=self.apply_typography_preset)
        f.add_command(label="Reset all settings to defaults", command=self.reset)
        f.add_command(label="Settings & storage...", command=self.settings_window)
        f.add_command(label="Interface language...", command=self.settings_window)
        f.add_separator()
        f.add_command(label="Exit", command=self.on_close)
        m.add_cascade(label="File", menu=f)
        h = tk.Menu(m, tearoff=0)
        h.add_command(label="How to use, print and bind", command=self.show_help, accelerator="F1")
        h.add_command(label="First book walkthrough", command=lambda: self.start_walkthrough(restart=False))
        h.add_command(label="Bookbinding terms…", command=lambda: bf_help.open_help(self, kind="term"))
        h.add_command(label="Keyboard shortcuts", command=lambda: bf_help.open_help(self, kind="keys"))
        h.add_separator()
        h.add_command(label="Fonts & licences", command=self.licences_window)
        h.add_command(label="Check for updates...", command=self.check_updates_window)
        h.add_command(label="About", command=self.about_window)
        m.add_cascade(label="Help", menu=h)
        self.config(menu=m)

    def _saved_dark(self):
        try:
            with open(os.path.join(app_dir(), "settings.json"), encoding="utf-8") as f:
                return bool(json.load(f).get("dark_mode", DEFAULTS["dark_mode"]))
        except Exception:
            return bool(DEFAULTS["dark_mode"])

    # The interface's own preferences (not book settings, never in projects): Guided / Advanced, recent projects.
    def _ui_prefs(self):
        if "_uip" not in self.__dict__:
            try:
                with open(os.path.join(app_dir(), "ui.json"), encoding="utf-8") as f:
                    self._uip = dict(json.load(f))
            except Exception:
                self._uip = {}
        return self._uip

    # ---- (2.2.0) the window opens again at the size, place and maximized state it was closed with (ui.json)
    def _zoomed(self):
        try:
            if self.wm_state() == "zoomed":
                return True
            return bool(int(self.attributes("-zoomed")))       # (Linux)
        except (tk.TclError, ValueError, TypeError):
            return False

    def _window_moved(self, e=None):
        """Keep the window's last normal (not maximized) size and place, to reopen it there."""
        if e is not None and e.widget is not self:
            return
        try:
            if self.wm_state() == "normal" and not self._zoomed():
                self._normal_geom = self.geometry()
        except tk.TclError:
            pass

    def _remember_window(self):
        if getattr(self, "_no_save", False):
            return
        geom = self.__dict__.get("_normal_geom")
        if not geom:
            return
        self._ui_prefs()["window"] = {"geometry": geom, "zoomed": self._zoomed()}
        self._save_ui_prefs()

    def _restore_window(self):
        """Use the remembered size and place when they still fit this screen (a screen that is gone, or smaller
        now: the standard size, placed by the computer)."""
        rec = self._ui_prefs().get("window")
        if not isinstance(rec, dict):
            return
        m = re.fullmatch(r"(\d+)x(\d+)([+-]-?\d+)([+-]-?\d+)", str(rec.get("geometry", "")))
        if m:
            w, h, x, y = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4))
            sw = max(self.winfo_screenwidth(), self.winfo_vrootwidth())
            sh = max(self.winfo_screenheight(), self.winfo_vrootheight())
            if 400 <= w <= sw and 300 <= h <= sh and -40 <= x <= sw - 100 and -10 <= y <= sh - 100:
                g = f"{w}x{h}+{x}+{y}"
                self.geometry(g)
                self._normal_geom = g
                if rec.get("zoomed") is not True:
                    self.after(150, lambda: self._size_again(g))
        if rec.get("zoomed") is True:
            def zoom():
                try:
                    self.state("zoomed")
                except tk.TclError:
                    try:
                        self.attributes("-zoomed", True)
                    except tk.TclError:
                        pass
            self.after_idle(zoom)

    def _size_again(self, g, tries=0):
        """Once the window is shown: the remembered size, if the window came out at another one (Windows takes the
        menu's height from a window whose size was set before it was first drawn). Checked when the window is on
        the screen, and once more a moment later."""
        try:
            if not self.winfo_ismapped():
                if tries < 60:
                    self.after(100, lambda: self._size_again(g, tries + 1))
                return
            if self.wm_state() == "normal" and not self._zoomed() and self.geometry().split("+")[0] != g.split("+")[0]:
                self.geometry(g)
                self._normal_geom = g
            if tries >= 0:
                self.after(300, lambda: self._size_again(g, -1))
        except tk.TclError:
            pass

    def _save_ui_prefs(self):
        if getattr(self, "_no_save", False):
            return
        try:
            with open(os.path.join(app_dir(), "ui.json"), "w", encoding="utf-8") as f:
                json.dump(self._ui_prefs(), f, indent=1)
        except OSError:
            pass

    def _remember_project(self, path):
        self.project_path = path
        p = os.path.abspath(path)
        rec = [x for x in self._ui_prefs().get("recent", []) if isinstance(x, str) and os.path.abspath(x) != p]
        self._ui_prefs()["recent"] = [p] + rec[:7]
        self._save_ui_prefs()
        self._refresh_home()

    def recent_projects(self):
        return [p for p in self._ui_prefs().get("recent", []) if isinstance(p, str) and os.path.isfile(p)]

    def _experience_changed(self):
        mode = self.experience.get()
        self._ui_prefs()["experience"] = mode
        self._save_ui_prefs()
        for card in self.adv_cards:
            try:
                card.set_open(mode == "advanced")
            except tk.TclError:
                pass
        self._guide_refresh()
        self._badges_now()
        hidden = sum(1 for c in self.adv_cards if not c.opened and getattr(c, "_bf_changed", 0))
        if mode == "guided" and hidden:
            self._say(T("Guided mode: the main settings of each step; Configure opens the others. Nothing was "
                        "changed.") + " " +
                      T(f"{hidden} closed section(s) hold settings you changed: they are marked “changed”."))
        else:
            self._say("Guided mode: the main settings of each step; Configure opens the others. "
                      "Nothing was changed." if mode == "guided" else
                      "Advanced mode: every setting of each step is shown. Nothing was changed.")

    # ---- Guided mode: what to do on each step (UI Phase 10). Words only - nothing here changes a setting.
    GUIDE = {
        "src": ("required", N_("Choose your book's file, or drop it on this page. BookForge reads the text and finds "
                               "the chapters; for most books nothing else on this step is needed.")),
        "info": ("recommended", N_("Check the title, subtitle and author: they go on the title page and the cover. "
                                   "Leave a box empty to use what the file says.")),
        "front": ("optional", N_("Choose the pages before and after the story: title page, bookplate, contents. "
                                 "The standard choices suit most books, so you can skip this step.")),
        "chap": ("recommended", N_("Check the chapters BookForge found. If one is missing or split in the wrong "
                                   "place, change how chapters are found, or rename and join them here.")),
        "lay": ("recommended", N_("Choose the book page size and look at the page preview beside the settings. A "
                                  "good start: 5.5 × 8.5 in (Digest), which prints two pages on each side of a "
                                  "Letter sheet in folio.")),
        "edit": ("optional", N_("Change the words, styles or fonts of a chapter if you need to. Skip this step when "
                                "the text is fine.")),
        "out": ("required", N_("Tick the files you want, set Binding & imposition and your printer, then click "
                               "Generate printing files. Not sure which layout? Click Help me choose… in Binding & "
                               "imposition.")),
    }
    GUIDE_WORDS = {"required": N_("Required"), "recommended": N_("Recommended"), "optional": N_("Optional")}

    def _guide_strip(self, page, key):
        """Guided mode: a line under the step's heading - which step this is, whether it is optional, what to do,
        and a button to the next step (shown in Guided mode only)."""
        C = th.C
        s = shell.scaling(self)
        i = th.tab_index(key)
        kind, text = self.GUIDE[key]
        pnl = shell.Panel(page.head, f"{key}.Notice.TFrame", fill=C["bg.selected"], border=C["border.card"],
                          radius=9, pad=(14, 9), bar=C["accent.primary"], outer=C["bg.app"])
        pnl.grid(row=3, column=0, columnspan=3, sticky="we", pady=(int(10 * s), 0))
        b = pnl.body
        b.columnconfigure(1, weight=1)
        shell.Tag(b, T(f"Step {i + 1} of {len(th.TABS)}") + " · " + T(self.GUIDE_WORDS[kind]), teal=True,
                  bg=C["bg.selected"]).grid(row=0, column=0, sticky="nw", padx=(0, int(12 * s)))
        lab = ttk.Label(b, text=T(text), style=f"{key}.NoticeText.TLabel", justify="left")
        lab.grid(row=0, column=1, sticky="we")
        self.wrap_to_width(lab)
        if i < len(th.TABS) - 1:
            nk, nname, _c = th.TABS[i + 1]
            words = T("Next:") + " " + T(nname) + (" · " + T("optional") if self.GUIDE[nk][0] == "optional" else "")
            nb = ttk.Button(b, text=words, style=shell.button_style(self, "secondary", C["bg.selected"], small=True),
                            image=shell.icon("arrow", int(14 * s), C["text.muted"]), compound="right",
                            command=lambda: self.go_next())
            nb.grid(row=0, column=2, sticky="ne", padx=(int(12 * s), 0))
        page.guide = pnl

    def _guide_refresh(self):
        guided = self.experience.get() != "advanced"
        for page in getattr(self, "pages", []):
            g = getattr(page, "guide", None)
            if g is None:
                continue
            try:
                (g.grid if guided else g.grid_remove)()
            except tk.TclError:
                pass
        try:
            self._side_refresh()                    # (Guided: "optional" under an optional step's name)
        except (AttributeError, tk.TclError):
            pass

    # ---- the first book walkthrough (UI Phase 10): optional, opened only when asked (Home, Help, the sidebar).
    # It explains each stage and shows where things are; it never changes a setting by itself - its buttons do
    # only what they say when they are clicked. Its place is kept with the interface's preferences (ui.json).
    WALK = (
        {"step": "src", "title": N_("Import your book"),
         "text": N_("Choose your book's file: EPUB, PDF, Word, text, Markdown or a web page. BookForge reads the "
                    "text and finds the chapters. Your file itself is never changed."),
         "terms": (), "action": (N_("Choose a file…"), "browse_source")},
        {"step": "info", "title": N_("Check the book's details"),
         "text": N_("The title, subtitle and author print on the title page and the cover. An empty box uses what "
                    "the file says."), "terms": (), "action": None},
        {"step": "front", "title": N_("Front and back pages"),
         "text": N_("Choose what comes before and after the story: a title page, a bookplate (“This book belongs "
                    "to”), a dedication, the contents page. The standard choices suit most books."),
         "terms": ("bookplate",), "action": None},
        {"step": "chap", "title": N_("Check the chapters"),
         "text": N_("Check that each chapter was found where it really starts. If not, change how chapters are found, "
                    "or rename and join chapters in the list."), "terms": (), "action": None},
        {"step": "lay", "section": "size", "title": N_("Page size and typography"),
         "text": N_("The book page size is the size of each finished page: its trim size. Then choose the fonts, text "
                    "size and margins; the page beside the settings shows a sample."),
         "terms": ("bleed_trim", "inside_margin"), "action": None},
        {"step": "lay", "title": N_("Preview the book"),
         "text": N_("Preview book shows every page exactly as it will print. Nothing is saved, so preview as often as "
                    "you like, then go back and change anything."),
         "terms": ("recto_verso",), "action": (N_("Preview book"), "preview_book")},
        {"step": "out", "section": "binding", "title": N_("Choose how to print"),
         "text": N_("Choose how the pages go on the printer paper. Folio, the simplest, folds each sheet once; folded "
                    "sheets nested together make a signature. Then say whether your printer prints on both sides."),
         "terms": ("imposition", "folio", "signature", "duplex"), "action": (N_("Help me choose…"), "binding_guide")},
        {"step": "out", "title": N_("Generate the printing files"),
         "text": N_("Generate printing files saves the PDFs and a “READ ME - printing notes” file with the folding "
                    "steps, all in one folder. Print one test sheet first and fold it: the page numbers should run "
                    "in order."), "terms": (), "action": (N_("Generate printing files"), "build")},
    )

    def _walk_prefs(self):
        st = self._ui_prefs().get("walkthrough")
        if not isinstance(st, dict):
            st = self._ui_prefs()["walkthrough"] = {}
        return st

    def _walk_stage(self):
        try:
            return max(0, min(len(self.WALK) - 1, int(self._walk_prefs().get("stage", 0) or 0)))
        except (TypeError, ValueError):
            return 0

    def start_walkthrough(self, restart=False):
        """Open the walkthrough where it was left (or at the start: restart, or after it was finished)."""
        st = self._walk_prefs()
        if restart or st.get("finished"):
            st.update(stage=0, finished=False)
            self._save_ui_prefs()
        self._walk_on = True
        self._walk_go(self._walk_stage())

    def _walk_go(self, i, navigate=True):
        i = max(0, min(len(self.WALK) - 1, i))
        st = self._walk_prefs()
        st["stage"] = i
        self._save_ui_prefs()
        stage = self.WALK[i]
        if navigate:
            try:
                tab = th.tab_index(stage["step"])
                if self._home_shown or self.cur_page != tab:
                    self.shelf.select(tab)
                if stage.get("section"):
                    self._sec_goto(stage["step"], stage["section"])
            except (tk.TclError, AttributeError, KeyError):
                pass
        self._walk_draw(i)

    def _walk_close(self, finished=False):
        self._walk_on = False
        if finished:
            self._walk_prefs()["finished"] = True
            self._save_ui_prefs()
        bf_help.close_popover(refocus=False)
        p = self.__dict__.get("_walk_panel")
        self._walk_panel = None
        if p is not None:
            try:
                p.destroy()
            except tk.TclError:
                pass
        if not finished:
            self._say("The walkthrough is closed. Help > First book walkthrough carries on from where you stopped.")
        return "break"

    def _walk_status(self, i):
        """What this stage looks like now, read from the book and the settings (nothing estimated)."""
        s = self.collect()
        book = self.book
        key = self.WALK[i]["step"]
        if key == "src":
            if book is None:
                return T("No book chosen yet.")
            if s.get("source_mode") == "text":
                return T("Your book: the text you pasted.")
            return T("Your book:") + " " + os.path.basename(s.get("source_path") or "")
        if book is None and key in ("info", "front", "chap"):
            return T("Import a book first.")
        if key == "info":
            title = (s.get("title") or getattr(book, "title", "") or "").strip() or "—"
            author = (s.get("author") or getattr(book, "author", "") or "").strip() or "—"
            return T("Title:") + " " + title + "  ·  " + T("Author:") + " " + author
        if key == "front":
            yes, no = T("yes"), T("no")
            return (T("Title page:") + " " + (yes if s.get("title_page") else no) + "  ·  " + T("Contents page:") + " " +
                    (yes if s.get("toc") else no) + "  ·  " + T("Bookplate:") + " " + T(s.get("bookplate") or "None"))
        if key == "chap":
            n = len(getattr(book, "chapters", []) or [])
            return T("1 chapter found.") if n == 1 else T(f"{n} chapters found.")
        if self.WALK[i].get("action") and self.WALK[i]["action"][1] == "preview_book":
            n, fresh = self._pages_known(s)
            if not n:
                return T("No preview yet.")
            return T(f"Last preview: {n} pages.") + ("" if fresh else " " + T("Settings changed since then."))
        if key == "lay":
            try:
                w, h = page_size_inches(s)
                size = f"{w:g} × {h:g} in"
            except Exception:
                size = T(s.get("page_size") or "")
            return T("Book page size:") + " " + size + "  ·  " + (s.get("font_family") or "") + \
                f" {float(s.get('body_size') or 0):g} pt"
        if self.WALK[i].get("section") == "binding":
            if not s.get("fmt_impose"):
                return T("“Imposed PDF for binding” isn't ticked (Output formats): no pages are arranged on sheets.")
            return T(s.get("imp_layout") or "") + "  ·  " + T(s.get("sig_format") or "") + "  ·  " + \
                T(s.get("printer_type") or "")
        st = self._print_state(s)
        return ("⚠ " + T(st["problem"])) if st.get("problem") else T("Ready to generate.")

    def _walk_draw(self, i):
        """The walkthrough's panel, at the bottom right of the window, over the page (Escape closes it)."""
        C = th.C
        sc = shell.scaling(self)
        old = self.__dict__.get("_walk_panel")
        if old is not None:
            try:
                old.destroy()
            except tk.TclError:
                pass
        stage = self.WALK[i]
        bg = C["bg.surface"]
        outer = self._walk_panel = tk.Frame(self, background=C["accent.primary"], bd=0, highlightthickness=0)
        inner = tk.Frame(outer, background=bg, padx=int(16 * sc), pady=int(13 * sc))
        inner.pack(padx=(3, 1), pady=1)
        wrap = int((300 if self.winfo_width() < int(1280 * sc) else 360) * sc)     # (narrower in a small window)
        top = tk.Frame(inner, background=bg)
        top.pack(fill="x")
        tk.Label(top, text=T(f"First book walkthrough · {i + 1} of {len(self.WALK)}"), background=bg,
                 foreground=C["text.faint"], font=shell.ui(10, True)).pack(side="left")
        small = shell.button_style(self, "secondary", bg, small=True)
        x = ttk.Button(top, text=T("Close"), style=small, command=self._walk_close)
        x.pack(side="right")
        shell.Tip(x, lambda: T("Close the walkthrough. Help > First book walkthrough carries on from here."))
        dots = tk.Canvas(inner, height=int(10 * sc), width=wrap, highlightthickness=0, bd=0, background=bg)
        dots.pack(fill="x", pady=(int(6 * sc), int(2 * sc)))
        for n in range(len(self.WALK)):
            x0 = n * (int(14 * sc))
            dots.create_oval(x0, 1, x0 + int(8 * sc), 1 + int(8 * sc), outline="",
                             fill=C["accent.primary"] if n <= i else C["border.card"])
        tk.Label(inner, text=T(stage["title"]), background=bg, foreground=C["text.primary"],
                 font=shell.ui(14, True), anchor="w", justify="left", wraplength=wrap).pack(fill="x", pady=(int(4 * sc), 0))
        tk.Label(inner, text=T(stage["text"]), background=bg, foreground=C["text.primary"], font=shell.ui(11.5),
                 anchor="w", justify="left", wraplength=wrap).pack(fill="x", pady=(int(5 * sc), 0))
        try:
            status = self._walk_status(i)
        except Exception:
            status = ""
        if status:
            tk.Label(inner, text=T("Now:") + " " + status, background=bg, foreground=C["text.muted"],
                     font=shell.ui(10.5), anchor="w", justify="left", wraplength=wrap).pack(fill="x", pady=(int(6 * sc), 0))
        if stage["terms"]:
            tr = tk.Frame(inner, background=bg)
            tr.pack(fill="x", pady=(int(8 * sc), 0))
            tk.Label(tr, text=T("Terms:"), background=bg, foreground=C["text.muted"], font=shell.ui(10.5)).pack(
                side="left", padx=(0, int(6 * sc)))
            for k in stage["terms"]:
                h = {}
                tg = h["w"] = shell.Tag(tr, T(bf_help.TERM[k]["title"]), bg=bg,
                                        command=lambda k=k, h=h: bf_help.show_popover(h["w"], self, k))
                tg.pack(side="left", padx=(0, int(5 * sc)))
        if stage.get("action"):
            words, fn = stage["action"]
            ttk.Button(inner, text=T(words), style=small, command=lambda fn=fn: getattr(self, fn)()).pack(
                anchor="w", pady=(int(10 * sc), 0))
        nav = tk.Frame(inner, background=bg)
        nav.pack(fill="x", pady=(int(12 * sc), 0))
        if i:
            ttk.Button(nav, text=T("Back"), style=small, command=lambda: self._walk_go(i - 1)).pack(side="left")
        ttk.Button(nav, text=T("Start again"), style=small,
                   command=lambda: self.start_walkthrough(restart=True)).pack(side="left", padx=(int(6 * sc), 0))
        last = i == len(self.WALK) - 1
        nxt = ttk.Button(nav, text=T("Finish") if last else T("Next"), style=shell.button_style(self, "primary", bg,
                                                                                                  small=True),
                         command=(lambda: self._walk_close(finished=True)) if last else (lambda: self._walk_go(i + 1)))
        nxt.pack(side="right")
        for w in [outer] + list(self._walk_children(outer)):
            w.bind("<Escape>", lambda e: self._walk_close(), add="+")
        foot = int(58 * sc) + int(18 * sc)
        outer.place(relx=1.0, rely=1.0, anchor="se", x=-int(26 * sc), y=-foot)
        outer.lift()
        try:
            nxt.focus_set()
        except tk.TclError:
            pass

    @staticmethod
    def _walk_children(w):
        for c in w.winfo_children():
            yield c
            yield from App._walk_children(c)

    # ---- "changed" badges: a closed section that holds settings you changed says so (Guided mode hides nothing)
    def _card_keys(self, card):
        """The settings whose controls are inside a card or a part of one."""
        names = self.__dict__.get("_var_names")
        if names is None or len(names) != len(self.vars):
            names = self._var_names = {str(v): k for k, v in self.vars.items()}
        keys, todo = set(), [card.content]
        while todo:
            w = todo.pop()
            ch = getattr(w, "_bf_choices", None)
            if ch is not None and getattr(ch, "var", None) is not None:
                keys.add(names.get(str(ch.var)))
            for opt in ("textvariable", "variable"):
                try:
                    v = str(w.cget(opt))
                except (tk.TclError, AttributeError):
                    continue
                if v in names:
                    keys.add(names[v])
            for attr in ("variable", "var"):
                v = getattr(w, attr, None)
                if isinstance(v, tk.Variable) and str(v) in names:
                    keys.add(names[str(v)])
            try:
                todo.extend(w.winfo_children())
            except tk.TclError:
                pass
        keys.discard(None)
        return keys

    def _differs(self, key):
        """Whether a setting is not BookForge's standard value (a box that can't be read counts as changed)."""
        d = DEFAULTS.get(key)
        try:
            v = self.vars[key].get()
        except (tk.TclError, ValueError, KeyError):
            return key in self.vars
        try:
            if isinstance(d, bool):
                return bool(v) != d
            if isinstance(d, (int, float)):
                return abs(float(v) - float(d)) > 1e-9
        except (TypeError, ValueError):
            return True
        return str(v if v is not None else "").strip() != str(d if d is not None else "").strip()

    def _badges_soon(self, *_a):
        if self.__dict__.get("_badge_job") or not self.__dict__.get("adv_cards"):
            return
        try:
            self._badge_job = self.after(400, self._badges_now)
        except tk.TclError:
            pass

    def _badges_now(self):
        self._badge_job = None
        for card in list(getattr(self, "adv_cards", [])):
            try:
                n = sum(1 for k in self._card_keys(card) if self._differs(k))
                self._set_badge(card, n)
            except tk.TclError:
                continue

    def _set_badge(self, card, n):
        card._bf_changed = n
        badge = getattr(card, "_bf_badge", None)
        show = n > 0 and not card.opened
        if badge is None and not show:
            return
        if badge is None:
            C = th.C
            if isinstance(card, shell.Card):
                host, row, col = card.head, 0, 2
                card.toggle_btn.grid_configure(column=3)
            else:
                host, row, col = card.head, 1, 1
                card.btn.grid_configure(column=2)
            badge = card._bf_badge = shell.Tag(host, " ", teal=True, command=lambda c=card: c.set_open(True),
                                               bg=shell.bg_of(host))
            badge.grid(row=row, column=col, sticky="e", padx=(0, int(8 * shell.scaling(self))))
            shell.Tip(badge, lambda: T("Settings in this section that are not BookForge's standard values. Click "
                                       "to open it and see them."))
        if show:
            badge.set_text(T(f"{n} changed"))
            badge.grid()
        else:
            badge.grid_remove()

    def _watch_var(self, key):
        v = self.vars.get(key)
        if v is not None and not getattr(v, "_bf_badge_trace", False):
            v._bf_badge_trace = True
            v.trace_add("write", self._badges_soon)

    def _ui(self):
        C = th.C
        s = shell.scaling(self)
        self.adv_cards, self.panels = [], []
        self._home_shown = False
        head = C["bg.head"]
        # ---- top bar: the name, the open book, Open / Save / Settings / Help
        top = tk.Frame(self, background=head, height=int(72 * s))
        top.pack(side="top", fill="x")
        top.pack_propagate(False)
        tk.Frame(self, background=C["border.subtle"], height=1).pack(side="top", fill="x")
        brand = tk.Frame(top, background=head)
        brand.pack(side="left", padx=(int(26 * s), 0))
        tk.Label(brand, image=shell.icon("book", int(40 * s), C["accent.primary"]), background=head, bd=0).pack(
            side="left", padx=(0, int(12 * s)))
        bt = tk.Frame(brand, background=head)
        bt.pack(side="left")
        ttk.Label(bt, text=APP_NAME, style="Brand.TLabel").pack(anchor="w")
        line2 = tk.Frame(bt, background=head)
        line2.pack(anchor="w")
        self.tagline = ttk.Label(line2, text="BOOKMAKING • TYPESETTING • IMPOSITION", style="Maker.TLabel")
        self.tagline.pack(side="left", padx=(0, int(10 * s)))
        ttk.Label(line2, text=f"by {APP_AUTHOR}", style="HeadHint.TLabel").pack(side="left")   # (as in 2.0.0)
        acts = tk.Frame(top, background=head)
        acts.pack(side="right", padx=(0, int(26 * s)))
        self._head_level, self._head_need = 0, {}     # (first: a rebuilt window starts with every word shown)
        self.head_btns = []
        for txt, ic, fn in (("New", "plus", self.new_book),          # (File > New book; Phase 0 placement)
                            ("Open", "folder", self.open_project_dialog), ("Save", "save", self.save_project_dialog),
                            ("Settings", "settings", self.settings_window), ("Help", "help", self.show_help)):
            b_ = ttk.Button(acts, text=txt, image=shell.icon(ic, int(15 * s), C["text.muted"]), compound="left",
                            style="Header.TButton", command=fn)
            b_.pack(side="left", padx=(int(8 * s), 0))
            self.head_btns.append(b_)
            shell.Tip(b_, (lambda t: lambda: T(t) if self._head_level >= 3 else "")(txt))   # (icon only: its word)
        self.dark_btn = ttk.Button(acts, style="Header.TButton", command=self.toggle_dark,
                                   text="☀  Light mode" if self.dark else "☾  Dark mode")
        self.dark_btn.pack(side="left", padx=(int(8 * s), 0))
        shell.Tip(self.dark_btn, lambda: (T("☀  Light mode") if self.dark else T("☾  Dark mode"))
                  if self._head_level >= 3 else "")
        # the update button is always there, as in 2.0.0 ("Check for updates", or the newer version when found)
        self.update_btn = ttk.Button(acts, style="Header.TButton", command=self.check_updates_window,
                                     text=self._update_label())
        self.update_btn.pack(side="left", padx=(int(8 * s), 0))
        shell.Tip(self.update_btn, lambda: T(self._update_label(short=False)) if self._head_level >= 3 else "")
        mid = tk.Frame(top, background=head)
        mid.pack(side="left", expand=True)
        card = shell.Panel(mid, "Proj.TFrame", fill=C["bg.surface"], border=C["border.subtle"], radius=12,
                           pad=(14, 8), outer=head, natural=True)
        card.pack()
        tk.Label(card.body, image=shell.icon("file", int(19 * s), C["text.primary"]), background=C["bg.surface"],
                 bd=0).grid(row=0, column=0, rowspan=2, padx=(0, int(11 * s)))
        self.proj_title = ttk.Label(card.body, style="ProjTitle.TLabel")
        self.proj_title.grid(row=0, column=1, sticky="w")
        self.proj_sub = ttk.Label(card.body, style="ProjSub.TLabel")
        self.proj_sub.grid(row=1, column=1, sticky="w", pady=(2, 0))
        self.proj_pill = shell.Tag(card.body, "", teal=True, bg=C["bg.surface"], icon_name="check")
        self.proj_pill.grid(row=0, column=2, rowspan=2, padx=(int(28 * s), 0))
        self._proj_sig = None

        self._head_parts = (top, brand, acts, card)
        for w in (top, acts, card):
            w.bind("<Configure>", lambda e: self._fit_header_soon(), add="+")
        # ---- the seven steps
        self.shelf = shell.Stepper(self, [label for _k, label, _c in th.TABS], self.show_tab)
        self.shelf.pack(side="top", fill="x")
        # ---- footer: Back, the status line, Preview book, Continue / Generate printing files
        foot = self._foot = tk.Frame(self, background=head, height=int(58 * s))
        foot.pack(side="bottom", fill="x")
        foot.pack_propagate(False)
        self.prog = ttk.Progressbar(self, mode="indeterminate", style="Idle.Horizontal.TProgressbar")
        self.prog.pack(side="bottom", fill="x")
        self.log_frame = tk.Frame(self, background=C["bg.log"])
        self.logbox = tk.Text(self.log_frame, height=5, font=(th.MONO, 9), state="disabled", relief="flat",
                              background=C["bg.log"], foreground=th.MUTED, highlightthickness=0, padx=24, pady=6)
        self.logbox.pack(fill="x")
        left = tk.Frame(foot, background=head)
        left.pack(side="left", padx=(int(24 * s), 0))
        self.back_btn = ttk.Button(left, text="Back", image=shell.icon("back", int(15 * s), C["text.muted"]),
                                   compound="left", style="Ghost.TButton", command=self.go_back)
        self.back_btn.pack(side="left")
        right = tk.Frame(foot, background=head)
        right.pack(side="right", padx=(0, int(24 * s)))
        self.log_btn = ttk.Button(right, text="Log", style="Header.TButton", command=self.toggle_log)
        self.log_btn.pack(side="left", padx=(0, int(10 * s)))
        self.preview_btn = ttk.Button(right, text="Preview book", image=shell.icon("eye", int(15 * s), C["text.muted"]),
                                      compound="left", style="Footer.TButton", command=self.preview_book)
        self.preview_btn.pack(side="left")
        self.build_btn = ttk.Button(right, text="▶  Generate printing files", style="Build.TButton",
                                    command=self.build)
        self.next_btn = ttk.Button(right, text="Continue", image=shell.icon("arrow", int(15 * s), C["text.on_button"]),
                                   compound="right", style="Build.TButton", command=self.go_next)
        # shown only while a preview or the printing files are being made (see _start / _stop)
        self.cancel_btn = ttk.Button(right, text="Cancel", style="Footer.TButton", command=self.cancel_job)
        mid = tk.Frame(foot, background=head)
        mid.pack(side="left", fill="x", expand=True, padx=(int(14 * s), int(14 * s)))
        self.status_ic = tk.Label(mid, background=head, bd=0)
        self.status_ic.pack(side="left", padx=(0, int(8 * s)))
        self.status = ttk.Label(mid, text="Ready. Pick a source, check the chapters, then click Preview book.",
                                style="FootStatus.TLabel")
        self._status_kind = "info"
        self._status_mark()
        self.status.pack(side="left")
        self.proj_lab = ttk.Label(mid, style="FootHint.TLabel")
        self.proj_lab.pack(side="left", padx=(int(12 * s), 0))

        def fit_foot(_e=None, mid=mid):
            """A narrow window: the project line makes way for the status message (back when there's room)."""
            try:
                lab = self.proj_lab
                need = sum(w.winfo_reqwidth() for w in mid.winfo_children() if w is not lab) + int(20 * s)
                full = need + lab.winfo_reqwidth() + int(12 * s)
                if lab.winfo_manager() and mid.winfo_width() > 1 and full > mid.winfo_width():
                    lab.pack_forget()
                elif not lab.winfo_manager() and full <= mid.winfo_width():
                    lab.pack(side="left", padx=(int(12 * s), 0))
            except tk.TclError:
                pass
        for w in (mid, self.status, self.proj_lab):
            w.bind("<Configure>", fit_foot, add="+")
        # ---- the workspace: sidebar and the pages
        ws = tk.Frame(self, background=C["bg.app"])
        ws.pack(side="top", fill="both", expand=True)
        # The sidebar (UI Phase 11): Home, the open step and its sections. It can be made wider or narrower (drag
        # its edge; a double-click puts it back) and collapsed to a rail of icons; both are kept in ui.json.
        side = self.side = tk.Frame(ws, background=head, width=self._side_width())
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        grip = self.side_grip = tk.Frame(ws, background=C["bg.app"], width=int(5 * s), cursor="sb_h_double_arrow")
        grip.pack(side="left", fill="y")
        tk.Frame(grip, background=C["border.subtle"], width=1).pack(side="left", fill="y")
        grip.bind("<B1-Motion>", self._side_drag)
        grip.bind("<ButtonRelease-1>", lambda e: self._side_drag(e, done=True))
        grip.bind("<Double-Button-1>", lambda e: self._side_set_width(None))
        sh = self.side_head = tk.Frame(side, background=head)
        sh.pack(fill="x", padx=(int(25 * s), int(13 * s)), pady=(int(14 * s), int(4 * s)))
        self.side_label = ttk.Label(sh, text="YOUR WORKSPACE", style="SideLabel.TLabel", justify="left")
        self.side_label.pack(side="left")
        self.side_btn = ttk.Button(sh, style=shell.button_style(self, "ghost", head, small=True),
                                   command=lambda: self._side_rail(not self._ui_prefs().get("sidebar_rail")))
        self.side_btn.pack(side="right")
        shell.Tip(self.side_btn, lambda: T("Expand the sidebar") if self._ui_prefs().get("sidebar_rail")
                  else T("Collapse the sidebar"))
        self.nav = shell.NavList(side, [("home", N_("Home"), "home")], self._nav_pick)
        self.nav.pack(fill="x", padx=int(13 * s))
        bottom = self.side_bottom = tk.Frame(side, background=head)
        bottom.pack(side="bottom", fill="x", padx=int(14 * s), pady=(0, int(14 * s)))
        ttk.Label(bottom, text="EXPERIENCE", style="SideLabel.TLabel").pack(anchor="w", padx=int(10 * s),
                                                                          pady=(0, int(10 * s)))
        shell.Segmented(bottom, [("guided", T("Guided"), "sparkle"), ("advanced", T("Advanced"), "settings")],
                        self.experience, self._experience_changed).pack(fill="x")
        hc = shell.Panel(bottom, "Side.TFrame", fill=C["bg.surface"], border=C["border.card"], radius=12,
                         pad=(14, 13), outer=head)
        hc.pack(fill="x", pady=(int(14 * s), 0))
        hc.body.columnconfigure(0, weight=1)
        ht = self.side_help_title = ttk.Label(hc.body, text="New to bookbinding?", style="SideTitle.TLabel",
                                              cursor="hand2", justify="left", compound="left",
                                              image=shell.icon("help", int(16 * s), C["accent.primary"]))
        ht.grid(row=0, column=0, sticky="w")
        # (2.3.1: wraps at the card's width - it was cut off in some languages)
        hc.body.bind("<Configure>", lambda e: ht.configure(wraplength=max(int(60 * s), e.width - int(22 * s))),
                     add="+")
        hp = self.side_help_text = ttk.Label(
            hc.body, text="A short walkthrough shows the way through your first book, and the ? beside a setting "
                          "explains it. Click here for the full guide.", style="SideText.TLabel", justify="left",
            cursor="hand2")
        hp.grid(row=1, column=0, sticky="we", pady=(int(8 * s), 0))
        hp.configure(wraplength=max(int(100 * s), self._side_width() - int(60 * s)))    # (follows the width)
        for w in (ht, hp, hc):
            w.bind("<Button-1>", lambda e: self.show_help())
        hb = tk.Frame(hc.body, background=C["bg.surface"])          # (the same two things by keyboard)
        hb.grid(row=2, column=0, sticky="we", pady=(int(8 * s), 0))
        small = shell.button_style(self, "secondary", C["bg.surface"], small=True)
        # (2.3.1: on two rows when the sidebar is too narrow for both - "Help" was cut off)
        shell.flow(hb, [ttk.Button(hb, text="Walkthrough", style=small,
                                   command=lambda: self.start_walkthrough(restart=False)),
                        ttk.Button(hb, text="Help", style=small, command=self.show_help)],
                   gap=int(6 * s), row_gap=int(6 * s))
        self._side_wraps()

        def fit_side(_e=None):
            """A short window: the help card makes way first, then the rows get shorter (Guided / Advanced always
            stays whole); if the list is still too tall it scrolls."""
            try:
                if side.winfo_height() <= 1 or self.nav.winfo_height() <= 1:
                    return                              # (not laid out yet)
                rows = len(self.nav.items)
                if self._ui_prefs().get("sidebar_rail"):
                    self.nav.set_compact(False)
                    self.nav.set_room(max(int(60 * s), side.winfo_height() - self.nav.winfo_y() - int(10 * s)))
                    return
                shown = bool(hc.winfo_manager())
                card = hc.winfo_reqheight() + int(14 * s)
                full = bottom.winfo_reqheight() + (0 if shown else card)
                base = full - card
                tall, short = rows * int(44 * s) + 4, rows * int(32 * s) + 4
                free = side.winfo_height() - self.nav.winfo_y() - int(24 * s)   # (room for the list + the rest)
                want_card = free - tall >= full
                self.nav.set_compact(free - tall < base)
                self.nav.set_room(None if free - short >= base else max(int(64 * s), free - base))
                if shown and not want_card:
                    hc.pack_forget()
                elif not shown and want_card:
                    hc.pack(fill="x", pady=(int(14 * s), 0))
            except tk.TclError:
                pass
        self._fit_side = fit_side
        for w in (side, bottom):  # (sizes settle in turns - the help text wraps last: both are watched)
            w.bind("<Configure>", fit_side, add="+")
        self._side_rail(bool(self._ui_prefs().get("sidebar_rail")), save=False)
        holder = tk.Frame(ws, background=C["bg.app"])
        holder.pack(side="left", fill="both", expand=True)
        self._pages_holder = holder
        holder.rowconfigure(0, weight=1)
        holder.columnconfigure(0, weight=1)
        self.pages = []
        self._page_cards = {}                    # (each step's cards, for the sidebar's sections: made anew here)
        builders = {"src": self._tab_source, "chap": self._tab_chapters, "edit": self._tab_edit,
                    "info": self._tab_info, "lay": self._tab_layout, "front": self._tab_front,
                    "out": self._tab_output}
        for key, _label, _c in th.TABS:          # in step order (th.TABS); each step keeps its own builder
            build = builders[key]
            self.k = key
            title, sub, ic = self.STAGE_INFO[key]
            page = shell.StagePage(holder, key, T(title), T(sub), ic, side=key != "edit")
            page.grid(row=0, column=0, sticky="nsew")
            self._page = self._sec_build = page
            fr = page.inner
            fr.columnconfigure(0, weight=1)
            fr.columnconfigure(1, weight=1)
            build(fr)
            self._guide_strip(page, key)
            self.pages.append(page)
            if page.side is not None:            # (2.4.0) the side column's width, as you dragged it (ui.json)
                page.side_pref = self._side_col_px()
                page.on_side_width = self._side_col_changed
        self._sec_build = None
        self.k = "src"
        self.home = self._home_page(holder)
        for page in self.pages + [self.home]:      # (the sidebar marks the section in view as a page scrolls)
            if page.key not in ("lay", "out") or page is self.home:
                page.scroll_listeners = [self._side_spy_soon]
        self._exp = False
        if self._ui_prefs().get("layout") == "experimental":      # (3.0) the new layout rearranges the window made above;
                                                                  # Legacy (the standard) is that window as it is
            bf_ui_exp.arrange(self)
        self._guide_refresh()
        self.after(500, self._badges_now)
        self.bind_all("<MouseWheel>", self._wheel)
        # Linux (X11) reports the mouse wheel as buttons 4 and 5
        self.bind_all("<Button-4>", lambda e: self._wheel(e, 120))
        self.bind_all("<Button-5>", lambda e: self._wheel(e, -120))
        # (3.1.0) the wheel scrolls the page, also over a number box or a dropdown: Tk turns their value up or down with it,
        # so scrolling past them changed margins, fonts and paper sizes without a word
        for cls in ("TSpinbox", "TCombobox"):
            for seq in ("<MouseWheel>", "<Shift-MouseWheel>", "<Button-4>", "<Button-5>", "<Shift-Button-4>", "<Shift-Button-5>"):
                self.unbind_class(cls, seq)
        for i in range(len(th.TABS)):
            self.bind_all(f"<Control-Key-{i + 1}>", lambda e, i=i: self.shelf.select(i))
        self.bind_all("<Control-Tab>", lambda e: self.shelf.select((self.shelf.current + 1) % len(th.TABS)))
        self.bind_all("<Control-Key-0>", lambda e: self.show_home())      # (2.4.0: Home, the book's overview)
        self._foot.lift()          # (Tab order: top bar, steps, sidebar, the step's page, then the footer's buttons)
        self.show_tab(0)
        # (2.4.0) BookForge opens at Home (a window drawn again for light / dark or a language goes back to the step
        # that was open: _rebuild selects it after this)
        self._last_step = None
        self.show_home()
        self._refresh_header()

    # ---- the sidebar (UI Phase 11): Home, the open step, and that step's sections (navigation only - every setting
    # stays on its page). A section row brings its card into view (and opens it if it was closed); the section in
    # view is marked as the page scrolls. The steps themselves are in the steps bar at the top (and Ctrl+1...7).
    SIDE_W_MIN, SIDE_W_MAX, SIDE_RAIL = 190, 380, 64

    def _side_width(self):
        s = shell.scaling(self)
        if self._ui_prefs().get("sidebar_rail"):
            return int(self.SIDE_RAIL * s)
        try:
            w = float(self._ui_prefs().get("sidebar_w") or tokens.SIDEBAR_W)
        except (TypeError, ValueError):
            w = tokens.SIDEBAR_W
        return int(max(self.SIDE_W_MIN, min(self.SIDE_W_MAX, w)) * s)

    def _side_set_width(self, w, save=True):
        """The sidebar's width (design pixels; None: as it was made). Kept in ui.json."""
        p = self._ui_prefs()
        if w is None:
            p.pop("sidebar_w", None)
        else:
            p["sidebar_w"] = int(round(max(self.SIDE_W_MIN, min(self.SIDE_W_MAX, w))))
        if p.get("sidebar_rail"):
            return
        s = shell.scaling(self)
        px = self._side_width()
        try:
            if int(self.side.cget("width")) != px:
                self.side.configure(width=px)
        except (tk.TclError, AttributeError):
            pass
        self._side_wraps()
        if save:
            self._save_ui_prefs()

    def _side_wraps(self):
        """The sidebar's words wrap at its width: the help card's text, and (2.3.1) the "YOUR WORKSPACE" heading
        beside the collapse button (cut off in some languages; the card's title follows the card)."""
        s = shell.scaling(self)
        px = self._side_width()
        for name, room, least in (("side_help_text", 60, 100), ("side_label", 82, 60)):
            try:
                self.__dict__[name].configure(wraplength=max(int(least * s), px - int(room * s)))
            except (KeyError, tk.TclError, AttributeError):
                pass

    def _side_drag(self, e, done=False):
        if self._ui_prefs().get("sidebar_rail"):
            return
        if done and not self.__dict__.get("_side_dragged"):
            return                                  # (a click or a double-click on the edge isn't a drag)
        self._side_dragged = not done
        s = shell.scaling(self)
        w = (e.x_root - self.side.winfo_rootx()) / s
        self._side_set_width(w, save=done)

    def _side_rail(self, on, save=True):
        """Collapse the sidebar to a rail of icons (their names show on hover), or open it again."""
        s = shell.scaling(self)
        p = self._ui_prefs()
        if on:
            p["sidebar_rail"] = True
        else:
            p.pop("sidebar_rail", None)
        C = th.C
        try:
            self.side.configure(width=self._side_width())
            self.side_grip.configure(cursor="" if on else "sb_h_double_arrow")
            if on:
                self.side_label.pack_forget()
                self.side_btn.pack_configure(side="top")
                self.side_head.pack_configure(padx=0)
                self.side_bottom.pack_forget()
                self.nav.pack_configure(padx=int(8 * s))
            else:
                self.side_btn.pack_forget()
                self.side_label.pack(side="left")
                self.side_btn.pack(side="right")
                self.side_head.pack_configure(padx=(int(25 * s), int(13 * s)))
                if not self.side_bottom.winfo_manager():
                    self.side_bottom.pack(side="bottom", fill="x", padx=int(14 * s), pady=(0, int(14 * s)))
                self.nav.pack_configure(padx=int(13 * s))
                self._side_wraps()
            self.side_btn.configure(image=shell.icon("arrow" if on else "back", int(14 * s), C["text.muted"]))
            self.nav.set_room(None)
            self.after_idle(self._fit_side)
        except (tk.TclError, AttributeError):
            pass
        if save:
            self._save_ui_prefs()

    # ---- (2.4.0) the step's side column (the page previews): it grows with the window, and its edge can be dragged;
    # the width chosen is the same on every step and kept in ui.json ("side_col_w", design pixels)
    def _side_col_px(self):
        try:
            w = float(self._ui_prefs().get("side_col_w") or 0)
        except (TypeError, ValueError):
            w = 0
        return int(w * shell.scaling(self)) if w > 0 else None

    def _side_col_changed(self, px, done):
        p = self._ui_prefs()
        if px:
            p["side_col_w"] = int(round(px / shell.scaling(self)))
        else:
            p.pop("side_col_w", None)
        for page in self.__dict__.get("pages") or []:
            if page.side is not None and page.side_pref != px:
                page.side_pref = px
                if page._body_w:
                    page._layout()
        if done:
            self._save_ui_prefs()

    def _side_where(self):
        """What the sidebar is for: "home", or the open step's key."""
        if self.__dict__.get("_home_shown") or getattr(self, "cur_page", None) is None:
            return "home"
        return th.TABS[self.cur_page][0]

    def _side_list(self, where):
        """The sections listed under the open page: [(key, label, icon, target)]; target: the card or frame to bring
        into view, or a function (Book Editor's Find & replace, which opens its window)."""
        def shown(w):
            try:
                return bool(w.winfo_manager())
            except tk.TclError:
                return False
        if where == "home":
            ov = shown(self.__dict__.get("home_ov")) if self.__dict__.get("home_ov") is not None else False
            return [x for x in self.__dict__.get("home_secs", ()) if shown(x[3]) and
                    (ov or x[0] not in ("s:h_continue", "s:h_book", "s:h_steps"))]
        if where == "edit":
            ed = self.__dict__.get("editor")
            book = self.book
            parts = book is not None and not getattr(book, "fixed_pdf", "")    # (the list's three parts)
            out = [("s:ed_front", N_("Front pages"), "file", "FRONT PAGES")] if parts else []
            out.append(("s:ed_ch", N_("Chapters"), "list", "CHAPTERS"))
            if parts:
                out.append(("s:ed_back", N_("Back pages"), "file", "BACK PAGES"))
            if ed is not None:
                out.append(("s:ed_find", N_("Find & replace"), "search", ed.find_window))
            return out
        if where in ("lay", "out"):
            cards, _nav, secs = self._sec_parts(where)
            every = where == "lay" and self.__dict__.get("_exp")             # (3.0: put aside, still listed)
            return [("s:" + k, t, ic, cards[k]) for k, t, ic in secs if k in cards and (every or shown(cards[k]))]
        found = self.__dict__.get("_page_cards", {}).get(where, [])
        side = {t for w, t, *_r in found if w == "side"}          # (previews and summaries: the side column's)
        rows = []
        for n, (w, t, ic, card, direct) in enumerate(found):
            if w == "main" and direct and t not in side and shown(card):
                try:
                    r = int(card.grid_info().get("row", 0))
                except (tk.TclError, ValueError, TypeError):
                    r = 0
                rows.append((r, n, ("s:%s.%d" % (where, n), t, ic or "file", card)))
        return [x for _r, _n, x in sorted(rows)]

    def _side_refresh(self):
        """The sidebar's rows for the page that is open (called when a step or Home opens)."""
        nav = self.__dict__.get("nav")
        if nav is None:
            return
        where = self._side_where()
        secs = self._side_list(where)
        self._side_items = secs
        rows = [("home", N_("Home"), "home")]
        if where != "home":
            rows.append((where, th.TABS[self.cur_page][1], self.STAGE_INFO[where][2]))
        guided = self.experience.get() != "advanced"
        if self.__dict__.get("_exp"):       # (3.0: the Experimental layout has all the steps here)
            rows, levels, active = bf_ui_exp.side_rows(self, where, secs)
            nav.set_items(rows, levels, active=active)
            nav.set_notes({i: N_("optional") for i, (k, _t, _i) in enumerate(rows)
                           if guided and k in self.GUIDE and self.GUIDE[k][0] == "optional"})
            self.after_idle(self._fit_side)
            self._side_spy_soon()
            return
        nav.set_items(rows + [(k, t, ic) for k, t, ic, _x in secs], [0] * len(rows) + [1] * len(secs),
                      active=len(rows) - 1)
        nav.set_notes({1: N_("optional")} if where != "home" and guided and self.GUIDE[where][0] == "optional"
                      else {})
        self.after_idle(self._fit_side)
        self._side_spy_soon()

    def _nav_pick(self, i):
        """A sidebar row: Home; the open step's own row (back to the top of its page); or one of its sections."""
        nav = self.nav
        if not 0 <= i < len(nav.items):
            return
        key = nav.items[i][0]
        if self.__dict__.get("_exp"):
            if bf_ui_exp.pick_row(self, key):
                return
        if key == "home":
            if self._side_where() == "home":
                self._side_top()
            else:
                self.show_home()
        elif nav.levels[i] == 0:
            self._side_top()
        else:
            self._side_go(key)

    def _side_page(self):
        return self.home if self._side_where() == "home" else self.pages[self.cur_page]

    def _side_top(self):
        where = self._side_where()
        self.__dict__.setdefault("_side_chosen", {}).pop(where, None)
        self.__dict__.setdefault("_sec_chosen", {}).pop(where, None)
        try:
            page = self._side_page()
            if where == "edit":
                self.editor.lst.show_top(0)
            else:
                page.canvas.yview_moveto(0.0)
        except (tk.TclError, AttributeError):
            pass
        self._side_spy_soon()

    def _side_go(self, key):
        """A section row: bring the section into view (and open its card if it was closed)."""
        where = self._side_where()
        item = next((x for x in getattr(self, "_side_items", ()) if x[0] == key), None)
        if item is None:
            return
        target = item[3]
        if callable(target):                        # (Find & replace: its window)
            target()
            return
        self.__dict__.setdefault("_side_chosen", {})[where] = key
        self._side_mark(key)
        if where in ("lay", "out"):                 # (the same as the page's own row of section buttons)
            self._sec_goto(where, key[2:])
            return
        if where == "edit":
            ed = self.editor
            try:
                n = ed.rows.index(("head", target)) if ("head", target) in ed.rows else 0
                ed.lst.show_top(n)
            except (tk.TclError, AttributeError, ValueError):
                pass
            return
        page = self._side_page()
        if isinstance(target, shell.Card):
            try:
                target.set_open(True)
            except tk.TclError:
                pass

        def go():
            try:
                self.update_idletasks()
                page._fit()                     # (an opened section: the page's height first)
            except tk.TclError:
                return
            self._scroll_to(target, page)
            self._side_mark(key)
        self.after_idle(go)
        self.after(350, go)                         # (and once more when the section's lines have wrapped)

    def _side_mark(self, key):
        """Mark a section row as the one in view."""
        nav = self.__dict__.get("nav")
        if nav is None:
            return
        keys = [k for k, _t, _i in nav.items]
        nav.set_sub(keys.index(key) if key in keys else None)

    def _side_spy_soon(self):
        if self.__dict__.get("_side_job"):
            return
        self._side_job = self.after(120, self._side_spy)

    def _section_at_top(self, page, items, chosen=None):
        """The section at the top of a scrolled page (the last whose top is above the page's top + a little); at
        the end of the page a section near the bottom can't reach the top: the one just chosen stays."""
        s = shell.scaling(self)
        top = page.canvas.winfo_rooty() + int(40 * s)
        key = items[0][0] if items else None
        for k, w in items:
            if w.winfo_rooty() <= top:
                key = k
        if chosen and page.canvas.yview()[1] >= 0.999:
            w = dict(items).get(chosen)
            if w is not None and w.winfo_rooty() < page.canvas.winfo_rooty() + page.canvas.winfo_height() - \
                    int(40 * s):
                key = chosen
        return key

    def _side_spy(self):
        """Mark the section in view in the sidebar (a page scrolled, a step opened, an editor page opened)."""
        self._side_job = None
        try:
            where = self._side_where()
            secs = self._side_list(where)
            if [x[0] for x in secs] != [x[0] for x in getattr(self, "_side_items", ())]:
                self._side_refresh()                # (a section appeared or went: the list follows)
                return
            if where in ("lay", "out"):
                self._sec_spy(where)                # (it marks the sidebar too)
                return
            if where == "edit":
                it = self.editor._shown_item() if self.__dict__.get("editor") is not None else None
                key = None
                if it is not None:
                    key = "s:ed_ch" if it[0] == "ch" or getattr(self.book, "fixed_pdf", "") else \
                        ("s:ed_front" if it[1] in bf_matter.FRONT else "s:ed_back")
                self._side_mark(key)
                return
            items = [(k, t) for k, _l, _i, t in secs if not callable(t)]
            key = self._section_at_top(self._side_page(), items,
                                       self.__dict__.get("_side_chosen", {}).get(where))
            self._side_mark(key)
        except (tk.TclError, AttributeError, IndexError):
            pass

    def show_home(self):
        """The Home view (not one of the seven steps)."""
        if getattr(self, "cur_page", None) is not None and th.TABS[self.cur_page][0] == "edit" and \
                not self._home_shown and not self._commit_editor():
            return
        if self.__dict__.get("_switching"):
            self.after_idle(self.show_home)
            return
        self._switching = True
        try:
            with shell.paint_held(self.__dict__.get("_pages_holder")):
                self._home_shown = True
                self._refresh_home()
                self._home_sig = self._home_sig_now()
                self._show_page(self.home)
                self.shelf.home = True
                self.shelf.draw()
                self._side_refresh()
                self._footer_mode()
                self._settle()
            self._settle(0.3)
        finally:
            self._switching = False

    def _show_page(self, page):
        """Show one step's page (or Home). The others are taken out of the layout - they keep everything and come
        back as they were - so Tab and Shift+Tab only reach controls you can see (2.0.0 stacked them, and Tab
        could land on another step's hidden fields).
        (2.4.0) The page coming in is laid out first, behind the one in view, and only then brought to the front;
        the old one is taken away after that. Before, the old page went first and the new one was laid out and
        painted bit by bit in its place, so for a moment the window showed parts of both (the old screen "over" the
        new one). On Windows nothing in the pages' area is painted until the new page is complete."""
        others = [p for p in list(self.pages) + [self.__dict__.get("home")]
                  if p is not None and p is not page and p.winfo_manager()]
        with shell.paint_held(self.__dict__.get("_pages_holder")):
            if not page.winfo_manager():
                page.grid()
                if others:
                    page.lower(others[0])
                try:
                    self.update_idletasks()
                except tk.TclError:
                    pass
            page.tkraise()
            for p in others:
                p.grid_remove()
        page._bf_warm = True
        shell.refit_wrapped_soon(page)       # (2.3.1: tick boxes laid out while the step was hidden wrap again)

    # ---- (2.2.0) each step's page made ready in the background, so a step opens at once the first time too
    def _warm_pages_soon(self, delay=1500):
        job = self.__dict__.get("_warm_job")
        if job:
            try:
                self.after_cancel(job)
            except (tk.TclError, ValueError):
                pass
        self._warm_job = self.after(delay, self._warm_next)

    def _warm_next(self):
        """The first time a step is opened, Tk makes all of its controls and lays them out (up to a second on
        Windows for the biggest steps; later visits take a tenth of that). Here one step at a time is laid out
        behind the page in view while BookForge has nothing else to do, then taken away again: nothing is shown,
        changed or given the focus, and the step then opens like one already seen."""
        self._warm_job = None
        try:
            todo = [p for p in self.pages if not getattr(p, "_bf_warm", False)]
            if not todo:
                return
            if self.busy:                                  # (reading a book, making a preview: later)
                self._warm_job = self.after(1000, self._warm_next)
                return
            if time.monotonic() - self.__dict__.get("_last_switch", 0.0) < 1.0 or self.__dict__.get("_panels_job"):
                self._warm_job = self.after(600, self._warm_next)    # (steps being opened, a panel to redraw first)
                return
            p = todo[0]
            p._bf_warm = True
            if not p.winfo_manager():
                try:
                    p.grid()
                    p.lower()                              # (behind the page in view)
                    self.update_idletasks()
                finally:
                    cur = getattr(self, "cur_page", None)
                    shown = self.__dict__.get("home") if self.__dict__.get("_home_shown") or cur is None \
                        else self.pages[cur]
                    if p is not shown and p.winfo_manager():
                        p.grid_remove()
            if len(todo) > 1:
                self._warm_job = self.after(150, self._warm_next)
        except (tk.TclError, AttributeError, IndexError):
            pass

    def show_tab(self, i):
        prev = getattr(self, "cur_page", None)
        if prev is not None and prev != i and th.TABS[prev][0] == "edit":
            if not self._commit_editor():
                # the edits couldn't be applied: stay with them in Book Editor (they are still there)
                self.shelf.current = prev
                self.shelf.draw()
                return
        if self.__dict__.get("_switching"):
            # (2.4.0) another step asked for while one is being shown (a click or Ctrl+number meanwhile): next
            self.after_idle(lambda: self.shelf.select(i))
            return
        self._switching = True
        try:
            with shell.paint_held(self.__dict__.get("_pages_holder")):
                self._show_tab_now(i)
            self._settle(0.3)                   # (and painted now, all of it, before anything else happens)
        finally:
            self._switching = False

    def _show_tab_now(self, i):
        """(2.4.0) Everything a step needs before it is seen is done before it is shown - its words brought up to
        date, laid out, its side panels drawn - so it appears whole, at once (2.3.1 showed the page first and then
        filled it in: the screen changed several times over about a second on Windows)."""
        self.cur_page = i
        self._last_step = i                       # (2.4.0: Home's Continue comes back here)
        self._home_shown = False
        self._last_switch = time.monotonic()      # (2.2.0: the steps are made ready only while nobody is switching)
        if self.shelf.current != i or self.shelf.home:
            self.shelf.current, self.shelf.home = i, False
            self.shelf.draw()
        if th.TABS[i][0] == "src":
            self.update_source_note()
        if th.TABS[i][0] == "info" and "info_hints" in self.__dict__:
            self._refresh_info_pill()
            self._refresh_info_page()           # (its hints and sections at once: the page doesn't jump a moment later)
        if th.TABS[i][0] == "front" and "front_states" in self.__dict__:
            self._refresh_front_page()
            self._refresh_structure()
        self._show_page(self.pages[i])
        # Steps that show what was read from the source (title/author, contents, chapters, text) read it first
        if th.TABS[i][0] in ("info", "front", "chap", "edit") and not self.busy:
            self.after(50, self.auto_scan)
        if th.TABS[i][0] == "edit" and getattr(self, "editor", None) is not None:
            self.editor.on_show()
        if th.TABS[i][0] == "chap":
            self._toc_fit_soon()
            self._select_first_chapter()
        self._side_refresh()
        self._footer_mode()
        self._settle()
        self._refresh_panels_now()
        self._settle(0.25)

    def _settle(self, limit=0.5):
        """(2.4.0) Let the page finish laying itself out - words that wrap again at their real width, sizes that
        follow - before it is shown (at most limit seconds). Only the window's own drawing and sizing events and
        its idle work are run here; a click or key meanwhile waits for the next step (see show_tab)."""
        import _tkinter
        end = time.monotonic() + limit
        try:
            while time.monotonic() < end:
                n = 0
                while n < 400 and self.tk.dooneevent(_tkinter.WINDOW_EVENTS | _tkinter.DONT_WAIT):
                    n += 1
                self.update_idletasks()
                if n == 0:
                    break
        except tk.TclError:
            pass

    def _refresh_panels_now(self):
        """The side panels of the step in view drawn now (not a quarter of a second after it appeared)."""
        job = self.__dict__.get("_panels_job")
        if job:
            try:
                self.after_cancel(job)
            except (tk.TclError, ValueError):
                pass
        self._refresh_panels()

    def _footer_mode(self):
        """Back / Continue for the step that is open; the last step makes the printing files."""
        home = self._home_shown
        last = not home and self.cur_page == len(th.TABS) - 1
        self.back_btn.configure(text=T("Recent projects") if home else T("Back"))
        # (2.4.0) on Home with a book open, the footer's main button goes back to your step (it said New project,
        # which started a new book)
        self.next_btn.configure(text=(T("Continue") if self.book is not None else T("New project")) if home
                                else T("Continue"))
        if last:
            self.next_btn.pack_forget()
            if not self.build_btn.winfo_ismapped():
                self.build_btn.pack(side="left", padx=(10, 0))
        else:
            self.build_btn.pack_forget()
            if not self.next_btn.winfo_ismapped():
                self.next_btn.pack(side="left", padx=(10, 0))

    def go_back(self):
        if self._home_shown:
            self._recent_menu(self.back_btn)
        elif self.cur_page == 0:
            self.show_home()
        else:
            self.shelf.select(self.cur_page - 1)

    def go_next(self):
        if self._home_shown and self.book is not None:
            self.continue_work()
        elif self._home_shown:
            self.new_book()
            if not self.busy:
                self.shelf.select(0)
        elif self.cur_page < len(th.TABS) - 1:
            self.shelf.select(self.cur_page + 1)

    def _recent_menu(self, widget):
        m = tk.Menu(self, tearoff=0)
        recent = self.recent_projects()
        for p in recent:
            m.add_command(label=os.path.basename(p), command=lambda p=p: self.open_project(p))
        if recent:
            m.add_separator()
        m.add_command(label="Open project...", command=self.open_project_dialog)
        try:
            m.tk_popup(widget.winfo_rootx(), widget.winfo_rooty() - 10 - 24 * (len(recent) + 2))
        finally:
            m.grab_release()

    def toggle_log(self):
        """Show or hide the log of the last preview / build (above the bottom bar)."""
        if self.log_frame.winfo_ismapped():
            self.log_frame.pack_forget()
        else:
            self.log_frame.pack(side="bottom", fill="x", before=self.prog)

    def _wheel(self, e, delta=None):
        w = e.widget
        if isinstance(w, (tk.Text, tk.Listbox, ttk.Treeview)) or "popdown" in str(w) or self._dropdown_open():
            return                # never scroll the page out from under an open dropdown list
        if hasattr(w, "bf_wheel"):              # (a list that scrolls itself: Book Editor's pages & chapters)
            w.bf_wheel(e.delta if delta is None else delta)
            return
        a = getattr(w, "master", None)          # (inside a column that scrolls on its own: Print & Export's side)
        while a is not None and not isinstance(a, (tk.Tk, tk.Toplevel)):
            if hasattr(a, "bf_wheel"):
                if a.bf_wheel(e.delta if delta is None else delta) is not False:
                    return
                break                           # (it all fits: the step's page scrolls, as before)
            a = getattr(a, "master", None)
        try:
            if w.winfo_toplevel() is not self:
                return            # wheel over another window (e.g. the preview), not over the settings pages
        except (AttributeError, tk.TclError):
            pass
        if self._home_shown:
            self.home.wheel(e.delta if delta is None else delta)
        else:
            self.pages[getattr(self, "cur_page", 0)].wheel(e.delta if delta is None else delta)

    # ------------------------------------------------------------ the top bar's book card
    @staticmethod
    def short_size(name):
        m = re.search(r"\(([^()]*\d[^()]*)\)\s*$", name or "")
        return (m.group(1) if m else (name or "")).replace(" x ", " × ")

    def _fit_header_soon(self):
        if not self.__dict__.get("_head_job"):
            self._head_job = self.after_idle(self._fit_header)

    def _fit_header(self):
        """A narrow window: the top bar makes room step by step instead of cutting things off - first the tagline,
        then the Saved pill, then the buttons show their icons only (their words come back as a tooltip-free
        compact label), last the book card's lines are shortened. Every step is undone when there's room again."""
        self._head_job = None
        try:
            top, brand, acts, card = self._head_parts
            s = shell.scaling(self)
            width = top.winfo_width()
            if width <= 1:
                return
            need = lambda: brand.winfo_reqwidth() + acts.winfo_reqwidth() + card.winfo_reqwidth() + int(80 * s)
            for _ in range(5):
                self.update_idletasks()
                n = need()
                if n > width and self._head_level < 4:
                    self._head_need[self._head_level] = n
                    self._set_head_level(self._head_level + 1, width - (n - card.winfo_reqwidth()))
                elif self._head_level > 0 and width >= self._head_need.get(self._head_level - 1, 1 << 30):
                    self._set_head_level(self._head_level - 1, 0)
                else:
                    if self._head_level == 4:
                        self._set_head_level(4, width - (n - card.winfo_reqwidth()))
                    break
        except (tk.TclError, AttributeError, ValueError):
            pass

    def _set_head_level(self, level, card_room):
        self._head_level = level
        if level >= 1:
            self.tagline.pack_forget()
        elif not self.tagline.winfo_manager():
            self.tagline.pack(side="left", padx=(0, int(10 * shell.scaling(self))), before=self.tagline.master.
                              winfo_children()[-1])
        if level >= 2:
            self.proj_pill.grid_remove()
        else:
            self.proj_pill.grid()
        icons = level >= 3
        for b_ in self.head_btns:
            b_.configure(compound="image" if icons else "left")
        self.dark_btn.configure(text=("☀" if self.dark else "☾") if icons else
                                ("☀  Light mode" if self.dark else "☾  Dark mode"))
        self.update_btn.configure(text=self._update_label(short=icons))
        self._proj_short = card_room if level >= 4 else 0
        self._proj_sig = None
        self._refresh_header()

    BUILD_IGNORE = {"check_updates", "dark_mode", "open_when_done"}    # (they change nothing in the files made)

    def _build_key(self, s):
        """The book and every setting the printing files are made from (formats and output folder included), so a
        change after Generate takes Print & Export's tick away until the files are made again."""
        return ({k: v for k, v in s.items() if k not in self.BUILD_IGNORE}, self.__dict__.get("book_rev", 0))

    def _steps_done(self):
        """The steps that can honestly show a tick: Import Book once the source has been read (and hasn't changed
        since), Print & Export once the printing files were made from the book and settings as they are now. The
        other steps have no "finished" state BookForge could know, so they never show one."""
        done = set()
        try:
            s = self.collect()
            if self.book is not None and self.source_sig(s) == self.book_sig:
                done.add(th.tab_index("src"))
            built = self.__dict__.get("_built_state")
            if built and self.book is not None and built == self._build_key(s):
                done.add(th.tab_index("out"))
        except Exception:
            pass
        return done

    HOME_KEYS = ("title", "author", "page_size", "font_family", "body_size", "imp_layout", "fmt_impose", "title_page",
                 "toc", "the_end", "source_path", "source_mode")

    def _home_follow(self):
        """(2.4.0) Home's overview follows the book while it is shown (a project opened, a book read, a preview made,
        a save): checked with the top bar's card, about once a second, and redrawn only when something changed."""
        if not self.__dict__.get("_home_shown") or self.__dict__.get("home_ov") is None:
            return
        sig = self._home_sig_now()
        if sig is not None and sig != self.__dict__.get("_home_sig"):
            self._home_sig = sig
            self._refresh_home()
            self._side_refresh()
            self._footer_mode()

    def _home_sig_now(self):
        try:
            return (id(self.book) if self.book is not None else None, self.__dict__.get("book_rev", 0),
                    tuple(str(self.var(k).get()) for k in self.HOME_KEYS), self.unsaved, self.edited,
                    getattr(self, "project_path", None), getattr(self, "_last_pages", 0),
                    tuple(sorted(self._steps_done())), self.__dict__.get("_built_state") is not None,
                    bf_i18n.language())
        except (tk.TclError, AttributeError):
            return None

    def _refresh_header(self):
        try:
            self.shelf.set_done(self._steps_done())
        except (tk.TclError, AttributeError):
            pass
        self._home_follow()
        if self.__dict__.get("_exp"):
            bf_ui_exp.header(self)
        try:
            title = self.var("title").get().strip() or (self.book.title if self.book is not None else "")
            size = self.var("page_size").get()
            if size not in PAGE_SIZES or PAGE_SIZES.get(size) is None:
                size_txt = f"{self._raw('custom_w')} × {self._raw('custom_h')} in"
            else:
                size_txt = self.short_size(size)
            sig = (title, size_txt, self.book is not None and len(self.book.chapters), getattr(self, "_last_pages", 0),
                   self.unsaved, self.edited, getattr(self, "project_path", None), self.book is not None,
                   bf_i18n.language())
            if sig == self._proj_sig:
                return
            self._proj_sig = sig
            bits = []
            if self.book is not None and getattr(self.book, "fixed_pdf", ""):
                bits.append(T(f"PDF, {self.book.fixed_pages} pages"))
            elif self.book is not None:
                n = len([c for c in self.book.chapters if c.include and c.level == 1])
                bits.append(T("1 chapter") if n == 1 else T(f"{n} chapters"))
            if getattr(self, "_last_pages", 0) and self.book is not None:
                bits.append(T("{0} pages").format(self._last_pages))
            bits.append(size_txt)
            room = getattr(self, "_proj_short", 0)
            t_, sub_ = (title or T("Untitled book"))[:60], " · ".join(bits)
            if room:                          # (a very narrow window: both lines shortened with …)
                s_ = shell.scaling(self)
                room = max(int(60 * s_), room - int(70 * s_))
                t_ = shell.fit_text(self, t_, shell.ui(13, True), room)
                sub_ = shell.fit_text(self, sub_, shell.ui(11), room)
            self.proj_title.configure(text=t_)
            self.proj_sub.configure(text=sub_)
            path = getattr(self, "project_path", None)
            if self.book is None:
                pill, teal = "No book yet", False
            elif path and not self.unsaved:
                pill, teal = "Saved", True
            elif path:
                pill, teal = "Unsaved changes", False
            else:
                pill, teal = "Not saved", False
            self.proj_pill.teal = teal
            self.proj_pill.icon_name = "check" if teal else "info"
            self.proj_pill.set_text(pill)
            self.proj_lab.configure(text="|   " + (T(f"Project: {os.path.basename(path)}") if path else
                                                  T("Not saved as a project yet")))
        except (tk.TclError, AttributeError):
            pass

    # ------------------------------------------------------------ side panels (previews and summaries)
    def _panels_soon(self):
        job = self.__dict__.get("_panels_job")
        if job:
            try:
                self.after_cancel(job)
            except (tk.TclError, ValueError):
                pass
        self._panels_job = self.after(250, self._refresh_panels)

    def _refresh_panels(self):
        self._panels_job = None
        key = None if self._home_shown else th.TABS[getattr(self, "cur_page", 0)][0]
        for p in list(self.panels):
            if p.step == key:
                try:
                    p.refresh()
                except tk.TclError:
                    pass

    def panel(self, step, refresh):
        """Register a side panel's refresh (called when its step is shown and when settings change)."""
        class _P:
            pass
        p = _P()
        p.step, p.refresh = step, refresh
        self.panels.append(p)
        return p

    def _dropdown_open(self):
        """True while a dropdown list is open (its list is a separate little window named ...popdown)."""
        try:
            for p in self.tk.splitlist(self.tk.call("info", "commands", "*.popdown")):
                if int(self.tk.call("winfo", "ismapped", p)):
                    return True
        except (tk.TclError, ValueError):
            pass
        return False

    # ------------------------------------------------------------ 1. Import Book (redesigned in UI Phase 3)
    # What each kind of file is read as (bf_core.load_book goes by the file's extension; any other file is read as
    # plain text), and what it brings with it.
    SOURCE_KINDS = {".epub": (N_("EPUB e-book"), "rich"), ".docx": (N_("Word document"), "rich"),
                    ".html": (N_("Web page (HTML)"), "rich"), ".htm": (N_("Web page (HTML)"), "rich"),
                    ".xhtml": (N_("Web page (HTML)"), "rich"), ".md": (N_("Markdown text"), "md"),
                    ".markdown": (N_("Markdown text"), "md"), ".txt": (N_("Plain text"), "plain"),
                    ".pdf": (N_("PDF document"), "pdf")}
    SOURCE_LOOKS = {"rich": N_("Rich text: headings, italics, bold, pictures"),
                    "md": N_("Markdown: # headings, *italics*, **bold**"),
                    "plain": N_("Plain text: no formatting"),
                    "pdf_keep": N_("Fixed pages, printed as they are"),
                    "pdf_rebuild": N_("Text read from the PDF's pages"),
                    "paste": N_("Plain text, or Markdown when it uses # headings")}

    def _tab_source(self, t):
        C = th.C
        s = shell.scaling(self)
        self.stage_pill("Step 1 of 7", "info")
        t.columnconfigure(1, weight=0)
        # ---- Choose a source: a file (the large Browse area and the path) or text pasted here
        g = self.group(t, "Choose a source", icon="upload", desc="Pick your book's file, or paste its text.",
                       row=0, column=0, columnspan=2, tight=False, cols=1)
        g.columnconfigure(0, weight=1)
        mf = ttk.Frame(g, style=self.S("Card.TFrame"))
        mf.grid(row=0, column=0, sticky="we", pady=(0, 12))
        # (2.3.1: the second choice goes under the first when there's no room beside it - it ran off the card)
        shell.flow(mf, [ttk.Radiobutton(mf, text="A file (EPUB, PDF, Word .docx, TXT, Markdown, HTML)", value="file",
                                        variable=self.var("source_mode"), command=self._mode_changed,
                                        style=self.S("Card.TRadiobutton")),
                        ttk.Radiobutton(mf, text="Text I paste or type below", value="paste",
                                        variable=self.var("source_mode"), command=self._mode_changed,
                                        style=self.S("Card.TRadiobutton"))],
                   gap=24, row_gap=int(6 * s))
        fv = self.src_file_view = ttk.Frame(g, style=self.S("Card.TFrame"))
        fv.grid(row=1, column=0, sticky="we")
        fv.columnconfigure(0, weight=1)
        zone = tk.Canvas(fv, height=int(214 * s), highlightthickness=0, background=C["bg.surface"], cursor="hand2")
        zone.grid(row=0, column=0, sticky="we")
        self.drop_zone = zone
        self.src_btn = ttk.Button(zone, text="Browse...", command=self.browse_source,
                                  style=shell.button_style(self, "primary", C["bg.selected"]),
                                  image=shell.icon("folder", int(15 * s), C["text.on_button"]), compound="left")
        self._zone_tags = [shell.Tag(zone, x, bg=C["bg.selected"]) for x in ("EPUB", "PDF", "DOCX", "TXT", "MD", "HTML")]
        zone.bind("<Configure>", lambda e: self._draw_drop_zone())
        zone.bind("<Button-1>", lambda e: self.browse_source() if str(self.src_btn.cget("state")) != "disabled" else None)
        self.src_entry = ttk.Entry(fv, textvariable=self.var("source_path"), style=self.S("TEntry"))
        self.src_entry.grid(row=1, column=0, sticky="we", pady=(12, 0))
        self.hint(fv, 2, "Browse... reads the file straight away, and so does dropping a file on this step. A path "
                         "you type here is read when you go on, or when you press Re-read source." if self.dnd else
                         "Browse... reads the file straight away. A path you type here is read when you go on, or "
                         "when you press Re-read source.", span=1, pady=(6, 0))
        pv = self.src_paste_view = ttk.Frame(g, style=self.S("Card.TFrame"))
        pv.grid(row=1, column=0, sticky="nsew")
        pv.columnconfigure(0, weight=1)
        self.hint(pv, 0, "Mark chapters with “Chapter 1” lines or # headings. BookForge reads the text when you go "
                         "on, or when you press Re-read source.", span=1, pady=(0, 8))
        self.paste_frame = self.textbox(pv, "paste_text", height=16)
        self.paste_frame.grid(row=1, column=0, sticky="nsew")
        pv.grid_remove()
        # reading it: Re-read source and what the book is made from now
        tk.Frame(g, background=C["border.subtle"], height=1).grid(row=2, column=0, sticky="we", pady=(16, 12))
        rr = ttk.Frame(g, style=self.S("Card.TFrame"))
        rr.grid(row=3, column=0, sticky="we")
        rr.columnconfigure(1, weight=1)
        self.reread_btn = ttk.Button(rr, text="↻  Re-read source", style=self.S("TButton"),
                                     command=self.reread_source)
        self.reread_btn.grid(row=0, column=0, sticky="nw", padx=(0, 14))
        self.source_note = ttk.Label(rr, style=self.S("CardHint.TLabel"), justify="left")
        self.source_note.grid(row=0, column=1, sticky="we")
        self.wrap_to_width(self.source_note)
        try:
            self.texts["paste_text"].bind("<KeyRelease>", lambda e: self._note_soon(), add="+")
        except (KeyError, AttributeError):
            pass

        # ---- the import summary in the page itself, for a window too narrow for the side column
        self.imp_sets = []
        self.imp_main = self._import_summary(t, row=1, column=0, columnspan=2)
        self._page.side_listeners.append(lambda shown: self._fit_import_side())

        # ---- Source options: PDF files, pictures, the source's own look
        o = self.group(t, "Source options", icon="file", desc="How BookForge uses a PDF, and what it brings over "
                                                               "from the source besides the words.",
                       row=2, column=0, columnspan=2, tight=False, cols=1)
        o.columnconfigure(0, weight=1)
        pf = ttk.Frame(o, style=self.S("Card.TFrame"))
        pf.grid(row=0, column=0, sticky="we")
        pf.columnconfigure(1, weight=1)
        ttk.Label(pf, text="PDF files:", style=self.S("CardStrong.TLabel")).grid(row=0, column=0, sticky="w")
        pcb = ttk.Combobox(pf, state="readonly", width=30, style=self.S("TCombobox"))
        pcb._bf_choices = bf_i18n.Choices(pcb, self.var("pdf_mode"), PDF_MODES)
        pcb.grid(row=0, column=1, sticky="w", padx=(8, 0))
        self._trace_once("pdf_mode", self._pdf_mode_changed)
        for i, (name, text) in enumerate((
                (PDF_MODES[0], N_("BookForge prints the PDF's own pages exactly as they look, scanned pages too. The "
                               "text can't be edited or restyled. Use it when the PDF already looks right.")),
                (PDF_MODES[1], N_("BookForge reads the text out of the PDF, so you can edit it and change its fonts, "
                               "sizes and page size like any other book. PDFs keep lines, not paragraphs: check "
                               "the chapters and text afterwards.")))):
            row = ttk.Frame(o, style=self.S("Card.TFrame"))
            row.grid(row=1 + i, column=0, sticky="we", pady=(10 if i == 0 else 6, 0))
            row.columnconfigure(1, weight=1)
            ttk.Label(row, text="•", style=self.S("CardAccent.TLabel")).grid(row=0, column=0, sticky="nw",
                                                                             padx=(2, 8))
            lab = ttk.Label(row, text=T(name) + " — " + T(text), style=self.S("CardHint.TLabel"),
                            justify="left")
            lab.grid(row=0, column=1, sticky="we")
            self.wrap_to_width(lab)
        of = ttk.Frame(o, style=self.S("Card.TFrame"))           # scanned pages: OCR with Tesseract (Phase 9)
        of.grid(row=3, column=0, sticky="we", pady=(12, 0))
        of.columnconfigure(3, weight=1)
        ttk.Checkbutton(of, text=T("Recognize text in scanned pages (OCR)"), variable=self.var("pdf_ocr"),
                        style=self.S("Card.TCheckbutton")).grid(row=0, column=0, sticky="w")
        ttk.Label(of, text="Language:", style=self.S("Card.TLabel")).grid(row=0, column=1, sticky="w", padx=(12, 6))
        ocb = ttk.Combobox(of, state="readonly", width=12, style=self.S("TCombobox"))
        ocb._bf_choices = bf_i18n.Choices(ocb, self.var("ocr_lang"), bf_ocr.OCR_LANGUAGES)
        ocb.grid(row=0, column=2, sticky="w")
        self.ocr_note = ttk.Label(of, style=self.S("CardHint.TLabel"), justify="left")
        self.ocr_note.grid(row=1, column=0, columnspan=4, sticky="we", pady=(4, 0))
        self.wrap_to_width(self.ocr_note)
        self._ocr_note()
        tk.Frame(o, background=C["border.subtle"], height=1).grid(row=4, column=0, sticky="we", pady=(14, 10))
        self._check_hint(o, 5, "Include pictures from the source", "include_images",
                         "Prints the source's pictures where they are in the text (EPUB, Word, web pages, Markdown "
                         "and rebuilt PDFs). Off: the words only.")
        self._check_hint(o, 6, "Keep the source's own fonts, sizes, colours and alignment", "keep_format",
                         "Keeping the source's look: words the source set in another font, size or colour, and "
                         "centred, right-aligned or indented paragraphs, look that way in the book too. Normal text "
                         "follows your Page Design settings. Works for Word, EPUB/HTML and rebuilt PDF files.")

        # ---- Text cleanup & section breaks (closed in Guided mode, like every step's extra settings)
        d = self.group(t, "Text cleanup & section breaks", icon="settings", row=3, column=0, columnspan=2,
                       advanced=True, closed_text=N_("Show options ⌄"),
                       desc="What BookForge leaves out or keeps while it reads the source. The file itself is "
                            "never changed. A change is used the next time the source is read.")
        self.columns(d, 2)
        ttk.Label(d, text="Text cleanup", style=self.S("CardStrong.TLabel")).grid(row=0, column=0, sticky="w",
                                                                                 pady=(0, 6))
        cleanup = (
            (N_("Remove Gutenberg / Standard Ebooks / AO3 boilerplate"), "strip_gutenberg",
             N_("Leaves out the licence and notes that Project Gutenberg and Standard Ebooks add, and the AO3 site "
             "around a saved work page.")),
            (N_("Skip the source's own contents list"), "skip_contents",
             N_("Leaves out the book's own contents page. BookForge makes its own (Book Structure step).")),
            (N_("Skip cover-image page"), "skip_cover",
             N_("EPUB: leaves out the first page when it holds only a picture (usually the cover).")),
            (N_("Keep text before the first chapter"), "keep_front_text",
             N_("Keeps text that comes before chapter 1, such as a note with no chapter heading. Off: it is left out.")),
            (N_("Drop empty chapters"), "drop_empty",
             N_("Leaves out chapters that have a heading but no text.")),
            (N_("Keep line breaks inside paragraphs (poetry)"), "preserve_breaks",
             N_("Text files and pasted text: keeps each line of a poem or song on its own line instead of joining "
             "them into one paragraph.")))
        for i, (text, key, hint) in enumerate(cleanup):
            cell = ttk.Frame(d, style=self.S("Card.TFrame"))
            cell.grid(row=1 + i // 2, column=i % 2, sticky="nwe", padx=(0, 16) if i % 2 == 0 else 0, pady=(0, 8))
            cell.columnconfigure(0, weight=1)
            self._check_hint(cell, 0, text, key, hint)
        tk.Frame(d, background=C["border.subtle"], height=1).grid(row=4, column=0, columnspan=2, sticky="we",
                                                                  pady=(6, 10))
        ttk.Label(d, text="Section breaks", style=self.S("CardStrong.TLabel")).grid(row=5, column=0, sticky="w",
                                                                                   pady=(0, 2))
        self.hint(d, 6, "A section break is the gap between two scenes. How it looks in the book is set on the "
                        "Page Design step (“Section breaks print as”).", pady=(0, 8))
        sb = ttk.Frame(d, style=self.S("Card.TFrame"))
        sb.grid(row=7, column=0, columnspan=2, sticky="we")
        sb.columnconfigure(1, weight=1)
        self.entry(sb, 0, "Markers this text uses", "scene_markers", 50)
        hl = ttk.Label(sb, text="Comma-separated. Any paragraph that is just one of these becomes a centred "
                                "section break.", style=self.S("CardHint.TLabel"), justify="left")
        hl.grid(row=1, column=1, sticky="we", padx=6)
        self.wrap_to_width(hl)          # (2.3.1: wraps instead of being cut off)
        self.check(sb, 2, "Also treat lines made only of symbols (~~~, ***, •••) as section breaks",
                   "scene_symbols")
        lk = ttk.Frame(d, style=self.S("Card.TFrame"))
        lk.grid(row=8, column=0, columnspan=2, sticky="we", pady=(12, 0))
        lk.columnconfigure(0, weight=1)
        lab = ttk.Label(lk, text="How a text file is split into paragraphs, and how chapters are found, are set "
                                 "on the Chapters & Contents step.", style=self.S("CardHint.TLabel"),
                        image=shell.icon("info", int(13 * s), C["text.faint"]), compound="left", justify="left")
        lab.grid(row=0, column=0, sticky="we")
        self.wrap_to_width(lab)
        ttk.Button(lk, text="Chapters & Contents →", style=self.S("TButton"),
                   command=lambda: self.shelf.select(th.tab_index("chap"))).grid(row=0, column=1, sticky="e",
                                                                               padx=(12, 0))

        # ---- How importing works (plain words for a first book)
        h = self.group(t, "How importing works", icon="help", collapsible=True, row=4, column=0, columnspan=2,
                       opened=self.experience.get() != "advanced", closed_text=N_("Show ⌄"),
                       desc="File types, chapters, the source's look and PDF files, in plain words.")
        h.columnconfigure(0, weight=1)
        for i, (q, a) in enumerate((
                (N_("What happens when you import"),
                 N_("BookForge reads your file and finds its chapters, keeping the text word for word. Your file is "
                 "never changed. Then you check the details and chapters, design the pages, preview and print.")),
                (N_("Which files keep their formatting"),
                 N_("Word (.docx), EPUB and web pages (HTML) bring their headings, italics, bold and pictures. "
                 "Markdown brings # headings, *italics* and **bold**. A plain text file has no formatting. A PDF "
                 "either keeps its pages exactly, or is rebuilt from its text.")),
                (N_("Finding chapters"),
                 N_("BookForge starts a new chapter at each chapter heading: a heading in the file, or a line such as "
                 "“Chapter 1” or “Part One”. Check the result on Chapters & Contents, where you can also change "
                 "how chapters are found.")),
                (N_("When to keep the source's look"),
                 N_("Tick “Keep the source's own fonts, sizes, colours and alignment” when special fonts, colours or "
                 "centred lines matter (a letter, a poem, a fan work's skin). Leave it off for an even look "
                 "made from your Page Design settings.")),
                (N_("PDF: keep the pages, or rebuild"),
                 N_("Keep the pages when the PDF already looks the way it should print, or it is a scan. Rebuild when "
                 "you want to change its text, fonts or page size, then check the chapters.")),
                (N_("What the cleanup settings change"),
                 N_("They decide what is left out or kept while the source is read: publishers' notes, a contents "
                 "page, a cover page, text before chapter 1, empty chapters, line breaks and section breaks. "
                 "They never change your file.")))):
            ttk.Label(h, text=q, style=self.S("CardStrong.TLabel")).grid(row=2 * i, column=0, sticky="w",
                                                                        pady=(8 if i else 0, 2))
            self.hint(h, 2 * i + 1, a, span=1, pady=(0, 2))

        # ---- side: the import summary and what comes next
        side = self._page.side
        self.imp_side = self._import_summary(side, row=0, column=0)
        g = self.group(side, "What happens next?", icon="info", row=1, column=0)
        self.imp_next = g.card
        side.bind("<Configure>", lambda e: self._fit_import_side(), add="+")
        for i, txt in enumerate(("BookForge reads the file and finds the chapters.",
                                 "You check the book details, structure and chapters.",
                                 "You design the pages, preview the book, then print or export.")):
            ttk.Label(g, text=f"{i + 1}", style=self.S("CardAccent.TLabel"), width=2).grid(row=i, column=0, sticky="nw",
                                                                                         pady=4)
            self.hint(g, i, txt, c=1, span=1, pady=4)
        self.panel("src", self._refresh_import_summary)
        self._mode_changed()
        self._drop_on = False
        self._drop_targets(self._page)          # a file dropped anywhere on this step (Browse area, summary...)

    def _fit_import_side(self):
        """The side column doesn't scroll: the Import summary is shown there only when all of it fits (else the
        copy in the page is shown), and "What happens next?" only when it fits under it."""
        try:
            side = self.imp_side.card.master
            page = side.master.master
            H = side.winfo_height()
            if H <= 1:
                return
            pad = int(14 * shell.scaling(self))
            need = self.imp_side.card.winfo_reqheight() + pad
            fits = page._side_shown and need <= H
            was_above = self.imp_side.card.winfo_ismapped()
            (self.imp_side.card.grid if fits else self.imp_side.card.grid_remove)()
            (self.imp_main.card.grid_remove if fits else self.imp_main.card.grid)()
            room = H - (need if fits else 0)
            nxt = self.imp_next
            # (2.3.1: only while the summary is above it - alone in the column it always has room; a measurement
            # taken with the summary above it hid it for good after a language change on a 1366 x 768 screen)
            if was_above and nxt.winfo_ismapped() and nxt.winfo_y() + nxt.winfo_height() > H:
                self._imp_next_cut = (H, need)  # (its lines wrapped once shown: too tall after all here)
            cut_h, cut_need = self.__dict__.get("_imp_next_cut", (0, 0))
            ok = page._side_shown and nxt.winfo_reqheight() <= room and (not fits or H > cut_h or need < cut_need)
            if ok and not nxt.winfo_ismapped():
                self.after(200, self._fit_import_side)      # (check again once its lines have wrapped)
            (nxt.grid if ok else nxt.grid_remove)()
        except (AttributeError, tk.TclError):
            pass

    def _check_hint(self, parent, r, text, key, hint):
        """A check box with a line of explanation under it (both in one grid cell row pair)."""
        cb = ttk.Checkbutton(parent, text=T(text), variable=self.var(key), style=self.S("Card.TCheckbutton"))
        cb.grid(row=2 * r, column=0, sticky="we")
        self.wrap_button(cb)            # (2.3.1: wraps instead of being cut off)
        lab = ttk.Label(parent, text=hint, style=self.S("CardHint.TLabel"), justify="left")
        lab.grid(row=2 * r + 1, column=0, sticky="we", padx=(int(26 * shell.scaling(self)), 0), pady=(1, 6))
        self.wrap_to_width(lab)
        return lab

    def _import_summary(self, parent, **grid):
        """The Import summary card (the side column, and a copy in the page for narrow windows): only what BookForge
        really knows - the file chosen, what it is read as, whether and how it was read, and the counts of the book
        it made."""
        C = th.C
        s = shell.scaling(self)
        g = self.group(parent, "Import summary", icon="file", desc="What BookForge found in your source",
                       tight=False, cols=1, **grid)
        g.columnconfigure(0, weight=1)
        w = {"card": g.card}
        fb = shell.Panel(g, "src.Raised.TFrame", fill=C["bg.surface_alt"], border="", radius=9, pad=(12, 12))
        fb.grid(row=0, column=0, columnspan=2, sticky="we", pady=(0, 6))
        fb.body.columnconfigure(1, weight=1)
        tk.Label(fb.body, image=shell.icon("book", int(28 * s), C["accent.primary"]), background=C["bg.surface_alt"],
                 bd=0).grid(row=0, column=0, rowspan=2, padx=(0, 12))
        w["file"] = ttk.Label(fb.body, style="src.RaisedText.TLabel")
        w["file"].grid(row=0, column=1, sticky="w")
        w["kind"] = ttk.Label(fb.body, style="src.RaisedHint.TLabel", justify="left")
        w["kind"].grid(row=1, column=1, sticky="we")
        self.wrap_to_width(w["kind"])
        w["rows"] = {k: self.summary_row(g, 1 + i, txt, last=i == 4) for i, (k, txt) in enumerate((
            ("chapters", "Detected chapters"), ("pictures", "Pictures"), ("words", "Words"),
            ("format", "Formatting in the file"), ("look", "Text formatting")))}
        w["notice"] = self.notice(g, "", "", row=6, column=0, columnspan=2, pady=(10, 0))
        w["warn"] = ttk.Label(g, style=self.S("CardHint.TLabel"), justify="left", foreground=C["text.warm"])
        w["warn"].grid(row=7, column=0, columnspan=2, sticky="we", pady=(8, 0))
        self.wrap_to_width(w["warn"])
        w["notes"] = ttk.Label(g, style=self.S("CardHint.TLabel"), justify="left")
        w["notes"].grid(row=8, column=0, columnspan=2, sticky="we", pady=(8, 0))
        self.wrap_to_width(w["notes"])
        self.imp_sets.append(w)
        g.card.imp = w
        return g

    def _draw_drop_zone(self):
        z = getattr(self, "drop_zone", None)
        if z is None:
            return
        C = th.C
        s = shell.scaling(self)
        try:
            W, H = z.winfo_width(), z.winfo_height()
            if W < 100:
                return
            z.delete("all")
            r = int(12 * s)
            hover = self.__dict__.get("_drop_on", False)        # a file is being dragged over the step
            z.create_image(0, 0, anchor="nw", image=shell.rounded(W, H, r, C["bg.hover"] if hover else C["bg.selected"],
                                                                  None, C["bg.surface"]))
            acc, d = C["accent.primary"], (() if hover else (7, 5))
            for x0, y0, x1, y1 in ((r, 1, W - r, 1), (r, H - 2, W - r, H - 2), (1, r, 1, H - r), (W - 2, r, W - 2, H - r)):
                z.create_line(x0, y0, x1, y1, fill=acc, width=2, dash=d)
            for x, y, st in ((1, 1, 90), (W - 2 * r - 2, 1, 0), (1, H - 2 * r - 2, 180), (W - 2 * r - 2, H - 2 * r - 2, 270)):
                z.create_arc(x, y, x + 2 * r, y + 2 * r, start=st, extent=90, style="arc", outline=acc, width=2)
            cx = W / 2
            z.create_image(cx, int(40 * s), image=shell.icon("upload", int(40 * s), acc))
            title = (T("Drop it to read this file") if hover else T("Drop your book file here")) if self.dnd else \
                T("Choose your book file")
            z.create_text(cx, int(82 * s), text=title, fill=C["text.primary"], font=shell.ui(21, True))
            sub = T("Or click Browse, or type the file's path below. Or paste your own text.") if self.dnd else \
                T("Click Browse, or type the file's path below. Or paste your own text.")
            z.create_text(cx, int(107 * s), text=sub, fill=C["text.muted"], font=shell.ui(12), width=W - 40)
            z.create_window(cx, int(143 * s), window=self.src_btn)
            tags = self._zone_tags
            widths = [int(t.cget("width")) for t in tags]
            x = cx - (sum(widths) + 6 * (len(tags) - 1)) / 2
            for t, w in zip(tags, widths):
                z.create_window(x, int(186 * s), window=t, anchor="w")
                x += w + 6
        except tk.TclError:
            pass

    def _source_kind(self, s):
        """(what the source is read as, its formatting key) - from the same rule bf_core.load_book uses."""
        if s.get("source_mode") == "paste":
            return T("Pasted text"), "paste"
        ext = os.path.splitext(s.get("source_path") or "")[1].lower()
        name, look = self.SOURCE_KINDS.get(ext, (None, "other"))
        if look == "pdf":
            look = "pdf_rebuild" if s.get("pdf_mode") == PDF_MODES[1] else "pdf_keep"
            return T(name) + " · " + T(s.get("pdf_mode") or PDF_MODES[0]), look
        if name is None:
            return T("Read as plain text") + (f" ({ext})" if ext else ""), "other"
        return T(name), look

    def _refresh_import_summary(self):
        """Import summary: real values only. Before the source is read the counts show a dash; a value BookForge
        can't know is never guessed."""
        if not getattr(self, "imp_sets", None):
            return
        s = self.collect()
        book = self.book
        paste = s.get("source_mode") == "paste"
        kind, look = self._source_kind(s)
        size = ""
        if paste:
            name = T("Pasted text")
            n = len((s.get("paste_text") or "").split())
            size = T(f"{n:,} words typed or pasted") if n else T("The paste box is empty")
            kind = ""
        elif s.get("source_path"):
            p = s["source_path"]
            name = os.path.basename(p)
            try:
                b = os.path.getsize(p)
                size = "%.1f MB" % (b / 1048576) if b >= 1048576 else "%d KB" % max(1, b // 1024)
            except OSError:
                size = T("File not found")
        else:
            name, kind = T("No file chosen yet"), T("EPUB, PDF, Word, TXT, Markdown or HTML")
        line2 = " · ".join(x for x in (kind, size) if x)
        state = self.__dict__.get("_import_state")
        busy = self.busy and getattr(self, "mode", "") == "scan"
        changed = book is not None and self.source_sig(s) != self.book_sig
        chosen = paste or bool((s.get("source_path") or "").strip())
        read_before = book is not None
        if changed and not self.edited:
            book = None                 # (the book read before belongs to another source: it is read again)
        if book is not None and not getattr(book, "fixed_pdf", ""):
            chs = [c for c in book.chapters if c.level == 1]
            pics = sum(1 for c in book.chapters for b in c.blocks if b.kind == "image") + \
                sum(1 for b in book.front_blocks if b.kind == "image")
            words = sum(len(plain(b.text).split()) + sum(len(plain(l).split()) for l in b.lines)
                        for c in book.chapters for b in c.blocks)
            vals = {"chapters": str(len(chs)), "words": f"{words:,}",
                    "pictures": str(pics) if s.get("include_images") else T("Not included (Source options)")}
        elif book is not None:
            vals = {"chapters": T("(kept as pages)"), "pictures": "—", "words": "—"}
        else:
            vals = {"chapters": "—", "pictures": "—", "words": "—"}
        vals["format"] = ("—" if not chosen else T(self.SOURCE_LOOKS[look]) if look in self.SOURCE_LOOKS else
                          T("Plain text: no formatting"))
        vals["look"] = T("Kept from the source") if s.get("keep_format") else T("Your Page Design settings")
        problem = None if busy else self.source_problem(s)
        if not chosen and not busy:
            title, text = T("Nothing chosen yet"), T(problem or "")
        elif busy:
            title, text = T("Reading the source…"), T("This takes a moment (longer for a PDF read with OCR).")
        elif problem and not (book is not None and not changed):
            title, text = T("Can't read the source yet"), T(problem)
        elif state and state[0] == "error" and (book is None or changed):
            title, text = T("The source couldn't be read"), T(state[1]).split("\n")[0][:240]
        elif state and state[0] == "scanned_pdf" and (book is None or changed):
            title, text = T("Scanned pages"), T(state[1])
        elif state and state[0] == "cancelled" and (book is None or changed):
            title, text = T("Reading was cancelled"), T("The book wasn't changed.")
        elif not read_before:
            title, text = T("Nothing read yet"), T("BookForge reads the source when you continue, or press Re-read "
                                                  "source.")
        elif changed and self.edited:
            title, text = T("The source has changed"), T("Your edited book is kept until you choose: Re-read source "
                                                         "starts again from the source.")
        elif changed:
            title, text = T("The source has changed"), T("It will be read again when you go on.")
        elif getattr(book, "fixed_pdf", ""):
            title, text = T("✓ Source read"), T(f"A PDF of {book.fixed_pages} pages, printed as they are.")
        else:
            title, text = T("✓ Source read"), T("Your chapters and text are ready for review.")
        warn = []
        if not paste and look == "other" and chosen:
            warn.append(T("BookForge doesn't know this kind of file, so it reads it as plain text."))
        if s.get("keep_format") and look in ("plain", "md", "paste", "other", "pdf_keep"):
            warn.append(T("This source has no fonts, sizes or colours of its own to keep, so its text uses your Page "
                          "Design settings."))
        if book is not None and not busy and book_problem(book):
            warn.append(T("Every chapter is left out: bring chapters back on the Chapters & Contents step.")
                        if book.chapters and not book.active() else
                        T("No chapter has any text or pictures, so there is nothing to print."))
        if self.__dict__.get("_drop_note") and not changed:
            warn.append(self._drop_note)
        notes = list(self.__dict__.get("_scan_notes") or []) if book is not None and not changed else []
        note_text = ""
        if notes:                       # (what the reading itself reported, as in the Log)
            note_text = T("Notes from reading the source:") + "\n" + "\n".join("• " + T(n) for n in notes[:3])
            if len(notes) > 3:
                note_text += "\n" + T(f"{len(notes) - 3} more notes in the Log.")
        for w in self.imp_sets:
            try:
                w["file"].configure(text=shell.fit_text(self, name, shell.ui(13, True), int(250 * shell.scaling(self))))
                w["kind"].configure(text=line2)
                for k, v in vals.items():
                    w["rows"][k].configure(text=v)
                w["notice"].title.configure(text=title)
                w["notice"].text.configure(text=text)
                w["warn"].configure(text="\n".join("⚠  " + x for x in warn))
                (w["warn"].grid if warn else w["warn"].grid_remove)()
                w["notes"].configure(text=note_text)
                (w["notes"].grid if note_text else w["notes"].grid_remove)()
            except tk.TclError:
                pass
        self.after_idle(self._fit_import_side)

    # ------------------------------------------------------------ 2. Book Details (redesigned in UI Phase 4)
    def _tab_info(self, t):
        C = th.C
        s = shell.scaling(self)
        self.info_pill = self.stage_pill("No source yet", "info")
        t.columnconfigure(1, weight=0)
        # ---- Book information: the four lines, what each blank one uses, the title page's own formatting
        g = self.group(t, "Book information", icon="book", desc="Used on the title page and in the e-book, Word and "
                       "web page files. Leave a box blank to use the source's own.", row=0, column=0, columnspan=2,
                       tight=False)
        self.columns(g, 2)
        self.info_hints = {}
        for i, (key, text) in enumerate((("title", "Title"), ("subtitle", "Subtitle"), ("author", "Author line"),
                                         ("credit", "Extra credit line"))):
            e = self.fentry(g, i // 2, i % 2, text, key, pad=i % 2 == 0)
            e.master.grid_configure(sticky="nwe")      # (a hint under one box doesn't push its neighbour down)
            lab = ttk.Label(e.master, style=self.S("CardHint.TLabel"), justify="left")
            lab.grid(row=2, column=0, columnspan=2, sticky="we", pady=(4, 0))
            self.wrap_to_width(lab)
            self.info_hints[key] = lab
        tk.Frame(g, background=C["border.subtle"], height=1).grid(row=2, column=0, columnspan=2, sticky="we",
                                                                  pady=(4, 12))
        tf = ttk.Frame(g, style=self.S("Card.TFrame"))
        tf.grid(row=3, column=0, columnspan=2, sticky="we")
        tf.columnconfigure(1, weight=1)
        ttk.Button(tf, text="Edit the title page with formatting...", style=self.S("TButton"),
                   image=shell.icon("edit", int(14 * s), C["text.muted"]), compound="left",
                   command=lambda: self.edit_section("title")).grid(row=0, column=0, sticky="nw")
        self.title_note = ttk.Label(tf, style=self.S("CardHint.TLabel"), justify="left")
        self.title_note.grid(row=0, column=1, sticky="we", padx=(10, 0))
        self.wrap_to_width(self.title_note)

        # ---- the two optional pages: closed while empty (nothing is added by opening them)
        self.matter_notes, self.matter_states = {}, {}
        self.matter_cards, self._matter_had = {}, {}
        d = self.group(t, "Dedication", icon="edit", collapsible=True, row=1, column=0, columnspan=2, cols=1,
                       opened=False, closed_text=N_("Add ⌄"),
                       desc=self.MATTER_DESC["dedication"])
        self.matter_cards["dedication"] = d.card
        d.columnconfigure(0, weight=1)
        self.hint(d, 0, "Type it here. A blank line starts a new paragraph. Leave the box empty and there is no "
                        "dedication page.", span=1, pady=(0, 6))
        self.textbox(d, "dedication", height=4).grid(row=1, column=0, columnspan=2, sticky="nsew")
        self._matter_row(d, 2, "dedication")
        n = self.group(t, "Additional front page", icon="layers", collapsible=True, row=2, column=0,
                       columnspan=2, opened=False, closed_text=N_("Add ⌄"),
                       desc=self.MATTER_DESC["note"])
        self.matter_cards["note"] = n.card
        self.columns(n, 2)
        self.fentry(n, 0, 0, "Heading", "note_title")
        self.fcombo(n, 0, 1, "Place it", "note_place", ["After contents", "Before contents"], pad=False)
        self.hint(n, 1, T("Before contents: just before the contents page. After contents: just after it, before "
                          "chapter 1. The page is printed when it has a heading or text.") + " " +
                  T("Book Editor lists it as “Extra front page”."), pady=(0, 8))
        self.textbox(n, "note_text", height=7).grid(row=2, column=0, columnspan=2, sticky="nsew", pady=(0, 4))
        self._matter_row(n, 3, "note")
        more = ttk.Label(t, text="The title page on or off, the bookplate and the contents page: Book Structure "
                                 "step.", style=self.S("PageHint.TLabel"), justify="left")
        more.grid(row=3, column=0, columnspan=2, sticky="we", padx=4)
        self.wrap_to_width(more)

        # ---- the preview: the real page from the last preview (Update preview makes it), or a labelled sample
        side = self._page.side
        side.rowconfigure(0, weight=1)
        pages = (("title", N_("Title page")), ("dedication", N_("Dedication")), ("note", N_("Extra page")))
        self.info_panel = PagePanel(self, side, "info", "title", "Title Page Preview",
                                    "Your title page and the optional pages, as they will print", choices=pages)
        # a narrow window has no side column: the same preview then comes at the end of the page
        self.info_panel_main = PagePanel(self, t, "info", "title", "Title Page Preview",
                                         "Your title page and the optional pages, as they will print", row=4,
                                         choices=pages)

        def side_shown(shown):
            try:
                (self.info_panel_main.card.grid_remove if shown else self.info_panel_main.card.grid)()
            except tk.TclError:
                pass
        self._page.side_listeners.append(side_shown)
        side_shown(self._page._side_shown)
        self.panel("info", self._refresh_info_pill)
        self.panel("info", self._refresh_info_page)

    MATTER_DESC = {"dedication": N_("Optional. A short personal message, on a page of its own after the title page."),
                   "note": N_("Optional. An introduction, a note about the author or this edition... with its own "
                              "heading.")}

    def _refresh_info_pill(self):
        self.info_pill.set_text("Source imported" if self.book is not None else "No source yet",
                                "check" if self.book is not None else "info")

    def _refresh_info_page(self):
        """What each blank box uses, the title page's state, and the optional pages: opened when they get content,
        and saying whether they are printed (from the same rules the book is made with)."""
        if not getattr(self, "info_hints", None):
            return
        s = self.collect()
        book = self.book
        src = {k: (getattr(book, k, "") or "").strip() if book is not None and not getattr(book, "fixed_pdf", "")
               else "" for k in ("title", "subtitle", "author", "credit")}
        filled = self.__dict__.get("autofilled") or {}
        for key, lab in self.info_hints.items():
            v = (s.get(key) or "").strip()
            if v and v == (filled.get(key) or "").strip():
                txt = T("Filled in from your source. Type to change it.")
            elif v:
                txt = ""
            elif src.get(key):
                txt = T("Blank: the source's own is used:") + " “" + src[key][:80] + "”"
            elif key == "credit":
                txt = T('e.g. "Translated by Edgar Taylor"  or  "Illustrated by ..."')
            elif key == "title" and book is not None:
                txt = T("Blank: the book is called “Untitled”.")
            else:
                txt = T("Optional.")
            try:
                lab.configure(text=txt)
                (lab.grid if txt else lab.grid_remove)()
            except tk.TclError:
                pass
        fixed = book is not None and bool(getattr(book, "fixed_pdf", ""))
        if fixed:
            note = T("This PDF's pages are printed as they are: BookForge adds no title page, dedication or extra "
                     "page to it.")
        elif not s.get("title_page"):
            note = T("The title page is off (Book Structure step): these lines are still used in the e-book, Word "
                     "and web page files.")
        elif book is not None and self.section_edited("title"):
            note = T("Formatted in Book Editor: these boxes still set its words, and Book Editor keeps their fonts, "
                     "sizes and alignment.")
        else:
            note = T("Opens the title page in Book Editor, for fonts, sizes, bold, italics and alignment.")
        try:
            self.title_note.configure(text=note)
        except tk.TclError:
            pass
        for key, card in self.matter_cards.items():
            if book is not None:
                has = not self.section_off(key)          # (the rule the book is made with)
            else:
                has = bool((s.get(self.MATTER_BOXES[key]) or "").strip()) or \
                    (key == "note" and bool((s.get("note_title") or "").strip()))
            if self._matter_had.get("_book") is not book:
                card.set_open(has)                      # another book: open what has words, close what hasn't
            elif has and not self._matter_had.get(key):
                card.set_open(True)                     # (it got content: show it; closing it again is up to you)
            self._matter_had[key] = has
            card._closed_text = N_("Show ⌄") if has else N_("Add ⌄")
            if not card.opened:
                card.toggle_btn.set_text(card._closed_text)
            if fixed:
                state = T("Not printed: a PDF kept as it is gets no added pages.")
            elif not has:
                state = T("Not added: no dedication page is printed." if key == "dedication" else
                          "Not added: no extra page is printed.")
            elif key == "dedication":
                state = T("Added: it is printed.")
            else:
                state = T("Added: printed before the contents." if s.get("note_place") == "Before contents" else
                          "Added: printed after the contents.")
            try:
                card.desc.configure(text=T(self.MATTER_DESC[key]) + " " + state)
            except (AttributeError, tk.TclError):
                pass
        self._matter_had["_book"] = book

    # ------------------------------------------------------------ 3. Book Structure (redesigned in UI Phase 5)
    def _tab_front(self, t):
        C = th.C
        self.stage_pill("Front matter + Back matter", "info")
        t.columnconfigure(1, weight=0)
        self.front_states, self.blank_msgs, self.blank_hints = {}, {}, {}

        # ---- the beginning of the book, in print order
        g = self.group(t, "Beginning of the book", icon="book", tag="In print order", row=0, column=0, columnspan=2,
                       tight=False, cols=1)
        r, st = self._struct_row(g, 0, "book", "Title page", key="title_page",
                                 go=("Book Details", "info"))
        self.front_states["title_page"] = st
        self._design_choice(r, "title")
        r, st = self._struct_row(g, 1, "file", "Bookplate (“This book belongs to”)")
        self.front_states["bookplate"] = st
        bp = ttk.Frame(r, style=self.S("Card.TFrame"))
        bp.grid(row=2, column=2, columnspan=2, sticky="we", pady=(8, 0))
        self.columns(bp, 2)
        self.fcombo(bp, 0, 0, "Where it is printed", "bookplate", ["On title page", "Separate page", "None"],
                    term="bookplate")
        self.fentry(bp, 0, 1, "Bookplate wording", "bookplate_text", pad=False)
        r, st = self._struct_row(g, 2, "edit", "Dedication", go=("Book Details", "info"))
        self.front_states["dedication"] = st
        r, st = self._struct_row(g, 3, "layers", "Additional front page", go=("Book Details", "info"))
        self.front_states["note"] = st
        r, st = self._struct_row(g, 4, "list", "Contents page", key="toc")
        self.front_states["toc"] = st
        self._design_choice(r, "contents")
        r, st = self._struct_row(g, 5, "file", "Text before chapter 1",
                                 act=("Edit in Book Editor...", lambda: self.edit_section("front_text")))
        self.front_states["front_text"] = st
        self._blank_pages_row(g, 6, "start", "Blank pages at the beginning", last=True)

        # ---- the contents page's own settings (and Edit contents)
        c = self.group(t, "Contents page", icon="list", desc="How the contents page looks. Its entries come from the "
                       "chapters; Edit contents changes them one by one.", row=1, column=0, columnspan=2)
        self.columns(c, 2)
        top = ttk.Frame(c, style=self.S("Card.TFrame"))
        top.grid(row=0, column=0, columnspan=2, sticky="we", pady=(0, 12))
        top.columnconfigure(1, weight=1)
        ttk.Button(top, text="Edit contents...", command=self.edit_contents, style=self.S("TButton"),
                   image=shell.icon("edit", int(14 * shell.scaling(self)), C["text.muted"]), compound="left").grid(
            row=0, column=0, sticky="nw")
        self.toc_edit_note = ttk.Label(top, style=self.S("CardHint.TLabel"), justify="left")
        self.toc_edit_note.grid(row=0, column=1, sticky="we", padx=(10, 0))
        self.wrap_to_width(self.toc_edit_note)
        self.fentry(c, 1, 0, "Contents heading", "toc_title")
        self.fcombo(c, 1, 1, "Numbers in front of titles", "toc_numbers", ["None", "Number (1.)", "Chapter N:"],
                    pad=False)
        self.fcombo(c, 2, 0, "Contents title case", "toc_case", ["As written", "Title Case", "UPPERCASE"])
        self.fcombo(c, 2, 1, "Contents spacing", "toc_spacing", TOC_SPACING, pad=False)
        # the contents' entries and page numbers at sizes of their own (number pictures that are hard to read
        # small); the lines get taller and the number column wider where the numbers need it (PDF)
        self.fspin(c, 3, 0, "Entry text size (pt)", "toc_entry_size", 0, TOC_ENTRY_SIZE_RANGE[1], 0.5,
                   hint="0 = automatic")
        self.fspin(c, 3, 1, "Page number size (pt)", "toc_num_size", 0, TOC_NUM_SIZE_MAX, 1, pad=False,
                   hint="0 = automatic")
        self.check(c, 4, "Dot leaders ( ........ 12 )", "toc_dots")
        self.check(c, 5, "Fit contents on one page", "toc_one_page")
        # whether they would fit, worked out from the book and the settings (before any preview)
        self.toc_fit_label = ttk.Label(c, style=self.S("CardHint.TLabel"), justify="left", wraplength=420)
        self.toc_fit_label.grid(row=6, column=0, columnspan=2, sticky="we", padx=6, pady=(0, 4))
        self.wrap_to_width(self.toc_fit_label)
        self.toc_off_note = self.hint(c, 7, "", pady=(4, 0))
        # (2.2.0) the automatic contents page's own look, exactly (PDF and its preview). Each one starts at
        # "automatic" (0 / "Same as..."), which is the look as before.
        self.hint(c, 8, "Your own look (the PDF and its preview). 0 and “Same as...” keep the automatic look.",
                  pady=(12, 6))
        self.font_combos.append((self.fcombo(c, 9, 0, "Entry font", "toc_font", [SAME_BODY] + self.fonts),
                                 "tocbody"))
        self.font_combos.append((self.fcombo(c, 9, 1, "Page number font", "toc_num_font",
                                             [TOC_SAME_ENTRIES] + self.fonts, pad=False), "tocnum"))
        self.fspin(c, 10, 0, "Space between entries (pt)", "toc_entry_gap", 0, 72, 0.5,
                   hint="0 = from Contents spacing")
        self.fspin(c, 10, 1, "Indent for each level (in)", "toc_indent", 0, 3, 0.05, pad=False, hint="0 = 0.3 in")
        self.font_combos.append((self.fcombo(c, 11, 0, "Heading font", "toc_title_font",
                                             [SAME_HEAD, SAME_BODY] + self.fonts), "tochead"))
        self.fspin(c, 11, 1, "Heading size (pt)", "toc_title_size", 0, 120, 0.5, pad=False,
                   hint="0 = chapter title size")
        self.fspin(c, 12, 0, "Space under the heading (pt)", "toc_title_gap", 0, 144, 1, hint="0 = 20 pt")
        self.fcombo(c, 12, 1, "Page number place", "toc_num_pos", TOC_NUM_POS, pad=False)
        self.fcombo(c, 13, 0, "Leader (with Dot leaders on)", "toc_leader", TOC_LEADERS)
        self.fentry(c, 13, 1, "My own leader character", "toc_leader_char", pad=False)

        # ---- the end of the book, in print order
        e = self.group(t, "End of the book", icon="layers", tag="In print order", row=2, column=0, columnspan=2,
                       cols=1)
        r, st = self._struct_row(e, 0, "check", "“THE END”", key="the_end")
        self.front_states["the_end"] = st
        r, st = self._struct_row(e, 1, "file", "End pages (afterword, thanks, notes...)",
                                 act=("Write in Book Editor...", lambda: self.edit_section("end_matter")))
        self.front_states["end_matter"] = st
        r, st = self._struct_row(e, 2, "list", "Lined “Notes” pages")
        self.front_states["notes_pages"] = st
        sp = ttk.Spinbox(r, textvariable=self.var("notes_pages"), from_=0, to=20, increment=1, width=5,
                         style=self.S("TSpinbox"))
        sp.grid(row=0, column=3, sticky="e")
        self._blank_pages_row(e, 3, "end", "Blank pages at the end")
        r, st = self._struct_row(e, 4, "image", "Back-cover text", go=("Print & Export", "out"), last=True)
        self.front_states["blurb"] = st

        # ---- AO3 / FanFicFare: closed in Guided mode, open in Advanced (as before); it never goes away
        ff = self.group(t, "Special source options", icon="settings", row=3, column=0, columnspan=2,
                        advanced=True, desc="For AO3 and FanFicFare downloads: their work info, summary and "
                                            "author's notes. Ordinary books aren't affected.")
        self.columns(ff, 2)
        self.fic_state = ttk.Label(ff, style=self.S("CardStrong.TLabel"), justify="left")
        self.fic_state.grid(row=0, column=0, columnspan=2, sticky="we", pady=(0, 10))
        self.wrap_to_width(self.fic_state)
        self.fcombo(ff, 1, 0, "Work info (rating, fandom, tags...)", "fic_info",
                    ["Leave out", "Add a work info page"])
        self.fcombo(ff, 1, 1, "Story summary", "fic_summary", ["Add a summary page", "Leave out"], pad=False)
        self.fcombo(ff, 2, 0, "Author's notes", "an_mode",
                    ["Set apart (smaller, indented)", "Keep as written", "Leave out", bf_matter.AN_COLLECT])
        h = ttk.Label(ff, text="Also removes AO3's \"Please drop by the Archive and comment\" line. "
                               "Ordinary books aren't affected.", style=self.S("CardHint.TLabel"), justify="left")
        h.grid(row=2, column=1, sticky="we", pady=(0, 11))
        self.wrap_to_width(h)
        self.hint(ff, 3, "Work info is printed on a page of its own; the summary and the notes for the whole work "
                         "share the next page. Notes inside chapters stay in their chapter, unless they are "
                         "collected at the end or left out.", pady=(0, 0))

        # ---- every page that can be changed in Book Editor (words, fonts, sizes...)
        f = self.group(t, "Text & formatting of these pages", icon="edit", row=4, column=0, columnspan=2)
        hint = ttk.Label(f, style=self.S("CardHint.TLabel"), justify="left", wraplength=320,
                         text="Opens the page in Book Editor, to change its words, fonts, sizes, bold, "
                              "italics, colours and alignment. A page you haven't changed there is made from the "
                              "settings here and on Book Details, as always. Dedication and the extra front page: "
                              "Book Details; back-cover text: Print & Export.")
        hint.grid(row=0, column=0, columnspan=2, sticky="we", pady=(0, 8))
        self.wrap_to_width(hint)
        self.matter_states = {}
        for n, key in enumerate(k for k in self.FRONT_BACK_BUTTONS):
            btn = ttk.Button(f, style=self.S("TButton"), command=lambda k=key: self.edit_section(k))
            btn.grid(row=1 + n // 2, column=n % 2, sticky="we", padx=(0, 6) if n % 2 == 0 else 0, pady=3)
            self.matter_states[key] = btn
        f.columnconfigure(0, weight=1, uniform="pages")
        f.columnconfigure(1, weight=1, uniform="pages")
        self.hint(f, 7, "“changed”: formatted in Book Editor. Turning a page off here doesn't lose those "
                        "changes: they are used again when it is back.", pady=(6, 0))

        # ---- the reading order, from the settings and the book (side column; in the page when it is hidden)
        self.order_boxes = []
        self._front_page = self._page
        side = self._front_side = self._page.side
        for parent, row in ((side, 0), (t, 5)):
            o = self.group(parent, "Book structure overview", icon="layers", desc="The parts of your book in the "
                           "order they are printed", row=row, column=0, columnspan=1 if parent is side else 2,
                           tight=False, cols=1)
            box = ttk.Frame(o, style=self.S("Card.TFrame"))
            box.grid(row=0, column=0, columnspan=2, sticky="we")
            box.columnconfigure(0, weight=1)
            self.order_boxes.append(box)
            self.hint(o, 1, "The exact pages: Preview book.", pady=(10, 0))
            if parent is t:
                self.order_main = o.card
            else:
                self.order_side = o.card
        # (2.4.0) the contents page as this step's settings make it (they had no preview here); in the side column
        # under the overview when there is room for both
        self.front_toc_panel = PagePanel(self, side, "front", "contents", "Contents page preview",
                                         "Your contents page with the settings on this step", row=1, min_h=150)
        side.rowconfigure(1, weight=1)
        self._page.side_listeners.append(lambda shown: self._fit_order_side())
        side.bind("<Configure>", lambda e: self._fit_order_side(), add="+")
        self._fit_order_side()
        self.panel("front", self._refresh_structure)
        self.panel("front", self._refresh_front_page)
        self.sync_matter_ui()

    def _fit_order_side(self):
        """The side column doesn't scroll: the overview is shown there when all of it fits, else (a narrow or low
        window, a book with many parts) the copy at the end of the page is shown instead."""
        try:
            page, side, card = self._front_page, self._front_side, self.order_side
        except AttributeError:
            return
        try:
            fits = page._side_shown and card.winfo_reqheight() <= side.winfo_height()
            (card.grid if fits else card.grid_remove)()
            (self.order_main.grid_remove if fits else self.order_main.grid)()
            toc = self.__dict__.get("front_toc_panel")
            if toc is not None:                 # (2.4.0) the contents preview only with room for a useful page
                room = side.winfo_height() - (card.winfo_reqheight() + int(14 * shell.scaling(self)) if fits else 0)
                (toc.card.grid if page._side_shown and room >= int(300 * shell.scaling(self)) else
                 toc.card.grid_remove)()
        except tk.TclError:
            pass

    def _struct_row(self, p, r, icon_name, title, key=None, go=None, act=None, last=False):
        """One part of the book: [switch] icon, its name and a line saying what it is now, and an action at the right
        (go: a step to open; act: (text, command)). Returns (the row's frame, its state line)."""
        C = th.C
        s = shell.scaling(self)
        f = ttk.Frame(p, style=self.S("Card.TFrame"))
        f.grid(row=r, column=0, columnspan=2, sticky="we")
        f.columnconfigure(2, weight=1)
        if key:
            sw = shell.Switch(f, self.var(key), setting=key, bg=C["bg.surface"])
            sw.grid(row=0, column=0, rowspan=2, sticky="w", padx=(0, 12))
        else:
            tk.Frame(f, width=int(38 * s), height=1, background=C["bg.surface"]).grid(row=0, column=0, padx=(0, 12))
        tk.Label(f, image=shell.icon(icon_name, int(18 * s), C["accent.primary"]), background=C["bg.surface"],
                 bd=0).grid(row=0, column=1, rowspan=2, sticky="nw", padx=(0, 10), pady=(1, 0))
        name = ttk.Label(f, text=title, style=self.S("CardStrong.TLabel"), justify="left",
                         wraplength=int(200 * s))
        name.grid(row=0, column=2, sticky="we")
        self.wrap_to_width(name)        # (2.3.1: wraps - "End pages (afterword, thanks, notes...)" was cut off)
        if key:
            name.bind("<Button-1>", lambda e: sw.invoke())
        state = ttk.Label(f, style=self.S("CardHint.TLabel"), justify="left")
        state.grid(row=1, column=2, sticky="we", pady=(2, 0))
        self.wrap_to_width(state)
        if go or act:
            text, cmd = (go[0], lambda k=go[1]: self.shelf.select(th.tab_index(k))) if go else act
            ttk.Button(f, text=text, style="Tool.TButton", command=cmd, compound="right",
                       image=shell.icon("arrow" if go else "edit", int(14 * s), C["text.muted"])).grid(
                row=0, column=3, rowspan=2, sticky="e", padx=(10, 0))
        if not last:
            tk.Frame(p, background=C["border.subtle"], height=1).grid(row=r, column=0, columnspan=2, sticky="swe")
        f.grid_configure(pady=(4, 0 if last else 13))
        return f, state

    def _blank_pages_row(self, p, r, which, text, last=False):
        """'Blank pages at the beginning/end': whole numbers 0..BLANK_PAGES_MAX, checked as you type (the line under
        it says what they are, or what is wrong with the number)."""
        key = f"blank_pages_{which}"
        f, msg = self._struct_row(p, r, "file", text, last=last)
        sp = ttk.Spinbox(f, textvariable=self.var(key), from_=0, to=BLANK_PAGES_MAX, increment=1, width=5,
                         style=self.S("TSpinbox"))
        sp.grid(row=0, column=3, sticky="e")
        hint = T("Before everything else." if which == "start" else "After everything else.") + " " + \
            T("No page numbers or running heads.")
        msg.configure(text=hint)
        self.blank_msgs[which] = msg
        self.blank_hints[which] = hint
        self._trace_once(key, lambda w=which: self._blank_pages_typed(w))

    def _refresh_front_page(self):
        """Each part's line: whether it is printed and where (from the same rules the book is made with)."""
        self._design_rows()
        sts = self.__dict__.get("front_states")
        if not sts:
            return
        s = self.collect()
        book = self.book
        fixed = book is not None and bool(getattr(book, "fixed_pdf", ""))
        kept = T("A PDF kept as it is gets no added pages.")

        def put(key, text):
            try:
                sts[key].configure(text=text)
            except (KeyError, tk.TclError):
                pass

        def printed(key):
            return self._printed(key, s)

        des_title = bf_design.in_use(book, "title") if book is not None else None
        put("title_page", kept if fixed else (T("On: designed (the page designer).") if des_title is not None else
                                              T("On: the title, subtitle, author and credit lines from Book Details."))
            if s.get("title_page") else T("Off: the book starts with the next page."))
        plate = s.get("bookplate")
        put("bookplate", kept if fixed else
            T("Not printed: it goes on the title page, which is off.") if plate == "On title page" and
            not s.get("title_page") else
            T("Not printed: the title page is designed. Put its words in the design, or choose Separate page.")
            if plate == "On title page" and des_title is not None else
            T("A line for the owner's name, with a rule under it. Now: on the title page, under the author.")
            if plate == "On title page" else
            T("A line for the owner's name, with a rule under it. Now: on a page of its own after the title page.")
            if plate == "Separate page" else T("None: no bookplate is printed."))
        put("dedication", kept if fixed else T("Added: on a page of its own after the title page.")
            if printed("dedication") else T("Not added (Book Details)."))
        put("note", kept if fixed else (T("Added: printed before the contents.") if s.get("note_place") ==
                                        "Before contents" else T("Added: printed after the contents."))
            if printed("note") else T("Not added (Book Details)."))
        put("toc", kept if fixed else (T("On: designed (the page designer), with Edit contents' entries.")
                                       if book is not None and bf_design.in_use(book, "contents") is not None else
                                       T("On: settings and Edit contents below.")) if s.get("toc") else
            T("Off: no contents page. Its settings below are kept for when it is back."))
        put("front_text", kept if fixed else T("Printed after the contents, before chapter 1.")
            if printed("front_text") else T("None in this book. Text typed in Book Editor is printed here."))
        put("the_end", kept if fixed else T("On: after the last chapter's text, on the same page.")
            if printed("the_end") else T("On, but emptied in Book Editor: nothing is printed.") if s.get("the_end")
            else T("Off."))
        put("end_matter", kept if fixed else T("Added: after the last chapter and THE END.")
            if printed("end_matter") else T("Not added. Written in Book Editor, it is printed after the last "
                                            "chapter."))
        n = int(s.get("notes_pages") or 0) if str(s.get("notes_pages") or "0").isdigit() else 0
        put("notes_pages", kept if fixed else
            (T("1 page with a “Notes” heading and lines to write on.") if n == 1 else
             T("{0} pages with a “Notes” heading and lines to write on.").format(n)) if n else
            T("None. Pages with a “Notes” heading and lines to write on, after the last chapter."))
        put("blurb", T("On the printable cover only, not a page of the book: added.") if
            (s.get("blurb") or "").strip() or (book is not None and bf_matter.is_edited(book, "blurb")) else
            T("On the printable cover only, not a page of the book: none yet."))
        # the contents card
        try:
            edits = len(book.toc or []) if book is not None else 0
            self.toc_edit_note.configure(
                text=T("Rename, reorder, hide or add entries and fix page numbers.") + " " +
                (T("Your changes to the entries are kept.") if edits else T("No entries changed yet.")))
            toc_designed = book is not None and bf_design.in_use(book, "contents") is not None
            self.toc_off_note.configure(text=T("The contents page is off (Beginning of the book): these settings are "
                                               "kept for when it is back.") if not s.get("toc") else
                                        T("The contents page is designed (the page designer): these settings are "
                                          "kept for the Automatic page.") if toc_designed else "")
            (self.toc_off_note.grid if not s.get("toc") or toc_designed else self.toc_off_note.grid_remove)()
        except (AttributeError, tk.TclError):
            pass
        # AO3 / FanFicFare: what this book has
        try:
            if book is None:
                txt = T("Read a source first (Import Book step).")
            else:
                has = [w for w, ok in ((T("work info"), bool(book.fic_meta)), (T("a summary"), bool(book.fic_summary)),
                                       (T("author's notes"), bool(book.fic_notes) or any(
                                           b.kind == "anote" for ch in book.chapters for b in ch.blocks)))
                       if ok]
                txt = (T("This book has: {0}.").format(", ".join(has)) if has else
                       T("This book has none of these: the settings below change nothing for it."))
            self.fic_state.configure(text=txt)
        except (AttributeError, tk.TclError):
            pass

    def _printed(self, key, s):
        """Whether a front/back page is printed, by the rules the pages are made with (bf_pdf.build_pdf)."""
        book = self.book
        if book is None:
            if key == "note":
                return bool((s.get("note_title") or s.get("note_text") or "").strip())
            if key == "dedication":
                return bool((s.get("dedication") or "").strip())
            return key == "the_end" and bool(s.get("the_end"))
        ed = bf_matter.is_edited(book, key) and bf_matter.override(book, key) is not None
        blocks = self.section_blocks(key) if ed else None
        has = bf_matter.has_text(blocks) if ed else False
        if key == "dedication":
            return has if ed else bool((s.get("dedication") or "").strip())
        if key == "note":
            if ed:
                return bool((s.get("note_title") or "").strip()) or has
            return bool((s.get("note_title") or s.get("note_text") or "").strip())
        if key == "work_info":
            return s.get("fic_info", "Leave out") != "Leave out" and (has if ed else bool(book.fic_meta))
        if key == "summary":
            return s.get("fic_summary", "Add a summary page") != "Leave out" and (has if ed else bool(book.fic_summary))
        if key == "work_notes":
            return not str(s.get("an_mode", "")).startswith("Leave") and (has if ed else bool(book.fic_notes))
        if key == "front_text":
            return has if ed else bool(book.front_blocks)
        if key == "the_end":
            return bool(s.get("the_end")) and (has if ed else True)
        if key == "end_matter":
            return ed and (has or bool(self.section_heading("end_matter")))
        return not self.section_off(key)

    def _reading_order(self, s):
        """The book's parts in print order: [(icon, name, part, how much)] - only what is printed, from the same
        rules the pages are made with (bf_pdf)."""
        book = self.book
        out = []
        counts = {}
        for which in ("start", "end"):
            try:
                counts[which] = parse_blank_count(self._raw(f"blank_pages_{which}"), "")
            except ValueError:
                counts[which] = 0

        def pages(n):
            return T("1 page") if n == 1 else T("{0} pages").format(n)

        if counts["start"]:
            out.append(("file", T("Blank pages"), "Front", pages(counts["start"])))
        if book is not None and getattr(book, "fixed_pdf", ""):
            out.append(("book", T("The PDF's own pages"), "Text", pages(int(getattr(book, "fixed_pages", 0) or 0))))
            if counts["end"]:
                out.append(("layers", T("Blank pages"), "Back", pages(counts["end"])))
            return out

        def printed(key):
            return self._printed(key, s)

        if s.get("cover_art_in_book") and s.get("cover_front_image"):
            out.append(("image", T("Front cover picture"), "Front", ""))
        if s.get("title_page"):
            designed = self.book is not None and bf_design.in_use(self.book, "title") is not None
            out.append(("book", T("Title page"), "Front", T("designed") if designed else
                        T("with the bookplate") if s.get("bookplate") == "On title page" else ""))
        if s.get("bookplate") == "Separate page":
            out.append(("file", T("Bookplate"), "Front", ""))
        if printed("dedication"):
            out.append(("edit", T("Dedication"), "Front", ""))
        if book is not None:
            if printed("work_info"):
                out.append(("file", T("Work info"), "Front", ""))
            parts = [T(n) for k, n in (("summary", "Summary"), ("work_notes", "Author's notes")) if printed(k)]
            if parts:
                out.append(("file", " + ".join(parts), "Front", ""))
        note = s.get("note_title", "").strip() or T("Additional front page")
        if printed("note") and s.get("note_place") == "Before contents":
            out.append(("layers", note, "Front", ""))
        if s.get("toc"):
            out.append(("list", T("Contents"), "Front", ""))
        if printed("note") and s.get("note_place") != "Before contents":
            out.append(("layers", note, "Front", ""))
        if book is not None and printed("front_text"):
            out.append(("file", T("Text before chapter 1"), "Text", ""))
        chs = [c for c in (book.chapters if book is not None else []) if c.include and c.level == 1]
        if chs:
            first = chs[0].display()[:40]
            same = first.lower().startswith((T("Chapter 1").lower(), "chapter 1"))
            out.append(("book", first if same else T("Chapter 1") + " — " + first, "Text", ""))
            if len(chs) == 2:
                out.append(("book", chs[1].display()[:40], "Text", ""))
            elif len(chs) > 2:
                out.append(("book", T(f"Chapters 2–{len(chs)}"), "Text", ""))
        else:
            out.append(("book", T("Chapters"), "Text", ""))
        if printed("the_end"):
            out.append(("check", T("THE END"), "Back", T("after the last chapter")))
        if book is not None and bf_matter.notes_appendix(book, s) is not None:
            out.append(("file", T("Author's notes (collected)"), "Back", ""))
        if book is not None and printed("end_matter"):
            out.append(("file", T("End pages"), "Back", ""))
        n = int(s.get("notes_pages") or 0)
        if n:
            out.append(("list", T("Notes pages"), "Back", pages(n)))
        if counts["end"]:
            out.append(("layers", T("Blank pages"), "Back", pages(counts["end"])))
        return out

    def _refresh_structure(self):
        boxes = [b for b in self.__dict__.get("order_boxes", []) if b.winfo_exists()]
        if not boxes:
            return
        C = th.C
        order = self._reading_order(self.collect())
        # (2.4.0) made again only when something in it changed: it was made anew - about 80 controls - every time
        # Book Structure was opened or a setting changed (most of the second it took to open on Windows)
        sig = (tuple(map(str, order[:14])), tuple(id(b) for b in boxes), bf_i18n.language(), C["bg.surface_alt"])
        if sig == self.__dict__.get("_struct_sig") and all(b.winfo_children() for b in boxes):
            self.after_idle(self._fit_order_side)
            return
        self._struct_sig = sig
        # (not "Front" / "Back": those words are the window's Back button in the translations)
        kinds = {"Front": T("Front matter"), "Text": T("Main text"), "Back": T("Back matter")}
        for box in boxes:
            for w in box.winfo_children():
                w.destroy()
            for i, (ic, name, kind, how) in enumerate(order[:14]):
                row = shell.Panel(box, "front.Raised.TFrame", fill=C["bg.surface_alt"], border=C["border.subtle"],
                                  radius=8, pad=(12, 5))
                row.grid(row=i, column=0, sticky="we", pady=(0, 5))
                row.body.columnconfigure(1, weight=1)
                tk.Label(row.body, image=shell.icon(ic, int(16 * shell.scaling(self)), C["accent.primary"]),
                         background=C["bg.surface_alt"], bd=0).grid(row=0, column=0, padx=(0, 10))
                # (2.3.1: on two lines when the row is too narrow - "Title page · designed" and long chapter
                # names were cut off under the column on the right in some languages)
                lab = ttk.Label(row.body, text=name + (f"  ·  {how}" if how else ""),
                                style="front.RaisedText.TLabel", justify="left",
                                wraplength=int(160 * shell.scaling(self)))
                lab.grid(row=0, column=1, sticky="we")
                self.wrap_to_width(lab)
                ttk.Label(row.body, text=kinds[kind], style="front.RaisedHint.TLabel").grid(row=0, column=2,
                                                                                            sticky="e")
        self.after_idle(self._fit_order_side)

    # ------------------------------------------------------------ 4. Chapters & Contents
    SPLIT_LABELS = [
        ("Auto", "Find them automatically (recommended)"),
        ("Chapter / Part lines", "Lines that start with Chapter, Part, Prologue..."),
        ("Markdown # headings", "Lines that start with # (Markdown)"),
        ("ALL-CAPS lines", "Short lines written in CAPITAL LETTERS"),
        ("Heading level 1", "Headings in the file - biggest size (level 1)"),
        ("Heading level 2", "Headings in the file - level 2"),
        ("Heading level 3", "Headings in the file - level 3"),
        ("Custom pattern", "My own pattern (advanced)"),
        ("No chapters", "Don't split - the whole text is one chapter"),
    ]

    def _tab_chapters(self, t):
        C = th.C
        s = shell.scaling(self)
        self.chap_pill = self.stage_pill("No chapters yet", "info")
        ttk.Button(self._page.head_right, text="Edit table of contents", command=self.edit_contents,
                   style=self.S("TButton"), image=shell.icon("list", int(14 * s), C["text.muted"]),
                   compound="left").pack(side="right", padx=(0, 10))
        t.columnconfigure(1, weight=0)

        # ---- how chapters are found (the same list and settings; Find chapters again)
        how = self.group(t, "Chapter detection", icon="search", tag="Adjust when needed", row=0, column=0,
                         columnspan=2, tight=False)
        self.columns(how, 2)
        labels = [T(lab) for _v, lab in self.SPLIT_LABELS]
        self.split_disp = tk.StringVar()
        f = self._field(how, 0, 0, "How chapters are marked in your text", colspan=2, pad=False)
        f.columnconfigure(0, weight=1)
        cb = ttk.Combobox(f, textvariable=self.split_disp, values=labels, state="readonly", width=40,
                          style=self.S("TCombobox"))
        cb.grid(row=1, column=0, sticky="we")
        cb.bind("<<ComboboxSelected>>", self._split_chosen)
        self.var("split_mode").trace_add("write", lambda *a: self._show_split())
        self._show_split()
        ttk.Button(f, text="Find chapters again", command=self.scan, style=self.S("TButton"),
                   image=shell.icon("refresh", int(14 * s), C["text.muted"]), compound="left").grid(
            row=1, column=1, sticky="e", padx=(8, 0))
        self.hint(how, 1, "The first choice finds chapters by themselves: headings in the file, or lines such as "
                          "“Chapter 1”, “Part One” or “Prologue”. Choosing another "
                          "way finds the chapters again at once.", pady=(0, 10))
        self.fcombo(how, 2, 0, "In text files, a new paragraph starts at", "line_paragraphs",
                    ["Auto", "Blank line between paragraphs", "Each line is a paragraph"])
        self.fentry(how, 2, 1, "My own pattern", "custom_regex", pad=False,
                    hint="(e.g. ^Part \\d+)")
        self.hint(how, 3, "“My own pattern” is only used with the choice “My own pattern (advanced)”"
                          ". A changed paragraph setting is used when you click Find chapters again.", pady=(0, 0))

        # chapter and part words in any language (BF-001, BF-002): closed in Guided mode, open in Advanced
        lw = self.group(t, "Chapter words and the book's language", icon="settings", row=3, column=0, columnspan=2,
                        advanced=True, desc="For books in other languages, or with their own words for chapters "
                                            "and parts.")
        lw.columnconfigure(1, weight=1)
        self.lab(lw, 0, "Book language")
        lf = ttk.Frame(lw, style=self.S("Card.TFrame"))
        lf.grid(row=0, column=1, sticky="we", padx=6, pady=3)
        self.lang_names = [T("Auto-detect")] + [f"{n}  ({c})" for c, n in CONTENT_LANGUAGES]
        self.lang_codes = ["Auto"] + [c for c, _n in CONTENT_LANGUAGES]
        self.lang_disp = tk.StringVar()
        lcb = ttk.Combobox(lf, textvariable=self.lang_disp, values=self.lang_names, state="readonly", width=28,
                           style=self.S("TCombobox"))
        lcb.bind("<<ComboboxSelected>>", self._lang_chosen)
        self._trace_once("book_language", self._show_lang)
        self._trace_once("lang_words", self._show_lang)
        cw = ttk.Checkbutton(lf, text="use its chapter words", variable=self.var("lang_words"),
                             style=self.S("Card.TCheckbutton"))
        # (2.3.1: the tick box goes under the list when there's no room beside it - it was cut off)
        shell.flow(lf, [lcb, cw], gap=8, row_gap=int(4 * shell.scaling(self)))
        self.lang_words_note = ttk.Label(lw, style=self.S("CardHint.TLabel"), wraplength=520, justify="left")
        self.lang_words_note.grid(row=1, column=1, sticky="we", padx=6)
        self.wrap_to_width(self.lang_words_note)
        self.entry(lw, 2, "My chapter words", "chapter_words", 30)
        self.entry(lw, 3, "My part words", "part_words", 30)
        wb = ttk.Frame(lw, style=self.S("Card.TFrame"))
        wb.grid(row=4, column=1, sticky="we", padx=6)
        ttk.Button(wb, text="Copy the language's words here", style=self.S("TButton"),
                   command=self._copy_lang_words).pack(side="left")
        hint = ttk.Label(lw, text="Any language, separated by commas (e.g. Глава, Capítulo, Chapitre). A line of its "
                                  "own that starts with one - and then a number, a word or a title - starts a "
                                  "chapter or a part; # stands for the number (第#章, #. Kapitel), * for a word in "
                                  "front (* Bölüm). Then click Find chapters again.",
                         style=self.S("CardHint.TLabel"), wraplength=520, justify="left")
        hint.grid(row=5, column=1, sticky="we", padx=6, pady=(2, 0))
        self.wrap_to_width(hint)
        self._show_lang()

        # ---- the chapters, in the order they are printed (the same list, its actions, and keys for them)
        lst = self.group(t, "Detected chapters", icon="list", tag="0", teal=True, row=1, column=0, columnspan=2,
                         tight=False, cols=1)
        self.chap_count_tag = lst.card.tag
        lst.rowconfigure(3, weight=1)
        lst.columnconfigure(0, weight=1)
        self.chap_summary = ttk.Label(lst, text="No chapters yet - pick a source on the Import Book step.",
                                      style=self.S("CardStrong.TLabel"), justify="left")
        self.chap_summary.grid(row=0, column=0, sticky="we", pady=(0, 4))
        self.wrap_to_width(self.chap_summary)
        ttk.Label(lst, text="Click a chapter to see how it starts. Double-click a title to rename it. "
                            "Click the tick to leave a chapter out.", style=self.S("CardHint.TLabel"),
                  wraplength=520).grid(row=1, column=0, sticky="w", pady=(0, 8))
        sf = ttk.Frame(lst, style=self.S("Card.TFrame"))
        sf.grid(row=2, column=0, sticky="we", pady=(0, 8))
        sf.columnconfigure(1, weight=1)
        tk.Label(sf, image=shell.icon("search", int(16 * s), C["text.muted"]), background=C["bg.surface"],
                 bd=0).grid(row=0, column=0, padx=(2, 8))
        self.chap_find = tk.StringVar()
        fe = ttk.Entry(sf, textvariable=self.chap_find, style=self.S("TEntry"))
        fe.grid(row=0, column=1, sticky="we")
        fe.bind("<Return>", lambda e: self._find_chapter(1))
        fe.bind("<Shift-Return>", lambda e: self._find_chapter(-1))
        fe.bind("<Escape>", lambda e: self.chap_find.set(""))
        self.chap_find.trace_add("write", lambda *a: self._find_chapter(0))
        self.chap_find_note = ttk.Label(sf, style=self.S("CardHint.TLabel"))
        self.chap_find_note.grid(row=0, column=2, padx=(8, 0))
        self.chap_find_note.configure(text=T("Find a chapter: type part of a title or its first words"))
        tf = ttk.Frame(lst, style=self.S("Card.TFrame"))
        tf.grid(row=3, column=0, sticky="nsew")
        cols = ("print", "num", "title", "starts", "words")
        self.ctree = ttk.Treeview(tf, columns=cols, show="headings", selectmode="extended", height=14)
        for c, head, w, anchor, stretch in (("print", "Print", 52, "center", False), ("num", "#", 46, "center", False),
                                            ("title", "Chapter title", 240, "w", True),
                                            ("starts", "Starts with...", 210, "w", True),
                                            ("words", "Words", 70, "e", False)):
            self.ctree.heading(c, text=head)
            self.ctree.column(c, width=w, anchor=anchor, stretch=stretch)
        self.ctree.tag_configure("skipped", foreground=th.C["text.disabled"])
        self.ctree.tag_configure("part", font=th.semi(10))
        vs = ttk.Scrollbar(tf, command=self.ctree.yview, style="Bf.Vertical.TScrollbar")
        self.ctree.configure(yscrollcommand=vs.set)
        self.ctree.pack(side="left", fill="both", expand=True)
        vs.pack(side="right", fill="y")
        self.ctree.bind("<<TreeviewSelect>>", lambda e: self.show_preview())
        self.ctree.bind("<Double-Button-1>", self._tree_double)
        self.ctree.bind("<Button-1>", self._tree_click, add="+")
        # keys (Tab reaches the list; the arrow keys move the selection)
        self.ctree.bind("<space>", lambda e: (self.toggle_ch(), "break")[1])
        self.ctree.bind("<F2>", lambda e: (self.rename_ch(), "break")[1])
        self.ctree.bind("<Return>", lambda e: (self.rename_ch(), "break")[1])
        for key, d in (("<Alt-Up>", -1), ("<Alt-Down>", 1), ("<Control-Up>", -1), ("<Control-Down>", 1)):
            self.ctree.bind(key, lambda e, d=d: (self.move_ch(d), "break")[1])
        self.ctree.bind("<FocusIn>", lambda e: self._ensure_chapter_focus())
        # (2.4.0) drag a chapter up or down the list to move it (as Move up / Move down, one place at a time)
        self.ctree.bind("<Button-1>", self._chdrag_start, add="+")
        self.ctree.bind("<B1-Motion>", self._chdrag_move)
        self.ctree.bind("<ButtonRelease-1>", self._chdrag_end, add="+")
        self.ctree.tag_configure("droptarget", background=th.C["bg.selected"])
        bot = ttk.Frame(lst, style=self.S("Card.TFrame"))
        bot.grid(row=4, column=0, sticky="we", pady=(10, 0))
        for n, (txt, fn, ic) in enumerate((("Rename", self.rename_ch, "edit"), ("Skip / include", self.toggle_ch, "x"),
                                           ("Move up", lambda: self.move_ch(-1), "up"),
                                           ("Move down", lambda: self.move_ch(1), "down"),
                                           ("Merge into previous", self._merge_asking, "layers"),
                                           ("Undo all changes", self.reset_chapters, "refresh"))):
            b = ttk.Button(bot, text=txt, command=fn, style=self.S("TButton"),
                           image=shell.icon(ic, int(14 * s), C["text.muted"]), compound="left")
            b.grid(row=n // 3, column=n % 3, sticky="nswe", padx=(0, 6), pady=3)
            self.wrap_button(b)                         # (2.3.1: on two lines when too long for its third)
        for c in range(3):
            bot.columnconfigure(c, weight=1, uniform="b")
        self.hint(lst, 5, "Keys in the list: Space = skip / include, F2 or Enter = rename, Alt+↑ / Alt+↓ = "
                          "move, Ctrl+click or Shift+click = choose several.", span=1, pady=(8, 0))

        # ---- the table of contents: what Edit contents holds now, and the way to it
        c = self.group(t, "Table of contents", icon="list", row=2, column=0, columnspan=2,
                       desc="Its entries come from these chapters. Edit contents renames, hides, reorders and adds "
                            "entries and takes your own page numbers, without changing the chapters.")
        cb = ttk.Frame(c, style=self.S("Card.TFrame"))
        cb.grid(row=0, column=0, columnspan=2, sticky="we")
        cb.columnconfigure(2, weight=1)
        ttk.Button(cb, text="Edit contents...", command=self.edit_contents, style=self.S("TButton"),
                   image=shell.icon("edit", int(14 * s), C["text.muted"]), compound="left").grid(row=0, column=0,
                                                                                                sticky="w")
        ttk.Button(cb, text="Contents page settings", style="Tool.TButton", compound="right",
                   image=shell.icon("arrow", int(14 * s), C["text.muted"]),
                   command=lambda: self.shelf.select(th.tab_index("front"))).grid(row=0, column=1, sticky="w",
                                                                                 padx=(10, 0))
        self.toc_state = ttk.Label(c, style=self.S("CardHint.TLabel"), justify="left")
        self.toc_state.grid(row=1, column=0, columnspan=2, sticky="we", pady=(8, 0))
        self.wrap_to_width(self.toc_state)

        # ---- the selected chapter (side column; at the end of the page when the side column is hidden)
        self.previews = []
        side = self._page.side
        side.rowconfigure(0, weight=1)
        for parent, row in ((side, 0), (t, 4)):
            pv = self.group(parent, "Selected chapter", icon="eye", row=row, column=0,
                            columnspan=1 if parent is side else 2, tight=False, cols=1)
            pv.rowconfigure(1, weight=1)
            pv.columnconfigure(0, weight=1)
            if parent is side:                  # (2.4.0) the chapter's start fills the side column's height
                try:
                    pv.card.stretch = True
                    pv.card.body.rowconfigure(1, weight=1)
                except AttributeError:
                    pass
            head = ttk.Label(pv, style=self.S("CardAccent.TLabel"), justify="left")
            head.grid(row=0, column=0, sticky="we", pady=(0, 8))
            self.wrap_to_width(head)
            txt = tk.Text(pv, wrap="word", height=9 if parent is t else 14, width=40, font=(th.DISPLAY, 10),
                          padx=14, pady=12)
            th.style_text(txt, self.k)
            txt.configure(background=C["bg.page"], foreground=C["text.page_ink"])
            txt.grid(row=1, column=0, sticky="nsew")
            txt.tag_configure("found", font=th.semi(10), foreground=C["page.accent"])
            txt.tag_configure("note", foreground=C["page.muted"], font=(th.DISPLAY, 9, "italic"))
            txt.configure(state="disabled")
            self.hint(pv, 2, "Wrong split? Select the chapter that shouldn't exist and click “Merge into "
                             "previous”. Missing chapters? Change “How chapters are marked in your "
                             "text” under Chapter detection.", pady=(8, 0))
            self.previews.append((head, txt))
            if parent is t:
                self.chap_preview_main = pv.card
        self.preview = self.previews[0][1]
        self.show_preview()                          # (no book yet: says to choose a chapter)

        def side_shown(shown):
            try:
                (self.chap_preview_main.grid_remove if shown else self.chap_preview_main.grid)()
            except tk.TclError:
                pass
            if "ctree" in self.__dict__:
                self.after_idle(self.show_preview)      # (2.4.0: the copy now in view is filled, the other emptied)
        self._page.side_listeners.append(side_shown)
        side_shown(self._page._side_shown)
        self.panel("chap", self._refresh_chap_pill)
        self.panel("chap", self._refresh_toc_state)

    def _ensure_chapter_focus(self):
        """Reaching the list with Tab: the first chapter is chosen, so the keys work at once."""
        try:
            if not self.ctree.selection() and self.ctree.get_children():
                first = self.ctree.get_children()[0]
                self.ctree.selection_set(first)
                self.ctree.focus(first)
        except tk.TclError:
            pass

    def _find_chapter(self, step):
        """Find a chapter by part of its title or of its first words: the first match is chosen (Enter: the next,
        Shift+Enter: the one before). The list itself stays as it is - every chapter, in order."""
        want = " ".join(self.chap_find.get().lower().split())
        note = self.__dict__.get("chap_find_note")
        if note is None:
            return
        if not want:
            note.configure(text=T("Find a chapter: type part of a title or its first words"))
            return
        hits = [iid for iid in self.ctree.get_children()
                if want in " ".join(str(v) for v in self.ctree.item(iid, "values")[2:4]).lower()]
        if not hits:
            note.configure(text=T("No chapter matches"))
            return
        cur = self.ctree.selection()
        at = hits.index(cur[0]) if cur and cur[0] in hits else -1
        i = (at + step) % len(hits) if at >= 0 else 0
        self.ctree.selection_set(hits[i])
        self.ctree.focus(hits[i])
        self.ctree.see(hits[i])
        note.configure(text=T("{0} of {1}").format(i + 1, len(hits)))

    def _merge_asking(self):
        """Merge into previous (the button): says what will happen first - the chapter's heading becomes a line of
        the chapter before it. (Undo all changes finds the chapters again from the source.)"""
        sel = self._sel()
        if not self.book or len(sel) != 1 or sel[0] == 0:
            if self.book and len(sel) == 1 and sel[0] == 0:
                self._say("The first chapter has no chapter before it to merge into.")
            return
        ch, prev = self.book.chapters[sel[0]], self.book.chapters[sel[0] - 1]
        if messagebox.askyesno("Merge into previous",
                               f"Merge “{ch.display()}” into “{prev.display()}”?\n\nIts heading "
                               "becomes a line of the text, where it was. Undo all changes brings the chapters "
                               "back as they were read."):
            self.merge_ch()

    def _refresh_toc_state(self):
        """The Table of contents card: what Edit contents holds now."""
        lab = self.__dict__.get("toc_state")
        if lab is None:
            return
        book = self.book
        s = self.collect()
        if book is None or getattr(book, "fixed_pdf", ""):
            txt = T("Read a source first (Import Book step).") if book is None else \
                T("A PDF kept as it is gets no added pages.")
        else:
            rows = contents_rows(contents_entries(book, s), book.toc)
            shown = sum(1 for r in rows if r["show"])
            hidden = len(rows) - shown
            typed = sum(1 for r in rows if r["page"])
            added = sum(1 for r in rows if r["custom"])
            renamed = sum(1 for r in rows if not r["custom"] and r["title"])
            bits = [T("{0} entries on the contents page").format(shown)]
            for n, one, many in ((renamed, N_("1 renamed"), N_("{0} renamed")), (hidden, N_("1 hidden"),
                                                                                 N_("{0} hidden")),
                                 (added, N_("1 added"), N_("{0} added")),
                                 (typed, N_("1 typed page number"), N_("{0} typed page numbers"))):
                if n:
                    bits.append(T(one) if n == 1 else T(many).format(n))
            txt = " · ".join(bits) + "."
            if not s.get("toc"):
                txt += " " + T("The contents page is off (Book Structure step): these entries are kept for when it "
                               "is back.")
        try:
            lab.configure(text=txt)
        except tk.TclError:
            pass

    def _refresh_chap_pill(self):
        if self.book is None:
            self.chap_pill.set_text("No chapters yet", "info")
        elif getattr(self.book, "fixed_pdf", ""):
            self.chap_pill.set_text("PDF kept as pages", "check")
        else:
            n = len([c for c in self.book.chapters if c.level == 1])
            self.chap_pill.set_text("1 chapter detected" if n == 1 else T(f"{n} chapters detected"),
                                    "check" if n else "info")

    # ------------------------------------------------------------ 6. Book Editor
    def _tab_edit(self, t):
        t.rowconfigure(0, weight=1)
        t.columnconfigure(0, weight=1)
        holder = ttk.Frame(t, style=self.S("Page.TFrame"))
        holder.grid(row=0, column=0, columnspan=2, sticky="nsew")
        self.__dict__.pop("edit_pill", None)     # (the window made again: the old one's pill is gone)
        self.editor = BookEditor(self, holder, head=self._page.head_right)    # (Preview this chapter: on the right)
        self.edit_pill = self.stage_pill("No chapter open", "info")
        self.panel("edit", self._refresh_edit_pill)

    def _refresh_edit_pill(self):
        ed = getattr(self, "editor", None)
        if ed is not None:
            ed._update_info(size=True)          # (the book's page size, set on Page Design)
        if ed is None or self.book is None:
            self.edit_pill.set_text("No chapter open", "info")
        elif ed.sec is not None:
            self.edit_pill.set_text(self.section_label(ed.sec).split("   (")[0], "edit")
        elif ed.cur is not None:
            n = len(self.book.chapters)
            self.edit_pill.set_text(T(f"Chapter {ed.cur + 1} of {n}"), "edit")
        else:
            self.edit_pill.set_text("No chapter open", "info")

    def edit_tab(self):
        return th.tab_index("edit")

    def _commit_editor(self):
        ed = getattr(self, "editor", None)
        return ed.commit() if ed is not None else True

    def edit_chapter(self, cid):
        """Open the Edit step at the chapter with this id (from the preview's Edit this chapter)."""
        if self.book is None:
            return
        idx = next((i for i, c in enumerate(self.book.chapters) if id(c) == cid), 0)
        self.shelf.select(self.edit_tab())
        self.editor.select(idx)

    # ------------------------------------------------------------ front & back pages (bf_matter)
    # A page edited in Specific Text Edit is kept with the book (Book.matter); one that isn't is made from the
    # settings exactly as before. The plain boxes for the dedication, extra front page and back-cover text
    # show an edited page's words but can't be typed in (the formatted page is what prints).
    MATTER_BOXES = {"dedication": "dedication", "note": "note_text", "blurb": "blurb"}
    FRONT_BACK_BUTTONS = {"title": "Title page", "bookplate": "Bookplate", "work_info": "Work info",
                          "summary": "Summary", "work_notes": "Author's notes", "contents": "Contents",
                          "front_text": "Text before chapter 1",
                          "the_end": "THE END", "end_matter": "End pages", "notes_page": "Notes pages"}
    SECTION_HINTS = {
        "title": "The words are the Title, Subtitle, Author and credit lines on Book Details (changing one here "
                 "changes it there). Position: Page Design → Title alignment & position.",
        "bookplate": "Its words are the Bookplate wording (Book Structure), which also says where it prints. A "
                     "print page: in the print PDF and Word, not in the EPUB, web page or text file.",
        "dedication": "Printed on a page of its own after the title page.",
        "note": "Heading and place (before or after the contents): Book Details. Pictures can go here.",
        "work_info": "Read from the source (reading it again brings back the original). Printed or not: "
                     "Book Structure.",
        "summary": "Read from the source (reading it again brings back the original). Printed or not: Book Structure.",
        "work_notes": "Notes for the whole work, read from the source (a chapter's own notes are in that "
                      "chapter). Printed or not: Book Structure.",
        "contents": "One line per entry: a new line adds an entry, removing a line hides one. Move up / down "
                    "move an entry, Indent + makes a sub-entry. Click a page number to type your own.",
        "front_text": "Text before the first chapter, read from the source (\u201cKeep text before the first "
                      "chapter\u201d, Import Book step), or typed here. Printed after the contents. Pictures can go here.",
        "the_end": "Printed after the last chapter when \u201cTHE END\u201d is on (Book Structure \u2192 End of the "
                   "book).",
        "end_matter": "Pages after the last chapter and THE END: an afterword, thanks, notes... Printed when it "
                      "has text. Pictures can go here.",
        "notes_page": "Heading and a short text above the lines of the lined Notes pages (how many: Book Structure). "
                      "Pages for printing: not in the EPUB, Word, web page or text file.",
        "blurb": "The text on the back cover (Print & Export → Book cover).",
    }

    def matter_settings(self):
        """(the book with the Book info applied, the settings), as the pages are made from them."""
        s = self.collect()
        b = copy.copy(self.book)
        apply_info(b, s)
        return b, s

    def section_blocks(self, key):
        b, s = self.matter_settings()
        return bf_matter.section_blocks(b, s, key)

    def section_heading(self, key):
        if self.book is None:
            return ""
        b, s = self.matter_settings()
        return bf_matter.section_heading(b, s, key)

    def section_edited(self, key):
        if self.book is None:
            return False
        if key == "contents":
            return bool(self.book.toc) or bf_matter.is_edited(self.book, key)
        return bf_matter.is_edited(self.book, key)

    def section_off(self, key):
        """Why a front/back page isn't printed with the current settings ('' when it is)."""
        s = self.collect()
        blocks = self.section_blocks(key) if self.book is not None else []
        an = s.get("an_mode", "")
        return {"title": "" if s["title_page"] else "Title page is off (Book Structure)",
                "bookplate": "" if s["bookplate"] != "None" else "the bookplate is set to None (Book Structure)",
                "dedication": "" if bf_matter.has_text(blocks) else "it has no text",
                "note": "" if (bf_matter.has_text(blocks) or (s.get("note_title") or "").strip()) else "it has no text",
                "work_info": "" if s.get("fic_info") != "Leave out" else "Work info is set to Leave out (Book Structure)",
                "summary": "" if s.get("fic_summary") != "Leave out" else "Story summary is set to Leave out "
                                                                       "(Book Structure)",
                "work_notes": "" if not an.startswith("Leave") else "Author's notes are set to Leave out (Book Structure)",
                "contents": "" if s["toc"] else "the contents page is off (Book Structure)",
                "the_end": "" if s.get("the_end") else "\u201cTHE END\u201d is off (Book Structure \u2192 End of the book)",
                "end_matter": "" if bf_matter.has_text(blocks) else "it has no text",
                "front_text": "" if bf_matter.has_text(blocks) else "it has no text",
                "notes_page": "" if int(s.get("notes_pages") or 0) > 0 else "there are 0 Notes pages (Book Structure)",
                }.get(key, "")

    def section_bits(self, key):
        """The short notes the Book Editor's list shows after a page's name: changed, empty, off, cover."""
        bits = []
        if self.section_edited(key):
            bits.append(N_("changed"))
        off = self.section_off(key)
        if key == "blurb":
            bits.append(N_("cover"))
        elif off:
            bits.append(N_("empty" if off == "it has no text" else "off"))
        return bits

    def section_label(self, key):
        name = bf_matter.SECTIONS[key][0]
        bits = self.section_bits(key)
        # (shown in a list, which isn't translated by itself - BF-002)
        return T(name) + (f"   ({', '.join(T(b) for b in bits)})" if bits else "")

    def section_hint(self, key):
        return self.SECTION_HINTS.get(key, "")

    def set_section(self, key, blocks):
        """Specific Text Edit changed a front/back page: keep it with the book, and its words in the settings
        they belong to (see bf_matter)."""
        info, s = self.matter_settings()
        bf_matter.set_override(self.book, key, blocks)
        if key == "title":
            for kind, fld in bf_matter.TITLE_LINES:
                b = next((x for x in blocks if x.kind == kind), None)
                words = " ".join(plain(b.text or "").split()) if b is not None else ""
                if words and words != (getattr(info, fld) or "").strip():
                    self.var(fld).set(words)
        elif key == "bookplate":
            b = next((x for x in blocks if x.kind == "plate"), None)
            words = " ".join(plain(b.text or "").split()) if b is not None else ""
            if words and words != (s.get("bookplate_text") or "").strip():
                self.var("bookplate_text").set(words)
        elif key in self.MATTER_BOXES:
            self._set_box(self.MATTER_BOXES[key], bf_matter.plain_text(blocks))
        if bf_matter.SECTIONS[key][5]:
            self.edited = True                 # read from the source: reading it again would replace this
        self.unsaved = True
        self.sync_matter_ui()

    def set_section_heading(self, key, text):
        if self.book is None:
            return
        if key == "note":
            self.var("note_title").set(text)
        elif key == "contents":
            self.var("toc_title").set(text)
        elif bf_matter.SECTIONS[key][2] is not None:
            bf_matter.set_heading(self.book, key, text)
            if bf_matter.SECTIONS[key][5]:
                self.edited = True
            self.unsaved = True
        self.sync_matter_ui()

    def clear_section(self, key):
        """Back to automatic: the page is made from the settings (and the source) again."""
        if self.book is None:
            return
        bf_matter.clear(self.book, key)
        if key == "contents" and self.book.toc:
            self.book.toc = []
            self._refresh_contents_win()
        self.unsaved = True
        self.sync_matter_ui()

    def edit_section(self, key):
        """Open a front/back page in Specific Text Edit."""
        if self.book is None or getattr(self.book, "fixed_pdf", ""):
            messagebox.showinfo("Edit the page", "Pick a source first (Import Book step): the front and back pages are "
                                "edited together with the book." if self.book is None else
                                "This PDF's pages are printed as they are, so BookForge doesn't add pages to it.")
            return
        self.shelf.select(self.edit_tab())
        if th.TABS[self.cur_page][0] == "edit":
            self.editor.select_section(key)

    def _set_box(self, key, text):
        box = self.texts.get(key)
        if box is None or box.get("1.0", "end-1c") == text:
            return
        was = str(box.cget("state"))
        box.configure(state="normal")
        box.delete("1.0", "end")
        box.insert("1.0", text)
        box.configure(state=was)

    def sync_matter_ui(self):
        """The plain boxes and the Front & back list follow the pages edited in Specific Text Edit."""
        book = self.book
        for key, box in self.MATTER_BOXES.items():
            t = self.texts.get(box)
            if t is None:
                continue
            ov = bf_matter.override(book, key) if book is not None else None
            if ov is not None:
                self._set_box(box, bf_matter.plain_text(ov))
            try:
                t.configure(state="disabled" if ov is not None else "normal")
            except tk.TclError:
                pass
            lab = self.__dict__.get("matter_notes", {}).get(key)
            if lab is not None:
                lab.configure(text="Formatted in Book Editor, so it is changed there (Back to automatic "
                                   "there lets you type it here again)." if ov is not None else
                              "Plain text. For bold, italics, fonts, sizes or alignment use Edit with formatting.")
        for key, btn in self.__dict__.get("matter_states", {}).items():
            try:
                btn.configure(text=self.FRONT_BACK_BUTTONS[key] + ("  (changed)" if self.section_edited(key) else ""))
            except tk.TclError:
                pass

    def contents_changed_in_editor(self):
        """Specific Text Edit changed the contents: an open Edit contents window shows it too."""
        cw = self.contents_win
        if cw is not None and cw.alive() and self.book is cw.book_ref:
            cw.auto = contents_entries(self.book, self.collect())
            cw.rows = contents_rows(cw.auto, self.book.toc)
            cw.orig = list(self.book.toc or [])
            cw.fill(cw._sel())
        self.sync_matter_ui()

    def save_project_dialog(self):
        if not self._commit_editor():
            return False
        if self.book is None:
            messagebox.showinfo("Save project", "There's no book to save yet - pick a source first.")
            return False
        base = re.sub(r'[\\/:*?"<>|]+', " ", self.book.title or "My book").strip() or "My book"
        p = filedialog.asksaveasfilename(title="Save project", defaultextension=".bookforge", initialfile=base + ".bookforge",
                                         filetypes=[("BookForge project", "*.bookforge")])
        if not p:
            return False
        if not_the_source(p, self.collect()) != p:
            messagebox.showerror("Save project", "That file is the book's source, so saving the project there "
                                                 "would replace it. The source is never changed by BookForge: "
                                                 "save the project under another name.")
            return False
        self._embed_cover_art()
        self._embed_number_pictures()
        self._forge_keep()
        try:
            bf_edit.save_project(p, self.book, self.collect(), APP_VERSION)
        except Exception as e:
            messagebox.showerror("Save project", f"The project couldn't be saved ({e}).\n\nYour edits are still open "
                                                 "in BookForge - try saving somewhere else.")
            return False
        self.unsaved = False
        self._remember_project(p)
        self._say(f"Project saved: {os.path.basename(p)}", kind="ok")
        return True

    def _after_stopping(self, title, then):
        """Open project while BookForge is busy (it used to do nothing): ask to stop the preview or the printing
        files (as Cancel does: nothing is saved, the output folder isn't changed) and do `then` as soon as BookForge
        has stopped; work that can't be stopped (reading the book, saving finished files) is waited for. No question
        while it is being cancelled already. Returns True when `then` will be done (poll does it when idle)."""
        job, mode = self._job, getattr(self, "mode", "")
        cancelling = self._cancel.is_set()
        prog = self.__dict__.get("_prog")
        locked = prog is not None and prog.locked      # (the thread's own state: the window may not know it yet)
        try:
            can_cancel = job is not None and not cancelling and not locked and \
                str(self.cancel_btn.cget("state")) == "normal"
        except tk.TclError:
            can_cancel = False
        stop, keep = "Stop and open", "Keep going"                  # (the buttons of the question)
        later, not_now = "Open when finished", "Not now"
        if cancelling:
            ok = True
        elif can_cancel and mode == "preview":
            ok = self._ask_stop(title, "BookForge is making the preview. Stop it and open a project?",
                                "Nothing has been saved yet, so nothing is lost: click Preview book again any "
                                "time.", stop, keep)
        elif can_cancel:
            ok = self._ask_stop(title, "BookForge is making the printing files. Stop making them and open a project?",
                                "Nothing is saved when they are stopped: the output folder isn't changed.", stop, keep)
        elif job is not None and mode == "preview":
            ok = self._ask_stop(title, "BookForge is finishing the preview (this can't be stopped). Open a project as "
                                       "soon as it has finished?", "", later, not_now)
        elif job is not None:
            ok = self._ask_stop(title, "BookForge is saving the finished printing files (this can't be stopped). "
                                       "Open a project as soon as they are saved?", "", later, not_now)
        else:
            ok = self._ask_stop(title, "BookForge is reading the book (this can't be stopped). Open a project as "
                                       "soon as it has finished?", "", later, not_now)
        if not ok:
            return False
        if can_cancel:
            self.cancel_job()
        self._idle_action = then
        return True

    def _center_over_me(self, w):
        """Put a question window in the middle of BookForge's window (a third of the way down), on the screen."""
        try:
            w.update_idletasks()
            ww, wh = w.winfo_reqwidth(), w.winfo_reqheight()
            x = self.winfo_rootx() + max(0, (self.winfo_width() - ww) // 2)
            y = self.winfo_rooty() + max(0, (self.winfo_height() - wh) // 3)
            x = max(0, min(x, w.winfo_screenwidth() - ww))
            y = max(0, min(y, w.winfo_screenheight() - wh))
            w.geometry(f"+{x}+{y}")
        except tk.TclError:
            pass

    def _ask_stop(self, title, question, detail, yes, no):
        """The question Open project asks while BookForge is busy, in BookForge's own window style (like Replace
        existing files?): the heading, the question, a line saying what happens, and two buttons - `yes` (the main
        button, which has the focus: Return) gives True; `no`, Escape or closing the window give False."""
        s = shell.scaling(self)
        w = tk.Toplevel(self)
        w.title(T(title))
        w.configure(background=th.CARD)
        w.transient(self)
        w.resizable(False, False)
        self._dialog_head(w, title, question)
        fr = ttk.Frame(w, padding=(int(16 * s), int(2 * s), int(16 * s), int(16 * s)), style=self.S("Card.TFrame"))
        fr.pack(fill="both", expand=True)
        fr.columnconfigure(0, weight=1)
        def doing():
            job = self._job or {}
            return (T(job["text"]) + (f" \u2014 {T(job['detail'])}" if job.get("detail") else "")) \
                if job.get("text") else ""
        row = 0
        if detail:
            ttk.Label(fr, text=T(detail), style=self.S("CardHint.TLabel"), wraplength=int(460 * s),
                      justify="left").grid(row=row, column=0, sticky="w", pady=(0, int(6 * s)))
            row += 1
        # what BookForge is doing now, as the status line says it - shown as soon as there is something to say (a
        # job that has only just started may not have said anything yet)
        line = ttk.Frame(fr, style=self.S("Card.TFrame"))
        line_row = row
        try:
            ic = shell.icon("refresh", int(13 * s), th.C["accent.primary"])
            ttk.Label(line, image=ic, style=self.S("CardHint.TLabel")).pack(side="left", padx=(0, int(6 * s)))
            line._ic = ic
        except Exception:
            pass
        now = ttk.Label(line, text=doing(), style=self.S("CardHint.TLabel"), wraplength=int(440 * s),
                        justify="left")
        now.pack(side="left")
        if doing():
            line.grid(row=line_row, column=0, sticky="w", pady=(0, int(6 * s)))

        def follow():                               # (kept up to date while the question is open)
            try:
                if now.winfo_exists():
                    t = doing()
                    if t and t != now.cget("text"):
                        now.configure(text=t)
                    if t and not line.winfo_manager():
                        line.grid(row=line_row, column=0, sticky="w", pady=(0, int(6 * s)))
                    w.after(300, follow)
            except tk.TclError:
                pass
        w.after(300, follow)
        row += 1
        out = {"v": False}

        def pick(v):
            out["v"] = v
            w.destroy()
        bf = ttk.Frame(fr, style=self.S("Card.TFrame"))
        bf.grid(row=row, column=0, sticky="e", pady=(int(10 * s), 0))
        bg = th.C["bg.surface"]
        no_btn = ttk.Button(bf, text=T(no), style=shell.button_style(self, "secondary", bg), command=lambda: pick(False))
        yes_btn = ttk.Button(bf, text=T(yes), style=shell.button_style(self, "primary", bg), command=lambda: pick(True))
        for b in (no_btn, yes_btn):
            b.pack(side="left", padx=(int(6 * s), 0))
            b.bind("<Return>", lambda e, b=b: b.invoke())
        w.bind("<Escape>", lambda e: pick(False))
        w.protocol("WM_DELETE_WINDOW", lambda: pick(False))
        self._stop_dialog = w                       # (the tests answer it)
        w.default_btn = yes_btn
        self._center_over_me(w)
        yes_btn.focus_set()
        try:
            w.grab_set()
        except tk.TclError:
            pass
        w.wait_window()
        self._stop_dialog = None
        return out["v"]

    def _do_idle_action(self):
        """The action waiting for BookForge to finish (_after_stopping), now that it isn't busy (called by poll)."""
        act, self._idle_action = self.__dict__.get("_idle_action"), None
        if act is not None:
            act()

    def open_project_dialog(self):
        if self.busy:
            self._after_stopping("Open project", self.open_project_dialog)
            return
        self._commit_editor()
        if getattr(self, "unsaved", False) and not messagebox.askyesno(
                "Open project", "Open another project? Unsaved edits to the current book will be lost."):
            return
        p = filedialog.askopenfilename(title="Open project", filetypes=[("BookForge project", "*.bookforge"),
                                                                        ("All files", "*.*")])
        if not p:
            return
        self.open_project(p, ask=False)

    def open_project(self, p, ask=True):
        """Open a saved project (the Open project... dialog, or a recent project on the Home page). While BookForge
        is busy, it asks to stop first (_after_stopping) and opens the project when it has stopped."""
        if self.busy:
            self._after_stopping("Open project", lambda: self.open_project(p, ask))
            return
        if ask:
            self._commit_editor()
            if getattr(self, "unsaved", False) and not messagebox.askyesno(
                    "Open project", "Open another project? Unsaved edits to the current book will be lost."):
                return
        try:
            book, settings = bf_edit.load_project(p)
        except ValueError as e:
            messagebox.showerror("Open project", f"That project can't be opened: {e}.")
            return
        settings.pop("dark_mode", None)
        for k, d in DEFAULTS.items():             # settings that didn't exist when the project was saved: the standard
            if k not in COMPUTER_KEYS and not isinstance(d, list):    # ones, as it always printed (the book that was open
                settings.setdefault(k, d)                             # before left its own fonts, languages... in it)
        self.apply(settings)
        self._mode_changed()
        self.book, self.edited, self.unsaved = book, True, False
        self.forge_yours = set((getattr(book, "forge", None) or {}).get("yours") or [])     # (2.5.0)
        self._cover_thumb("front")
        self._cover_thumb("back")
        self.book_sig = self.source_sig(self.collect())
        self.fill_list()
        self.editor.reset()
        self.sync_matter_ui()
        self.shelf.select(self.edit_tab())
        self._built_state = None                     # (another book: its files haven't been made yet)
        self._book_switched(f"Another project was opened ({os.path.basename(p)}). The preview is being made "
                            "again for it\u2026")
        self._say(f"Opened project {os.path.basename(p)} - {len(book.chapters)} chapters.", kind="ok")
        self._remember_project(p)

    # ------------------------------------------------------------ page numbers as pictures
    # ------------------------------------------------------------ page numbers: custom position (BF-003)
    # (2.5.0, GitHub issue #11) A Custom position inside the text area prints one of three ways. The window shows
    # them as one choice; the book keeps them in the two settings it has always used, so projects and presets of
    # every version load and print exactly as before: "around" = pn_custom_wrap (BF-004, it wins over the other
    # setting, as it always has), "over" = pn_custom_over_text, "margin" = neither.
    PN_INSIDE = (("margin", N_("Not allowed: keep it in a margin")),
                 ("over", N_("The text goes through it (the number prints over the text)")),
                 ("around", N_("The text flows around it")))
    PN_INSIDE_TRACE = "pn_inside"          # (the trace's own name; not shown)

    def pn_inside_choice(self, s=None):
        """The choice for a number inside the text area ("margin" / "over" / "around"), from the two settings."""
        s = s if s is not None else {k: self.var(k).get() for k in ("pn_custom_over_text", "pn_custom_wrap")}
        if s.get("pn_custom_wrap"):
            return "around"
        return "over" if s.get("pn_custom_over_text") else "margin"

    def _pn_inside_chosen(self):
        """A choice made in the window: only the setting(s) it is about are written (choosing "around" leaves
        "Allow it inside the text area" as it was, which "around" always overruled)."""
        want = self.pn_inside_var.get()
        if want == self.pn_inside_choice():
            return
        if want == "around":
            self.var("pn_custom_wrap").set(True)
        else:
            self.var("pn_custom_wrap").set(False)
            self.var("pn_custom_over_text").set(want == "over")

    def _pn_inside_shown(self):
        """The choice follows the two settings (a project, a preset, Undo... can change them)."""
        v = self.__dict__.get("pn_inside_var")
        if v is not None and v.get() != self.pn_inside_choice():
            v.set(self.pn_inside_choice())

    def _custom_position_box(self, n, row):
        """Under "Position", only for "Custom position": where the middle of the number sits, in % of the finished
        book page (across from the spine / fold, down from the top), mirrored on facing pages or not, what happens
        when it is inside the text area, a picture of a left- and right-hand page with the number on them, and
        what the numbers mean in inches. Above it, for the other positions, a line saying Custom position exists
        (2.5.0: people didn't find it)."""
        holder = ttk.Frame(n, style=self.S("Card.TFrame"))
        holder.grid(row=row, column=0, columnspan=2, sticky="we")
        holder.columnconfigure(0, weight=1)
        self.pn_position_hint = self.hint(holder, 0, "Custom position: put the number anywhere on the page, even "
                                                     "inside the text - the text can flow around it or go through "
                                                     "it.", span=1, pady=(0, 4))
        box = ttk.Frame(holder, style=self.S("Card.TFrame"))
        box.grid(row=1, column=0, sticky="we", padx=(18, 0), pady=(0, 4))
        box.columnconfigure(1, weight=1)
        self.pn_custom_box = box
        self.spin(box, 0, "Across (% from the spine)", "pn_custom_x", 0, 100, 1, "0 = spine, 100 = outside")
        self.spin(box, 1, "Down (% from the top)", "pn_custom_y", 0, 100, 1, "0 = top, 100 = bottom")
        self.check(box, 2, "Mirror on facing pages", "pn_custom_mirror")
        inside_lab = ttk.Label(box, text="When the number is inside the text area:", style=self.S("Card.TLabel"),
                               justify="left")
        inside_lab.grid(row=3, column=0, columnspan=2, sticky="we", padx=6, pady=(6, 1))
        self.wrap_to_width(inside_lab)
        ch = ttk.Frame(box, style=self.S("Card.TFrame"))
        ch.grid(row=4, column=0, columnspan=2, sticky="we", padx=(18, 0))
        ch.columnconfigure(0, weight=1)
        self.pn_inside_var = tk.StringVar(value=self.pn_inside_choice())
        self.pn_inside_radios = []
        for i, (val, label) in enumerate(self.PN_INSIDE):
            rb = ttk.Radiobutton(ch, text=T(label), value=val, variable=self.pn_inside_var,
                                 style=self.S("Card.TRadiobutton"), command=self._pn_inside_chosen)
            rb.grid(row=i, column=0, sticky="we", padx=6, pady=1)
            self.wrap_button(rb)
            self.pn_inside_radios.append(rb)
        for key in ("pn_custom_over_text", "pn_custom_wrap"):
            self._trace_once(key, self._pn_inside_shown, self.PN_INSIDE_TRACE)
        self.spin(box, 5, "Clearance around the number (pt)", "pn_wrap_clear", 0, bf_folio.WRAP_CLEAR_MAX, 1)
        self.spin(box, 6, "Narrowest text beside it (in)", "pn_wrap_min", bf_folio.WRAP_MIN_RANGE[0],
                  bf_folio.WRAP_MIN_RANGE[1], 0.1, "less: the text goes below it")
        self.pn_wrap_rows = box.grid_slaves(row=5) + box.grid_slaves(row=6)   # (only for "flows around")
        self.pn_custom_canvas = tk.Canvas(box, width=236, height=150, highlightthickness=0, background=th.CARD)
        self.pn_custom_canvas.grid(row=7, column=0, columnspan=2, sticky="w", padx=6, pady=(4, 2))
        self.pn_custom_msg = ttk.Label(box, style=self.S("CardHint.TLabel"), justify="left", wraplength=420)
        self.pn_custom_msg.grid(row=8, column=0, columnspan=2, sticky="we", padx=6, pady=(0, 2))
        self.wrap_to_width(self.pn_custom_msg)
        self.after_idle(self.update_custom_position)

    def _custom_position_soon(self):
        if "pn_custom_box" not in self.__dict__:
            return
        job = self.__dict__.get("_pnc_job")
        if job:
            try:
                self.after_cancel(job)
            except (tk.TclError, ValueError):
                pass
        self._pnc_job = self.after(200, self.update_custom_position)

    def custom_position_state(self, s=None):
        """(values or None, problem or None, page width pt, page height pt, margins in pt (inner, outer, top,
        bottom), inside the text area?) for the Custom position as typed now."""
        s = s or self.collect()
        try:
            pw, ph = page_size_inches(s)
            W, H = pw * 72.0, ph * 72.0
            mi, mo, mt, mb = (float(s[k]) * 72.0 for k in ("margin_inner", "margin_outer", "margin_top",
                                                           "margin_bottom"))
        except (ValueError, KeyError, TypeError):
            W, H, mi, mo, mt, mb = 396.0, 612.0, 54.0, 54.0, 54.0, 54.0
        try:
            vals = (bf_folio.parse_percent(self._raw("pn_custom_x"), "Page number, across"),
                    bf_folio.parse_percent(self._raw("pn_custom_y"), "Page number, down"),
                    bool(s.get("pn_custom_mirror", True)))
        except ValueError as e:
            return None, str(e), W, H, (mi, mo, mt, mb), False
        return vals, None, W, H, (mi, mo, mt, mb), bf_folio.custom_in_text(vals, W, H, mi, mo, mt, mb)

    def update_custom_position(self):
        """Show the Custom position's boxes only when it is chosen; check the numbers, draw the two pages and say
        in plain words where the number goes (and when it would print over the text)."""
        self._pnc_job = None
        box = self.__dict__.get("pn_custom_box")
        if box is None:
            return
        try:
            custom = self.var("pn_position").get() == bf_folio.CUSTOM
            hint = self.__dict__.get("pn_position_hint")
            if hint is not None:                             # (the line about Custom position: for the others)
                hint.grid_remove() if custom else hint.grid()
            if not custom:
                box.grid_remove()
                return
            box.grid()
            s = self.collect()
            choice = self.pn_inside_choice(s)
            self._pn_inside_shown()
            for w in self.__dict__.get("pn_wrap_rows", ()):  # clearance and narrowest: only for "flows around"
                w.grid() if choice == "around" else w.grid_remove()
            vals, problem, W, H, (mi, mo, mt, mb), inside = self.custom_position_state(s)
            c = self.pn_custom_canvas
            c.delete("all")
            cw, chh = 236, 150
            k = min((cw - 16) / (2 * W), (chh - 22) / H)
            pw_, ph_ = W * k, H * k
            x0, y0 = (cw - 2 * pw_) / 2, 4
            try:                                             # the body text's line pitch and the number's size
                size = float(s.get("body_size") or 11)
                lead = size * float(s.get("line_spacing") or 1.3)
            except (TypeError, ValueError):
                size, lead = 11.0, 14.3
            nsize = max(9.0, size * 0.8)                     # (as the PDF draws it: bf_pdf furniture)
            clear, min_w = bf_folio.wrap_settings(s)
            for left in (True, False):                       # the left-hand (even) and right-hand (odd) page
                px = x0 if left else x0 + pw_
                c.create_rectangle(px, y0, px + pw_, y0 + ph_, fill="#FFFFFF", outline="#8A8A8A")
                tl = px + (mo if left else mi) * k
                tr = px + pw_ - (mi if left else mo) * k
                c.create_rectangle(tl, y0 + mt * k, tr, y0 + ph_ - mb * k, fill="#E3E3E3", outline="")
                nx = ny = None
                if vals is not None:
                    nx, ny = bf_folio.custom_point(vals, not left, W, H)
                # (2.5.0) the text as lines, so the three choices can be told apart: around the number (the same
                # zone the PDF makes, bf_folio.wrap_zone), under it ("goes through"), or as they are
                x_a, x_b = (mo, W - mi) if left else (mi, W - mo)       # the text area across, in points
                zone = None
                if nx is not None and choice == "around":
                    bw = nsize                       # ("13" in the PDF's Times digits: 2 x 0.5 em)
                    zone = bf_folio.wrap_zone(nx, ny, bw, nsize, (x_a, mb, x_b, H - mt), clear, lead, min_w)
                pitch = max(lead, 3.2 / k)                   # (lines at least 3 px apart, so the picture stays clear)
                yy = H - mt - pitch * 0.8
                while yy > mb + 1:
                    segs = [(x_a, x_b)]
                    if zone is not None and zone["zone"][1] - 0.01 <= yy <= zone["zone"][3] + 0.01:
                        segs = [zone["side"]] if zone["side"] is not None else []
                    for a, b in segs:
                        c.create_line(px + a * k + 1, y0 + (H - yy) * k, px + b * k - 1, y0 + (H - yy) * k,
                                      fill="#8A8A8A", width=1)
                    yy -= pitch
                if nx is not None:
                    cx, cy = px + nx * k, y0 + (H - ny) * k
                    c.create_text(cx, cy, text="12" if left else "13", fill="#B03A2E",
                                  font=th.semi(8))
            c.create_line(x0 + pw_, y0, x0 + pw_, y0 + ph_, fill="#555555", dash=(3, 2))
            c.create_text(x0 + pw_ / 2, y0 + ph_ + 9, text="left page", fill=th.MUTED, font=(th.UI, 8))
            c.create_text(x0 + pw_ * 1.5, y0 + ph_ + 9, text="right page", fill=th.MUTED, font=(th.UI, 8))
            if problem:
                self.pn_custom_msg.configure(text=T(problem), foreground=th.C["state.error"])
                return
            msg = [T("Percent of the whole finished page (not of the text area); the middle of the number sits on "
                     "the point. Mirror off: measured from the left edge of every page."),
                   T(bf_folio.custom_note(vals, W, H))]
            warn = False
            if inside and s.get("pn_custom_wrap"):
                msg.append(T("This is inside the text area (grey): the text flows around the numbers - it runs "
                             "beside them on the wider side and at full width above and below them."))
            elif inside and not s.get("pn_custom_over_text"):
                warn = True
                msg.append(T("This is inside the text area (grey): the numbers would print over the text, so the "
                             "preview and the printing files are not made. Move it into a margin, or choose how "
                             "the text meets it under \u201cWhen the number is inside the text area\u201d."))
            elif inside:
                warn = True
                msg.append(T("This is inside the text area (grey): the numbers print over the text. BookForge "
                             "does not move the text out of their way."))
            if min(vals[0], 100 - vals[0]) < 2 or min(vals[1], 100 - vals[1]) < 2:
                warn = True
                msg.append(T("It is at the very edge of the page: part of the number may be cut off."))
            if s.get("running_heads") and vals[1] * H / 100.0 < mt and 30 < vals[0] < 70:
                warn = True
                msg.append(T("The running headers are at the top of the page too and may overlap the numbers."))
            self.pn_custom_msg.configure(text=" ".join(msg), foreground=th.C["state.error"] if warn else th.MUTED)
        except (tk.TclError, AttributeError):
            return

    def _number_pictures_box(self, n, row):
        """Under "Numerals": what the choice means (row + 1) and - only for the picture numerals - the folder of
        pictures, their file names, size and spacing, whether they can be used and what a number looks like."""
        self.pn_hint = ttk.Label(n, style=self.S("CardHint.TLabel"), justify="left", wraplength=420)
        self.pn_hint.grid(row=row + 1, column=0, columnspan=2, sticky="we", padx=6, pady=(0, 2))
        self.wrap_to_width(self.pn_hint)
        box = ttk.Frame(n, style=self.S("Card.TFrame"))
        box.grid(row=row, column=0, columnspan=2, sticky="we", padx=(18, 0), pady=(0, 4))
        box.columnconfigure(1, weight=1)
        self.pn_box = box
        self.pn_rows = {}

        def folder_row(r, label, key, cmd):
            lab = ttk.Label(box, text=label, style=self.S("Card.TLabel"))
            lab.grid(row=r, column=0, sticky="w", padx=6, pady=3)
            f = ttk.Frame(box, style=self.S("Card.TFrame"))
            f.grid(row=r, column=1, sticky="we", padx=6, pady=3)
            f.columnconfigure(0, weight=1)
            ttk.Entry(f, textvariable=self.var(key), width=28, style=self.S("TEntry")).grid(row=0, column=0,
                                                                                         sticky="we")
            ttk.Button(f, text="Choose...", command=cmd, style=self.S("TButton")).grid(row=0, column=1, padx=(6, 0))
            return [lab, f]
        self.pn_rows["digits"] = folder_row(0, "Digit pictures folder", "pn_digits_dir", self.choose_digit_folder)
        self.pn_rows["whole"] = folder_row(1, "Number pictures folder", "pn_glyphs_dir", self.choose_number_folder)
        lab = ttk.Label(box, text="File names", style=self.S("Card.TLabel"))
        lab.grid(row=2, column=0, sticky="w", padx=6, pady=3)
        cb = ttk.Combobox(box, textvariable=self.var("pn_glyph_pattern"), values=bf_folio.PATTERNS, width=28,
                          style=self.S("TCombobox"))
        cb.grid(row=2, column=1, sticky="we", padx=6, pady=3)
        self.pn_rows["whole"] += [lab, cb]
        self.spin(box, 3, "Picture height (pt)", "pn_img_height", 0, bf_folio.IMG_HEIGHT_MAX, 0.5, "0 = automatic")
        self.spin(box, 4, "Space between digits (pt)", "pn_img_gap", 0, bf_folio.GAP_MAX, 0.25)
        self.pn_rows["gap"] = [w for w in box.grid_slaves(row=4)]
        self.pn_status = ttk.Label(box, style=self.S("CardHint.TLabel"), justify="left", wraplength=400)
        self.pn_status.grid(row=5, column=0, columnspan=2, sticky="we", padx=6, pady=(2, 0))
        self.wrap_to_width(self.pn_status)
        self.pn_sample = ttk.Label(box, style=self.S("Card.TLabel"), compound="left")
        self.pn_sample.grid(row=6, column=0, columnspan=2, sticky="w", padx=6, pady=(2, 4))
        self.after_idle(self.update_number_pictures)

    def _number_pictures_soon(self):
        """Check the page-number pictures again shortly (once typing stops)."""
        if "pn_box" not in self.__dict__:
            return
        job = self.__dict__.get("_pn_job")
        if job:
            try:
                self.after_cancel(job)
            except (tk.TclError, ValueError):
                pass
        self._pn_job = self.after(300, self.update_number_pictures)

    def update_number_pictures(self, force=False):
        """Show the picture settings only for the picture numerals; say whether the chosen pictures can be used,
        which numbers a whole-number folder has, and what a page number looks like."""
        self._pn_job = None
        box = self.__dict__.get("pn_box")
        if box is None:
            return
        try:
            s = self.collect()
        except tk.TclError:
            return
        mode = bf_folio.numerals(s)
        stamp = []
        for k in ("pn_digits_dir", "pn_glyphs_dir"):
            try:
                stamp.append(os.path.getmtime(s.get(k) or ""))
            except OSError:
                stamp.append(None)
        key = (mode, tuple(s.get(k) for k in PAGE_NUMBER_KEYS), s.get("pn_mode"), s.get("pn_position"),
               s.get("running_heads"), tuple(stamp), len(getattr(self.book, "pn_digits", None) or {}), str(box))
        if not force and key == self.__dict__.get("_pn_key"):
            return                                   # nothing that matters here changed
        self._pn_key = key
        hint = []
        if s.get("pn_mode", "").startswith("Roman") and mode != bf_folio.ARABIC:
            hint.append("The pages before chapter 1 keep i, ii, iii (Numbering: Roman front matter); these numerals "
                        "are for chapter 1 on.")
        if mode in (bf_folio.ROMAN_LOWER, bf_folio.ROMAN_UPPER):
            hint.append(f"Roman numerals go up to {bf_folio.ROMAN_MAX}; a bigger page number prints as 1, 2, 3.")
        if s.get("running_heads") and s.get("pn_position") in ("Top center",):
            hint.append("The running headers have the top centre, so the numbers are printed at the top outside edge.")
        if s.get("pn_position") == bf_folio.MIDDLE:
            hint.append("Middle outside edge: halfway down the outside margin - on the left of left-hand pages, on "
                        "the right of right-hand pages.")
        try:
            self.pn_hint.configure(text=" ".join(hint))
            self.pn_hint.grid() if hint else self.pn_hint.grid_remove()
        except tk.TclError:
            return
        if mode not in bf_folio.PICTURE_MODES:
            box.grid_remove()
            return
        box.grid()
        digits = mode == bf_folio.DIGIT_IMAGES
        for key, show in (("digits", digits), ("whole", not digits), ("gap", digits)):
            for w in self.pn_rows[key]:
                w.grid() if show else w.grid_remove()
        img, text = None, ""
        try:
            if digits:
                imgs, problems = bf_folio.check_digits(s.get("pn_digits_dir", ""))
                if problems:
                    copies = getattr(self.book, "pn_digits", None) or {}
                    text = "\u26a0 " + " ".join(problems) + (" The copies saved in the project will be used." if
                                                              len(copies) == 10 else
                                                              " Until then the numbers print as 1, 2, 3.")
                else:
                    text = "All ten digit pictures can be used. Sample: 128 and 3,047."
                    img = [bf_folio.compose_preview([imgs[d] for d in "128"], 36, 2),
                           bf_folio.compose_preview([imgs[d] for d in "3047"], 36, 2)]
            else:
                nums, sample, im, problems = bf_folio.check_pack(s.get("pn_glyphs_dir", ""),
                                                                 s.get("pn_glyph_pattern", ""))
                if problems:
                    text = N_("\u26a0 " + " ".join(problems) + " Until then the numbers print as 1, 2, 3.")
                else:
                    text = (f"Pictures for page numbers {bf_folio.describe_numbers(nums)}. Pages without a picture "
                            f"print their number as 1, 2, 3 (and BookForge says which). Sample: page {sample} "
                            f"(\u201c{bf_folio.pattern_name(s['pn_glyph_pattern'], sample)}\u201d).")
                    img = [bf_folio.compose_preview([im], 60, 0)]
        except Exception as e:                       # (a check: never in the way of the settings)
            text = f"(Couldn't check the pictures: {e})"
        self.pn_status.configure(text=text)
        if img:
            from PIL import Image
            gap = 24
            w = sum(i.size[0] for i in img) + gap * (len(img) + 1)
            h = max(i.size[1] for i in img) + 16
            paper = Image.new("RGBA", (w, h), (255, 255, 255, 255))    # on white, like the page
            x = gap
            for i in img:
                paper.alpha_composite(i, (x, (h - i.size[1]) // 2))
                x += i.size[0] + gap
            photo = tk_photo(paper)
            self.pn_sample.configure(image=photo)
            self.pn_sample.image = photo
            self.pn_sample.grid()
        else:
            self.pn_sample.configure(image="")
            self.pn_sample.image = None
            self.pn_sample.grid_remove()

    def choose_digit_folder(self):
        """Choose the folder of digit pictures: it is used only if all ten can be read."""
        cur = self.var("pn_digits_dir").get().strip()
        p = filedialog.askdirectory(title="Folder with the digit pictures 0-9", initialdir=cur or None)
        if not p:
            return
        imgs, problems = bf_folio.check_digits(p)
        if problems:
            messagebox.showerror("Digit pictures", "That folder can't be used for page numbers:\n\n" +
                                 "\n".join(problems) + "\n\nThe folder needs one picture per digit, named 0.png, "
                                 "1.png ... 9.png (PNG, JPEG, GIF, BMP or WebP; a transparent background works best).")
            return
        self.var("pn_digits_dir").set(p)
        if self.book is not None:
            self.book.pn_digits = bf_folio.digit_copies(p) or {}
        self.update_number_pictures(force=True)

    def choose_number_folder(self):
        """Choose the folder with a picture for each page number; its file-name pattern is worked out from the
        files (e.g. cistercian_128.png -> cistercian_{number}.png)."""
        cur = self.var("pn_glyphs_dir").get().strip()
        p = filedialog.askdirectory(title="Folder with a picture for each page number", initialdir=cur or None)
        if not p:
            return
        pattern = bf_folio.detect_pattern(p) or self.var("pn_glyph_pattern").get()
        nums, sample, im, problems = bf_folio.check_pack(p, pattern)
        if problems:
            messagebox.showerror("Number pictures", "That folder can't be used for page numbers:\n\n" +
                                 "\n".join(problems) + "\n\nIt needs one picture per page number, named the same "
                                 "way, e.g. 1.png, 2.png ... or cistercian_1.png, cistercian_2.png ...")
            return
        self.var("pn_glyphs_dir").set(p)
        self.var("pn_glyph_pattern").set(pattern)
        self.update_number_pictures(force=True)

    def _embed_number_pictures(self):
        """Keep copies of the digit pictures in the book (like the cover pictures), so a saved project still has
        them when the folder isn't there."""
        if self.book is None or self.var("pn_numerals").get() != bf_folio.DIGIT_IMAGES:
            return
        copies = bf_folio.digit_copies(self.var("pn_digits_dir").get().strip())
        if copies:
            self.book.pn_digits = copies

    def _matter_row(self, parent, row, key):
        """Under a plain text box: Edit with formatting... (Specific Text Edit) and what the box is now."""
        f = ttk.Frame(parent, style=self.S("Card.TFrame"))
        f.grid(row=row, column=0, columnspan=2, sticky="we", pady=(2, 0))
        f.columnconfigure(1, weight=1)
        ttk.Button(f, text="Edit with formatting...", style=self.S("TButton"),
                   command=lambda: self.edit_section(key)).grid(row=0, column=0, sticky="w")
        lab = ttk.Label(f, style=self.S("CardHint.TLabel"), justify="left", wraplength=420)   # (then: the room it gets)
        lab.grid(row=0, column=1, sticky="we", padx=8)
        self.wrap_to_width(lab)
        self.matter_notes[key] = lab

    # ------------------------------------------------------------ 5. Page Design
    # the Page Design step's sections, in order: key, title, icon
    LAY_SECTIONS = (("designs", N_("Page designs"), "columns"),       # (2.5.0, GitHub issue #11)
                    ("size", N_("Book size & pages"), "book"), ("margins", N_("Margins & spacing"), "ruler"),
                    ("fonts", N_("Fonts & typography"), "type"), ("chapters", N_("Chapter styling"), "layers"),
                    ("numbers", N_("Page numbers & headers"), "hash"),
                    ("hyph", N_("Hyphenation & line breaks"), "edit"),
                    ("titles", N_("Title alignment & position"), "align"),
                    ("more", N_("Additional settings"), "settings"))
    # the sizes shown as tiles (names from the full list, kept as they are): name, tile title, tile line
    LAY_SIZE_TILES = (("Letter (8.5 x 11 in)", "8.5 × 11 in", N_("Letter")),
                      ("Trade Paperback (6 x 9 in)", "6 × 9 in", N_("Trade paperback")),
                      ("Half Letter / Digest (5.5 x 8.5 in)", "5.5 × 8.5 in", N_("Digest")),
                      ("Paperback (5 x 8 in)", "5 × 8 in", N_("Paperback")),
                      ("A5 (5.83 x 8.27 in)", "A5", "148 × 210 mm"),
                      ("Custom", N_("Custom"), N_("Any size")))

    def _tab_layout(self, t):
        C = th.C
        s = shell.scaling(self)
        self.lay_pill = self.stage_pill("", "sparkle")
        t.columnconfigure(1, weight=0)
        page = self._page
        self.lay_cards = {}
        # ---- the sections: a row of buttons under the step's heading (it stays in view while the page scrolls)
        # that bring a section into view and open it
        nav = tk.Frame(page.head, background=C["bg.app"], height=int(28 * s))
        nav.grid(row=2, column=0, columnspan=3, sticky="we", pady=(int(12 * s), 0))
        nav.grid_propagate(False)
        nav.pack_propagate(False)
        self.lay_nav = {}
        for key, title, ic in self.LAY_SECTIONS:
            self.lay_nav[key] = shell.Tag(nav, title, command=lambda k=key: self._lay_goto(k), icon_name=ic,
                                          bg=C["bg.app"])
        nav.bind("<Configure>", lambda e: self._flow_chips(nav, list(self.lay_nav.values()), e.width), add="+")
        self._flow_chips(nav, list(self.lay_nav.values()), int(900 * s))

        # ---- (2.5.0, GitHub issue #11) page designs: the book's odd and even pages laid out in the page designer
        pdg = self.group(t, "Page designs", icon="columns", row=0, column=0, columnspan=2,
                         desc="Lay out the page each chapter starts on and the book's odd and even pages once "
                              "each - the page number anywhere, the chapter's title, words, pictures and lines - and "
                              "every page uses its design.")
        self.lay_cards["designs"] = pdg.card
        self._page_designs_card(pdg)

        # ---- 1. book size & pages
        g = self.group(t, "Book size & pages", icon="book", row=1, column=0, columnspan=2, tag=" ", teal=True)
        self.lay_cards["size"] = g.card
        self.size_tag = g.card.tag
        tiles = ttk.Frame(g, style=self.S("Card.TFrame"))
        tiles.grid(row=0, column=0, columnspan=3, sticky="we", pady=(0, int(12 * s)))
        self.size_tiles = []
        for name, title, sub in self.LAY_SIZE_TILES:
            tile = shell.ChoiceTile(tiles, title, sub, None, lambda n=name: self._pick_size(n),
                                    lambda n=name: self.var("page_size").get() == n, height=54)
            tile.bf_size = name
            self.size_tiles.append(tile)
        tiles.bind("<Configure>", lambda e: self._flow_size_tiles(tiles, e.width), add="+")
        self._flow_size_tiles(tiles, int(700 * s))
        self.columns(g, 3)
        self.fcombo(g, 1, 0, "Book page size", "page_size", list(PAGE_SIZES), colspan=3, pad=False, term="bleed_trim")
        self.size_custom = [self.fspin(g, 2, 0, "Custom width", "custom_w", 2, 17, 0.25).master,
                            self.fspin(g, 2, 1, "Custom height", "custom_h", 2, 17, 0.25).master]
        if self.var("page_size").get() != "Custom":         # (only for Custom; _refresh_layout_tags keeps it so)
            for fr in self.size_custom:
                fr.grid_remove()
        self.size_info = ttk.Label(g, style=self.S("Card.TLabel"), justify="left")
        self.size_info.grid(row=3, column=0, columnspan=3, sticky="we", pady=(0, 2))
        self.wrap_to_width(self.size_info)
        self.size_note = self.hint(g, 4, "", span=3)
        self.size_pages = self.hint(g, 5, "", span=3, pady=(4, 0))

        # ---- 2. margins & spacing
        m = self.group(t, "Margins & spacing", icon="ruler", desc="Inches. The inside margin leaves extra room for "
                       "the spine and glue.", row=2, column=0, columnspan=2)
        self.lay_cards["margins"] = m.card
        self.columns(m, 4)
        self.fspin(m, 0, 0, "Top margin", "margin_top", 0.2, 3, 0.05)
        self.fspin(m, 0, 1, "Bottom margin", "margin_bottom", 0.2, 3, 0.05)
        self.fspin(m, 0, 2, "Inside (spine) margin", "margin_inner", 0.2, 3, 0.05, term="inside_margin")
        self.fspin(m, 0, 3, "Outside margin", "margin_outer", 0.2, 3, 0.05, pad=False)
        self.hint(m, 1, "Inside (spine) margin: the edge that goes into the binding. Give it more room than the "
                        "outside, so no words disappear into the fold - thick books need more.", span=4,
                  pady=(0, 11))
        self.fspin(m, 2, 0, "Paragraph indent (in)", "indent", 0, 1.5, 0.05, colspan=2)
        self.fspin(m, 2, 2, "Space between paragraphs (pt)", "para_space", 0, 24, 1, colspan=2, pad=False)

        # ---- 3. fonts & typography
        f = self.group(t, "Fonts & typography", icon="type", row=3, column=0, columnspan=2)
        self.lay_cards["fonts"] = f.card
        self.columns(f, 3)
        self.font_combos += [          # (+=: the Book Structure step's contents fonts are made before this step)
            (self.fcombo(f, 0, 0, "Body text font", "font_family", self.fonts), "body")]
        self.fspin(f, 0, 1, "Body size (pt)", "body_size", 6, 30, 0.5)
        self.fspin(f, 0, 2, "Line spacing", "line_spacing", 1.0, 2.5, 0.05, hint="x font size", pad=False)
        self.font_combos.append((self.fcombo(f, 1, 0, "Titles & headings font", "heading_font",
                                             [SAME_BODY] + self.fonts), "head"))
        self.font_combos.append((self.fcombo(f, 1, 1, "Drop cap font", "dropcap_font", [SAME_HEAD, SAME_BODY] +
                                             self.fonts), "drop"))
        self.fcombo(f, 1, 2, "Alignment", "align", ["Justified", "Left"], pad=False)
        self.fcombo(f, 2, 0, "Poems / verse", "verse_style", ["Centered italic", "Indented"])
        fb = ttk.Frame(f, style=self.S("Card.TFrame"))
        fb.grid(row=2, column=1, columnspan=2, sticky="swe", pady=(0, 11))
        ttk.Button(fb, text="My fonts...", command=self.font_manager, style=self.S("TButton"),
                   image=shell.icon("plus", int(14 * s), C["text.muted"]), compound="left").pack(side="left")
        self._hint_beside(fb, T("use any font files, e.g. Medium + Medium Italic"), padx=8)
        cbx = ttk.Frame(f, style=self.S("Card.TFrame"))
        cbx.grid(row=3, column=0, columnspan=3, sticky="we")
        self.check(cbx, 0, "Bold titles and headings", "heading_bold", span=1)
        under = bf_ui_exp.layout(self) == "experimental"         # (3.0: a narrower column: one under the other)
        if under:
            cbx.columnconfigure(0, weight=1)
        self.check(cbx, int(under), "Indent the first paragraph of each chapter", "first_para_indent",
                   c=int(not under), span=1)
        self.font_count = ttk.Label(f, text="Looking for fonts...", style=self.S("CardHint.TLabel"))
        self.font_count.grid(row=4, column=0, columnspan=3, sticky="we", pady=(6, 0))
        self.wrap_to_width(self.font_count)

        # ---- 4. chapter styling
        c = self.group(t, "Chapter styling", icon="layers", row=4, column=0, columnspan=2, advanced=True)
        self.lay_cards["chapters"] = c.card
        self.combo(c, 0, "Each chapter starts on", "chapter_start",
                   ["New page", "Right-hand page", "Continuous"], term="chapter_starts")
        self.combo(c, 1, "Chapter number line", "chapter_label",
                   ["None", "Chapter 1", "Chapter One", "CHAPTER I", "1", "I"])
        self.combo(c, 2, "Chapter title case", "title_case", ["As written", "Title Case", "UPPERCASE"])
        self.spin(c, 3, "Chapter title size (pt)", "title_size", 10, 60, 1)
        self.spin(c, 4, "Sub-heading size (pt)", "sub_size", 8, 40, 0.5)
        self.check(c, 5, "Ornament under chapter titles", "ornament")
        self.check(c, 6, "Drop cap (large first letter) in each chapter", "drop_cap")
        self.spin(c, 7, "Drop cap height (lines)", "drop_cap_lines", 2, 5, 1)
        self.combo(c, 8, "Chapter opens with a quote", "drop_cap_quote",
                   ["Hang the quote in the margin", "Quote at text size before the letter",
                    "Make the quote big too", "No drop cap when a chapter opens with a quote"])
        self.combo(c, 9, "Section breaks print as", "scene_break",
                   ["Keep the source's own", "* * *", "*", "~ ~ ~", "# # #", "Blank space"])
        self.hint(c, 10, "A drop cap is a big first letter that sinks into the first lines (its font: Fonts & "
                         "typography). Section breaks are the gaps between scenes inside a chapter (*** or a blank "
                         "line in the text). Alignment and position of chapter titles: Title alignment & position.",
                  pady=(6, 0))
        # (2.5.0) chapters starting on designed pages: said here (the words still come from these settings)
        self.ch_designed_note = ttk.Label(c, text=T(
            "Chapters start on designed pages (Page designs): the page designer places their number line, title, "
            "sub-heading and ornament. The number line and title case here still give their words; the sizes, the "
            "ornament and the alignment still apply to parts, the contents title and other headings."),
            style=self.S("CardHint.TLabel"), justify="left")
        self.ch_designed_note.grid(row=11, column=0, columnspan=2, sticky="we", padx=6, pady=(6, 0))
        self.wrap_to_width(self.ch_designed_note)
        self.ch_designed_note.grid_remove()

        # ---- 5. page numbers & headers
        n = self.group(t, "Page numbers & headers", icon="hash", row=5, column=0, columnspan=2, advanced=True,
                       tag=None, term="page_numbering")
        self.lay_cards["numbers"] = n.card
        pos_cb = self.combo(n, 0, "Position", "pn_position", bf_folio.POSITIONS, term="recto_verso")
        self._custom_position_box(n, 1)             # only shown for "Custom position" (BF-003)
        style_cb = self.combo(n, 2, "Style", "pn_style", ["Rule above", "Plain", "Dashes"])
        self.combo(n, 3, "Numerals", "pn_numerals", bf_folio.NUMERALS)
        self._number_pictures_box(n, 4)
        self.combo(n, 6, "Numbering", "pn_mode",
                   ["Every page (title page = 1)", "Start at 1 on first chapter",
                    "Roman front matter, 1 on first chapter"])
        self.check(n, 7, "Hide number on chapter opening pages", "pn_hide_openers")
        self.check(n, 8, "Hide number on blank pages", "pn_hide_blank")
        self.check(n, 9, "Hide number on the title page", "pn_hide_title")
        self.check(n, 10, "Running headers (book title / chapter title)", "running_heads")
        self.hint(n, 11, "Running headers: a small line at the top of the pages - the book's title on left-hand "
                         "pages, the chapter's title on right-hand pages (not on chapter openings or blank pages).",
                  pady=(4, 0))
        # (2.5.0) with designed odd and even pages, the page designer sets these (greyed, and said so)
        self.pn_designed_widgets = [pos_cb, style_cb] + [w for r in (7, 8, 9, 10) for w in n.grid_slaves(row=r)] + \
            [self.pn_custom_box]
        self.pn_hide_openers_check = n.grid_slaves(row=7)[0]
        self.pn_designed_note = ttk.Label(n, text=T(
            "The odd and even pages are designed (Page designs): the number's place, style and hide ticks and the "
            "running headers are set in the page designer. Numerals and Numbering still apply."),
            style=self.S("CardHint.TLabel"), justify="left")
        self.pn_designed_note.grid(row=12, column=0, columnspan=2, sticky="we", padx=6, pady=(6, 0))
        self.wrap_to_width(self.pn_designed_note)
        self.pn_designed_note.grid_remove()

        # ---- 6. hyphenation & line breaks
        h = self.group(t, "Hyphenation & line breaks", icon="edit", row=6, column=0, columnspan=2, advanced=True)
        self.lay_cards["hyph"] = h.card
        self.combo(h, 0, "Hyphenate words", "hyph_lang", list(HYPH_LANGS), term="hyphenation")
        self.spin(h, 1, "Shortest word to hyphenate", "hyph_min", 3, 15, 1, "letters")
        self.check(h, 2, "Avoid a single short word alone on a paragraph's last line", "avoid_runts")
        self.hint(h, 3, "Hyphenation splits long words at the end of a line (by the rules of the language "
                        "chosen), so justified lines have smaller gaps between words. Off: words are never split.",
                  pady=(4, 2))
        hd = ttk.Label(h, text="Your hyphenation dictionary  (one word per line; hyphens show where it may break, "
                               "e.g. Ka-la-din.  A word with no hyphens is never split.)",
                       style=self.S("CardHint.TLabel"), wraplength=420)
        hd.grid(row=4, column=0, columnspan=2, sticky="we", padx=6, pady=(6, 2))
        self.wrap_to_width(hd)
        self.textbox(h, "hyph_words", height=4, width=40).grid(row=5, column=0, columnspan=2, sticky="nsew",
                                                                padx=6)

        # ---- 7. title alignment & position
        tg = self.group(t, "Title alignment & position", icon="align", row=7, column=0, columnspan=2,
                        advanced=True)
        self.lay_cards["titles"] = tg.card
        self.combo(tg, 0, "Title page alignment", "tp_align", TITLE_ALIGNS, width=14)
        self.spin(tg, 1, "Title page position", "tp_pos", 0, 90, 5, "%")
        self.spin(tg, 2, "Book title size (pt)", "tp_title_size", 0, 144, 1, "0 = auto")
        self.combo(tg, 3, "Chapter title alignment", "ch_align", TITLE_ALIGNS, width=14)
        self.spin(tg, 4, "Drop chapter start down (in)", "chapter_sink", 0, 4, 0.25, "0 = top")
        self.ch_designed_widgets = list(tg.grid_slaves(row=4))     # (2.5.0: a chapter page design places it)
        self.combo(tg, 5, "Part title alignment", "part_align", TITLE_ALIGNS, width=14)
        self.spin(tg, 6, "Part title position", "part_pos", 0, 90, 5, "%")
        self.spin(tg, 7, "Part title size (pt)", "part_size", 0, 144, 1, "0 = auto")
        note = ttk.Label(tg, style=self.S("CardHint.TLabel"), justify="left", wraplength=420,
                         text="Position % = how far down the text area the title starts (standard: title page 20, "
                              "parts 30). Title page: title, subtitle, author and credit line move together (the "
                              "bookplate stays centred). Chapter titles: the number line, title, subtitle and "
                              "ornament, and the headings BookForge adds (Contents, Work info, Notes). Headings "
                              "inside the text keep their own alignment from Book Editor. Drop chapter start down: "
                              "when the page has less room, the title goes only as low as still leaves room for the "
                              "chapter's first lines (or its opening picture) below it. Fonts: Titles & headings "
                              "font and Bold titles (Fonts & typography); chapter title size: Chapter styling. Used "
                              "by the PDFs, the Word document (same places on its pages), and the EPUB and web page "
                              "(alignment, the sizes set here, and space above for positions: a screen has no fixed "
                              "page). Cover title: Print & Export → Book cover.")
        note.grid(row=8, column=0, columnspan=2, sticky="we", padx=6, pady=(6, 0))
        self.wrap_to_width(note)

        # ---- 8. additional settings: characters, emoji, footnotes; typography presets
        x = self.group(t, "Additional settings", icon="settings", row=8, column=0, columnspan=2, advanced=True)
        self.lay_cards["more"] = x.card
        self.lab(x, 0, "Fonts for missing characters")
        ff = ttk.Frame(x, style=self.S("Card.TFrame"))
        ff.grid(row=0, column=1, sticky="we", padx=6, pady=3)
        ttk.Entry(ff, textvariable=self.var("fallback_fonts"), width=22, style=self.S("TEntry")).pack(
            side="left", fill="x", expand=True)
        self.fb_pick = tk.StringVar(value="Add a font...")
        fbc = ttk.Combobox(ff, state="readonly", width=16, style=self.S("TCombobox"))
        fbc.pack(side="left", padx=(6, 0))
        fbc.bind("<<ComboboxSelected>>", self._add_fallback_font)
        fbc._bf_choices = bf_i18n.Choices(fbc, self.fb_pick, self.fonts)   # (names shown translated, BF-002)
        self.font_combos.append((fbc, "fallback"))
        self.combo(x, 1, "Emoji in the PDF", "emoji_mode", list(bf_emoji.EMOJI_MODES))
        self.combo(x, 2, "Footnotes (Word and PDF sources)", "fn_place", list(FN_PLACES))
        fh = ttk.Label(x, text="Fonts tried in this order for characters your fonts don't have (other alphabets, "
                               "symbols, Chinese...), before the computer's own; your fonts still draw everything "
                               "they have. Emoji: Automatic keeps one-colour emoji from fonts unless some need "
                               "colour pictures (joined emoji, flags, skin tones) - then all are pictures.",
                       style=self.S("CardHint.TLabel"), wraplength=420, justify="left")
        fh.grid(row=3, column=0, columnspan=2, sticky="we", padx=6, pady=(4, 0))
        self.wrap_to_width(fh)
        tk.Frame(x, background=C["border.subtle"], height=1).grid(row=4, column=0, columnspan=2, sticky="we",
                                                                  pady=10)
        ttk.Label(x, text="Typography presets", style=self.S("CardStrong.TLabel")).grid(
            row=5, column=0, columnspan=2, sticky="w", padx=6, pady=(0, 2))
        self.hint(x, 6, "Keep your fonts, sizes, spacing, drop caps and headings in a file, and use them again in "
                        "another book. Applying one changes only those settings - nothing else - and asks first.",
                  pady=(0, 6))
        pb = ttk.Frame(x, style=self.S("Card.TFrame"))
        pb.grid(row=7, column=0, columnspan=2, sticky="we", padx=6)
        # (2.5.0) on two rows when the card is narrower than the two buttons (a longer language, a smaller screen)
        shell.flow(pb, [ttk.Button(pb, text="Save typography preset...", command=self.save_typography_preset,
                                   style=self.S("TButton"), image=shell.icon("save", int(14 * s), C["text.muted"]),
                                   compound="left"),
                        ttk.Button(pb, text="Apply typography preset...", command=self._apply_typography_asking,
                                   style=self.S("TButton"), image=shell.icon("download", int(14 * s),
                                                                             C["text.muted"]),
                                   compound="left")], gap=8, row_gap=6)

        # the section shown at the top of the page is marked in the row of sections
        canvas = page.canvas
        canvas.configure(yscrollcommand=lambda a, b, p=page: (p._set_scroll(a, b), self._lay_spy_soon()))
        side = page.side
        side.rowconfigure(0, weight=1)
        self.lay_preview = DesignPreview(self, side, "lay", "chapter", "Page preview", "Your pages with these fonts, sizes and margins",
                      choices=[("chapter", "Chapter opening"), ("body", "Text page"), ("title", "Title page")])
        self.panel("lay", self._refresh_layout_tags)
        self.after_idle(self._refresh_layout_tags)          # (the size lines, tag and pill from the start)

    @staticmethod
    def _flow_chips(frame, chips, width):
        """Lay buttons out left to right, starting a new line when the next one doesn't fit (the frame takes the
        height of the lines)."""
        if width <= 1:
            return
        x = y = 0
        gap = 8
        line = 0
        for ch in chips:
            w, h = ch.winfo_reqwidth(), ch.winfo_reqheight()
            if x and x + w > width:
                x, y = 0, y + line + 6
                line = 0
            ch.place(x=x, y=y)
            x += w + gap
            line = max(line, h)
        want = y + line
        if want and int(frame.cget("height")) != want:
            frame.configure(height=want)

    def _flow_size_tiles(self, frame, width):
        """Six tiles in a row, or three in two rows when the card is narrow."""
        per = 6 if width >= int(640 * shell.scaling(self)) else 3
        if getattr(frame, "_bf_per", None) == per:
            return
        frame._bf_per = per
        for i in range(6):
            frame.columnconfigure(i, weight=1 if i < per else 0, uniform="tiles" if i < per else "")
        for i, tile in enumerate(self.size_tiles):
            tile.grid(row=i // per, column=i % per, sticky="we", padx=(0 if i % per == 0 else 4, 0),
                      pady=(0 if i < per else 6, 0))

    def _pick_size(self, name):
        """A size tile: choose that size (the same setting as the full list)."""
        self.var("page_size").set(name)
        for tile in self.size_tiles:
            tile.draw()
        self._refresh_layout_tags()

    def _lay_goto(self, key):
        self._sec_goto("lay", key)

    def _lay_spy_soon(self):
        self._sec_spy_soon("lay")

    def _lay_spy(self, key=None):
        self._sec_spy("lay", key)

    # a step's row of section buttons (Page Design: lay_cards / lay_nav / LAY_SECTIONS; Print & Export: out_...)
    def _sec_parts(self, step):
        return (getattr(self, f"{step}_cards"), getattr(self, f"{step}_nav"),
                getattr(self, f"{step.upper()}_SECTIONS"))

    def _sec_goto(self, step, key):
        """A section button: open the section and bring it to the top of the page."""
        if step == "lay" and self.__dict__.get("exp_design") is not None and self.__dict__.get("_exp"):
            self.exp_design.section(key)                     # (3.0, the Experimental layout: that section alone)
            return
        cards, _nav, _secs = self._sec_parts(step)
        card = cards.get(key)
        if card is None:
            return
        try:
            card.set_open(True)
        except tk.TclError:
            pass

        def go():
            try:
                self.update_idletasks()
                self.pages[th.tab_index(step)]._fit()     # (an opened section: the page's height first)
            except tk.TclError:
                return
            self._scroll_to(card)
            self._sec_spy(step, key)
        self.after_idle(go)
        self.after(350, go)                                 # (and once more when the section's lines have wrapped)

    def _sec_spy_soon(self, step):
        jobs = self.__dict__.setdefault("_sec_jobs", {})
        if jobs.get(step):
            return
        jobs[step] = self.after(120, lambda: self._sec_spy(step))

    def _sec_spy(self, step, key=None):
        """Mark the section at the top of the page (or the one just chosen) in the row of sections."""
        self.__dict__.setdefault("_sec_jobs", {})[step] = None
        chosen_all = self.__dict__.setdefault("_sec_chosen", {})
        try:
            cards, nav, secs = self._sec_parts(step)
            if key is None:                     # (the same rule as the sidebar's: _section_at_top)
                key = self._section_at_top(self.pages[th.tab_index(step)],
                                           [(k, cards[k]) for k, _t, _i in secs if cards.get(k) is not None],
                                           chosen_all.get(step))
            else:
                chosen_all[step] = key
            for k, tag in nav.items():
                if tag.teal != (k == key):
                    tag.teal = k == key
                    tag.draw()
            if self._side_where() == step:
                self._side_mark("s:" + key)         # (the sidebar's sections follow the same - UI Phase 11)
        except (tk.TclError, AttributeError, KeyError):
            pass

    @staticmethod
    def _inches(v):
        return ("%.2f" % v).rstrip("0").rstrip(".")

    def _refresh_layout_tags(self):
        s = self.collect()
        self._page_design_rows()           # (2.5.0: Continuous mode, the page size and margins change what they say)
        problem = None
        try:
            w, h = page_size_inches(s)
            size = f"{w:g} × {h:g} in"
        except Exception as e:
            w = h = None
            problem = str(e)
            size = self.short_size(s.get("page_size"))
        self.size_tag.set_text(size)
        font = s.get("font_family") or ""
        self.lay_pill.set_text("%s · %s %g pt" % (size, font, float(s.get("body_size") or 0)))
        # the size tiles, the custom size boxes (only for Custom) and what the size is
        name = s.get("page_size")
        for tile in getattr(self, "size_tiles", []):
            try:
                tile.draw()
            except tk.TclError:
                pass
        custom = name == "Custom"
        for fr in getattr(self, "size_custom", []):
            try:
                fr.grid() if custom else fr.grid_remove()
            except tk.TclError:
                pass
        try:
            if problem:
                self.size_info.configure(text=T(problem), foreground=th.C["state.error"])
            else:
                mm = "%s × %s mm" % (("%.1f" % (w * 25.4)).rstrip("0").rstrip("."),
                                     ("%.1f" % (h * 25.4)).rstrip("0").rstrip("."))
                self.size_info.configure(text=T("Final trimmed size: {0} × {1} in ({2})").format(
                    self._inches(w), self._inches(h), mm), foreground="")
            self.size_note.configure(text=T(SIZE_NOTES.get(name, "")) if name in SIZE_NOTES else "")
            bits = []
            if w is not None:
                try:
                    tw = w - float(s.get("margin_inner")) - float(s.get("margin_outer"))
                    th_ = h - float(s.get("margin_top")) - float(s.get("margin_bottom"))
                    bits.append(T("Text area inside the margins: {0} × {1} in.").format(self._inches(tw),
                                                                                       self._inches(th_))
                                if tw > 0 and th_ > 0 else T("The margins leave no room for the text on this "
                                                             "page size."))
                except (TypeError, ValueError):
                    pass
            pages = getattr(self, "_last_pages", 0) if self.book is not None else 0
            bits.append(T("Pages: {0} in your last preview.").format(pages) if pages else
                        T("Pages: counted when you preview the book."))
            self.size_pages.configure(text=" ".join(bits))
        except (tk.TclError, AttributeError):
            pass

    def _apply_typography_asking(self):
        """Apply typography preset... on the Page Design step: say how many of the settings it changes, and ask."""
        p = filedialog.askopenfilename(title="Apply typography preset", initialdir=app_dir(),
                                       filetypes=[("BookForge typography preset", "*.json"), ("All files", "*.*")])
        if not p:
            return 0
        try:
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
            data = bf_fonts.migrate(dict(data)) if isinstance(data, dict) else {}
        except (OSError, ValueError):
            data = {}
        cur = self.collect()
        changes = [k for k in TYPOGRAPHY_KEYS if k in data and data[k] != cur.get(k)]
        if data and not changes:
            messagebox.showinfo("Typography preset", "That preset's typography settings are the ones you already "
                                                     "have: nothing to change.")
            return 0
        if changes and not messagebox.askyesno(
                "Apply typography preset",
                T("Apply “{0}”? It replaces {1} of your typography settings (fonts, sizes, spacing, drop caps, "
                  "headings) with the preset's. Nothing else changes.").format(os.path.basename(p), len(changes))):
            return 0
        return self.apply_typography_preset(path=p)

    def _widgets_for(self, key):
        name = str(self.var(key))
        out, todo = [], [self.pages[th.tab_index("lay")].inner]
        while todo:
            w = todo.pop()
            todo.extend(w.winfo_children())
            try:
                if str(w.cget("textvariable")) == name:
                    out.append(w)
            except tk.TclError:
                pass
        return out

    # ------------------------------------------------------------ 7. Print & Export
    LAYOUT_TILES = (("Folio - 2 pages per side", N_("Folio"), N_("2 pages/side")),
                    ("Quarto - 4 pages per side", N_("Quarto"), N_("4 pages/side")),
                    ("Octavo - 8 pages per side", N_("Octavo"), N_("8 pages/side")),
                    ("Sextodecimo - 16 pages per side", N_("Sextodecimo"), N_("16 pages/side")))
    OUT_SECTIONS = (("formats", N_("Output formats"), "file"), ("binding", N_("Binding & imposition"), "layers"),
                    ("printer", N_("Printer & paper"), "printer"), ("cover", N_("Book cover"), "book"),
                    ("advanced", N_("Advanced output settings"), "settings"), ("save", N_("Save location"), "folder"))
    FORMAT_ROWS = (("fmt_pdf", "Print-ready PDF (pages in reading order)",
                    N_("Your pages one after another, at the book's page size: to print as they are or send to a "
                       "print shop.")),
                   ("fmt_impose", "Imposed PDF for binding (pages arranged on sheets to fold)",
                    N_("Several pages on each sheet of printer paper, in the order that comes out right when the "
                       "sheets are folded.")),
                   ("fmt_cover", "Wraparound cover template PDF (front, spine, back)",
                    N_("Back, spine and front on one sheet, with the spine sized for your page count.")),
                   ("fmt_epub", "EPUB e-book", N_("For e-readers and reading apps.")),
                   ("fmt_docx", "Word document (.docx, editable)", N_("To keep editing in a word processor.")),
                   ("fmt_html", "Web page (.html)", N_("One page to read in a web browser.")),
                   ("fmt_txt", "Plain text (.txt)", N_("The words only, without formatting.")))
    FORMAT_SHORT = {"fmt_pdf": N_("Print PDF"), "fmt_impose": N_("Imposed PDF"), "fmt_cover": N_("Cover PDF"),
                    "fmt_epub": N_("EPUB"), "fmt_docx": N_("Word"), "fmt_html": N_("Web page"),
                    "fmt_txt": N_("Plain text")}

    def _tab_output(self, t):
        """Print & Export (UI Phase 9): what to make, how the pages go on the sheets, the printer, the cover, the
        fine adjustments and where the files go - every 2.0.0 setting, in sections with a row of buttons under
        the heading; the side column shows the printing sheets worked out by the imposition engine, the checks
        before generating (from the real settings and the last preview's page count) and Generate."""
        C = th.C
        s = shell.scaling(self)
        page = self._page
        self.out_pill = self.stage_pill("Ready to generate", "check")
        t.columnconfigure(1, weight=0)
        self.out_cards, self.job_buttons, self.out_more = {}, [], {}
        nav = tk.Frame(page.head, background=C["bg.app"], height=int(28 * s))
        nav.grid(row=2, column=0, columnspan=3, sticky="we", pady=(int(12 * s), 0))
        nav.grid_propagate(False)
        nav.pack_propagate(False)
        self.out_nav = {}
        for key, title, ic in self.OUT_SECTIONS:
            self.out_nav[key] = shell.Tag(nav, title, command=lambda k=key: self._sec_goto("out", k), icon_name=ic,
                                          bg=C["bg.app"])
        nav.bind("<Configure>", lambda e: self._flow_chips(nav, list(self.out_nav.values()), e.width), add="+")
        self._flow_chips(nav, list(self.out_nav.values()), int(900 * s))
        page.canvas.configure(yscrollcommand=lambda a, b, p=page: (p._set_scroll(a, b), self._sec_spy_soon("out")))

        # ---- 1. output formats
        o = self.group(t, "Output formats", icon="file", desc="Tick every file you want BookForge to make.",
                       row=1, column=0, columnspan=2)
        self.out_cards["formats"] = self.files_card = o.card
        self.columns(o, 2)
        printing = ("fmt_pdf", "fmt_impose", "fmt_cover")
        digital = ("fmt_epub", "fmt_docx", "fmt_html", "fmt_txt")
        self.out_tiles = [
            shell.ChoiceTile(o, "Physical book printing", "Fold & bind sheets", "printer",
                             lambda: self._sec_goto("out", "binding"), lambda: any(self.var(k).get() for k in printing),
                             height=62),
            shell.ChoiceTile(o, "Digital export", "E-books & documents", "monitor",
                             lambda: self._fmt_checks["fmt_epub"].focus_set(),
                             lambda: any(self.var(k).get() for k in digital), height=62)]
        self.out_tiles[0].grid(row=0, column=0, sticky="we", padx=(0, 6), pady=(0, int(12 * s)))
        self.out_tiles[1].grid(row=0, column=1, sticky="we", padx=(6, 0), pady=(0, int(12 * s)))
        for k in printing + digital:
            self._trace_once(k, self._redraw_out_tiles)
        self._fmt_checks = {}
        wrap_style = "Fmt." + self.S("Card.TCheckbutton")       # (long words - other languages - wrap in the column)

        def wrap_checks(e):
            try:
                ttk.Style(self).configure(wrap_style, wraplength=max(120, e.width - int(30 * s)))
            except tk.TclError:
                pass
        for col, (title, keys) in enumerate((("For printing", printing), ("Digital files", digital))):
            f = ttk.Frame(o, style=self.S("Card.TFrame"))
            f.grid(row=1, column=col, sticky="nwe", padx=(0, 10) if col == 0 else (10, 0))
            f.columnconfigure(0, weight=1)
            if col == 0:
                f.bind("<Configure>", wrap_checks, add="+")
            ttk.Label(f, text=title, style=self.S("CardAccent.TLabel")).grid(row=0, column=0, sticky="w",
                                                                           pady=(0, 4))
            r = 1
            for key, text, desc in self.FORMAT_ROWS:
                if key not in keys:
                    continue
                cb = ttk.Checkbutton(f, text=text, variable=self.var(key), style=wrap_style)
                cb.grid(row=r, column=0, sticky="w", pady=(4, 0))
                self._fmt_checks[key] = cb
                lab = ttk.Label(f, text=desc, style=self.S("CardHint.TLabel"), justify="left")
                lab.grid(row=r + 1, column=0, sticky="we", padx=(int(26 * s), 0), pady=(0, 4))
                self.wrap_to_width(lab)
                r += 2

        # ---- 2. binding & imposition
        b = self.group(t, "Binding & imposition", icon="layers",
                       desc="How your pages are arranged on the printer paper, so the printed sheets can be folded "
                            "and bound in order.", row=2, column=0, columnspan=2, term="imposition")
        self.out_cards["binding"] = self.bind_card = b.card
        hb = ttk.Frame(b.card.head, style=self.S("Card.TFrame"))
        hb.grid(row=0, column=2, sticky="e")
        ttk.Button(hb, text="Help me choose…", style=shell.button_style(self, "secondary", C["bg.surface"], small=True),
                   image=shell.icon("sparkle", int(14 * s), C["accent.primary"]), compound="left",
                   command=self.binding_guide).pack(side="left", padx=(0, 6))
        ttk.Button(hb, text="How it works", style=shell.button_style(self, "secondary", C["bg.surface"], small=True),
                   image=shell.icon("help", int(14 * s), C["text.muted"]), compound="left",
                   command=lambda: bf_help.open_help(self, topic=bf_help.IMPOSED_TOPIC)).pack(side="left")
        tiles = ttk.Frame(b, style=self.S("Card.TFrame"))
        tiles.grid(row=0, column=0, columnspan=2, sticky="we", pady=(0, 12))
        self.layout_tiles = []
        for i, (value, name, sub) in enumerate(self.LAYOUT_TILES + ((None, N_("Other layouts"), N_("Zine, small books")),)):
            tiles.columnconfigure(i, weight=1, uniform="t")
            if value:
                cmd, on = (lambda v=value: self.var("imp_layout").set(v)), (lambda v=value: self.var("imp_layout").get() == v)
            else:
                cmd = lambda: self.layout_combo.focus_set() or self.tk.call("ttk::combobox::Post", self.layout_combo)
                on = lambda: self.var("imp_layout").get() not in {v for v, _n, _s in self.LAYOUT_TILES}
            tile = shell.ChoiceTile(tiles, name, sub, None if value else "settings", cmd, on, height=74,
                                    art=self._layout_art(value) if value else None)
            tile.grid(row=0, column=i, sticky="we", padx=(0, 8) if i < 4 else 0)
            self.layout_tiles.append(tile)
        self._trace_once("imp_layout", lambda: [x.draw() for x in getattr(self, "layout_tiles", [])])
        self.bind_info = self.notice(b, "", "", row=1, column=0, columnspan=2, pady=(0, 12))
        bf_ = ttk.Frame(b, style=self.S("Card.TFrame"))
        bf_.grid(row=2, column=0, columnspan=2, sticky="we")
        self.columns(bf_, 3)
        self.layout_combo = self.fcombo(bf_, 0, 0, "Page layout", "imp_layout", LAYOUT_NAMES, colspan=3, pad=False,
                                        term=lambda: bf_help.layout_term(self.var("imp_layout").get()))
        self.fcombo(bf_, 1, 0, "Signature format", "sig_format", SIG_FORMATS, term="signature")
        self.fspin(bf_, 1, 1, "Sheets per signature", "sig_sheets", 1, 40, 1, hint="standard signatures")
        self.fspin(bf_, 1, 2, "Flyleafs (blank leaves each end)", "flyleafs", 0, 10, 1, pad=False, term="flyleaf")
        mb = self._subsection(b, 3, "More binding options", "bind_more",
                              desc="Custom signature sizes, part of the book only, turned pages and separate files "
                                   "per signature.")
        mb.columnconfigure(1, weight=1)
        self.entry(mb, 0, "Custom signature sizes", "sig_custom", 24, term="custom_signatures")
        sh = ttk.Label(mb, text="sheets per signature, in order, e.g. 4, 4, 6, 6 (only as many as the book needs)",
                       style=self.S("CardHint.TLabel"), justify="left")
        sh.grid(row=1, column=1, sticky="we", padx=6)
        self.wrap_to_width(sh)
        self.entry(mb, 2, "Page range", "imp_range", 24)
        ttk.Label(mb, text="blank = all pages; e.g. 1-8, 10, 12-", style=self.S("CardHint.TLabel")).grid(
            row=3, column=1, sticky="w", padx=6)
        self.combo(mb, 4, "Rotate source pages", "imp_source_rot", list(SOURCE_ROT), width=34)
        self.combo(mb, 5, "Files to make", "imp_files", ["Aggregated file only",
                                                          "Both aggregated & per-signature files",
                                                          "Signature files only"], width=34)

        # ---- 3. printer & paper
        pr = self.group(t, "Printer & paper", icon="printer", desc="The paper in your printer and how it prints "
                        "the second side.", row=3, column=0, columnspan=2)
        self.out_cards["printer"] = pr.card
        top = ttk.Frame(pr, style=self.S("Card.TFrame"))
        top.grid(row=0, column=0, columnspan=2, sticky="we")
        self.columns(top, 2)
        self.fcombo(top, 0, 0, "Printer paper size", "sheet_size", list(SHEETS))
        self.fcombo(top, 0, 1, "Printer", "printer_type", ["Duplex (two-sided printer)",
                                                           "Single-sided (fronts and backs files)",
                                                           "Single-sided, backs in reverse order"], pad=False,
                    term="duplex")
        self.paper_lbl = ttk.Label(pr, style=self.S("CardHint.TLabel"), wraplength=330, justify="left")
        self.paper_lbl.grid(row=1, column=0, columnspan=2, sticky="we", padx=6, pady=(0, 8))
        self.wrap_to_width(self.paper_lbl)
        self.flip_info = self.notice(pr, "", "", row=2, column=0, columnspan=2, pady=(0, 8))
        self.check(pr, 3, "Rotate back sides 180° (flip on the other edge)", "rotate_back")
        pm = self._subsection(pr, 4, "More printer options", "printer_more",
                              desc="Turn the paper, the unit for paper sizes, or a paper size of your own.")
        self.check(pm, 0, "Rotate paper 90°", "rotate_paper")
        self.lab(pm, 1, "Display unit for paper selection")
        self.unit_disp = tk.StringVar()
        ucb = ttk.Combobox(pm, state="readonly", width=16, style=self.S("TCombobox"))
        ucb.grid(row=1, column=1, sticky="w", padx=6, pady=3)
        ucb.bind("<<ComboboxSelected>>", lambda e: self._paper_unit_chosen())
        ucb._bf_choices = bf_i18n.Choices(ucb, self.unit_disp, [n for _c, n, _w in UNIT_CHOICES])
        # A custom size is only used when this is ticked (ticking it sets Printer paper size to Custom, and choosing
        # Custom in the list ticks it); otherwise the boxes are greyed out and the chosen preset is used.
        self.custom_paper_on = tk.BooleanVar(value=False)
        ttk.Checkbutton(pm, text="Use a custom printer paper size", variable=self.custom_paper_on,
                        command=self._custom_paper_toggled, style=self.S("Card.TCheckbutton")).grid(
            row=2, column=0, columnspan=2, sticky="w", padx=6, pady=(6, 2))
        self.lab(pm, 3, "Custom printer paper size")
        cf = ttk.Frame(pm, style=self.S("Card.TFrame"))
        cf.grid(row=3, column=1, sticky="w", padx=6, pady=3)
        self.sheet_w_text, self.sheet_h_text = tk.StringVar(), tk.StringVar()
        self.sheet_entries = (ttk.Entry(cf, textvariable=self.sheet_w_text, width=9, style=self.S("TEntry")),
                              ttk.Entry(cf, textvariable=self.sheet_h_text, width=9, style=self.S("TEntry")))
        self.sheet_entries[0].pack(side="left")
        ttk.Label(cf, text=" × ", style=self.S("Card.TLabel")).pack(side="left")
        self.sheet_entries[1].pack(side="left")
        self.sheet_unit_lbl = ttk.Label(cf, style=self.S("CardHint.TLabel"))
        self.sheet_unit_lbl.pack(side="left", padx=(6, 0))
        self.sheet_msg = ttk.Label(pm, style=self.S("CardHint.TLabel"), wraplength=330, justify="left")
        self.sheet_msg.grid(row=4, column=1, sticky="we", padx=6)
        self.wrap_to_width(self.sheet_msg)
        for v in (self.sheet_w_text, self.sheet_h_text):
            v.trace_add("write", lambda *a: self._custom_paper_typed())
        for k in ("sheet_size", "sheet_unit", "sheet_w", "sheet_h", "rotate_paper"):
            self._trace_once(k, self._paper_changed)
        self._paper_changed()

        # ---- 4. book cover (closed in Guided mode, as 2.0.0's Cover card)
        c = self.group(t, "Book cover", icon="book", row=4, column=0, columnspan=2, advanced=True)
        self.out_cards["cover"] = c.card
        self.cover_info = self.notice(c, "", "", row=0, column=0, columnspan=2, pady=(0, 6))
        self._cover_sub(c, 1, "Spine")
        self.combo(c, 2, "Paper weight (sets spine width)", "paper", PAPER_CHOICES)
        # (BF-020) any other paper: one sheet's thickness, used only with "Custom thickness" in the list above
        self.lab(c, 3, "Paper thickness (one sheet)")
        tf = ttk.Frame(c, style=self.S("Card.TFrame"))
        tf.grid(row=3, column=1, sticky="we", padx=6, pady=3)
        sp = ttk.Spinbox(tf, textvariable=self.var("paper_thickness"), from_=0, to=2, increment=0.0005, width=8,
                         style=self.S("TSpinbox"))
        sp.pack(side="left")
        cu = ttk.Combobox(tf, state="readonly", width=4, values=PAPER_UNITS,
                          textvariable=self.var("paper_thickness_unit"), style=self.S("TCombobox"))
        cu.pack(side="left", padx=(4, 0))
        self._hint_beside(tf, T("ten sheets measured together ÷ 10"))
        self._thickness_widgets = (sp, cu)
        self._trace_once("paper", self._paper_thickness_state)
        self._paper_thickness_state()
        self.spin(c, 4, "Spine width (inches)", "spine_width", 0, 4, 0.01, "0 = estimate it")
        self.wrap_to_width(ttk.Label(c, text="For the best fit, measure the thickness of your printed pages and type "
                                             "it here.", style=self.S("CardHint.TLabel"), wraplength=250,
                                     justify="left")).grid(row=5, column=1, sticky="we", padx=6)
        self._cover_sub(c, 6, "Pictures and title")
        self.cover_thumbs = {}
        for r, which in ((7, "front"), (8, "back")):
            ttk.Label(c, text="Front cover picture" if which == "front" else "Back cover picture",
                      style=self.S("Card.TLabel")).grid(
                row=r, column=0, sticky="nw", padx=6, pady=(6, 3))
            fr = ttk.Frame(c, style=self.S("Card.TFrame"))
            fr.grid(row=r, column=1, sticky="we", padx=6, pady=3)
            fr.columnconfigure(0, weight=1)
            ttk.Entry(fr, textvariable=self.var(f"cover_{which}_image"), width=22, style=self.S("TEntry")).grid(
                row=0, column=0, sticky="we")
            ttk.Button(fr, text="Browse...", style="Tool.TButton",
                       command=lambda w=which: self.browse_cover(w)).grid(row=0, column=1, padx=(6, 0))
            ttk.Button(fr, text="Clear", style="Tool.TButton",
                       command=lambda w=which: self.clear_cover(w)).grid(row=0, column=2, padx=(4, 0))
            self.cover_thumbs[which] = ttk.Label(fr, style=self.S("CardHint.TLabel"))
            self.cover_thumbs[which].grid(row=1, column=0, columnspan=3, sticky="w", pady=(2, 0))
            self._trace_once(f"cover_{which}_image", lambda w=which: self._cover_thumb(w))
        self.combo(c, 9, "Pictures", "cover_image_fit", bf_pictures.COVER_FITS, width=34)
        self.check(c, 10, "Print the title and author over the front picture", "cover_text_over_art")
        # the front cover's own title placement (the cover is laid out apart from the title page)
        self.combo(c, 11, "Cover title alignment", "cover_align", COVER_ALIGNS, width=20)
        self.spin(c, 12, "Cover title position", "cover_pos", 5, 85, 1, "% down")
        self.check(c, 13, "Also print the front picture as the first page of the book", "cover_art_in_book")
        pv = ttk.Frame(c, style=self.S("Card.TFrame"))
        pv.grid(row=14, column=0, columnspan=2, sticky="w", padx=6, pady=(4, 2))
        pcb = ttk.Button(pv, text="Preview cover", style=self.S("TButton"),
                         image=shell.icon("eye", int(14 * s), C["text.muted"]), compound="left",
                         command=lambda: self.preview_book(view="cover"))
        pcb.pack(side="left")
        self.job_buttons.append(pcb)
        ttk.Label(pv, text="  real size, with the spine for your page count",
                  style=self.S("CardHint.TLabel")).pack(side="left")
        self._cover_sub(c, 15, "Back cover text")
        ttk.Label(c, text="Back cover text (optional):", style=self.S("Card.TLabel")).grid(row=16, column=0,
                                                                                            columnspan=2, sticky="w",
                                                                                            padx=6)
        self.textbox(c, "blurb", height=6, width=40).grid(row=17, column=0, columnspan=2,
                                                          sticky="nsew", padx=6)
        bfr = ttk.Frame(c, style=self.S("Card.TFrame"))
        bfr.grid(row=18, column=0, columnspan=2, sticky="we", padx=6)
        bfr.columnconfigure(0, weight=1)
        self._matter_row(bfr, 0, "blurb")

        # ---- 5. advanced output settings: page placement and marks (closed in Guided mode, as in 2.0.0)
        a = self.group(t, "Advanced output settings", icon="settings", row=5, column=0, columnspan=2, advanced=True,
                       desc="Where the pages sit on each sheet, and the marks printed for folding, cutting and "
                            "sewing. The standard settings suit most books.")
        self.out_cards["advanced"] = a.card
        a.columnconfigure(0, weight=1)
        pl = self._out_part(a, 0, "Page placement", "columns", "Only for the imposed PDF: the space each page gets "
                            "on the sheet.")
        self.combo(pl, 0, "Page scaling", "imp_scaling", bf_impose.SCALINGS)
        self.combo(pl, 1, "Page position", "imp_position", bf_impose.POSITIONS)
        mx, ox = bf_impose.MARGIN_MAX_PT, bf_impose.OFFSET_MAX_PT
        self.spin(pl, 2, "Fore-edge margin (pt)", "imp_fore", 0, mx, 1, "72 pt = 1 inch")
        self.spin(pl, 3, "Binding margin (pt)", "imp_binding", 0, mx, 1, "at the spine")
        self.spin(pl, 4, "Top margin (pt)", "imp_top", 0, mx, 1)
        self.spin(pl, 5, "Bottom margin (pt)", "imp_bottom", 0, mx, 1)
        self.spin(pl, 6, "Offset toward fore-edge (pt)", "imp_offset_x", -ox, ox, 1, "negative = toward the spine")
        self.spin(pl, 7, "Offset toward top (pt)", "imp_offset_y", -ox, ox, 1, "negative = toward the bottom")
        self.placement_msg = ttk.Label(pl, text=PLACEMENT_HINT, style=self.S("CardHint.TLabel"), wraplength=300,
                                       justify="left")
        self.placement_msg.grid(row=8, column=0, columnspan=2, sticky="we", padx=6)
        self.wrap_to_width(self.placement_msg)
        for k in PLACEMENT_BOXES:
            self._trace_once(k, self._placement_typed)
        pb = ttk.Frame(pl, style=self.S("Card.TFrame"))
        pb.grid(row=9, column=0, columnspan=2, sticky="w", padx=6, pady=(4, 6))
        ttk.Button(pb, text="Adjust page placement…", style=self.S("TButton"), command=self.open_placement,
                   image=shell.icon("columns", int(14 * s), C["text.muted"]), compound="left").pack(side="left")
        ttk.Label(pb, text="  live view of a sheet; drag the pages", style=self.S("CardHint.TLabel")).pack(side="left")
        self.combo(pl, 10, "Small layouts: spacing", "wacky_spacing", ["Packed", "Distributed space"])
        self.spin(pl, 11, "Small layouts: fore-edge padding (pt)", "wacky_fore", 0, 72, 1)
        self._placement_typed()
        mk = self._out_part(a, 1, "Folding and cutting marks", "scissors", "Lines and ticks printed on the imposed "
                            "sheets to fold and trim by.")
        self.check(mk, 0, "Fold lines", "fold_marks")
        self.combo(mk, 1, "Fold lines printed on", "fold_side", FOLD_SIDES, width=30)
        ttk.Label(mk, text="Inside = the side you see while folding",
                  style=self.S("CardHint.TLabel")).grid(row=2, column=0, columnspan=2, sticky="w", padx=6)
        self.check(mk, 3, "Cut lines / crop marks", "cut_marks")
        self.check(mk, 4, "Page edge marks at the spine", "edge_marks")
        self.check(mk, 5, "Guillotine marks (furthest safe cut)", "guillotine_marks")          # BF-005
        self.spin(mk, 6, "Clearance from the ink (pt)", "guillotine_clear", 0, 144, 1, "of every page")
        self.check(mk, 7, "Page edge marks at the fore-edge", "fore_edge_ticks")                # BF-006
        self.check(mk, 8, "Head and tail cut lines across the sheet", "fore_edge_lines")
        sw = self._out_part(a, 2, "Signature and sewing marks", "edit", "Marks that keep the signatures in order "
                            "and show where to sew.")
        self.check(sw, 0, "Signature order marks on the spine", "sig_marks")
        self.check(sw, 1, "Sewing marks", "sewing_marks")
        self.combo(sw, 2, "Sewing marks on", "sewing_where", SEWING_WHERE, width=30)
        self.spin(sw, 3, "Distance from ends (pt)", "sewing_margin", 0, 300, 1, "kettle stitch")
        self.spin(sw, 4, "Sewing stations", "sewing_count", 0, 12, 1)
        self.spin(sw, 5, "Tape width (pt)", "sewing_tape", 0, 144, 1, "0 = single holes")

        # ---- 6. save location
        g = self.group(t, "Save location", icon="folder", row=6, column=0, columnspan=2,
                       desc="BookForge makes a folder named after the book inside this folder.")
        self.out_cards["save"] = g.card
        g.columnconfigure(0, weight=1)
        e = ttk.Entry(g, textvariable=self.var("out_dir"), style=self.S("TEntry"))
        e.grid(row=0, column=0, sticky="we")
        ttk.Button(g, text="Browse...", command=self.browse_out, style=self.S("TButton"),
                   image=shell.icon("folder", int(14 * s), C["text.muted"]), compound="left").grid(row=0, column=1, padx=(6, 0))
        self.hint(g, 1, f"Blank = {default_out_dir()}  (a folder per book is made inside)", span=2, pady=(6, 2))
        self.save_where = ttk.Label(g, style=self.S("Card.TLabel"), justify="left")
        self.save_where.grid(row=2, column=0, columnspan=2, sticky="we", pady=(4, 2))
        self.wrap_to_width(self.save_where)
        self.check(g, 3, "Open the folder when finished", "open_when_done")
        self.save_warn = self.notice(g, "", "", kind="warn", row=4, column=0, columnspan=2, pady=(8, 0))
        self.save_warn.grid_remove()

        # ---- side column: the sheets, the checks, Generate (it scrolls on its own in a low window); in a window
        # too narrow for the side column the same preview and checks come at the end of the page
        side = page.side
        side.rowconfigure(0, weight=1)
        col = shell.ScrollColumn(side)
        col.grid(row=0, column=0, sticky="nsew")
        self.print_col = col
        self.print_views = [PrintSummary(self, col.inner, 0, side=True), PrintSummary(self, t, 7, side=False)]

        def side_shown(shown):
            try:
                self.print_views[1].show(not shown)
            except tk.TclError:
                pass
        page.side_listeners.append(side_shown)
        side_shown(page._side_shown)
        more = "more"
        for k in ("sig_format", "sheet_size"):          # (a choice whose boxes are under "More ...": open it)
            self._trace_once(k, self._open_more_for_choice, tag=more)
        self.panel("out", self._refresh_output_side)
        self.sync_matter_ui()

    def _layout_art(self, value):
        """A small picture for a layout tile: the printer sheet the way round the layout prints it (FOLD_LAYOUTS),
        divided into its page spaces - rows x columns, as the imposition engine lays them out."""
        rows, cols, _folds, landscape = bf_impose.FOLD_LAYOUTS[value]

        def art(cv, x, y, size, colour):
            w, h = (size * 1.4, size) if landscape else (size * 0.78, size * 1.1)
            x0, y0 = x - w / 2, y - h / 2
            cv.create_rectangle(x0, y0, x0 + w, y0 + h, outline=colour, width=1.4)
            for i in range(1, cols):
                cv.create_line(x0 + w * i / cols, y0, x0 + w * i / cols, y0 + h, fill=colour)
            for i in range(1, rows):
                cv.create_line(x0, y0 + h * i / rows, x0 + w, y0 + h * i / rows, fill=colour)
        return art

    def _subsection(self, parent, row, title, key, desc=None):
        """A part of a card that opens and closes (its button: Show ⌄ / Hide ⌃): open in Advanced mode, closed in
        Guided mode, as the cards that are. Returns its content frame (labels in column 0, controls in 1)."""
        sub = _SubSection(self, parent, row, title, desc, self.experience.get() == "advanced")
        self.adv_cards.append(sub)
        sub.on_toggle = lambda c=sub: self._set_badge(c, getattr(c, "_bf_changed", 0))
        self.out_more[key] = sub
        return sub.content

    def _cover_sub(self, parent, row, title):
        """A heading inside the Book cover card."""
        ttk.Label(parent, text=title, style=self.S("CardAccent.TLabel")).grid(
            row=row, column=0, columnspan=2, sticky="w", padx=6, pady=(10, 2))

    def _out_part(self, parent, row, title, icon_name, desc):
        """One part of Advanced output settings: a heading line, a sentence, and its controls' frame."""
        C = th.C
        s = shell.scaling(self)
        f = ttk.Frame(parent, style=self.S("Card.TFrame"))
        f.grid(row=row, column=0, columnspan=2, sticky="we", pady=(0 if row == 0 else int(14 * s), 0))
        f.columnconfigure(0, weight=1)
        if row:
            tk.Frame(f, background=C["border.subtle"], height=1).grid(row=0, column=0, sticky="we",
                                                                      pady=(0, int(12 * s)))
        ttk.Label(f, text=title, style=self.S("CardStrong.TLabel"),
                  image=shell.icon(icon_name, int(15 * s), C["accent.primary"]), compound="left").grid(
            row=1, column=0, sticky="w")
        lab = ttk.Label(f, text=desc, style=self.S("CardHint.TLabel"), justify="left")
        lab.grid(row=2, column=0, sticky="we", pady=(2, 6))
        self.wrap_to_width(lab)
        body = ttk.Frame(f, style=self.S("Card.TFrame"))
        body.grid(row=3, column=0, sticky="we")
        body.columnconfigure(1, weight=1)
        return body

    def _open_more_for_choice(self):
        """Signature format "Custom signature sizes" or printer paper "Custom": their boxes are under "More ...",
        which opens (a closed part never hides the box a choice asks for)."""
        try:
            if self.var("sig_format").get().startswith("Custom"):
                self.out_more["bind_more"].set_open(True)
            if self.var("sheet_size").get() == "Custom":
                self.out_more["printer_more"].set_open(True)
        except (AttributeError, KeyError, tk.TclError):
            pass

    def _redraw_out_tiles(self):
        for tile in getattr(self, "out_tiles", []):
            try:
                tile.draw()
            except tk.TclError:
                pass

    def _scroll_to(self, card, page=None):
        """Scroll a step's cards (or Home's: page) so this one is at the top."""
        page = page or self.pages[self.cur_page]
        try:
            self.update_idletasks()
            y = card.winfo_rooty() - page.inner.winfo_rooty()
            total = max(1, page.inner.winfo_height())
            page.canvas.yview_moveto(max(0.0, y / total))
        except tk.TclError:
            pass

    # ------------------------------------------------------------ Print & Export: what the engine says
    PAGE_ONLY_KEYS = None

    def _pages_known(self, s):
        """(page count of the last preview, still current?): 0 when there's no preview of this book. "Current"
        ignores the settings that only change the output files (imposition, printer, marks, formats, folder,
        cover paper and spine): the book's pages are typeset before any of them is used."""
        n = getattr(self, "_last_pages", 0) if self.book is not None else 0
        if not n:
            return 0, False
        if App.PAGE_ONLY_KEYS is None:
            App.PAGE_ONLY_KEYS = set(bf_impose.IMPOSE_DEFAULTS) | {
                "fmt_pdf", "fmt_impose", "fmt_cover", "fmt_epub", "fmt_docx", "fmt_html", "fmt_txt", "out_dir",
                "open_when_done", "paper", "paper_thickness", "paper_thickness_unit", "spine_width"}
        ex = self.__dict__.get("exact") or {}
        snap = ex.get("snap")
        if not snap or ex.get("rev") != self.__dict__.get("book_rev", 0):
            return n, False
        a = {k: v for k, v in self._preview_key(s).items() if k not in App.PAGE_ONLY_KEYS and k != "_sheet"}
        b = {k: v for k, v in self._preview_key(snap).items() if k not in App.PAGE_ONLY_KEYS and k != "_sheet"}
        return n, a == b

    def _book_page_inches(self, s):
        """The book's page size: the settings' (Page Design), or a PDF kept as it is: its own (the last preview's
        first page, as typeset() takes it)."""
        if self.book is not None and getattr(self.book, "fixed_pdf", ""):
            ex = self.__dict__.get("exact") or {}
            if ex.get("pdf"):
                if "wh" not in ex:
                    try:
                        from pypdf import PdfReader
                        box = PdfReader(ex["pdf"]).pages[0].mediabox
                        ex["wh"] = (float(box.width) / 72, float(box.height) / 72)
                    except Exception:
                        ex["wh"] = None
                if ex.get("wh"):
                    return ex["wh"]
            return None
        return page_size_inches(s)

    def _plan(self, s, n, size):
        """The imposition engine's plan (bf_impose.plan_imposition - the same function that makes the imposed PDF)
        for n pages of this size, with the build's own rule for 0 sheets per signature. (info, sides, problem)."""
        ss = dict(DEFAULTS)
        ss.update(s)
        if int(ss.get("sig_sheets") or 0) <= 0 and ss.get("sig_format", "").startswith("Standard"):
            ss["sig_format"] = "Booklet (one signature)"        # (as run_build)
        try:
            pw, ph = size
            info, sides = bf_impose.plan_imposition([(pw * 72, ph * 72)] * n, ss, log=lambda m: None)
            return info, sides, None
        except Exception as e:
            return None, [], str(e)

    # ---- the Help window's diagrams (bf_help.draw_diagram): drawn from the settings and the imposition engine
    def _term_settings(self):
        try:
            return self.collect()
        except Exception:
            return dict(DEFAULTS)

    def _term_value(self, key, typ=str):
        try:
            return typ(self.var(key).get())
        except (tk.TclError, ValueError, TypeError, KeyError):
            return typ(DEFAULTS.get(key) or 0) if typ is not str else str(DEFAULTS.get(key) or "")

    def _term_page_size(self):
        """The book page size (inches), or Half Letter when it can't be read now."""
        try:
            w, h = self._book_page_inches(self._term_settings())
            return (float(w), float(h)) if w > 0 and h > 0 else (5.5, 8.5)
        except (ValueError, TypeError):
            return 5.5, 8.5

    def _term_margins(self):
        """(inside, outside, top, bottom) in inches, as typed (0.75 for one that can't be read)."""
        out = []
        for k in ("margin_inner", "margin_outer", "margin_top", "margin_bottom"):
            try:
                out.append(max(0.0, float(self.var(k).get())))
            except (tk.TclError, ValueError, TypeError):
                out.append(0.75)
        return tuple(out)

    def _term_plan(self, over, n, mine=False):
        """The engine's plan for n example pages: your settings (mine) or the standard ones with your printer
        paper, then over (the layout, the signature format...)."""
        s = self._term_settings()
        base = dict(s) if mine else dict(DEFAULTS)
        if not mine:
            for k in ("sheet_size", "sheet_w", "sheet_h", "sheet_unit", "printer_type"):
                base[k] = s.get(k, DEFAULTS.get(k))
        base.update(over)
        return self._plan(base, n, self._term_page_size())

    def _term_sheet(self, c, kind, max_h):
        """One printer sheet, both sides, as the imposition engine arranges it: a folded layout's own sheet
        (kind "layout:<key>"), or the first sheet of a 16-page example with your settings ("imposition")."""
        if kind == "imposition":
            info, sides, err = self._term_plan({"imp_range": ""}, 16, mine=True)
        else:
            key = kind.split(":", 1)[1]
            info, sides, err = self._term_plan({"imp_layout": bf_help.LAYOUT_OF[key], "sig_format":
                                                "Booklet (one signature)", "flyleafs": 0, "imp_range": "",
                                                "imp_source_rot": "No rotation"}, bf_help.LAYOUT_PAGES[key])
        if info is None:
            c.configure(height=40)
            c.create_text(max(c.winfo_width(), 200) / 2, 20, text="⚠ " + T(err or ""), fill=th.C["state.warning"],
                          font=shell.ui(10.5), width=max(c.winfo_width(), 200) - 20)
            return None
        st = {"duplex": bool(info.get("duplex", True))}
        draw_sheet_sides(c, info, sides, 0, sheet_side_labels(st), max_h=max_h)
        if kind == "imposition":
            return T(f"The first sheet that prints for a 16-page example with your settings ({info['layout']}), "
                     f"worked out by the imposition engine.")
        return T("One printer sheet, both sides, as BookForge arranges it: the numbers are the book pages it "
                 "carries, the dashed lines are the folds.")

    def _term_signatures(self, kind):
        """(engine info, caption) for the signature diagrams: 32 pages in folio, 4 sheets per signature; or the
        custom sizes 4, 4, 6 for a 40-page folio book."""
        if kind == "custom":
            info, _sides, err = self._term_plan({"imp_layout": "Folio - 2 pages per side", "sig_format":
                                                 "Custom signature sizes", "sig_custom": "4, 4, 6", "flyleafs": 0,
                                                 "imp_range": ""}, 40)
            if info is None:
                return None
            return info, T(f"Custom sizes 4, 4, 6 for a 40-page folio book: signatures of "
                           f"{', '.join(str(n) for n in info['plan'])} sheets; the last one is completed with "
                           f"{info['blanks']} blank pages.")
        info, _sides, err = self._term_plan({"imp_layout": "Folio - 2 pages per side", "sig_format":
                                             "Standard signatures", "sig_sheets": 4, "flyleafs": 0, "imp_range": ""},
                                            32)
        if info is None:
            return None
        return info, T(f"A 32-page folio book with 4 sheets per signature: {len(info['plan'])} signatures of 4 folded "
                       f"sheets, seen from the top edge (the folds are at the bottom).")

    def _term_printer(self):
        """(flip edge "long" / "short" / None, duplex, landscape sheet) with your settings."""
        s = self._term_settings()
        duplex = not s.get("printer_type", "").startswith("Single")
        info, _sides, _err = self._term_plan({}, 16, mine=True)
        if info is None:
            return None, duplex, False
        SW, SH = info["sheet"]
        return ("short" if SW > SH else "long"), duplex, SW > SH

    def _print_state(self, s=None):
        """Everything the Print & Export side column, the explanations and the checks show, from the real settings,
        the book read and the last preview's page count - nothing estimated is shown as counted."""
        s = s or self.collect()
        book = self.book
        st = {"s": s, "book": book, "fixed": bool(book is not None and getattr(book, "fixed_pdf", ""))}
        st["formats"] = [k for k, _t, _d in self.FORMAT_ROWS if s.get(k)]
        problem = self.settings_problem(s)
        if not st["formats"]:
            problem = "Tick at least one format on the Print & Export step."
        st["problem"] = problem
        n, fresh = self._pages_known(s)
        st["pages"], st["fresh"] = n, fresh
        try:
            size = self._book_page_inches(s)
        except ValueError:
            size = None
        st["size"] = size
        info, sides, err = (None, [], None)
        if size:
            info, sides, err = self._plan(s, n or 32, size)
        st["info"], st["sides"], st["imp_error"], st["example"] = info, sides, err, not n
        if err and s.get("fmt_impose") and not problem:
            st["problem"] = err                  # (the engine can't arrange the pages with these settings)
        # the printer: the edge to flip on, by the printing notes' own rule (the sheet as printed: wider than tall =
        # short edge); single-sided: a fronts file and a backs file
        st["duplex"] = not s.get("printer_type", "").startswith("Single")
        st["flip"] = None
        if info and st["duplex"]:
            SW, SH = info["sheet"]
            st["flip"] = "short" if SW > SH else "long"
        # the cover's spine, as build_cover works it out (the blank pages the imposition adds count - BF-020)
        st["spine"] = None
        if s.get("fmt_cover"):
            st["spine"] = self._spine_state(s, n, info if s.get("fmt_impose") else None, size)
        # where the files go and which of them are there already
        st["folder"], st["planned"], st["existing"] = self._planned_files(s, info, sides, bool(n))
        st["cover_problems"] = []
        if s.get("fmt_cover") and book is not None:
            try:
                from bf_build import cover_art_problems
                st["cover_problems"] = cover_art_problems(book, s)
            except Exception:
                pass
        return st

    def _spine_state(self, s, n, info, size):
        """(how, inches, cover width, cover height): how = "measured", "estimated", "unknown" (no page count yet)
        or "error" (inches is then the message)."""
        from bf_export import estimated_spine, spine_extra_pages
        try:
            measured = float(s.get("spine_width") or 0)
        except (TypeError, ValueError):
            measured = 0
        if measured > 0:
            how, spine = "measured", measured
        elif not n:
            return "unknown", None, None, None
        else:
            ss = dict(s)
            ss["_spine_extra"] = spine_extra_pages(info) if info else 0
            try:
                how, spine = "estimated", estimated_spine(ss, n)
            except ValueError as e:
                return "error", str(e), None, None
        tw, th_ = (info["trim"] if info else size) if (info or size) else (None, None)
        if tw is None:
            return how, spine, None, None
        return how, spine, 2 * tw + spine, th_

    def _planned_files(self, s, info, sides, counted):
        """(folder, files the build will write, those of them that are there already) - named as run_build and
        bf_impose.impose name them (and never the book's source: not_the_source). The folder is None while the
        book's title isn't known. Signature files are listed only with a real page count; the ones already in the
        folder are found by their names."""
        from bf_core import safe_name
        N = _OUT_NAMES
        title = (s.get("title") or "").strip() or (self.book.title if self.book is not None else "")
        if not title and self.book is None:
            return None, [], []
        title = title or "Untitled"
        root = s.get("out_dir") or default_out_dir()
        folder = os.path.join(root, safe_name(title))
        base = safe_name(title)
        names = []
        if s.get("fmt_pdf"):
            names.append(base + N["fmt_pdf"])
        sig_glob = None
        if s.get("fmt_impose") and info:
            mode = s.get("imp_files", "Aggregated file only")
            fold = info.get("fold")

            def emit(idx, b):
                if info["duplex"]:
                    names.append(b + N["pdf"])
                else:
                    names.append(b + N["fronts"])
                    if any(not sides[i]["front"] for i in idx):
                        names.append(b + N["backs"])
            if not mode.startswith(N["sigmode"]) or not fold:
                emit(range(len(sides)), base + N["imposed"])
            if not mode.startswith(N["aggmode"]) and fold:
                sig_glob = safe_name(base) + N["sig"]
                if counted:
                    for sig in range(info["signatures"]):
                        emit([i for i in range(len(sides)) if sides[i]["sig"] == sig],
                             os.path.join(N["sigdir"], sig_glob + "%02d" % (sig + 1)))
        if s.get("fmt_cover"):
            names.append(base + N["fmt_cover"])
        if self.__dict__.get("_exp") and any(s.get(k) for k in ("fmt_pdf", "fmt_impose", "fmt_cover")) and \
                self._ui_prefs().get("kit", True):               # (3.0: the print kit)
            names += list(bf_build.KIT_FILES)
        fixed = self.book is not None and getattr(self.book, "fixed_pdf", "")
        for key in ("fmt_epub", "fmt_docx", "fmt_html", "fmt_txt"):
            if s.get(key) and not fixed:
                names.append(base + N[key])
        names.append(N["notes"])
        planned = [not_the_source(os.path.join(folder, nm), s) for nm in names]
        existing = [p for p in planned if os.path.isfile(p)]
        if sig_glob and not counted:
            sdir = os.path.join(folder, N["sigdir"])
            try:
                existing += sorted(os.path.join(sdir, f) for f in os.listdir(sdir) if f.startswith(sig_glob))
            except OSError:
                pass
        elif sig_glob:                       # the book's signature files from an earlier build that this one doesn't
            mine = {self._norm(p) for p in planned}           # make (it has fewer): removed when it goes in
            existing += [p for p in bf_build.signature_files(folder, title) if self._norm(p) not in mine]
        return folder, planned, existing

    def _refresh_output_side(self):
        """A setting changed (or the step was opened): the pill, the explanations, the side column."""
        st = self._print_state()
        if st["problem"]:
            self.out_pill.set_text("Check a setting")
            self.out_pill.icon_name = "warn"
        else:
            self.out_pill.set_text("Ready to generate")
            self.out_pill.icon_name = "check"
        self.out_pill.draw()
        self._redraw_out_tiles()
        for name, text in (("bind_info", self._binding_words(st)), ("flip_info", self._printer_words(st))):
            pnl = getattr(self, name, None)
            if pnl is not None:
                pnl.title.configure(text=text[0])
                pnl.text.configure(text=text[1])
        title, text = self._cover_words(st)
        self.cover_info.title.configure(text=title)
        self.cover_info.text.configure(text=text)
        self._save_words(st)
        for v in getattr(self, "print_views", []):
            v.update(st)

    def _summary_values(self, st):
        """The Ready to generate rows (PrintSummary.ROWS): each a fact from st, or what it waits for."""
        s, book, info = st["s"], st["book"], st["info"]
        v = {}
        v["source"] = T("Not read yet") if book is None else T("PDF, pages kept as they are") if st["fixed"] else \
            (os.path.splitext(s.get("source_path", ""))[1][1:].upper() or T("Text"))
        v["chapters"] = str(len([c for c in book.chapters if c.include and c.level == 1])) \
            if book is not None and not st["fixed"] else "\u2014"
        size = f"{self._inches(st['size'][0])} \u00d7 {self._inches(st['size'][1])} in" if st["size"] else ""
        if st["pages"]:
            v["pages"] = (str(st["pages"]) + (" \u00b7 " + size if size else "")) if st["fresh"] else \
                T(f"{st['pages']} in your last preview (settings changed since)")
        else:
            v["pages"] = T("after a preview") + (" \u00b7 " + size if size else "")
        v["files"] = ", ".join(T(self.FORMAT_SHORT[k]) for k in st["formats"]) or T("none ticked")
        layout = s.get("imp_layout") if s.get("imp_layout") in LAYOUT_NAMES else LAYOUT_NAMES[0]
        short = dict((x, n) for x, n, _s in self.LAYOUT_TILES).get(layout)
        if not s.get("fmt_impose"):
            v["binding"] = T("not imposed")
        elif not short:
            v["binding"] = T(layout)
        else:
            fmt = s.get("sig_format", "")
            try:
                k = int(s.get("sig_sheets") or 0)
            except (TypeError, ValueError):
                k = 0
            v["binding"] = T(short) + " \u00b7 " + (T(f"{k} sheets each") if fmt.startswith("Standard") and k > 0
                                                    else T(fmt))
        if not s.get("fmt_impose") or not info:
            v["sheets"] = "\u2014"
        elif st["example"]:
            v["sheets"] = T("after a preview")
        else:
            v["sheets"] = T(f"{info['sheets']} sheet(s)")
            if info.get("signatures"):
                v["sheets"] += ", " + T(f"{info['signatures']} signature(s)")
            if info.get("blanks"):
                v["sheets"] += "; " + T(f"{info['blanks']} blank page(s) added")
        if st["duplex"]:
            v["printing"] = T("Duplex") + (" \u00b7 " + (T("flip on the short edge") if st["flip"] == "short" else
                                                         T("flip on the long edge"))
                                           if s.get("fmt_impose") and st["flip"] else "")
        else:
            v["printing"] = T("Single-sided") + (" \u00b7 " + T("fronts, then backs") if s.get("fmt_impose") else "")
        sp = st["spine"]
        if not s.get("fmt_cover"):
            v["spine"] = T("no cover PDF")
        elif sp[0] == "unknown":
            v["spine"] = T("after a preview")
        elif sp[0] == "error":
            v["spine"] = "\u26a0 " + T("see Book cover")
        else:
            v["spine"] = T(f"{sp[1]:.3f} in, measured") if sp[0] == "measured" else T(f"{sp[1]:.3f} in, estimated")
        f = st["folder"]
        v["folder"] = " / ".join(os.path.normpath(f).split(os.sep)[-2:]) if f else T("a folder named after the book")
        return v

    def _summary_warnings(self, st):
        """[(title, text)] for Ready to generate: what the settings or the engine say needs a look."""
        out = []
        if st["existing"]:
            out.append((T("⚠ Earlier files will be replaced"),
                        T(f"{len(st['existing'])} file(s) with the same names are already in the folder; generating "
                          "replaces them (see Save location).")))
        for p in st["cover_problems"]:
            said = p.replace("WARNING: ", "", 1)
            out.append((T("⚠ Cover picture"), T(said)))
        info = st["info"]
        if info and st["s"].get("fmt_impose"):
            if info.get("warning") and not st["example"]:
                out.append((T("⚠ Pages left out"), T(info["warning"])))
            if info.get("placement_warning"):
                out.append((T("⚠ Page placement"), T(info["placement_warning"])))
        return out

    @staticmethod
    def _sig_words(info):
        """The signatures, as the printing notes say them."""
        plan = info.get("plan") or []
        if not plan:
            return ""
        if len(set(plan)) == 1:
            return T(f"{info['signatures']} signature(s) of {plan[0]} sheet(s) each")
        return T(f"{info['signatures']} signature(s) of {', '.join(map(str, plan))} sheets")

    def _binding_words(self, st):
        """(title, text) for the Binding & imposition card: what the chosen layout and signature format do, and
        (with a page count) what they make of this book - all from FOLD_LAYOUTS, WACKY_HELP and the engine's plan."""
        s, info = st["s"], st["info"]
        layout = s.get("imp_layout") if s.get("imp_layout") in LAYOUT_NAMES else LAYOUT_NAMES[0]
        name = dict((v, n) for v, n, _s in self.LAYOUT_TILES).get(layout)
        if layout in bf_impose.FOLD_LAYOUTS:
            rows, cols, folds, _l = bf_impose.FOLD_LAYOUTS[layout]
            title = T(f"{T(name)}: {rows * cols} book pages on each side of a sheet")
            words = [T("Each printed sheet is folded once, then holds 4 pages.") if len(folds) == 1 else
                     T(f"Each printed sheet is folded {len(folds)} times, then holds {2 * rows * cols} pages.")]
            fmt = s.get("sig_format", "")
            try:
                k = int(s.get("sig_sheets") or 0)
            except (TypeError, ValueError):
                k = 0
            if fmt.startswith("Standard") and k > 0:
                words.append(T(f"Standard signatures: up to {k} folded sheets nested together ({k * 2 * rows * cols} "
                               "pages), as even as the page count allows."))
            elif fmt.startswith("Perfect"):
                words.append(T("Perfect bound: every folded sheet stays separate; the stack is glued at the spine."))
            elif fmt.startswith("Booklet") or fmt.startswith("Standard"):     # (0 sheets: a booklet, as run_build)
                words.append(T("Booklet: all the folded sheets are nested into one signature."))
            else:
                words.append(T("Custom signature sizes: the sizes typed under More binding options, in order."))
        else:
            title = T(layout)
            words = [T(bf_impose.WACKY_HELP.get(bf_impose.WACKY[layout], ""))]
        if not s.get("fmt_impose"):
            words.append(T("Imposed PDF for binding isn't ticked, so no imposed PDF is made."))
        elif info and not st["example"]:
            words.append(self._book_sheets_words(st))
        elif info:
            words.append(T("Your book's sheets and signatures are counted when you preview the book."))
        return title, re.sub(r"\s*\n\s*", " ", " ".join(w for w in words if w))

    def _book_sheets_words(self, st):
        """What the plan makes of this book: sheets, signatures and the blank pages added (the printing notes'
        own clauses - bf_build.padding_lines)."""
        from bf_build import padding_lines
        info = st["info"]
        text = T(f"Your {st['pages']} pages: {info['sheets']} sheet(s)")
        if info.get("signatures"):
            text += ", " + self._sig_words(info)
        pad = [T(x) for x in padding_lines(info)]
        text += ("; " + "; ".join(pad) if pad else "") + "."
        if not st["fresh"]:
            text += " " + T("(Counted in your last preview: settings changed since.)")
        return text

    def _printer_words(self, st):
        """(title, text): how to print the imposed PDF, by the printing notes' own rule."""
        s = st["s"]
        if not s.get("fmt_impose"):
            return (T("Printing the print-ready PDF"),
                    T("Only the imposed PDF needs a particular way of printing; it isn't being made. Print the "
                      "print-ready PDF at Actual size / 100%."))
        if not st["info"]:
            if not st["imp_error"]:
                return T("Printing the imposed PDF"), T("Preview the book first: the sheets are worked out from its "
                                                        "pages.")
            return T("⚠ Check a setting"), T(st["imp_error"])
        if not st["duplex"]:
            text = T("Single-sided printer: print the 'fronts' file, put the printed stack back in the tray "
                     "(turned over so the blank sides print), then print the 'backs' file. Print one test sheet "
                     "first.")
            if "reverse" in s.get("printer_type", "").lower():
                text += " " + T("The backs file has its sheets in reverse order.")
            return T("Fronts first, then backs"), text
        edge = st["flip"]
        title = T("Two-sided: flip on the SHORT edge") if edge == "short" else T("Two-sided: flip on the LONG edge")
        text = T("The sheets print landscape (wider than tall).") if edge == "short" else \
            T("The sheets print portrait (taller than wide).")
        text += " " + T("Print at Actual size / 100%. If your printer only offers the other flip, tick Rotate back "
                        "sides 180°. Print one test sheet first.")
        if s.get("rotate_back"):
            text += " " + T("Rotate back sides 180° is ticked: the second sides are turned for a printer that flips "
                            "on the other edge.")
        return title, text

    def _cover_words(self, st):
        """(title, text) for the Book cover card: the spine and the cover sheet, as build_cover will make them."""
        s = st["s"]
        if not s.get("fmt_cover"):
            return (T("The cover PDF isn't ticked"),
                    T("Tick it under Output formats to make the cover. The pictures below are also used for the EPUB "
                      "and, when ticked, the book's first page."))
        sp = st["spine"]
        how = sp[0] if sp else "unknown"
        if how == "error":
            return T("⚠ Check a setting"), T(sp[1])
        if how == "unknown":
            return (T("Spine: after a preview"),
                    T("The spine width is worked out from your page count when you preview the book (or type the "
                      "width you measured)."))
        title = T(f"Spine {sp[1]:.3f} in, as you measured it.").rstrip(".") if how == "measured" else \
            T(f"Spine {sp[1]:.3f} in, estimated")
        text = T(f"Estimated from your {st['pages']} pages and the paper.") if how == "estimated" else ""
        if how == "estimated" and s.get("fmt_impose") and st["info"]:
            from bf_export import spine_extra_pages
            extra = spine_extra_pages(st["info"])
            if extra:
                text += " " + T(f"The spine counts the {extra} blank pages the imposition adds (padding and flyleafs): "
                                "they are bound in too.")
        if sp[2]:
            text += (" " if text else "") + T(f"Cover sheet: {sp[2]:.2f} x {sp[3]:.2f} in (back + spine + front).")
        if how == "estimated" and not st["fresh"]:
            text += " " + T("(Counted in your last preview: settings changed since.)")
        return title, text

    def _save_words(self, st):
        folder, existing = st["folder"], st["existing"]
        if folder is None:
            root = st["s"].get("out_dir") or default_out_dir()
            self.save_where.configure(text=T("Your files will be saved in:") + " " +
                                      os.path.join(root, T("(the book's title)")))
        else:
            self.save_where.configure(text=T("Your files will be saved in:") + " " + folder)
        if existing:
            names = [os.path.relpath(p, folder) for p in existing]
            shown = ", ".join(names[:4]) + (T(f" and {len(names) - 4} more") if len(names) > 4 else "")
            self.save_warn.title.configure(text=T("⚠ Files from an earlier build are in this folder"))
            self.save_warn.text.configure(text=T(f"Generating again asks before it replaces {len(names)} file(s) "
                                                 "with the same names:") + " " + shown + ". " +
                                          T("Nothing else in the folder is changed."))
            self.save_warn.grid()
        else:
            self.save_warn.grid_remove()

    # ------------------------------------------------------------ Print & Export: the setup guide
    GUIDE_SETUPS = (
        ("pages", N_("Just the pages"), N_("No folding"), "file",
         {"fmt_pdf": True, "fmt_impose": False},
         N_("Your book's pages one after another at its page size, to print like any document or to send to a print "
            "shop or print-on-demand service. No imposed PDF is made.")),
        ("booklet", N_("Folded booklet"), N_("One signature"), "book",
         {"fmt_impose": True, "imp_layout": "Folio - 2 pages per side", "sig_format": "Booklet (one signature)"},
         N_("Every sheet is folded once and all of them are nested into one booklet, which is stapled or sewn "
            "through the fold. Suits short books: the more sheets, the thicker the fold.")),
        ("sewn", N_("Sewn signatures"), N_("Groups of sheets"), "layers",
         {"fmt_impose": True, "imp_layout": "Folio - 2 pages per side", "sig_format": "Standard signatures"},
         N_("The folded sheets are nested in small groups (signatures) that are sewn together at the spine: the "
            "traditional binding for a hardcover or a lasting softcover. Sheets per signature stays as you set it.")),
        ("perfect", N_("Glued spine"), N_("Every sheet separate"), "columns",
         {"fmt_impose": True, "imp_layout": "Folio - 2 pages per side",
          "sig_format": "Perfect bound (every sheet separate)"},
         N_("Every sheet is folded once and kept separate; the folded sheets are stacked and glued at the spine, as "
            "a paperback is (perfect binding).")))
    GUIDE_NAMES = {"fmt_pdf": N_("Print-ready PDF"), "fmt_impose": N_("Imposed PDF for binding"),
                   "imp_layout": N_("Page layout"), "sig_format": N_("Signature format")}

    def _guide_changes(self, setup):
        """[(setting, now, new)] - only what the setup would change."""
        s = self.collect()
        out = []
        for k, v in setup[4].items():
            if s.get(k) != v:
                out.append((k, s.get(k), v))
        return out

    @staticmethod
    def _guide_value(v):
        return T("on") if v is True else T("off") if v is False else T(str(v))

    def binding_guide(self):
        """Help me choose…: four common setups, each drawn by the imposition engine for this book (or a 32-page
        example), with what it would change. Nothing changes until Use this setup is clicked and confirmed."""
        old = self.__dict__.get("guide_win")
        try:
            if old is not None and old.winfo_exists():
                old.lift()
                old.focus_force()
                return
        except tk.TclError:
            pass
        C = th.C
        sc = shell.scaling(self)
        w = self.guide_win = tk.Toplevel(self)
        w.title(T("Help me choose a binding"))
        w.configure(background=C["bg.surface"])
        w.transient(self)
        w.geometry(f"{int(900 * sc)}x{int(620 * sc)}")
        w.minsize(int(640 * sc), int(480 * sc))
        S = lambda n: f"out.{n}"                                     # noqa: E731
        fr = ttk.Frame(w, padding=int(18 * sc), style=S("Card.TFrame"))
        fr.pack(fill="both", expand=True)
        fr.columnconfigure(0, weight=1)
        fr.rowconfigure(3, weight=1)
        ttk.Label(fr, text="What are you making?", style=S("CardTitle.TLabel")).grid(row=0, column=0, sticky="w")
        intro = ttk.Label(fr, text="Choose the closest. A setup changes only the settings listed with it, and only "
                                   "when you click Use this setup; every setting can still be changed afterwards.",
                          style=S("CardHint.TLabel"), justify="left")
        intro.grid(row=1, column=0, sticky="we", pady=(4, 12))
        self.wrap_to_width(intro)
        tiles = ttk.Frame(fr, style=S("Card.TFrame"))
        tiles.grid(row=2, column=0, sticky="we", pady=(0, 12))
        chosen = {"key": None}
        body = ttk.Frame(fr, style=S("Card.TFrame"))
        body.grid(row=3, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        left = ttk.Frame(body, style=S("Card.TFrame"))
        left.grid(row=0, column=0, sticky="nsew", padx=(0, int(14 * sc)))
        left.columnconfigure(0, weight=1)
        desc = ttk.Label(left, style=S("Card.TLabel"), justify="left")
        desc.grid(row=0, column=0, sticky="we")
        self.wrap_to_width(desc)
        counts = ttk.Label(left, style=S("CardStrong.TLabel"), justify="left")
        counts.grid(row=1, column=0, sticky="we", pady=(10, 0))
        self.wrap_to_width(counts)
        fold = ttk.Label(left, style=S("CardHint.TLabel"), justify="left")
        fold.grid(row=2, column=0, sticky="we", pady=(8, 0))
        self.wrap_to_width(fold)
        ttk.Label(left, text="What this setup changes:", style=S("CardAccent.TLabel")).grid(
            row=3, column=0, sticky="w", pady=(12, 2))
        changes = ttk.Label(left, style=S("Card.TLabel"), justify="left")
        changes.grid(row=4, column=0, sticky="we")
        self.wrap_to_width(changes)
        right = ttk.Frame(body, style=S("Card.TFrame"))
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        cv = tk.Canvas(right, height=int(220 * sc), highlightthickness=0, background=C["bg.surface"], width=200)
        cv.grid(row=0, column=0, sticky="we")
        cap = ttk.Label(right, style=S("CardHint.TLabel"), justify="left")
        cap.grid(row=1, column=0, sticky="we", pady=(6, 0))
        self.wrap_to_width(cap)
        bot = ttk.Frame(fr, style=S("Card.TFrame"))
        bot.grid(row=4, column=0, sticky="e", pady=(12, 0))
        use = ttk.Button(bot, text="Use this setup", style=shell.button_style(self, "primary", C["bg.surface"]),
                         command=lambda: apply())
        use.pack(side="left", padx=(0, 8))
        ttk.Button(bot, text="Close", style=shell.button_style(self, "secondary", C["bg.surface"]),
                   command=w.destroy).pack(side="left")
        w.bind("<Escape>", lambda e: w.destroy())
        drawn = {}

        def setup_of(key):
            return next(x for x in self.GUIDE_SETUPS if x[0] == key)

        def show():
            key = chosen["key"]
            for tl in tile_list:
                tl.draw()
            if key is None:
                desc.configure(text=T("Click one of the setups above to see what it makes of your book."))
                for lab in (counts, fold, changes, cap):
                    lab.configure(text="")
                use.configure(state="disabled")
                cv.delete("all")
                return
            setup = setup_of(key)
            desc.configure(text=T(setup[5]))
            s = self.collect()
            s.update(setup[4])
            st = self._print_state(s)
            info = st["info"]
            if not setup[4].get("fmt_impose"):
                counts.configure(text=T("Pages in reading order: nothing is arranged on sheets."))
                fold.configure(text="")
            elif info is None:
                counts.configure(text="⚠ " + T(st["imp_error"] or ""))
                fold.configure(text="")
            else:
                counts.configure(text=self._book_sheets_words(st) if not st["example"] else
                                 T("Your sheets and signatures are counted when you preview the book.") + " " +
                                 T(f"A 32-page example: {info['sheets']} sheet(s), {self._sig_words(info)}."))
                fold.configure(text=T("Folding:") + " " + re.sub(r"\s*\n\s*", " ", info.get("instructions", "")))
            ch = self._guide_changes(setup)
            changes.configure(text="\n".join(f"• {T(self.GUIDE_NAMES[k])}: {self._guide_value(new)}  "
                                             f"({T('now')}: {self._guide_value(now)})" for k, now, new in ch)
                              if ch else T("Nothing: your settings already match this setup."))
            use.configure(state="normal" if ch else "disabled")
            drawn["st"] = st
            draw()

        def draw():
            st = drawn.get("st")
            cv.delete("all")
            if st is None:
                return
            if not st["s"].get("fmt_impose") or not st["info"]:
                W = cv.winfo_width()
                cv.create_text(W / 2, 60, text=T("No printing sheets: the pages print in reading order."),
                               fill=C["text.muted"], font=shell.ui(11.5), width=W - 20, justify="center")
                cap.configure(text="")
                return
            labels = sheet_side_labels(st)
            draw_sheet_sides(cv, st["info"], st["sides"], 0, labels, max_h=int(260 * sc))
            cap.configure(text=(T("The first sheet that prints, worked out by the imposition engine for a 32-page "
                                  "example.") if st["example"] else
                                T(f"The first sheet that prints, worked out by the imposition engine for your "
                                  f"{st['pages']} pages.")))

        def pick(key):
            chosen["key"] = key
            show()

        def apply():
            key = chosen["key"]
            if key is None:
                return
            setup = setup_of(key)
            ch = self._guide_changes(setup)
            if not ch:
                return
            lines = "\n".join(f"• {T(self.GUIDE_NAMES[k])}: {self._guide_value(now)} → "
                              f"{self._guide_value(new)}" for k, now, new in ch)
            if not messagebox.askyesno("Use this setup?", T("These settings will change:") + "\n\n" + lines +
                                       "\n\n" + T("Everything else stays as it is."), parent=w):
                return
            for k, _now, new in ch:
                self.var(k).set(new)
            self._say(T(f"Setup “{T(setup[1])}” used: {len(ch)} setting(s) changed on the Print & Export step."),
                      kind="ok")
            show()

        tile_list = []
        for i, setup in enumerate(self.GUIDE_SETUPS):
            tiles.columnconfigure(i, weight=1, uniform="g")
            tl = shell.ChoiceTile(tiles, setup[1], setup[2], setup[3], lambda k=setup[0]: pick(k),
                                  lambda k=setup[0]: chosen["key"] == k, height=66)
            tl.grid(row=0, column=i, sticky="we", padx=(0, 8) if i < 3 else 0)
            tile_list.append(tl)
        cv.bind("<Configure>", lambda e: draw())
        show()

    # ------------------------------------------------------------ Home
    def _home_page(self, holder):
        C = th.C
        s = shell.scaling(self)
        self.k = "src"
        page = shell.StagePage(holder, "src", T("Welcome to BookForge"),
                               T("Everything you need to turn a digital book into a professional print-ready edition."),
                               "home", side=False)
        page.grid(row=0, column=0, sticky="nsew")
        start = shell.Tag(page.head_right, "Start a new book", pill=True, icon_name="sparkle", bg=C["bg.app"],
                          command=self.go_next)
        start.pack(side="right")
        t = page.inner
        t.columnconfigure(0, weight=1, uniform="h")
        t.columnconfigure(1, weight=1, uniform="h")
        t.columnconfigure(2, weight=1, uniform="h")
        # hero
        hero = shell.Panel(t, "src.Card.TFrame", fill=C["bg.surface"], border=C["border.card"], radius=15,
                           pad=(35, 24))
        hero.grid(row=0, column=0, columnspan=3, sticky="we", pady=(0, 14))
        hero.body.columnconfigure(0, weight=1)
        ttk.Label(hero.body, text="DIGITAL BOOKS → PRINT-READY BOOKS", style="src.CardAccent.TLabel").grid(
            row=0, column=0, sticky="w", pady=(4, 10))
        ht = ttk.Label(hero.body, text="From manuscript to a book you can hold.", style="HeroTitle.TLabel",
                       justify="left")
        ht.grid(row=1, column=0, sticky="we")
        self.wrap_to_width(ht)
        hp = ttk.Label(hero.body, text="Import a file, organize its chapters, design the pages, and create accurate "
                                       "PDFs for folding and binding — without having to learn every technical "
                                       "term first.", style="HeroText.TLabel", justify="left")
        hp.grid(row=2, column=0, sticky="we", pady=(10, 4))
        self.wrap_to_width(hp)
        self.hero_art = tk.Canvas(hero.body, width=int(300 * s), height=int(180 * s), highlightthickness=0,
                                  background=C["bg.surface"])
        self.hero_art.grid(row=0, column=1, rowspan=3, sticky="e", padx=(int(20 * s), 0))
        self.home_hero = hero
        self.home_page = page
        # (2.4.0) with a book open, Home is that book's overview (in the welcome's place): where you were, the
        # book at a glance and the seven steps - nothing on it is estimated
        self._home_overview(t)
        # Guided / Advanced
        modes = tk.Frame(t, background=C["bg.app"])
        modes.grid(row=1, column=0, columnspan=3, sticky="nsew", pady=(0, 14))
        modes.columnconfigure(0, weight=1, uniform="m")
        modes.columnconfigure(1, weight=1, uniform="m")
        self.home_modes_head = ttk.Label(modes, text="Start another book", style="Section.Head.TLabel")
        for col, (mode, title, ic, colour, text, btn, primary) in enumerate((
                ("guided", "Guided mode", "sparkle", C["accent.primary"],
                 "Make your book step by step, with the main settings of each step, clear explanations and live "
                 "previews. Every other setting stays one click away.", "Start a guided project", True),
                ("advanced", "Advanced mode", "settings", C["accent.warm"],
                 "Full access to page design, typography, chapter structure, imposition, signature settings and "
                 "detailed printing tools.", "Start an advanced project", False))):
            pnl = shell.Panel(modes, "src.Card.TFrame", radius=13, pad=(22, 20))
            pnl.grid(row=1, column=col, sticky="nsew", padx=(0, 14) if col == 0 else 0)
            pnl.body.columnconfigure(0, weight=1)
            ttk.Label(pnl.body, text=title, image=shell.icon(ic, int(25 * s), colour), compound="left",
                      style="ModeTitle.TLabel").grid(row=0, column=0, sticky="w")
            mt = ttk.Label(pnl.body, text=text, style="src.CardHint.TLabel", justify="left")
            mt.grid(row=1, column=0, sticky="we", pady=(10, 16))
            self.wrap_to_width(mt)
            ttk.Button(pnl.body, text=btn, style="CardPrimary.TButton" if primary else "CardSecondary.TButton",
                       image=shell.icon("arrow", int(15 * s), C["text.on_button"] if primary else C["text.muted"]),
                compound="left", command=lambda m=mode: self.start_project(m)).grid(row=2, column=0, sticky="we")
        # bottom cards
        g = self.group(t, "Your first book", icon="book", row=2, column=0, padx=(0, 14))
        self.hint(g, 0, "A short walkthrough from your file to the printing files, and a guide to folding, sewing "
                        "and gluing.")
        fb = ttk.Frame(g, style="src.Card.TFrame")
        fb.grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
        g1 = ttk.Button(fb, text="Start the walkthrough", style="Tool.TButton", image=shell.icon("sparkle", int(14 * s),
                   C["accent.primary"]), compound="left", command=lambda: self.start_walkthrough(restart=False))
        g2 = ttk.Button(fb, text="Open beginner guide", style="Tool.TButton", image=shell.icon("help", int(14 * s),
                        C["text.muted"]), compound="left", command=self.show_help)
        shell.flow(fb, [g1, g2], gap=8, row_gap=6)               # (3.0: on two rows when its words are longer)
        g = self.group(t, "Recent projects", icon="folder", row=2, column=1, padx=(0, 14))
        self.home_recent = g
        g = self.group(t, "Supported formats", icon="file", row=2, column=2)
        ttk.Label(g, text="EPUB · PDF · DOCX · TXT · MD · HTML", style="src.CardText.TLabel"
                  ).grid(row=0, column=0, sticky="w")
        self.hint(g, 1, "Print PDFs · Imposed PDFs · Covers · EPUB, Word and web page", pady=(6, 0))
        cards = [w for w in t.winfo_children() if isinstance(w, shell.Card)]
        by = {c.grid_info().get("column"): c for c in cards if c.winfo_manager() == "grid"
              and str(c.grid_info().get("row")) == "2"}
        self.home_secs = [("s:h_continue", N_("Continue where you left off"), "arrow", self.home_cont.card),
                          ("s:h_book", N_("Your book"), "book", self.home_book.card),
                          ("s:h_steps", N_("The seven steps"), "list", self.home_steps.card),
                          ("s:h_start", N_("Start a new book"), "sparkle", modes),       # (the sidebar's sections)
                          ("s:h_first", N_("Your first book"), "book", by.get(0)),
                          ("s:h_recent", N_("Recent projects"), "folder", by.get(1)),
                          ("s:h_formats", N_("Supported formats"), "file", by.get(2))]
        self.home_secs = [x for x in self.home_secs if x[3] is not None]
        self.hero_art.bind("<Configure>", lambda e: self._draw_hero_book())
        return page

    def _home_overview(self, t):
        """(2.4.0) Home with a book open: Continue where you left off, Your book, The seven steps."""
        C = th.C
        s = shell.scaling(self)
        ov = self.home_ov = tk.Frame(t, background=C["bg.app"])
        ov.grid(row=0, column=0, columnspan=3, sticky="nsew")
        ov.columnconfigure(0, weight=1, uniform="ov")
        ov.columnconfigure(1, weight=1, uniform="ov")
        g = self.home_cont = self.group(ov, "Continue where you left off", icon="arrow", row=0, column=0, columnspan=2,
                                        cols=1)
        g.columnconfigure(0, weight=1)
        self.home_cont_line = ttk.Label(g, style="src.CardStrong.TLabel", justify="left")
        self.home_cont_line.grid(row=0, column=0, sticky="we")
        self.wrap_to_width(self.home_cont_line)
        self.home_cont_hint = self.hint(g, 1, "", pady=(4, 0))
        bar = ttk.Frame(g, style="src.Card.TFrame")
        bar.grid(row=2, column=0, sticky="we", pady=(int(12 * s), 0))
        self.home_cont_btn = ttk.Button(bar, style="CardPrimary.TButton", compound="left", command=self.continue_work,
                                        image=shell.icon("arrow", int(15 * s), C["text.on_button"]))
        tools = [ttk.Button(bar, text="Preview book", style="Tool.TButton", command=self.preview_book, compound="left",
                            image=shell.icon("eye", int(14 * s), C["text.muted"])),
                 ttk.Button(bar, text="Save project", style="Tool.TButton", command=self.save_project_dialog,
                            compound="left", image=shell.icon("save", int(14 * s), C["text.muted"])),
                 ttk.Button(bar, text="Generate printing files", style="Tool.TButton", command=self.build,
                            compound="left", image=shell.icon("printer", int(14 * s), C["text.muted"])),
                 # (2.5.0) Forgemaster: check the whole book and fix what it finds
                 ttk.Button(bar, text="Forgemaster", style="Tool.TButton", command=self.forgemaster,
                            compound="left", image=shell.icon("sparkle", int(14 * s), C["text.muted"]))]
        self.home_cont_flow = shell.flow(bar, [self.home_cont_btn] + tools, gap=int(8 * s), row_gap=int(8 * s),
                                         before={tools[0]: int(10 * s)})
        self.home_book = self.group(ov, "Your book", icon="book", row=1, column=0, padx=(0, 14), cols=1)
        self.home_steps = self.group(ov, "The seven steps", icon="list", row=1, column=1, cols=1)
        ov.grid_remove()

    def continue_work(self):
        """Home's Continue: back to the step you were on (it is as you left it, scrolled to the same place)."""
        self.shelf.select(self._continue_step())

    def _continue_step(self):
        last = self.__dict__.get("_last_step")
        if last is not None:
            return last
        if self.book is not None and th.tab_index("src") in self._steps_done():
            return th.tab_index("info")             # (a book already read - from a project: its details next)
        return 0

    def _step_line(self, key, s):
        """One line for a step on Home's overview: what it holds now, from the book and the settings."""
        book = self.book
        if key == "src":
            if book is None:
                return T("No book chosen yet.")
            name = T("the text you pasted") if s.get("source_mode") == "paste" else \
                os.path.basename(s.get("source_path") or "") or T("the text you pasted")
            if th.tab_index("src") in self._steps_done():
                return T("Read from {0}.").format(name)
            return T("{0} has changed since it was read: open this step to read it again.").format(name)
        if key == "info":
            return self._walk_status_line("info", s)
        if key == "front":
            on = [T(n) for k, n in (("title_page", "Title page"), ("toc", "Contents page"), ("the_end", "THE END"))
                  if s.get(k)]
            return " · ".join(on) if on else T("No pages added before or after the chapters.")
        if key == "chap":
            if getattr(book, "fixed_pdf", ""):
                return T("A PDF printed as it is: no chapters to check.")
            n = len([c for c in book.chapters if c.include and c.level == 1])
            txt = T("1 chapter") if n == 1 else T(f"{n} chapters")
            return txt + (" · " + T("contents edited") if book.toc else "")
        if key == "lay":
            return self._walk_status_line("lay", s)
        if key == "edit":
            return T("Edited by you.") if self.edited else T("No edits (optional).")
        if key == "out":
            parts = [T(s.get("imp_layout") or "")] if s.get("fmt_impose") else [T("No imposed PDF")]
            if th.tab_index("out") in self._steps_done():
                parts.append(T("Printing files made from these settings."))
            elif self.__dict__.get("_built_state"):
                parts.append(T("Changed since the printing files were made."))
            else:
                parts.append(T("Printing files not made yet."))
            return " · ".join(p for p in parts if p)
        return ""

    def _walk_status_line(self, key, s):
        i = next((n for n, w in enumerate(self.WALK) if w.get("step") == key), None)
        try:
            return self._walk_status(i) if i is not None else ""
        except Exception:
            return ""

    def _refresh_overview(self):
        """Fill Home's overview from the book and the settings as they are now; with no book, the welcome shows."""
        ov = self.__dict__.get("home_ov")
        if ov is None:
            return
        sc = shell.scaling(self)
        has = self.book is not None
        try:
            page = self.home_page
            if has:
                ov.grid()
                self.home_hero.grid_remove()
                self.home_modes_head.grid(row=0, column=0, columnspan=2, sticky="w", pady=(int(4 * sc), int(10 * sc)))
                page.title.configure(text=T("Your book"))
                page.subtitle.configure(text=T("Pick up where you left off, see every step at a glance, or start "
                                               "another book."))
            else:
                ov.grid_remove()
                self.home_hero.grid()
                self.home_modes_head.grid_remove()
                page.title.configure(text=T("Welcome to BookForge"))
                page.subtitle.configure(text=T("Everything you need to turn a digital book into a professional "
                                               "print-ready edition."))
            if not has:
                return
            st = self.collect()
            i = self._continue_step()
            name = T(th.TABS[i][1])
            if self.__dict__.get("_last_step") is not None:
                self.home_cont_line.configure(text=T("You were on step {0} of 7: {1}.").format(i + 1, name))
            else:
                self.home_cont_line.configure(text=T("Next: step {0} of 7, {1}.").format(i + 1, name))
            self.home_cont_hint.configure(text=self._step_line(th.TABS[i][0], st))
            self.home_cont_btn.configure(text=T("Continue: {0}").format(name))
            self.after_idle(self.home_cont_flow)    # (the button's new words: the row laid out again)
            # the book at a glance
            g = self.home_book
            for w in g.winfo_children():
                w.destroy()
            title = (st.get("title") or self.book.title or "").strip() or T("Untitled book")
            author = (st.get("author") or self.book.author or "").strip() or "—"
            rows = [("Title", title), ("Author", author)]
            if getattr(self.book, "fixed_pdf", ""):
                rows.append(("Source", T(f"PDF, {self.book.fixed_pages} pages")))
            else:
                src_name = T("the text you pasted") if st.get("source_mode") == "paste" else \
                    os.path.basename(st.get("source_path") or "")
                if src_name:
                    rows.append(("Source", src_name))
                nch = len([c for c in self.book.chapters if c.include and c.level == 1])
                rows.append(("Chapters", str(nch)))
            n, fresh = self._pages_known(st)
            rows.append(("Pages", (str(n) + ("" if fresh else "  (" + T("settings changed since the preview") + ")"))
                         if n else T("after a preview")))
            try:
                w_, h_ = page_size_inches(st)
                rows.append(("Book page size", f"{w_:g} × {h_:g} in"))
            except Exception:
                pass
            ex = self.__dict__.get("exact") or {}
            if ex.get("flow") and not getattr(self.book, "fixed_pdf", ""):     # (2.5.0) Book flow, last preview
                checks = [c for c in bf_flow.report(ex["flow"], ex.get("snap") or st, bf_ui_flow.flow_prefs(self))
                          if not c["info"]]
                rows.append(("Book flow", T("{0} flow check(s)").format(len(checks)) if checks else
                             T("no flow checks")))
            path = getattr(self, "project_path", None)
            if path and not self.unsaved:
                rows.append(("Project", T("Saved as {0}").format(os.path.basename(path))))
            elif path:
                rows.append(("Project", T("{0} - not saved since your last changes").format(os.path.basename(path))))
            else:
                rows.append(("Project", T("Not saved as a project yet")))
            g.columnconfigure(0, weight=0)
            g.columnconfigure(1, weight=1)
            for r, (k, v) in enumerate(rows):
                ttk.Label(g, text=k, style="src.CardHint.TLabel").grid(row=r, column=0, sticky="nw", pady=2,
                                                                      padx=(0, int(14 * sc)))
                lab = ttk.Label(g, text=v, style="src.CardText.TLabel", justify="left")
                lab.grid(row=r, column=1, sticky="we", pady=2)
                self.wrap_to_width(lab)
            # the seven steps
            g = self.home_steps
            for w in g.winfo_children():
                w.destroy()
            g.columnconfigure(0, weight=0)
            g.columnconfigure(1, weight=1)
            done = self._steps_done()
            for r, (key, label, _c) in enumerate(th.TABS):
                mark = "\u2713" if r in done else str(r + 1)
                ttk.Label(g, text=mark, style="src.CardAccent.TLabel" if r in done else "src.CardHint.TLabel",
                          width=2, anchor="center").grid(row=2 * r, column=0, rowspan=2, sticky="n", pady=(4, 0))
                ttk.Label(g, text=label, style="src.CardStrong.TLabel").grid(row=2 * r, column=1, sticky="w",
                                                                             pady=(4, 0))
                line = ttk.Label(g, text=self._step_line(key, st), style="src.CardHint.TLabel", justify="left")
                line.grid(row=2 * r + 1, column=1, sticky="we", pady=(0, 4))
                self.wrap_to_width(line)
                ttk.Button(g, text="Open", style="Tool.TButton", command=lambda r=r: self.shelf.select(r)).grid(
                    row=2 * r, column=2, rowspan=2, sticky="e", padx=(int(8 * sc), 0))
            bf_i18n.translate_tree(g)
            bf_i18n.translate_tree(self.home_book)
        except (tk.TclError, AttributeError):
            pass

    def start_project(self, mode):
        """Home: Guided / Advanced - the chosen experience, a new book (your settings stay), then step 1."""
        self.experience.set(mode)
        self._experience_changed()
        if self.book is not None or self.var("source_path").get().strip():
            self.new_book()
        self.shelf.select(0)

    def _refresh_home(self):
        self._refresh_overview()
        if self.__dict__.get("_exp") and self.__dict__.get("exp_shelf") is not None:
            self.home_hero.grid_remove()               # (3.0: the bookshelf is in its place)
            self.exp_shelf.refresh()
        g = getattr(self, "home_recent", None)
        if g is None:
            return
        try:
            for w in g.winfo_children():
                w.destroy()
            recent = self.recent_projects()
            if recent:
                # (2.4.0) the last few projects, each with its own Open (2.3.1 showed only the last one)
                g.columnconfigure(0, weight=1)
                r = 0
                for p in recent[:4]:
                    try:
                        when = time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(p)))
                    except OSError:
                        continue
                    name = ttk.Label(g, text=os.path.splitext(os.path.basename(p))[0], style="src.CardStrong.TLabel")
                    name.grid(row=r, column=0, sticky="w", pady=(6 if r else 0, 0))
                    ttk.Label(g, text=T(f"Saved {when}"), style="src.CardHint.TLabel").grid(row=r + 1, column=0,
                                                                                             sticky="w")
                    ttk.Button(g, text="Open", style="Tool.TButton", command=lambda p=p: self.open_project(p)).grid(
                        row=r, column=1, rowspan=2, sticky="e", padx=(8, 0))
                    r += 2
                ttk.Button(g, text="Open project...", style="Tool.TButton", command=self.open_project_dialog).grid(
                    row=r, column=0, columnspan=2, sticky="w", pady=(8, 0))
            else:
                self.hint(g, 0, "No projects yet. Save one with Save (top right) and it is listed here.")
                ttk.Button(g, text="Open project...", style="Tool.TButton", command=self.open_project_dialog).grid(
                    row=1, column=0, sticky="w", pady=(6, 0))
            self._draw_hero_book()
        except (tk.TclError, OSError):
            pass

    def _draw_hero_book(self):
        """The book on the Home page, with the open book's title on its cover."""
        c = getattr(self, "hero_art", None)
        if c is None:
            return
        try:
            from PIL import Image, ImageDraw, ImageFont, ImageTk
            W, H = max(c.winfo_width(), 200), max(c.winfo_height(), 120)
            k = 2
            im = Image.new("RGBA", (W * k, H * k), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            bw, bh = 108 * k * H / 185, 156 * k * H / 185
            book = Image.new("RGBA", (int(bw + 40 * k), int(bh + 40 * k)), (0, 0, 0, 0))
            bd = ImageDraw.Draw(book)
            for off, col in ((16, th.C["art.edge"]), (11, th.C["art.edge_dark"])):            # page edges behind the cover
                o = off * k
                bd.rounded_rectangle((o, o * 0.7, bw + o, bh + o * 0.7), radius=12 * k, fill=col)
            bd.rounded_rectangle((0, 0, bw, bh), radius=12 * k, fill=th.C["art.gilt"])
            bd.rounded_rectangle((4 * k, 4 * k, bw - 4 * k, bh - 4 * k), radius=9 * k, fill=th.C["art.cover"])
            title = (self.var("title").get().strip() or (self.book.title if self.book is not None else "") or
                     APP_NAME).upper()
            room = bw * 0.78                                         # the words wrapped inside the cover
            # (UI Phase 10) the lettering gets smaller until every word fits and the title takes at most 4 lines;
            # only a title that still doesn't fit at the smallest size is shortened with "…"
            size = 12.0
            while True:
                try:
                    font = ImageFont.truetype(_hero_font(), max(6, int(size * k * H / 185)))
                except Exception:
                    font = ImageFont.load_default()
                lines = []
                for w_ in title.split():
                    if lines and bd.textlength(lines[-1] + " " + w_, font=font) <= room:
                        lines[-1] += " " + w_
                    else:
                        lines.append(w_)
                fits = len(lines) <= 4 and all(bd.textlength(ln, font=font) <= room for ln in lines)
                if fits or size <= 7.5:
                    break
                size -= 0.5
            lines = lines[:4]
            step = (size + 5) * k * H / 185
            y = bh * 0.28 + max(0.0, (4 - len(lines)) * step * 0.25) if size < 12 else bh * 0.28
            for ln in lines:
                while len(ln) > 3 and bd.textlength(ln, font=font) > room:
                    ln = ln[:-2] + "\u2026"
                tw = bd.textlength(ln, font=font)
                bd.text(((bw - tw) / 2, y), ln, fill=th.C["art.lettering"], font=font)
                y += step
            cx, cy, r = bw / 2, bh * 0.8, 5 * k * H / 185                       # a small gilt ornament
            bd.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=th.C["art.lettering"])
            bd.line([(cx - 5 * r, cy), (cx - 1.6 * r, cy)], fill=th.C["art.lettering"], width=max(1, k))
            bd.line([(cx + 1.6 * r, cy), (cx + 5 * r, cy)], fill=th.C["art.lettering"], width=max(1, k))
            book = book.rotate(12, expand=True, resample=Image.BICUBIC)
            im.alpha_composite(book, (int((W * k - book.width) / 2), int((H * k - book.height) / 2)))
            im = im.resize((W, H), Image.LANCZOS)
            self._hero_img = ImageTk.PhotoImage(im)
            c.delete("all")
            c.create_image(0, 0, image=self._hero_img, anchor="nw")
        except Exception:
            pass

    # ------------------------------------------------------------ exact pages for the side panels
    def panel_preview(self):
        """Update preview (a side panel's button): make the preview with the same pipeline as Preview book, for the
        side panels - the preview window opens only if it is already open."""
        if self.busy:
            return
        if self.book is None:
            problem = self.source_problem(self.collect())
            if problem:
                messagebox.showinfo("Update preview", problem)
                return
        self._panel_only = True
        self.preview_book()
        if not self.busy:
            self._panel_only = False

    def _capture_exact(self, res):
        """Keep a copy of a finished preview's pages for the side panels (the preview window may delete its own)."""
        try:
            import tempfile
            d = self.__dict__.get("_exact_dir")
            if not d or not os.path.isdir(d):
                d = self._exact_dir = tempfile.mkdtemp(prefix="bookforge-panels-")
                import atexit
                atexit.register(shutil.rmtree, d, True)
            self._exact_n = self.__dict__.get("_exact_n", 0) + 1
            pdf = os.path.join(d, "pages-%d.pdf" % self._exact_n)
            shutil.copyfile(res["pdf"], pdf)
            old = (self.__dict__.get("exact") or {}).get("pdf")
            if old and os.path.isfile(old):
                try:
                    os.remove(old)
                except OSError:
                    pass
            snap = getattr(self, "_preview_snapshot", None) or self.collect()
            was = self.__dict__.get("exact") or {}
            if was.get("flow"):                    # (2.5.0) Book flow: the preview before, for "since"
                self.flow_prev = {"rec": was["flow"], "snap": was.get("snap")}
            self.exact = {"pdf": pdf, "pages": res.get("pages", 0), "key": self._preview_key(snap),
                          "rev": getattr(self, "_preview_rev", None), "img": {}, "idx": {},
                          "chapter_pages": list(res.get("chapter_pages", [])), "snap": dict(snap),
                          "flow": res.get("flow"),
                          # (2.5.0) Single pages: each page's anchor, what each change did, what each design printed
                          "anchors": dict(res.get("anchors") or {}), "changes": dict(res.get("changes") or {}),
                          "page_info": dict(res.get("page_info") or {}),
                          # (2.5.0) Forgemaster: the contents page's numbers and fit, the empty pages
                          "toc_labels": dict(res.get("toc_labels") or {}), "contents_fit": res.get("contents_fit"),
                          "empty_pages": list(res.get("empty_pages") or [])}
            self._last_pages = res.get("pages", 0)
        except Exception:
            self.exact = None

    def exact_page(self, kind, s=None):
        """(Pillow image or None, up to date?, why not) for a side panel: the page of the last preview."""
        ex = self.__dict__.get("exact")
        if not ex or self.book is None:
            return None, False, ""
        s = s or self.collect()
        fresh = self._preview_key(s) == ex["key"] and self.__dict__.get("book_rev", 0) == ex["rev"]
        why = "" if fresh else "Settings were changed after the last preview."
        if kind in ex["img"]:
            return ex["img"][kind], fresh, why
        try:
            import pypdfium2 as pdfium
            doc = pdfium.PdfDocument(ex["pdf"])
            try:
                n = len(doc)
                first = min([p for _u, p in ex["chapter_pages"] if p] or [1])
                idx = None
                snap = ex["snap"]
                if kind == "chapter":
                    idx = first - 1
                elif kind == "body":                # (Page Design) a page of running text: the first one after
                    starts = {p for _u, p in ex["chapter_pages"] if p}      # chapter 1's opening page
                    idx = next((i for i in range(first, n) if i + 1 not in starts), None)
                elif kind in ("dedication", "note"):
                    idx = self._find_matter_page(doc, kind, snap, first)
                elif (kind == "contents" and snap.get("toc")) or (kind == "title" and snap.get("title_page")):
                    want = (snap.get("toc_title") if kind == "contents" else
                            (snap.get("title") or self.book.title or "")).strip().lower()
                    want = " ".join(want.split())[:30]
                    for i in range(0, min(first - 1, 24)):
                        tp = doc[i].get_textpage()
                        txt = " ".join(tp.get_text_range().lower().split())
                        tp.close()
                        if want and want in txt:
                            if kind == "title" and i + 1 < first and snap.get("toc") and \
                                    " ".join((snap.get("toc_title") or "").lower().split()) in txt and \
                                    len(txt) > 3 * len(want):
                                continue
                            idx = i
                            break
                if idx is None or not 0 <= idx < n:
                    ex["img"][kind] = None
                    return None, fresh, ("This book has no contents page." if kind == "contents" else
                                         "This book has no title page." if kind == "title" else
                                         "This page was not in the last preview." if kind in ("dedication", "note")
                                         else "")
                ex["idx"][kind] = idx
                page = doc[idx]
                scale = 1100.0 / max(1.0, page.get_height())
                ex["img"][kind] = page.render(scale=scale).to_pil().convert("RGB")
            finally:
                doc.close()
        except Exception:
            ex["img"][kind] = None
        return ex["img"][kind], fresh, why

    def exact_count(self):
        """How many pages the last preview has (0: no preview for this book)."""
        ex = self.__dict__.get("exact")
        if not ex or self.book is None:
            return 0
        if "n" not in ex:
            try:
                import pypdfium2 as pdfium
                doc = pdfium.PdfDocument(ex["pdf"])
                try:
                    ex["n"] = len(doc)
                finally:
                    doc.close()
            except Exception:
                ex["n"] = 0
        return ex["n"]

    def exact_index(self, kind, s=None):
        """Where the page a side panel shows (a chapter's first page, a text page, the title page...) is in the
        last preview: its index, or None."""
        ex = self.__dict__.get("exact")
        if not ex or self.book is None:
            return None
        if kind not in ex["idx"]:
            self.exact_page(kind, s)
        return ex["idx"].get(kind)

    def exact_page_at(self, i, s=None):
        """(Pillow image or None, up to date?, why not): page i (from 0) of the last preview, as it printed."""
        ex = self.__dict__.get("exact")
        if not ex or self.book is None:
            return None, False, ""
        s = s or self.collect()
        fresh = self._preview_key(s) == ex["key"] and self.__dict__.get("book_rev", 0) == ex["rev"]
        why = "" if fresh else "Settings were changed after the last preview."
        key = ("at", i)
        if key not in ex["img"]:
            try:
                import pypdfium2 as pdfium
                doc = pdfium.PdfDocument(ex["pdf"])
                try:
                    page = doc[i]
                    ex["img"][key] = page.render(scale=1100.0 / max(1.0, page.get_height())).to_pil().convert("RGB")
                finally:
                    doc.close()
            except Exception:
                ex["img"][key] = None
        return ex["img"][key], fresh, why

    @staticmethod
    def _find_matter_page(doc, kind, snap, first):
        """The preview PDF's page with the dedication or the extra front page (index, or None): the first page
        before chapter 1 with its first words (letters and digits only, so line breaks and hyphens don't matter).
        The extra page is looked for by its text first, as its heading can also be a line of the contents."""
        def key(t):
            return re.sub(r"\W+", "", (t or "").lower())
        if kind == "dedication":
            wants = [key(snap.get("dedication"))[:24]]
        else:
            wants = [key(snap.get("note_text"))[:24], key(snap.get("note_title"))[:24]]
        toc = key(snap.get("toc_title")) if snap.get("toc") else ""
        for want in [w for w in wants if w]:
            for i in range(0, min(first - 1, 40)):
                tp = doc[i].get_textpage()
                txt = key(tp.get_text_range())
                tp.close()
                if want in txt:
                    if kind == "note" and toc and txt.startswith(toc) and len(txt) > 3 * len(want) and \
                            want == wants[-1]:
                        continue                  # (the heading as a line of the contents page)
                    return i
        return None

    # ------------------------------------------------------------ settings
    def report_callback_exception(self, exc, val, tb):
        """An error in a button or key of the window goes into last_error.txt, like a failed preview's (the Windows and Mac
        programs have no console, so nobody ever saw one)."""
        text = "".join(traceback.format_exception(exc, val, tb))
        try:
            with open(os.path.join(app_dir(), "last_error.txt"), "w", encoding="utf-8") as f:
                f.write(f"{APP_NAME} {APP_VERSION} ({BUILD_DATE})\n{text}")
        except OSError:
            pass
        if sys.stderr is not None:
            sys.stderr.write(text)

    def collect(self):
        s = {}
        for k, d in DEFAULTS.items():
            if isinstance(d, list):
                continue
            try:
                v = self.var(k).get()
                s[k] = type(d)(v) if not isinstance(d, bool) else bool(v)
            except (tk.TclError, ValueError):
                s[k] = d if isinstance(d, (bool, str)) else self._typed_number(k, d)
        for k in TEXT_KEYS:
            if k in self.texts:
                s[k] = self.texts[k].get("1.0", "end-1c")
        for k, lab in (("pn_custom_x", "across"), ("pn_custom_y", "down")):     # as typed ("12,5" too)
            try:
                s[k] = bf_folio.parse_percent(self._raw(k), lab)
            except (ValueError, tk.TclError, KeyError):
                pass                    # not usable: settings_problem stops the preview/build and says so
        for k in PLACEMENT_BOXES:       # margins/offsets as typed ("12,5" and "\u22123" too), never silently 0
            try:
                s[k] = bf_impose.parse_points(self._raw(k), k, -float("inf"), float("inf"))
            except ValueError:
                pass                    # not a number: settings_problem stops the preview/build and says so
        try:                            # (BF-020) the paper thickness as typed ("0,1" too), never silently 0.004
            s["paper_thickness"] = float(self._raw("paper_thickness").strip().replace(",", "."))
        except (ValueError, tk.TclError, KeyError):
            pass                        # not a number: settings_problem stops the preview/build and says so
        s["custom_fonts"] = [dict(c) for c in self.custom_fonts]
        return s

    def apply(self, data):
        self._loading_settings = True
        try:
            self._apply(data)
        finally:
            self._loading_settings = False

    def _apply(self, data):
        data = bf_fonts.migrate(dict(data))
        if "sheet_size" in data and data["sheet_size"] not in SHEETS:     # a paper name from an earlier version
            data["sheet_size"] = bf_impose.sheet_name({"sheet_size": data["sheet_size"]})
        if "custom_fonts" in data:
            self.custom_fonts = [dict(c) for c in data.get("custom_fonts") or []]
            self.refresh_fonts()
        for k, v in data.items():
            if k in self.texts:
                self._set_box(k, v or "")
            elif k in DEFAULTS and not isinstance(DEFAULTS[k], list):
                if DEFAULTS[k] is not None and (v is None or isinstance(v, (list, tuple, dict)) or
                                                isinstance(v, float) and not math.isfinite(v)):
                    continue                  # (a damaged settings file: this one keeps what it had - no preview could be made)
                try:
                    self.var(k).set(v)
                except tk.TclError:
                    pass
        if "vars" in self.__dict__ and getattr(self, "editor", None) is not None:
            self.sync_matter_ui()              # a page formatted in Specific Text Edit keeps its own words

    def save_settings(self, path, keep_book=False):
        data = self.collect()
        if not keep_book:
            for k in BOOK_KEYS:
                data.pop(k, None)
        part = path + ".tmp"                      # (written whole first: a computer that stops here keeps the old settings)
        with open(part, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1)
        try:
            swap_in(part, path)
        except OSError:                           # (Windows, while another program reads the old file: written into it, as before)
            with open(part, encoding="utf-8") as f, open(path, "w", encoding="utf-8") as g:
                g.write(f.read())
            os.remove(part)

    def load_settings(self, path, quiet=False, skip_book=False):
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            if skip_book:                     # settings files from v1.4 and older still contain them
                for k in BOOK_KEYS:
                    data.pop(k, None)
            self.apply(data)
        except Exception as e:
            if not quiet:
                messagebox.showerror("Couldn't load", str(e))

    def save_preset(self):
        p = filedialog.asksaveasfilename(title="Save preset", defaultextension=".json",
                                         initialdir=app_dir(), filetypes=[("BookForge preset", "*.json")])
        if p:
            data = self.collect()
            for k in BOOK_KEYS:         # settings only: never this book's text, pictures or language
                data.pop(k, None)
            with open(p, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=1)

    def load_preset(self):
        p = filedialog.askopenfilename(title="Load preset", initialdir=app_dir(),
                                       filetypes=[("BookForge preset", "*.json")])
        if p:                           # (presets saved before 2.0 may hold a book's dedication, notes, back-cover
            self.load_settings(p, skip_book=True)    # text, cover pictures or language: those stay as they are)

    def save_typography_preset(self):
        """BF-019: save only how the text looks (TYPOGRAPHY_KEYS) - fonts, sizes, spacing, drop caps, headings."""
        p = filedialog.asksaveasfilename(title="Save typography preset", defaultextension=".json",
                                         initialdir=app_dir(), filetypes=[("BookForge typography preset", "*.json")])
        if not p:
            return
        s = self.collect()
        data = {TYPOGRAPHY_MARK: 1}
        data.update({k: s[k] for k in TYPOGRAPHY_KEYS if k in s})
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1)
        self._say(f"Typography preset saved: {os.path.basename(p)}", kind="ok")

    def apply_typography_preset(self, path=None):
        """BF-019: apply only the typography settings of a typography preset (or of any preset or settings file):
        nothing else changes - not the text, chapters, title, author, pictures, page size, margins or output."""
        p = path or filedialog.askopenfilename(title="Apply typography preset", initialdir=app_dir(),
                                               filetypes=[("BookForge typography preset", "*.json"),
                                                          ("All files", "*.*")])
        if not p:
            return 0
        try:
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError) as e:
            messagebox.showerror("Typography preset", f"That file can't be read ({e}).")
            return 0
        data = bf_fonts.migrate(dict(data)) if isinstance(data, dict) else {}
        picked = {}
        for k in TYPOGRAPHY_KEYS:
            if k not in data:
                continue
            v, d = data[k], DEFAULTS[k]
            if isinstance(d, bool):
                ok = isinstance(v, bool)
            elif isinstance(d, (int, float)):
                ok = isinstance(v, (int, float)) and not isinstance(v, bool)
            else:
                ok = isinstance(v, str)
            if ok:
                picked[k] = v
        if not picked:
            messagebox.showerror("Typography preset", "That file has no typography settings in it.")
            return 0
        self.apply(picked)
        self._say(f"Typography preset applied: {len(picked)} settings from {os.path.basename(p)}. "
                  "Nothing else was changed.", kind="ok")
        return len(picked)

    def reset(self):
        if messagebox.askyesno("Reset", "Put every setting back to its default?"):
            # (the settings, never the book: its file, title and author were emptied too, and the next preview stopped with
            # "Choose a source file first")
            self.apply({k: d for k, d in DEFAULTS.items() if k not in BOOK_KEYS and k != "source_mode"})
            self._set_box("hyph_words", "")
            self.sync_matter_ui()

    # ------------------------------------------------------------ light / dark
    def toggle_dark(self):
        """Rebuild the window in the other palette, keeping everything the user has entered. (From a Custom
        appearance: BookForge's own colours of the other theme.)"""
        self.set_appearance("light" if self.dark else "dark")

    # ------------------------------------------------------------ appearance: Dark mode, Light mode or Custom (2.1.0)
    def appearance(self):
        """{"mode": "dark" | "light" | "custom", "base": the theme Custom is built on, "colors": the two Custom sets}
        (an interface preference in ui.json; Dark and Light are BookForge's own colours)."""
        st = bf_colors.load(self._ui_prefs())
        mode = "custom" if st["appearance"] == "custom" else ("dark" if self.dark else "light")
        return {"mode": mode, "base": st["custom_base"], "colors": st["custom_colors"]}

    def _theme_colors(self):
        """Every colour of the Custom appearance in use (None for Dark mode and Light mode)."""
        own = bf_ui_exp_looks.colors(self)          # (3.0: a look of the Experimental layout)
        if own is not None:
            return own
        ap = self.appearance()
        return bf_colors.theme(ap["base"], ap["colors"][ap["base"]]) if ap["mode"] == "custom" else None

    def _store_appearance(self, mode, base=None, colors=None):
        ap = self.appearance()
        bf_colors.store(self._ui_prefs(), {"appearance": mode, "custom_base": base or ap["base"],
                                           "custom_colors": colors or ap["colors"]})
        self._save_ui_prefs()

    def set_appearance(self, mode, base=None, parent=None):
        """Dark mode, Light mode or Custom (built on `base`): saved, and the window is drawn again at once."""
        if mode not in bf_colors.MODES:
            return False
        if self.busy:                   # (2.2.0: said, instead of nothing happening)
            messagebox.showinfo("Appearance", "Wait until the preview or the printing files are made, then choose "
                                              "the colours again.", parent=parent or self)
            return False
        ap = self.appearance()
        base = base if base in bf_colors.BASES else ap["base"]
        bf_ui_exp_looks.appearance_chosen(self, base == "dark" if mode == "custom" else mode == "dark")      # (3.0)
        self._store_appearance(mode, base)
        self._rebuild(dark=(base == "dark") if mode == "custom" else mode == "dark")
        return True

    def set_custom_color(self, base, role, value):
        """One colour of a Custom set (a valid #RRGGBB only): saved, the appearance becomes Custom on that set, and
        the window shows it in a moment."""
        v = bf_colors.parse_hex(value)
        if v is None or role not in bf_colors.ROLE_KEYS or base not in bf_colors.BASES:
            return False
        cols = self.appearance()["colors"]
        cols[base][role] = v
        self._store_appearance("custom", base, cols)
        self._recolor_soon()
        return True

    def use_custom_base(self, base):
        """Custom, built on the dark or the light theme (each keeps its own colours)."""
        if base in bf_colors.BASES:
            self._store_appearance("custom", base)
            self._recolor_soon(0)

    def reset_custom_colors(self, base):
        """A Custom set back to BookForge's own colours (nothing else of the appearance changes)."""
        ap = self.appearance()
        cols = ap["colors"]
        cols[base] = bf_colors.defaults(base)
        self._store_appearance(ap["mode"], ap["base"], cols)
        if ap["mode"] == "custom" and ap["base"] == base:
            self._recolor_soon(0)

    def _recolor_soon(self, delay=300):
        job = self.__dict__.get("_recolor_job")
        if job:
            self.after_cancel(job)
        self._recolor_job = self.after(delay, self._recolor)

    def _recolor(self):
        """Draw the window in the appearance's colours (later when a preview or the printing files are being made)."""
        self._recolor_job = None
        if self.busy:
            self._recolor_soon(800)
            return
        ap = self.appearance()
        self._rebuild(dark=(ap["base"] == "dark") if ap["mode"] == "custom" else ap["mode"] == "dark")

    # ------------------------------------------------------------ designed title / contents pages (2.2.0)
    DESIGN_NAMES = {"title": N_("Design the title page..."), "contents": N_("Design the contents page...")}

    def design_page(self, key, tab="odd", page=None):
        """The page designer for the title page, the contents page or (2.5.0) the book's odd / even pages (one at a
        time; tab: the page designs' tab to show; page: the Single pages tab's page)."""
        if self.book is None:
            messagebox.showinfo("Page designer", "Pick a source first (Import Book): the designer shows your book's "
                                                 "own page.")
            return
        if getattr(self.book, "fixed_pdf", ""):
            messagebox.showinfo("Page designer", "This PDF's pages are printed as they are, so BookForge adds no "
                                                 "title or contents page to it." if key != "pages" else
                                "This PDF's pages are printed as they are, so BookForge adds nothing to them.")
            return
        dw = self.__dict__.get("design_win")
        if dw is not None and dw.alive():
            if dw.key != key:
                messagebox.showinfo("Page designer", "Finish the other page's design first (Done or Cancel).",
                                    parent=dw.win)
            elif key == "pages":
                if tab == bf_ui_design.SINGLE and page:
                    dw.sp_go(page)
                else:
                    dw.set_tab(tab)
            dw.win.deiconify()
            dw.win.lift()
            return
        self.design_win = bf_ui_design.PageDesigner(self, key, tab, page=page) if key == "pages" else \
            bf_ui_design.PageDesigner(self, key)

    def set_design(self, key, design):
        """A page's design from the designer (or the Automatic / Designed choice): kept with the book."""
        if self.book is None or key not in bf_design.PAGES:
            return
        designs = dict(getattr(self.book, "designs", None) or {})
        designs[key] = design
        self.book.designs = designs                # (a new dict: a preview being made keeps the one it has)
        self.unsaved = True
        self._refresh_front_page()

    # ------------------------------------------------------------ (2.5.0, GitHub issue #11) odd and even page designs
    def set_page_designs(self, odd, even, margins=None, chapter=None, changes=None):
        """The odd and even page designs from the designer (odd["use"]: the pages are designed), the chapter title
        page design (its "use": chapters start on designed pages), the margins when their text area was changed
        there, and (Single pages) the single pages' changes: kept with the book (the margins as settings)."""
        if self.book is None:
            return
        designs = dict(getattr(self.book, "designs", None) or {})
        if odd is not None:                        # (None: that design isn't changed)
            designs["page_odd"], designs["page_even"] = odd, even
        if chapter is not None:
            designs["chapter"] = chapter
        if changes is not None:
            if changes:
                designs["changes"] = changes
            else:
                designs.pop("changes", None)
        self.book.designs = designs                # (a new dict: a preview being made keeps the one it has)
        for k, v in (margins or {}).items():
            try:
                self.var(k).set(v)
            except (KeyError, tk.TclError):
                pass
        self.unsaved = True
        self._page_design_rows()
        self._flow_refresh()

    def set_page_before(self, chapter, index, on):
        """(2.5.0) Start a new page before paragraph `index` of `chapter` (a flow fix from the page designer's
        Single pages tab), or not any more. The Book Editor's text is kept, and shows the change."""
        if self.book is None or chapter is None or not (0 <= index < len(chapter.blocks)):
            return False
        ed = self.__dict__.get("editor")
        if ed is not None:
            ed.commit()                            # (its edits first: they hold the paragraph's own flag too)
        chapter.blocks[index].page_before = bool(on)
        self.edited = True
        self.unsaved = True
        if ed is not None and ed.sec is None and ed.cur_obj is chapter:
            ed.select(ed.cur)                      # (shown again with the change)
        return True

    # ------------------------------------------------------------ (2.5.0) Forgemaster
    def forgemaster(self):
        """The Forgemaster window (one at a time); the first time for a book, what it does and doesn't do."""
        fw = self.__dict__.get("forge_win")
        if fw is not None and fw.alive():
            fw.win.deiconify()
            fw.win.lift()
            fw.refresh()
            return
        if self.busy or not self._commit_editor():
            return
        if not bf_ui_forge.forge_state(self).get("no_disclaimer") and not bf_ui_forge.disclaimer(self):
            return
        self.forge_win = bf_ui_forge.ForgeWindow(self)

    def _forge_touch(self, key):
        """A setting changed: when you changed it, it is yours (Forgemaster leaves it as it is). Not when settings
        are loaded, or when BookForge or Forgemaster changes it itself."""
        if self.__dict__.get("_loading_settings") or self.__dict__.get("_forge_quiet"):
            return
        self.__dict__.setdefault("forge_yours", set()).add(key)

    def _forge_keep(self):
        """Before a project is saved: the locks go with the book (Forgemaster's undo record doesn't)."""
        if self.book is None:
            return
        st = getattr(self.book, "forge", None)
        if self.forge_yours or st:
            st = dict(st or {})
            st["yours"] = sorted(self.forge_yours)
            st.pop("undo", None)
            self.book.forge = st

    def forge_context(self, binding=None):
        """What Forgemaster's checks read (bf_forge.Context): the settings now, the book, the last preview (and
        whether it still shows the book as it is), the locks, the binding Finish my book was told."""
        s = self.collect()
        n, current = self._pages_known(s)
        ex = dict(self.__dict__.get("exact") or {})
        ex["fresh"] = bool(n and current and ex.get("rev") == self.__dict__.get("book_rev", 0))
        st = bf_ui_forge.forge_state(self)
        b = binding or (st.get("answers") or {}).get("binding")
        return bf_forge.Context(s, self.book, ex, set(self.forge_yours), binding=b,
                                flow_prefs=bf_ui_flow.flow_prefs(self), spell_ok=self.forge_spell_ok())

    def forge_spell_ok(self):
        """The words you said are right (the spelling check): this book's and all your books' (ui.json)."""
        st = bf_ui_forge.forge_state(self)
        return set(st.get("words") or []) | set(self._ui_prefs().get("spell_words") or [])

    def forge_spell_add(self, words, everywhere=False):
        """Words that are right: kept with the book (its project), or for all your books (this computer)."""
        words = {w.lower() for w in words if w}
        if everywhere:
            p = self._ui_prefs()
            p["spell_words"] = sorted(set(p.get("spell_words") or []) | words)
            self._save_ui_prefs()
        else:
            st = bf_ui_forge.forge_state(self)
            st["words"] = sorted(set(st.get("words") or []) | words)
            bf_ui_forge.keep_unsaved(self)              # (the pages are as they were: the preview stays current)

    def forge_go_word(self, chapter_no, word):
        """Go there (spelling): the chapter in the Book Editor, the word selected."""
        if self.book is None or not (1 <= chapter_no <= len(self.book.chapters)):
            return False
        self.shelf.select(self.edit_tab())
        self.update_idletasks()
        ed = self.__dict__.get("editor")
        if ed is None:
            return False
        ed.select(chapter_no - 1)
        t = ed.txt
        pos, end = shell.text_search(t, word, "1.0", nocase=False)
        if pos:
            t.tag_remove("sel", "1.0", "end")
            t.tag_add("sel", pos, end)
            t.mark_set("insert", end)
            t.see(pos)
            t.focus_set()
        self.lift()
        return True

    def forge_apply(self, changes):
        """Make Forgemaster's changes the way they are made here: a setting through its own box (not locked), a
        flow fix as a single page's change (the page designer's own record). Returns (made, read the source again?):
        made = [{"kind", "key", "before", "after", "data"}]."""
        made, reread, pages, drop = [], False, [], []
        self._forge_quiet = True
        try:
            for c in changes:
                if c.kind == "setting":
                    cur = self.collect().get(c.key)
                    if cur == c.after or c.key in self.forge_yours:
                        continue
                    if c.key in self.texts:
                        self._set_box(c.key, c.after or "")
                    else:
                        try:
                            self.var(c.key).set(c.after)
                        except (tk.TclError, KeyError):
                            continue
                    made.append({"kind": "setting", "key": c.key, "before": cur, "after": c.after})
                elif c.kind == "page":
                    pages.append(c)
                elif c.kind == "unpage":          # (2.5.0) Forgemaster's own flow fixes whose page moved
                    drop.extend((c.data or {}).get("ids") or [])
                elif c.kind == "reread":
                    reread = True
        finally:
            self._forge_quiet = False
        dw = self.__dict__.get("design_win")
        if (pages or drop) and self.book is not None and not (dw is not None and dw.alive()):
            have = bf_design.changes_of(self.book)
            gone = [x["id"] for x in have if x.get("id") in drop and bf_forge.own_flow_fix(x)]
            have = [x for x in have if x.get("id") not in gone]
            self.set_page_designs(None, None, changes=have + [copy.deepcopy(c.data) for c in pages])
            if gone:
                made.append({"kind": "unpage", "key": "flow", "data": {"ids": gone}})
            made += [{"kind": "page", "key": c.key, "data": copy.deepcopy(c.data)} for c in pages]
        if reread:
            made.append({"kind": "reread", "key": "source"})
        if made:
            self.unsaved = True
        return made, reread

    def forge_reread(self):
        """Read the source again for a fix (BookForge asks first when the book was changed). True: it started."""
        if self.busy or self.collect().get("source_mode") not in ("file", "paste"):
            return False
        self.scan()
        return bool(self.busy)

    def forge_undo(self, u):
        """Undo the last run: the settings and the single pages' changes as they were before. Returns whether the
        source has to be read again (a setting of how it is read changed back)."""
        now = self.collect()
        before = dict(u.get("settings") or {})
        reread = any(now.get(k) != before.get(k) for k in PARSE_KEYS if k in before)
        self.apply(before)
        if self.book is not None:
            self.set_page_designs(None, None, changes=copy.deepcopy(u.get("changes") or []))
        self.unsaved = True
        return reread

    def forge_unlock(self, keys):
        self.forge_yours -= set(keys or ())
        if self.book is not None and getattr(self.book, "forge", None) is not None:
            self.book.forge["yours"] = sorted(self.forge_yours)

    def forge_backup(self, parent=None):
        """Save a copy of the project before Forgemaster changes anything (the open project stays as it is)."""
        if self.book is None:
            return True
        name = (self.collect().get("title") or "Book").strip() or "Book"
        name = re.sub(r'[\\/:*?"<>|]+', " ", name).strip()
        p = filedialog.asksaveasfilename(parent=parent, title=T("Save a copy first"), defaultextension=".bookforge",
                                         initialfile=f"{name} - before Forgemaster.bookforge",
                                         filetypes=[("BookForge project", "*.bookforge")])
        if not p:
            return False
        self._embed_cover_art()
        self._embed_number_pictures()
        self._forge_keep()
        try:
            bf_edit.save_project(p, self.book, self.collect(), APP_VERSION)
        except Exception as e:
            messagebox.showerror("Save a copy first", f"The copy couldn't be saved ({e}).", parent=parent)
            return False
        return True

    def forge_go(self, key):
        """Go there: the step and the section with a setting, opened and scrolled to, its box focused and outlined
        for a moment."""
        w = self._widget_of(key)
        if w is None:
            return False
        page_i, p = None, w
        while p is not None:
            if p in self.pages:
                page_i = self.pages.index(p)
            if hasattr(p, "set_open") and not getattr(p, "opened", True):
                try:
                    p.set_open(True)
                except tk.TclError:
                    pass
            p = getattr(p, "master", None)
        if page_i is not None and page_i != getattr(self, "cur_page", None):
            self.shelf.select(page_i)
        if page_i is not None and th.TABS[page_i][0] == "lay" and self.__dict__.get("_exp"):
            self.exp_design.reveal(w)              # (3.0: its section may be put aside)
        self.lift()

        def show():
            try:
                self._focus_into_view(w)
                w.focus_set()
                self._flash(w)
            except tk.TclError:
                pass
        self.after(250, show)
        return True

    def forge_where(self, key):
        """Where a setting is, in the window's own words: "Page Design → Margins & spacing" (None: not found)."""
        w = self._widget_of(key)
        step, card = None, None
        p = w
        while p is not None:
            lab = getattr(p, "title_lab", None)
            if card is None and lab is not None:
                try:
                    card = str(lab.cget("text"))
                except tk.TclError:
                    pass
            if p in getattr(self, "pages", []):
                step = T(th.TABS[self.pages.index(p)][1])
            p = getattr(p, "master", None)
        if step is None:
            return None
        return step + (" \u2192 " + card if card else "")

    def _widget_of(self, key):
        """The box of a setting on the seven steps (the first one, when it is shown in more than one place)."""
        if key in self.texts:
            return self.texts[key]
        v = self.vars.get(key)
        if v is None:
            return None
        name = str(v)
        todo = list(getattr(self, "pages", []) or [])
        while todo:
            w = todo.pop(0)
            ch = getattr(w, "_bf_choices", None)
            if ch is not None and str(getattr(ch, "var", "")) == name:
                return w
            for opt in ("textvariable", "variable"):
                try:
                    if str(w.cget(opt)) == name:
                        return w
                except (tk.TclError, AttributeError):
                    pass
            for attr in ("variable", "var"):                 # (BookForge's own controls: tiles, switches...)
                x = getattr(w, attr, None)
                if isinstance(x, tk.Variable) and str(x) == name:
                    return w
            try:
                todo.extend(w.winfo_children())
            except tk.TclError:
                pass
        return None

    def _flash(self, w, ms=2500):
        """A box outlined for a moment (Go there)."""
        top = w.winfo_toplevel()
        self.update_idletasks()
        x, y = w.winfo_rootx() - top.winfo_rootx() - 3, w.winfo_rooty() - top.winfo_rooty() - 3
        W, H = w.winfo_width() + 6, w.winfo_height() + 6
        bars = []
        for bx, by, bw, bh in ((x, y, W, 3), (x, y + H - 3, W, 3), (x, y, 3, H), (x + W - 3, y, 3, H)):
            f = tk.Frame(top, background=th.C["text.warm"])
            f.place(x=bx, y=by, width=bw, height=bh)
            bars.append(f)

        def gone():
            for b in bars:
                try:
                    b.destroy()
                except tk.TclError:
                    pass
        self.after(ms, gone)

    # ------------------------------------------------------------ (2.5.0) Book flow
    def book_flow(self):
        """The Book flow window (one at a time)."""
        fw = self.__dict__.get("flow_win")
        if fw is not None and fw.alive():
            fw.win.deiconify()
            fw.win.lift()
            fw.refresh()
            return fw
        self.flow_win = bf_ui_flow.BookFlowWindow(self)
        return self.flow_win

    def go_to_preview_page(self, page):
        """The Preview window at a page of the book (made first when there isn't one open)."""
        pw = getattr(self, "preview_win", None)
        if pw is not None and pw.alive():
            pw.mode = "pages"
            pw._mode_buttons()
            pw.go(int(page) - 1)
            try:
                pw.w.deiconify()
                pw.w.lift()
            except (tk.TclError, AttributeError):
                pass
            return
        self._preview_goto = int(page)
        self.preview_book()

    def _flow_refresh(self):
        """A preview was made: the Book flow line in Page designs and the Book flow window show what it found."""
        lab = self.__dict__.get("flow_line")
        ex = self.__dict__.get("exact") or {}
        if lab is not None:
            text = T("Book flow: preview the book to see its pages, signatures and flow checks.")
            if ex.get("flow"):
                s = ex.get("snap") or self.collect()
                checks = [c for c in bf_flow.report(ex["flow"], s, bf_ui_flow.flow_prefs(self)) if not c["info"]]
                text = " · ".join(T(x) for x in bf_flow.numbers_parts(bf_flow.numbers(ex["flow"], s)))
                text += " · " + (T("{0} flow check(s)").format(len(checks)) if checks else T("no flow checks"))
            try:
                lab.configure(text=text)
            except tk.TclError:
                pass
        sl = self.__dict__.get("single_line")
        if sl is not None:                         # (2.5.0) Single pages
            changes = bf_design.changes_of(self.book) if self.book is not None else []
            status = ex.get("changes") or {}
            look = sum(1 for c in changes if (status.get(c["id"]) or {}).get("state") in ("side", "lost"))
            text = (T("Single pages: {0} page change(s)").format(len(changes)) if changes else
                    T("Single pages: go through the book's pages and change any one of them."))
            if look:
                text += " · " + T("{0} need(s) a look").format(look)
            try:
                sl.configure(text=text)
            except tk.TclError:
                pass
        fw = self.__dict__.get("flow_win")
        if fw is not None and fw.alive():
            fw.refresh()

    def _page_designs_card(self, g):
        """Page Design → Page designs: Automatic / Designed for the odd and even pages, the designer's button, a
        line about the choice, and small pictures of the two designs (click one to open it)."""
        s = shell.scaling(self)
        g.columnconfigure(1, weight=1)
        self.pdes_vars, self.pdes_notes = {}, {}
        for r, (which, text, tab) in enumerate((("chapter", N_("Chapter title pages:"), "chapter"),
                                                ("pages", N_("Odd and even pages:"), "odd"))):
            apart = bf_ui_exp.layout(self) == "experimental"     # (3.0: a narrower column: the name in the same flow)
            top = ttk.Frame(g, style=self.S("Card.TFrame"))
            top.grid(row=2 * r, column=0 if apart else 1, columnspan=1 + apart, sticky="we", padx=(6 * apart, 0),
                     pady=(8 if r else 0, 0))
            lab = ttk.Label(top if apart else g, text=T(text), style=self.S("Card.TLabel"))
            if not apart:
                lab.grid(row=2 * r, column=0, sticky="w", padx=(6, 10), pady=(8 if r else 0, 0))
            v = tk.StringVar(value="auto")
            self.pdes_vars[which] = v
            radios = tuple(ttk.Radiobutton(top, text=label, value=val, variable=v, style=self.S("Card.TRadiobutton"),
                                           command=lambda w_=which: self._page_design_chosen(w_))
                           for val, label in (("auto", "Automatic"), ("designed", "Designed")))
            btn = ttk.Button(top, text="Open the page designer...", style=self.S("TButton"),
                             image=shell.icon("edit", int(14 * s), th.C["text.muted"]), compound="left",
                             command=lambda k=tab: self.design_page("pages", k))
            shell.flow(top, [lab, *radios, btn] if apart else [radios, btn], gap=14, row_gap=int(6 * s))
            note = ttk.Label(g, style=self.S("CardHint.TLabel"), justify="left", wraplength=int(300 * s))
            note.grid(row=2 * r + 1, column=0, columnspan=2, sticky="we", padx=6, pady=(4, 0))
            self.wrap_to_width(note)
            self.pdes_notes[which] = note
        self.pdes_var, self.pdes_note = self.pdes_vars["pages"], self.pdes_notes["pages"]
        thumbs = ttk.Frame(g, style=self.S("Card.TFrame"))
        thumbs.grid(row=4, column=0, columnspan=2, sticky="w", padx=6, pady=(10, 0))
        # (2.5.0) Book flow: the book in numbers and its checks, from the last preview
        fl = ttk.Frame(g, style=self.S("Card.TFrame"))
        fl.grid(row=5, column=0, columnspan=2, sticky="we", padx=6, pady=(12, 0))
        fl.columnconfigure(0, weight=1)
        under = apart                                             # (3.0: a narrower column: the buttons under the words)
        self.flow_line = ttk.Label(fl, style=self.S("CardHint.TLabel"), justify="left", wraplength=int(300 * s))
        self.flow_line.grid(row=0, column=0, columnspan=1 + under, sticky="we")
        self.wrap_to_width(self.flow_line)
        fb = ttk.Frame(fl, style=self.S("Card.TFrame"))
        if under:
            fb.grid(row=1, column=0, sticky="we", pady=(6, 0))
        else:
            fb.grid(row=0, column=1, sticky="e", padx=(10, 0))
        ttk.Button(fb, text="Book flow...", style=self.S("TButton"), command=self.book_flow).pack(side="left")
        ttk.Button(fb, text="Forgemaster...", style=self.S("TButton"), command=self.forgemaster).pack(
            side="left", padx=(6, 0))                                        # (2.5.0) fixes what Book flow finds
        # (2.5.0) Single pages: how many pages have changes of their own, and the way through the book
        self.single_line = ttk.Label(fl, style=self.S("CardHint.TLabel"), justify="left", wraplength=int(300 * s))
        self.single_line.grid(row=2 if under else 1, column=0, columnspan=1 + under, sticky="we", pady=(8, 0))
        self.wrap_to_width(self.single_line)
        ttk.Button(fl, text="Go through the pages...", style=self.S("TButton"),
                   command=lambda: self.design_page("pages", bf_ui_design.SINGLE)).grid(
            row=3 if under else 1, column=0 if under else 1, sticky="w" if under else "e",
            padx=0 if under else (10, 0), pady=(6 if under else 8, 0))
        self.after_idle(self._flow_refresh)
        self.pdes_thumbs = {}
        for i, (tab, name) in enumerate((("chapter", N_("Chapter title page")), ("odd", N_("Odd pages")),
                                         ("even", N_("Even pages")))):
            cv = tk.Canvas(thumbs, width=int(96 * s), height=int(124 * s), highlightthickness=0,
                           background=th.C["bg.surface"], cursor="hand2")
            cv.grid(row=0, column=i, padx=(0, int(12 * s)))
            cv.bind("<Button-1>", lambda e, k=tab: self.design_page("pages", k))
            ttk.Label(thumbs, text=T(name), style=self.S("CardHint.TLabel")).grid(row=1, column=i, sticky="w")
            self.pdes_thumbs[tab] = cv
        self.after_idle(self._page_design_rows)

    def _page_design_chosen(self, which="pages"):
        """Page Design → Page designs: Automatic or Designed for the odd and even pages ("pages") or the chapter
        title pages ("chapter")."""
        v = self.pdes_vars[which]
        want = v.get() == "designed"
        if self.book is None:
            v.set("auto")
            messagebox.showinfo("Page designer", "Pick a source first (Import Book): the designer shows your book's "
                                                 "own page.")
            return
        key = "chapter" if which == "chapter" else "page_odd"
        des = bf_design.get(self.book, key)
        if want and not des["items"] and not des.get("bg"):
            v.set("auto")
            self.design_page("pages", "chapter" if which == "chapter" else "odd")   # (Done chooses Designed)
            return
        if bool(des.get("use")) != want:
            d = bf_design.clone(des)
            d["use"] = want
            odd = d if key == "page_odd" else bf_design.clone(bf_design.get(self.book, "page_odd"))
            chapter = d if key == "chapter" else None
            self.set_page_designs(odd, bf_design.clone(bf_design.get(self.book, "page_even")), None, chapter)

    def _page_design_rows(self):
        """The Page designs section, the greyed number settings and the side preview, from the book's designs."""
        book = self.book
        pdes = bf_design.page_designs(book) if book is not None else None
        cdes = bf_design.chapter_design(book) if book is not None else None
        designs = (getattr(book, "designs", None) or {}) if book is not None else {}
        for which, v in (self.__dict__.get("pdes_vars") or {}).items():
            on_ = (cdes if which == "chapter" else pdes) is not None
            v.set("designed" if on_ else "auto")
            kept = bool((designs.get("chapter" if which == "chapter" else "page_odd") or {}).get("items"))
            if which == "chapter":
                if on_ and self.var("chapter_start").get() == "Continuous":
                    text = T("Designed, but chapters run on in Continuous mode, so they have no title page of their "
                             "own: their headings are automatic (Chapter styling → Each chapter starts on).")
                elif on_:
                    text = T("Designed: the page each chapter starts on is printed with its design from the page "
                             "designer, with that chapter's words.")
                elif kept:
                    text = T("Automatic. Your design is kept: choose Designed to print it.")
                else:
                    text = T("Automatic: the chapter headings come from Chapter styling and Title alignment & "
                             "position. Designed: lay out the page each chapter starts on in the page designer.")
            elif on_:
                text = T("Designed: every odd and every even page is printed with its design from the page "
                         "designer.")
            elif kept:
                text = T("Automatic. Your designs are kept: choose Designed to print them.")
            else:
                text = T("Automatic: the page numbers and running headers come from Page numbers & headers. "
                         "Designed: lay out the odd and even pages yourself in the page designer.")
            try:
                self.pdes_notes[which].configure(text=text)
            except (AttributeError, KeyError, tk.TclError):
                pass
        self._page_design_thumbs()
        on = pdes is None
        for w in self.__dict__.get("pn_designed_widgets") or []:
            self._set_tree_state(w, on)
        for w in self.__dict__.get("ch_designed_widgets") or []:     # (the chapter heading's settings)
            self._set_tree_state(w, cdes is None)
        hide_openers = self.__dict__.get("pn_hide_openers_check")
        if hide_openers is not None and cdes is not None:
            self._set_tree_state(hide_openers, False)
        cnote = self.__dict__.get("ch_designed_note")
        if cnote is not None:
            try:
                cnote.grid_remove() if cdes is None else cnote.grid()
            except tk.TclError:
                pass
        note = self.__dict__.get("pn_designed_note")
        if note is not None:
            try:
                note.grid_remove() if on else note.grid()
            except tk.TclError:
                pass
        if "panels" in self.__dict__:
            self._panels_soon()

    def _set_tree_state(self, w, on):
        """A control and everything in it usable (on) or greyed."""
        try:
            if isinstance(w, ttk.Combobox):
                w.configure(state="readonly" if on else "disabled")
            elif isinstance(w, (ttk.Checkbutton, ttk.Radiobutton, ttk.Button, ttk.Spinbox, ttk.Entry)):
                w.state(["!disabled"] if on else ["disabled"])
        except tk.TclError:
            pass
        try:
            kids = w.winfo_children()
        except tk.TclError:
            kids = []
        for k in kids:
            self._set_tree_state(k, on)

    def _page_design_thumbs(self):
        """The two small pictures of the odd and even page designs (drawn as they print, without the text)."""
        thumbs = self.__dict__.get("pdes_thumbs") or {}
        if not thumbs:
            return
        book = self.book
        st = self.collect()
        designs = (getattr(book, "designs", None) or {}) if book is not None else {}
        key = (id(book), repr([(k, [(i.get("id"), sorted((a, b) for a, b in i.items() if a != "data"))
                                    for i in (designs.get(k) or {}).get("items") or []],
                               (designs.get(k) or {}).get("bg")) for k in ("chapter", "page_odd", "page_even")]),
               tuple(st.get(k) for k in ("page_size", "custom_w", "custom_h", "body_size", "font_family",
                                         "heading_font", "pn_numerals", "pn_digits_dir", "pn_glyphs_dir")))
        if key == self.__dict__.get("_pdes_thumb_key"):
            return                                 # (drawn already: nothing they show has changed)
        self._pdes_thumb_key = key
        self._pdes_photos = []
        for tab, cv in thumbs.items():
            try:
                cv.delete("all")
                W, H = int(cv.cget("width")), int(cv.cget("height"))
            except tk.TclError:
                continue
            des = (getattr(book, "designs", None) or {}).get("chapter" if tab == "chapter" else "page_" + tab) \
                if book is not None else None
            if not isinstance(des, dict) or not (des.get("items") or des.get("bg")):
                cv.create_rectangle(2, 2, W - 3, H - 3, outline=th.C["border.card"], dash=(3, 3))
                cv.create_text(W / 2, H / 2, text=T("Automatic"), fill=th.C["text.muted"], font=shell.ui(9),
                               width=W - 10)
                continue
            try:
                from PIL import ImageTk
                pw, ph = page_size_inches(st)
                import bf_pdf
                body, head, _d = bf_pdf.font_roles(bf_fonts.quick(st), lambda m: None)
                folio = bf_folio.Folio(st, book)
                n = {"odd": 13, "even": 12}.get(tab, 7)
                ctx = {"fonts": bf_design.Fonts(st, body, head), "fields": dict(
                    bf_design.fields_of(book), chapter=T("Chapter title"), part="", page=folio.text(n),
                    chapter_label=T("Chapter 1"), chapter_title=T("Chapter title"), chapter_subtitle="",
                    chapter_number="1"),
                    "log": lambda m: None, "number": (folio.text(n), (n, False)), "folio": folio}
                img = bf_design.page_image(des, pw * 72, ph * 72, ctx, H - 4)
                k = min((W - 4) / img.width, (H - 4) / img.height)
                img = img.resize((max(1, int(img.width * k)), max(1, int(img.height * k))))
                ph_ = ImageTk.PhotoImage(img)
                self._pdes_photos.append(ph_)
                cv.create_image(2, 2, anchor="nw", image=ph_)
                cv.create_rectangle(2, 2, 2 + img.width, 2 + img.height, outline=th.C["bg.page_edge"])
            except Exception:
                cv.create_text(W / 2, H / 2, text=T(dict((("odd", "Odd pages"), ("even", "Even pages"),
                                                          ("chapter", "Chapter title page")))[tab]),
                               fill=th.C["text.muted"], font=shell.ui(9), width=W - 10)

    def _design_chosen(self, key):
        """Book Structure: Automatic or Designed for the title page / contents page."""
        v = self.__dict__.get("design_vars", {}).get(key)
        if v is None:
            return
        want = v.get() == "designed"
        if self.book is None:
            v.set("auto")
            messagebox.showinfo("Page designer", "Pick a source first (Import Book): the designer shows your book's "
                                                 "own page.")
            return
        des = bf_design.get(self.book, key)
        if want and not des["items"] and not des.get("bg"):
            self._design_rows()
            self.design_page(key)                   # (Done in the designer chooses Designed)
            return
        if bool(des.get("use")) != want:
            d = bf_design.clone(des)
            d["use"] = want
            self.set_design(key, d)

    def _design_choice(self, row, key):
        """Under a Book Structure row: [Automatic] [Designed] [Design the ... page...] and a line about it."""
        f = ttk.Frame(row, style=self.S("Card.TFrame"))
        f.grid(row=2, column=2, columnspan=2, sticky="we", pady=(8, 0))
        v = tk.StringVar(value="auto")
        self.__dict__.setdefault("design_vars", {})[key] = v
        # (2.3.1: the Design... button goes under the two choices when there's no room beside them - it ran off the
        # card in Russian on a 1366 x 768 screen)
        top = ttk.Frame(f, style=self.S("Card.TFrame"))
        top.grid(row=0, column=0, columnspan=4, sticky="we")
        radios = tuple(ttk.Radiobutton(top, text=label, value=val, variable=v, style=self.S("Card.TRadiobutton"),
                                       command=lambda k=key: self._design_chosen(k))
                       for val, label in (("auto", "Automatic"), ("designed", "Designed")))
        btn = ttk.Button(top, text=self.DESIGN_NAMES[key], style=self.S("TButton"),
                         image=shell.icon("edit", int(14 * shell.scaling(self)), th.C["text.muted"]), compound="left",
                         command=lambda k=key: self.design_page(k))
        shell.flow(top, [radios, btn], gap=14, row_gap=int(6 * shell.scaling(self)))
        # (2.3.1) the line starts narrow and then takes the row's width: unwrapped, a longer sentence (Spanish,
        # Portuguese, Russian, Vietnamese, Punjabi) made the row wider than the card - the line ran off it and the
        # Design... button was cut off
        f.columnconfigure(3, weight=1)
        note = ttk.Label(f, style=self.S("CardHint.TLabel"), justify="left",
                         wraplength=int(300 * shell.scaling(self)))
        note.grid(row=1, column=0, columnspan=4, sticky="we", pady=(4, 0))
        self.wrap_to_width(note)
        self.__dict__.setdefault("design_notes", {})[key] = note

    def _design_rows(self):
        book = self.book
        self._page_design_rows()                   # (2.5.0)
        for key, v in self.__dict__.get("design_vars", {}).items():
            des = bf_design.in_use(book, key) if book is not None else None
            v.set("designed" if des is not None else "auto")
            kept = book is not None and bool((getattr(book, "designs", None) or {}).get(key, {}).get("items"))
            if des is not None:
                text = T("Designed: printed as you laid it out in the designer. The settings for this page don't "
                         "apply to it.") if key == "title" else T(
                    "Designed: printed as you laid it out in the designer. Edit contents and the contents title "
                    "case still change its entries.")
            elif kept:
                text = T("Automatic. Your design is kept: choose Designed to print it.")
            else:
                text = T("Automatic: made from the settings. Designed: lay the page out yourself - text, pictures "
                         "and lines anywhere, or one picture over the whole page.")
            note = self.__dict__.get("design_notes", {}).get(key)
            try:
                note.configure(text=text)
            except (AttributeError, tk.TclError):
                pass

    def customize_colors(self, role=None):
        """The Customize colours window (one at a time)."""
        cw = self.colors_win
        if cw is not None and cw.alive():
            cw.win.deiconify()
            cw.win.lift()
            if role:
                cw.select(role)
            return cw
        self.colors_win = bf_ui_colors.ColorWindow(self, role or "app_bg")
        return self.colors_win

    def set_ui_language(self, code):
        """Show BookForge in another interface language (BF-002): saved as a preference (never in settings or
        projects) and the window is rebuilt at once, keeping everything entered - the book isn't read again."""
        if self.busy:
            messagebox.showinfo("Interface language", "Wait until the preview or the printing files are made, "
                                                      "then choose the language again.")
            return False
        try:
            bf_i18n.save_pref(app_dir(), code)
        except OSError:
            pass
        bf_i18n.set_language(code)
        self._rebuild(dark=self.dark, keep_status=False)
        # (2.3.1) the window's title in the new language too (it stayed in the language BookForge started in)
        self.title(f"{APP_NAME} {APP_VERSION} (build {BUILD_DATE}) \u2014 one-click book maker by {APP_AUTHOR}")
        return True

    def _rebuild(self, dark, keep_status=True):
        """Rebuild the whole window (dark / light, interface language), keeping everything the user has entered."""
        if self.busy:
            return
        pw = getattr(self, "preview_win", None)
        kept_preview = pw.hand_over() if pw is not None and pw.alive() else None    # (3.0) it opens again below
        self._close_placement()
        self._commit_editor()
        kept_undo = self.editor.undo_kept() if getattr(self, "editor", None) is not None else None     # (3.0)
        editing = getattr(getattr(self, "editor", None), "cur_obj", None)
        editing_sec = getattr(getattr(self, "editor", None), "sec", None)
        state = self.collect()
        state["dark_mode"] = bool(dark)     # (UI Phase 1) the new theme is kept and saved, not the one collected above
        tab = self.shelf.current
        home = getattr(self, "_home_shown", False)
        status, status_kind = str(self.status.cget("text")), self.__dict__.get("_status_kind", "info")
        sel = self._sel()
        self.dark = dark
        self.var("dark_mode").set(self.dark)
        bf_ui_exp_looks.fit_scale(self)
        th.set_mode(self.dark, self._theme_colors())
        cw = self.colors_win if self.colors_win is not None and self.colors_win.alive() else None
        dw = self.design_win if self.__dict__.get("design_win") is not None and self.design_win.alive() else None
        keep = {x.win for x in (cw, dw) if x is not None}
        for w in list(self.children.values()):
            if w not in keep:                 # (the Customize colours window and the page designer stay open)
                w.destroy()
        # (the old window's text boxes are gone: with the back-cover text formatted in Book Editor, the steps made before "Print & Export"
        # wrote it into the old box, and the new window stopped half made, with two of its seven steps)
        self.texts, self.matter_notes, self.matter_states = {}, {}, {}
        self._drop_old_window()
        th.apply(self)
        self.font_combos = []
        self._menu()
        self._ui()
        bf_i18n.translate_tree(self)
        self.apply(state)
        self._mode_changed()
        self.refresh_fonts()
        if self.book:
            self.fill_list()
            for i in sel:
                if self.ctree.exists(str(i)):
                    self.ctree.selection_add(str(i))
        self.editor.cur_obj, self.editor.sec = editing, editing_sec
        self.editor.kept_undo = kept_undo   # (3.0) Undo goes on where it was when that chapter shows again
        self.sync_matter_ui()
        self.shelf.select(tab)
        if home:
            self.show_home()
        if keep_status:                     # (a message in the old language isn't kept when the language changes)
            self._say(status, status_kind)
        if self.__dict__.get("_walk_on"):   # (an open walkthrough stays open, at its stage, in the new look)
            self.after_idle(lambda: self._walk_go(self._walk_stage(), navigate=False))
        self._warm_pages_soon()             # (2.2.0: the new pages made ready in the background again)
        try:
            self.save_settings(os.path.join(app_dir(), "settings.json"))
        except Exception:
            pass
        if cw is not None and cw.alive():
            cw.refresh()                    # (in the new colours)
        if dw is not None and dw.alive():
            dw.refresh()                    # (the design being made is kept)
        if kept_preview is not None:        # (3.0) the preview opens again, at the page it showed
            self.preview_win = PreviewWindow(self, kept_preview["result"])
            self.preview_win.take_over(kept_preview)
            self._check_preview_current()

    @staticmethod
    def _drop_old_window():
        """(3.0) The window made before is gone: let go of its variables now, here. Tk's variables tell the window
        they are gone, and that is only quick from the window's own thread; left for later, they were let go while
        the next preview was being made (in its own thread), which held the preview up."""
        import gc
        gc.collect()

    # ------------------------------------------------------------ settings & storage
    def _open_folder(self, path):
        os.makedirs(path, exist_ok=True)
        try:
            os.startfile(path)
        except Exception:
            try:
                if sys.platform == "darwin":
                    subprocess.Popen(["open", path])
                else:
                    subprocess.Popen(["xdg-open", path])
            except Exception:
                messagebox.showinfo("Folder", path)

    # ------------------------------------------------------------ updates
    def _update_label(self, short=None):
        if short is None:
            short = getattr(self, "_head_level", 0) >= 3
        info = getattr(self, "update_info", None)
        if short:
            return "\u2605" if info else "\u21BB"
        return f"\u2605  Update: {info['version']}" if info else "\u21BB  Check for updates"

    def _save_quietly(self):
        try:
            self.save_settings(os.path.join(app_dir(), "settings.json"))
        except Exception:
            pass

    def _startup_update_check(self):
        """Quietly ask GitHub for the newest release; only a newer version is shown (on the header button)."""
        def work():
            try:
                newer, info = bf_update.check(APP_VERSION)
                self.q.put(("update", newer, info))
            except Exception:
                pass                                   # offline, rate-limited... - say nothing at startup
        threading.Thread(target=work, daemon=True).start()

    def check_updates_window(self):
        w = tk.Toplevel(self)
        w.title("Check for updates")
        w.configure(background=th.CARD)
        w.transient(self)
        w.geometry("640x460")
        w.minsize(480, 300)
        S = lambda n: f"src.{n}"                                      # noqa: E731
        fr = ttk.Frame(w, padding=16, style=S("Card.TFrame"))
        fr.pack(fill="both", expand=True)
        fr.columnconfigure(0, weight=1)
        fr.rowconfigure(2, weight=1)
        title = ttk.Label(fr, text="Checking GitHub for the newest BookForge...", style=S("Card.TLabel"),
                          font=th.semi(12))
        title.grid(row=0, column=0, sticky="w")
        sub = ttk.Label(fr, text=f"You have BookForge {APP_VERSION}.", style=S("CardHint.TLabel"),
                        wraplength=580, justify="left")
        sub.grid(row=1, column=0, sticky="w", pady=(4, 8))
        box = ttk.Frame(fr, style=S("Card.TFrame"))
        box.grid(row=2, column=0, sticky="nsew")
        notes = tk.Text(box, wrap="word", height=10, padx=10, pady=8, font=(th.UI, 10))
        th.style_text(notes, "src")
        vs = ttk.Scrollbar(box, command=notes.yview)
        notes.configure(yscrollcommand=vs.set, state="disabled")
        notes.pack(side="left", fill="both", expand=True)
        vs.pack(side="right", fill="y")
        bot = ttk.Frame(fr, style=S("Card.TFrame"))
        bot.grid(row=3, column=0, sticky="e", pady=(10, 0))
        link = {"url": bf_update.RELEASES_PAGE}
        open_btn = ttk.Button(bot, text="Open the releases page", style=S("TButton"),
                              command=lambda: self._open_link(link["url"]))
        open_btn.pack(side="left", padx=3)
        ttk.Button(bot, text="Close", style=S("TButton"), command=w.destroy).pack(side="left", padx=3)
        w.bind("<Escape>", lambda e: w.destroy())
        res = {}

        def work():
            try:
                res["ok"] = bf_update.check(APP_VERSION)
            except bf_update.UpdateError as e:
                res["err"] = str(e)
            except Exception as e:                      # never let the check break the app
                res["err"] = f"The check didn't work ({type(e).__name__})."

        def show(text):
            notes.configure(state="normal")
            notes.delete("1.0", "end")
            notes.insert("1.0", text)
            notes.configure(state="disabled")

        def done():
            try:
                if not w.winfo_exists():
                    return
            except tk.TclError:
                return
            if "ok" not in res and "err" not in res:
                w.after(150, done)
                return
            if "err" in res:
                title.configure(text="Couldn't check for updates")
                sub.configure(text=f"You have BookForge {APP_VERSION}. " + res["err"])
                show(T("You can also look for new versions on the releases page:") + "\n" + bf_update.RELEASES_PAGE)
                return
            newer, info = res["ok"]
            link["url"] = info["url"]
            when = f" (published {info['date']})" if info.get("date") else ""
            if newer:
                self.update_info = info
                self.update_btn.configure(text=self._update_label())
                title.configure(text=f"BookForge {info['version']} is available")
                sub.configure(text=f"You have {APP_VERSION}. The new version{when} can be downloaded from its "
                                   "release page. BookForge doesn't download or install anything itself.")
                open_btn.configure(text="Open the download page")
            else:
                title.configure(text="BookForge is up to date")
                sub.configure(text=f"You have {APP_VERSION}; the newest published release is "
                                   f"{info['version']}{when}.")
            show(T(f"What's new in {info['name']}:") + "\n\n" + (bf_update.plain_notes(info["notes"]) or T("(no notes)")))
        threading.Thread(target=work, daemon=True).start()
        w.after(150, done)

    def _open_link(self, url):
        import webbrowser
        if url.startswith("https://github.com/"):
            try:
                webbrowser.open(url)
            except Exception:
                messagebox.showinfo("Open link", url)

    def _dialog_head(self, w, title, sub, paper=False):
        """(UI Phase 10) The heading of a smaller window, as the other windows have one: its name and a line.
        paper: the window has the page colour (not the card colour)."""
        s = shell.scaling(self)
        # (2.4.0) Escape closes it, the same way as its close button (its own close handling, if it has one)
        if not w.bind("<Escape>"):
            w.bind("<Escape>", lambda e, w=w: self._close_dialog(w))
        hd = ttk.Frame(w, padding=(int(16 * s), int(14 * s), int(16 * s), 0),
                       style=self.S("Page.TFrame") if paper else self.S("Card.TFrame"))
        hd.pack(side="top", fill="x")
        hd.columnconfigure(0, weight=1)
        ttk.Label(hd, text=T(title), style="Stage.Title.TLabel" if paper else "Dialog.Title.TLabel").grid(
            row=0, column=0, sticky="w")
        sl = ttk.Label(hd, text=T(sub), style="Stage.Sub.TLabel" if paper else "Dialog.Sub.TLabel", justify="left")
        sl.grid(row=1, column=0, sticky="we", pady=(int(2 * s), int(4 * s)))
        self.wrap_to_width(sl)
        return hd

    def _scroll_body(self, w, bg):
        """(2.2.0) The body of a smaller window that scrolls when the screen is too low for all of it (a laptop
        screen, Windows display scaling): put the window's contents in .inner, then call _fit_dialog."""
        sc = shell.ScrollColumn(w, bg=bg)
        sc.pack(fill="both", expand=True)
        return sc

    def _fit_dialog(self, w, sc):
        """(2.2.0) Size a window made with _scroll_body: as big as its contents, never taller than the screen,
        and placed where all of it shows."""
        try:
            sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
            w.update_idletasks()
            iw, ih = sc.inner.winfo_reqwidth(), sc.inner.winfo_reqheight()
            sc.canvas.configure(width=iw, height=ih)
            w.update_idletasks()
            over = w.winfo_reqheight() - (sh - 80)
            if over > 0:
                sc.canvas.configure(height=max(int(150 * shell.scaling(self)), ih - over))
                w.update_idletasks()
            ww, hh = min(w.winfo_reqwidth(), sw - 16), min(w.winfo_reqheight(), sh - 80)
            x = max(0, min(self.winfo_rootx() + 60, sw - ww - 8))
            y = max(0, min(self.winfo_rooty() + 40, sh - hh - 60))
            w.geometry(f"+{x}+{y}")
        except tk.TclError:
            pass

    @staticmethod
    def _close_dialog(w):
        """Close a smaller window as its title bar's close button does."""
        try:
            cmd = w.protocol("WM_DELETE_WINDOW")
            if cmd:
                w.tk.call(cmd)
            else:
                w.destroy()
        except tk.TclError:
            pass

    def settings_window(self):
        w = tk.Toplevel(self)
        w.title(T("Settings & storage"))
        w.configure(background=th.CARD)
        w.transient(self)
        self._dialog_head(w, "Settings & storage", "The interface language, light or dark, where BookForge keeps its "
                                                   "own files and your fonts, and the update check.")
        sc = self._scroll_body(w, th.CARD)     # (2.2.0: scrolls when the screen is too low for all of it)
        lf = ttk.Frame(sc.inner, padding=(16, 16, 16, 0), style=self.S("Card.TFrame"))
        lf.pack(fill="x")
        lf.columnconfigure(1, weight=1)
        ttk.Label(lf, text="Interface language", style=self.S("Card.TLabel"), font=th.semi(11)).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        names = [f"{n}" + ("" if c == "en" else f"  ({c})") for c, n, _m in bf_i18n.UI_LANGUAGES]
        codes = [c for c, _n, _m in bf_i18n.UI_LANGUAGES]
        lv = tk.StringVar(value=names[codes.index(bf_i18n.language())])
        lc = ttk.Combobox(lf, textvariable=lv, values=names, state="readonly", width=30, style=self.S("TCombobox"))
        lc.grid(row=1, column=0, sticky="w")
        done, total = bf_i18n.coverage(bf_i18n.language())
        status = ttk.Label(lf, style=self.S("CardHint.TLabel"), wraplength=560, justify="left",
                           text=("BookForge's own language." if bf_i18n.language() == "en" else
                                 T("Machine-drafted translation - it needs checking by a native speaker.") +
                                 f"  {done} / {total}"))
        status.grid(row=2, column=0, columnspan=2, sticky="w", pady=(2, 0))
        ttk.Label(lf, text="Changes BookForge's own menus and controls, not your book (its language is chosen on the "
                           "Chapters & Contents step). Saved for next time; projects and presets never change it. Texts not "
                           "translated yet are shown in English.",
                  style=self.S("CardHint.TLabel"), wraplength=560, justify="left").grid(
            row=3, column=0, columnspan=2, sticky="w")

        def chosen(_e=None):
            code = codes[names.index(lv.get())]
            if code != bf_i18n.language():
                w.destroy()
                self.set_ui_language(code)
        lc.bind("<<ComboboxSelected>>", chosen)
        fr = ttk.Frame(sc.inner, padding=16, style=self.S("Card.TFrame"))
        fr.pack(fill="both", expand=True)
        fr.columnconfigure(1, weight=1)

        def head(r, text):
            ttk.Label(fr, text=text, style=self.S("Card.TLabel"), font=th.semi(11)).grid(
                row=r, column=0, columnspan=3, sticky="w", pady=(12 if r else 0, 4))

        def hint(r, text):
            ttk.Label(fr, text=text, style=self.S("CardHint.TLabel"), wraplength=560, justify="left").grid(
                row=r, column=0, columnspan=3, sticky="w")

        # (3.0) the layout: swap whenever you like
        lo = ttk.Frame(sc.inner, padding=(16, 16, 16, 0), style=self.S("Card.TFrame"))
        lo.pack(fill="x", before=fr)
        ttk.Label(lo, text="Layout", style=self.S("Card.TLabel"), font=th.semi(11)).grid(row=0, column=0, columnspan=2,
                                                                                         sticky="w", pady=(0, 4))
        lay_var = tk.StringVar(value=bf_ui_exp.layout(self))

        def layout_chosen():
            name = lay_var.get()
            if name == bf_ui_exp.layout(self):
                return
            if self.busy:                           # (Settings stays open and says why nothing changed)
                bf_ui_exp.set_layout(self, name, parent=w)
                lay_var.set(bf_ui_exp.layout(self))
                return
            w.destroy()
            if bf_ui_exp.set_layout(self, name):
                self.after_idle(self.settings_window)
        for i, (code, name) in enumerate(bf_ui_exp.LAYOUTS):
            ttk.Radiobutton(lo, text=name, value=code, variable=lay_var, style=self.S("Card.TRadiobutton"),
                            command=layout_chosen).grid(row=1, column=i, sticky="w", padx=(0, 14))
        ttk.Label(lo, text="The Experimental layout is new and still being tried out. Both use the same books, settings and "
                           "projects, and you can swap at any time without restarting.", style=self.S("CardHint.TLabel"),
                  wraplength=560, justify="left").grid(row=2, column=0, columnspan=2, sticky="w", pady=(2, 0))
        if self.__dict__.get("_exp"):                 # (3.0) what only the Experimental layout has
            bf_ui_exp.settings(self, w, lo)
        head(0, "Appearance")
        apf = ttk.Frame(fr, style=self.S("Card.TFrame"))
        apf.grid(row=1, column=0, columnspan=3, sticky="we")
        ap_var = tk.StringVar(value=self.appearance()["mode"])

        def appearance_chosen():
            mode = ap_var.get()
            if mode == self.appearance()["mode"]:
                return
            if self.busy:               # (2.2.0) Settings stays open and says why nothing changed
                self.set_appearance(mode, parent=w)
                ap_var.set(self.appearance()["mode"])
                return
            w.destroy()
            if self.set_appearance(mode):
                self.after_idle(self.settings_window)
                if mode == "custom":
                    self.after_idle(self.customize_colors)
        for col, (mode, label) in enumerate((("dark", "Dark mode"), ("light", "Light mode"), ("custom", "Custom colours"))):
            ttk.Radiobutton(apf, text=label, value=mode, variable=ap_var, style=self.S("Card.TRadiobutton"),
                            command=appearance_chosen).grid(row=0, column=col, sticky="w", padx=(0, 14))
        ttk.Button(apf, text="Customize colours...", style=self.S("TButton"),
                   command=lambda: (w.destroy(), self.customize_colors())).grid(row=0, column=3, sticky="w",
                                                                              padx=(6, 0))
        ttk.Label(apf, text="Dark mode and Light mode are BookForge's own colours. Custom colours are your own: "
                            "choose them with Customize colours... (one set built on dark, one on light).",
                  style=self.S("CardHint.TLabel"), wraplength=560, justify="left").grid(
            row=1, column=0, columnspan=4, sticky="w", pady=(4, 0))

        head(2, "Where BookForge keeps its own files")
        ad = app_dir()
        ttk.Entry(fr, width=60, style=self.S("TEntry")).grid(row=3, column=0, columnspan=2, sticky="we")
        fr.grid_slaves(row=3, column=0)[0].insert(0, ad)
        ttk.Button(fr, text="Open", style=self.S("TButton"), command=lambda: self._open_folder(ad)).grid(
            row=3, column=2, padx=(6, 0))
        hint(4, "Your remembered settings (settings.json), the font list cache, fonts prepared for printing "
                "(fontcache) and the last error report. Deleting this folder is safe: BookForge starts fresh "
                "with default settings.")

        def clear(what):
            if not messagebox.askyesno("Clear", f"Delete BookForge's {what}?", parent=w):
                return
            import shutil
            if what == "remembered settings":
                try:
                    os.remove(os.path.join(ad, "settings.json"))
                except OSError:
                    pass
                self._no_save = True
            else:
                shutil.rmtree(os.path.join(ad, "fontcache"), ignore_errors=True)
                try:
                    os.remove(os.path.join(ad, "font_cache.json"))
                except OSError:
                    pass
            messagebox.showinfo("Clear", f"Done. The {what} were deleted.", parent=w)
        b = ttk.Frame(fr, style=self.S("Card.TFrame"))
        b.grid(row=5, column=0, columnspan=3, sticky="w", pady=(4, 0))
        ttk.Button(b, text="Clear remembered settings", style=self.S("TButton"),
                   command=lambda: clear("remembered settings")).pack(side="left")
        ttk.Button(b, text="Clear prepared fonts", style=self.S("TButton"),
                   command=lambda: clear("prepared fonts")).pack(side="left", padx=6)

        head(6, "Your fonts folder")
        fv = tk.StringVar(value=self.var("fonts_dir").get() or bf_fonts.default_user_fonts_dir())
        ttk.Entry(fr, textvariable=fv, width=60, style=self.S("TEntry")).grid(row=7, column=0, columnspan=2,
                                                                             sticky="we")

        def choose():
            p = filedialog.askdirectory(parent=w, title="Choose a folder for your fonts",
                                        initialdir=fv.get() if os.path.isdir(fv.get()) else os.path.expanduser("~"))
            if p:
                fv.set(p)
                self.var("fonts_dir").set(p)
                bf_fonts.set_user_fonts_dir(p)
                threading.Thread(target=lambda: self.q.put(("fonts", bf_fonts.scan_installed(force=True))),
                                 daemon=True).start()
        ttk.Button(fr, text="Change...", style=self.S("TButton"), command=choose).grid(row=7, column=2, padx=(6, 0))
        ttk.Button(fr, text="Open fonts folder", style=self.S("TButton"),
                   command=lambda: self._open_folder(fv.get())).grid(row=8, column=0, sticky="w", pady=(4, 0))
        hint(9, "Put any .ttf / .otf / .ttc font files in this folder and they appear in every font list "
                "(after restarting BookForge, or after choosing the folder here). Fonts installed in Windows "
                "work too, and \"My fonts...\" on the Page Design step builds a family from any font files.")

        head(10, "Fonts")
        counts = ttk.Label(fr, style=self.S("CardHint.TLabel"), wraplength=560, justify="left")
        counts.grid(row=11, column=0, columnspan=3, sticky="w")

        def show_counts():
            inst = bf_fonts._FAMILIES
            counts.configure(text=f"Included with BookForge (SIL Open Font License 1.1, licences ship with the "
                                  f"program): {len(bf_fonts.included_families())} families.   Installed on this PC "
                                  f"or in your fonts folder: " +
                                  (f"{len(inst)} families." if inst is not None else "still looking..."))
        show_counts()

        def rescan():
            counts.configure(text="Looking for fonts...")

            def work():
                self.q.put(("fonts", bf_fonts.scan_installed(force=True)))
            threading.Thread(target=work, daemon=True).start()
            w.after(1500, show_counts)

        def report():
            r = tk.Toplevel(w)
            r.title("Font report")
            txt = tk.Text(r, wrap="word", width=100, height=22, font=(th.MONO, 9), padx=10, pady=8)
            th.style_text(txt, self.k)
            txt.pack(fill="both", expand=True)
            txt.insert("1.0", f"{APP_NAME} {APP_VERSION} (build {BUILD_DATE})\n" + bf_fonts.font_report())
        b2 = ttk.Frame(fr, style=self.S("Card.TFrame"))
        b2.grid(row=12, column=0, columnspan=3, sticky="w", pady=(4, 0))
        ttk.Button(b2, text="Rescan fonts", style=self.S("TButton"), command=rescan).pack(side="left")
        ttk.Button(b2, text="Font report...", style=self.S("TButton"), command=report).pack(side="left", padx=6)
        ttk.Button(b2, text="Fonts & licences...", style=self.S("TButton"), command=self.licences_window).pack(
            side="left")
        head(14, "Updates")
        ttk.Checkbutton(fr, text="Check for a new version when BookForge starts", variable=self.var("check_updates"),
                        style=self.S("Card.TCheckbutton"), command=self._save_quietly).grid(
            row=15, column=0, columnspan=2, sticky="w")
        ttk.Button(fr, text="Check now...", style=self.S("TButton"), command=self.check_updates_window).grid(
            row=15, column=2, padx=(6, 0))
        hint(16, "BookForge only asks GitHub for the newest version number and its notes. Nothing is downloaded "
                 "or installed - if there is a new version, you get a link to its download page.")
        ttk.Button(fr, text="Close", style=self.S("TButton"), command=w.destroy).grid(row=17, column=2, sticky="e",
                                                                                     pady=(14, 0))
        bf_i18n.translate_tree(w)
        self._fit_dialog(w, sc)

    def licences_window(self):
        w = tk.Toplevel(self)
        w.title("Fonts & licences")
        w.geometry("860x600")
        w.configure(background=th.PAPER)
        w.transient(self)
        self._dialog_head(w, "Fonts & licences", "The fonts that come with BookForge and their licences.", paper=True)
        left = ttk.Frame(w, padding=10, style="Paper.TFrame")
        left.pack(side="left", fill="y")
        ttk.Label(left, text="Included fonts", style="Paper.TLabel", font=th.semi(11)).pack(anchor="w")
        lb = tk.Listbox(left, width=24, font=(th.UI, 10), activestyle="none", exportselection=False)
        th.style_text(lb, self.k)
        lb.pack(fill="y", expand=True, pady=6)
        names = bf_fonts.included_families()
        for n in names:
            lb.insert("end", n)
        lb.insert("end", T("\u2014 not included \u2014"))
        txt = tk.Text(w, wrap="word", font=(th.MONO, 9), padx=12, pady=10)
        th.style_text(txt, self.k)
        txt.pack(side="left", fill="both", expand=True, padx=(0, 10), pady=10)

        def show(_e=None):
            sel = lb.curselection()
            txt.configure(state="normal")
            txt.delete("1.0", "end")
            if sel and sel[0] < len(names):
                n = names[sel[0]]
                lic = bf_fonts.licence_text(n)
                folder = bf_fonts.INCLUDED[n][0]
                txt.insert("end", f"{n}  -  fonts/{folder}/OFL.txt\n\n")
                txt.insert("end", lic if lic else T("Licence file missing from this copy of BookForge."))
            else:                               # (a text box, which isn't translated by itself - BF-002)
                txt.insert("end", T("These fonts are commercial or come with Windows / Microsoft Office, so they "
                                    "can't be shipped with BookForge:") + "\n\n  " + "\n  ".join(bf_fonts.NOT_INCLUDED) +
                           "\n\n" + T("If they are installed on your PC (or put in your fonts folder) they appear in "
                                       "the font lists automatically."))
            txt.configure(state="disabled")
        lb.bind("<<ListboxSelect>>", show)
        lb.selection_set(0)
        show()

    def about_window(self):
        w = tk.Toplevel(self)
        w.title(f"About {APP_NAME}")
        w.configure(background=th.CARD)
        w.transient(self)
        fr = ttk.Frame(w, padding=18, style=self.S("Card.TFrame"))
        fr.pack(fill="both", expand=True)
        ttk.Label(fr, text=f"{APP_NAME} {APP_VERSION}  (build {BUILD_DATE})", style=self.S("Card.TLabel"),
                  font=(th.DISPLAY, 15, "bold")).pack(anchor="w")
        ttk.Label(fr, text=f"Made by {APP_AUTHOR}.  Free and open source (MIT License).\n\n"
                           "Turns EPUBs, text and Word files into print-ready books with page numbers, contents, "
                           "imposition and covers.\n\n"
                           f"Includes {len(bf_fonts.included_families())} font families licensed under the SIL "
                           "Open Font License 1.1 (original files from Google Fonts). Each font's licence ships "
                           "with the program.\n\nBookForge's own files are kept in:\n" + app_dir(),
                  style=self.S("Card.TLabel"), wraplength=460, justify="left").pack(anchor="w", pady=(8, 12))
        b = ttk.Frame(fr, style=self.S("Card.TFrame"))
        b.pack(fill="x")
        ttk.Button(b, text="Fonts & licences...", style=self.S("TButton"), command=self.licences_window).pack(side="left")
        ttk.Button(b, text="Open that folder", style=self.S("TButton"),
                   command=lambda: self._open_folder(app_dir())).pack(side="left", padx=6)
        ttk.Button(b, text="Close", style=self.S("TButton"), command=w.destroy).pack(side="right")

    def new_book(self):
        """Clear everything that belongs to the current book; keep layout, fonts and output settings."""
        if self.busy:
            return
        self._commit_editor()
        if (self.edited or (self.unsaved and self.book is not None)) and not messagebox.askyesno(
                "New book", "Start a new book? Your changes to the current book (chapters, text, front and back "
                            "pages) will be lost if you haven't saved them as a project."):
            return
        self._forge_quiet = True                   # (2.5.0: BookForge clears them, not you)
        try:
            for k in BOOK_KEYS:
                if k in self.texts:
                    was = str(self.texts[k].cget("state"))
                    self.texts[k].configure(state="normal")
                    self.texts[k].delete("1.0", "end")
                    self.texts[k].configure(state=was)
                else:
                    self.var(k).set("")
        finally:
            self._forge_quiet = False
        self.forge_yours -= set(BOOK_KEYS)
        self.book, self.book_sig, self.edited, self.autofilled = None, None, False, {}
        self.unsaved = False
        self._built_state = None
        self.project_path, self.exact, self._last_pages = None, None, 0
        self.sync_matter_ui()
        self._book_switched("New book: there is nothing to preview yet. Pick a source, then click "
                            "Update preview.", update=False)
        self.editor.reset()
        self.ctree.delete(*self.ctree.get_children())
        self.show_preview()
        self.chap_summary.configure(text="No chapters yet - pick a source on the Import Book step.")
        self.chap_count_tag.set_text("0")
        self._refresh_toc_state()
        self.var("source_mode").set("file")
        self._mode_changed()
        self.shelf.select(0)
        self._say("New book. Pick a source, check the chapters, then click Preview book.")

    def on_close(self):
        if self.book is not None and not getattr(self, "_closing", False) and not self._commit_editor():
            return                       # typing not yet in the book couldn't be applied: stay with it
        if getattr(self, "unsaved", False) and self.book is not None and not getattr(self, "_closing", False):
            ans = messagebox.askyesnocancel(
                "Save your edits?", "You've edited this book. Save your edits as a BookForge project before closing?\n\n"
                                    "Yes = save   No = close without saving   Cancel = keep working")
            if ans is None or (ans and not self.save_project_dialog()):
                return
        if getattr(self, "preview_win", None) is not None:
            self.preview_win.close()
        self._close_placement()
        try:
            if not getattr(self, "_no_save", False):
                self.save_settings(os.path.join(app_dir(), "settings.json"))
        except Exception:
            pass
        self._remember_window()
        try:
            self.after_cancel(self._poll_id)
        except Exception:
            pass
        self.destroy()

    # ------------------------------------------------------------ actions
    def _mode_changed(self):
        paste = self.var("source_mode").get() == "paste"
        self.src_entry.configure(state="disabled" if paste else "normal")
        self.src_btn.configure(state="disabled" if paste else "normal")
        self.texts["paste_text"].configure(state="normal" if paste else "disabled",
                                           background=th.C["bg.input"] if paste else th.P["FIELD_OFF"])
        fv, pv = getattr(self, "src_file_view", None), getattr(self, "src_paste_view", None)
        if fv is not None:                  # (UI Phase 3) the Browse area or the paste box, in one place
            (fv.grid_remove if paste else fv.grid)()
            (pv.grid if paste else pv.grid_remove)()
        self._panels_soon()

    def refresh_fonts(self, installed=None):
        names = bf_fonts.list_families(self.custom_fonts, installed=False)
        inst = installed if installed is not None else (bf_fonts._FAMILIES or {})
        n_inc = len(bf_fonts.included_families())
        try:
            if n_inc == 0:
                self.font_count.configure(text="No included fonts were found in this copy of BookForge - see "
                                               "Settings & storage > Font report.", foreground=th.C["state.error"])
            else:
                scanned = installed is not None or bf_fonts._FAMILIES is not None
                self.font_count.configure(
                    text=f"{n_inc} fonts included with BookForge + " +
                         (f"{len(inst)} installed on this PC" if scanned else "looking for installed fonts..."),
                    foreground=th.MUTED)
        except (AttributeError, tk.TclError):
            pass
        seen = set(names)
        names += sorted((f for f in inst if f not in seen), key=str.lower)
        self.fonts = names
        display = [n for n in bf_fonts.included_families() if bf_fonts.INCLUDED[n][3] == "display"]
        for cb, role in self.font_combos:
            extra = {"body": [], "head": [SAME_BODY] + display, "drop": [SAME_HEAD, SAME_BODY] + display,
                     "fallback": [], "tocbody": [SAME_BODY], "tocnum": [TOC_SAME_ENTRIES],
                     "tochead": [SAME_HEAD, SAME_BODY]}[role]
            vals = extra + [n for n in names if n not in extra]
            if getattr(cb, "_bf_choices", None) is not None:
                cb._bf_choices.set_values(vals)       # (shown in the interface language, BF-002)
            else:
                cb.configure(values=vals)
        if getattr(self, "editor", None) is not None:
            self.editor.update_fonts(names)

    def _add_fallback_font(self, _e=None):
        name = self.fb_pick.get()
        have = [w.strip() for w in re.split(r"[,;\n]+", self.var("fallback_fonts").get()) if w.strip()]
        if name and name != "Add a font..." and name not in have:
            self.var("fallback_fonts").set(", ".join(have + [name]))
        self.fb_pick.set("Add a font...")

    def add_custom_family(self, entry):
        """Check and add a "My fonts" family. Returns a plain error message, or None when it worked."""
        for k in ("R", "I", "B", "BI"):
            if entry.get(k):
                _fam, _sty, problem = bf_fonts.font_file_info(entry[k])
                if problem:
                    return f"The {dict(R='Regular', I='Italic', B='Bold', BI='Bold Italic')[k]} file can't be used: {problem}."
        try:
            bf_fonts.register_family(entry["name"], {k: (entry[k], 0) for k in ("R", "I", "B", "BI") if entry.get(k)})
        except Exception as e:
            return f"That font can't be used ({type(e).__name__}: {e})."
        self.custom_fonts = [c for c in self.custom_fonts if c["name"] != entry["name"]] + [dict(entry)]
        self.refresh_fonts()
        return None

    def font_manager(self):
        w = tk.Toplevel(self)
        w.title("My fonts")
        w.configure(background=th.CARD)
        w.transient(self)
        w.grab_set()
        self._dialog_head(w, "My fonts", "Font families you make from your own font files, for every font list.")
        fr = ttk.Frame(w, padding=14, style=self.S("Card.TFrame"))
        fr.pack(fill="both", expand=True)
        fr.columnconfigure(1, weight=1)
        ttk.Label(fr, text="Make a font family from any font files (.ttf, .otf, .ttc, .woff). Choose one file and "
                           "BookForge fills in the family's other styles from the same folder. Only Regular is "
                           "required.\nTip: to use Medium weights, pick Medium as Regular and Medium Italic as "
                           "Italic.\n\nIncluded with BookForge (free licence): " +
                           ", ".join(bf_fonts.included_families()) + ".\nCommercial fonts can't be included: " +
                           ", ".join(bf_fonts.NOT_INCLUDED) + " appear in the font lists automatically once "
                           "installed on this PC (several come with Windows or Microsoft Office).",
                  style=self.S("Card.TLabel"), justify="left", wraplength=560).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))
        lb = tk.Listbox(fr, height=5, font=(th.UI, 10), activestyle="none")
        th.style_text(lb, self.k)
        lb.grid(row=1, column=0, columnspan=3, sticky="nsew")
        vals = {k: tk.StringVar() for k in ("name", "R", "I", "B", "BI")}

        def fill():
            lb.delete(0, "end")
            for c in self.custom_fonts:
                n = sum(1 for k in ("R", "I", "B", "BI") if c.get(k))
                lb.insert("end", T(f"{c['name']}   (1 style)") if n == 1 else T(f"{c['name']}   ({n} styles)"))

        def pick(key):
            p = filedialog.askopenfilename(parent=w, title="Choose a font file", filetypes=[
                ("Font files", "*.ttf *.otf *.ttc *.otc *.woff *.woff2"), ("All files", "*.*")])
            if not p:
                return
            fam, sty, problem = bf_fonts.font_file_info(p)
            if problem:
                messagebox.showerror("My fonts", f"That file can't be used: {problem}.", parent=w)
                return
            names = {"R": "Regular", "I": "Italic", "B": "Bold", "BI": "Bold Italic"}
            if sty != key and not messagebox.askyesno(
                    "My fonts", f"This file is the {names.get(sty, sty)} style of \"{fam}\", but you chose it "
                                f"for {names[key]}. Use it for {names[key]} anyway?", parent=w):
                return
            vals[key].set(p)
            if not vals["name"].get().strip():
                vals["name"].set(fam)
            try:                                  # fill in the family's other styles from the same folder
                _f, found = bf_fonts.family_from_file(p)
            except ValueError:
                found = {}
            for k, fp in found.items():
                if k != key and not vals[k].get().strip():
                    vals[k].set(fp)

        def on_select(_e=None):
            sel = lb.curselection()
            if sel:
                c = self.custom_fonts[sel[0]]
                for k in vals:
                    vals[k].set(c.get(k, ""))

        lb.bind("<<ListboxSelect>>", on_select)
        rows = (("name", "Family name"), ("R", "Regular"), ("I", "Italic"), ("B", "Bold"), ("BI", "Bold italic"))
        for r, (key, label) in enumerate(rows, start=2):
            ttk.Label(fr, text=label, style=self.S("Card.TLabel")).grid(row=r, column=0, sticky="w", padx=(0, 8),
                                                                       pady=3)
            ttk.Entry(fr, textvariable=vals[key], width=52, style=self.S("TEntry")).grid(row=r, column=1, sticky="we",
                                                                                       pady=3)
            if key != "name":
                ttk.Button(fr, text="Browse...", command=lambda k=key: pick(k), style=self.S("TButton")).grid(
                    row=r, column=2, padx=(6, 0))

        def save():
            name = vals["name"].get().strip()
            if not name or not vals["R"].get().strip():
                messagebox.showwarning("My fonts", "Give the family a name and choose at least the Regular file.",
                                       parent=w)
                return
            entry = {"name": name}
            for k in ("R", "I", "B", "BI"):
                if vals[k].get().strip():
                    entry[k] = vals[k].get().strip()
            err = self.add_custom_family(entry)
            if err:
                messagebox.showerror("My fonts", err, parent=w)
                return
            fill()

        def remove():
            sel = lb.curselection()
            if sel:
                name = self.custom_fonts[sel[0]]["name"]
                self.custom_fonts.pop(sel[0])
                for key in ("font_family", "heading_font", "dropcap_font"):
                    if self.var(key).get() == name:
                        self.var(key).set(DEFAULTS[key])
                self.refresh_fonts()
                fill()

        bar = ttk.Frame(fr, style=self.S("Card.TFrame"))
        bar.grid(row=8, column=0, columnspan=3, sticky="we", pady=(12, 0))
        ttk.Button(bar, text="Add / update family", command=save, style=self.S("TButton")).pack(side="left")
        ttk.Button(bar, text="Remove selected", command=remove, style=self.S("TButton")).pack(side="left", padx=6)
        ttk.Button(bar, text="Close", command=w.destroy, style=self.S("TButton")).pack(side="right")
        fill()

    def browse_source(self):
        p = filedialog.askopenfilename(title="Choose a book or text file", filetypes=[
            ("Books and text", "*.epub *.pdf *.docx *.txt *.md *.markdown *.html *.htm *.xhtml"),
            ("All files", "*.*")])
        if p:
            self._use_source_file(p)

    def _use_source_file(self, p):
        """A file chosen with Browse... or dropped on the Import Book step: the same steps for both."""
        self.var("source_mode").set("file")
        self.var("source_path").set(p)
        self._mode_changed()
        self.scan()

    # ------------------------------------------------------------ drag and drop (UI Phase 3)
    def _load_dnd(self):
        """Load tkdnd (bundled with tkinterdnd2) into this window. False when it isn't there or can't load on this
        computer: the Import Book step then simply doesn't offer dropping (BOOKFORGE_NO_DND=1 turns it off)."""
        if _dnd is None or os.environ.get("BOOKFORGE_NO_DND"):
            return False
        try:
            _dnd.require(self)
            return True
        except Exception:
            return False

    def _drop_targets(self, *widgets):
        """Let files be dropped on these widgets (and everything inside them)."""
        if not self.dnd:
            return
        for w in widgets:
            try:
                w.drop_target_register("DND_Files")
                w.dnd_bind("<<DropEnter>>", lambda e: self._drop_hover(True) or e.action)
                w.dnd_bind("<<DropLeave>>", lambda e: self._drop_hover(False) or e.action)
                w.dnd_bind("<<Drop>>", self._dropped)
            except (tk.TclError, AttributeError):
                pass

    def _drop_hover(self, on):
        if on != self.__dict__.get("_drop_on", False):
            self._drop_on = on
            self._draw_drop_zone()

    def _dropped(self, event):
        """Files dropped on the Import Book step: the first file is used exactly as Browse... would use it."""
        self._drop_hover(False)
        try:
            paths = [p for p in self.tk.splitlist(event.data) if p]
        except (tk.TclError, AttributeError, TypeError):
            paths = []
        files = [p for p in paths if os.path.isfile(p)]
        if not files:
            self._say(T("Only a file can be dropped here: drop the book's file (EPUB, PDF, Word, TXT, Markdown or "
                        "HTML)."), kind="warn")
            return getattr(event, "action", "copy")
        p = files[0]
        busy = self.busy
        self._use_source_file(p)
        if busy:
            self._say(T("BookForge is busy, so the dropped file wasn't read yet: it is read when you go on, or "
                        "press Re-read source."), kind="warn")
        elif len(paths) > 1:                # (also in the Import summary, after the status line moves on)
            self._drop_note = T(f"Several files were dropped. BookForge makes one book at a time, so it used "
                                f"{os.path.basename(p)}.")
            self._say(self._drop_note, kind="warn")
        return getattr(event, "action", "copy")

    def _ocr_note(self):
        """Under the OCR box: whether Tesseract is installed on this computer (Phase 9)."""
        cmd = bf_ocr.find_tesseract({"ocr_path": self.var("ocr_path").get()})
        if cmd:
            self.ocr_note.configure(text=T("For “Rebuild as an editable book”: Tesseract reads the words of "
                                           "scanned pages. Automatic = the book's language."))
        else:
            self.ocr_note.configure(text=T("Needs Tesseract, a free OCR program, which isn't installed on this "
                                           "computer (see Help for how to install it)."))

    def _pdf_mode_changed(self):
        """Switching how PDFs are used reads a PDF source again (the book is a different kind)."""
        if getattr(self, "_loading_settings", False) or self.busy:
            return
        p = self.var("source_path").get().strip()
        if self.var("source_mode").get() == "file" and p.lower().endswith(".pdf") and os.path.isfile(p) \
                and self.book is not None:
            self.scan()

    # ------------------------------------------------------------ printer paper
    def _sheet_unit(self):
        u = self.var("sheet_unit").get()
        return u if u in UNITS else "in"

    def _paper_changed(self):
        """Paper, unit, custom size or rotation changed (or settings were loaded): show the paper's size."""
        if not hasattr(self, "paper_lbl") or getattr(self, "_paper_batch", False):
            return
        try:
            if not self.paper_lbl.winfo_exists():
                return
        except tk.TclError:
            return
        unit = self._sheet_unit()
        custom = self._custom_paper_sync()
        self.unit_disp.set(bf_impose.UNIT_NAMES[unit])
        self.sheet_unit_lbl.configure(text=bf_impose.UNIT_WORDS[unit])
        if not getattr(self, "_sheet_typing", False):
            # shown from the stored size; while the user types, the boxes are left alone
            self._sheet_typing_skip = True
            try:
                for var, key in ((self.sheet_w_text, "sheet_w"), (self.sheet_h_text, "sheet_h")):
                    try:
                        var.set(bf_impose.fmt_length(bf_impose.to_points(self.var(key).get(), unit), unit, True))
                    except (tk.TclError, ValueError):
                        var.set(self.tk.globalgetvar(str(self.var(key))))
            finally:
                self._sheet_typing_skip = False
            self._sheet_error = ""
            self.sheet_msg.configure(text=SHEET_CUSTOM_HINT if custom else "", foreground="")
        s = {"sheet_size": self.var("sheet_size").get(), "sheet_unit": unit}
        try:
            s.update(sheet_w=self.var("sheet_w").get(), sheet_h=self.var("sheet_h").get())
        except tk.TclError:
            s.update(sheet_w="", sheet_h="")
        try:
            w, h = bf_impose.sheet_points(s)
            unit = s.get("sheet_unit", "in") if s.get("sheet_unit", "in") in bf_impose.UNITS else "in"
            text = T("Printer paper size:") + " " + T(bf_impose.sheet_name(s)) + \
                f" ({bf_impose.fmt_length(w, unit)} \u00d7 {bf_impose.fmt_length(h, unit)} " \
                f"{T(bf_impose.UNIT_WORDS[unit])})"
            if self.var("rotate_paper").get():
                text += "  \u2013 " + T("turned 90\u00b0 when printed")
        except ValueError as e:
            text = f"Printer paper size: {bf_impose.sheet_name(s)} \u2013 {e}"
        self.paper_lbl.configure(text=text)

    def _custom_paper_sync(self):
        """Tick box, custom boxes and Printer paper size agree: the custom size is used only when it is Custom.
        Returns True when it is."""
        name = self.var("sheet_size").get()
        custom = name == "Custom"
        if not custom and name in SHEETS:
            self._last_preset = name                 # where unticking goes back to
        try:
            if bool(self.custom_paper_on.get()) != custom:
                self.custom_paper_on.set(custom)
            for e in self.sheet_entries:
                e.configure(state="normal" if custom else "disabled")
        except (AttributeError, tk.TclError):
            pass
        return custom

    def _custom_paper_toggled(self):
        """'Use a custom printer paper size' ticked: Printer paper size becomes Custom; unticked: back to the paper
        chosen before."""
        on = bool(self.custom_paper_on.get())
        name = self.var("sheet_size").get()
        if on and name != "Custom":
            if name in SHEETS:
                self._last_preset = name
            self.var("sheet_size").set("Custom")
        elif not on and name == "Custom":
            back = getattr(self, "_last_preset", "Letter")
            self.var("sheet_size").set(back if back in SHEETS and back != "Custom" else "Letter")
        self._paper_changed()

    def _paper_unit_chosen(self):
        """A new display unit: show the same physical sizes in it (the custom size is converted, not re-read)."""
        new = next((c for c, n, _w in UNIT_CHOICES if n == self.unit_disp.get()), "in")
        old = self._sheet_unit()
        if new == old:
            return
        self._paper_batch = True
        try:
            for key in ("sheet_w", "sheet_h"):
                try:
                    v = float(self.var(key).get())
                    self.var(key).set(v * UNITS[old] / UNITS[new])      # exact: nothing rounded is stored
                except (tk.TclError, ValueError):
                    pass
            self.var("sheet_unit").set(new)
        finally:
            self._paper_batch = False
        self._paper_changed()

    def _custom_paper_typed(self):
        """Typing in the custom size boxes: keep the last valid size until both numbers are usable."""
        if getattr(self, "_sheet_typing_skip", False):
            return
        if self.var("sheet_size").get() != "Custom":
            return                                   # the boxes are greyed out: nothing typed is used
        unit = self._sheet_unit()
        w, h = self.sheet_w_text.get(), self.sheet_h_text.get()
        try:
            bf_impose.custom_sheet_points(w, h, unit)
        except ValueError as e:
            try:
                last = bf_impose.paper_dims_text(*bf_impose.custom_sheet_points(
                    self.var("sheet_w").get(), self.var("sheet_h").get(), unit), unit)
                keep = f" The last valid custom size ({last}) is kept."
            except (ValueError, tk.TclError):
                keep = ""
            self._sheet_error = f"{e}{keep}"
            self.sheet_msg.configure(text=self._sheet_error, foreground=th.C["state.error"])
            return
        self._sheet_error = ""
        self.sheet_msg.configure(text=SHEET_CUSTOM_HINT, foreground="")
        self._sheet_typing = True
        try:
            self.var("sheet_w").set(bf_impose.parse_length(w))
            self.var("sheet_h").set(bf_impose.parse_length(h))
        finally:
            self._sheet_typing = False

    # ------------------------------------------------------------ cover pictures
    def browse_cover(self, which):
        p = filedialog.askopenfilename(title="Front cover picture" if which == "front" else "Back cover picture",
                                       filetypes=bf_pictures.PICTURE_FILES)
        if not p:
            return
        try:
            data, _name = bf_pictures.read_picture(p)
        except ValueError as e:
            messagebox.showerror("Cover picture", f"That picture can't be used: {e}.")
            return
        if self.book is not None:
            setattr(self.book, f"cover_{which}", data)
        self.var(f"cover_{which}_image").set(p)
        self.unsaved = self.unsaved or self.book is not None

    def clear_cover(self, which):
        self.var(f"cover_{which}_image").set("")
        if self.book is not None:
            setattr(self.book, f"cover_{which}", None)

    def _cover_thumb(self, which):
        lab = getattr(self, "cover_thumbs", {}).get(which)
        if lab is None:
            return
        path = self.var(f"cover_{which}_image").get().strip()
        text, img = "", None
        if path:
            data = None
            if os.path.isfile(path):
                try:
                    with open(path, "rb") as f:
                        data = f.read()
                except OSError:
                    data = None
            elif self.book is not None:
                data = getattr(self.book, f"cover_{which}", None)
                text = N_("  (file not found - using the copy saved in the project)" if data else
                          "  File not found.")
            im = bf_pictures.thumbnail(data, 120, 60) if data else None
            if im is not None:
                try:
                    from PIL import ImageTk
                    img = ImageTk.PhotoImage(im)
                    px = bf_pictures.size(data)
                    text = (f"  {px[0]} x {px[1]} pixels" if px else "") + text
                except Exception:
                    img = None
            elif data:
                text = "  This file isn't a picture BookForge can read."
        lab.configure(image=img or "", text=text, compound="left")
        lab.image = img

    def _embed_cover_art(self):
        """Keep copies of the cover pictures in the book, so a saved project still has them."""
        if self.book is None:
            return
        for which in ("front", "back"):
            path = self.var(f"cover_{which}_image").get().strip()
            if not path:
                setattr(self.book, f"cover_{which}", None)
            elif os.path.isfile(path):
                try:
                    setattr(self.book, f"cover_{which}", bf_pictures.read_picture(path)[0])
                except ValueError:
                    pass

    def browse_out(self):
        p = filedialog.askdirectory(title="Where should books be saved?")
        if p:
            self.var("out_dir").set(p)

    def source_sig(self, s):
        h = hashlib.sha1()
        for k in PARSE_KEYS:
            h.update(repr(s.get(k)).encode())
        if s["source_mode"] == "paste":
            h.update(s.get("paste_text", "").encode("utf-8", "ignore"))
        elif os.path.exists(s.get("source_path", "")):
            h.update(str(os.path.getmtime(s["source_path"])).encode())
        return h.hexdigest()

    def log(self, msg):
        self.q.put(("log", msg))

    STATUS_MARKS = {"info": ("info", "text.faint"), "busy": ("refresh", "accent.primary"),
                    "ok": ("check", "state.success"), "warn": ("warn", "state.warning"), "error": ("x", "state.error")}

    def _say(self, text, kind=None):
        """The footer's status line and its mark: a tick only for something that really finished, a warning or an
        error sign when that's what happened, a working sign while a job runs, otherwise a plain information mark
        (no pretend success)."""
        self.status.configure(text=text)
        self._status_kind = kind or ("busy" if self.busy else "info")
        self._status_mark()

    def _status_mark(self):
        name, tok = self.STATUS_MARKS.get(self._status_kind, self.STATUS_MARKS["info"])
        try:
            self.status_ic.configure(image=shell.icon(name, int(13 * shell.scaling(self)), th.C[tok]))
        except (tk.TclError, AttributeError):
            pass

    def _start(self, label, mode="build"):
        self.busy, self.mode = True, mode
        self.build_btn.configure(state="disabled")
        self.preview_btn.configure(state="disabled")
        self._job_buttons("disabled")
        self._say(label, kind="busy")
        self.prog.configure(style="Build.Horizontal.TProgressbar")
        self.prog.start(12)
        self._cancel.clear()
        self._job = None
        if mode in ("preview", "build"):
            # the status line says what is being done, the page reached and the time so far (_job_status)
            self._job = {"t0": time.monotonic(), "text": label, "detail": "", "shown": ""}
            self.cancel_btn.configure(state="normal", text="Cancel")
            self.cancel_btn.pack(side="left", padx=(0, 10), before=self.preview_btn)

    def _job_buttons(self, state):
        """The buttons that start a preview or the printing files from inside a step (Print & Export's side column):
        greyed out while a job runs, as the footer's are."""
        for b in self.__dict__.get("job_buttons", ()):
            try:
                b.configure(state=state)
            except tk.TclError:
                pass

    def _stop(self, label, kind="info"):
        self.busy = False
        self._job = None
        self.cancel_btn.pack_forget()
        self.build_btn.configure(state="normal")
        self.preview_btn.configure(state="normal")
        self._job_buttons("normal")
        self._say(label, kind)
        self.prog.stop()
        self.prog.configure(style="Idle.Horizontal.TProgressbar")

    def _progress(self):
        """The typesetting thread's Progress: the page reached (status line) and Cancel. It only puts messages on
        the queue - the window itself is changed by poll(), in the window's own thread."""
        self._prog = Progress(report=lambda text: self.q.put(("progress", text)), stop=self._cancel.is_set,
                              on_lock=lambda: self.q.put(("cancel_off",)))
        return self._prog          # (kept: _after_stopping asks it whether the files are being saved already)

    def cancel_job(self):
        """Cancel: the preview / build stops at the next page (or as soon as reading the source has finished)."""
        if not self.busy or self._job is None or self._cancel.is_set():
            return
        self._cancel.set()
        self.cancel_btn.configure(state="disabled", text="Cancelling...")
        self._job.update(text="Cancelling... (BookForge stops at the next page)", detail="")
        self._job_status()

    def _job_status(self):
        """Show what is being made, the page reached and the time so far (called by poll several times a second)."""
        job = self._job
        if job is None:
            return
        secs = int(time.monotonic() - job["t0"])
        text = T(job["text"]) + (f" \u2014 {T(job['detail'])}" if job["detail"] else "") + \
            f"   ({secs // 60}:{secs % 60:02d})"
        if text != job["shown"]:
            job["shown"] = text
            self.status.configure(text=text)

    def scan(self, force=False):
        if self.busy:
            return
        if self.edited and not force and not messagebox.askyesno(
                "Find chapters again?", "Finding the chapters again reads the source again and replaces the "
                                        "book, so these changes will be lost:\n\n" + self.changes_text() +
                                        "\n\nThe source itself is never changed. Continue?"):
            self._show_split()
            return
        # self.edited is cleared only when the source has been read (the "scanned" message): if reading fails,
        # the book and its edits stay, still marked as edited, so nothing replaces them without asking.
        s = self.collect()
        self._import_state, self._scan_notes = None, []      # (the Import summary: this reading's own notes)
        self._drop_note = None
        self._start("Reading the source...", "scan")
        self._panels_soon()
        if s.get("pdf_ocr") and s.get("source_mode") == "file" and str(s.get("source_path", "")).lower().endswith(
                ".pdf"):                                # (OCR can take a while: progress and Cancel - Phase 9)
            self._job = {"t0": time.monotonic(), "text": "Reading the source...", "detail": "", "shown": ""}
            self.cancel_btn.configure(state="normal", text="Cancel")
            self.cancel_btn.pack(side="left", padx=(0, 10), before=self.preview_btn)

        def work():
            bf_ocr.set_hooks(lambda text: self.q.put(("progress", text)), self._cancel.is_set)
            try:
                book = load_book(s, s.get("paste_text", ""), log=self.log)
                self.q.put(("scanned", book, self.source_sig(s)))
            except Cancelled:
                self.q.put(("scan_cancelled",))
            except Exception as e:
                if getattr(e, "ocr_offer", False):      # a scanned PDF, and Tesseract is installed: offer OCR
                    self.q.put(("ocr_offer", str(e)))
                else:
                    self.q.put(("error", str(e), traceback.format_exc()))
        threading.Thread(target=work, daemon=True).start()

    def _page_as_remembered(self):
        """(3.1.0) A new book starts with the settings BookForge remembers from the last one. When the margins among them leave
        only a narrow block of text (and nobody set them for this book), ask once whether to use the standard page instead."""
        if self.__dict__.get("_asked_page") or self.project_path or getattr(self.book, "fixed_pdf", ""):
            return
        try:
            if any(self._raw(k) != self._remembered[k] or k in self.forge_yours for k in bf_forge.MARGINS):
                return
            s = self.collect()
            new = bf_forge.narrow_text(s, page_size_inches(s))
            if not new:
                return
            sheets = bf_forge.squeezed(bf_forge.Context(s, self.book))
        except Exception:                                        # (a setting half typed: nothing to compare)
            return
        self._asked_page = True
        std = dict({k: s[k] for k in bf_forge.MARGINS}, **new)
        if float(s["body_size"]) < 10:
            new["body_size"] = DEFAULTS["body_size"]
        lines = [T("BookForge started this book with the page settings it remembered from last time. They leave the text only a "
                   "small part of the page."),
                 T("The margins now: {0} in inside, {1} in outside, {2} in at the top, {3} in at the bottom.").format(
                     *(f"{float(s[k]):g}" for k in bf_forge.MARGINS)),
                 T("The standard margins: {0} in inside, {1} in outside, {2} in at the top, {3} in at the bottom.").format(
                     *(f"{float(std[k]):g}" for k in bf_forge.MARGINS))]
        if "body_size" in new:
            lines.append(T("The text is set back too, from {0} pt to {1} pt.").format(f"{float(s['body_size']):g}",
                                                                                   f"{new['body_size']:g}"))
        if sheets is not None:
            new.update({k: 0.0 for k in bf_forge.SHEET_MARGINS if float(s.get(k) or 0) > 0})
            lines.append(T("The printing sheets' own margins shrink every page to {0} % of its size, so they are set to 0 too.")
                         .format(round(sheets[0] * 100)))
        lines.append(T("Use the standard page for this book?"))
        if not messagebox.askyesno("Your page settings", "\n\n".join(lines), parent=self):
            return
        self._forge_quiet = True                                 # (set by BookForge, not by you: Forgemaster may change them)
        try:
            for k, v in new.items():
                self.var(k).set(v)
        finally:
            self._forge_quiet = False
        self._say("The standard page is set. Page Design changes it at any time.", kind="ok")

    # ------------------------------------------------------------ chapters: table helpers
    def _split_chosen(self, _e=None):
        lab = self.split_disp.get()
        for v, l in self.SPLIT_LABELS:
            if T(l) == lab:
                self.var("split_mode").set(v)
        self.scan()

    def _lang_chosen(self, _e=None):
        try:
            code = self.lang_codes[self.lang_names.index(self.lang_disp.get())]
        except ValueError:
            return
        self.var("book_language").set(code)

    def _show_lang(self):
        """The Book language box and, under it, the chapter / part words that language brings."""
        try:
            code = self.var("book_language").get()
            i = self.lang_codes.index(code) if code in self.lang_codes else 0
            self.lang_disp.set(self.lang_names[i])
            if code == "Auto":
                note = T("Auto: the book's own language (an EPUB says it) or a guess from its letters; that "
                         "language's chapter words are used too. English books are read as before.")
            elif code == "en":
                note = T("English: BookForge's own Chapter / Part finding, as before.")
            else:
                ch, pa = CHAPTER_WORD_PRESETS.get(code, ("", ""))
                if self.var("lang_words").get():
                    note = T("Its chapter words:") + f" {ch}   " + T("Part words:") + f" {pa}"
                else:
                    note = T("Its chapter words aren't used (only yours below).")
                note += "   " + T("Chapter number lines are written in this language too (Page Design → Chapter styling).")
            self.lang_words_note.configure(text=note)
        except (AttributeError, tk.TclError):
            pass

    def _copy_lang_words(self):
        """Put the chosen language's chapter / part words into My chapter words / My part words, to change them
        there (the language's own list is then not used separately)."""
        code = self.var("book_language").get()
        if code not in CHAPTER_WORD_PRESETS or code == "en":
            messagebox.showinfo("Chapter words", "Choose the book's language first (not Auto-detect or English).")
            return
        ch, pa = CHAPTER_WORD_PRESETS[code]
        for key, words in (("chapter_words", ch), ("part_words", pa)):
            have = keyword_list(self.var(key).get())
            add = [w for w in keyword_list(words) if w.lower() not in (h.lower() for h in have)]
            self.var(key).set(", ".join(have + add))
        self.var("lang_words").set(False)

    def _show_split(self):
        v = self.var("split_mode").get()
        self.split_disp.set(T(dict(self.SPLIT_LABELS).get(v, self.SPLIT_LABELS[0][1])))

    def auto_scan(self):
        """Opening a step that shows the book (Book info, Front & back, Chapters, Specific Text Edit) reads the
        source if it hasn't been read (or has changed)."""
        s = self.collect()
        src_ok = (s["source_mode"] == "paste" and s.get("paste_text", "").strip()) or \
            (s["source_mode"] == "file" and os.path.exists(s.get("source_path", "")))
        if src_ok and (self.book is None or (self.source_sig(s) != self.book_sig and not self.edited)):
            self.scan()

    # ------------------------------------------------------------ the source, the book read from it, your edits
    # Rules: the source (pasted text or the chosen file) is never changed by BookForge. Reading it makes the
    # book (self.book, with self.book_sig = what it was read from). Changes made on Chapters, Specific Text
    # Edit and Edit contents change only the book (self.edited). An unedited book is read again whenever the
    # source changes; an edited book is replaced only after asking (Re-read source, Find chapters again, or
    # "Keep your chapter changes?" when the source changed before a preview or build).
    def changes_text(self):
        """The changes that reading the source again would replace, as lines for a question."""
        out = ["• chapter changes (renamed, left out, moved, merged, added or deleted chapters)",
               "• text, formatting and pictures changed in Book Editor"]
        if self.book is not None and self.book.toc:
            out.append("• your Edit contents changes (renamed entries, typed page numbers...)")
        src = bf_matter.source_edits(self.book) if self.book is not None else []
        if src:
            out.append("• your changes to these pages read from the source: " + ", ".join(src))
        if self.book is not None and bf_matter.user_pages(self.book):
            out.append("(Your own pages - title page, dedication, end pages... - are kept.)")
        return "\n".join(out)

    def source_problem(self, s):
        """A plain message when the source can't be read as it is now (else None)."""
        if s["source_mode"] == "paste":
            if not s.get("paste_text", "").strip():
                return "The paste box is empty. Paste or type the book's text there, or choose a file instead."
        else:
            p = (s.get("source_path") or "").strip()
            if not p:
                return "No file is chosen. Click Browse... and pick the book's file, or paste its text instead."
            if not os.path.isfile(p):
                return f"The file can't be found any more:\n{p}\n\nClick Browse... to pick it again."
        return None

    def reread_source(self):
        """Re-read source (Source tab): read the pasted text or the chosen file again and rebuild the book from it.
        The chapter list, Specific Text Edit, Edit contents and an open preview all follow."""
        if self.busy:
            return
        if not self._commit_editor():
            return
        s = self.collect()
        problem = self.source_problem(s)
        if problem:
            messagebox.showwarning("Re-read source", problem)
            return
        if self.book is not None and (self.edited or self.book.toc):
            if not messagebox.askyesno("Re-read source?",
                                       "Reading the source again replaces the book with what the source holds now, "
                                       "so these changes will be lost:\n\n" + self.changes_text() +
                                       "\n\nThe source itself is never changed. To keep this version, click No "
                                       "and use Save project... first.\n\nRead the source again?"):
                return
        self.scan(force=True)

    def _note_soon(self):
        job = getattr(self, "_note_job", None)
        if job:
            try:
                self.after_cancel(job)
            except (tk.TclError, ValueError):
                pass
        self._note_job = self.after(400, self.update_source_note)

    def update_source_note(self):
        """The line beside Re-read source: what the book is made from right now."""
        self._note_job = None
        lab = getattr(self, "source_note", None)
        if lab is None:
            return
        s = self.collect()
        book = self.book
        changed = book is not None and self.source_sig(s) != self.book_sig
        if book is None:
            text = "Not read yet: BookForge reads the source when you open the next steps, or press Re-read source."
        elif getattr(book, "fixed_pdf", ""):
            text = (f"Read: a PDF of {book.fixed_pages} pages, printed as they are."
                    + ("  The source has changed since then: press Re-read source." if changed else ""))
        elif self.edited and changed:
            text = ("The source changed after you edited the book. Your edits are kept in the book until you choose: "
                    "Preview will ask, or press Re-read source to start again from the source (your edits will be lost).")
        elif self.edited:
            text = ("The book has your changes (Chapters & Contents, Book Editor, Edit contents). They are kept in the "
                    "book and never written into this source; Re-read source starts again from the source.")
        elif changed:
            text = "The source has changed since it was read: it will be read again when you go on, or press Re-read source."
        else:
            n = len(book.chapters)
            text = ("Read: 1 chapter. After changing the text or the file, press Re-read source." if n == 1 else
                    f"Read: {n} chapters. After changing the text or the file, press Re-read source.")
        try:
            lab.configure(text=text)
        except tk.TclError:
            pass

    def fill_list(self):
        sel = self._sel()
        self._toc_fit_soon()
        self.ctree.delete(*self.ctree.get_children())
        if not self.book:
            return
        if getattr(self.book, "fixed_pdf", ""):
            self.chap_summary.configure(
                text=f"This PDF's {self.book.fixed_pages} pages will be printed as they are, so there are no "
                     "chapters to check. To change its text or fonts, choose “Rebuild as an editable book” "
                     "next to “PDF files” on the Import Book step.")
            return
        n = 0
        for i, ch in enumerate(self.book.chapters):
            if ch.level == 1 and ch.include:
                n += 1
            words = sum(len(plain(b.text).split()) + sum(len(plain(l).split()) for l in b.lines) for b in ch.blocks)
            first = next((plain(b.text) for b in ch.blocks if b.kind in ("para", "quote", "verse", "item")
                          and plain(b.text).strip()), "")
            if not first:
                first = next((plain(l) for b in ch.blocks for l in b.lines if plain(l).strip()), "")
            num = "PART" if ch.level == 0 else (str(n) if ch.include else "-")
            tags = (() if ch.include else ("skipped",)) + (("part",) if ch.level == 0 else ())
            self.ctree.insert("", "end", iid=str(i), values=("\u2714" if ch.include else "\u2014", num,
                                                            ch.display(), " ".join(first.split())[:70],
                                                            f"{words:,}"),
                              tags=tags)
        for i in sel:
            if self.ctree.exists(str(i)):
                self.ctree.selection_add(str(i))
        if not sel and not self._home_shown and th.TABS[getattr(self, "cur_page", 0)][0] == "chap":
            self._select_first_chapter()
        act = [c for c in self.book.chapters if c.include]
        n_ch = len([c for c in act if c.level == 1])
        skipped = len(self.book.chapters) - len(act)
        s = self.collect()
        # (whole sentences, each translated on its own - BF-002; in English the words are as before)
        start = {"New page": ("Each starts on a new page and is listed in the Contents.",
                              "Each starts on a new page."),
                 "Right-hand page": ("Each starts on a right-hand page and is listed in the Contents.",
                                     "Each starts on a right-hand page."),
                 "Continuous": ("Each follows straight on and is listed in the Contents.",
                                "Each follows straight on.")}.get(s.get("chapter_start"))
        start = start or ("Each starts on a new page and is listed in the Contents.", "Each starts on a new page.")
        if skipped:
            first = (f"1 chapter will be printed, {skipped} left out." if n_ch == 1 else
                     f"{n_ch} chapters will be printed, {skipped} left out.")
        else:
            first = "1 chapter will be printed." if n_ch == 1 else f"{n_ch} chapters will be printed."
        msg = T(first) + " " + T(start[0] if s.get("toc") else start[1])
        if self.edited:
            msg += T("  (You've made changes - they'll be used when you build.)")
        self.chap_summary.configure(text=msg)
        try:
            self.chap_count_tag.set_text(str(len([c for c in self.book.chapters if c.level == 1])))
        except (AttributeError, tk.TclError):
            pass
        self._refresh_toc_state()

    def _sel(self):
        return sorted(int(x) for x in self.ctree.selection()) if hasattr(self, "ctree") else []

    def _select_first_chapter(self):
        """(2.2.0) On Chapters & Contents, with nothing chosen in the list: the first chapter is chosen, so "Selected
        chapter" shows how it starts instead of an empty box."""
        try:
            if not self.book or self.ctree.selection():
                return
            rows = self.ctree.get_children()
            if not rows:
                return
            first = next((r for r in rows if self.book.chapters[int(r)].level == 1 and
                          self.book.chapters[int(r)].include), rows[0])
            self.ctree.selection_set(first)
            self.ctree.focus(first)
            self.ctree.see(first)
            self.show_preview()
        except (tk.TclError, IndexError, ValueError, AttributeError):
            pass

    CHAP_START_CHARS = 3000         # (2.4.0) "how it starts": the panel shows about a tenth of this

    def show_preview(self):
        sel = self._sel()
        previews = self.__dict__.get("previews") or [(None, self.preview)]
        for n, (head, txt) in enumerate(previews):
            # (2.4.0) the copy that is hidden (the side column's, or the one at the end of the page) is left empty:
            # filled while hidden, Tk worked out the lines of a whole chapter in a box a few pixels wide - about a
            # second of work every time Chapters & Contents was opened or a chapter chosen
            hidden = False
            if len(previews) > 1:
                try:
                    page = self.pages[th.tab_index("chap")]
                    hidden = (not page._side_shown) if n == 0 else page._side_shown
                except (AttributeError, IndexError, tk.TclError):
                    hidden = False
            self._show_chapter_start(sel, head, txt, empty=hidden)

    def _show_chapter_start(self, sel, head, txt, empty=False):
        """How the selected chapter starts: the heading found in the text and its first paragraphs (with a line
        above: its number, whether it is printed and where it starts)."""
        txt.configure(state="normal")
        txt.delete("1.0", "end")
        if empty:
            txt.configure(state="disabled")
            sel = []
        line = T("Choose a chapter in the list to see how it starts.")
        if self.book and len(sel) > 1:
            line = T("{0} chapters chosen: Skip / include works on all of them.").format(len(sel))
        if self.book and len(sel) == 1:
            ch = self.book.chapters[sel[0]]
            if ch.level == 0:
                line = T("A part heading") + " \u00b7 " + (T("Printed") if ch.include else T("Left out: not printed"))
            elif not ch.include:
                line = T("Left out: not printed")
            else:
                n = len([c for c in self.book.chapters[:sel[0] + 1] if c.level == 1 and c.include])
                where = {"Right-hand page": T("Starts on a right-hand page"),
                         "Continuous": T("Follows straight on")}.get(self.var("chapter_start").get(),
                                                                     T("Starts on a new page"))
                line = T("Chapter {0}").format(n) + " \u00b7 " + T("Printed") + " \u00b7 " + where
            found = (ch.label + " / " if ch.label else "") + ch.title
            txt.insert("end", T("Heading found in your text:") + f"\n\u201c{found}\u201d\n\n", "found")
            shown = 0
            room = self.CHAP_START_CHARS
            for b in ch.blocks:
                if shown >= 12 or room <= 0:
                    txt.insert("end", "...")
                    break
                tag = ()
                if b.kind == "anote":
                    piece, tag = f"[{b.label or T('Note')}] {plain(b.text)}", ("note",)
                elif b.kind == "scene":
                    piece = "* * *"
                elif b.kind == "verse":
                    piece = "\n".join(plain(l) for l in b.lines)
                elif b.kind == "image":
                    piece = T("[picture]")
                else:
                    piece = plain(b.text)
                if len(piece) > room:               # (2.4.0) a very long paragraph: its start, then "…"
                    cut = piece[:room]
                    piece = (cut[:cut.rfind(" ")] if " " in cut[room // 2:] else cut).rstrip() + " \u2026"
                    room = 0
                else:
                    room -= len(piece)
                txt.insert("end", piece + "\n\n", *tag)
                shown += 1
        txt.configure(state="disabled")
        if head is not None:
            try:
                head.configure(text=line)
            except tk.TclError:
                pass

    def _tree_click(self, e):
        if self.ctree.identify_region(e.x, e.y) == "cell" and self.ctree.identify_column(e.x) == "#1":
            row = self.ctree.identify_row(e.y)
            if row:
                self.ctree.selection_set(row)
                self.toggle_ch()
                return "break"

    def _tree_double(self, e):
        if self.ctree.identify_region(e.x, e.y) == "cell" and self.ctree.identify_column(e.x) != "#1":
            row = self.ctree.identify_row(e.y)
            if row:
                self.ctree.selection_set(row)
                self.rename_ch()
                return "break"

    def _changed(self):
        self.edited = True
        self.unsaved = True
        self.fill_list()
        self.show_preview()

    def rename_ch(self):
        sel = self._sel()
        if not self.book or len(sel) != 1:
            return
        ec = self.__dict__.get("exp_cards") if self.__dict__.get("_exp") else None
        if ec is not None and ec.f.winfo_manager():     # (3.0: typed on its card)
            ec.rename()
            return
        ch = self.book.chapters[sel[0]]
        x, y, w, h = self.ctree.bbox(str(sel[0]), "title") or (0, 0, 0, 0)
        if not w:
            return
        ent = ttk.Entry(self.ctree)
        ent.insert(0, ch.title)
        ent.select_range(0, "end")
        ent.place(x=x, y=y, width=w, height=h)
        ent.focus_set()

        def done(save):
            if save and ent.get().strip() != ch.title:
                ch.title = ent.get().strip()
                ent.destroy()
                self._changed()
            else:
                ent.destroy()
        ent.bind("<Return>", lambda e: done(True))
        ent.bind("<Escape>", lambda e: done(False))
        ent.bind("<FocusOut>", lambda e: done(True))

    def toggle_ch(self):
        if not self.book:
            return
        for i in self._sel():
            self.book.chapters[i].include = not self.book.chapters[i].include
        self._changed()

    def move_ch(self, d):
        sel = self._sel()
        if not self.book or len(sel) != 1:
            return
        i, j = sel[0], sel[0] + d
        chs = self.book.chapters
        if 0 <= j < len(chs):
            self.swap_chapters(i, j)
            self.ctree.selection_set(str(j))
            self._changed()
            self.ctree.see(str(j))

    # ---- (2.4.0) dragging a chapter to another place in the list
    def _chdrag_start(self, e):
        self._chdrag = None
        tv = self.ctree
        if not self.book or tv.identify_region(e.x, e.y) != "cell" or tv.identify_column(e.x) == "#1" \
                or e.state & 0x0005:                     # (Shift / Ctrl + click: choosing several, as before)
            return
        row = tv.identify_row(e.y)
        if row:
            self._chdrag = {"row": row, "y": e.y, "on": False, "to": None}

    def _chdrag_target(self, e):
        tv = self.ctree
        row = tv.identify_row(e.y)
        if not row:
            kids = tv.get_children()
            if not kids:
                return None
            row = kids[0] if e.y < 10 else kids[-1]
        return row

    def _chdrag_move(self, e):
        dr = self.__dict__.get("_chdrag")
        if not dr:
            return None
        tv = self.ctree
        if not dr["on"]:
            if abs(e.y - dr["y"]) < 8 or len(self._sel()) != 1:
                return "break" if dr["on"] else None
            dr["on"] = True
            tv.configure(cursor="sb_v_double_arrow")
        to = self._chdrag_target(e)
        if to != dr["to"]:
            if dr["to"] and tv.exists(dr["to"]):
                tv.item(dr["to"], tags=tuple(t for t in tv.item(dr["to"], "tags") if t != "droptarget"))
            if to and to != dr["row"]:
                tv.item(to, tags=tuple(tv.item(to, "tags")) + ("droptarget",))
            dr["to"] = to
        # (near the top or the bottom of the list it scrolls)
        h = tv.winfo_height()
        if e.y < 24:
            tv.yview_scroll(-1, "units")
        elif e.y > h - 12:
            tv.yview_scroll(1, "units")
        return "break"

    def _chdrag_end(self, e):
        dr = self.__dict__.get("_chdrag")
        self._chdrag = None
        if not dr or not dr["on"]:
            return None
        tv = self.ctree
        try:
            tv.configure(cursor="")
            if dr["to"] and tv.exists(dr["to"]):
                tv.item(dr["to"], tags=tuple(t for t in tv.item(dr["to"], "tags") if t != "droptarget"))
        except tk.TclError:
            pass
        try:
            i, j = int(dr["row"]), int(dr["to"]) if dr["to"] is not None else None
        except (TypeError, ValueError):
            return "break"
        if j is None or i == j or not self.book or not (0 <= j < len(self.book.chapters)):
            return "break"
        step = 1 if j > i else -1
        for k in range(i, j, step):
            self.swap_chapters(k, k + step)
        self.ctree.selection_set(str(j))
        self._changed()
        self.ctree.see(str(j))
        self._say(T("Chapter moved. “Undo all changes” puts the chapters back as they were found."))
        return "break"

    def swap_chapters(self, i, j):
        """Chapters i and j change places (Move up / Move down on the Chapters step or in Specific Text Edit).
        An edited contents follows the new order: the two chapters' entries swap places too (they used to keep
        the old order, so the contents no longer matched the book), changes still open in the Edit contents
        window included (they are used, as Preview uses them, and the window shows the new order)."""
        chs = self.book.chapters
        a, b = chs[i].uid, chs[j].uid
        cw = self.contents_win
        if cw is not None and not (cw.alive() and cw.book_ref is self.book):
            cw = None
        if cw is not None:
            self._apply_contents_window()
        if self.book.toc:
            self.book.toc = swap_contents_entries(self.book.toc, a, b)
            if cw is not None:
                cw.orig = swap_contents_entries(cw.orig, a, b)
        chs[i], chs[j] = chs[j], chs[i]
        if cw is not None:
            cw.auto = contents_entries(self.book, self.collect())
            cw.rows = contents_rows(cw.auto, self.book.toc)
            cw.fill(cw._sel())

    def merge_ch(self):
        """Undo a wrong split: the chapter's heading goes back into the text where it was.
        A page number typed for the chapter's contents entry (Edit contents) is kept: it moves to the entry of
        the chapter before it, which survives the merge. When both entries have a different typed number, the
        user chooses which one stays, or cancels the merge (nothing is changed then)."""
        sel = self._sel()
        if not self.book or len(sel) != 1 or sel[0] == 0:
            return
        self._apply_contents_window()      # numbers typed in an open Edit contents window count, as for Preview
        i = sel[0]
        prev, ch = self.book.chapters[i - 1], self.book.chapters[i]
        heading = ch.title if not ch.label else f"{ch.label} {ch.title}".strip()
        name = prev.display() or N_("the chapter before it")
        toc = list(self.book.toc or [])
        rows = {r["uid"]: r for r in contents_rows(contents_entries(self.book, self.collect()), toc)
                if not r["custom"]}                     # the entries as Edit contents shows them now
        gone_row, keep_row = rows.get(ch.uid), rows.get(prev.uid)
        p_gone = gone_row["page"] if gone_row else ""
        p_keep = keep_row["page"] if keep_row else ""
        choice = None
        if p_gone and p_keep and p_gone != p_keep:
            ans = messagebox.askyesnocancel(
                "Merge into previous",
                f"Both chapters have a page number typed for their contents entry:\n\n"
                f"   \u201c{name}\u201d: {p_keep}\n   \u201c{heading}\u201d: {p_gone}\n\n"
                f"After merging, \u201c{name}\u201d has the only entry, so only one number can stay. "
                "(A typed number is only what the contents page prints; the chapter starts where the layout "
                "puts it.)\n\n"
                f"Yes = keep {p_keep}\nNo = keep {p_gone}\nCancel = don't merge")
            if ans is None:
                self._say("Merge cancelled - nothing was changed.")
                return
            choice = p_keep if ans else p_gone
        page = merged_contents_page(p_keep, p_gone, choice)
        if heading:                       # (a chapter without a title left an empty heading in the text)
            prev.blocks.append(Block("head" if ch.heading_kind == "head" else "para", esc(heading)))
        prev.blocks.extend(ch.blocks)
        del self.book.chapters[i]
        if toc:
            new = merge_contents_edits(toc, prev.uid, ch.uid, page)
            auto = contents_entries(self.book, self.collect())
            self.book.toc = new if rows_to_edits(contents_rows(auto, new), auto) else []
            cw = self.contents_win
            if cw is not None and cw.alive() and cw.book_ref is self.book:
                # what the window's Cancel goes back to: merged too (same rules, the user's choice if it applies)
                og = next((e.get("page") or "" for e in cw.orig if e.get("uid") == ch.uid), "").strip()
                ok = next((e.get("page") or "" for e in cw.orig if e.get("uid") == prev.uid), "").strip()
                cw.orig = merge_contents_edits(cw.orig, prev.uid, ch.uid,
                                               merged_contents_page(ok, og, choice if choice in (ok, og) else ok))
            self._refresh_contents_win()
        self.ctree.selection_set(str(i - 1))
        self._changed()
        msg = []
        if page and choice is None:
            msg.append(f"The page number typed for its contents entry ({page}) is kept: the contents page now "
                       f"prints it beside \u201c{name}\u201d (a typed number doesn't move the chapter).")
        elif choice is not None:
            msg.append(f"Its contents entry keeps the page number you chose ({choice}).")
        what = [w for w, on in (("entry text", gone_row and (gone_row["title"] or gone_row.get("markup"))),
                                ("hidden entry", gone_row and not gone_row["show"])) if on]
        if what:                         # the rest of its contents entry goes with it: say so
            msg.append(f"Its own contents changes ({', '.join(what)}) no longer apply.")
        if msg:
            self._say(f"\u201c{heading}\u201d is now part of \u201c{name}\u201d. " + " ".join(msg), kind="ok")

    def reset_chapters(self):
        if self.book and (not self.edited or messagebox.askyesno(
                "Undo all changes", "Find the chapters again from the source? These changes will be lost:\n\n"
                                    + self.changes_text())):
            # the book is replaced when the source has been read (if reading fails, it stays as it is)
            self.scan(force=True)

    def _choose_book(self, s):
        """The book to typeset: the scanned (and possibly edited) chapters, or None to read the source again."""
        sig = self.source_sig(s)
        cached = self.book if (self.book is not None and sig == self.book_sig) else None
        if cached is None and self.book is not None and self.edited:
            if messagebox.askyesno("Keep your chapter changes?",
                                   "The source or the source settings changed after you edited the book.\n\n"
                                   "Yes = keep your edited book (the changed source is not used)\n"
                                   "No = read the source again; these changes will be lost:\n\n" +
                                   self.changes_text()):
                cached = self.book
                self.book_sig = sig          # answered: not asked again until the source changes again
                self.update_source_note()
        return cached, sig

    # ------------------------------------------------------------ contents
    def edit_contents(self):
        if self.busy:
            return
        if self.contents_win is not None and self.contents_win.alive():
            self.contents_win.w.deiconify()
            self.contents_win.w.lift()
            return
        if not self._commit_editor():
            return
        if self.book is not None and getattr(self.book, "fixed_pdf", ""):
            messagebox.showinfo("Edit contents", "This PDF's pages are printed as they are, so BookForge doesn't add "
                                "a contents page to it. Choose “Rebuild as an editable book” for PDF files "
                                "on the Import Book step to make a new contents page.")
            return
        if self.book is None or not self.book.active():
            messagebox.showinfo("Edit contents", "Pick a source and check the chapters first (Import Book and "
                                "Chapters & Contents steps). The contents can be edited once BookForge knows the "
                                "chapters.")
            return
        self.contents_win = ContentsEditor(self)

    def _apply_contents_window(self):
        """Changes typed in an open Edit contents window are used by Preview and Make the book: the window already
        shows them as typed, so the book must not be made without them."""
        cw = getattr(self, "contents_win", None)
        if cw is not None and cw.alive():
            cw.apply()

    def _refresh_contents_win(self):
        if self.contents_win is not None and self.contents_win.alive():
            self.contents_win.refresh()
        dw = self.__dict__.get("design_win")
        if dw is not None and dw.alive() and dw.key == "contents":      # (2.2.0: the designer's page numbers)
            dw.set_labels(getattr(self, "toc_labels", {}))

    def ask_text(self, parent, title, prompt, initial=""):
        """A small themed box asking for one line of text. Returns the text, or None if cancelled."""
        w = tk.Toplevel(parent)
        w.title(title)
        w.configure(background=th.CARD)
        w.transient(parent)
        w.resizable(False, False)
        fr = ttk.Frame(w, padding=14, style="front.Card.TFrame")
        fr.pack(fill="both", expand=True)
        ttk.Label(fr, text=prompt, wraplength=420, justify="left", style="front.Card.TLabel").pack(anchor="w")
        v = tk.StringVar(value=initial or "")
        e = ttk.Entry(fr, textvariable=v, width=56, style="front.TEntry")
        e.pack(fill="x", pady=(8, 10))
        out = {"v": None}

        def ok(_e=None):
            out["v"] = v.get()
            w.destroy()
        bf = ttk.Frame(fr, style="front.Card.TFrame")
        bf.pack(anchor="e")
        ttk.Button(bf, text="Cancel", style="front.TButton", command=w.destroy).pack(side="left", padx=3)
        ttk.Button(bf, text="OK", style="front.TButton", command=ok).pack(side="left", padx=3)
        e.bind("<Return>", ok)
        w.bind("<Escape>", lambda _e: w.destroy())
        e.focus_set()
        e.select_range(0, "end")
        try:
            w.grab_set()
        except tk.TclError:
            pass
        w.wait_window()
        return out["v"]

    # the steps of making the printing files, as an error names them (bf_build.STEP_*: translated when shown)
    BUILD_STEPS = (N_("Reading the book's source"), N_("Checking the book and its settings"),
                   N_("Typesetting the pages"), N_("Imposing the pages for binding"), N_("Making the cover"),
                   N_("Writing the EPUB e-book"), N_("Writing the Word document"), N_("Writing the web page"),
                   N_("Writing the plain text file"), N_("Writing the printing notes"),
                   N_("Checking the finished files"), N_("Putting the finished files in the folder"))

    # ---- printing files: never replace files without asking (UI Phase 11). Before a build, the files of the same
    # names already in the output folder are listed (Replace existing files / Choose another folder / Cancel, Cancel
    # the default); the files are made in a temporary folder and, when all are finished, checked again and put in
    # place - a failed or cancelled build leaves the folder as it was. Nothing else in the folder is touched.
    @staticmethod
    def _norm(p):
        return os.path.normcase(os.path.abspath(p))

    def _replace_check(self):
        """None: cancelled; else the files (normalised paths) the user agreed to replace - empty when none is there."""
        while True:
            try:
                st = self._print_state()
                folder, existing = st["folder"], list(st["existing"])
            except Exception:
                return set()                    # (not known before the build: checked again before they go in)
            if not existing:
                return set()
            planned = {self._norm(p) for p in st["planned"]}
            removed = [p for p in existing if self._norm(p) not in planned] if st["pages"] else []
            ans = self._ask_replace([p for p in existing if p not in removed], folder,
                                    *([removed] if removed else []))      # (as before when none is removed)
            if ans == "replace":
                return {self._norm(p) for p in existing}
            if ans != "folder":
                self._say("Nothing was made: the files in the folder weren't changed.")
                return None
            root = self._pick_out_root()
            if root:
                self.var("out_dir").set(root)

    def _pick_out_root(self):
        cur = self.var("out_dir").get().strip() or default_out_dir()
        return filedialog.askdirectory(title=T("Choose another folder for the printing files"),
                                       initialdir=cur if os.path.isdir(cur) else None) or ""

    def _staged(self, folder, made, staged):
        """The files are made (in a temporary folder): check again for files of the same names, then put them in
        the folder. Returns (folder, made) for "done", or None (cancelled, or they couldn't be put in place)."""
        dest = folder
        ok = set(self.__dict__.get("_replace_ok") or ())
        while True:
            now = build_conflicts(staged, dest)
            stale = bf_build.stale_signatures(staged, dest)   # (earlier extra signature files: removed)
            if {self._norm(p) for p in now + stale} - ok:   # (new ones - e.g. a signature file - or another folder)
                ans = self._ask_replace(now, dest, *([stale] if stale else []))
                if ans == "folder":
                    root = self._pick_out_root()
                    if root:
                        self.var("out_dir").set(root)
                        dest, ok = os.path.join(root, os.path.basename(folder)), set()
                    continue
                if ans != "replace":
                    discard_build(staged)
                    self._stop("Cancelled. No files were made: the output folder wasn't changed.", kind="warn")
                    return None
                ok = {self._norm(p) for p in now + stale}
            try:
                commit_build(staged, dest, log=self.log)
            except OSError as e:
                discard_build(staged)
                self._stop("The files couldn't be saved - see the message.", kind="error")
                name = os.path.basename(getattr(e, "filename", "") or "") or str(e)
                step = T(f"Generating the printing files stopped at this step: {T(bf_build.STEP_COMMIT)}.")
                if isinstance(e, PermissionError) or getattr(e, "errno", None) in (errno.EACCES, errno.EPERM):
                    why = T("A file in the folder couldn't be replaced (it may be open in another program, such as "
                            "a PDF viewer):") + " " + name
                else:                               # (a full disk, a folder where a file should go...)
                    why = T("A file couldn't be put in the folder:") + " " + name + " (" + \
                        (e.strerror or str(e)) + ")"
                messagebox.showerror(T("Generate printing files"), step + "\n\n" + why + "\n\n" + T(
                    "Nothing in the folder was changed. Close the file and generate again, or choose another "
                    "folder."))
                return None
            return dest, [os.path.join(dest, os.path.relpath(m, folder)) for m in made]

    def _ask_replace(self, paths, folder, removed=()):
        """The question: "replace", "folder" (choose another) or "cancel" (the default: Return, Escape, closing).
        removed: the book's signature files from an earlier build that this build doesn't make (listed, marked)."""
        s = shell.scaling(self)
        w = tk.Toplevel(self)
        w.title(T("Replace existing files?"))
        w.configure(background=th.CARD)
        w.transient(self)
        w.resizable(False, False)
        self._dialog_head(w, "Replace existing files?",
                          "These printing files from an earlier build are in the folder. Generating again replaces "
                          "them; nothing else in the folder is changed.")
        fr = ttk.Frame(w, padding=(int(16 * s), int(8 * s), int(16 * s), int(16 * s)), style=self.S("Card.TFrame"))
        fr.pack(fill="both", expand=True)
        fr.columnconfigure(0, weight=1)
        ttk.Label(fr, text=T("Folder:") + " " + str(folder), style=self.S("CardHint.TLabel"), wraplength=int(560 * s),
                  justify="left").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, int(6 * s)))
        gone = T("removed")
        names = sorted([os.path.relpath(p, folder) for p in paths] +
                       [os.path.relpath(p, folder) + f"   ({gone})" for p in removed])
        lb = tk.Listbox(fr, height=min(10, max(3, len(names))), width=64, activestyle="none", highlightthickness=1,
                        relief="flat", background=th.C["bg.input"], foreground=th.C["text.primary"],
                        highlightbackground=th.C["border.card"], highlightcolor=th.C["border.focus"],
                        selectbackground=th.C["bg.selected"], selectforeground=th.C["text.primary"],
                        font=shell.ui(11), exportselection=False)
        for n in names:
            lb.insert("end", n)
        lb.grid(row=1, column=0, sticky="nsew")
        if len(names) > 10:
            vs = ttk.Scrollbar(fr, orient="vertical", command=lb.yview)
            vs.grid(row=1, column=1, sticky="ns")
            lb.configure(yscrollcommand=vs.set)
        count = T(f"{len(paths)} file(s) would be replaced and {len(removed)} removed.") if removed else \
            T(f"{len(names)} file(s) would be replaced.")
        ttk.Label(fr, text=count, style=self.S("CardHint.TLabel")).grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(int(6 * s), int(4 * s) if removed else int(12 * s)))
        if removed:                             # (a line of its own, wrapped: the window stays as wide as before)
            ttk.Label(fr, text=T("The files marked \u201cremoved\u201d are signature files of an earlier build that this "
                                 "build doesn't make. They are removed, so the Signatures folder has only this "
                                 "build's signatures."), style=self.S("CardHint.TLabel"), wraplength=int(560 * s),
                      justify="left").grid(row=3, column=0, columnspan=2, sticky="w", pady=(0, int(12 * s)))
        out = {"v": "cancel"}

        def pick(v):
            out["v"] = v
            w.destroy()
        bf = ttk.Frame(fr, style=self.S("Card.TFrame"))
        bf.grid(row=4, column=0, columnspan=2, sticky="e")
        bg = th.C["bg.surface"]
        rep = ttk.Button(bf, text=T("Replace existing files"), style=shell.button_style(self, "secondary", bg),
                         command=lambda: pick("replace"))
        other = ttk.Button(bf, text=T("Choose another folder"), style=shell.button_style(self, "secondary", bg),
                           command=lambda: pick("folder"))
        cancel = ttk.Button(bf, text=T("Cancel"), style=shell.button_style(self, "primary", bg),
                            command=lambda: pick("cancel"))
        for b in (rep, other, cancel):
            b.pack(side="left", padx=(int(6 * s), 0))
            b.bind("<Return>", lambda e, b=b: b.invoke())
        w.bind("<Escape>", lambda e: pick("cancel"))
        w.protocol("WM_DELETE_WINDOW", lambda: pick("cancel"))
        self._replace_dialog = w                # (the tests answer it)
        w.default_btn = cancel
        self._center_over_me(w)
        cancel.focus_set()                      # (Cancel is the default)
        try:
            w.grab_set()
        except tk.TclError:
            pass
        w.wait_window()
        self._replace_dialog = None
        return out["v"]

    def preview_book(self, view=None):
        """Typeset the book with the current settings and show it - nothing is saved to the output folder.
        view="cover" also draws the cover and opens the preview on it; view="sheets" opens it on the printing sheets
        (made for the preview even when Imposed PDF for binding isn't ticked)."""
        if self.busy or not self._commit_editor():
            return
        self._apply_contents_window()
        s = self.collect()
        problem = self.settings_problem(s)
        if problem:
            messagebox.showwarning("Check a setting", problem)
            return
        snapshot = dict(s)
        if view == "cover":
            s["fmt_cover"] = True
        elif view == "sheets" and not s.get("fmt_impose"):
            # (Print & Export's Printing sheets: the sheets of the current imposition settings, for the preview only;
            # no cover then - its spine and size would count the imposition, which the files won't have)
            s["fmt_impose"], s["fmt_cover"] = True, False
        self._preview_view = view
        cached, sig = self._choose_book(s)
        keep = bf_matter.user_pages(self.book)
        self._preview_snapshot, self._preview_rev = snapshot, self.__dict__.get("book_rev", 0)
        if cached is not None and book_problem(cached):
            self._preview_failed("The preview couldn't be made: " + nothing_to_print(cached), always=True)
            messagebox.showwarning("Nothing to print", nothing_to_print(cached))
            return
        self.logbox.configure(state="normal")
        self.logbox.delete("1.0", "end")
        self.logbox.configure(state="disabled")
        self._start("Making the preview...", mode="preview")
        prog = self._progress()

        def work():
            bf_ocr.set_hooks(prog.report, prog.stop)
            try:
                if cached is not None:
                    book = copy.copy(cached)
                else:
                    self.log("Reading the source...")
                    book = load_book(s, s.get("paste_text", ""), log=self.log)
                    bf_matter.restore_user_pages(book, keep)     # title page, dedication, end pages... stay
                    self.q.put(("scanned", book, sig))
                    book = copy.copy(book)
                prog.check()
                apply_info(book, s)
                self.q.put(("preview", build_preview(book, s, self.log, prog)))
            except NothingToPrint as e:
                self.q.put(("nothing", str(e)))
            except Cancelled:
                self.q.put(("cancelled", "preview"))
            except Exception as e:
                self.q.put(("error", str(e), traceback.format_exc()))
        threading.Thread(target=work, daemon=True).start()

    def build(self):
        if self.busy or not self._commit_editor():
            return
        self._apply_contents_window()
        s = self.collect()
        problem = self.settings_problem(s)
        if problem:
            messagebox.showwarning("Check a setting", problem)
            return
        if not any(s[k] for k in ("fmt_pdf", "fmt_impose", "fmt_cover", "fmt_epub", "fmt_docx",
                                  "fmt_html", "fmt_txt")):
            messagebox.showwarning("Nothing to make", "Tick at least one format on the Print & Export step.")
            return
        if self.__dict__.get("_exp") and not bf_ui_exp_check.before_print(self):      # (3.0: a check before you print)
            return
        approved = self._replace_check()        # (UI Phase 11: files of the same names there already? ask first)
        if approved is None:
            return
        self._replace_ok = approved
        s = self.collect()                      # (Choose another folder may have changed the folder)
        try:
            self.save_settings(os.path.join(app_dir(), "settings.json"))
        except Exception:
            pass
        s = bf_ui_exp_print.extras(self, s)     # (3.0: the print kit, and a measured printer's backs)
        cached, sig = self._choose_book(s)
        keep = bf_matter.user_pages(self.book)
        if cached is not None and book_problem(cached):
            messagebox.showwarning("Nothing to print", nothing_to_print(cached))
            return
        self.logbox.configure(state="normal")
        self.logbox.delete("1.0", "end")
        self.logbox.configure(state="disabled")
        self._build_state = self._build_key(s)     # (what is being made: Print & Export's tick, when it finishes)
        self._start("Building your book...")
        prog = self._progress()

        def work():
            bf_ocr.set_hooks(prog.report, prog.stop)
            try:
                if cached is not None:
                    book = copy.copy(cached)
                else:
                    self.log("Reading the source...")
                    with build_step(bf_build.STEP_READ):
                        book = load_book(s, s.get("paste_text", ""), log=self.log)
                    bf_matter.restore_user_pages(book, keep)     # title page, dedication, end pages... stay
                    self.q.put(("scanned", book, sig))
                    book = copy.copy(book)
                prog.check()
                apply_info(book, s)
                # all or nothing (Robert, 2026-11-30): every file is made and checked in a temporary folder; they go
                # in the output folder only when all succeeded (_staged); a failure leaves the folder unchanged
                folder, made, notes, staged = stage_build(book, s, self.log, prog)
                self.q.put(("toc_labels", dict(getattr(book, "_toc_labels", {}))))
                self.q.put(("staged", folder, made, staged))
            except NothingToPrint as e:
                self.q.put(("nothing", str(e)))
            except Cancelled:
                self.q.put(("cancelled", "build"))
            except Exception as e:                  # (the step that failed: bf_build.build_step)
                self.q.put(("error", str(e), traceback.format_exc(), getattr(e, "bf_step", None)))
        threading.Thread(target=work, daemon=True).start()

    def poll(self):
        try:
            while True:
                item = self.q.get_nowait()
                kind = item[0]
                if kind == "log":
                    if self.busy and getattr(self, "mode", "") == "scan":
                        self.__dict__.setdefault("_scan_notes", []).append(item[1])
                    self.logbox.configure(state="normal")
                    self.logbox.insert("end", T(item[1]) + "\n")
                    self.logbox.see("end")
                    self.logbox.configure(state="disabled")
                    if self._job is None:
                        self._say(item[1])
                    elif not self._cancel.is_set():      # (while cancelling, the status line keeps saying so)
                        self._job.update(text=item[1], detail="")
                        self._job_status()
                elif kind == "progress":                 # the page being typeset (bf_pdf.Progress)
                    if self._job is not None and not self._cancel.is_set():
                        self._job["detail"] = item[1]
                        self._job_status()
                elif kind == "cancel_off":               # the files are being saved: they are all finished now
                    if self._job is not None:
                        self.cancel_btn.configure(state="disabled", text="Saving...")
                        if self._cancel.is_set():
                            self._job.update(text="The pages were already finished, so the files are being saved "
                                                  "(this can't be cancelled now)...", detail="")
                            self._job_status()
                elif kind == "cancelled":
                    self._panel_only = False
                    self.logbox.configure(state="normal")
                    self.logbox.insert("end", T("Cancelled.") + "\n")
                    self.logbox.see("end")
                    self.logbox.configure(state="disabled")
                    if item[1] == "preview":
                        self._stop("Preview cancelled. Nothing was saved.", kind="warn")
                        self._check_preview_current()      # an open preview: is it still the book as it prints?
                    else:
                        self._stop("Cancelled. No files were made: the output folder wasn't changed.", kind="warn")
                elif kind == "fonts":
                    self.refresh_fonts(item[1])
                elif kind == "scanned":
                    bf_matter.carry_over(self.book, item[1])      # title page, dedication, end pages... stay
                    if self.book is not None and getattr(self.book, "forge", None) and not getattr(item[1], "forge",
                                                                                                    None):
                        item[1].forge = self.book.forge          # (2.5.0) Forgemaster's record stays too
                    self.book, self.book_sig = item[1], item[2]
                    self.edited = False
                    self.unsaved = False
                    self._built_state = None          # (read again: Print & Export's tick waits for the next build)
                    self._import_state = None
                    self._panels_soon()
                    if getattr(self, "editor", None) is not None:
                        self.editor.reset()
                        self.sync_matter_ui()
                    snap = getattr(self, "_preview_snapshot", None) if self.mode == "preview" else None
                    for k in ("title", "author"):
                        cur = self.var(k).get().strip()
                        new = (getattr(self.book, k) or "").strip()
                        if not cur or cur == self.autofilled.get(k):
                            self._forge_quiet = True          # (2.5.0: filled in by BookForge, not locked)
                            try:
                                self.var(k).set(new)
                            finally:
                                self._forge_quiet = False
                            self.autofilled[k] = new
                            if snap is not None:
                                snap[k] = new          # filled in from the source: the preview uses it too
                    self.fill_list()
                    self.toc_labels = {}
                    self._refresh_contents_win()
                    if self.mode == "scan" and getattr(self.book, "fixed_pdf", ""):
                        self._stop(f"PDF ready: {self.book.fixed_pages} pages, kept as they are. Click Preview book.", kind="ok")
                    elif self.mode == "scan":
                        self._stop(f"Found {len(self.book.chapters)} chapters. Check the list, then click Preview book.", kind="ok")
                    self.update_source_note()
                    self._book_switched("The source changed, so this preview showed the previous book. It is "
                                        "being made again\u2026")
                    if self.mode == "scan" and book_problem(self.book):
                        messagebox.showwarning("Nothing to print", "The source was read, but " +
                                               book_problem(self.book, source=True))
                    elif self.mode == "scan":
                        self._page_as_remembered()
                elif kind == "update":
                    newer, info = item[1], item[2]
                    if newer:
                        self.update_info = info
                        self.update_btn.configure(text=self._update_label())
                elif kind == "toc_labels":
                    self.toc_labels = item[1]
                    self._refresh_contents_win()
                elif kind == "preview":
                    res = item[1]
                    self.toc_labels = res.get("toc_labels", {})
                    self._refresh_contents_win()
                    self._capture_exact(res)                 # (the side panels show these pages)
                    self._flow_refresh()                     # (2.5.0) Book flow: what this preview found
                    dw = self.__dict__.get("design_win")
                    if dw is not None and dw.alive() and dw.key == "pages":
                        dw.preview_done()                    # (2.5.0) Single pages: the new pages
                    self._stop(f"Preview ready: {res['pages']} pages. Nothing has been saved yet.", kind="ok")
                    self._panels_soon()
                    panel_only, self._panel_only = getattr(self, "_panel_only", False), False
                    if panel_only and not (getattr(self, "preview_win", None) is not None and self.preview_win.alive()):
                        shutil.rmtree(res["dir"], ignore_errors=True)       # (no window: the panels keep a copy)
                        self._preview_view = None
                        self._preview_target = None
                        continue
                    if getattr(self, "preview_win", None) is not None and self.preview_win.alive():
                        self.preview_win.load(res)
                    else:
                        self.preview_win = PreviewWindow(self, res)
                    if getattr(self, "_preview_view", None) == "cover" and res.get("cover"):
                        self.preview_win.set_mode("cover")
                    elif getattr(self, "_preview_view", None) == "sheets" and res.get("sheets"):
                        self.preview_win.set_mode("sheets")
                    self._preview_view = None
                    target, self._preview_target = self._preview_target, None
                    page = dict(res.get("chapter_pages", [])).get(target) if target else None
                    page = self.__dict__.pop("_preview_goto", None) or page      # (2.5.0: Book flow's Go to page)
                    if page:
                        self.preview_win.mode = "pages"
                        self.preview_win._mode_buttons()
                        self.preview_win.go(page - 1)
                    self._check_preview_current()      # settings changed while it was being made
                elif kind == "staged":
                    done = self._staged(item[1], item[2], item[3])
                    if done:
                        self.q.put(("done",) + done)
                elif kind == "done":
                    folder, made = item[1], item[2]
                    self._stop(f"Finished! {len(made)} file(s) saved in {folder}", kind="ok")
                    self._built_state = self.__dict__.get("_build_state")     # (Print & Export's tick)
                    if self.var("open_when_done").get():
                        try:
                            os.startfile(folder)
                        except Exception:
                            try:
                                if sys.platform == "darwin":
                                    subprocess.Popen(["open", folder])
                                else:
                                    subprocess.Popen(["xdg-open", folder])
                            except Exception:
                                pass
                    messagebox.showinfo("Book finished", "Saved to:\n" + folder + "\n\n" +
                                        "\n".join(os.path.basename(m) for m in made) +
                                        "\n\nPrinting tips are in 'READ ME - printing notes.txt'.")
                elif kind == "nothing":
                    self._panel_only = False
                    # the book has nothing to print: say how to fix it (not an error report)
                    self._stop("Nothing to print \u2014 see the message.", kind="warn")
                    self._preview_failed("The preview couldn't be made: " + item[1])
                    self.update_source_note()
                    messagebox.showwarning("Nothing to print", item[1])
                elif kind == "scan_cancelled":
                    self._stop("Cancelled. The book wasn't changed.", kind="warn")
                    self._import_state = ("cancelled",)
                    self._panels_soon()
                elif kind == "ocr_offer":
                    # a PDF of scanned pages read as an editable book, and Tesseract is installed (Phase 9)
                    self._stop("This PDF is scanned pages \u2014 see the message.", kind="warn")
                    self._import_state = ("scanned_pdf", item[1])
                    self._panels_soon()
                    if messagebox.askyesno(T("Recognize the text?"), T(item[1]) + "\n\n" + T(
                            "Read the words of the scanned pages with Tesseract now? It takes a few seconds a "
                            "page; the PDF itself isn't changed. OCR can misread letters, so check the text "
                            "afterwards.")):
                        self.var("pdf_ocr").set(True)
                        self.scan(force=True)
                elif kind == "error":
                    if getattr(self, "mode", "") == "scan":     # (the Import summary says reading failed)
                        self._import_state = ("error", item[1])
                        self._panels_soon()
                    self._panel_only = False
                    self._stop("Something went wrong \u2014 see the message.", kind="error")
                    self._preview_failed("The preview couldn't be made (see the message), so the pages that were "
                                         "here are not shown: they were made before the latest changes.\n\n"
                                         + item[1])
                    self.update_source_note()
                    try:
                        with open(os.path.join(app_dir(), "last_error.txt"), "w", encoding="utf-8") as f:
                            f.write(item[2])
                    except Exception:
                        pass
                    kept, step = "", ""
                    if getattr(self, "mode", "") == "build":     # (all or nothing: which step, and the folder kept)
                        kept = "\n\n" + T("Nothing was made: the files in the folder weren't changed.")
                        if len(item) > 3 and item[3]:
                            step = T(f"Generating the printing files stopped at this step: {T(item[3])}.") + "\n\n"
                    said = step + item[1] + kept
                    messagebox.showerror("Problem", said + "\n\n(Details saved to last_error.txt in "
                                         + app_dir() + ")")
        except queue.Empty:
            pass
        finally:
            try:
                self._job_status()                       # the time so far, while a preview / build is made
            except Exception:
                pass
            self._poll_n = getattr(self, "_poll_n", 0) + 1
            if self._poll_n % 8 == 0:                    # about once a second: the top bar's book card
                self._refresh_header()
            if self.__dict__.get("_idle_action") is not None and not self.busy:
                self.after_idle(self._do_idle_action)    # (Open project, asked while BookForge was busy)
            # keep listening even if handling one message failed - otherwise later builds never finish
            self._poll_id = self.after(120, self.poll)

    HELP_TEXT = HELP

    def _tab_seen(self, e=None):
        self.after_idle(self._focus_into_view)

    def _focus_into_view(self, w=None):
        """The control with the keyboard focus (or w), scrolled into view in a step's page or a side column (only
        after Tab / Shift+Tab: the mouse wheel and clicks never move the page)."""
        try:
            w = w or self.focus_get()
        except (KeyError, tk.TclError):
            return
        if w is None:
            return
        p, page, col = w, None, None
        while p is not None:
            if isinstance(p, shell.ScrollColumn) and col is None:
                col = p
            if isinstance(p, shell.StagePage):
                page = p
                break
            p = getattr(p, "master", None)
        try:
            if col is not None:
                col.see(w)
                return
            if page is None:
                return
            q = w
            while q is not None and q is not page.inner:
                q = getattr(q, "master", None)
            if q is None:
                return                       # (in the page's heading, which doesn't scroll)
            self.update_idletasks()
            inner, cv = page.inner, page.canvas
            total, vh = max(1, inner.winfo_height()), cv.winfo_height()
            if total <= vh:
                return
            y, h = w.winfo_rooty() - inner.winfo_rooty(), w.winfo_height()
            top = cv.canvasy(0)
            m = int(18 * shell.scaling(self))
            if y < top + 2:
                cv.yview_moveto(max(0.0, (y - m) / total))
            elif y + min(h, vh - 2 * m) > top + vh - 2:
                cv.yview_moveto(max(0.0, min(1.0, (y + min(h, vh - 2 * m) - vh + m) / total)))
        except tk.TclError:
            pass

    def show_help(self, topic=None):
        """The Help window (UI Phase 10: topics, bookbinding terms, keyboard shortcuts, search - bf_help)."""
        return bf_help.open_help(self, topic=topic)

    def _f1(self, e=None):
        """F1: the explanation of the focused setting's bookbinding term (its "?"), else the Help window."""
        try:
            w = self.focus_get()
        except (KeyError, tk.TclError):
            w = None
        term, at = bf_help.term_at(w) if w is not None else (None, None)
        try:
            if term and at is not None and at.winfo_viewable():
                bf_help.show_popover(at, self, term)
                return "break"
        except tk.TclError:
            pass
        bf_help.open_help(self)
        return "break"


def cli(argv):
    """Headless mode: BookForge.exe --cli SOURCE OUTPUT_FOLDER [preset.json]
    SOURCE can also be a saved project (.bookforge): its book, with every edit, and its settings are used."""
    src, out = argv[0], argv[1]
    s = dict(DEFAULTS)
    preset = {}
    if len(argv) > 2:
        with open(argv[2], encoding="utf-8") as f:
            preset = {k: v for k, v in json.load(f).items() if k in DEFAULTS}
    project = src.lower().endswith(".bookforge")
    s.update(preset)
    s.update(source_mode="file", source_path=src, out_dir=out)
    os.makedirs(out, exist_ok=True)
    logf = open(not_the_source(os.path.join(out, "BookForge log.txt"), s), "w", encoding="utf-8")

    def log(m):
        logf.write(m + "\n")
        logf.flush()
    try:
        if project:
            book, ps = bf_edit.load_project(src)
            s = dict(DEFAULTS)
            s.update({k: v for k, v in ps.items() if k in DEFAULTS})
            s.update(preset)
            s.update(out_dir=out)
            book = apply_info(book, s)
        else:
            book = apply_info(load_book(s, log=log), s)     # (the source's warnings go to the log, as in the window)
        try:
            check_settings(s)
        except ValueError as e:                    # a setting that can't be used: a plain message, as in the window
            log(f"A setting can't be used: {e}")
            return 1
        run_build(book, s, log)
    except NothingToPrint as e:                    # a plain message, not an error in BookForge
        log(str(e))
        return 1
    except Exception as e:
        if getattr(e, "bf_step", None):           # (all or nothing: which step failed; the folder wasn't changed)
            log(f"Generating the printing files stopped at this step: {e.bf_step}. Nothing was made: the files "
                "in the folder weren't changed.")
        log(traceback.format_exc())
        return 1
    finally:
        logf.close()
    return 0


def preview_window_check(source, report=None):
    """Self-test for packaged builds: typeset SOURCE, open the real preview window and check that the book
    pages and printing sheets are actually drawn in it. Returns 0 when they are."""
    s = dict(DEFAULTS)
    s.update(source_mode="file", source_path=source, fmt_impose=True)
    res = build_preview(apply_info(load_book(s), s), s, log=lambda m: None)
    app = App()
    errors = []
    app.report_callback_exception = lambda *a: errors.append("".join(traceback.format_exception(*a)))
    lines, ok = [], True
    try:
        win = PreviewWindow(app, res)
        for mode in ("pages", "sheets"):
            if mode == "sheets":
                if not win.sheets:
                    lines.append("FAIL: no printing sheets in the preview")
                    ok = False
                    break
                win.set_mode("sheets")
            for _ in range(10):
                app.update()
            ph = getattr(win, "photo", None)
            drawn = ph is not None and ph.width() > 100 and ph.height() > 100 and bool(win.canvas.find_all())
            if drawn:
                lines.append(f"PASS: preview window shows {mode} ({ph.width()}x{ph.height()} image)")
            else:
                texts = [win.canvas.itemcget(i, "text") for i in win.canvas.find_all()
                         if win.canvas.type(i) == "text"]
                lines.append(f"FAIL: preview window shows no {mode} image {texts[:1]}")
                ok = False
            win.photo = None
        win.close()
    except Exception:
        lines.append("FAIL: " + traceback.format_exc())
        ok = False
    finally:
        try:
            app.destroy()
        except tk.TclError:
            pass
    if errors:
        lines += ["FAIL: window error: " + e for e in errors]
        ok = False
    msg = "\n".join(lines) + "\n"
    if report:
        with open(report, "w", encoding="utf-8") as f:
            f.write(msg)
    else:
        sys.stdout.write(msg)
    return 0 if ok else 1


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--preview-window-check":
        # BookForge --preview-window-check SOURCE [REPORT.txt] : opens the real preview window (self-test)
        sys.exit(preview_window_check(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None))
    if len(sys.argv) >= 3 and sys.argv[1] == "--font-report":
        bf_fonts.set_user_fonts_dir(None)
        bf_fonts.scan_installed(force=True)
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            f.write(bf_fonts.font_report() + "\n")
        sys.exit(0)
    if len(sys.argv) >= 4 and sys.argv[1] == "--preview-check":
        # BookForge.exe --preview-check SOURCE OUT.png : makes a preview and draws its first page
        s = dict(DEFAULTS)
        s.update(source_mode="file", source_path=sys.argv[2])
        res = build_preview(apply_info(load_book(s), s), s, log=lambda m: None)
        import pypdfium2 as pdfium
        doc = pdfium.PdfDocument(res["pdf"])
        doc[0].render(scale=1).to_pil().save(sys.argv[3])
        doc.close()
        shutil.rmtree(res["dir"], ignore_errors=True)
        sys.exit(0)
    if len(sys.argv) >= 4 and sys.argv[1] == "--cli":
        sys.exit(cli(sys.argv[2:]))
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    app = App()
    app.after(900, lambda: bf_ui_exp.first_launch(app))      # (3.0: the new layout is offered once)
    app.mainloop()


if __name__ == "__main__":
    main()
