# BookForge

*Made by **ChunksBabyRuth***

**Turn an EPUB, a PDF, a Word document, a web page, a text file or text you paste in into a real book:** typeset, arranged on printer sheets, with a cover, ready to print at home, fold and bind. Free, for Windows, macOS and Linux, and in your browser.

### 🌐 [Open BookForge Web](https://chunksbabyruth.github.io/BookForge/) (nothing to download)

### 💾 [Download BookForge 3.2](https://github.com/chunksbabyruth/BookForge/releases/latest) (the full app)

![BookForge 3.2: the Home screen in dark mode, with Peter and Wendy open](../../Docs/README%20images/README%20images/screenshots/00-home.png)

**[New in 3.2](#new-in-32)** · **[BookForge Web](#bookforge-web)** · **[Highlights](#highlights)** · **[Download](#download)** · **[A tour](#a-tour-of-bookforge)** · **[What it does](#what-it-does)** · **[Binding](#binding-imposition)** · **[Output formats](#output-formats)** · **[Fonts](#fonts)** · **[Building from source](#building-from-source)**

## New in 3.2

**BookForge in your browser, and the biggest clean-up yet: 128 fixes.** The complete list is in the **[change log](../../CHANGELOG.md)**.

- **[BookForge Web](https://chunksbabyruth.github.io/BookForge/):** BookForge without downloading anything. Since the end of December it has the app's seven steps, Book Editor, page designer, Forgemaster and projects too.
- **Bringing in books:** short AO3 works keep their text, text pasted from Word keeps its paragraphs, Project Gutenberg texts get all their chapters (Les Misérables: 420, not 50), poems keep their lines, and one damaged picture no longer stops the book.
- **PDFs rebuilt as a book** come back much closer to the original: for novels 97 to 100 % of the paragraphs, up from 70 to 78 %.
- **On the page:** no more black boxes in designed contents pages in Russian, Polish, Greek or Chinese; Arabic and Hebrew lines, lists and contents pages run properly from right to left.
- **E-books, Word files and web pages** made with BookForge were read back word by word and corrected.
- **The window:** changing dark / light, colours, language or layout can't leave steps missing any more, and a book with 450 pictures needs 540 MB of memory instead of 1,850.

## BookForge Web

**[https://chunksbabyruth.github.io/BookForge/](https://chunksbabyruth.github.io/BookForge/)**

![BookForge Web: the settings on the left, two facing pages of the book on the right, and the buttons that download the PDFs](../../Docs/README%20images/README%20images/screenshots/20-web-pages.png)

Open the page, drop a book on it (or try the sample), and work through the same seven steps as in the app. It is the app's own engine running inside your browser, so **your book never leaves your computer**. The first visit loads the engine; after that it starts from your browser's own storage, and offers the book you worked on last. It needs an up-to-date Chrome, Edge, Firefox or Safari; a computer's screen is best.

| The Book Editor, with your page beside it | The page designer |
|---|---|
| ![BookForge Web's Book Editor: the chapters, the text with a picture in it, and the printed pages beside it](../../Docs/README%20images/README%20images/screenshots/23-web-editor.png) | ![BookForge Web's page designer: the page each chapter starts on, with its title box selected and its settings](../../Docs/README%20images/README%20images/screenshots/24-web-designer.png) |
| **Sheets ready to fold** | **The wraparound cover** |
| ![BookForge Web: a printing sheet with its fold line and the order to print it in](../../Docs/README%20images/README%20images/screenshots/21-web-sheets.png) | ![BookForge Web: the wraparound cover with back, spine and front](../../Docs/README%20images/README%20images/screenshots/22-web-cover.png) |

| | BookForge Web | The app |
|---|---|---|
| The seven steps with all their settings, 14 included fonts and your own font files | ✓ | ✓ |
| Book Editor, 14 ways to place a picture, page designer, Book flow, Forgemaster | ✓ | ✓ |
| Print PDF, folded printing sheets, cover, e-book, Word, web page and text files | ✓ | ✓ |
| Projects: the same `.bookforge` files, so you can start in one and go on in the other | ✓ | ✓ |
| The 11 interface languages | ✓ | ✓ |
| Text recognition (OCR) for scanned PDFs | – | ✓ |
| Every font installed on your computer | – (add their files) | ✓ |
| The Experimental layout: typing and dragging on the page itself | – | ✓ |
| Works without the internet, and is faster with long books | – | ✓ |
| Your book is uploaded | never | never |

## Highlights

**Put pictures anywhere.** 14 ways to place a picture: text round its shape, half a page, across two pages, behind the text, a frame on every page and more, with your own page beside them while you choose.

![The Picture window: 14 ways to place a picture, with your own page beside them](../../Docs/README%20images/README%20images/screenshots/18-picture-window.png)

**Work on the page itself.** In the Experimental layout your real page is in the middle: click a part of it to change it, type on it, and choose styles from pictures of your own book. (**Settings & storage → Layout** swaps between it and the Legacy layout.)

![Page Design in the Experimental layout: click a part of the page to change it, or choose a style](../../Docs/README%20images/README%20images/screenshots/16-experimental-page-design.png)

![Book Editor in the Experimental layout: type on the page, with the book's pictures in a tray beside it](../../Docs/README%20images/README%20images/screenshots/17-experimental-book-editor.png)

**Let Forgemaster look it over.** 49 checks of the whole book, each with why it matters and a **Fix** button, and an Undo for all of it. No AI, nothing sent anywhere.

![Forgemaster: what it found in the book, with a Fix button for each](../../Docs/README%20images/README%20images/screenshots/19-forgemaster.png)

**Design your own pages.** Title page, contents, chapter openings, odd and even pages: text, pictures, lines and page numbers wherever you want them. [See the page designer](#3-book-structure).

<details>
<summary><b>What was new in 3.1, 3.0, 2.5 and earlier</b></summary>

**New in 3.1.0:** every picture on the page in Book Editor can be clicked and dragged again (some types were dead there in 3.0.0), the picture itself moves under the mouse while you drag it, and the page says what a drag did. Reading a book no longer loses anything: e-book chapters with unusual file names, prologues, old web pages, Word templates. Books in other languages keep their drop caps, italics and cover titles in the standard font. New books no longer start with odd margins left from an earlier one, the mouse wheel no longer changes settings it passes over, and several freezes are fixed, also with very long books.

**New in 3.0:** pictures can go wherever you want them, and there is a new, easier layout to try.

- **Pictures:** right-click (or double-click) a picture in Book Editor to choose from 14 ways to place it: in the text, text beside it, text round its own shape, half a page, a page of its own, to the edges, across two pages, at the top of a chapter, facing it or at its end, a small decoration, a frame on every page, behind the text or in front of it. Set its size, put words on it, and give it faded, soft, rounded or oval edges, while the window shows your own page with it.
- **The Experimental layout:** your real page in the middle. In Page Design click the title, the words, the page number or a margin and its settings open; in Book Editor type on the page itself and drag pictures around on it. A search box (Ctrl+K) finds any setting, styles are chosen from pictures of your own page, a before and after shows what a change does, and Print & Export starts with three questions, can check your printer with one test sheet and can add a printed folding and binding guide. It is an experiment: please tell us on the [Issues](https://github.com/chunksbabyruth/BookForge/issues) page what is broken, confusing or missing.
- **Legacy** is the layout of 2.5, with the new pictures too. Swap between the two whenever you like in **Settings & storage → Layout**, without restarting; your books, settings and projects are the same in both.

**New in 2.5:** design the book's own pages ([GitHub issue #11](https://github.com/chunksbabyruth/BookForge/issues/11)). Page Design starts with **Page designs**: lay out every **odd page**, every **even page** and every **chapter title page** once in the page designer, and the whole book uses them - the page number anywhere, in its own font with words before and after it, the chapter's title, running headers, pictures, lines and boxes, in front of the text or behind it. Put the number inside the text and the text flows around it (or goes through it). **Single pages** goes through the book's real pages so you can change any one of them: a change is remembered by the page's words, so it follows its page when the book reflows and is never printed on the wrong page. **Book flow** shows the book in numbers (pages, sheets, signatures, the blank pages that finish the last sheet, the spine) and points at the pages worth a look - a short last page, uneven facing pages, a number over a picture - and **flow fixes** make a page or a spread one line long or short, or start a new page before a paragraph. Books left on Automatic print exactly as before.

**Also new in 2.5: Forgemaster**, a book checker that finishes the book for you. It looks over the whole book with BookForge's own rules (49 checks: details, chapters, page design, pictures, printing and binding, the pages of the last preview, and the spelling of English books), lists everything worth a look with why it matters, and fixes it, one at a time or all at once, with a report of what it changed and an **Undo**. Settings you changed yourself are locked and left alone unless you unlock them. **Finish my book...** sets a book up from four answers (what kind of book, how it's bound, how it's printed, and on what paper), **Make it fit...** aims for a page count, a number of signatures, a spine width or a last sheet with no blank pages, and **Print checklist** says how to print, fold and sew this book. It uses no AI and sends nothing anywhere: the same book always gets the same result. [More below](#what-it-does).

**New in 2.4:** BookForge opens at **Home**, and with a book open Home is that book's overview: **Continue where you left off** takes you back to the step (and the spot) you were on, and the seven steps are listed with what each holds now. Page previews get bigger: the preview column grows with the window and its edge can be dragged, every preview has a **Bigger view** window, and the Preview window can show **two pages side by side**. In the page designer the line a box snaps to (the middle, a margin, an edge or another box) is now shown while you drag, resized edges snap too, and the page grows with the window. Switching steps no longer flashes: each step is made ready before it is shown. Chapters (and contents entries) can be dragged to a new place in their list, and Book Structure shows the contents page as its settings make it. **New in 2.3.1:** nothing is cut off any more in any of the 11 interface languages: rows of buttons wrap instead (the page designer's Undo and Redo were hidden), and the few words left in English are translated. **New in 2.3:** "Chapter Mix" stays a word in Title Case, and the page designer's text boxes grow to fit their words. **New in 2.2:** design the title page and the contents page yourself. Choose **Designed** in Book Structure and the page designer lets you put text, pictures (one can cover the whole page), lines and boxes anywhere; a designed contents page gets its entries and real page numbers filled in, in the fonts, sizes and spacing you choose. The automatic contents page has exact settings of its own too. [See it below](#3-book-structure). (New in 2.1: [your own colours](#dark-light-or-your-own-colours).)

</details>

## Download

**In your browser:** [BookForge Web](https://chunksbabyruth.github.io/BookForge/) needs no download.

### Windows

From the [Releases](https://github.com/chunksbabyruth/BookForge/releases) page, get **BookForge-Windows.zip** (recommended): unzip it anywhere and run `BookForge.exe` inside the folder. A single-file **BookForge.exe** is also there if you prefer, but antivirus programs are more suspicious of single-file Python apps.

No install needed. Until the program is code-signed, Windows may say "Windows protected your PC": click **More info → Run anyway**.

### macOS and Linux (experimental)

Each release also has macOS and Linux downloads, built and checked automatically on GitHub (the same tests as Windows, plus the packaged app's own preview window and a full book made by the packaged app). They still need wider testing on real computers, so please report problems through GitHub Issues.

**macOS:** download `BookForge-macOS-arm64.dmg` for Apple Silicon Macs (M1, M2, M3, M4…) or `BookForge-macOS-x86_64.dmg` for Intel Macs, open it and drag BookForge to Applications. Until the app is signed with a paid Apple Developer ID and notarized, macOS asks you to allow it the first time: open it once, then go to **System Settings → Privacy & Security** and click **Open Anyway**. If macOS says the app is "damaged" and offers only *Move to Trash*, open Terminal and run `xattr -dr com.apple.quarantine /Applications/BookForge.app` once. The DMG includes these steps.

**Linux (x86_64):** `BookForge-Linux-x86_64.zip` is the folder version (extract it and run `BookForge/BookForge`); `BookForge-Linux-x86_64-single-file.tar.gz` holds a single `BookForge` program. Built on Ubuntu 24.04, so it needs a Linux with glibc 2.39 or newer.

**Signing the Mac app properly (for the maintainer):** with an Apple Developer Program membership, add these repository secrets and every build is signed with the hardened runtime, notarized and stapled automatically, so macOS opens it without any warning: `MACOS_CERTIFICATE_P12_BASE64` (your *Developer ID Application* certificate exported as .p12, base64-encoded), `MACOS_CERTIFICATE_PASSWORD`, `APPLE_ID`, `APPLE_TEAM_ID`, `APPLE_APP_SPECIFIC_PASSWORD` (made at appleid.apple.com), and optionally `MACOS_SIGNING_IDENTITY`. Without them the app is ad-hoc signed.

### About antivirus warnings

BookForge is built with PyInstaller, and some antivirus programs wrongly flag PyInstaller apps because other programs (including malware) use the same packaging. Each release is built automatically on GitHub from the public source code in this repository. If Windows Defender still flags a release, please open an issue.

## A tour of BookForge

The pictures below are BookForge 3.2 in the Legacy layout, making J. M. Barrie's *Peter and Wendy* from the free [Standard Ebooks](https://standardebooks.org/ebooks/j-m-barrie/peter-and-wendy) edition. (The page designer and the finished pages show *The Lighthouse Clockmaker*, a short story written and drawn for these pictures.) Each step is one screen; **Back** and **Continue** go through them in order, and **Preview book** works from any of them.

### 1. Import Book

![Import Book: choose or drop a file, and see what BookForge found in it](../../Docs/README%20images/README%20images/screenshots/01-import-book.png)

Choose an EPUB, PDF, Word, text, Markdown or HTML file (or drop it on the window, or paste your own text). BookForge reads it, finds the chapters and tells you what it found: chapters, pictures, words and the formatting in the file.

### 2. Book Details

![Book Details: title, subtitle, author, dedication and an extra front page](../../Docs/README%20images/README%20images/screenshots/02-book-details.png)

The title page's words, a dedication and an optional extra page at the front, with a preview of the title page as you type.

### 3. Book Structure

![Book Structure: the pages before and after the story](../../Docs/README%20images/README%20images/screenshots/03-book-structure.png)

Which pages the book has around the story: title page, "This Book Belongs To" bookplate, dedication, contents, "THE END", lined notes pages and blank pages, and the contents page's spacing, sizes, fonts and leader. The title page and the contents page can each be **Automatic** (from the settings) or **Designed** in the page designer:

![The page designer: a title page laid out by hand, with a picture, text boxes and the properties of the chosen box](../../Docs/README%20images/README%20images/screenshots/14-page-designer-title.png)

![A designed contents page in the page designer: the contents list with its leader dots and page numbers, which BookForge fills in](../../Docs/README%20images/README%20images/screenshots/15-page-designer-contents.png)

### 4. Chapters & Contents

![Chapters & Contents: every chapter BookForge found, with how it starts](../../Docs/README%20images/README%20images/screenshots/04-chapters-and-contents.png)

Every chapter, how it starts and its word count. Rename, skip, reorder or merge chapters, find them again with your own pattern, and edit the contents page.

### 5. Page Design

![Page Design: page size, margins, fonts, chapter styles and page numbers, with a sample page](../../Docs/README%20images/README%20images/screenshots/05-page-design.png)

The size of the finished pages, margins, fonts (14 free book and title fonts are included), chapter openings, drop caps, page numbers anywhere on the page, hyphenation and more, with a sample page that follows every change.

**Page designs** (2.5) are first: **Automatic**, or **Designed** in the page designer for the odd and even pages and for the chapter title pages. The designer's tabs show a real page of your book; "Start from my current settings" begins from exactly what the automatic page prints. The fourth tab, **Single pages**, shows the book's pages from the last preview to change any one of them (or the odd or even pages of one chapter), with flow fixes, and **Book flow...** shows every page in spreads with the signatures and the flow checks. A design can be saved (**Save design...**) and used in another book.

### 6. Book Editor

![Book Editor: a word-processor-style editor for every chapter and page](../../Docs/README%20images/README%20images/screenshots/06-book-editor.png)

Edit any chapter, and the front and back pages, like a word processor: fonts, sizes, bold, italics, colours, alignment, pictures, find and replace. Your source file is never changed.

### 7. Print & Export

![Print & Export: binding layout, printer paper, marks, cover and the files to make](../../Docs/README%20images/README%20images/screenshots/07-print-and-export.png)

How the book will be printed and bound: folio, quarto, octavo or sextodecimo signatures (or perfect binding), the paper that goes through your printer, fold, cut and sewing marks, the cover, and which files to make. **Generate printing files** makes them all at once.

### Preview before printing

| The book's pages | The printing sheets | The cover |
|---|---|---|
| ![A page of the book in the preview](../../Docs/README%20images/README%20images/screenshots/08-preview-book-page.png) | ![A printing sheet in the preview](../../Docs/README%20images/README%20images/screenshots/09-preview-printing-sheet.png) | ![The wraparound cover in the preview](../../Docs/README%20images/README%20images/screenshots/10-preview-cover.png) |

**Preview book** typesets the whole book with the same code that makes the printing files, so what you see is what will print: the pages, the folded printing sheets and the wraparound cover.

### What comes out

![The first pages of the printed book: title page, dedication, contents and chapter 1](../../Docs/README%20images/README%20images/example-output/book-first-pages.png)

![Two facing pages of the book](../../Docs/README%20images/README%20images/example-output/book-spread.png)

![Both sides of one printing sheet, ready to fold](../../Docs/README%20images/README%20images/example-output/printing-sheet-both-sides.png)

![The wraparound cover: back, spine and front](../../Docs/README%20images/README%20images/example-output/cover-laid-flat.png)

These are the real PDFs BookForge made for *The Lighthouse Clockmaker*: the book's pages, both sides of a printing sheet (pages arranged so that the folded sheets come out in order), and the wraparound cover with your own pictures.

### Dark, light or your own colours

| Dark mode | Light mode |
|---|---|
| ![BookForge in dark mode](../../Docs/README%20images/README%20images/screenshots/05-page-design.png) | ![BookForge in light mode](../../Docs/README%20images/README%20images/screenshots/light-mode/05-page-design.png) |

![Customize colours: ten colours, 15 swatches each, a HEX box and a live picture of what each colour changes](../../Docs/README%20images/README%20images/screenshots/11-customize-colours.png)

**Settings → Appearance** has Dark mode, Light mode and **Custom colours** (new in 2.1). **Customize colours…** changes the ten colours of the window, each from 15 swatches or your own HEX value, and every change shows at once. The picture on the right points out what the colour you are changing affects.

| Your own colours in the colour window | …and in the whole window |
|---|---|
| ![The colour window with a custom set of colours](../../Docs/README%20images/README%20images/screenshots/12-customize-colours-custom.png) | ![BookForge in custom colours](../../Docs/README%20images/README%20images/screenshots/13-custom-colours-page-design.png) |

Every screenshot is also in light mode, in [`screenshots/light-mode`](../../Docs/README%20images/README%20images/screenshots/light-mode).

## The window

- **Seven steps, in order:** Import Book, Book Details, Book Structure, Chapters & Contents, Page Design, Book Editor and Print & Export, in the steps bar at the top and in the sidebar on the left (Ctrl+1 to Ctrl+7). **Home** has the Guided and Advanced choices, the first-book walkthrough and your recent projects. **Back** and **Continue** at the bottom go through the steps; **Preview book** (Ctrl+P) and **Generate printing files** (Ctrl+G) work from any step.
- **The sidebar** shows the open step's sections: click one (or use Up/Down and Enter) to go straight to it; the section you are reading is marked. Collapse the sidebar to a narrow rail with **«**, or drag its edge to make it wider.
- **Guided or Advanced:** Guided says under each step's heading which step it is, whether it is required, recommended or optional, what to do and a recommended start, with a **Next** button, and keeps the less common settings in closed sections (a closed section says how many of its settings you changed). Advanced opens every section. Both change the same settings, and switching never changes your book.
- **First book walkthrough** (on Home, the sidebar card or the Help menu): eight short stages from importing a book to generating the printing files. It explains each stage and takes you to its step; it never changes a setting, and it only opens when you ask for it.
- **Help where you need it:** a **?** beside settings explains the bookbinding words (imposition, signature, folio, quarto, octavo, sextodecimo, flyleaf, bookplate, inside margin, bleed and trim, duplex printing and more) with a drawing; **F1** explains the setting you are in; **Help** has topics, the terms with their drawings, the keyboard shortcuts and a search.
- **Light, dark or your own colours:** dark (the default) or light, with the button at the top right; every screen, window and menu follows it. **Settings → Appearance → Custom colours** (2.1) lets you choose the ten colours of the window yourself - app background, main and raised surfaces, selected panel, primary and secondary text, primary action, the occasional gold, borders and the page preview - each from 15 swatches or your own HEX value, with a live picture that shows what each colour changes. One set is built on dark and one on light; Reset to Default Colors puts a set back. Your colours never change the book itself.
- **BookForge in 11 languages:** English, Chinese (Simplified), Spanish, Hindi, Portuguese (Brazil), Bengali, Russian, Japanese, Western Punjabi (Shahmukhi), Turkish and Vietnamese (**Settings & storage → Interface language**). The translations are machine-made and are being checked by native speakers.
- **Drop a book file** anywhere on the Import Book step to read it (the same as **Browse…**).
- **Previews that say what they are:** each step's preview is marked *Sample* until you make a preview of your real book; then it shows the exact printed page.
- **Your folder is safe:** the printing files are made in a temporary folder and checked, and go into your folder only when every one of them is finished. If anything fails, your folder is left exactly as it was and the message names the step that stopped. When files of the same names are already in the folder, BookForge asks first: **Replace existing files**, **Choose another folder** or **Cancel**.

## What it does

- **Keeps the text word for word.** Italics, bold, strikethrough, underline, lists, poetry line breaks and footnote numbers carry over; only invisible typesetting characters are tidied.
- **Word, Markdown and text files:** Word documents keep superscripts and subscripts, text shown in capitals, symbols inserted with *Insert > Symbol*, footnotes (at the foot of the page in the print PDF, after their paragraph elsewhere), endnotes (at the end), text boxes, page breaks, links' words and every Unicode letter. Markdown keeps headings (also underlined ones), emphasis, quotes, lists, code blocks, tables, links' words, pictures on a line of their own (with *Include pictures from the source*) and simple HTML tags. Text files saved as UTF-8 or UTF-16 (Notepad's "Unicode"), and older Windows Cyrillic / KOI8-R / Windows Greek files, are read with the right letters (the log says which); a text file has no colours or fonts, so none are made up.
- **PDF files, two ways:** *Keep the pages as they are* prints the PDF's own pages and arranges them for binding (any PDF, scanned ones too; pages of different sizes or turned sideways are fitted, never stretched). *Rebuild as an editable book* reads the text out of the PDF (with bold, italics, headings, lists and pictures, leaving out page numbers and running heads) so you can edit it and change its fonts and layout like any other book. Scanned PDFs have no text to read: tick **Recognize text in scanned pages (OCR)** and BookForge reads their words with Tesseract, a free OCR program, when it is installed on your computer (BookForge offers it when it meets a scanned PDF and says how to install Tesseract when it isn't there; it is never needed for anything else, nothing is downloaded and the PDF itself is never changed; Language: Automatic reads in the book's language). A PDF that already has OCR text (a hidden layer over scanned pages) is read from that text without the page pictures, so nothing prints twice; pictures cropped in the PDF come in cropped and in their place; footnotes are kept as footnotes (the log names any note whose number isn't found); pages without text are named in the log.
- **Keep the source's look (optional):** words the source set in another font, size or colour, and centred, right-aligned or indented paragraphs, look that way in the book too, for Word, EPUB/HTML and rebuilt PDF files, including speakers' colours from an AO3 work skin or a page's own styles (a site's own colours, such as a dark-mode page, and near-white text are never printed). Normal text follows your own layout settings.
- **Web pages:** an AO3 work page saved from the browser (*Save Page As*) or copied whole and pasted is read without the site around the work (menus, kudos, comments, the comment box, the footer), keeping the title, author, tags, summary, notes and chapters; untick *Remove Gutenberg / Standard Ebooks / AO3 boilerplate* to read such a page whole. Chats, text messages, e-mails and forum threads made of boxes keep every word in reading order, with names and times the page shows on lines of their own kept apart. With **Include pictures from the source** (off as standard), a page's PNG, JPEG, WebP and GIF pictures (saved with the page or inside it) are printed where they are in the text; an animated GIF prints one still frame and keeps its animation in the EPUB. Pictures on the internet are never downloaded: the log names any picture that couldn't be included.
- **Finds chapters automatically** from EPUB headings (checked against the book's own contents list), "Chapter 1" lines, Markdown `#` headings, ALL-CAPS lines or your own pattern. The **Chapters & Contents** step shows every chapter, how it starts and its word count. You can rename, skip, reorder or merge wrongly split chapters before building, and your edits are never thrown away without asking: merging keeps a page number typed for the merged chapter's contents entry (it moves to the chapter it joins), and when both chapters have a different typed number you choose which one stays or cancel the merge.
- **Edit your book like a word processor:** the **Book Editor** step lists your chapters (add, rename, delete, reorder) next to a Word-style editor: type and delete text, bold, italic, underline, strikethrough, superscript/subscript, any font (included, installed or your own), size, colour, paragraph styles (heading, quotation, list, poetry, section break, author's note), alignment, indent and spacing, undo/redo, find & replace. **Preview this chapter** shows it on the page; the preview's **Edit this chapter** jumps back. Your source file is never changed: not by editing, saving a project or making the book (if a file BookForge makes would have the source's own name, it is saved with " (BookForge)" added).
- **Pictures:** **Insert picture…** puts a picture (PNG, JPEG, GIF, BMP, TIFF or WebP) where the cursor is, shown as a small copy in the text. Double-click it to choose its size (it keeps its shape), alignment, and whether it sits in the text, on a page of its own, or fills the whole page edge to edge. The picture window tells you how sharp it will print.
- **Edit the front and back pages too:** the Book Editor list also has the **front pages** (title page, bookplate, dedication, extra front page, work info, summary, author's notes, contents, text before chapter 1) and the **back pages** ("THE END", end pages such as an afterword or acknowledgements, the Notes pages and the back-cover text). Edit them like a chapter: words, fonts, sizes, bold, italic, underline, colours, alignment, indents and space above, plus pictures on the extra front page, the text before chapter 1 and the end pages. A page you haven't changed is made from your settings exactly as before, and **Back to automatic** undoes your changes to a page. The title page's words are the Book Details fields, so changing a line in either place changes both, and the title page still follows Page Design → *Titles*. The contents show one line per entry: rename or format a line, add a line for a new entry, remove a line to hide an entry, **Move up / Move down** to reorder, **Indent +** for a sub-entry, and click a page number to type your own (the chapter itself never moves). Edited pages are saved in projects and reach the preview, the print PDF, the printing sheets, the cover (back-cover text) and the EPUB, Word, web page and text files, in the same order as the print PDF. What a format can't hold is said in the printing notes instead of being left out quietly: the bookplate is a print page (print PDF and Word), the Notes pages are lined pages for printing only, the EPUB, web page and text file have no page numbers (page numbers typed for the contents are in the print PDF and Word; Word fills in the real ones when it updates its fields) and the text file has no pictures. Pages read from the source (work info, summary, notes, contents) go back to the source's version only when you read the source again (BookForge asks first); your own pages stay.
- **Edit the contents page:** **Edit contents…** (Book Structure) renames, reorders, hides or adds entries and lets you type a page number. Page numbers you don't type are worked out from the real layout every time, numbers you type are never replaced (the log tells you if one doesn't match), and every contents page has its page number. Automatic spacing keeps the last few entries from sitting alone on a page. **Fit contents on one page** (off as standard) puts a long contents list on one page: less space between entries first, then tighter lines, then slightly smaller contents type (never below 8 pt or 70 % of the body text size), then less space under the heading. No entry is left out or cut, long titles wrap and the page numbers stay on the right; when the list can't fit at a readable size, the contents take the pages they need as usual and BookForge tells you (before you make the book, too), with what you can do about it. It changes only the contents page of the print PDF, the preview and the printing sheets; the chapters and their text are not touched.
- **Design the book's pages** (2.5, Page Design → Page designs): every odd page, every even page and every chapter title page laid out once in the page designer - the page number as an item placed anywhere (its font, size, words before and after, a line above it; the text flows around it or goes through it), {chapter}, {part} and {page} in text boxes, the chapter's number line, title and sub-heading in boxes of their own with "Text starts here", pictures, lines, boxes and a background colour, each in front of the text or behind it and on the kinds of page you choose. The text area is the margins, mirrored on even pages. **Single pages** changes any one page (found again by its words after a reflow; a change whose page moved to the other side or is gone is listed, never printed on the wrong page), the odd or even pages of a chapter, or every page of its kind; **flow fixes** run a page or a spread one or two lines long or short, or start a new page before a paragraph (the Book Editor too). **Book flow** gives the book in numbers and the checks worth a look. The Word document gets the odd and even designs as its headers and footers.
- **Pictures your way** (3.0): 14 ways to place a picture, from text round its own shape to a picture over two pages, with words on it, soft or faded edges and more. Right-click a picture in Book Editor.
- **Two layouts** (3.0): Experimental (your real page in the middle, a search box, styles from pictures) and Legacy (the window of 2.5), swapped at any time in Settings & storage → Layout.
- **Forgemaster** (2.5: Home, File menu, Page Design → Page designs, and the Preview window's *Check this book...*): checks the book and fixes what it finds. The first time it is used on a book it explains what it does and offers to save a copy of the project first; test it on a copy before using it on a book you've set up carefully. Each thing it finds says why it matters and where it is (**Go there** opens the step and outlines the setting), with **Fix** (the setting it changes is listed), **Leave as it is**, or **Unlock and fix** for a setting you changed yourself. **Run Forgemaster** fixes everything it can, makes the preview and checks again (up to three times), then shows a report; **Undo the last run** puts the settings back. A fix sets what it needs along with it so it doesn't cause another problem (a bigger type size gets more line spacing too), never a setting you set yourself, and says what may need a look when that can't be avoided; after a change, the page checks of the last preview stay listed (greyed, with **Update preview**) instead of disappearing, and a fix made with an up-to-date preview makes it again. It changes BookForge settings only (margins, type size, contents page, signatures, hyphenation...) and flow fixes (a page run a line or two long to take back a chapter's short last page, or to make facing pages end level); it never changes the words of the book or anything you made yourself: your page designs, single-page changes, edited contents or your own pages get advice instead. **Spelling...** (English books) lists the words in small letters that aren't in BookForge's word list of about 260,000 English words (from the English Speller Database, formerly SCOWL), where each one is, and lets you mark the right ones for this book or for all your books; nothing is ever changed. **Finish my book...** (four questions, with the settings it would change shown before you use them), **Make it fit...** (pages or fewer, at most so many signatures, a spine at least so wide, no blank pages on the last sheet: it tries small changes to the type size, line spacing, margins and chapter starts, and when the goal can't be reached it shows the closest try), **Print checklist** (how to print, fold and sew this book; copy it or save it as text) and **Your settings...** (the settings locked as yours). What Forgemaster left, and why, goes in the printing notes.
- **Design the title page and the contents page yourself** (Book Structure → *Designed*): the page designer shows the page at its trim size with its margins. Put text boxes anywhere ({title}, {author}… are filled in from Book Details; any font, size, colour, alignment and line spacing), pictures (one can fill the whole page edge to edge), lines and boxes; drag, resize with the handles, nudge with the arrow keys or type exact sizes; undo and redo. A designed contents page has a contents list whose page numbers BookForge fills in from the real layout (with leader dots, a line, your own character or none, the number at the edge or after the title, links to the chapters), single entries placed anywhere, and an entry can have its own size, colour, space above, indent or no number. A list longer than its box continues on more pages with the same design, or is made smaller to fit. What the designer shows is what prints; **Automatic** brings the settings back (the design is kept). The e-book, Word document and web page get a designed title page as a picture.
- **The contents page's own look** (Book Structure → *Contents page*): the entries' and page numbers' fonts, the space between entries in points, the indent under a part, the heading's font, size and the space under it, a line or your own character instead of the dots, and the page number at the right edge or just after the title. Each starts at automatic, which looks exactly as before.
- **Save your work:** **File → Save project** keeps the book with every edit, picture and setting in a `.bookforge` file; **Open project** brings it all back. BookForge asks before closing with unsaved edits.
- **Preview before printing:** **Preview book** shows every page exactly as it will print, typeset by the same code as the final files, plus the folded printing sheets when imposition is on. Nothing is saved until you click **Generate printing files**.
- **Progress and Cancel:** while a preview or the printing files are being made, the status line shows the page reached and the time so far, and **Cancel** stops it (a cancelled preview saves nothing; a cancelled build leaves the output folder as it was). Very long paragraphs, such as chat logs or poems joined with line breaks, are typeset in about the same time per page as ordinary text.
- **Builds the whole book:** title page, "This Book Belongs To" bookplate, dedication, an extra intro page, a contents page with real page numbers, chapter headings, "THE END" and lined notes pages.
- **Title and heading placement** (Page Design → *Titles: alignment & position*): the title page block (title, subtitle, author, credit) left, centred or right, how far down the page it starts, and the book title's size; chapter titles (number line, title, subtitle, ornament, and the headings BookForge adds such as Contents) left, centred or right, and how far down the page a chapter starts; part titles' alignment, position and size. The standard values print exactly as before. Headings inside your text keep their own alignment. The same settings reach every format: the Word document puts the titles in the same places on its pages as the PDF; the EPUB and web page use the same alignment and sizes, with each position turned into space above the title (a screen has no fixed page height); the plain text file has no layout. The front cover has its own **Cover title alignment** (standard: the same as the title page) and **Cover title position** (Print & Export → *Book cover*), because its title, subtitle and author are laid out differently from the title page.
- **Page numbers your way** (Page Design → *Page numbers & headers*): **Position** — bottom or top, left, centre or right, the outside edge, or halfway down the outside edge (left on left-hand pages, right on right-hand pages, by the page's place in the book, never its place on a printer sheet), or a **Custom position**: the middle of the number at a point you type in % of the whole finished page, across from the spine (fold) edge and down from the top, with a small picture of a left and a right page and the place in inches. **Mirror on facing pages** (standard) measures from the spine on every page, so left and right pages mirror each other; untick it for the same place on every page, measured from its left edge. For a point inside the text area, choose under **When the number is inside the text area**: **Not allowed: keep it in a margin** (the standard; such a point is refused), **The text goes through it** (the number prints over the text; the text is not moved) or **The text flows around it**: the text then runs beside the number on the wider side and at full width above and below it, a clearance you choose (6 pt as standard) away from it, with the lines beside it on the same baselines as the rest; where less than **Narrowest text beside it** (1.5 in) is left, the text continues below the number. Pictures, tables and drop capitals never go beside a number (they keep their size and go below it), and a page that needs its whole text area (a picture on a page of its own, something taller than the room above and below the number that can't be split) has no number there - the printing notes name it. This is in the print PDF, the preview and the printing sheets; it is off as standard. **Numerals** — Arabic 1, 2, 3 (standard, exactly as before), lowercase or uppercase Roman numerals (iv, ix, xl, xc, cd, cm…, up to 3999), **custom digit images** (a folder with a picture for each digit 0–9, put side by side: page 128 = the pictures of 1, 2 and 8, one size, lined up on their bottom edge, with the spacing you set) or **custom whole-number images** (a folder with one picture per page number, such as Cistercian numerals where 128 is a single glyph; file names by a pattern like `{number}.png` or `{number:4}.png`, worked out for you; numbers 1–9999, no zero). Folders are checked when you choose them and you see a sample; only the pictures of the pages being printed are read; a missing or damaged picture prints that page's number as 1, 2, 3 with a warning that names the pages. The numbers are in the preview, the print PDF and the printing sheets (and the contents page); which pages have a number, where numbering starts and the Roman front matter are unchanged. The ten digit pictures are kept in saved projects; a whole-number folder is found again when it was moved together with the project, otherwise BookForge says it isn't there. Word gets Roman numerals and left/centre/right, not pictures, the middle of the edge or a custom point (a custom number is centred in Word's header or footer; the printing notes say so).
- **Blank pages at the beginning and end** (Book Structure step): any number from 0 to 500 of truly blank pages before and after the book. They are real pages of the book, folded into the signatures like any other page, with no page number or running head; the book's own page numbers are not shifted by them. Signature padding and flyleafs are separate and still added as before. They are in the print PDF, the printing sheets and the preview; the EPUB, Word, web page and text files leave them out.
- **Typography:** 14 free book and title fonts included (see *Fonts* below), any installed font, or your own font files (**My fonts…**: choose one file and BookForge finds the family's Regular, Italic, Bold and Bold Italic in the same folder) (Regular / Italic / Bold / Bold Italic, OpenType included), with separate fonts for body text, headings and drop caps. Hyphenation in 20 languages with your own dictionary for invented words, and no widows, orphans or one-word last lines.
- **Book page size and layout:** the **Book page size** (Page Design step) is the size of each finished page of the book: 34 sizes plus custom (US trade sizes such as 5 x 8, 5.5 x 8.5, 6 x 9 and 6.14 x 9.21 in; A4, A5, A6; ISO B4, B5 and B6; JIS B5 and B6; the traditional British octavo and quarto sizes and A- and B-format paperbacks), mirrored margins, drop caps 2–5 lines tall with rules for opening quotation marks, ornaments, running headers, and several page-numbering styles.
- **Section breaks:** recognises the markers your text uses (`***`, `~`, `o0o`…) and centres them.
- **Fanfiction downloads (AO3, FanFicFare):** optional work-info and summary pages, and author's notes set apart, kept as written, left out, or **collected at the end of the book** (an *Author's Notes* section after the story, each chapter's notes under its name, in the contents too).
- **Footnotes at the foot of the page** (Page Design → *Footnotes*): the footnotes of Word files and rebuilt PDFs are printed in smaller type under a short rule at the foot of the page their paragraph ends on (the next page when that one is full); a note longer than two fifths of a page, or a book whose text flows around the page numbers, keeps its notes after their paragraph. *After their paragraph* gives the layout of earlier versions. The e-book, Word file and web page keep them after their paragraph.
- **Other writing systems in the PDF:** Hindi and Bengali are shaped (conjuncts and vowel signs joined, with HarfBuzz), Arabic, Shahmukhi and Hebrew are joined and set right to left (numbers and Latin words in their right order), and Chinese and Japanese lines break by their own rules (no closing mark at the start of a line, no Latin word cut) and are justified. It needs a font with those letters on the computer. With a book language chosen, BookForge's own words in the book (CONTENTS, THE END, Notes, the bookplate line...) are in that language in every format; Auto keeps them English.
- **Never prints black boxes.** Characters missing from your font (accented Greek, Hebrew, symbols, CJK) are drawn with another installed font that has them.
- **Removes boilerplate** from Project Gutenberg, Standard Ebooks and AO3 files.
- **Settings & storage** (top right) shows where BookForge keeps its files, lets you clear them, and lets you choose your own fonts folder.
- **Update check:** **Check for updates** (top right) asks GitHub for the newest published release and shows what's new with a link to its download page. BookForge also checks quietly when it starts (you can turn this off in Settings & storage). It only reads the version number and notes: nothing is downloaded or installed.

### Binding (imposition)

Everything needed to print a book for hand binding, built in:

- **Layouts:** folio, quarto, octavo, sextodecimo, small multi-signature layouts and the one-sheet zine
- **Signatures:** booklet, perfect bound, standard, or custom sizes, plus flyleafs. Custom sizes (for example `4, 4, 6, 6` sheets) are used in that order and only as many as the book needs (the last size repeats when the list runs out); each signature keeps its size, so only the last one is completed with blank pages. Sizes are whole numbers of sheets separated by commas; anything else (such as `4.5`) is pointed out before a preview or build instead of being guessed. The printing notes say how many blank pages complete the last sheet or signature, count flyleafs separately, list the blank pages you added and the pages the layout leaves blank on purpose (left-hand pages before right-hand chapter starts, the back of the cover picture) apart from the padding, and name any signature that holds only flyleaf pages
- **Checked for empty pages:** every book BookForge makes is checked for pages with nothing printed on them that no setting asked for (asked for: blank pages at the beginning or end, the left-hand page before a right-hand start, the back of a front cover picture). If one turns up, the preview, the log and the printing notes name the page, so you can check it before printing
- **Pages:** page range and page rotation
- **Page placement:** scaling (*Keep proportional* fits the page inside the margins without changing its shape, *Stretch to fit* fills the space inside the margins, *Original size* never scales), position (*Centered* or *Snug against binding edge*), fore-edge, binding, top and bottom margins, and offsets that move every page toward the fore-edge or the top (negative: toward the spine or the bottom). Everything is in points (72 pt = 1 inch). A page bigger than its space is cut off at the edge of its space, never printed over its neighbours, and the printing notes say so
- **Adjust page placement…:** a live view of a printing sheet drawn to scale, with the book's real pages, the margins and the spine, and the measurements of the page you click (sizes, scale, position and the white space on every side, in points). It changes as you change any setting; drag a page, or use the arrow keys, to set the offsets. The printing files use exactly the same placement
- **Marks:** fold lines, cut lines, spine edge marks, signature order marks and sewing marks - and **guillotine marks** (off as standard): BookForge measures the ink of every page (text, page numbers, pictures, colour) and marks the furthest you can cut the sewn book at the fore-edge, head and tail while staying a clearance you choose (9 pt as standard) away from the ink of every page: one cut for the whole book, never at the spine. The marks are small ticks in the strip the cut removes, on the outside of each signature's outer sheet; an edge where some page's ink is closer to the paper edge than the clearance gets no mark, and the printing notes name the pages (and warn when a cut would reach the kettle stitch). Two more marks for the page's own head and tail at the fore-edge: **Page edge marks at the fore-edge** (short ticks, the mirror of the spine's) and **Head and tail cut lines across the sheet**; neither is drawn where the page reaches a fold or the paper edge. All three are for the folded layouts.
- **Printing:** duplex or single-sided printing, and aggregated and/or per-signature files
- **Printer paper size:** the **Printer paper size** (Print & Export step) is the sheet of paper that goes through your printer, with the book pages arranged on it: 68 paper sizes, at their exact standard sizes (US Letter, Legal, Tabloid, Ledger, ANSI C to E; ISO A0 to A10 and B0 to B10; JIS B0 to B10; SRA3, SRA4 and Super B / A3+; Arch A to E1; foolscap, ID card, book and paperback sizes) or a size of your own: tick **Use a custom printer paper size** (Printer paper size then says Custom; untick it to go back to the paper you had). The chosen paper's size is shown next to it in the **display unit for paper selection** (inches, millimetres, centimetres or points); a custom size is typed in that unit (decimals allowed), keeps its real size when you change the unit, and is checked (more than 0, at most 200 inches a side) before anything is made

### Output formats

- Print-ready PDF (pages in reading order, with clickable bookmarks)
- Imposed PDF for binding
- Wraparound cover with your own front and back pictures (fill or fit the panel, title over the picture if you like), a spine width estimated from your paper weight or typed in after you measure, and a cover view in the preview
- EPUB, Word (.docx), HTML and plain text

Full printing and perfect-binding instructions are under **Help** in the program.

## Fonts

**Included** (SIL Open Font License 1.1, original files from [Google Fonts](https://github.com/google/fonts)):
Alegreya, Baskervville, Crimson Pro, EB Garamond, Gelasio, Libre Baskerville, Libre Caslon Text, Literata, Lora and Source Serif 4. For titles: Cinzel, Cormorant Garamond, IM Fell English and Playfair Display.

**Licences:**
- **In the repository:** each font's own licence is in `fonts/<font>/OFL.txt`, unchanged from Google Fonts.
- **In the program:** the licences ship inside it (`_internal\fonts\<font>\OFL.txt`) and can be read under **Help → Fonts & licences**.

**Reserved font names:** Libre Baskerville, Lora and Playfair Display declare one.

**Original static files:** every family ships with its original static Regular, Italic, Bold and Bold Italic files, as published on Google Fonts, used unchanged. Where those came with a licence worded differently from the repository copy, it ships verbatim as `fonts/<font>/OFL-static-files.txt` next to `OFL.txt`. Both appear under Help → Fonts & licences. The Source Serif 4 static files carry their copyright notice inside the font files themselves ("© 2014 - 2021 Adobe Systems Incorporated … with Reserved Font Name 'Source'"); the `OFL.txt` beside them also has a copyright line.

**How bold is made:** most included fonts are also variable fonts. When a font folder has no static file for a style, BookForge makes a static Bold or Regular instance on your PC the first time you use it. Each instance gets a neutral internal name ("BFInst…"), never a reserved font name. If original static files (for example `Lora-Bold.ttf` from a Google Fonts download) are in `fonts/<font>/`, they are used exactly as they are. Missing styles are never faked: Cinzel has no italic, and IM Fell English has no bold.

**Commercial fonts can't be included:** Garamond, Palatino Linotype, Book Antiqua, Georgia, Baskerville, Caslon, Minion Pro, Bembo and Sabon. Several come with Windows or Microsoft Office. They appear in the font lists automatically once installed. You can also put font files in your fonts folder (Settings & storage) or add them with **My fonts…**.

## Where BookForge keeps its files

- **Settings and font caches:** `%APPDATA%\BookForge` (on macOS and Linux: a `BookForge` folder in your home folder). You can open it, or clear it, from **Settings & storage**. Deleting this folder is safe.
- **Books you make:** `Documents\BookForge Books`, unless you choose another folder on the Print & Export step.
- **Your extra fonts:** `Documents\BookForge Fonts`, unless you choose another folder in Settings & storage.

## Versions and releases

Versions go up by 0.1 for each minor update (1.5.0, 1.6.0, 1.7.0, 1.8.0 ...), by 0.0.1 for a bug-fix or small feature update (1.5.1, 1.8.1), and to the next whole number for a big update (2.0.0). To publish one, set `APP_VERSION` in `bf_core.py` (and the numbers in `version_info.txt`), commit, then push a matching tag:

```
git tag v3.2.0
git push origin v3.2.0
```

GitHub then runs the tests, builds the program, checks that the fonts, their licences and the preview engine are inside it, and attaches `BookForge-Windows.zip` and `BookForge.exe` to that release; the macOS and Linux workflow attaches its packages and the release notes to the same release. Check that the tag matches `APP_VERSION` before pushing it (the workflows don't check). **Run workflow** on the Actions tab also works: with the release tag left empty (the standard) both workflows only build and test, and their files stay downloadable from that run; type a tag and they attach the files to that release (the Windows build makes the release if it doesn't exist yet).

The release text is `.github/release-notes.md`, and `CHANGELOG.md` has the full list of changes: change both for a new version.

**BookForge Web** is in [`web/`](../../web) and uses the app's own engine files. Every push to `main` builds it, makes books with it in Chrome, and publishes it with GitHub Pages only when that worked.

## Command line

```
BookForge.exe --cli "book.epub" "C:\output folder" [preset.json]
```

## Building from source

Requires Python 3.10+ on Windows.

```
pip install -r requirements.txt
python BookForge.py              # run it directly
build_exe.bat                    # or build the program folder (appears in dist\BookForge)
```

| File | Purpose |
|---|---|
| `BookForge.py` | the window and command-line mode |
| `bf_core.py` | reads source files, detects chapters, keeps text verbatim |
| `bf_pdf.py` | typesetting: fonts, margins, page numbers, contents, font fallback |
| `bf_folio.py` | page numbers: Arabic / Roman numerals, digit and whole-number pictures, positions |
| `bf_export.py` | cover, EPUB, DOCX, HTML, TXT |
| `bf_edit.py` | the editing model: paragraphs ⇄ formatted text, project files |
| `bf_build.py` | the one-click build pipeline |
| `bf_impose.py` | imposition: layouts, signatures, marks, paper sizes, page placement (one function places the pages for both the PDF and the placement window) |
| `bf_placement.py` | the Adjust page placement window |
| `bf_pdfin.py` | PDF files as sources: pages kept as they are, or text rebuilt into an editable book |
| `bf_ocr.py` | scanned PDF pages read with Tesseract, when it is installed |
| `bf_script.py` | shaping, right-to-left order and Chinese / Japanese line breaking in the PDF |
| `bf_pictures.py` | pictures: reading, converting, sizes, cover pictures |
| `bf_keepfmt.py` | keeping the source's own fonts, sizes, colours and alignment |
| `bf_update.py` | the update check (reads GitHub's newest release; downloads nothing) |
| `bf_fonts.py` | font discovery, custom families, OpenType conversion |
| `bf_theme.py` | the colour theme: Tk styles for dark and light |
| `bf_ui_tokens.py` | the design tokens: every colour, size and font of the interface, both themes, with a contrast check |
| `bf_colors.py` | your own colours (2.1): the ten colours, their swatches, the Custom themes made from them |
| `bf_ui_colors.py` | the Customize colours window and its live picture of the window |
| `bf_ui_kit.py` | basic controls (buttons, fields, switches, cards, help buttons, dialogs) |
| `bf_ui_shell.py` | the window's pieces: icons, rounded cards, steps bar, sidebar, page lists, tiles, scrolling step pages |
| `bf_help.py` | the help: bookbinding terms with drawings, the **?** pop-ups, F1, the Help window and its search |
| `bf_i18n.py` | the interface languages (the translations are in `locales/`) |
| `bf_matter.py` | the front and back pages (title page, bookplate, dedication, contents, THE END, notes pages) |
| `bf_emoji.py` | emoji kept in the text and drawn as colour pictures in the PDF |
| `tests/` | regression tests: `python tests/test_impose.py`, `test_preview.py`, `test_editor.py`, `test_chapters.py`, `test_build.py`, `test_page_placement.py` and the others in the folder. Tests that need real books look for your own copies in `tests/inputs/` (never committed) named `ao3_story.epub`, `ao3_oneshot.html`, `gutenberg.epub` and `standard_ebooks.epub`, and skip themselves when they're missing |

## License

MIT © 2026 ChunksBabyRuth. See [LICENSE](LICENSE). Built with ReportLab, pypdf, Beautiful Soup, Pillow, python-docx, pyphen, fontTools, pypdfium2 (preview; BSD-3-Clause / Apache-2.0), tkinterdnd2 with tkdnd (dropping files on the Import Book step; MIT / BSD-style) and PyInstaller, each under its own license. Forgemaster's English word list is made from the English Speller Database (ESDB, formerly SCOWL; © Kevin Atkinson), whose copyright notice is in `dictionaries/README.txt` and ships with the program.

Please only print books you're free to reproduce, such as public-domain works, openly licensed works, or your own writing.
