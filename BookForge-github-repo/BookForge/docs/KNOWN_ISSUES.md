**BookForge 3.1.0 — known issues and what still needs checking**

Updated 2026-12-28, for the fixes after the 3.1.0 release (the bug hunt of 2026-12-25 to 28). Problems that were found and fixed are in the changelog; this list is
what is still open. Please report anything else through GitHub Issues.


**Checks that depend on the computer** (the whole test suite runs on GitHub's Windows, macOS and Linux machines)
- The window tests compare the printed pages with records made on Linux only where the computer draws the
  characters BookForge's fonts don't have (Chinese, Arabic, emoji...) with the same fonts as the record computer.
  On Windows and macOS the test checks that the PDF is made with the right page size and says why the pages
  aren't compared.
- On a computer with no font for Chinese, Japanese, Hindi, Bengali or Shahmukhi, the tests skip the checks that
  print those letters (BookForge's log then says the letters aren't in any installed font). The Linux workflow
  installs FreeFont and WenQuanYi Zen Hei, so they are checked there.
- On a Mac, Shahmukhi is drawn with Geeza Pro, which gives back only some of its letters as text: copying text
  out of such a PDF can lose letters, and the test can't read the letters' order back (it says so).
- The workflows set GitHub's Windows and Mac screens to 1920 × 1080 for the window tests (they start at
  1024 × 768).

**Still needs a check on Windows or macOS** (things the tests can't show)
- Find & replace with an emoji in the text: fixed and tested with Tk 8.6 on Linux; the Windows and macOS builds
  have their own Tk.
- Generate printing files while one of the PDFs is open in a PDF viewer on Windows: BookForge should say the file
  couldn't be replaced and leave the folder unchanged (tested on Linux by making the file impossible to replace).
- Drag and drop of a file onto Import Book in the Windows and macOS programs (the Linux program was checked; the
  Windows build has no automatic check of the drag-and-drop library).
- The sidebar, the steps bar and the long labels at Windows' 125 %, 150 % and 175 % display scaling (checked at
  125 %, 150 % and 200 % on Linux).
- Windows high-DPI awareness and the macOS Quit menu (the same code as before 2.0; only checkable there).
- Bengali in the interface on Windows (Hindi, Bengali and the other scripts need a font with their letters).
- Custom colours (2.1.0): each change redraws the window, as switching dark / light does; on a slow computer that
  takes about a second. Checked on Linux; "More colours..." opens the computer's own colour picker.
- Steps opening faster (2.2.0): in the first seconds after BookForge starts it gets each step ready in the
  background, one at a time; a click in those seconds can wait for the step being prepared (up to about a second
  on a slow computer), as the first visit to a step used to. Measured on GitHub's Windows machine; please say if
  your computer behaves differently.
- Texts in the 11 languages (2.3.1): every step and window was checked for cut-off words with Linux's fonts on a
  1440 x 900 and a 1366 x 768 screen (tests/test_fixes_231.py, which GitHub runs on Windows and the Macs too, at
  1920 x 1080). At Windows' 125 % - 175 % scaling, rows wrap the same way, but that was checked on Linux only.
- The page designer (2.2.0) on Windows and macOS: dragging, the handles and the arrow keys were checked on Linux;
  the page is drawn by the same code as the PDF on every system.
- Switching steps (2.4.0): on Windows the pages' area isn't painted while the next step is made ready, then it is
  painted whole. Measured on GitHub's Windows machine with screen grabs every 30-40 ms: 2.3.1 showed 3 to 50
  part-drawn or blank frames per switch, 2.4.0 shows 0 to 4. The exception is the first time Book Structure is
  opened after BookForge starts: its controls are drawn for the first time then, which took about 0.7 s on that
  (slow, no graphics card) machine and can be seen happening; later visits are quick. macOS and Linux have no such hold; there the
  step is laid out before it is shown, which removes most of the flashing too.
- The page designer's snap lines, the Bigger view window, two pages side by side and dragging a chapter in the list
  (2.4.0) were checked on Linux and by the tests on GitHub's machines; dragging with a real mouse on Windows and
  macOS still needs a check.

- The Experimental layout (3.0.0) was checked on Linux at 1024 x 700, 1366 x 768 and 1920 x 1080 and by the tests:
  typing on the page, dragging a picture on the page or out of the tray, right-click menus and the bookshelf
  still need a check with a real mouse and keyboard on Windows and macOS, and at Windows' 125 % - 175 % scaling.
  If anything is wrong there, Settings & storage > Layout > Legacy is the layout of 2.5.
- Check my printer (3.0.0) was checked with drawn test sheets, not on a real printer: please say what printer you
  have if the fronts and backs don't line up after it.
- Pictures with text round their own shape, over two pages or behind the text (3.0.0): the Word document, e-book
  and web page were checked by reading the files back and in LibreOffice, not in Microsoft Word or on e-readers.

**Open decisions**
- On a fresh install the window starts in **Advanced** mode (as BookForge always did). Starting new users in
  Guided mode is waiting for a decision.
- The interface translations are machine-drafted and still need a native speaker's review in all 10 languages.

**Known limits** (not bugs; the same as or explained in earlier versions)
- Custom colours change BookForge's window only, never the book: the preview window shows the pages as they
  will print (white paper); "Page preview" is the paper of the pages drawn in the window (Book Editor,
  samples). The message colours (errors, warnings, success) and the page-placement window keep their own.
  A colour that makes text hard to read is allowed; the window says which text and how much contrast it has.
- The contents page's "Entry text size", "Page number size" and "Your own look" (Book Structure) change the PDF
  and its preview; the e-book, Word document and web page keep their own contents look.
- A designed title page (2.2.0) goes into the e-book, Word document and web page as a picture of the page (its
  words are in the picture, not as text a reader can select or that changes size); the text file gets its words.
  A designed contents page is used in the PDF only; the e-book, Word document and web page keep their own
  contents, with Edit contents' changes.
- The page designer places things on the page; it doesn't flow text from box to box. A text box grows to fit its
  words as you change them; a box you make smaller than its words yourself keeps its size and its words print
  smaller to fit it (never under 4 pt; the designer says so). Words changed later in Book Details (a longer
  title) are fitted the same way.
- The designer shows a designed contents list's page numbers from the last preview (Preview book); before the
  first preview the list has no numbers yet. The PDF always prints the right ones.
- A project with a design is saved as project format 2: BookForge 2.1 and older say it was made by a newer
  version. A project without a design is the same as before.
- Other writing systems need a font with their letters on the computer.
  Books in Arabic, Hebrew or Urdu are bound on the left like other books: the printing sheets
  can't be made for binding on the right yet.
- OCR needs Tesseract installed and can misread letters; pictures inside a scanned page can't be separated from
  it.
- Title Case follows English rules for the small words it keeps small (a, the, of, and…); in other languages
  every word starts with a capital. Choose "As written" to keep titles exactly as typed.
- Footnotes print as ordinary smaller paragraphs (at the foot of the page, or after their paragraph); vector
  drawings in rebuilt PDFs keep only their words; small caps aren't kept from Word files.
- With Tk 9 (not used by the BookForge downloads, which have Tk 8.6), 4 checks of the contents-page editing test
  fail, as in 1.8.1.
- If the computer stops during Generate (a power cut), a `BookForge-making-…` folder can be left in the
  computer's temporary-files folder; your output folder and earlier files are untouched. It is safe to delete.
- The macOS program is not signed with a paid Apple Developer ID (see the README for how to open it), and Windows
  may show "Windows protected your PC" for an unsigned program.
- The interface uses the computer's own fonts (Segoe UI on Windows); BookForge doesn't install fonts for its own
  window.
- (3.0.0) A page number placed inside the text area (not in a margin), with a picture that needs its own page right
  after another picture on its own page, can leave a page with only the number on it. 2.5.0 does the same. Putting
  the page number in a margin avoids it; Forgemaster and Check the book report the empty page.
- (3.1.0) The first time a big Chinese or Japanese font of the OpenType kind (Noto Sans CJK...) is used, preparing it for
  PDFs takes some minutes; it is saved for the next time. No pages are made meanwhile; the log says so, and the window
  goes on working.
- (After 3.1.0) Drawings (SVG) in e-books and web pages aren't printed; the log says so. Save them as PNG to have them.
- (After 3.1.0) A picture whose file is damaged prints as far as it can be read, the rest white; the log names it.
- (After 3.1.0) "Rebuild as an editable book" on a PDF that is already imposed (a booklet: two pages on a sheet, out of order)
  gives the text in the order of the sheets. Use the PDF from before it was imposed.
- (After 3.1.0) In a plain text file, chapter titles without a number or the word "Chapter" are found when they stand alone
  between empty lines and are in capitals or in the text's own list of contents. Others: choose "Custom pattern", or put
  "Chapter 1" before them.
- (After 3.1.0) Poems set flush left in a PDF, with long lines, can come back as paragraphs when the PDF is rebuilt.
- (After 3.1.0) An e-book's notes stay where the e-book has them (mostly at the end of the chapter or the book).
- (3.1.0) The readings over Japanese or Chinese characters (furigana) are printed behind the word in brackets, not above it.
- (3.1.0) A book whose big headings don't say "Chapter", have no text of their own and have many smaller headings under them
  (Folding: Tools, Paper, Glue; Sewing: Tools...) is read as parts with chapters. Choose the heading level under Chapter
  detection to change it.
- (3.1.0) A page number put at the very edge of the paper (Custom position 0 % or 100 %) prints partly off it.
- (3.1.0) In the smallest window (1024 wide) the line at the bottom can lose its last words in some languages.
- (3.1.0) In a book whose chapters run on (Continuous), only the first chapter starts at the top of a page, so "Top of
  the chapter" works there; in the later ones the picture prints in the text, and its settings window says so.
- (3.1.0) Pictures are dragged on the page in Book Editor (Experimental layout). Page Design shows them, but they are
  moved in Book Editor. A picture in the text goes between two paragraphs, not into the middle of one; only the types
  behind and in front of the text can be put anywhere.
- (3.0.0) A picture across two pages has to start on a left page: when it falls on a right page, the text after it
  fills that page first, so the picture can come a page later than where it was put.
- (3.0.0) The page beside or under your text in Book Editor and Page Design is the open chapter, typeset by the same
  code as the PDF. Its page numbers come from the last preview, so after a big change earlier in the book they are
  right again once the preview is updated.
- (3.0.0) A project that uses a new picture type is saved so that BookForge 2.5 and older say it was made by a newer
  version. Projects without one open in 2.5 as before.
- (2.5.0) Page designs, single-page changes and flow fixes are for the print PDF, its preview and the printing
  sheets. The Word document gets the odd and even designs' page numbers and margin words as its headers and
  footers; the e-book, web page and text file have no fixed pages.
- (2.5.0) A single page's change is found again by the page's words: when a reflow moves those words to the other
  side, or to the middle of a page, the change isn't used until you choose Apply mirrored / Apply as it is /
  Attach to page or Remove (Single pages lists it, and so do the printing notes). A page with only a picture is
  found as the nth page after the page with words before it.
- (2.5.0) A flow fix makes a page's text area a line or two longer or shorter; how many of those lines are filled
  is decided by the paragraphs' widow and orphan rules, as on any page.
- (2.5.0) Book flow and Single pages show what the last preview found: after a change, preview again (Update the
  pages) to see it.
- (2.5.0) A project with page designs, single-page changes or a new page before a paragraph is saved as project
  format 3: BookForge 2.4 and older say it was made by a newer version.
- (2.5.0) Forgemaster follows BookForge's own rules of thumb (margins, line length, type size, signatures...),
  not a printer's or a publisher's house style: a fix can change a setting you had a reason for. Settings you
  changed yourself are locked, but settings you left as they were are fair game, so try it on a copy first, and
  Undo the last run puts back what a run changed. Its page checks use the last preview: after a change they are
  listed greyed until the preview is made again. A fix is tried on the settings only before it is made: what it
  does to the pages (a chapter's short last page, uneven facing pages) is found by the next preview.
- (2.5.0) Forgemaster's spelling check is for English books only and knows about 260,000 words: names, invented
  words, old spellings and dialect are listed too (mark them right), and words that are wrongly used but spelled
  right (their/there) aren't found. Words starting with a capital letter aren't checked. It never changes the text.
- (2.5.0) A flow fix on a book without page designs is kept by its page's words like one with designs; when a
  reflow leaves no page starting with those words, it isn't used (the printing notes say so) and Forgemaster can
  make it again.
