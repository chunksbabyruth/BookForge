"""BookForge interface texts in English - the source for every translation (made by tools/i18n_extract.py; do not edit by hand). STRINGS: fixed texts; TEMPLATES: texts made while BookForge runs, with {0}, {1}... where the values go ({{ and }} are a plain { and })."""

META = {"language": "English", "tag": "en", "status": "source"}

STRINGS = {
    's9d8a8c8d24': 'HOW TO USE BOOKFORGE',  # BookForge.py:HELP
    'sabad21712f': 'The seven steps are the bar along the top, in order (Ctrl+1 ... Ctrl+7). The\nsidebar on the left shows the open step and its sections: click a section to\ngo straight to it. Back and Continue at the bottom go from one step to the next:',  # BookForge.py:HELP
    'sdb0f763278': '1. IMPORT BOOK: pick an EPUB, PDF, Word (.docx), TXT, Markdown or HTML file, or\n   choose "Text I paste or type below" and paste your writing.\n   PDF files can be used two ways (choose next to "PDF files"):\n   - Keep the pages as they are: the PDF\'s own pages are printed and arranged\n     for binding, exactly as they look. Works for any PDF, scans included.\n   - Rebuild as an editable book: the text is read out of the PDF so you can\n     edit it and change fonts, sizes and layout like any other book. PDFs\n     store lines, not paragraphs, so check the chapters and text afterwards.\n     Scanned PDFs have no text to read; run them through an OCR program first.\n     A PDF that already has OCR text (a hidden layer over scanned pages) is\n     read from that text, without the page pictures (so nothing prints\n     twice); a picture cropped in the PDF comes in cropped. Footnotes follow\n     the paragraph with their (raised) number; the log names any note whose\n     number it couldn\'t find. Pages without text are named in the log.\n   "Keep the source\'s own fonts, sizes, colours and alignment" carries the\n   source\'s own look over (Word, EPUB/HTML and rebuilt PDFs) where it can,\n   speakers\' colours from an AO3 work skin included.\n   An AO3 work page saved from the browser ("Save Page As") or copied whole\n   and pasted is read without the site around the work (menus, kudos,\n   comments, the comment box, the footer); untick "Remove Gutenberg /\n   Standard Ebooks / AO3 boilerplate" to read such a page whole.\n   "Include pictures from the source" prints a web page\'s pictures where\n   they are in the text: the ones saved with the page (its "_files" folder)\n   or inside it. Pictures on the internet are never downloaded; the log\n   names any picture that couldn\'t be included. An animated GIF prints one\n   still frame (the EPUB and web page keep the animation).',  # BookForge.py:HELP
    's7f656a49ae': 'READING SCANNED PDFS (OCR)\nBookForge can read the words of scanned pages itself, with Tesseract - a free\nOCR program - when it is installed on your computer. Choose "Rebuild as an\neditable book" and tick "Recognize text in scanned pages (OCR)" on the Import Book\nstep (BookForge also offers it when it meets a scanned PDF). Language:\nAutomatic reads in the book\'s language (English when it isn\'t chosen); choose\nanother if the scan is in another language. The PDF itself is never changed,\nnothing is downloaded, and OCR can misread letters, so check the text.\nTo install Tesseract: Windows - the installer from\ngithub.com/UB-Mannheim/tesseract/wiki (tick your languages under "Additional\nlanguage data"); Mac - in Terminal, brew install tesseract tesseract-lang;\nLinux - the tesseract-ocr package and the data for your languages.',  # BookForge.py:HELP
    'scc392574d0': "2. BOOK DETAILS: title, subtitle and author for the title page (left blank, the\n   source's own details are used), dedication and an extra front page.",  # BookForge.py:HELP
    'sfab3f2b006': '3. BOOK STRUCTURE: title page, bookplate, the contents page ("Edit contents..."\n   lets you rename, reorder, hide or add entries and fix page numbers), "THE\n   END", lined notes pages, and blank pages at the beginning and end of the\n   book (they are part of the printed book, have no page number and are\n   folded into the signatures like any other page; the EPUB, Word, web page\n   and text files leave them out).\n   "Fit contents on one page" (Contents page box, off as standard) puts a\n   long contents list on one page: first less space between the entries,\n   then tighter lines, then slightly smaller contents type (never below\n   8 pt or 70 % of the body text size), then less space under the heading.\n   Every entry stays, long titles wrap, and the page numbers stay on the\n   right. If the list still doesn\'t fit, nothing is left out or cut: the\n   contents take the pages they need, as without the option, and BookForge\n   says so (the line under the option tells you before you make the book).\n   It changes the contents page of the print PDF, the preview and the\n   printing sheets only; the chapters and their text are not touched (they\n   just start earlier if the contents take fewer pages).',  # BookForge.py:HELP
    's3d12bceb41': '4. CHAPTERS & CONTENTS: check that the chapters were found correctly. You can rename,\n   skip, reorder or merge chapters in the list. Merging keeps a page number\n   you typed for the merged chapter\'s contents entry (it goes to the chapter\n   it joins); if both chapters have a different typed number, BookForge asks\n   which one to keep, or you can cancel the merge.\n   Books in other languages: "Book language" (Auto-detect, or one of English,\n   Chinese, Spanish, Hindi, Portuguese, Bengali, Russian, Japanese, Western\n   Punjabi (Shahmukhi), Turkish, Vietnamese) adds that language\'s chapter\n   and part words (Глава / Часть, Capítulo / Parte, 第#章, अध्याय, অধ্যায়,\n   Bölüm / Kısım, Chương / Phần, باب / حصہ ...). "My chapter words" and "My\n   part words" take your own, in any language, separated by commas; # stands\n   for the number (第#章, #. Kapitel) and * for a word in front (* Bölüm =\n   Birinci Bölüm). Only a line of its own that starts with one of the words\n   and then has a number, a word or a title is a chapter - a sentence that\n   just starts with the word is not, and "Chapter Notes" never is. Native\n   digits (१, ১, ۱), full-width digits (１２) and Chinese numerals (十二)\n   count as numbers. English books are read as before. A chosen (not Auto)\n   language also names the chapter number lines ("Глава 1", "第一章"); old\n   projects and Auto keep the English ones. Click "Find chapters again"\n   after changing the words.',  # BookForge.py:HELP
    's040d3a02e3': '5. PAGE DESIGN: book page size (the size of each finished page of the book),\n   fonts, margins, chapter style, page numbers and so on.\n   "Title alignment & position" sets where the title page, chapter and part titles\n   (and the headings BookForge adds, such as Contents) sit. The PDFs and\n   the Word document put them in the same places on the page; the EPUB and\n   web page use the same alignment and sizes, with the positions turned\n   into space above the title (a screen has no fixed page). The front\n   cover has its own title alignment and position (Print & Export → Book cover;\n   standard: the title page\'s alignment, 32 % down the front).\n   Page numbers: "Position" (bottom or top: left, centre, right or the\n   outside edge; the middle of the outside edge - on the left of left-hand\n   pages, on the right of right-hand pages; or none). "Numerals": Arabic\n   1, 2, 3 (standard), lowercase or uppercase Roman numerals (up to 3999;\n   a bigger number prints as 1, 2, 3), or pictures: "Custom digit images"\n   takes a folder with a picture for each digit (0.png ... 9.png) and puts\n   them side by side (128 = 1, 2, 8); "Custom whole-number images" takes a\n   folder with one picture per page number, e.g. Cistercian numerals, named\n   by a pattern such as {number}.png or {number:4}.png (0001.png), numbers\n   1 to 9999. BookForge checks a folder when you choose it and shows a\n   sample; only the pictures of the pages being printed are read. A page\n   whose picture is missing or damaged gets its number as 1, 2, 3 and the\n   preview, the log and the printing notes say which. "Picture height" (0 =\n   automatic) and "Space between digits" set their size; they always stay\n   inside the margin. With "Roman front matter" the pages before chapter 1\n   keep i, ii, iii. The contents page shows the same numerals (numbers you\n   typed in Edit contents print as typed). The ten digit pictures are kept\n   in a saved project; a whole-number folder is not, so keep it (or move it\n   together with the project). Word uses Roman numerals and left / centre /\n   right too, but not pictures or the middle of the edge (the printing\n   notes say so); the EPUB, web page and text file have no page numbers.',  # BookForge.py:HELP
    's6eb59e7867': '6. BOOK EDITOR: change the text, styles and fonts of any chapter.\n   "Insert picture..." adds a picture where the cursor is; double-click a\n   picture to set its size, alignment and whether it sits in the text, on a\n   page of its own or fills the whole page.\n   The list also has the FRONT PAGES (title page, bookplate, dedication,\n   extra front page, work info, summary, author\'s notes, contents, text\n   before chapter 1) and BACK PAGES ("THE END", end pages such as an\n   afterword, the Notes pages and the back-cover text). Edit them like a\n   chapter: words, fonts, sizes, bold, italics, underline, colours,\n   alignment, indents and space above (pictures too on the extra front\n   page, the text before chapter 1 and the end pages). A page\n   you haven\'t changed is made from the settings as before; "Back to\n   automatic" undoes your changes to a page. The title page\'s words are the\n   Book Details fields (change them in either place). The contents show one\n   line per entry: rename or format a line, add a line for a new entry,\n   remove a line to hide an entry, and click a page number to type your own\n   (the chapter itself never moves). Pages read from the source (work info,\n   summary, notes, contents) go back to the source\'s version when the source\n   is read again; your own pages (title page, dedication, end pages...) stay.\n   Edited pages go into the preview, the print PDF, the printing sheets and\n   every other file you make. What a file can\'t hold is said in the printing\n   notes: the bookplate is a print page (print PDF and Word), the Notes pages\n   are lined pages for printing only, the EPUB, web page and text file have\n   no page numbers (typed contents numbers: print PDF and Word) and the text\n   file has no pictures.',  # BookForge.py:HELP
    'sf35ddef956': '7. PRINT & EXPORT: tick the formats you want, choose the layout in\n   Binding & imposition and the printer paper size (the sheets of paper that\n   go through your printer, shown in the unit you choose; tick\n   "Use a custom printer paper size" to type your own), and click\n   GENERATE PRINTING FILES.\n   Everything is saved in one folder, together with a "READ ME - printing\n   notes.txt" file. Book cover takes front and back cover pictures and\n   your measured spine width. BookForge never writes over the book\'s source\n   file: a file that would get the source\'s name is saved with\n   " (BookForge)" added. If files of the same names are already in the\n   folder, BookForge lists them and asks first (Replace existing files,\n   Choose another folder or Cancel). The book\'s signature files from an\n   earlier build that this build doesn\'t make are listed too and removed;\n   nothing else in the folder is changed, and a build that fails or is\n   cancelled leaves the earlier files as they were.',  # BookForge.py:HELP
    'sbcdda20060': 'COVER PAPER (Print & Export → Book cover): the spine width is worked out from the paper\nweight in the list, or - with "Custom thickness" - from the thickness of one\nsheet that you type (in inches or mm: measure ten sheets together and divide\nby ten). gsm is a weight, not a thickness, so only the thickness is asked for.\nWhen the pages are imposed, the blank pages the imposition binds in (padding\nand flyleafs) count too. A spine width you measured always wins.',  # BookForge.py:HELP
    's16ca7685b0': 'PRESETS (File menu): "Save settings as preset" keeps every setting to use\nagain for another book - never the book\'s text, title, author, pictures or\nlanguage - and "Load preset" puts them back. "Save typography preset" keeps\nonly how the text looks (fonts, sizes, line spacing, alignment, indents, drop\ncaps, chapter and title styles, hyphenation, scene breaks and verse), and\n"Apply typography preset" changes only those, nothing else.',  # BookForge.py:HELP
    's35aa367d24': 'AUTHOR\'S NOTES (Book Structure → Special source options): "Collect at the end of the\nbook" prints every chapter\'s notes together after the story, under "Author\'s\nNotes", each chapter\'s under its own name and in book order (in the contents\ntoo); the chapters then print without them. The other choices are as before.',  # BookForge.py:HELP
    's38e31639a1': 'GUIDED OR ADVANCED (on the left): Guided shows the main settings of each step,\nwith the rest behind Configure; Advanced shows every setting. Both change the\nsame settings, so switching never changes your book. The page shown beside the\nsettings is a Sample drawn from your settings; Update preview shows the Exact\npage, as it will print.',  # BookForge.py:HELP
    's27da6ed828': 'PREVIEW BOOK shows the book exactly as it will print (and, with imposition on,\nthe printing sheets, and with a cover, the cover). Nothing is saved. Change\nsettings and click Update preview as often as you like.',  # BookForge.py:HELP
    's7ba5de1110': "WHILE A PREVIEW OR THE PRINTING FILES ARE BEING MADE, the line at the bottom\nof the window says what BookForge is doing, the page it has reached and the time so\nfar. CANCEL stops it at the next page: a cancelled preview saves nothing, and\na cancelled build leaves the output folder as it was. Once the pages are\nfinished and the files are being saved, the build can't be cancelled any more\n(so Cancel never leaves the folder with some new files and some older ones).",  # BookForge.py:HELP
    's163d64dbf1': 'TEXT IS KEPT WORD FOR WORD. Only spacing used for line-wrapping in the source\nfile is tidied; italics, bold and line breaks in poems are carried over.',  # BookForge.py:HELP
    's9bc9013a6a': 'PRINTING THE "IMPOSED FOR BINDING" PDF',  # BookForge.py:HELP
    's7b6d542d74': '- The Print & Export step has every binding option: folio, quarto, octavo or\n  sextodecimo layouts, small "wacky" layouts and a one-sheet zine, booklet /\n  perfect bound / standard / custom signatures, flyleafs, page range, page\n  rotation, scaling, margins, fold/cut/spine/signature/sewing marks, and\n  duplex or single-sided printing.',  # BookForge.py:HELP
    'sa859dc133b': '- CUSTOM SIGNATURE SIZES (e.g. 4, 4, 6, 6) are sheets per signature, used in\n  that order and only as many as the book needs; when the list runs out, the\n  last size is used again. Type whole numbers (1 to 200) separated by commas;\n  anything else is pointed out before a preview or build, never guessed.\n  Each signature keeps its size, so only the last one is completed with\n  blank pages. The printing notes say how many blank pages complete the last\n  sheet or signature, and list apart the flyleafs, the blank pages you added\n  and the pages the layout leaves blank on purpose (the left-hand page before\n  a right-hand chapter start, the back of the cover picture).',  # BookForge.py:HELP
    's6f3483249f': "- BookForge checks every book it makes: if a page ends up with nothing on it\n  that you didn't ask for (blank pages at the beginning/end, the left-hand\n  page before a right-hand start), the preview, the log and the printing\n  notes name the page so you can check it before printing.",  # BookForge.py:HELP
    's7d5927bbb6': '- PAGE PLACEMENT (Print & Export step): how each page sits in its space on the sheet.\n  Page scaling: "Keep proportional" makes the page as large as fits inside\n  the margins without changing its shape; "Stretch to fit" fills the space\n  inside the margins (width and height scaled separately, so the shape can\n  change); "Original size" never scales (a page bigger than its space is cut\n  off at the edge of its space, and the printing notes say so).\n  Page position: "Centered", or "Snug against binding edge" (against the\n  binding margin, at the spine). Margins (fore-edge, binding, top, bottom)\n  keep white space inside each page\'s space; the offsets then move every\n  page: positive toward the fore-edge / toward the top, negative toward the\n  spine / toward the bottom. All in points: 72 pt = 1 inch.\n  "Adjust page placement..." opens a live view of a sheet drawn to scale,\n  with the real pages, the margins, the spine and the measurements of the\n  page you click. It changes as you change any setting, and you can drag a\n  page (or use the arrow keys) to set the offsets. The printing files use\n  exactly the same placement.',  # BookForge.py:HELP
    's50b2cefc56': '- Print at Actual size / 100% (never "Fit"). The printing notes file says\n  which edge to flip on for your layout. If your printer can only flip on the\n  other edge, tick "Rotate back sides 180" and rebuild.',  # BookForge.py:HELP
    's34f5b05d99': '- Print ONE test sheet first and fold it: page numbers should run in order.',  # BookForge.py:HELP
    'sf2db211365': '- The notes file also has the folding steps for your layout. Each\n  signature\'s innermost sheet prints first. For folio:\n  fold every sheet in half, then nest sheet 1 inside sheet 2, those inside\n  sheet 3, and so on. "Perfect bound" signatures are single sheets: just\n  fold and stack them in order.',  # BookForge.py:HELP
    'sa6ccdddec5': "- Stack the signatures in order. The small black marks on the folds make a\n  staircase when they're in the right order.",  # BookForge.py:HELP
    'sca88aa9160': 'PERFECT BINDING',  # BookForge.py:HELP
    's7ffbe3dd2b': '- Clamp each signature and shave/cut off the folded edge so every page is a\n  loose leaf (skip this if you plan to sew the signatures instead).',  # BookForge.py:HELP
    'sa835d90385': '- Jog the whole stack square, clamp it with the spine edge sticking out 1/8".',  # BookForge.py:HELP
    's6eb1ff8008': '- Rough up the spine lightly, brush on flexible PVA glue in two thin coats.\n  A strip of mull/cloth pressed into the glue makes it much stronger.',  # BookForge.py:HELP
    's6a8b4ee1bf': '- Wrap the cover (Cover PDF, printed on cardstock, folded on the dashed lines)\n  around the glued spine, clamp, and leave overnight.',  # BookForge.py:HELP
    'sc25112ee45': '- Trim the three open edges with a guillotine or a sharp blade + straightedge.',  # BookForge.py:HELP
    's032f80969b': 'PICTURES',  # BookForge.py:HELP
    's9fce52f455': '- Right-click a picture in Book Editor, or double-click it, for its settings:\n  how it sits on the page, its size, words on it, and its edges and looks\n  (fades, soft, rounded or oval edges, a line, paler, black and white, white\n  becomes paper). The window shows your own page with it as you change it.',  # BookForge.py:HELP
    's30aa0be458': '- A picture can be in the text, with the text beside it or following its own\n  shape, half a page, a page of its own, to the edges, across two pages, at\n  the top of a chapter, facing it or at its end, a small decoration, a frame\n  round every page, behind the text or in front of it. Word, e-books and web\n  pages get the nearest they can do.',  # BookForge.py:HELP
    'se26bd3f5e0': 'THE EXPERIMENTAL LAYOUT',  # BookForge.py:HELP
    's22f65cb380': "- Settings & storage > Layout changes between the Experimental layout and\n  Legacy, the layout of 2.5, whenever you like. Your books, settings and\n  projects are the same in both. Please report anything broken or confusing\n  on BookForge's GitHub Issues page.",  # BookForge.py:HELP
    's53563b510b': '- Page Design shows your real pages: click the title, the words, the page\n  number or a margin to get its settings, or pick a style from the pictures.\n  In Book Editor click a paragraph and type on the page itself; drag a\n  picture to move it, or drag one from the tray beside the page. The page\n  shows the chapter you are in; its numbers come from the last preview.',  # BookForge.py:HELP
    's4d0d4a9853': "- Type what you want to change in the box at the top (Ctrl+K) to go straight\n  to it. The button beside it counts what Forgemaster finds; click it to see\n  each fix before you keep it. Print & Export starts with three questions, can\n  check your printer with one test sheet, and can add a printed folding and\n  binding guide to the book's folder.",  # BookForge.py:HELP
    's111fd6efce': 'PAGE DESIGNS, SINGLE PAGES AND BOOK FLOW',  # BookForge.py:HELP
    's619633c292': '- Page designs (Page Design → Page designs): choose Designed for "Odd and\n  even pages" or "Chapter title pages" and open the page designer. Its tabs\n  show a real page of your book: Odd pages (right-hand), Even pages\n  (left-hand) and Chapter title page. Every page of that kind prints with\n  its design, so you make it once. "Start from my current settings" gives\n  exactly what the automatic page prints now, to change from there.',  # BookForge.py:HELP
    'sbc3a1c7a6f': '- The page number is an item ("Add page number"): drag it anywhere, choose\n  its font, size, words before and after it (such as "Page ") and a line\n  above it. The numerals and numbering still come from Page numbers &\n  headers. Inside the text area, choose whether the text flows around it or\n  goes through it (the number on top or behind the text). Text boxes can\n  print {chapter} (as the running header does), {part} and {page}; on the\n  chapter tab also {chapter_label}, {chapter_title}, {chapter_subtitle} and\n  {chapter_number}. Each item has a Layer (in front of the text or behind\n  it) and "Shows on" ticks: the title page, the pages before the first\n  chapter, blank pages, pages with a placed picture and chapter openings.',  # BookForge.py:HELP
    'secc11a5d49': '- The dashed box is the text area: the book\'s margins, mirrored on even\n  pages so the inside margin is always at the spine. Drag its edges or type\n  them. On the chapter tab, "Text starts here" sets where the chapter\'s text\n  begins under its heading boxes; the page is mirrored on even pages unless\n  you untick it. The Even pages tab can start as a copy of the odd page,\n  mirrored or as it is.',  # BookForge.py:HELP
    'sa182345595': '- Single pages (the fourth tab, "Go through the pages..." in Page designs,\n  or "Edit this page..." in the Preview window) shows the book\'s real pages\n  from the last preview. Click something to change it on that page only, or\n  choose what the change applies to: this page, every page of its kind (the\n  design itself) or this chapter\'s pages on this side. "Hide the number on\n  this page", "Nothing on this page", "Reset this page" and "Copy this\n  page\'s changes" (to the facing page, mirrored, or to any page) are one\n  click. A changed page is remembered by its words, never by its number, so\n  when the book reflows the change follows its words. When its words now\n  start a page on the other side, or no page, the change isn\'t used (it is\n  never printed on the wrong page): the list of changed pages says so, with\n  Apply mirrored, Apply as it is, Attach to page or Remove, and so do the\n  printing notes. "Two facing pages" shows the page beside its facing page;\n  "Show only" steps through the pages with their own changes, those that\n  need checking, the pages with a flow check and more.',  # BookForge.py:HELP
    'sa635f309df': '- Flow fixes (Single pages): make a page, or a spread (both pages, so they\n  stay level), one or two lines long or short - the typesetter\'s way to take\n  a short last page away or to level two facing pages - or start a new page\n  before a paragraph (also the Book Editor\'s "New page before" button; the\n  Word file and e-books break the page there too).',  # BookForge.py:HELP
    's77c0953783': '- Book flow (Page designs, and Home\'s "Your book"): the book in numbers from\n  the last preview (pages, sheets of paper, signatures, the blank pages that\n  finish the last sheet, the spine) and the flow checks: short last pages,\n  uneven spreads, nearly empty or empty pages, blank pages from chapter\n  starts, a number on a picture or table, a design item on the text, a\n  number left out, titles made smaller, headers cut, empty fields and hyphen\n  ladders. "Book flow..." shows every page in spreads with the signatures,\n  and each check with Go to page (and Fix it in Single pages...). "Checks and\n  their numbers..." turns checks on or off and sets their limits (kept for\n  this computer, not in the book). Nothing in Book flow changes the book.',  # BookForge.py:HELP
    's0f673e37eb': '- Page designs, single-page changes and flow fixes are for the print PDF,\n  its preview and the printing sheets. The Word file gets the odd and even\n  designs as its headers and footers (it lays out its own pages); the\n  e-book, web page and text file have no fixed pages.',  # BookForge.py:HELP
    's14ca21d78b': 'FORGEMASTER',  # BookForge.py:HELP
    's9f930e21e9': '- Forgemaster (Home, File menu, Page Design → Page designs, and "Check this\n  book..." in the Preview window) checks the whole book with BookForge\'s own\n  rules, without AI and the same way every time: the source, the book\'s\n  details and structure, the chapters, the page design, the pictures, and the\n  printing and binding setup. Each thing it finds says why it matters and\n  where it is: Must fix (it would print wrong), Should fix (it looks wrong in\n  print), Could improve (polish) and Note (just so you know).',  # BookForge.py:HELP
    's9a60476baf': '- Each one has Fix (the setting it changes is listed), Go there (the step\n  and its box, outlined) and Leave as it is. Run Forgemaster fixes\n  everything it can (not the notes), makes the preview and checks again, up\n  to three times, then shows a report: what it changed and what it left, and\n  why. Undo the last run puts the settings back. The page checks (short last\n  pages, uneven spreads, blank pages...) use the last preview. A short last\n  page is fixed by running the page before it a line or two long (a flow fix,\n  with or without page designs; with them, Single pages lists it).',  # BookForge.py:HELP
    'se673628b69': "- A fix sets what it needs with it, so it doesn't cause another problem\n  (a bigger type size and more line spacing, say), but never a setting you\n  set yourself; when nothing can prevent it, the fix says what may need a\n  look. After a change, the page checks of the last preview stay listed,\n  greyed, until the preview is made again (Update preview); a Fix made with\n  an up-to-date preview makes it again. Flow fixes Forgemaster made on pages\n  that moved can be removed by its Fix, and the next preview suggests new\n  ones.",  # BookForge.py:HELP
    'sf54d4c7b37': "- Forgemaster changes settings only. It never changes the words of the book\n  or anything you made: page designs, single-page changes, Edit contents and\n  the Book Editor's changes. A setting you change yourself is locked: it is\n  left as you set it, and its item says so (Unlock and fix, or Your\n  settings..., to let Forgemaster change it). Projects keep the locks.",  # BookForge.py:HELP
    's245d94b979': '- Finish my book asks what kind of book it is, how you will bind it, print\n  it and on what paper, sets the recommended settings for those answers (not\n  the locked ones) and runs. Make it fit finds the smallest change for a goal\n  (a page count, no blank pages on the last sheet, a number of signatures, a\n  spine width) by making up to eight previews of a copy of the book; nothing\n  changes until you click Use these settings. Print checklist says how to\n  print, fold and sew this book.',  # BookForge.py:HELP
    's5682ff8f79': "- Spelling... (English books) lists the words in small letters that aren't\n  in BookForge's word list, with where each is: Go there opens it in the\n  Book Editor. Some are typos, others rare, old or made-up words: mark those\n  Right in this book or Right in all my books. Nothing is ever changed.",  # BookForge.py:HELP
    'scef8c3cee1': '- Its fixes follow general rules, so try it on a new book or a copy first\n  (the first window offers to save a copy), and look at the preview before\n  printing. What the last run did is in the printing notes too.',  # BookForge.py:HELP
    's24de9d7f1b': 'TIPS',  # BookForge.py:HELP
    's1edb1f39d6': '- A Half Letter (5.5 x 8.5) book page size fits two pages to a side of\n  Letter printer paper exactly. Letter-size book pages are shrunk to fit,\n  so pick a bigger font size if you use them.',  # BookForge.py:HELP
    's4dc36cb54e': '- Characters your chosen font doesn\'t have (Greek with accents, Hebrew,\n  symbols, Chinese...) are drawn automatically with another installed font\n  that has them. The status log says which font was borrowed, and warns if\n  something isn\'t in any font on your PC. "Fonts for missing characters"\n  (Page Design, Text) lists fonts to try first, in your order, e.g. "Noto Serif\n  CJK SC, Segoe UI Symbol"; your chosen fonts still draw everything they\n  have, and a font\'s real bold / italic is used when it has one (nothing is\n  faked). Big OpenType fonts (Chinese, Japanese, Korean) are converted for\n  PDFs once, which can take a minute or two the first time.',  # BookForge.py:HELP
    's362abee2b7': '- Emoji: in the print PDF an emoji can be a one-colour shape from a font or\n  a small colour picture made from your computer\'s colour emoji font (Segoe\n  UI Emoji, Apple Color Emoji, Noto Color Emoji). "Emoji in the PDF":\n  Automatic keeps the one-colour shapes unless some emoji need pictures -\n  joined emoji (families, skin tones, flags, keycaps) or emoji no font has\n  - then all of the book\'s emoji are pictures, so they look alike. "Colour\n  pictures" always uses pictures; "One colour (from a font)" never does\n  (joined emoji then print as their parts). The e-book, Word file, web page\n  and text file keep the emoji as text. Running heads and the cover show\n  emoji only as plain characters.',  # BookForge.py:HELP
    'sf19a9b5428': "- Scripts that need shaping (Hindi, Bengali, Arabic-script Punjabi or Urdu)\n  have their letters joined in the print PDF, and Arabic, Urdu and Hebrew\n  lines run from right to left. Such books are bound on the left like other\n  books: the printing sheets can't be made for binding on the right yet.\n  See docs/LANGUAGE_SUPPORT.md.",  # BookForge.py:HELP
    's30cb9680ed': '- Page numbers anywhere: Page Design → Page numbers & headers → Position →\n  "Custom position" puts the\n  middle of the number at a point you give in percent of the whole finished\n  page - across from the spine (fold) edge, down from the top (50 across, 96\n  down = centred near the bottom). "Mirror on facing pages" measures from the\n  spine on every page, so left and right pages mirror each other; without it\n  the point is measured from the left edge of every page. For a point inside\n  the text area, choose under "When the number is inside the text area":\n  "The text goes through it" prints the number over the text; "The text\n  flows around it" moves the text out of its way (below). Left / right is the\n  page\'s place in the book, also on the printing sheets. The Word file keeps\n  its numbers in the header or footer.',  # BookForge.py:HELP
    's6860257db2': '- Text around the page number: with a custom position inside the text area,\n  choose "The text flows around it" and the text runs beside the number\n  (on the wider side) and at full width above and below it, kept the\n  clearance you set away from it - like a picture in a magazine. Where less\n  than "Narrowest text beside it" is left, the text goes below the number.\n  Pictures, tables and drop capitals never go beside a number (they keep\n  their size and go below it). A picture on a page of its own, or anything\n  that can\'t be split and is taller than the room above and below the\n  number, keeps the whole text area: that page has no number (the printing\n  notes name it). Only the print PDF and the printing sheets have it.',  # BookForge.py:HELP
    's2630ce6e42': '- Guillotine marks (Print & Export → Advanced output settings →\n  Folding and cutting marks): BookForge measures the ink of every\n  page (text, page numbers, pictures, colour) and marks the furthest you can\n  cut the sewn book at the fore-edge, head and tail while staying the\n  clearance you set away from the ink of every page (one cut for the whole\n  book; the spine is never cut). The marks are small ticks in the strip the\n  cut removes, on the outside of each signature\'s outer sheet. Cut on or\n  outside the marks. An edge where some page\'s ink is closer to the paper\n  edge than the clearance gets no mark, and the printing notes name the\n  pages. "Page edge marks at the fore-edge" and "Head and tail cut lines\n  across the sheet" mark the page\'s own head and tail edges.',  # BookForge.py:HELP
    's4d3d388f7e': '- Designed pages (Book Structure → Title page or Contents page →\n  Designed): the page designer opens ("Design the title page..." or "Design\n  the contents page..." opens it again). It shows the page at its trim size\n  with its margins. Add text ({title}, {subtitle}, {author} and\n  {credit} are filled in from Book Details), pictures (one can fill the\n  whole page edge to edge), lines and boxes; drag them, pull the handles,\n  nudge with the arrow keys (Shift: 10 pt) or type exact sizes. A designed\n  contents page has a contents list whose page numbers BookForge fills in,\n  and you choose its fonts, sizes, spacing, indent, numbers and leader; one\n  entry can have a look of its own. What the designer shows is what prints.\n  A designed page replaces that page\'s settings; Automatic puts them back\n  (the design is kept). The e-book, Word document and web page get a\n  designed title page as a picture.',  # BookForge.py:HELP
    's5d71ea65d7': '- The contents page\'s own look (Book Structure → Contents page → Your own\n  look): the entries\' and page numbers\' fonts, the space between entries,\n  the indent under a part, the heading\'s font, size and space under it, a\n  line or a character of your own instead of the dots, and the number at\n  the right edge or just after the title. 0 and "Same as..." keep the\n  automatic look. The print PDF and its preview only.',  # BookForge.py:HELP
    's31c6eaf210': '- Interface language: Settings & storage > Interface language (also File >\n  Interface language...). The translations are machine-drafted and need\n  checking by native speakers; texts not translated yet stay in English.',  # BookForge.py:HELP
    'sf5430b04b0': '- Colours: Settings & storage > Appearance has Dark mode and Light mode\n  (BookForge\'s own colours) and Custom colours. "Customize colours..." changes\n  the ten colours of the window, each from 15 swatches or your own HEX value,\n  shows every change at once and has a picture of what each colour changes.\n  Custom colours keeps one set built on dark and one on light; "Reset to\n  Default Colors" puts a set back. Your colours are kept for next time and\n  never change your book.',  # BookForge.py:HELP
    's9bc2bcad52': '- Invisible typesetting characters (word joiners, hair spaces) and the little\n  return-arrows after e-book footnotes are left out; note numbers are printed\n  as superscripts. The words themselves are never changed.',  # BookForge.py:HELP
    's372df70e2f': 'Width × height of your printer paper, in the display unit above.',  # BookForge.py:94
    'sf15e94dd6e': "Margins keep white space inside each page's space on the sheet; offsets then move every page (points, 72 pt = 1 inch).",  # BookForge.py:96
    'sc8283858bc': '(default)',  # BookForge.py:605
    's9c135094cc': 'Preview this chapter',  # BookForge.py:632
    'sbbac0b0b5a': 'Pages & chapters',  # BookForge.py:649
    's485650f713': 'Find a page or chapter',  # BookForge.py:650
    'sddbcecdeae': "The book's pages and chapters are listed here once a book is imported.",  # BookForge.py:668
    'sa8432a6dbd': 'Add chapter',  # BookForge.py:677
    'se20d805f8b': 'Delete chapter',  # BookForge.py:677
    'sb4f57cd0cd': 'Move up',  # BookForge.py:677
    's260ff8ae71': 'Move down',  # BookForge.py:677
    's0da5a4db32': 'Paragraph style',  # BookForge.py:754
    'sb97c4d4cdd': 'Font',  # BookForge.py:759
    's6172a16ff2': 'Size (points)',  # BookForge.py:766
    's022c0ea138': 'Bold (Ctrl+B)',  # BookForge.py:768
    's48bead0bf9': 'Italic (Ctrl+I)',  # BookForge.py:768
    'sa39b550582': 'Underline (Ctrl+U)',  # BookForge.py:769
    'sa93b9a6808': 'Strikethrough',  # BookForge.py:769
    'scea3f59bbd': 'Superscript',  # BookForge.py:770
    'sb1bd6eaaf0': 'Subscript',  # BookForge.py:770
    'sf28563a477': 'Colour',  # BookForge.py:772
    'sd160595fcf': 'Text colour',  # BookForge.py:772
    's719ea396ad': 'Clear',  # BookForge.py:773
    's8354b5214c': 'Clear character formatting',  # BookForge.py:773
    's39fc721248': 'Undo',  # BookForge.py:775
    's26039c72ad': 'Undo (Ctrl+Z)',  # BookForge.py:775
    's471b94d402': 'Redo',  # BookForge.py:776
    's2280ef91f6': 'Redo (Ctrl+Y)',  # BookForge.py:776
    's5ce33c78ba': 'Insert picture...',  # BookForge.py:778
    'se6b6f646fc': 'Find & replace',  # BookForge.py:779
    's3ad0a3ddb1': 'Find & replace (Ctrl+F)',  # BookForge.py:779
    's05058e0b63': 'Paragraph',  # BookForge.py:783
    's8ae1c34bd3': 'Left',  # BookForge.py:784
    's16e5447a80': 'Centre',  # BookForge.py:784
    's954daa8b00': 'Right',  # BookForge.py:784
    's536d2746f7': 'Justify',  # BookForge.py:784
    'sb442b455b6': 'Align left',  # BookForge.py:784
    's9bb446b31d': 'Align right',  # BookForge.py:785
    'sc614ba7c45': 'Auto',  # BookForge.py:787
    's3696d72511': 'Alignment of the paragraph style',  # BookForge.py:789
    'sa65d4de91b': 'Indent −',  # BookForge.py:790
    'scd64ca1566': 'Indent +',  # BookForge.py:791
    'saff9e4c250': 'Space above',  # BookForge.py:792
    's95802daab3': 'Insert',  # BookForge.py:798
    's2f1f95db39': 'Section break',  # BookForge.py:799
    's781ae9bc2d': 'Line break',  # BookForge.py:800
    's324f45340c': 'New page before',  # BookForge.py:802
    'sc860cab1e8': 'Start a new page before this paragraph (the print PDF; Word and e-books too)',  # BookForge.py:803
    's1a80824f23': 'Save project...',  # BookForge.py:806
    's386ef7563c': 'Save project... (Ctrl+S)',  # BookForge.py:806
    's4af7c1ea7e': 'Open project...',  # BookForge.py:807
    's3d930bb009': 'Chapter title',  # BookForge.py:819
    's03845bc470': 'Back to automatic',  # BookForge.py:825
    's3857eef7fc': 'Pick a source on the Import Book step, then edit its chapters here.',  # BookForge.py:861
    's7d4395652d': 'Import a book to begin editing',  # BookForge.py:1001
    's0c2298d903': 'Its chapters, and the pages BookForge makes for it (title page, contents, THE END...), are edited here.',  # BookForge.py:1002
    's3bfae2dea5': 'This PDF is printed as it is',  # BookForge.py:1004
    's782fa7eb14': 'Its pages are printed as they are, so there is no text to edit here. Choose “Rebuild as an editable book” for PDF files on the Import Book step to edit it.',  # BookForge.py:1005
    's96ad4ccb6d': 'This book has no chapters',  # BookForge.py:1007
    's65f2ce30ce': 'Add a chapter to start writing, or read the source again on the Import Book step.',  # BookForge.py:1008
    'sf3951fc1c1': 'Go to Import Book',  # BookForge.py:1013
    'se07c8d1e03': 'Go to Book Details',  # BookForge.py:1013
    's2269326782': 'Go to Book Structure',  # BookForge.py:1013
    's99a25d9b6b': 'Go to Print & Export',  # BookForge.py:1014
    's58619523c7': 'This page is empty',  # BookForge.py:1075
    'sf802052ac6': 'This chapter is empty',  # BookForge.py:1075
    's86f781c8d4': 'Type its text here, or paste it in.',  # BookForge.py:1076
    'scfafbc8dde': "While it has no text, it isn't printed.",  # BookForge.py:1079
    'sffe60ee2e8': 'Start writing',  # BookForge.py:1080
    's19467f48ce': 'Book page {0}',  # BookForge.py:1127
    's0c360cb3ce': '1 picture',  # BookForge.py:1131
    'sfc38302a25': '{0} pictures',  # BookForge.py:1131
    'sef46aa40cf': 'FRONT PAGES',  # BookForge.py:1156
    's84ff9e32c0': 'CHAPTERS',  # BookForge.py:1157
    's056d31a90b': 'BACK PAGES',  # BookForge.py:1158
    'sddb021ccd5': '(left out)',  # BookForge.py:1168
    's8d682cff75': 'left out',  # BookForge.py:1183
    'sd8445b3390': "This PDF's pages are printed as they are, so there is no text to edit here. Choose “Rebuild as an editable book” for PDF files on the Import Book step to edit it.",  # BookForge.py:1221
    's0a621dc94b': 'Page heading',  # BookForge.py:1377
    's7eb8eca8df': 'Page heading (this page has none)',  # BookForge.py:1377
    's000e5baa68': 'Preview the book',  # BookForge.py:1387
    's428b454b35': 'This also undoes the changes made in Edit contents (renamed, hidden or added entries and typed page numbers).',  # BookForge.py:1421
    's59fde28023': 'New chapter',  # BookForge.py:1441
    's0607ab4c1f': 'Type the new chapter here.',  # BookForge.py:1441
    's5301648dcf': 'Edit',  # BookForge.py:1675
    's190ecda7eb': "Pictures can't go on this page, so the picture was left out.",  # BookForge.py:1704
    's26eb517410': 'The contents are open in the Edit contents window: change them there, or close it to edit them here.',  # BookForge.py:1734
    's40ea4cb59e': 'new entry',  # BookForge.py:1758
    's1f5427617d': 'p. auto',  # BookForge.py:1762
    's4337ce89f9': 'no page',  # BookForge.py:1762
    's78fc6919a3': 'Click a page number to type the number printed for that entry (the chapter stays where it is in the book).',  # BookForge.py:1769
    'sea49691a16': '1 entry was taken off the contents page. Chapters stay in the book; Edit contents... (Book Structure) can show them again.',  # BookForge.py:1856
    's4f007e2c4f': 'This is a new entry: its page number can be typed once the page has been saved (switch to another page or preview the book first).',  # BookForge.py:1889
    's8b08ca4222': 'Page number',  # BookForge.py:1892
    'sef23e0d9fd': "Page number to print beside this entry on the contents page (it doesn't move the chapter). Leave it empty to use the number worked out from the layout.",  # BookForge.py:1892
    's35cc201947': 'Times (built-in)',  # BookForge.py:1910
    's00a3a0f6cf': 'Helvetica (built-in)',  # BookForge.py:1910
    'sf3001df6fa': 'Courier (built-in)',  # BookForge.py:1911
    's4b0f911f6c': 'Times',  # BookForge.py:1913
    's9a66002afb': 'changed by you',  # BookForge.py:1977
    'sd1514c899e': 'automatic: made from your settings and the source',  # BookForge.py:1977
    's73fedf8690': 'automatic: made from your settings',  # BookForge.py:1977
    's4f8770e8dc': 'insert linestart',  # BookForge.py:1992
    'saf9224ca3e': 'Normal text',  # BookForge.py:1995
    's0b63db8c19': 'Picture: double-click it to change its size, alignment or placement.',  # BookForge.py:1997
    's753c1b19fc': '(default font)',  # BookForge.py:1998
    's5453a96795': 'Select some text first, then choose the formatting.',  # BookForge.py:2074
    's09c2e44454': 'Contents entries are always left-aligned, with their page numbers on the right.',  # BookForge.py:2211
    's56ba85656c': "A new page before a paragraph is for the chapters' text.",  # BookForge.py:2231
    's17dd30a434': 'This paragraph no longer starts a new page.',  # BookForge.py:2235
    'se4963de853': 'This paragraph starts a new page in the print PDF (unless it is at the top of a page already).',  # BookForge.py:2235
    's4464cda7e6': 'To add a picture, click Insert picture... (double-click a picture to change it).',  # BookForge.py:2241
    's55b325facc': 'Heading: printed in the Titles & headings font chosen on the Page Design step.',  # BookForge.py:2261
    's8481d02661': 'insert lineend',  # BookForge.py:2287
    'sec7346a156': 'A picture keeps a line of its own. Double-click it to change or remove it (or select its whole line and press Delete).',  # BookForge.py:2435
    's8327d60724': 'Picture removed (Undo brings it back).',  # BookForge.py:2476
    's8c6fdba46c': 'The page number belongs to its entry: to take an entry off the contents page, delete its whole line.',  # BookForge.py:2540
    's295c583dd6': 'Pick a chapter first.',  # BookForge.py:2680
    's924580f144': 'Pictures can go in chapters, the extra front page, the text before chapter 1 and the end pages - not on this page.',  # BookForge.py:2683
    's8f73a83ba8': 'Insert picture',  # BookForge.py:2688
    's07fabd0c91': 'Picture added. Double-click it to change its size, alignment or placement.',  # BookForge.py:2712
    'sda4b09d241': 'Click a picture first (or use Insert picture...).',  # BookForge.py:2721
    'sdf251b06ee': 'Find',  # BookForge.py:2786
    'sdde4069f73': 'Replace with',  # BookForge.py:2786
    's0f15c59435': 'Match capitals',  # BookForge.py:2792
    's891395d457': 'Not found in this chapter.',  # BookForge.py:2822
    'sececaefe16': 'Find next',  # BookForge.py:2868
    'sa7cf7b25a7': 'Replace',  # BookForge.py:2868
    's606bf0a890': 'Replace all',  # BookForge.py:2868
    'saac8efc597': 'Fit page',  # BookForge.py:2896
    's0071b9d89d': 'Fit width',  # BookForge.py:2896
    'se18d1468cf': 'Actual size',  # BookForge.py:2896
    'sf1fbb2b43d': 'Preview',  # BookForge.py:2901
    's9b3cbed5c4': 'Zoom',  # BookForge.py:2934
    's15de33a388': 'Two pages side by side',  # BookForge.py:2938
    's074a00c2f6': '◀  Previous',  # BookForge.py:2948
    's3098602cff': 'Next  ▶',  # BookForge.py:2956
    'sbac8ad129b': 'Check this book...',  # BookForge.py:2970
    'sf5d1e21feb': 'Edit this page...',  # BookForge.py:2971
    'sb53a753103': '✎  Edit this chapter',  # BookForge.py:2973
    'sb11746f8f5': '◀  Back to settings',  # BookForge.py:2975
    's319543c20d': '↻  Update preview',  # BookForge.py:2977
    'sf906023248': 'Generate printing files  ▶',  # BookForge.py:2979
    's42decf6d33': 'wraparound cover (back, spine, front)',  # BookForge.py:3048
    'sb59996a3d8': 'Printing sheets show how pages are arranged and folded.',  # BookForge.py:3057
    's8b656a5dd9': 'Cover',  # BookForge.py:3081
    'saf691a65cc': 'pages {0}-{1} of the book',  # BookForge.py:3198
    's49b24e858d': 'page {0} of the book',  # BookForge.py:3199
    's5eae06db7f': 'Out of date',  # BookForge.py:3247
    's6c14a4b09e': 'Preview — out of date',  # BookForge.py:3257
    's0f693398dd': 'Edit contents',  # BookForge.py:3359
    's7b3e419ff9': 'Edit table of contents',  # BookForge.py:3379
    'sa6d65de89e': "Rename, reorder, hide and add entries, and type your own page numbers. The chapters themselves don't change, and a typed number doesn't move a chapter.",  # BookForge.py:3380
    'sfd4c6daed3': 'Contents entries',  # BookForge.py:3386
    's3f94d8ba89': 'Add entry...',  # BookForge.py:3396
    's6691687d4e': 'Rename...',  # BookForge.py:3396
    's26a413ed99': 'Page number...',  # BookForge.py:3396
    's240e45e395': 'Show / hide',  # BookForge.py:3396
    'sf048921737': 'Indent / outdent',  # BookForge.py:3396
    's18ffc873a1': 'Remove entry',  # BookForge.py:3396
    's7e3bfd255d': 'Undo all changes',  # BookForge.py:3396
    'se43ec14e94': 'Keys: F2 rename, F3 page number, Space show / hide, Alt+↑ / Alt+↓ move, Alt+→ / Alt+← indent / outdent, Insert add, Delete remove. Double-click an entry or its page number to type in the list.',  # BookForge.py:3410
    'sd97d1ee339': 'Show',  # BookForge.py:3422
    's5f3097d9be': 'Entry on the contents page',  # BookForge.py:3422
    'sfb06270f7c': 'Page',  # BookForge.py:3423
    's6801ffa385': 'Contents page preview',  # BookForge.py:3451
    's58fabfa708': 'Sample',  # BookForge.py:3451
    'sfa82d84ee7': 'Your entries',  # BookForge.py:3462
    'sf47f69b790': 'Last preview',  # BookForge.py:3462
    's08ca22e481': 'Update preview',  # BookForge.py:3475
    's9b09680877': 'Preview book',  # BookForge.py:3486
    's77dfd2135f': 'Cancel',  # BookForge.py:3486
    'scfea419c3b': 'Apply',  # BookForge.py:3486
    's0d612c12d2': 'auto',  # BookForge.py:3588
    's020a8bae0f': 'Page numbers shown are from the last preview or build.',  # BookForge.py:3607
    'sc80f10b250': 'Page numbers appear here after you preview the book.',  # BookForge.py:3607
    's384847079f': 'Italic = changed by you.',  # BookForge.py:3609
    'sffafe38ee2': '“(typed)”: a page number you typed - it stays as it is. The others are worked out from the finished layout each time the book is made.',  # BookForge.py:3614
    's0b42019022': '{0} typed.',  # BookForge.py:3616
    's0b7e9edadb': 'Rename entry',  # BookForge.py:3704
    'sbcfebe4447': "Text on the contents page (leave it empty to use the chapter's own title):",  # BookForge.py:3704
    'sc46adada76': "Page number to print beside this entry in the contents (it doesn't move the chapter). Leave it empty to use the number worked out from the layout.",  # BookForge.py:3715
    's61be878ab6': 'Add an entry',  # BookForge.py:3799
    'sa483361f0c': 'Text of the new entry (for example “Map” or “Afterword”):',  # BookForge.py:3799
    'sa6853d4933': 'Page number to show (optional):',  # BookForge.py:3803
    's8720975b25': 'Chapters stay in the book, so their entry is hidden from the contents instead (Show / hide brings it back). To take a chapter out of the book, untick it on the Chapters & Contents step.',  # BookForge.py:3818
    'sd27de0796f': 'Go back to the automatic contents?',  # BookForge.py:3836
    'sa198a26356': 'Throw away the changes made in this window?',  # BookForge.py:3903
    's4a6b05ac14': 'Keep the changes you made to the contents?',  # BookForge.py:3913
    's65ac08d30b': 'Exact page',  # BookForge.py:3977
    's55f1407482': 'The contents page of your last preview, as it printed.',  # BookForge.py:3978
    'sf740f57a05': 'Changed since your last preview: click Update preview to see it again.',  # BookForge.py:3978
    'sc31ae71cbc': 'No preview yet. Click Update preview to make the contents page.',  # BookForge.py:3983
    'sb182626b41': 'No preview yet',  # BookForge.py:3988
    'sce6fa91e1c': 'The page as it prints appears here after a preview.',  # BookForge.py:3989
    's207ea24265': 'the contents page is off (Book Structure)',  # BookForge.py:4010
    'sd95a937840': 'Turn the contents page on in the Book Structure step.',  # BookForge.py:4012
    's39ce74b8d1': '… and {0} more entries',  # BookForge.py:4047
    'sd67ee40e13': 'Your entries as edited here (fonts and spacing are close, not exact).',  # BookForge.py:4050
    's01ec03e50e': 'Numbers: typed ones and those from your last preview.',  # BookForge.py:4051
    'sdbf06e3f4b': 'Only typed numbers are shown until you preview the book.',  # BookForge.py:4052
    'sde7dea7173': 'Letter (8.5 x 11 in)',  # BookForge.py:4077
    'scca9f899a9': 'US Letter paper: prints on a home printer with nothing to trim. Often used for workbooks, manuals and large-print books.',  # BookForge.py:4077
    's5562bf1983': 'Half Letter / Digest (5.5 x 8.5 in)',  # BookForge.py:4079
    's679ac412b5': 'Half a Letter sheet. Often used for digests, booklets and small paperbacks.',  # BookForge.py:4079
    's6626471067': 'Trade Paperback (6 x 9 in)',  # BookForge.py:4081
    'sa7521a0945': 'The most common trade paperback size: novels, memoirs and non-fiction.',  # BookForge.py:4081
    's5226f05ce8': 'Paperback (5 x 8 in)',  # BookForge.py:4082
    'sefa169164b': 'A compact paperback size, often used for novels.',  # BookForge.py:4082
    'sbbcd539bad': 'Mass Market (4.25 x 6.87 in)',  # BookForge.py:4083
    's0c76e2a2ef': 'The small pocket paperback sold in supermarkets and airports.',  # BookForge.py:4083
    's3a31bbc9d2': 'The standard sheet outside North America. Often used for workbooks and manuals.',  # BookForge.py:4084
    's86cf2f754f': 'Half an A4 sheet. Often used for novels, notebooks and booklets, especially in Europe.',  # BookForge.py:4085
    's468f2d8b68': 'Legal (8.5 x 14 in)',  # BookForge.py:4087
    's5f242ac9f3': 'US Legal paper: tall pages, seldom used for books.',  # BookForge.py:4087
    's69020b6be6': 'Pocket (4 x 6 in)',  # BookForge.py:4088
    's6786ea010e': 'A small pocket book: journals, poetry, gifts.',  # BookForge.py:4088
    'sbd5556df85': 'Trade (5.25 x 8 in)',  # BookForge.py:4089
    's5ca52cdc48': 'A slim trade paperback size, often used for fiction.',  # BookForge.py:4089
    'sc0c83df6e4': 'Textbook (7 x 10 in)',  # BookForge.py:4090
    's7592d813e9': 'Often used for textbooks, workbooks and manuals.',  # BookForge.py:4090
    's0877a8110d': 'Large (8 x 10 in)',  # BookForge.py:4091
    's990295fc2e': "Large pages: photo, art and children's books.",  # BookForge.py:4091
    's3f24cbc9cf': 'Square (8 x 8 in)',  # BookForge.py:4092
    's83c6cdf954': "Square pages: picture, photo and children's books.",  # BookForge.py:4092
    'scd4fbd48a0': 'Square (8.5 x 8.5 in)',  # BookForge.py:4093
    's53a1c9e7a3': 'A print-on-demand size close to the UK B-format paperback, often used for fiction.',  # BookForge.py:4094
    's47831bb71c': 'A print-on-demand size (170 × 244 mm), often used for non-fiction.',  # BookForge.py:4095
    'se7b3c796aa': 'A print-on-demand size, often used for cookbooks, textbooks and workbooks.',  # BookForge.py:4096
    's80c03d0bbd': 'A print-on-demand size a little narrower than Letter: workbooks and manuals.',  # BookForge.py:4097
    's171a60ccdc': 'Postcard size: a small pocket book.',  # BookForge.py:4098
    's759aa3ab84': 'A large ISO size between A4 and A3: art books and portfolios.',  # BookForge.py:4099
    'sa6a81bc7b1': 'An ISO size between A5 and A4: textbooks, journals and notebooks.',  # BookForge.py:4100
    'sf3037c4987': 'An ISO size between A6 and A5: small paperbacks.',  # BookForge.py:4101
    'sb7efba1db6': 'The Japanese B5: magazines, textbooks and notebooks in Japan.',  # BookForge.py:4102
    's4badf8b7d6': 'The Japanese B6: paperbacks and manga in Japan.',  # BookForge.py:4103
    's4e7bd3373d': 'A-format Paperback (111 x 178 mm)',  # BookForge.py:4104
    'sdff613fb4c': 'The UK mass-market paperback.',  # BookForge.py:4104
    'sc3cf74557a': 'Penguin Small Paperback (111 x 181 mm)',  # BookForge.py:4105
    's0c7529c1fd': 'The classic small Penguin paperback.',  # BookForge.py:4105
    'sd8c9bba3ec': 'Crown Octavo (123 x 186 mm)',  # BookForge.py:4106
    's7417579bcb': 'A traditional British book size, often used for fiction.',  # BookForge.py:4106
    'sfa3dbcd0ec': 'Large Crown Octavo / B-format (129 x 198 mm)',  # BookForge.py:4107
    'sfb0194d72d': 'The UK B-format paperback: literary fiction and non-fiction.',  # BookForge.py:4107
    's8edd9b241f': 'Demy Octavo (138 x 216 mm)',  # BookForge.py:4109
    's885d20a6fa': 'A traditional British size, often used for hardback fiction and non-fiction.',  # BookForge.py:4109
    's767264f6a9': 'Royal Octavo (156 x 234 mm, 6.14 x 9.21 in)',  # BookForge.py:4111
    'sd75904198f': 'A traditional British size, often used for hardbacks and non-fiction.',  # BookForge.py:4111
    'sf225a2aef2': 'Crown Quarto (189 x 246 mm, 7.44 x 9.69 in)',  # BookForge.py:4113
    'sd267c088aa': 'A large traditional British size: illustrated books.',  # BookForge.py:4113
    's6cad1c5b96': 'Large Crown Quarto (201 x 258 mm)',  # BookForge.py:4114
    'sc6675b3ff4': 'Demy Quarto (219 x 276 mm)',  # BookForge.py:4115
    's297d22080a': 'A large traditional British size: art and illustrated books.',  # BookForge.py:4115
    's0d765749f3': 'Royal Quarto (237 x 312 mm)',  # BookForge.py:4116
    's8794768d00': 'The largest traditional British size here: art books and portfolios.',  # BookForge.py:4116
    's329fd99785': 'Your own size: type its width and height in inches (each from 0.1 to 200).',  # BookForge.py:4117
    's322b3d62bb': 'Dedication Preview',  # BookForge.py:4128
    'sa33dbd7dfe': 'Extra Page Preview',  # BookForge.py:4129
    'se820559c59': 'Bigger view',  # BookForge.py:4144
    's1cf6a7eb9f': 'Not printed: a PDF kept as it is gets no added pages.',  # BookForge.py:4310
    'sa2964ae790': 'No dedication page: type one in Dedication to add it.',  # BookForge.py:4310
    's7a2cef5fec': 'No extra page: give it a heading or some text to add it.',  # BookForge.py:4310
    's49255110e3': 'Click Update preview to see this page as it will print.',  # BookForge.py:4310
    'sf781f6ed55': 'Not printed',  # BookForge.py:4317
    'sa2d05a1d8b': 'To add pages, choose “Rebuild as an editable book” on the Import Book step.',  # BookForge.py:4318
    's9ffeec3e74': 'Only printed when it has words.',  # BookForge.py:4318
    'sf17631716b': 'This page is shown as it prints once a preview has been made.',  # BookForge.py:4318
    's49954e7a89': 'The page as it will print, from your last preview.',  # BookForge.py:4331
    's7fa869f6d7': 'Click Update preview to see your changes.',  # BookForge.py:4335
    's76eee94b6b': 'A sample drawn from your settings. Update preview makes the exact page.',  # BookForge.py:4339
    'sb6c31c22eb': 'One page',  # BookForge.py:4373
    's2bde101117': 'Spread',  # BookForge.py:4373
    's42fe00aa46': 'Pages {0}-{1} of {2}',  # BookForge.py:4457
    'sc10e74900e': 'Page {0} of {1}',  # BookForge.py:4458
    'safb43a8e7c': 'Pages: after a preview',  # BookForge.py:4462
    'sbbfa773e5a': 'Close',  # BookForge.py:4577
    's226bf0d00b': 'Designed in the page designer (Book Structure). Preview book shows it as it prints.',  # BookForge.py:4709
    's92185e8a6b': 'Title page is off (Book Structure)',  # BookForge.py:4715
    's88031cfd77': "Your book's title",  # BookForge.py:4718
    'sa8342b2a29': 'Number (1.)',  # BookForge.py:4772
    'sf24cd1d8fc': 'Chapter N:',  # BookForge.py:4772
    's24c4f19c0d': "Your book's text will appear here, set in the font, size and line spacing you choose. Pick a source on the Import Book step to see your own pages here.",  # BookForge.py:4836
    'se3c6bf0555': 'Bottom center',  # BookForge.py:4881
    's7065cbf3f1': 'Hide ⌃',  # BookForge.py:4984
    'sa7f6df4c6f': 'Show ⌄',  # BookForge.py:4984
    'sd10c5d4f3f': 'First side',  # BookForge.py:5003
    's0e7ac7a638': 'Second side',  # BookForge.py:5003
    's43272d17ae': 'Front (fronts file)',  # BookForge.py:5004
    'se223385389': 'Back (backs file)',  # BookForge.py:5004
    's6184d6847d': 'blank',  # BookForge.py:5045
    's6da13addb0': 'Source',  # BookForge.py:5074
    's923a993483': 'Chapters to print',  # BookForge.py:5074
    's66db6a3945': 'Book pages',  # BookForge.py:5074
    's178df22a0e': 'Files to make',  # BookForge.py:5075
    's7f0043e684': 'Binding',  # BookForge.py:5075
    'sef5e4f6258': 'Printer sheets',  # BookForge.py:5075
    'sf16eadab2a': 'Printing',  # BookForge.py:5076
    'se1023970a4': 'Cover spine',  # BookForge.py:5076
    's2b08d14eee': 'Saved in',  # BookForge.py:5076
    's9e7c0f331d': 'Print preview',  # BookForge.py:5083
    's9d8e74ed47': 'Previous sheet',  # BookForge.py:5098
    's924e048d6c': 'Next sheet',  # BookForge.py:5104
    's744396d085': 'Open the full preview, made with your current settings:',  # BookForge.py:5108
    's5a09e525c2': 'Printing sheets',  # BookForge.py:5116
    'sf71a56142c': 'Ready to generate',  # BookForge.py:5124
    's5630540c7e': 'Generate printing files',  # BookForge.py:5136
    's2ef18353ba': '⚠ Check a setting',  # BookForge.py:5167
    's4ce934f685': 'Almost ready',  # BookForge.py:5170
    's513ebee86e': 'The source is read when you preview or generate the files.',  # BookForge.py:5171
    's1b05b38a42': '✓ Ready for output',  # BookForge.py:5173
    'se06f112cf8': 'No blocking problems found in your settings.',  # BookForge.py:5174
    'sdceb542ff4': 'two-sided',  # BookForge.py:5185
    's61a69489fe': 'one-sided',  # BookForge.py:5185
    'sb415231e90': 'Small layout',  # BookForge.py:5186
    's1aa36787e2': 'Reading order',  # BookForge.py:5188
    's495768f49b': "Imposed PDF for binding isn't ticked: the pages print in reading order.",  # BookForge.py:5204
    's6853f5d685': 'Preview the book to see its printing sheets.',  # BookForge.py:5206
    's2b697b0db6': 'An example: a 32-page book with your settings. Preview your book to see its own sheets.',  # BookForge.py:5226
    's34173d74a0': '(Counted in your last preview: settings changed since.)',  # BookForge.py:5230
    's1e7ec16ee4': 'The innermost sheet of its signature: it prints first and goes in the middle.',  # BookForge.py:5237
    'se0783ef96e': 'The outermost sheet of its signature: it prints last and goes outside.',  # BookForge.py:5239
    's811928345a': 'Each folded sheet is a signature of its own.',  # BookForge.py:5243
    'sfe2c78819f': 'Numbers upside down print upside down: folding brings those pages the right way up.',  # BookForge.py:5245
    'sd3bf0cdd53': 'Blank pages at beginning',  # BookForge.py:5499
    's82f2dacaa8': 'Blank pages at end',  # BookForge.py:5499
    's82bb36c47e': 'When the source has been read, this says whether the contents fit on one page.',  # BookForge.py:5612
    's51014c6672': ' Tick to fit them on one page.',  # BookForge.py:5622
    'sc6ce62fae5': ' They are too long to fit on one page at a readable size.',  # BookForge.py:5623
    's3c286e5338': 'The contents fit on one page as they are.',  # BookForge.py:5626
    's62493fd7b9': 'The book was changed',  # BookForge.py:5645
    'sf082c6fe52': 'Settings were changed',  # BookForge.py:5647
    'sdf5880a00e': 'The custom page-number position is inside the text area, so the numbers would print over the text. Move it into a margin, or choose how the text meets it under “When the number is inside the text area”: it goes through the number, or flows around it.\n\n(Page Design → Page numbers & headers)',  # BookForge.py:5714
    'sbbf94ac253': 'Configure ⌄',  # BookForge.py:5923
    's60fb512f07': 'Import your book',  # BookForge.py:6045
    'sbf1199aae9': 'Choose your source file and let BookForge prepare the text, images and chapters.',  # BookForge.py:6045
    's3a3020a4bf': 'Book Details',  # BookForge.py:6047
    's69a1cf20e6': 'Set the title, author, credits and optional introductory pages.',  # BookForge.py:6047
    's45350a0243': 'Book Structure',  # BookForge.py:6048
    's22af189899': 'Choose which pages come before and after the chapters, and how the contents page looks.',  # BookForge.py:6048
    's9b151788f2': 'Chapters & Contents',  # BookForge.py:6050
    's6fbb8afa2b': 'Review chapter detection, organize your text and customize the table of contents.',  # BookForge.py:6050
    's6250748b77': 'Page Design',  # BookForge.py:6052
    's7aff2b8356': 'Set your trim size, margins, typefaces, chapter headings and page numbering.',  # BookForge.py:6052
    's97a408f0f4': 'Book Editor',  # BookForge.py:6054
    's4dae64cb18': 'Edit individual chapters and special pages without losing the original book structure.',  # BookForge.py:6054
    's40a5c108ac': 'Print & Export',  # BookForge.py:6056
    's77958204d2': 'Create reading-order PDFs, imposed sheets for binding, covers or digital files.',  # BookForge.py:6056
    's8ccd329984': 'New book',  # BookForge.py:6063
    's5151bb3fa2': 'Ctrl+S',  # BookForge.py:6065
    's77c9fa015f': 'Open source file...',  # BookForge.py:6067
    'sa30f662027': 'Ctrl+P',  # BookForge.py:6069
    'sa85363cb78': '▶  Generate printing files',  # BookForge.py:6070
    's3732a5aeec': 'Ctrl+G',  # BookForge.py:6070
    'sf5946a0aed': 'Forgemaster: check and finish the book...',  # BookForge.py:6071
    'sb5797bbc49': 'Save settings as preset...',  # BookForge.py:6079
    's4d1483155b': 'Load preset...',  # BookForge.py:6080
    's3eb3a2ae33': 'Save typography preset...',  # BookForge.py:6081
    'scf83f6d490': 'Apply typography preset...',  # BookForge.py:6082
    's4112b7fbba': 'Reset all settings to defaults',  # BookForge.py:6083
    's3e3e2df882': 'Settings & storage...',  # BookForge.py:6084
    's9e51932ea7': 'Interface language...',  # BookForge.py:6085
    'sf83b6fe3ae': 'Exit',  # BookForge.py:6087
    's2c3cafa4db': 'File',  # BookForge.py:6088
    's6c1c962b26': 'How to use, print and bind',  # BookForge.py:6090
    's791b4a5f90': 'First book walkthrough',  # BookForge.py:6091
    'saf6ec4905a': 'Bookbinding terms…',  # BookForge.py:6092
    's266695479a': 'Keyboard shortcuts',  # BookForge.py:6093
    's065d9ea5cb': 'Fonts & licences',  # BookForge.py:6095
    's0184bbf0b2': 'Check for updates...',  # BookForge.py:6096
    's6b21fb791a': 'About',  # BookForge.py:6097
    'sc47ae15370': 'Help',  # BookForge.py:6098
    'se6a9c51d03': 'Guided mode: the main settings of each step; Configure opens the others. Nothing was changed.',  # BookForge.py:6224
    's62b43891dd': 'Advanced mode: every setting of each step is shown. Nothing was changed.',  # BookForge.py:6228
    's90b6ff312b': "Choose your book's file, or drop it on this page. BookForge reads the text and finds the chapters; for most books nothing else on this step is needed.",  # BookForge.py:6234
    'sb6d5d6ab2f': 'Check the title, subtitle and author: they go on the title page and the cover. Leave a box empty to use what the file says.',  # BookForge.py:6236
    'sfb2ceac514': 'Choose the pages before and after the story: title page, bookplate, contents. The standard choices suit most books, so you can skip this step.',  # BookForge.py:6238
    's42c3014a65': 'Check the chapters BookForge found. If one is missing or split in the wrong place, change how chapters are found, or rename and join them here.',  # BookForge.py:6240
    's3bcd812e31': 'Choose the book page size and look at the page preview beside the settings. A good start: 5.5 × 8.5 in (Digest), which prints two pages on each side of a Letter sheet in folio.',  # BookForge.py:6242
    'sbc2f626d91': 'Change the words, styles or fonts of a chapter if you need to. Skip this step when the text is fine.',  # BookForge.py:6245
    's6347ee24a1': 'Tick the files you want, set Binding & imposition and your printer, then click Generate printing files. Not sure which layout? Click Help me choose… in Binding & imposition.',  # BookForge.py:6247
    'seed6bfb410': 'Required',  # BookForge.py:6251
    's9ef937556e': 'Recommended',  # BookForge.py:6251
    's0c6c4102d4': 'Optional',  # BookForge.py:6251
    's69a52c6de6': 'Next:',  # BookForge.py:6272
    's48a7b8889e': 'optional',  # BookForge.py:6272
    's3f8558f95c': "Choose your book's file: EPUB, PDF, Word, text, Markdown or a web page. BookForge reads the text and finds the chapters. Your file itself is never changed.",  # BookForge.py:6299
    's09a6281cb5': 'Choose a file…',  # BookForge.py:6301
    's565014ba29': "Check the book's details",  # BookForge.py:6302
    's255fcb76b9': 'The title, subtitle and author print on the title page and the cover. An empty box uses what the file says.',  # BookForge.py:6303
    'sb658842568': 'Front and back pages',  # BookForge.py:6305
    'sb3fef1ef0e': 'Choose what comes before and after the story: a title page, a bookplate (“This book belongs to”), a dedication, the contents page. The standard choices suit most books.',  # BookForge.py:6306
    's251298e232': 'Check the chapters',  # BookForge.py:6309
    's4b55801558': 'Check that each chapter was found where it really starts. If not, change how chapters are found, or rename and join chapters in the list.',  # BookForge.py:6310
    's4270a67ef8': 'Page size and typography',  # BookForge.py:6312
    'se8904f7c7f': 'The book page size is the size of each finished page: its trim size. Then choose the fonts, text size and margins; the page beside the settings shows a sample.',  # BookForge.py:6313
    'sac57ee5b7c': 'Preview book shows every page exactly as it will print. Nothing is saved, so preview as often as you like, then go back and change anything.',  # BookForge.py:6317
    's6727f88828': 'Choose how to print',  # BookForge.py:6320
    's3be7a0a765': 'Choose how the pages go on the printer paper. Folio, the simplest, folds each sheet once; folded sheets nested together make a signature. Then say whether your printer prints on both sides.',  # BookForge.py:6321
    'sc163a2449f': 'Help me choose…',  # BookForge.py:6323
    's5de0a9ebeb': 'Generate the printing files',  # BookForge.py:6324
    's604b9eeb65': 'Generate printing files saves the PDFs and a “READ ME - printing notes” file with the folding steps, all in one folder. Print one test sheet first and fold it: the page numbers should run in order.',  # BookForge.py:6325
    's88b08baa84': 'The walkthrough is closed. Help > First book walkthrough carries on from where you stopped.',  # BookForge.py:6382
    's2b06bc6b8c': 'No book chosen yet.',  # BookForge.py:6392
    's06d4ba02ca': 'Your book: the text you pasted.',  # BookForge.py:6394
    's503becfc6b': 'Your book:',  # BookForge.py:6395
    's74eb12bc14': 'Import a book first.',  # BookForge.py:6397
    's7698df7c32': 'Title:',  # BookForge.py:6401
    's844550ab73': 'Author:',  # BookForge.py:6401
    'sfb360f9c09': 'yes',  # BookForge.py:6403
    'sfd12863535': 'no',  # BookForge.py:6403
    'sacfe7df810': 'Title page:',  # BookForge.py:6404
    's8484e364ad': 'Contents page:',  # BookForge.py:6404
    's48da004592': 'Bookplate:',  # BookForge.py:6405
    's6eef664840': 'None',  # BookForge.py:6405
    's6eef245e17': '1 chapter found.',  # BookForge.py:6408
    's0a39cb0cb3': 'No preview yet.',  # BookForge.py:6412
    's1434817b04': 'Settings changed since then.',  # BookForge.py:6413
    'sde671cc51c': 'Book page size:',  # BookForge.py:6420
    's181b6cbc1c': "“Imposed PDF for binding” isn't ticked (Output formats): no pages are arranged on sheets.",  # BookForge.py:6424
    's5294caa137': 'Ready to generate.',  # BookForge.py:6428
    'sa4324398b3': 'Close the walkthrough. Help > First book walkthrough carries on from here.',  # BookForge.py:6453
    'sa61d4e2999': 'Now:',  # BookForge.py:6469
    'sffdc125294': 'Terms:',  # BookForge.py:6474
    'sb52b36b726': 'Back',  # BookForge.py:6488
    'sb6fffc5ab7': 'Start again',  # BookForge.py:6489
    'sb74bdee9c3': 'Finish',  # BookForge.py:6492
    'sbc981983e7': 'Next',  # BookForge.py:6492
    's223cd4fa9d': "Settings in this section that are not BookForge's standard values. Click to open it and see them.",  # BookForge.py:6592
    'sdab5f1e686': 'BOOKMAKING • TYPESETTING • IMPOSITION',  # BookForge.py:6626
    's6403f2b7eb': 'New',  # BookForge.py:6633
    'scf9b77061f': 'Open',  # BookForge.py:6633
    'sefc007a393': 'Save',  # BookForge.py:6633
    'sc7f73bb54d': 'Settings',  # BookForge.py:6633
    's3936e77082': '☀  Light mode',  # BookForge.py:6641
    's69a05da825': '☾  Dark mode',  # BookForge.py:6641
    's8bf95ea372': 'Log',  # BookForge.py:6689
    's2e02623966': 'Continue',  # BookForge.py:6696
    'sc529ad7020': 'Ready. Pick a source, check the chapters, then click Preview book.',  # BookForge.py:6704
    'sd60ec603d8': 'YOUR WORKSPACE',  # BookForge.py:6742
    's563dc64477': 'Expand the sidebar',  # BookForge.py:6747
    'sd9d308c043': 'Collapse the sidebar',  # BookForge.py:6748
    's70f8bb9a8a': 'Home',  # BookForge.py:6749
    's21ab114259': 'EXPERIENCE',  # BookForge.py:6753
    'sffb8f24360': 'Guided',  # BookForge.py:6755
    's4d06472695': 'Advanced',  # BookForge.py:6755
    's11649e4743': 'New to bookbinding?',  # BookForge.py:6761
    's43e8296d36': 'A short walkthrough shows the way through your first book, and the ? beside a setting explains it. Click here for the full guide.',  # BookForge.py:6768
    's627f5eabb4': 'Walkthrough',  # BookForge.py:6780
    's3977de4ad5': 'Front pages',  # BookForge.py:7011
    's034e273304': 'Chapters',  # BookForge.py:7012
    'scd7fda5317': 'Back pages',  # BookForge.py:7014
    's176fd17feb': 'Recent projects',  # BookForge.py:7372
    'se5bcbe241f': 'New project',  # BookForge.py:7375
    's3e74cdf5d0': '1 chapter',  # BookForge.py:7580
    's443ddb01f4': '{0} pages',  # BookForge.py:7582
    'sb8b2998eda': 'Untitled book',  # BookForge.py:7585
    'seebfb4f727': 'No book yet',  # BookForge.py:7595
    'sc0ae8f6ea8': 'Saved',  # BookForge.py:7597
    's29267269c0': 'Unsaved changes',  # BookForge.py:7599
    's3d56409d02': 'Not saved',  # BookForge.py:7601
    's69cc4a3fe0': 'Not saved as a project yet',  # BookForge.py:7606
    'sa7e3e6ccb5': 'EPUB e-book',  # BookForge.py:7652
    'sf593629ddc': 'Word document',  # BookForge.py:7652
    's3ad1b6c4e3': 'Web page (HTML)',  # BookForge.py:7653
    's53e6c66fca': 'Markdown text',  # BookForge.py:7654
    's9580fcbce0': 'Plain text',  # BookForge.py:7655
    'sf8e514464e': 'PDF document',  # BookForge.py:7656
    'sbbae80e2f5': 'Rich text: headings, italics, bold, pictures',  # BookForge.py:7657
    's3bc3ed4412': 'Markdown: # headings, *italics*, **bold**',  # BookForge.py:7658
    'sae3cb9cda0': 'Plain text: no formatting',  # BookForge.py:7659
    's6faef5f275': 'Fixed pages, printed as they are',  # BookForge.py:7660
    's4db7eccf7e': "Text read from the PDF's pages",  # BookForge.py:7661
    'sc2296b096d': 'Plain text, or Markdown when it uses # headings',  # BookForge.py:7662
    's6e20b668b6': 'Step 1 of 7',  # BookForge.py:7667
    's9e497a6997': "Pick your book's file, or paste its text.",  # BookForge.py:7670
    'scdb7187a37': 'Choose a source',  # BookForge.py:7670
    's555dd27a72': 'A file (EPUB, PDF, Word .docx, TXT, Markdown, HTML)',  # BookForge.py:7676
    's181d13516d': 'Text I paste or type below',  # BookForge.py:7679
    's7d7f408d7c': 'Browse...',  # BookForge.py:7689
    's4a7a5587e6': 'Browse... reads the file straight away, and so does dropping a file on this step. A path you type here is read when you go on, or when you press Re-read source.',  # BookForge.py:7697
    's470ec473c5': 'Browse... reads the file straight away. A path you type here is read when you go on, or when you press Re-read source.',  # BookForge.py:7697
    'sf8cdb1d820': 'Mark chapters with “Chapter 1” lines or # headings. BookForge reads the text when you go on, or when you press Re-read source.',  # BookForge.py:7704
    'sed22e94b9c': '↻  Re-read source',  # BookForge.py:7714
    'sdf0c5b6fd6': 'How BookForge uses a PDF, and what it brings over from the source besides the words.',  # BookForge.py:7731
    's4139acebf8': 'Source options',  # BookForge.py:7731
    'sef13ef4602': 'PDF files:',  # BookForge.py:7738
    's0884dff6b3': "BookForge prints the PDF's own pages exactly as they look, scanned pages too. The text can't be edited or restyled. Use it when the PDF already looks right.",  # BookForge.py:7744
    's257b666186': 'BookForge reads the text out of the PDF, so you can edit it and change its fonts, sizes and page size like any other book. PDFs keep lines, not paragraphs: check the chapters and text afterwards.',  # BookForge.py:7746
    's13a33a94e7': 'Recognize text in scanned pages (OCR)',  # BookForge.py:7761
    'sc7206476b1': 'Language:',  # BookForge.py:7763
    's9482714640': 'Include pictures from the source',  # BookForge.py:7772
    's872af312ae': "Prints the source's pictures where they are in the text (EPUB, Word, web pages, Markdown and rebuilt PDFs). Off: the words only.",  # BookForge.py:7772
    'sba738e7562': "Keep the source's own fonts, sizes, colours and alignment",  # BookForge.py:7775
    's63847f18db': "Keeping the source's look: words the source set in another font, size or colour, and centred, right-aligned or indented paragraphs, look that way in the book too. Normal text follows your Page Design settings. Works for Word, EPUB/HTML and rebuilt PDF files.",  # BookForge.py:7775
    's560a7e09a9': 'Show options ⌄',  # BookForge.py:7781
    'sb732230d98': 'What BookForge leaves out or keeps while it reads the source. The file itself is never changed. A change is used the next time the source is read.',  # BookForge.py:7781
    'se8120fd8cd': 'Text cleanup & section breaks',  # BookForge.py:7781
    's52f0933758': 'Text cleanup',  # BookForge.py:7786
    's6df0ed4355': 'Remove Gutenberg / Standard Ebooks / AO3 boilerplate',  # BookForge.py:7789
    'se1b806822c': 'Leaves out the licence and notes that Project Gutenberg and Standard Ebooks add, and the AO3 site around a saved work page.',  # BookForge.py:7790
    'se9f7c25067': "Skip the source's own contents list",  # BookForge.py:7792
    's67a419c940': "Leaves out the book's own contents page. BookForge makes its own (Book Structure step).",  # BookForge.py:7793
    's49ddeeb3de': 'Skip cover-image page',  # BookForge.py:7794
    's242da18c20': 'EPUB: leaves out the first page when it holds only a picture (usually the cover).',  # BookForge.py:7795
    'sb43bf4b22b': 'Keep text before the first chapter',  # BookForge.py:7796
    'sd23a755383': 'Keeps text that comes before chapter 1, such as a note with no chapter heading. Off: it is left out.',  # BookForge.py:7797
    'sfb5d316b0b': 'Drop empty chapters',  # BookForge.py:7798
    's32a056fabe': 'Leaves out chapters that have a heading but no text.',  # BookForge.py:7799
    's4f9d76c096': 'Keep line breaks inside paragraphs (poetry)',  # BookForge.py:7800
    'se6422bf2c7': 'Text files and pasted text: keeps each line of a poem or song on its own line instead of joining them into one paragraph.',  # BookForge.py:7801
    'sf6aae619c5': 'Section breaks',  # BookForge.py:7810
    'sa1ffa1b80e': 'A section break is the gap between two scenes. How it looks in the book is set on the Page Design step (“Section breaks print as”).',  # BookForge.py:7812
    's975091b848': 'Markers this text uses',  # BookForge.py:7817
    's4b86ea0878': 'Comma-separated. Any paragraph that is just one of these becomes a centred section break.',  # BookForge.py:7818
    's2c1df60275': 'Also treat lines made only of symbols (~~~, ***, •••) as section breaks',  # BookForge.py:7822
    'scae336956e': 'How a text file is split into paragraphs, and how chapters are found, are set on the Chapters & Contents step.',  # BookForge.py:7827
    's252d9226be': 'Chapters & Contents →',  # BookForge.py:7832
    's81a855f817': "File types, chapters, the source's look and PDF files, in plain words.",  # BookForge.py:7837
    'sa747de6ecc': 'How importing works',  # BookForge.py:7837
    's754c3bef92': 'What happens when you import',  # BookForge.py:7842
    'sd67923c3e8': 'BookForge reads your file and finds its chapters, keeping the text word for word. Your file is never changed. Then you check the details and chapters, design the pages, preview and print.',  # BookForge.py:7843
    's006ebffcb1': 'Which files keep their formatting',  # BookForge.py:7845
    's9883f8e84b': 'Word (.docx), EPUB and web pages (HTML) bring their headings, italics, bold and pictures. Markdown brings # headings, *italics* and **bold**. A plain text file has no formatting. A PDF either keeps its pages exactly, or is rebuilt from its text.',  # BookForge.py:7846
    's5e88d53cea': 'Finding chapters',  # BookForge.py:7849
    's3a76276993': 'BookForge starts a new chapter at each chapter heading: a heading in the file, or a line such as “Chapter 1” or “Part One”. Check the result on Chapters & Contents, where you can also change how chapters are found.',  # BookForge.py:7850
    's63db1e8ee6': "When to keep the source's look",  # BookForge.py:7853
    'sf4524ce20a': "Tick “Keep the source's own fonts, sizes, colours and alignment” when special fonts, colours or centred lines matter (a letter, a poem, a fan work's skin). Leave it off for an even look made from your Page Design settings.",  # BookForge.py:7854
    's6d958de2d6': 'PDF: keep the pages, or rebuild',  # BookForge.py:7857
    's697ed397a0': 'Keep the pages when the PDF already looks the way it should print, or it is a scan. Rebuild when you want to change its text, fonts or page size, then check the chapters.',  # BookForge.py:7858
    'sd6e5a4a152': 'What the cleanup settings change',  # BookForge.py:7860
    's7b99f34443': "They decide what is left out or kept while the source is read: publishers' notes, a contents page, a cover page, text before chapter 1, empty chapters, line breaks and section breaks. They never change your file.",  # BookForge.py:7861
    's4ef9217b54': 'What happens next?',  # BookForge.py:7871
    'sdd45465ea1': 'BookForge reads the file and finds the chapters.',  # BookForge.py:7874
    's0a0c6ccfe2': 'You check the book details, structure and chapters.',  # BookForge.py:7874
    's07cb1ab496': 'You design the pages, preview the book, then print or export.',  # BookForge.py:7874
    'sfc347d4cb9': 'What BookForge found in your source',  # BookForge.py:7930
    's2f1bd454f3': 'Import summary',  # BookForge.py:7930
    'sa505fac880': 'Detected chapters',  # BookForge.py:7945
    's935edbe91f': 'Pictures',  # BookForge.py:7945
    'sd26d55c7f8': 'Words',  # BookForge.py:7945
    's177951e22a': 'Formatting in the file',  # BookForge.py:7946
    's4b3d63c33e': 'Text formatting',  # BookForge.py:7946
    's20dbc0e5fe': 'Drop it to read this file',  # BookForge.py:7980
    'sc1874b3416': 'Drop your book file here',  # BookForge.py:7980
    'see8e2494e1': 'Choose your book file',  # BookForge.py:7981
    's31f2ff0d12': "Or click Browse, or type the file's path below. Or paste your own text.",  # BookForge.py:7983
    'sae446f024d': "Click Browse, or type the file's path below. Or paste your own text.",  # BookForge.py:7984
    's99d8a70bd5': 'Pasted text',  # BookForge.py:7999
    'sb3a27300b9': 'Read as plain text',  # BookForge.py:8006
    's1a5cf48f2c': 'The paste box is empty',  # BookForge.py:8022
    'sa22e9c3b6a': 'File not found',  # BookForge.py:8031
    's4f930f1195': 'No file chosen yet',  # BookForge.py:8033
    'sd29da184bf': 'EPUB, PDF, Word, TXT, Markdown or HTML',  # BookForge.py:8033
    's7709a9d861': 'Not included (Source options)',  # BookForge.py:8049
    's50870290a2': '(kept as pages)',  # BookForge.py:8051
    's6438924615': 'Kept from the source',  # BookForge.py:8056
    'sd9387cc252': 'Your Page Design settings',  # BookForge.py:8056
    's0a8f61198c': 'Nothing chosen yet',  # BookForge.py:8059
    's2b4d99ccf1': 'Reading the source…',  # BookForge.py:8061
    'sfe8bb3e589': 'This takes a moment (longer for a PDF read with OCR).',  # BookForge.py:8061
    's1814371018': "Can't read the source yet",  # BookForge.py:8063
    's2c30fc8ac3': "The source couldn't be read",  # BookForge.py:8065
    's3189cf83ad': 'Scanned pages',  # BookForge.py:8067
    's0f790407a5': 'Reading was cancelled',  # BookForge.py:8069
    'sbf2b563610': "The book wasn't changed.",  # BookForge.py:8069
    's6c71ab9484': 'Nothing read yet',  # BookForge.py:8071
    's6a147f0729': 'BookForge reads the source when you continue, or press Re-read source.',  # BookForge.py:8071
    's13f60c5af7': 'The source has changed',  # BookForge.py:8074
    'sb54dcfb7dc': 'Your edited book is kept until you choose: Re-read source starts again from the source.',  # BookForge.py:8074
    's4bbbd3cb99': 'It will be read again when you go on.',  # BookForge.py:8077
    's496c0cb644': '✓ Source read',  # BookForge.py:8079
    's239f0b4618': 'Your chapters and text are ready for review.',  # BookForge.py:8081
    's15899cb771': "BookForge doesn't know this kind of file, so it reads it as plain text.",  # BookForge.py:8084
    'se464a3a13a': 'This source has no fonts, sizes or colours of its own to keep, so its text uses your Page Design settings.',  # BookForge.py:8086
    'sac11700cc4': 'Every chapter is left out: bring chapters back on the Chapters & Contents step.',  # BookForge.py:8089
    's837b4ee414': 'No chapter has any text or pictures, so there is nothing to print.',  # BookForge.py:8091
    's1d1e07e795': 'Notes from reading the source:',  # BookForge.py:8097
    'sa8506cb3e9': 'No source yet',  # BookForge.py:8120
    's52bab9ac29': "Used on the title page and in the e-book, Word and web page files. Leave a box blank to use the source's own.",  # BookForge.py:8123
    'sf04474eb0c': 'Book information',  # BookForge.py:8123
    's768e0c1c69': 'Title',  # BookForge.py:8128
    'se159d05a12': 'Subtitle',  # BookForge.py:8128
    's79379b32cb': 'Author line',  # BookForge.py:8128
    's59c31a2034': 'Extra credit line',  # BookForge.py:8129
    's38393d62cd': 'Edit the title page with formatting...',  # BookForge.py:8141
    's83f0d23f69': 'Add ⌄',  # BookForge.py:8151
    's59a3e46f5d': 'Dedication',  # BookForge.py:8151
    's783b97fcac': 'Type it here. A blank line starts a new paragraph. Leave the box empty and there is no dedication page.',  # BookForge.py:8156
    's4e65e12fe0': 'Additional front page',  # BookForge.py:8160
    'sa3089b7fae': 'Heading',  # BookForge.py:8165
    's2c08017e9a': 'Place it',  # BookForge.py:8166
    'sc324549597': 'After contents',  # BookForge.py:8166
    's996e725756': 'Before contents',  # BookForge.py:8166
    's006448c6c4': 'Before contents: just before the contents page. After contents: just after it, before chapter 1. The page is printed when it has a heading or text.',  # BookForge.py:8167
    's3942b275c9': 'Book Editor lists it as “Extra front page”.',  # BookForge.py:8169
    's0af581031f': 'The title page on or off, the bookplate and the contents page: Book Structure step.',  # BookForge.py:8172
    's31f820710f': 'Title page',  # BookForge.py:8180
    'sdc457361aa': 'Extra page',  # BookForge.py:8180
    's96b2140b53': 'Title Page Preview',  # BookForge.py:8181
    'sc2be56d7e5': 'Your title page and the optional pages, as they will print',  # BookForge.py:8181
    's78c877fbce': 'Optional. A short personal message, on a page of its own after the title page.',  # BookForge.py:8198
    's3b81814df7': 'Optional. An introduction, a note about the author or this edition... with its own heading.',  # BookForge.py:8199
    'se9eb7ffd28': 'Source imported',  # BookForge.py:8203
    's2ccb6793fd': 'Filled in from your source. Type to change it.',  # BookForge.py:8219
    's4fa8abb0b2': "Blank: the source's own is used:",  # BookForge.py:8223
    's6190c423f5': 'e.g. "Translated by Edgar Taylor"  or  "Illustrated by ..."',  # BookForge.py:8225
    's6acba46a2a': 'Blank: the book is called “Untitled”.',  # BookForge.py:8227
    'sa4149a55fc': 'Optional.',  # BookForge.py:8229
    's4b50f3d8b5': "This PDF's pages are printed as they are: BookForge adds no title page, dedication or extra page to it.",  # BookForge.py:8237
    's955c33b71f': 'The title page is off (Book Structure step): these lines are still used in the e-book, Word and web page files.',  # BookForge.py:8240
    's093946913d': 'Formatted in Book Editor: these boxes still set its words, and Book Editor keeps their fonts, sizes and alignment.',  # BookForge.py:8243
    's3a68db0325': 'Opens the title page in Book Editor, for fonts, sizes, bold, italics and alignment.',  # BookForge.py:8246
    's7587de6573': 'Not added: no dedication page is printed.',  # BookForge.py:8268
    's87ebca9aab': 'Not added: no extra page is printed.',  # BookForge.py:8268
    's0656663df6': 'Added: it is printed.',  # BookForge.py:8271
    'sd92d798bc5': 'Added: printed before the contents.',  # BookForge.py:8273
    's58ad6f1515': 'Added: printed after the contents.',  # BookForge.py:8273
    's387d2cb1f3': 'Front matter + Back matter',  # BookForge.py:8284
    's4d411d2d56': 'In print order',  # BookForge.py:8289
    's26351e8521': 'Beginning of the book',  # BookForge.py:8289
    's9d0fe7b8c3': 'Bookplate (“This book belongs to”)',  # BookForge.py:8295
    's508309eb44': 'Where it is printed',  # BookForge.py:8300
    's3a2ab90534': 'On title page',  # BookForge.py:8300
    's5cb63f5c5e': 'Separate page',  # BookForge.py:8300
    's3f786886a4': 'Bookplate wording',  # BookForge.py:8302
    's072a5a0999': 'Contents page',  # BookForge.py:8307
    's352565ad41': 'Text before chapter 1',  # BookForge.py:8310
    'sce269b587d': 'Edit in Book Editor...',  # BookForge.py:8311
    's2ea8b47ca3': 'Blank pages at the beginning',  # BookForge.py:8313
    's2323747bc3': 'How the contents page looks. Its entries come from the chapters; Edit contents changes them one by one.',  # BookForge.py:8316
    's17c24ca303': 'Edit contents...',  # BookForge.py:8322
    's6940523f47': 'Contents heading',  # BookForge.py:8328
    'sa1a46f970b': 'Numbers in front of titles',  # BookForge.py:8329
    'sd47e629c42': 'Contents title case',  # BookForge.py:8331
    'sc17ef03e42': 'As written',  # BookForge.py:8331
    's7b2b69bfe1': 'Title Case',  # BookForge.py:8331
    's7ad1e7b093': 'UPPERCASE',  # BookForge.py:8331
    'sc91082e505': 'Contents spacing',  # BookForge.py:8332
    's8bea48ebe2': '0 = automatic',  # BookForge.py:8335
    'sfbd68dfdc7': 'Entry text size (pt)',  # BookForge.py:8335
    's39bb38e556': 'Page number size (pt)',  # BookForge.py:8337
    's2c929df07a': 'Dot leaders ( ........ 12 )',  # BookForge.py:8339
    's345ee07004': 'Fit contents on one page',  # BookForge.py:8340
    's5c53355307': 'Your own look (the PDF and its preview). 0 and “Same as...” keep the automatic look.',  # BookForge.py:8348
    's1cb2f89697': 'Entry font',  # BookForge.py:8350
    's3ba204ca97': 'Page number font',  # BookForge.py:8352
    's6eba6d9d1e': '0 = from Contents spacing',  # BookForge.py:8354
    'sd656fc844a': 'Space between entries (pt)',  # BookForge.py:8354
    's5e05dc3ea5': '0 = 0.3 in',  # BookForge.py:8356
    's96131e29e4': 'Indent for each level (in)',  # BookForge.py:8356
    'sd7519b2f25': 'Heading font',  # BookForge.py:8357
    's16a0fd3a40': '0 = chapter title size',  # BookForge.py:8359
    'sfe5802fa24': 'Heading size (pt)',  # BookForge.py:8359
    's5451d65c0c': '0 = 20 pt',  # BookForge.py:8361
    's0a8bf1de4b': 'Space under the heading (pt)',  # BookForge.py:8361
    's145bd5099b': 'Page number place',  # BookForge.py:8362
    'sd9c8311c92': 'Leader (with Dot leaders on)',  # BookForge.py:8363
    'sb385609e8a': 'My own leader character',  # BookForge.py:8364
    's549ff26de4': 'End of the book',  # BookForge.py:8367
    'sab2f54e297': '“THE END”',  # BookForge.py:8369
    'sffd07d52d5': 'End pages (afterword, thanks, notes...)',  # BookForge.py:8371
    's30c34dcc07': 'Write in Book Editor...',  # BookForge.py:8372
    's319ae7c84d': 'Lined “Notes” pages',  # BookForge.py:8374
    'sff90ebe84d': 'Blank pages at the end',  # BookForge.py:8379
    'sf47d08cd2b': 'Back-cover text',  # BookForge.py:8380
    's2649d5ae73': "For AO3 and FanFicFare downloads: their work info, summary and author's notes. Ordinary books aren't affected.",  # BookForge.py:8384
    's8a501b9b84': 'Special source options',  # BookForge.py:8384
    's50c81589f7': 'Work info (rating, fandom, tags...)',  # BookForge.py:8391
    's145a9fc897': 'Leave out',  # BookForge.py:8391
    's24e12b8bd4': 'Add a work info page',  # BookForge.py:8391
    's7de22c2286': 'Story summary',  # BookForge.py:8393
    's41da92a607': 'Add a summary page',  # BookForge.py:8393
    'sf46dfe30f7': "Author's notes",  # BookForge.py:8394
    'sa9532a8b2a': 'Set apart (smaller, indented)',  # BookForge.py:8394
    's35d9f7ddd8': 'Keep as written',  # BookForge.py:8394
    'sb9c47c74ac': 'Also removes AO3\'s "Please drop by the Archive and comment" line. Ordinary books aren\'t affected.',  # BookForge.py:8396
    'sf52940ba22': 'Work info is printed on a page of its own; the summary and the notes for the whole work share the next page. Notes inside chapters stay in their chapter, unless they are collected at the end or left out.',  # BookForge.py:8400
    's98ac45ecec': 'Text & formatting of these pages',  # BookForge.py:8405
    's6c137b3f10': "Opens the page in Book Editor, to change its words, fonts, sizes, bold, italics, colours and alignment. A page you haven't changed there is made from the settings here and on Book Details, as always. Dedication and the extra front page: Book Details; back-cover text: Print & Export.",  # BookForge.py:8406
    's02208e2c0a': "“changed”: formatted in Book Editor. Turning a page off here doesn't lose those changes: they are used again when it is back.",  # BookForge.py:8420
    'sf53947202f': 'The parts of your book in the order they are printed',  # BookForge.py:8428
    's0c82067146': 'Book structure overview',  # BookForge.py:8428
    'sa12a342128': 'The exact pages: Preview book.',  # BookForge.py:8435
    's4769831342': 'Your contents page with the settings on this step',  # BookForge.py:8442
    's890965166e': 'Before everything else.',  # BookForge.py:8513
    's4be50e4866': 'After everything else.',  # BookForge.py:8513
    's48007be7cb': 'No page numbers or running heads.',  # BookForge.py:8514
    's03af4b5ada': 'A PDF kept as it is gets no added pages.',  # BookForge.py:8529
    's8c1462b5e6': 'On: designed (the page designer).',  # BookForge.py:8541
    's430d6f51cc': 'On: the title, subtitle, author and credit lines from Book Details.',  # BookForge.py:8542
    's82a687340a': 'Off: the book starts with the next page.',  # BookForge.py:8543
    's944d37d691': 'Not printed: it goes on the title page, which is off.',  # BookForge.py:8546
    's2a76c2cc47': 'Not printed: the title page is designed. Put its words in the design, or choose Separate page.',  # BookForge.py:8548
    's3c25efbe0f': "A line for the owner's name, with a rule under it. Now: on the title page, under the author.",  # BookForge.py:8550
    'sd94730a9af': "A line for the owner's name, with a rule under it. Now: on a page of its own after the title page.",  # BookForge.py:8552
    'se05cd569b1': 'None: no bookplate is printed.',  # BookForge.py:8553
    's57cab69d56': 'Added: on a page of its own after the title page.',  # BookForge.py:8554
    's86c6896aef': 'Not added (Book Details).',  # BookForge.py:8555
    's446f356f58': "On: designed (the page designer), with Edit contents' entries.",  # BookForge.py:8559
    's1c2b18c2fe': 'On: settings and Edit contents below.',  # BookForge.py:8561
    's72bf7cdfc9': 'Off: no contents page. Its settings below are kept for when it is back.',  # BookForge.py:8562
    's54382d4883': 'Printed after the contents, before chapter 1.',  # BookForge.py:8563
    's401825b185': 'None in this book. Text typed in Book Editor is printed here.',  # BookForge.py:8564
    's44158159f8': "On: after the last chapter's text, on the same page.",  # BookForge.py:8565
    's8d08eafe00': 'On, but emptied in Book Editor: nothing is printed.',  # BookForge.py:8566
    'sf4d4f25ddc': 'Off.',  # BookForge.py:8567
    's4ca8210c04': 'Added: after the last chapter and THE END.',  # BookForge.py:8568
    's8a2957c860': 'Not added. Written in Book Editor, it is printed after the last chapter.',  # BookForge.py:8569
    's013276204e': '1 page with a “Notes” heading and lines to write on.',  # BookForge.py:8573
    's66ec66bd23': '{0} pages with a “Notes” heading and lines to write on.',  # BookForge.py:8574
    's7d048bbf30': 'None. Pages with a “Notes” heading and lines to write on, after the last chapter.',  # BookForge.py:8575
    's11305cfbde': 'On the printable cover only, not a page of the book: added.',  # BookForge.py:8576
    's77f34a1e25': 'On the printable cover only, not a page of the book: none yet.',  # BookForge.py:8578
    's293ca1e6a4': 'Rename, reorder, hide or add entries and fix page numbers.',  # BookForge.py:8583
    'se39dc1041c': 'Your changes to the entries are kept.',  # BookForge.py:8584
    's0313c694f8': 'No entries changed yet.',  # BookForge.py:8584
    's8db3368970': 'The contents page is off (Beginning of the book): these settings are kept for when it is back.',  # BookForge.py:8586
    's6a29d5c19d': 'The contents page is designed (the page designer): these settings are kept for the Automatic page.',  # BookForge.py:8586
    's9af8d88f0f': 'Read a source first (Import Book step).',  # BookForge.py:8596
    's835de67cb6': 'work info',  # BookForge.py:8598
    's733359415d': 'a summary',  # BookForge.py:8598
    's133899557f': "author's notes",  # BookForge.py:8599
    's24a67d0d62': 'This book has: {0}.',  # BookForge.py:8602
    's13f7423b25': 'This book has none of these: the settings below change nothing for it.',  # BookForge.py:8603
    'sefe4799012': '1 page',  # BookForge.py:8653
    'sdd19f98875': 'Front',  # BookForge.py:8656
    's83b5f7f80c': 'Blank pages',  # BookForge.py:8656
    'sc3328c39b0': 'Text',  # BookForge.py:8658
    's6dc3c0621b': "The PDF's own pages",  # BookForge.py:8658
    's754e0b98e2': 'Front cover picture',  # BookForge.py:8667
    'sa8d35a42b4': 'designed',  # BookForge.py:8670
    'sa62d1f6ae3': 'with the bookplate',  # BookForge.py:8671
    's46315d319d': 'Bookplate',  # BookForge.py:8673
    's868b561340': 'Work info',  # BookForge.py:8678
    's12b71c3e0f': 'Summary',  # BookForge.py:8679
    'sf5cbdf6bfb': 'Contents',  # BookForge.py:8686
    'se4850ba447': 'Chapter 1',  # BookForge.py:8694
    's7f7f88e421': 'THE END',  # BookForge.py:8703
    'se797c11070': 'after the last chapter',  # BookForge.py:8703
    'sef83cceac9': "Author's notes (collected)",  # BookForge.py:8705
    's84c41375d0': 'End pages',  # BookForge.py:8707
    's019a66ffab': 'Notes pages',  # BookForge.py:8710
    's6d5444157f': 'Front matter',  # BookForge.py:8729
    's19259aa07f': 'Main text',  # BookForge.py:8729
    's3be5e70fe8': 'Back matter',  # BookForge.py:8729
    's706401b7de': 'Find them automatically (recommended)',  # BookForge.py:8752
    'sa620ee4f55': 'Lines that start with Chapter, Part, Prologue...',  # BookForge.py:8752
    'sabcada621d': 'Lines that start with # (Markdown)',  # BookForge.py:8752
    'sfaac2c161e': 'Short lines written in CAPITAL LETTERS',  # BookForge.py:8752
    'sbfe055c86a': 'Headings in the file - biggest size (level 1)',  # BookForge.py:8752
    's5aa9442845': 'Headings in the file - level 2',  # BookForge.py:8752
    'sae7caf6c5d': 'Headings in the file - level 3',  # BookForge.py:8752
    'sca681fab82': 'My own pattern (advanced)',  # BookForge.py:8752
    's8900fd8b07': "Don't split - the whole text is one chapter",  # BookForge.py:8752
    'se265d0c3d8': 'Chapter / Part lines',  # BookForge.py:8752
    's5287aec98e': 'Markdown # headings',  # BookForge.py:8752
    's4d51dbd7ee': 'ALL-CAPS lines',  # BookForge.py:8752
    'sd0d76b0228': 'Heading level 1',  # BookForge.py:8752
    's12d122bab8': 'Heading level 2',  # BookForge.py:8752
    's0b26eb1f17': 'Heading level 3',  # BookForge.py:8752
    's5d279b0a4a': 'Custom pattern',  # BookForge.py:8752
    'sb12e0da1f8': 'No chapters',  # BookForge.py:8752
    's9fe35de3bf': 'No chapters yet',  # BookForge.py:8767
    's08912c53e9': 'Adjust when needed',  # BookForge.py:8774
    's6484cb4407': 'Chapter detection',  # BookForge.py:8774
    'scd2fe8d020': 'How chapters are marked in your text',  # BookForge.py:8779
    'sd534b16a23': 'Find chapters again',  # BookForge.py:8787
    'sbfd045182a': 'The first choice finds chapters by themselves: headings in the file, or lines such as “Chapter 1”, “Part One” or “Prologue”. Choosing another way finds the chapters again at once.',  # BookForge.py:8790
    'sd17ecbec39': 'In text files, a new paragraph starts at',  # BookForge.py:8793
    'sade909162b': 'Blank line between paragraphs',  # BookForge.py:8793
    's4b3020f3ab': 'Each line is a paragraph',  # BookForge.py:8793
    's1d425e8725': '(e.g. ^Part \\d+)',  # BookForge.py:8795
    'saa6a401662': 'My own pattern',  # BookForge.py:8795
    's38b96c4c9a': '“My own pattern” is only used with the choice “My own pattern (advanced)”. A changed paragraph setting is used when you click Find chapters again.',  # BookForge.py:8797
    's8e47f68da7': 'For books in other languages, or with their own words for chapters and parts.',  # BookForge.py:8801
    's45c342fa8b': "Chapter words and the book's language",  # BookForge.py:8801
    'saa1ae496fa': 'Book language',  # BookForge.py:8805
    's7dbcac7224': 'Auto-detect',  # BookForge.py:8808
    's1dec4b3139': 'use its chapter words',  # BookForge.py:8816
    's8bfcde5063': 'My chapter words',  # BookForge.py:8823
    's12a7f6ae2a': 'My part words',  # BookForge.py:8824
    's394603af21': "Copy the language's words here",  # BookForge.py:8827
    's0d06160f66': 'Any language, separated by commas (e.g. Глава, Capítulo, Chapitre). A line of its own that starts with one - and then a number, a word or a title - starts a chapter or a part; # stands for the number (第#章, #. Kapitel), * for a word in front (* Bölüm). Then click Find chapters again.',  # BookForge.py:8829
    's58dcf84365': 'No chapters yet - pick a source on the Import Book step.',  # BookForge.py:8844
    's4ae57de183': 'Click a chapter to see how it starts. Double-click a title to rename it. Click the tick to leave a chapter out.',  # BookForge.py:8848
    's6ace259b84': 'Find a chapter: type part of a title or its first words',  # BookForge.py:8865
    's5b221e9c2a': 'Print',  # BookForge.py:8870
    'sa39be98a6c': 'Starts with...',  # BookForge.py:8872
    'sd3f4cb898f': 'Rename',  # BookForge.py:8899
    's83775b5305': 'Skip / include',  # BookForge.py:8899
    'sb56fa362a9': 'Merge into previous',  # BookForge.py:8899
    'sa97e39bf3f': 'Keys in the list: Space = skip / include, F2 or Enter = rename, Alt+↑ / Alt+↓ = move, Ctrl+click or Shift+click = choose several.',  # BookForge.py:8910
    'sd7ff61d87d': 'Its entries come from these chapters. Edit contents renames, hides, reorders and adds entries and takes your own page numbers, without changing the chapters.',  # BookForge.py:8914
    's1a428989bd': 'Table of contents',  # BookForge.py:8914
    's2559a4b80d': 'Contents page settings',  # BookForge.py:8923
    's7beee5d1d4': 'Selected chapter',  # BookForge.py:8936
    's8a16b8e748': "Wrong split? Select the chapter that shouldn't exist and click “Merge into previous”. Missing chapters? Change “How chapters are marked in your text” under Chapter detection.",  # BookForge.py:8957
    's687a4a17af': 'No chapter matches',  # BookForge.py:9001
    's7388d66750': '{0} of {1}',  # BookForge.py:9009
    's0c73e1741d': 'The first chapter has no chapter before it to merge into.',  # BookForge.py:9017
    'safdd6aedc5': '{0} entries on the contents page',  # BookForge.py:9043
    'sfccaeea8ae': '1 renamed',  # BookForge.py:9044
    'sd7b112a022': '{0} renamed',  # BookForge.py:9044
    's527bdaa785': '1 hidden',  # BookForge.py:9044
    's7dd8971de4': '{0} hidden',  # BookForge.py:9045
    's0b2fdac322': '1 added',  # BookForge.py:9046
    's3f289bed83': '{0} added',  # BookForge.py:9046
    's7860df8898': '1 typed page number',  # BookForge.py:9047
    's969f175766': '{0} typed page numbers',  # BookForge.py:9047
    'se4effedcf3': 'The contents page is off (Book Structure step): these entries are kept for when it is back.',  # BookForge.py:9052
    'se955346a4a': 'PDF kept as pages',  # BookForge.py:9063
    's8eb09df6c6': '1 chapter detected',  # BookForge.py:9066
    's2a06a842a9': 'No chapter open',  # BookForge.py:9077
    'sdd24795c24': 'The words are the Title, Subtitle, Author and credit lines on Book Details (changing one here changes it there). Position: Page Design → Title alignment & position.',  # BookForge.py:9119
    'sd5835da027': 'Its words are the Bookplate wording (Book Structure), which also says where it prints. A print page: in the print PDF and Word, not in the EPUB, web page or text file.',  # BookForge.py:9121
    's8fb8016afd': 'Printed on a page of its own after the title page.',  # BookForge.py:9123
    's72fa1e2e5d': 'Heading and place (before or after the contents): Book Details. Pictures can go here.',  # BookForge.py:9124
    'sa97a9b4079': 'Read from the source (reading it again brings back the original). Printed or not: Book Structure.',  # BookForge.py:9125
    's64f71f57eb': "Notes for the whole work, read from the source (a chapter's own notes are in that chapter). Printed or not: Book Structure.",  # BookForge.py:9128
    'sab660b4cef': 'One line per entry: a new line adds an entry, removing a line hides one. Move up / down move an entry, Indent + makes a sub-entry. Click a page number to type your own.',  # BookForge.py:9130
    'sacbf90a55b': 'Text before the first chapter, read from the source (“Keep text before the first chapter”, Import Book step), or typed here. Printed after the contents. Pictures can go here.',  # BookForge.py:9132
    's765eb52759': 'Printed after the last chapter when “THE END” is on (Book Structure → End of the book).',  # BookForge.py:9134
    's0ba47bcdce': 'Pages after the last chapter and THE END: an afterword, thanks, notes... Printed when it has text. Pictures can go here.',  # BookForge.py:9136
    'se9a3c47923': 'Heading and a short text above the lines of the lined Notes pages (how many: Book Structure). Pages for printing: not in the EPUB, Word, web page or text file.',  # BookForge.py:9138
    's1c82846c49': 'The text on the back cover (Print & Export → Book cover).',  # BookForge.py:9140
    'sd338c8c92a': 'the bookplate is set to None (Book Structure)',  # BookForge.py:9172
    's9a15978610': 'it has no text',  # BookForge.py:9172
    's2e6babae78': 'Work info is set to Leave out (Book Structure)',  # BookForge.py:9172
    's5ac5e2ae1d': 'Story summary is set to Leave out (Book Structure)',  # BookForge.py:9172
    's0e2486021a': "Author's notes are set to Leave out (Book Structure)",  # BookForge.py:9172
    's7d09f6534f': '“THE END” is off (Book Structure → End of the book)',  # BookForge.py:9172
    'sd482be1028': 'there are 0 Notes pages (Book Structure)',  # BookForge.py:9172
    's37c6c57bed': 'changed',  # BookForge.py:9191
    'sa28100fa6a': 'cover',  # BookForge.py:9194
    'sad87109bff': 'empty',  # BookForge.py:9196
    'sda7a687343': 'off',  # BookForge.py:9196
    's08a97b3cb5': 'Edit the page',  # BookForge.py:9259
    's1bf6709340': 'Pick a source first (Import Book step): the front and back pages are edited together with the book.',  # BookForge.py:9259
    's334c426a1e': "This PDF's pages are printed as they are, so BookForge doesn't add pages to it.",  # BookForge.py:9259
    's21da60bc35': 'Formatted in Book Editor, so it is changed there (Back to automatic there lets you type it here again).',  # BookForge.py:9293
    's54dab880df': 'Plain text. For bold, italics, fonts, sizes or alignment use Edit with formatting.',  # BookForge.py:9293
    's2dd80239e1': 'Save project',  # BookForge.py:9316
    's814763db58': "There's no book to save yet - pick a source first.",  # BookForge.py:9316
    's221fd8797a': 'BookForge project',  # BookForge.py:9320
    's6f387f7612': "That file is the book's source, so saving the project there would replace it. The source is never changed by BookForge: save the project under another name.",  # BookForge.py:9324
    'saf03fbef32': 'Stop and open',  # BookForge.py:9356
    's6902b083a9': 'Keep going',  # BookForge.py:9356
    's7e715a2d10': 'Open when finished',  # BookForge.py:9357
    'se457149073': 'Not now',  # BookForge.py:9357
    's10f95772b8': 'BookForge is making the preview. Stop it and open a project?',  # BookForge.py:9361
    'sdc522fba3f': 'Nothing has been saved yet, so nothing is lost: click Preview book again any time.',  # BookForge.py:9361
    's7e14974d4b': 'BookForge is making the printing files. Stop making them and open a project?',  # BookForge.py:9365
    's65e3de183c': "Nothing is saved when they are stopped: the output folder isn't changed.",  # BookForge.py:9365
    's6145027fad': "BookForge is finishing the preview (this can't be stopped). Open a project as soon as it has finished?",  # BookForge.py:9368
    's60e593293c': "BookForge is saving the finished printing files (this can't be stopped). Open a project as soon as they are saved?",  # BookForge.py:9371
    's36dd2e3313': "BookForge is reading the book (this can't be stopped). Open a project as soon as it has finished?",  # BookForge.py:9374
    's3a6a04642e': 'Open project',  # BookForge.py:9483
    's908a819e6e': 'Open another project? Unsaved edits to the current book will be lost.',  # BookForge.py:9486
    'sf7857dcc71': 'All files',  # BookForge.py:9489
    's31b509dd6a': 'Not allowed: keep it in a margin',  # BookForge.py:9538
    's94bf951fc3': 'The text goes through it (the number prints over the text)',  # BookForge.py:9539
    'seb4a6e5f8a': 'The text flows around it',  # BookForge.py:9540
    's41e88fa0ac': 'Custom position: put the number anywhere on the page, even inside the text - the text can flow around it or go through it.',  # BookForge.py:9577
    's99e21f8206': 'Across (% from the spine)',  # BookForge.py:9584
    's9036f4b210': '0 = spine, 100 = outside',  # BookForge.py:9584
    's336ed78673': 'Down (% from the top)',  # BookForge.py:9585
    's5cc0750182': '0 = top, 100 = bottom',  # BookForge.py:9585
    'se7e4bbf9bb': 'Mirror on facing pages',  # BookForge.py:9586
    'sdf8f8ed10e': 'When the number is inside the text area:',  # BookForge.py:9587
    'sccd6903a1a': 'Clearance around the number (pt)',  # BookForge.py:9604
    's8ffd78ad2f': 'Narrowest text beside it (in)',  # BookForge.py:9605
    's6f42f4b78d': 'less: the text goes below it',  # BookForge.py:9605
    'sc540ae6903': 'Page number, across',  # BookForge.py:9638
    's9e47a0b638': 'Page number, down',  # BookForge.py:9639
    's0009ad097f': 'left page',  # BookForge.py:9711
    'se7793c8f21': 'right page',  # BookForge.py:9712
    's03cc796b88': 'Percent of the whole finished page (not of the text area); the middle of the number sits on the point. Mirror off: measured from the left edge of every page.',  # BookForge.py:9716
    'sffc5b470b0': 'This is inside the text area (grey): the text flows around the numbers - it runs beside them on the wider side and at full width above and below them.',  # BookForge.py:9721
    's08fef9f574': 'This is inside the text area (grey): the numbers would print over the text, so the preview and the printing files are not made. Move it into a margin, or choose how the text meets it under “When the number is inside the text area”.',  # BookForge.py:9725
    'sb0ba215aab': 'This is inside the text area (grey): the numbers print over the text. BookForge does not move the text out of their way.',  # BookForge.py:9730
    's02bfbdc65d': 'It is at the very edge of the page: part of the number may be cut off.',  # BookForge.py:9734
    'sccc892dad3': 'The running headers are at the top of the page too and may overlap the numbers.',  # BookForge.py:9737
    's1f77e83907': 'Choose...',  # BookForge.py:9762
    'sbc474b2b22': 'Digit pictures folder',  # BookForge.py:9764
    'sdc5cb59a57': 'Number pictures folder',  # BookForge.py:9765
    'sc4bb047317': 'File names',  # BookForge.py:9766
    's386fbb173d': 'Picture height (pt)',  # BookForge.py:9772
    's141b8e3ee1': 'Space between digits (pt)',  # BookForge.py:9773
    's65168f3fd0': 'The pages before chapter 1 keep i, ii, iii (Numbering: Roman front matter); these numerals are for chapter 1 on.',  # BookForge.py:9819
    'se476437f7c': 'Top center',  # BookForge.py:9823
    's94a3d163c8': 'The running headers have the top centre, so the numbers are printed at the top outside edge.',  # BookForge.py:9824
    's51caee386a': 'Middle outside edge: halfway down the outside margin - on the left of left-hand pages, on the right of right-hand pages.',  # BookForge.py:9826
    'sefcddd6d10': ' The copies saved in the project will be used.',  # BookForge.py:9847
    'sc6f649ece7': ' Until then the numbers print as 1, 2, 3.',  # BookForge.py:9849
    'sf69757661c': 'All ten digit pictures can be used. Sample: 128 and 3,047.',  # BookForge.py:9851
    'sb53677c457': 'Folder with the digit pictures 0-9',  # BookForge.py:9889
    's71941b2d6c': 'Digit pictures',  # BookForge.py:9894
    'sa87a3d9de0': 'Folder with a picture for each page number',  # BookForge.py:9907
    'sec1cfec792': 'Number pictures',  # BookForge.py:9913
    's38d06c5389': 'Edit with formatting...',  # BookForge.py:9935
    's0265b9e6e0': 'Page designs',  # BookForge.py:9944
    's87f8fde71c': 'Book size & pages',  # BookForge.py:9945
    's122f69f25b': 'Margins & spacing',  # BookForge.py:9945
    'sf57e08951a': 'Fonts & typography',  # BookForge.py:9946
    'sadc2063e94': 'Chapter styling',  # BookForge.py:9946
    's1e2f64357c': 'Page numbers & headers',  # BookForge.py:9947
    's9aebe70804': 'Hyphenation & line breaks',  # BookForge.py:9948
    'sbfa9af5de7': 'Title alignment & position',  # BookForge.py:9949
    's7ba4cf924d': 'Additional settings',  # BookForge.py:9950
    'se412f77e45': 'A5 (5.83 x 8.27 in)',  # BookForge.py:9952
    's081ae3fdc4': 'Custom',  # BookForge.py:9952
    'see14050617': 'Letter',  # BookForge.py:9952
    's4abe90338e': 'Trade paperback',  # BookForge.py:9953
    's47fdd58bee': 'Digest',  # BookForge.py:9954
    's29698b6ec8': 'Paperback',  # BookForge.py:9955
    'sc40e0e2351': 'A5',  # BookForge.py:9956
    's6d28fe88a1': 'Any size',  # BookForge.py:9957
    's1bcd002c06': "Lay out the page each chapter starts on and the book's odd and even pages once each - the page number anywhere, the chapter's title, words, pictures and lines - and every page uses its design.",  # BookForge.py:9980
    'sbe57fceb4b': 'Book page size',  # BookForge.py:10002
    's3d4cf60dad': 'Custom width',  # BookForge.py:10003
    'safb7f5be03': 'Custom height',  # BookForge.py:10004
    's48f6c57052': 'Inches. The inside margin leaves extra room for the spine and glue.',  # BookForge.py:10015
    's47923ffc25': 'Top margin',  # BookForge.py:10019
    's0ec594ca7b': 'Bottom margin',  # BookForge.py:10020
    's9bb8986f6c': 'Inside (spine) margin',  # BookForge.py:10021
    'sbbfcda57fc': 'Outside margin',  # BookForge.py:10022
    's7811ba31d7': 'Inside (spine) margin: the edge that goes into the binding. Give it more room than the outside, so no words disappear into the fold - thick books need more.',  # BookForge.py:10023
    'sc790931084': 'Paragraph indent (in)',  # BookForge.py:10026
    'sad5e360995': 'Space between paragraphs (pt)',  # BookForge.py:10027
    's7326bab5b4': 'Body text font',  # BookForge.py:10034
    'sccd863bb48': 'Body size (pt)',  # BookForge.py:10035
    's85814ec5f6': 'x font size',  # BookForge.py:10036
    's18f550e350': 'Line spacing',  # BookForge.py:10036
    's8dd7faf5b6': 'Titles & headings font',  # BookForge.py:10037
    's2db2873c88': 'Drop cap font',  # BookForge.py:10039
    's7f8c5176c3': 'Alignment',  # BookForge.py:10041
    's27e40dfc3a': 'Justified',  # BookForge.py:10041
    'sd4ecd8691b': 'Poems / verse',  # BookForge.py:10042
    's7d7df75f30': 'Centered italic',  # BookForge.py:10042
    's02a586186a': 'Indented',  # BookForge.py:10042
    's0c2ca79822': 'My fonts...',  # BookForge.py:10045
    's0c4a9cae02': 'use any font files, e.g. Medium + Medium Italic',  # BookForge.py:10047
    's74a93d270e': 'Bold titles and headings',  # BookForge.py:10050
    's60d13a2c53': 'Indent the first paragraph of each chapter',  # BookForge.py:10054
    's869412edbf': 'Looking for fonts...',  # BookForge.py:10056
    's095bd8e3b2': 'Each chapter starts on',  # BookForge.py:10063
    's9eb767b926': 'New page',  # BookForge.py:10063
    's4551aca04a': 'Right-hand page',  # BookForge.py:10063
    's04f2ccda19': 'Continuous',  # BookForge.py:10063
    's96a33d03ea': 'Chapter number line',  # BookForge.py:10065
    'sc56fd60167': 'Chapter One',  # BookForge.py:10065
    'sd6d4458ffe': 'CHAPTER I',  # BookForge.py:10065
    'sca73ab6556': 'I',  # BookForge.py:10065
    's6f5272a076': 'Chapter title case',  # BookForge.py:10067
    's932282256f': 'Chapter title size (pt)',  # BookForge.py:10068
    's863220870d': 'Sub-heading size (pt)',  # BookForge.py:10069
    's650b6d1073': 'Ornament under chapter titles',  # BookForge.py:10070
    'sd26101f029': 'Drop cap (large first letter) in each chapter',  # BookForge.py:10071
    's35d95269ea': 'Drop cap height (lines)',  # BookForge.py:10072
    'sa1e8a278df': 'Chapter opens with a quote',  # BookForge.py:10073
    's4e311d31df': 'Hang the quote in the margin',  # BookForge.py:10073
    'se8f93333e8': 'Quote at text size before the letter',  # BookForge.py:10073
    's30dedd75b9': 'Make the quote big too',  # BookForge.py:10073
    'sfd5d53537b': 'No drop cap when a chapter opens with a quote',  # BookForge.py:10073
    'sfa712710a5': 'Section breaks print as',  # BookForge.py:10076
    'sf77f751eaa': "Keep the source's own",  # BookForge.py:10076
    'scf2f974d43': 'Blank space',  # BookForge.py:10076
    'sd3a298c2cb': 'A drop cap is a big first letter that sinks into the first lines (its font: Fonts & typography). Section breaks are the gaps between scenes inside a chapter (*** or a blank line in the text). Alignment and position of chapter titles: Title alignment & position.',  # BookForge.py:10078
    's5d3d8affdd': 'Chapters start on designed pages (Page designs): the page designer places their number line, title, sub-heading and ornament. The number line and title case here still give their words; the sizes, the ornament and the alignment still apply to parts, the contents title and other headings.',  # BookForge.py:10083
    'scf1c85adba': 'Position',  # BookForge.py:10096
    's99a0efc6cf': 'Style',  # BookForge.py:10098
    's05006d45de': 'Rule above',  # BookForge.py:10098
    's34118050b2': 'Plain',  # BookForge.py:10098
    's626d6c5532': 'Dashes',  # BookForge.py:10098
    'sa1f9a66402': 'Numerals',  # BookForge.py:10099
    'sbdebc9e24a': 'Numbering',  # BookForge.py:10101
    'sf481744392': 'Every page (title page = 1)',  # BookForge.py:10101
    's90bb6e16c9': 'Start at 1 on first chapter',  # BookForge.py:10101
    's79c4cdbc8e': 'Roman front matter, 1 on first chapter',  # BookForge.py:10101
    'sd3d5d84375': 'Hide number on chapter opening pages',  # BookForge.py:10104
    's6ff701f6ed': 'Hide number on blank pages',  # BookForge.py:10105
    'sdbb9fe4b1f': 'Hide number on the title page',  # BookForge.py:10106
    's428711f835': 'Running headers (book title / chapter title)',  # BookForge.py:10107
    'sad5336abd7': "Running headers: a small line at the top of the pages - the book's title on left-hand pages, the chapter's title on right-hand pages (not on chapter openings or blank pages).",  # BookForge.py:10108
    's88704ac644': "The odd and even pages are designed (Page designs): the number's place, style and hide ticks and the running headers are set in the page designer. Numerals and Numbering still apply.",  # BookForge.py:10115
    's309af5bd18': 'Hyphenate words',  # BookForge.py:10126
    's30db804038': 'Shortest word to hyphenate',  # BookForge.py:10127
    'sbef21e9bfc': 'letters',  # BookForge.py:10127
    's3fd6c58b84': "Avoid a single short word alone on a paragraph's last line",  # BookForge.py:10128
    's1db5b397c9': 'Hyphenation splits long words at the end of a line (by the rules of the language chosen), so justified lines have smaller gaps between words. Off: words are never split.',  # BookForge.py:10129
    'scc05a7cbe0': 'Your hyphenation dictionary  (one word per line; hyphens show where it may break, e.g. Ka-la-din.  A word with no hyphens is never split.)',  # BookForge.py:10132
    's92033db42b': 'Title page alignment',  # BookForge.py:10144
    's8a40253a77': 'Title page position',  # BookForge.py:10145
    'sfcf3095b5f': 'Book title size (pt)',  # BookForge.py:10146
    's52f78201d2': '0 = auto',  # BookForge.py:10146
    's2b7f3fa55b': 'Chapter title alignment',  # BookForge.py:10147
    's6fff0f8a6f': 'Drop chapter start down (in)',  # BookForge.py:10148
    's5dc002e3e1': '0 = top',  # BookForge.py:10148
    's3096b10c6f': 'Part title alignment',  # BookForge.py:10150
    'sdc3402804b': 'Part title position',  # BookForge.py:10151
    'sd3f07e6697': 'Part title size (pt)',  # BookForge.py:10152
    'sf2396685be': "Position % = how far down the text area the title starts (standard: title page 20, parts 30). Title page: title, subtitle, author and credit line move together (the bookplate stays centred). Chapter titles: the number line, title, subtitle and ornament, and the headings BookForge adds (Contents, Work info, Notes). Headings inside the text keep their own alignment from Book Editor. Drop chapter start down: when the page has less room, the title goes only as low as still leaves room for the chapter's first lines (or its opening picture) below it. Fonts: Titles & headings font and Bold titles (Fonts & typography); chapter title size: Chapter styling. Used by the PDFs, the Word document (same places on its pages), and the EPUB and web page (alignment, the sizes set here, and space above for positions: a screen has no fixed page). Cover title: Print & Export → Book cover.",  # BookForge.py:10153
    's5863d5341d': 'Fonts for missing characters',  # BookForge.py:10171
    's653a60b60d': 'Add a font...',  # BookForge.py:10176
    's7656beaeba': 'Emoji in the PDF',  # BookForge.py:10182
    's80cf6ca179': 'Footnotes (Word and PDF sources)',  # BookForge.py:10183
    's0f2c5903cb': "Fonts tried in this order for characters your fonts don't have (other alphabets, symbols, Chinese...), before the computer's own; your fonts still draw everything they have. Emoji: Automatic keeps one-colour emoji from fonts unless some need colour pictures (joined emoji, flags, skin tones) - then all are pictures.",  # BookForge.py:10184
    's6eaf5c73c3': 'Typography presets',  # BookForge.py:10193
    'sa3cc6289bd': 'Keep your fonts, sizes, spacing, drop caps and headings in a file, and use them again in another book. Applying one changes only those settings - nothing else - and asks first.',  # BookForge.py:10195
    's7751722f3b': 'Page preview',  # BookForge.py:10214
    'sc256853cf2': 'Your pages with these fonts, sizes and margins',  # BookForge.py:10214
    's8be24f5c0d': 'Chapter opening',  # BookForge.py:10215
    's34af1dfb20': 'Text page',  # BookForge.py:10215
    'scc79a90e44': 'Final trimmed size: {0} × {1} in ({2})',  # BookForge.py:10362
    's6ba0c42446': 'Text area inside the margins: {0} × {1} in.',  # BookForge.py:10370
    'sd385bd60ef': 'The margins leave no room for the text on this page size.',  # BookForge.py:10372
    'sb4c9da7d61': 'Pages: {0} in your last preview.',  # BookForge.py:10377
    'seebd6d1c85': 'Pages: counted when you preview the book.',  # BookForge.py:10378
    's778ee64cac': 'Apply typography preset',  # BookForge.py:10385
    'sde12a61154': 'BookForge typography preset',  # BookForge.py:10386
    'sfe4e636053': 'Typography preset',  # BookForge.py:10398
    's9b81cffa3d': "That preset's typography settings are the ones you already have: nothing to change.",  # BookForge.py:10398
    's012f65bddf': "Apply “{0}”? It replaces {1} of your typography settings (fonts, sizes, spacing, drop caps, headings) with the preset's. Nothing else changes.",  # BookForge.py:10401
    'sf1c5b31196': 'Folio - 2 pages per side',  # BookForge.py:10422
    's6c2a944a53': 'Quarto - 4 pages per side',  # BookForge.py:10422
    's7770ec31fa': 'Octavo - 8 pages per side',  # BookForge.py:10422
    's079e2d1b1e': 'Sextodecimo - 16 pages per side',  # BookForge.py:10422
    's800f824868': 'Folio',  # BookForge.py:10422
    's6d79d512aa': '2 pages/side',  # BookForge.py:10422
    's4b5c78369f': 'Quarto',  # BookForge.py:10423
    'sf0598445f1': '4 pages/side',  # BookForge.py:10423
    'sa69dcc6b82': 'Octavo',  # BookForge.py:10424
    's98a697343f': '8 pages/side',  # BookForge.py:10424
    's53e8cc1987': 'Sextodecimo',  # BookForge.py:10425
    's5d655abeb0': '16 pages/side',  # BookForge.py:10425
    's6677bdd8d5': 'Output formats',  # BookForge.py:10426
    's7c66216a16': 'Binding & imposition',  # BookForge.py:10426
    'se1fdca1b91': 'Printer & paper',  # BookForge.py:10427
    's85e2033935': 'Book cover',  # BookForge.py:10427
    's81bd836abf': 'Advanced output settings',  # BookForge.py:10428
    'se5c4740071': 'Save location',  # BookForge.py:10428
    'sbc9e10099c': 'Print-ready PDF (pages in reading order)',  # BookForge.py:10429
    's667a916a69': "Your pages one after another, at the book's page size: to print as they are or send to a print shop.",  # BookForge.py:10430
    's12ab0fc2c4': 'Imposed PDF for binding (pages arranged on sheets to fold)',  # BookForge.py:10432
    's64af767d4f': 'Several pages on each sheet of printer paper, in the order that comes out right when the sheets are folded.',  # BookForge.py:10433
    's65546f5ec6': 'Wraparound cover template PDF (front, spine, back)',  # BookForge.py:10435
    's02f8cb57bd': 'Back, spine and front on one sheet, with the spine sized for your page count.',  # BookForge.py:10436
    'sa42a1215c6': 'For e-readers and reading apps.',  # BookForge.py:10437
    's51850d3bf3': 'Word document (.docx, editable)',  # BookForge.py:10438
    's537e3b34d7': 'To keep editing in a word processor.',  # BookForge.py:10438
    's55a3bac03b': 'Web page (.html)',  # BookForge.py:10439
    's29fdc61b57': 'One page to read in a web browser.',  # BookForge.py:10439
    's2723bcfc70': 'Plain text (.txt)',  # BookForge.py:10440
    's56a45949eb': 'The words only, without formatting.',  # BookForge.py:10440
    'sc79c4e4dcf': 'Print PDF',  # BookForge.py:10441
    'scd3569577a': 'Imposed PDF',  # BookForge.py:10441
    's4f7c58904d': 'Cover PDF',  # BookForge.py:10441
    's7f464ff72d': 'EPUB',  # BookForge.py:10442
    's44363ccb82': 'Word',  # BookForge.py:10442
    's154cf59860': 'Web page',  # BookForge.py:10442
    's6de85f08e2': 'Tick every file you want BookForge to make.',  # BookForge.py:10469
    's4f9dda572b': 'Physical book printing',  # BookForge.py:10476
    'sf901554a3a': 'Fold & bind sheets',  # BookForge.py:10476
    'se90b1b7a91': 'Digital export',  # BookForge.py:10479
    's6f686cbb35': 'E-books & documents',  # BookForge.py:10479
    'sabb77a381d': 'For printing',  # BookForge.py:10494
    'sd3aa4bb7b2': 'Digital files',  # BookForge.py:10494
    'sa3f59380f5': 'How your pages are arranged on the printer paper, so the printed sheets can be folded and bound in order.',  # BookForge.py:10515
    's1dd6a17cb4': 'How it works',  # BookForge.py:10524
    's0f332e1c7b': 'Other layouts',  # BookForge.py:10530
    'se027887933': 'Zine, small books',  # BookForge.py:10530
    'sa15e751500': 'Page layout',  # BookForge.py:10546
    's2e4aaf9b27': 'Signature format',  # BookForge.py:10548
    'se970b0b55c': 'standard signatures',  # BookForge.py:10549
    'sb30a403340': 'Sheets per signature',  # BookForge.py:10549
    'se55cd7eb5c': 'Flyleafs (blank leaves each end)',  # BookForge.py:10550
    's1b1bb1d5c4': 'Custom signature sizes, part of the book only, turned pages and separate files per signature.',  # BookForge.py:10551
    'saa21a1aa72': 'More binding options',  # BookForge.py:10551
    's7db4369486': 'Custom signature sizes',  # BookForge.py:10555
    'sd344d3f638': 'sheets per signature, in order, e.g. 4, 4, 6, 6 (only as many as the book needs)',  # BookForge.py:10556
    's57245e3aaf': 'Page range',  # BookForge.py:10560
    's1dad24a1a8': 'blank = all pages; e.g. 1-8, 10, 12-',  # BookForge.py:10561
    's0e5b39b331': 'Rotate source pages',  # BookForge.py:10563
    'sd054359910': 'Aggregated file only',  # BookForge.py:10564
    's7596ab35b7': 'Both aggregated & per-signature files',  # BookForge.py:10564
    's2ff75d0b59': 'Signature files only',  # BookForge.py:10564
    'sdeed98107e': 'The paper in your printer and how it prints the second side.',  # BookForge.py:10569
    's0740245f50': 'Printer paper size',  # BookForge.py:10575
    's058303c8cf': 'Printer',  # BookForge.py:10576
    's9d52a9d44d': 'Duplex (two-sided printer)',  # BookForge.py:10576
    'se7a67729f8': 'Single-sided (fronts and backs files)',  # BookForge.py:10576
    's626f50f815': 'Single-sided, backs in reverse order',  # BookForge.py:10576
    'sc2d9052765': 'Rotate back sides 180° (flip on the other edge)',  # BookForge.py:10584
    's37f61a6c1d': 'Turn the paper, the unit for paper sizes, or a paper size of your own.',  # BookForge.py:10585
    's6758c9115f': 'More printer options',  # BookForge.py:10585
    's39312fa08d': 'Rotate paper 90°',  # BookForge.py:10587
    's6f5852859d': 'Display unit for paper selection',  # BookForge.py:10588
    'sa4610f8aba': 'Use a custom printer paper size',  # BookForge.py:10597
    's37fa7ba5da': 'Custom printer paper size',  # BookForge.py:10600
    'saa7c493537': 'Spine',  # BookForge.py:10624
    's29b95930cb': 'Paper weight (sets spine width)',  # BookForge.py:10625
    's1d2e3fb5f6': 'Paper thickness (one sheet)',  # BookForge.py:10627
    's24394689e8': 'ten sheets measured together ÷ 10',  # BookForge.py:10636
    's9ca0e2d157': 'Spine width (inches)',  # BookForge.py:10640
    's369f51f3a9': '0 = estimate it',  # BookForge.py:10640
    'sefe0f0beb9': 'For the best fit, measure the thickness of your printed pages and type it here.',  # BookForge.py:10641
    's1a34d3076b': 'Pictures and title',  # BookForge.py:10644
    's34b8a714c4': 'Back cover picture',  # BookForge.py:10647
    's53f91d404f': 'Print the title and author over the front picture',  # BookForge.py:10663
    's72b782d3b3': 'Cover title alignment',  # BookForge.py:10665
    'sd362572b73': 'Cover title position',  # BookForge.py:10666
    'scb03cae6af': '% down',  # BookForge.py:10666
    'sdeab9ad4a9': 'Also print the front picture as the first page of the book',  # BookForge.py:10667
    'scf6f8917cb': 'Preview cover',  # BookForge.py:10670
    's266852ee65': '  real size, with the spine for your page count',  # BookForge.py:10675
    's7e8c63c531': 'Back cover text',  # BookForge.py:10677
    'scc801f77cb': 'Back cover text (optional):',  # BookForge.py:10678
    'sc2126f844a': 'Where the pages sit on each sheet, and the marks printed for folding, cutting and sewing. The standard settings suit most books.',  # BookForge.py:10689
    's6f2abac03e': 'Page placement',  # BookForge.py:10694
    's41b5d0beec': 'Only for the imposed PDF: the space each page gets on the sheet.',  # BookForge.py:10694
    'sac52a77d1e': 'Page scaling',  # BookForge.py:10696
    's3789de0cae': 'Page position',  # BookForge.py:10697
    's33fb5ac0d8': 'Fore-edge margin (pt)',  # BookForge.py:10699
    's34df5337f6': '72 pt = 1 inch',  # BookForge.py:10699
    's737207e299': 'Binding margin (pt)',  # BookForge.py:10700
    's3fc372bf1c': 'at the spine',  # BookForge.py:10700
    's83ad5b8bf3': 'Top margin (pt)',  # BookForge.py:10701
    's6886535f1b': 'Bottom margin (pt)',  # BookForge.py:10702
    's02bcaa3adf': 'Offset toward fore-edge (pt)',  # BookForge.py:10703
    'se8c24f2daf': 'negative = toward the spine',  # BookForge.py:10703
    'sc06302780e': 'Offset toward top (pt)',  # BookForge.py:10704
    's4716dbf300': 'negative = toward the bottom',  # BookForge.py:10704
    's3d5b38b577': 'Adjust page placement…',  # BookForge.py:10713
    's28c46e6147': '  live view of a sheet; drag the pages',  # BookForge.py:10715
    's1f852acabf': 'Small layouts: spacing',  # BookForge.py:10716
    'sac9f7c9888': 'Packed',  # BookForge.py:10716
    's5d214280cb': 'Distributed space',  # BookForge.py:10716
    'sfcc0ec3490': 'Small layouts: fore-edge padding (pt)',  # BookForge.py:10717
    'sa7ec830c76': 'Folding and cutting marks',  # BookForge.py:10719
    's96bcc7db8b': 'Lines and ticks printed on the imposed sheets to fold and trim by.',  # BookForge.py:10719
    's955ae10fc1': 'Fold lines',  # BookForge.py:10721
    's786c48a5f3': 'Fold lines printed on',  # BookForge.py:10722
    'scee800e95c': 'Inside = the side you see while folding',  # BookForge.py:10723
    's49f2ee00cb': 'Cut lines / crop marks',  # BookForge.py:10725
    's10df355f09': 'Page edge marks at the spine',  # BookForge.py:10726
    's6a9d7cd4de': 'Guillotine marks (furthest safe cut)',  # BookForge.py:10727
    's8d1299f852': 'Clearance from the ink (pt)',  # BookForge.py:10728
    'se3bd830f57': 'of every page',  # BookForge.py:10728
    's8da85d86bd': 'Page edge marks at the fore-edge',  # BookForge.py:10729
    's8f5537eba3': 'Head and tail cut lines across the sheet',  # BookForge.py:10730
    's9787d2ab1b': 'Signature and sewing marks',  # BookForge.py:10731
    's4cc94597e0': 'Marks that keep the signatures in order and show where to sew.',  # BookForge.py:10731
    'sd2fcf66c02': 'Signature order marks on the spine',  # BookForge.py:10733
    'scaab0532e0': 'Sewing marks',  # BookForge.py:10734
    'sa01dfa96ef': 'Sewing marks on',  # BookForge.py:10735
    's51cf7b3aee': 'Distance from ends (pt)',  # BookForge.py:10736
    's479f47efa4': 'kettle stitch',  # BookForge.py:10736
    's43becb05be': 'Sewing stations',  # BookForge.py:10737
    's9a2d12566c': 'Tape width (pt)',  # BookForge.py:10738
    's7c9c3c2562': '0 = single holes',  # BookForge.py:10738
    'sde9cc93f91': 'BookForge makes a folder named after the book inside this folder.',  # BookForge.py:10741
    's0acff44ff6': 'Open the folder when finished',  # BookForge.py:10753
    's232ff1e340': 'Booklet (one signature)',  # BookForge.py:10904
    'scc2807720b': 'One printer sheet, both sides, as BookForge arranges it: the numbers are the book pages it carries, the dashed lines are the folds.',  # BookForge.py:10974
    's8552ceb1d2': 'Standard signatures',  # BookForge.py:10990
    'sc35418dc5f': 'Tick at least one format on the Print & Export step.',  # BookForge.py:11016
    'se5d4a79872': 'Check a setting',  # BookForge.py:11141
    'sdde0369deb': 'Not read yet',  # BookForge.py:11164
    'se6ce48316d': 'PDF, pages kept as they are',  # BookForge.py:11164
    's143e958c02': 'after a preview',  # BookForge.py:11173
    'sa404679772': 'none ticked',  # BookForge.py:11174
    's22f37b9449': 'not imposed',  # BookForge.py:11178
    's03563d03fb': 'Duplex',  # BookForge.py:11200
    's06b6ba160b': 'flip on the short edge',  # BookForge.py:11200
    's01f97c5590': 'flip on the long edge',  # BookForge.py:11201
    'seb975d9740': 'Single-sided',  # BookForge.py:11204
    'sd723873600': 'fronts, then backs',  # BookForge.py:11204
    's7a164e90ac': 'no cover PDF',  # BookForge.py:11207
    's41fbe0ff17': 'see Book cover',  # BookForge.py:11211
    's5057266911': 'a folder named after the book',  # BookForge.py:11215
    'sc937ac3527': '⚠ Earlier files will be replaced',  # BookForge.py:11222
    'sd7ee083508': '⚠ Cover picture',  # BookForge.py:11227
    's99f629f785': '⚠ Pages left out',  # BookForge.py:11231
    's4a7d1cf427': '⚠ Page placement',  # BookForge.py:11233
    'sde46e70417': 'Each printed sheet is folded once, then holds 4 pages.',  # BookForge.py:11255
    'sa2fecf9551': 'Perfect bound: every folded sheet stays separate; the stack is glued at the spine.',  # BookForge.py:11266
    's9e3244f92c': 'Booklet: all the folded sheets are nested into one signature.',  # BookForge.py:11268
    's98d89fa1a6': 'Custom signature sizes: the sizes typed under More binding options, in order.',  # BookForge.py:11270
    'scec0fdded3': "Imposed PDF for binding isn't ticked, so no imposed PDF is made.",  # BookForge.py:11275
    's9f56fb189f': "Your book's sheets and signatures are counted when you preview the book.",  # BookForge.py:11279
    'sfea35419da': 'Printing the print-ready PDF',  # BookForge.py:11300
    's2650838ce0': "Only the imposed PDF needs a particular way of printing; it isn't being made. Print the print-ready PDF at Actual size / 100%.",  # BookForge.py:11301
    's29fe1d8545': 'Printing the imposed PDF',  # BookForge.py:11305
    'sd064bde069': 'Preview the book first: the sheets are worked out from its pages.',  # BookForge.py:11305
    's1b3648869b': "Single-sided printer: print the 'fronts' file, put the printed stack back in the tray (turned over so the blank sides print), then print the 'backs' file. Print one test sheet first.",  # BookForge.py:11309
    'sdbad03921c': 'The backs file has its sheets in reverse order.',  # BookForge.py:11313
    's0795c7d6a1': 'Fronts first, then backs',  # BookForge.py:11314
    's9c65e41b1d': 'Two-sided: flip on the SHORT edge',  # BookForge.py:11316
    'sf856fd87da': 'Two-sided: flip on the LONG edge',  # BookForge.py:11316
    's606d50cd7b': 'The sheets print landscape (wider than tall).',  # BookForge.py:11317
    's1f361a7aa0': 'The sheets print portrait (taller than wide).',  # BookForge.py:11318
    's2eb6b42796': 'Print at Actual size / 100%. If your printer only offers the other flip, tick Rotate back sides 180°. Print one test sheet first.',  # BookForge.py:11319
    's94558bdc6a': 'Rotate back sides 180° is ticked: the second sides are turned for a printer that flips on the other edge.',  # BookForge.py:11322
    'sf1726e474e': "The cover PDF isn't ticked",  # BookForge.py:11330
    'sdc7b9c27d6': "Tick it under Output formats to make the cover. The pictures below are also used for the EPUB and, when ticked, the book's first page.",  # BookForge.py:11331
    's46339230c8': 'Spine: after a preview',  # BookForge.py:11338
    's748d48a44d': 'The spine width is worked out from your page count when you preview the book (or type the width you measured).',  # BookForge.py:11339
    's495f0295b9': 'Your files will be saved in:',  # BookForge.py:11360
    's77e247045b': "(the book's title)",  # BookForge.py:11361
    's0c5660d549': '⚠ Files from an earlier build are in this folder',  # BookForge.py:11367
    's2160d213cc': 'Nothing else in the folder is changed.',  # BookForge.py:11370
    'sd1b17fc7af': 'Just the pages',  # BookForge.py:11377
    'sb015647eff': 'No folding',  # BookForge.py:11377
    's304fcd14f7': "Your book's pages one after another at its page size, to print like any document or to send to a print shop or print-on-demand service. No imposed PDF is made.",  # BookForge.py:11379
    's345a7ca402': 'Folded booklet',  # BookForge.py:11381
    'se45d58ddcc': 'One signature',  # BookForge.py:11381
    'sca226320f0': 'Every sheet is folded once and all of them are nested into one booklet, which is stapled or sewn through the fold. Suits short books: the more sheets, the thicker the fold.',  # BookForge.py:11383
    'se832f3e14a': 'Sewn signatures',  # BookForge.py:11385
    's59c8c89674': 'Groups of sheets',  # BookForge.py:11385
    'seaaece95aa': 'The folded sheets are nested in small groups (signatures) that are sewn together at the spine: the traditional binding for a hardcover or a lasting softcover. Sheets per signature stays as you set it.',  # BookForge.py:11387
    's8cb8b81753': 'Glued spine',  # BookForge.py:11389
    's341f0d20cf': 'Every sheet separate',  # BookForge.py:11389
    's558660c190': 'Perfect bound (every sheet separate)',  # BookForge.py:11391
    'sd32eecb692': 'Every sheet is folded once and kept separate; the folded sheets are stacked and glued at the spine, as a paperback is (perfect binding).',  # BookForge.py:11392
    's607e85b454': 'Print-ready PDF',  # BookForge.py:11394
    's334e0027d0': 'Imposed PDF for binding',  # BookForge.py:11394
    'sdb3d405b10': 'on',  # BookForge.py:11408
    'sc3f7145d82': 'Help me choose a binding',  # BookForge.py:11424
    'sc47a010be5': 'What are you making?',  # BookForge.py:11434
    's7d4feaba4d': 'Choose the closest. A setup changes only the settings listed with it, and only when you click Use this setup; every setting can still be changed afterwards.',  # BookForge.py:11435
    's52ec042a6f': 'What this setup changes:',  # BookForge.py:11460
    's83b357359e': 'Use this setup',  # BookForge.py:11475
    's64a2143883': 'Click one of the setups above to see what it makes of your book.',  # BookForge.py:11491
    's8228a94190': 'Pages in reading order: nothing is arranged on sheets.',  # BookForge.py:11504
    's3079df1381': 'Your sheets and signatures are counted when you preview the book.',  # BookForge.py:11511
    'sef9d5b9a65': 'Folding:',  # BookForge.py:11513
    'sdb7d30b18f': 'Nothing: your settings already match this setup.',  # BookForge.py:11515
    'sc9bc849a96': 'now',  # BookForge.py:11516
    's1fbeb0312a': 'No printing sheets: the pages print in reading order.',  # BookForge.py:11529
    's243a54e6f6': 'The first sheet that prints, worked out by the imposition engine for a 32-page example.',  # BookForge.py:11535
    'sd5bbedd4d3': 'Use this setup?',  # BookForge.py:11554
    'sca64d18a39': 'These settings will change:',  # BookForge.py:11554
    'sbba8c04876': 'Everything else stays as it is.',  # BookForge.py:11555
    's863186065f': 'Welcome to BookForge',  # BookForge.py:11578
    's58ac7e391d': 'Everything you need to turn a digital book into a professional print-ready edition.',  # BookForge.py:11579
    'se2cc31d3df': 'Start a new book',  # BookForge.py:11582
    's9b3b00a297': 'DIGITAL BOOKS → PRINT-READY BOOKS',  # BookForge.py:11594
    's0f1dc0be39': 'From manuscript to a book you can hold.',  # BookForge.py:11596
    'sd0a4ff3ea9': 'Import a file, organize its chapters, design the pages, and create accurate PDFs for folding and binding — without having to learn every technical term first.',  # BookForge.py:11600
    'safdc96962e': 'Start another book',  # BookForge.py:11618
    'sd85087330c': 'Guided mode',  # BookForge.py:11620
    'sf57f4e533b': 'Make your book step by step, with the main settings of each step, clear explanations and live previews. Every other setting stays one click away.',  # BookForge.py:11620
    's0debe5fc89': 'Start a guided project',  # BookForge.py:11620
    's36ee3c1fd5': 'Advanced mode',  # BookForge.py:11623
    'sb08ce905cd': 'Full access to page design, typography, chapter structure, imposition, signature settings and detailed printing tools.',  # BookForge.py:11623
    's45fe3a9ef3': 'Start an advanced project',  # BookForge.py:11623
    'sc770ea12ec': 'Your first book',  # BookForge.py:11638
    'sa3b1edc9ba': 'A short walkthrough from your file to the printing files, and a guide to folding, sewing and gluing.',  # BookForge.py:11639
    's571ca58440': 'Start the walkthrough',  # BookForge.py:11643
    'sc42f41cbc2': 'Open beginner guide',  # BookForge.py:11645
    'sdf1bdc5f44': 'Supported formats',  # BookForge.py:11650
    's5c480edb53': 'EPUB · PDF · DOCX · TXT · MD · HTML',  # BookForge.py:11651
    's064f239f5c': 'Print PDFs · Imposed PDFs · Covers · EPUB, Word and web page',  # BookForge.py:11653
    'sfe2d8685df': 'Continue where you left off',  # BookForge.py:11657
    's4ecfa7f412': 'Your book',  # BookForge.py:11658
    's82800c4f92': 'The seven steps',  # BookForge.py:11659
    'saf3f4e9b9d': 'Forgemaster',  # BookForge.py:11694
    'sa9229ce48f': 'the text you pasted',  # BookForge.py:11720
    'se15404619a': 'Read from {0}.',  # BookForge.py:11723
    'scc2ba69eaa': '{0} has changed since it was read: open this step to read it again.',  # BookForge.py:11724
    's1e85f696b8': 'No pages added before or after the chapters.',  # BookForge.py:11730
    's120a55df33': 'A PDF printed as it is: no chapters to check.',  # BookForge.py:11733
    'sc71ad28371': 'contents edited',  # BookForge.py:11736
    's789bb10c81': 'Edited by you.',  # BookForge.py:11740
    'sb5e626ea9b': 'No edits (optional).',  # BookForge.py:11740
    'sb640b00d72': 'No imposed PDF',  # BookForge.py:11742
    'sc1e6ea26fb': 'Printing files made from these settings.',  # BookForge.py:11744
    's880e38d390': 'Changed since the printing files were made.',  # BookForge.py:11746
    's7c176bef5e': 'Printing files not made yet.',  # BookForge.py:11748
    's52ed9fd997': 'Pick up where you left off, see every step at a glance, or start another book.',  # BookForge.py:11773
    'sdefe77b6ee': 'You were on step {0} of 7: {1}.',  # BookForge.py:11788
    's1c254f87e3': 'Next: step {0} of 7, {1}.',  # BookForge.py:11790
    's9a4716621e': 'Continue: {0}',  # BookForge.py:11792
    's5fda23d620': 'Author',  # BookForge.py:11800
    's600584c2d5': 'Pages',  # BookForge.py:11811
    'sebcf998a39': 'settings changed since the preview',  # BookForge.py:11811
    'sd9476b1d7f': 'Book flow',  # BookForge.py:11822
    's06c8434be3': '{0} flow check(s)',  # BookForge.py:11822
    's279fe7a477': 'no flow checks',  # BookForge.py:11823
    'sf6f4da8d93': 'Project',  # BookForge.py:11826
    's4ddb15c053': 'Saved as {0}',  # BookForge.py:11826
    's66450f6dd5': '{0} - not saved since your last changes',  # BookForge.py:11828
    's9452eaccbc': 'No projects yet. Save one with Save (top right) and it is listed here.',  # BookForge.py:11901
    's9409c1e4df': 'Settings were changed after the last preview.',  # BookForge.py:12029
    's76beba8700': 'This book has no contents page.',  # BookForge.py:12064
    's7115a23231': 'This book has no title page.',  # BookForge.py:12065
    's8fe3907694': 'This page was not in the last preview.',  # BookForge.py:12066
    's8b7b6ba869': "Couldn't load",  # BookForge.py:12247
    's82889739ca': 'Save preset',  # BookForge.py:12250
    'sc216ff29df': 'BookForge preset',  # BookForge.py:12251
    'sc2b0f02ba8': 'Load preset',  # BookForge.py:12260
    's8b4d6a53db': 'Save typography preset',  # BookForge.py:12267
    's0a98d8d5cf': 'That file has no typography settings in it.',  # BookForge.py:12307
    's44c57abd88': 'Reset',  # BookForge.py:12315
    'sb65b2c82c1': 'Put every setting back to its default?',  # BookForge.py:12315
    's41def7a0fe': 'Appearance',  # BookForge.py:12355
    'sf60633e8f8': 'Wait until the preview or the printing files are made, then choose the colours again.',  # BookForge.py:12355
    's9fb77a6ac6': 'Design the title page...',  # BookForge.py:12408
    'sfc297c2595': 'Design the contents page...',  # BookForge.py:12408
    's92aaaec1e8': 'Page designer',  # BookForge.py:12414
    'sf10ab7b07b': "Pick a source first (Import Book): the designer shows your book's own page.",  # BookForge.py:12414
    's7830d36b96': "This PDF's pages are printed as they are, so BookForge adds no title or contents page to it.",  # BookForge.py:12418
    'sf6a9fd2eef': "This PDF's pages are printed as they are, so BookForge adds nothing to them.",  # BookForge.py:12418
    'se975b8a0c3': "Finish the other page's design first (Done or Cancel).",  # BookForge.py:12425
    's6ff9aad1d8': 'Save a copy first',  # BookForge.py:12646
    's908dbf577b': 'Book flow: preview the book to see its pages, signatures and flow checks.',  # BookForge.py:12795
    's240c527756': 'Single pages: {0} page change(s)',  # BookForge.py:12810
    's4e8cf5435e': "Single pages: go through the book's pages and change any one of them.",  # BookForge.py:12811
    'safc641437e': '{0} need(s) a look',  # BookForge.py:12813
    's65d2e535f8': 'Chapter title pages:',  # BookForge.py:12828
    's91be27a12a': 'Odd and even pages:',  # BookForge.py:12829
    'sac9041e768': 'Automatic',  # BookForge.py:12841
    'sba0805800c': 'Designed',  # BookForge.py:12841
    's1ea6fd898a': 'Open the page designer...',  # BookForge.py:12842
    's71b2315dee': 'Book flow...',  # BookForge.py:12866
    's11ff021f39': 'Forgemaster...',  # BookForge.py:12867
    'sf1314afeaa': 'Go through the pages...',  # BookForge.py:12873
    's55eb8aa02f': 'Chapter title page',  # BookForge.py:12879
    's2bbc2db1bf': 'Odd pages',  # BookForge.py:12879
    's9b4cac253b': 'Even pages',  # BookForge.py:12880
    'sf2d28361cb': 'Designed, but chapters run on in Continuous mode, so they have no title page of their own: their headings are automatic (Chapter styling → Each chapter starts on).',  # BookForge.py:12924
    'sb13d8237e9': "Designed: the page each chapter starts on is printed with its design from the page designer, with that chapter's words.",  # BookForge.py:12927
    's2668a396f2': 'Automatic. Your design is kept: choose Designed to print it.',  # BookForge.py:12930
    'sc34366244c': 'Automatic: the chapter headings come from Chapter styling and Title alignment & position. Designed: lay out the page each chapter starts on in the page designer.',  # BookForge.py:12932
    'see740f8c46': 'Designed: every odd and every even page is printed with its design from the page designer.',  # BookForge.py:12935
    'saf4fc814db': 'Automatic. Your designs are kept: choose Designed to print them.',  # BookForge.py:12938
    's2940928ce4': 'Automatic: the page numbers and running headers come from Page numbers & headers. Designed: lay out the odd and even pages yourself in the page designer.',  # BookForge.py:12940
    's895013676f': "Designed: printed as you laid it out in the designer. The settings for this page don't apply to it.",  # BookForge.py:13096
    'se92d2c5aff': 'Designed: printed as you laid it out in the designer. Edit contents and the contents title case still change its entries.',  # BookForge.py:13097
    's6bd4438629': 'Automatic: made from the settings. Designed: lay the page out yourself - text, pictures and lines anywhere, or one picture over the whole page.',  # BookForge.py:13103
    's9407e9ca65': 'Interface language',  # BookForge.py:13127
    's5a97999d2b': 'Wait until the preview or the printing files are made, then choose the language again.',  # BookForge.py:13127
    's30baa24967': 'Folder',  # BookForge.py:13228
    'sf84e1d744d': '↻  Check for updates',  # BookForge.py:13237
    's736b9062b3': 'Check for updates',  # BookForge.py:13257
    'sdb1ea38835': 'Checking GitHub for the newest BookForge...',  # BookForge.py:13267
    'sbbb3b3a5fe': 'Open the releases page',  # BookForge.py:13284
    's1c6953c91c': "Couldn't check for updates",  # BookForge.py:13315
    's54b6d27fc9': 'You can also look for new versions on the releases page:',  # BookForge.py:13317
    's92dfd13345': 'Open the download page',  # BookForge.py:13328
    's56560c0f88': 'BookForge is up to date',  # BookForge.py:13330
    's20a342124a': '(no notes)',  # BookForge.py:13333
    'sd2de1a2831': 'Open link',  # BookForge.py:13343
    's79b3e4ab79': 'Settings & storage',  # BookForge.py:13404
    'seb499b2ffc': 'The interface language, light or dark, where BookForge keeps its own files and your fonts, and the update check.',  # BookForge.py:13407
    's5523d687ad': "BookForge's own language.",  # BookForge.py:13421
    'sceee9f9535': 'Machine-drafted translation - it needs checking by a native speaker.',  # BookForge.py:13423
    's0a6b354c12': "Changes BookForge's own menus and controls, not your book (its language is chosen on the Chapters & Contents step). Saved for next time; projects and presets never change it. Texts not translated yet are shown in English.",  # BookForge.py:13426
    's972ad8d8a5': 'Layout',  # BookForge.py:13453
    's804329195e': 'The Experimental layout is new and still being tried out. Both use the same books, settings and projects, and you can swap at any time without restarting.',  # BookForge.py:13471
    's9cf83d1f40': 'Dark mode',  # BookForge.py:13494
    's3d3791aae5': 'Light mode',  # BookForge.py:13494
    's134d207372': 'Custom colours',  # BookForge.py:13494
    's0fe096e33d': 'Customize colours...',  # BookForge.py:13497
    's0a3020a2b1': "Dark mode and Light mode are BookForge's own colours. Custom colours are your own: choose them with Customize colours... (one set built on dark, one on light).",  # BookForge.py:13500
    'scab3ae0ee7': 'Where BookForge keeps its own files',  # BookForge.py:13505
    's821c0d0a0e': 'Your remembered settings (settings.json), the font list cache, fonts prepared for printing (fontcache) and the last error report. Deleting this folder is safe: BookForge starts fresh with default settings.',  # BookForge.py:13511
    's7cf0d568c4': 'Clear remembered settings',  # BookForge.py:13534
    'sdc02ba4c99': 'remembered settings',  # BookForge.py:13535
    's9b42bf4e8d': 'Clear prepared fonts',  # BookForge.py:13536
    's3432c65291': 'prepared fonts',  # BookForge.py:13537
    's2a5992c298': 'Your fonts folder',  # BookForge.py:13539
    'sca9cc203d5': 'Choose a folder for your fonts',  # BookForge.py:13545
    's687a7d6271': 'Change...',  # BookForge.py:13553
    'sd7c9a7ca75': 'Open fonts folder',  # BookForge.py:13554
    's879826f7e2': 'Put any .ttf / .otf / .ttc font files in this folder and they appear in every font list (after restarting BookForge, or after choosing the folder here). Fonts installed in Windows work too, and "My fonts..." on the Page Design step builds a family from any font files.',  # BookForge.py:13556
    'sffe688a501': 'Fonts',  # BookForge.py:13560
    's08c3229a99': 'still looking...',  # BookForge.py:13566
    's189800bce3': 'Font report',  # BookForge.py:13582
    'sdcdc88b558': 'Rescan fonts',  # BookForge.py:13589
    'sf82705f15a': 'Font report...',  # BookForge.py:13590
    's6e4e52c7c5': 'Fonts & licences...',  # BookForge.py:13591
    'sc76d18079a': 'Updates',  # BookForge.py:13593
    'se00876cd93': 'Check for a new version when BookForge starts',  # BookForge.py:13594
    's75f54c848e': 'Check now...',  # BookForge.py:13597
    's7c038f7f84': 'BookForge only asks GitHub for the newest version number and its notes. Nothing is downloaded or installed - if there is a new version, you get a link to its download page.',  # BookForge.py:13599
    'sc33c2bb7d9': 'The fonts that come with BookForge and their licences.',  # BookForge.py:13612
    's1787aa4099': 'Included fonts',  # BookForge.py:13615
    'sf6968073f2': '— not included —',  # BookForge.py:13622
    's28790f36e0': 'Licence file missing from this copy of BookForge.',  # BookForge.py:13636
    's6fb9612c01': "These fonts are commercial or come with Windows / Microsoft Office, so they can't be shipped with BookForge:",  # BookForge.py:13638
    's7a847b97b1': 'If they are installed on your PC (or put in your fonts folder) they appear in the font lists automatically.',  # BookForge.py:13640
    's28bbe06803': 'Open that folder',  # BookForge.py:13666
    'sf60bdc17e4': "Start a new book? Your changes to the current book (chapters, text, front and back pages) will be lost if you haven't saved them as a project.",  # BookForge.py:13675
    'sa901255fdb': 'New book: there is nothing to preview yet. Pick a source, then click Update preview.',  # BookForge.py:13697
    's2be63b876c': 'New book. Pick a source, check the chapters, then click Preview book.',  # BookForge.py:13708
    'sa5bec880c1': 'Save your edits?',  # BookForge.py:13714
    's2714b8653b': "You've edited this book. Save your edits as a BookForge project before closing?\n\nYes = save   No = close without saving   Cancel = keep working",  # BookForge.py:13714
    's61d8394277': 'No included fonts were found in this copy of BookForge - see Settings & storage > Font report.',  # BookForge.py:13753
    'sc0b1f8ceba': 'looking for installed fonts...',  # BookForge.py:13757
    's97706b2eb3': 'Bold Italic',  # BookForge.py:13792
    's25d4c1faad': 'My fonts',  # BookForge.py:13803
    'sfc8194bfee': 'Font families you make from your own font files, for every font list.',  # BookForge.py:13807
    's3f9e7daea1': 'Choose a font file',  # BookForge.py:13832
    's13810a2cdd': 'Font files',  # BookForge.py:13832
    's926ad41d80': 'Family name',  # BookForge.py:13864
    's8d4e4ef3ea': 'Regular',  # BookForge.py:13864
    's1616e2e540': 'Italic',  # BookForge.py:13864
    's19e07430ee': 'Bold',  # BookForge.py:13864
    's488c5a79ce': 'Bold italic',  # BookForge.py:13864
    'sdb5cf4959d': 'Give the family a name and choose at least the Regular file.',  # BookForge.py:13877
    's8c015ec367': 'Add / update family',  # BookForge.py:13903
    'sf38b8091a8': 'Remove selected',  # BookForge.py:13904
    's584c62d19f': 'Choose a book or text file',  # BookForge.py:13909
    's1241319f35': 'Books and text',  # BookForge.py:13909
    's199adfaf4d': "Only a file can be dropped here: drop the book's file (EPUB, PDF, Word, TXT, Markdown or HTML).",  # BookForge.py:13961
    'sd2a492e180': "BookForge is busy, so the dropped file wasn't read yet: it is read when you go on, or press Re-read source.",  # BookForge.py:13968
    'sdfef6ef18a': "For “Rebuild as an editable book”: Tesseract reads the words of scanned pages. Automatic = the book's language.",  # BookForge.py:13980
    's154585248c': "Needs Tesseract, a free OCR program, which isn't installed on this computer (see Help for how to install it).",  # BookForge.py:13983
    's1ae2c1dc99': 'Printer paper size:',  # BookForge.py:14034
    's37c5a0a89e': 'turned 90° when printed',  # BookForge.py:14038
    'sd84b553b27': 'Cover picture',  # BookForge.py:14130
    's48ef24cdab': '  (file not found - using the copy saved in the project)',  # BookForge.py:14158
    's8db0d7b92a': '  File not found.',  # BookForge.py:14158
    'sf6653387a3': "  This file isn't a picture BookForge can read.",  # BookForge.py:14170
    'sbee4572b01': 'Where should books be saved?',  # BookForge.py:14189
    'sf498a5f03a': 'Cancelling...',  # BookForge.py:14272
    's15ddae287a': 'Cancelling... (BookForge stops at the next page)',  # BookForge.py:14273
    's904ad2d94a': 'Find chapters again?',  # BookForge.py:14291
    's0b0df33e7f': 'Reading the source...',  # BookForge.py:14302
    'sad04e2859a': 'BookForge started this book with the page settings it remembered from last time. They leave the text only a small part of the page.',  # BookForge.py:14343
    's50414f806d': 'The margins now: {0} in inside, {1} in outside, {2} in at the top, {3} in at the bottom.',  # BookForge.py:14345
    'sa37dc1d633': 'The standard margins: {0} in inside, {1} in outside, {2} in at the top, {3} in at the bottom.',  # BookForge.py:14347
    's5672eab2e0': 'The text is set back too, from {0} pt to {1} pt.',  # BookForge.py:14350
    's5bd6979520': "The printing sheets' own margins shrink every page to {0} % of its size, so they are set to 0 too.",  # BookForge.py:14354
    's42c82631db': 'Use the standard page for this book?',  # BookForge.py:14356
    's41e465a783': 'Your page settings',  # BookForge.py:14357
    's240c23182f': 'The standard page is set. Page Design changes it at any time.',  # BookForge.py:14365
    's8c78f55b9e': "Auto: the book's own language (an EPUB says it) or a guess from its letters; that language's chapter words are used too. English books are read as before.",  # BookForge.py:14389
    's8db9274921': "English: BookForge's own Chapter / Part finding, as before.",  # BookForge.py:14392
    'sdebdad849f': 'Its chapter words:',  # BookForge.py:14396
    's48b1d6a3af': 'Part words:',  # BookForge.py:14396
    'sb2d0e41376': "Its chapter words aren't used (only yours below).",  # BookForge.py:14398
    's4b75bc7f56': 'Chapter number lines are written in this language too (Page Design → Chapter styling).',  # BookForge.py:14399
    'sf57d5adcef': 'Chapter words',  # BookForge.py:14409
    's4b6df4402e': "Choose the book's language first (not Auto-detect or English).",  # BookForge.py:14409
    'se80bd9a7b6': '• chapter changes (renamed, left out, moved, merged, added or deleted chapters)',  # BookForge.py:14439
    'seeb2b8ff50': '• text, formatting and pictures changed in Book Editor',  # BookForge.py:14439
    'sf2defcc503': '• your Edit contents changes (renamed entries, typed page numbers...)',  # BookForge.py:14442
    's22ba943419': '(Your own pages - title page, dedication, end pages... - are kept.)',  # BookForge.py:14447
    'sf392fa268f': "The paste box is empty. Paste or type the book's text there, or choose a file instead.",  # BookForge.py:14454
    'seefa2b335e': "No file is chosen. Click Browse... and pick the book's file, or paste its text instead.",  # BookForge.py:14458
    's427c70fce6': 'Re-read source',  # BookForge.py:14473
    'sae8e21aeb3': 'Re-read source?',  # BookForge.py:14476
    'sf8fb5868f2': 'Not read yet: BookForge reads the source when you open the next steps, or press Re-read source.',  # BookForge.py:14503
    's304737813b': '  The source has changed since then: press Re-read source.',  # BookForge.py:14505
    's869f8fab4b': 'The source changed after you edited the book. Your edits are kept in the book until you choose: Preview will ask, or press Re-read source to start again from the source (your edits will be lost).',  # BookForge.py:14508
    's3982d1f854': 'The book has your changes (Chapters & Contents, Book Editor, Edit contents). They are kept in the book and never written into this source; Re-read source starts again from the source.',  # BookForge.py:14511
    's2bff8046b4': 'The source has changed since it was read: it will be read again when you go on, or press Re-read source.',  # BookForge.py:14514
    'sfaebc896f0': 'Read: 1 chapter. After changing the text or the file, press Re-read source.',  # BookForge.py:14517
    's8bd9bf6c64': 'Each starts on a new page and is listed in the Contents.',  # BookForge.py:14561
    's6ff4396bd5': 'Each starts on a new page.',  # BookForge.py:14561
    's14887c9074': 'Each starts on a right-hand page and is listed in the Contents.',  # BookForge.py:14563
    's677a16a55a': 'Each starts on a right-hand page.',  # BookForge.py:14563
    's879e49da94': 'Each follows straight on and is listed in the Contents.',  # BookForge.py:14565
    's67ed981c29': 'Each follows straight on.',  # BookForge.py:14565
    's0e779bc42b': '1 chapter will be printed.',  # BookForge.py:14572
    's811da19351': "  (You've made changes - they'll be used when you build.)",  # BookForge.py:14575
    'see29e0a1b8': 'Choose a chapter in the list to see how it starts.',  # BookForge.py:14630
    'sbdef20fe9e': '{0} chapters chosen: Skip / include works on all of them.',  # BookForge.py:14632
    's3b232c810a': 'A part heading',  # BookForge.py:14636
    'see19a16b3b': 'Printed',  # BookForge.py:14636
    's2665c0f669': 'Left out: not printed',  # BookForge.py:14636
    'sab59fac2c4': 'Starts on a right-hand page',  # BookForge.py:14641
    'sffa90a7235': 'Follows straight on',  # BookForge.py:14642
    's6a56068b8e': 'Starts on a new page',  # BookForge.py:14643
    's6b4d87df28': 'Chapter {0}',  # BookForge.py:14644
    's2b84555075': 'Heading found in your text:',  # BookForge.py:14646
    's2c924e3088': 'Note',  # BookForge.py:14655
    'sdb70f8c2ee': '[picture]',  # BookForge.py:14661
    's25e5417f3c': 'Chapter moved. “Undo all changes” puts the chapters back as they were found.',  # BookForge.py:14819
    's554b5b8839': 'the chapter before it',  # BookForge.py:14856
    's95aef60d9a': 'Merge cancelled - nothing was changed.',  # BookForge.py:14874
    's619f24f0d8': 'Keep your chapter changes?',  # BookForge.py:14921
    'se46b303845': "This PDF's pages are printed as they are, so BookForge doesn't add a contents page to it. Choose “Rebuild as an editable book” for PDF files on the Import Book step to make a new contents page.",  # BookForge.py:14942
    'sa7ac8e37d8': 'Pick a source and check the chapters first (Import Book and Chapters & Contents steps). The contents can be edited once BookForge knows the chapters.',  # BookForge.py:14947
    's7eb44d2d3d': "Reading the book's source",  # BookForge.py:15001
    's9e1d07fb03': 'Checking the book and its settings',  # BookForge.py:15001
    's82e07ddeef': 'Typesetting the pages',  # BookForge.py:15002
    'sd6c45c82f7': 'Imposing the pages for binding',  # BookForge.py:15002
    's32fadf3b14': 'Making the cover',  # BookForge.py:15002
    's539de2d60c': 'Writing the EPUB e-book',  # BookForge.py:15003
    's3f359add84': 'Writing the Word document',  # BookForge.py:15003
    's0ec1375c88': 'Writing the web page',  # BookForge.py:15003
    's36f141dcf7': 'Writing the plain text file',  # BookForge.py:15004
    'sed70bc7f5b': 'Writing the printing notes',  # BookForge.py:15004
    's8d6d397057': 'Checking the finished files',  # BookForge.py:15005
    'sfe206f1988': 'Putting the finished files in the folder',  # BookForge.py:15005
    's3aa91ad15a': "Nothing was made: the files in the folder weren't changed.",  # BookForge.py:15032
    's711106f72b': 'Choose another folder for the printing files',  # BookForge.py:15040
    's62e447f755': "Cancelled. No files were made: the output folder wasn't changed.",  # BookForge.py:15061
    's4a805b1fa6': "The files couldn't be saved - see the message.",  # BookForge.py:15068
    'sd9523a4a7e': "A file in the folder couldn't be replaced (it may be open in another program, such as a PDF viewer):",  # BookForge.py:15072
    'saf02f3887a': "A file couldn't be put in the folder:",  # BookForge.py:15075
    'sfdf419e800': 'Nothing in the folder was changed. Close the file and generate again, or choose another folder.',  # BookForge.py:15077
    's1b3de7633d': 'Replace existing files?',  # BookForge.py:15088
    'sf7474f5280': 'These printing files from an earlier build are in the folder. Generating again replaces them; nothing else in the folder is changed.',  # BookForge.py:15092
    's57cb579c18': 'Folder:',  # BookForge.py:15098
    's69992f1747': 'removed',  # BookForge.py:15100
    's647b27f413': "The files marked “removed” are signature files of an earlier build that this build doesn't make. They are removed, so the Signatures folder has only this build's signatures.",  # BookForge.py:15120
    'sa647c8d60d': 'Replace existing files',  # BookForge.py:15132
    'saf3575d789': 'Choose another folder',  # BookForge.py:15134
    's546dd41b10': 'Nothing to print',  # BookForge.py:15180
    's099876b3df': 'Making the preview...',  # BookForge.py:15185
    'sc9eff683b7': 'Nothing to make',  # BookForge.py:15221
    's6819fd8fd5': 'Building your book...',  # BookForge.py:15244
    'sae7e887517': 'Saving...',  # BookForge.py:15297
    's332c48c90d': "The pages were already finished, so the files are being saved (this can't be cancelled now)...",  # BookForge.py:15299
    'sd3e4142ff7': 'Cancelled.',  # BookForge.py:15305
    's6909e159b6': 'Preview cancelled. Nothing was saved.',  # BookForge.py:15309
    's7739468e79': 'The source changed, so this preview showed the previous book. It is being made again…',  # BookForge.py:15350
    's9370a339c0': 'Book finished',  # BookForge.py:15418
    'saa19f88b3a': 'Nothing to print — see the message.',  # BookForge.py:15424
    's8c16036980': "Cancelled. The book wasn't changed.",  # BookForge.py:15429
    'se1a593adc2': 'This PDF is scanned pages — see the message.',  # BookForge.py:15434
    's48b9487373': 'Recognize the text?',  # BookForge.py:15437
    's2974d207d3': "Read the words of the scanned pages with Tesseract now? It takes a few seconds a page; the PDF itself isn't changed. OCR can misread letters, so check the text afterwards.",  # BookForge.py:15437
    'sd136f517f5': 'Something went wrong — see the message.',  # BookForge.py:15448
    's1baa06b4c8': 'Problem',  # BookForge.py:15464
    'sefdb55bab7': 'FAIL: no printing sheets in the preview',  # BookForge.py:15613
    'scb16f56f71': 'no book has been read from the source yet.',  # bf_build.py:39
    'sc1a4fea266': 'it has no chapters with any text in them.',  # bf_build.py:48
    'sc060ed9d87': 'it has no chapters (they were all deleted).',  # bf_build.py:49
    's1539374a85': 'every chapter is left out (select chapters on the Chapters & Contents step and click Skip / include to bring them back).',  # bf_build.py:52
    'sb27e1c26f1': ' in them.',  # bf_build.py:55
    's95f1ff8874': ' left (their text was deleted or is empty).',  # bf_build.py:55
    's127da59ae8': "Copying the PDF's pages (kept as they are)...",  # bf_build.py:120
    's58341c9cb9': 'The text file has no pictures: the pictures on the edited front/back pages are in the other formats.',  # bf_build.py:223
    's93bd23dfd9': 'Pictures: the Word document, e-book and web page have no fixed pages, so half pages, pictures across two pages, pictures facing or opening a chapter and page frames are shown there as near to it as they can (page frames are left out).',  # bf_build.py:228
    'sdf4ed8a2e8': "Word document: the page numbers and the words in the top and bottom margins of the odd and even page designs are in Word's odd and even headers and footers. Pictures, lines, boxes, background colours and anything else in the designs are in the print PDF and the printing sheets only (Word has no fixed pages).",  # bf_build.py:235
    's356a45b1bb': 'The e-book, web page and text file have no fixed pages, so the odd and even page designs are in the print PDF and the printing sheets only.',  # bf_build.py:240
    'sd65dae6a50': 'Single pages: the changes made to single pages and the flow fixes are in the print PDF and the printing sheets only (the other formats lay out their own pages).',  # bf_build.py:243
    's789a815e7d': "The back-cover text you edited is printed on the cover only, and the cover PDF isn't being made this time.",  # bf_build.py:249
    's015bc0849d': 'no blank pages needed to fill the sheets',  # bf_build.py:269
    's8e3df45a49': 'Copied',  # bf_build.py:661
    'sad5fa3986f': 'Typeset',  # bf_build.py:661
    's07f4fa7ce8': "the PDF's own pages, kept as they are.",  # bf_build.py:665
    's024c8c2a93': 'page numbers and contents included.',  # bf_build.py:665
    's4504c0479e': 'Arranging pages on sheets for binding...',  # bf_build.py:693
    's8b27db9e0e': "The pages for binding weren't made: no imposed file was written.",  # bf_build.py:699
    's54287d3b54': "Print at Actual size / 100% on a single-sided printer: print the 'fronts' file, put the printed stack back in the tray (turned over so the blank sides print), then print the 'backs' file (if the backs come out upside down, tick 'Rotate back sides 180' and make the files again). Print one test sheet first.",  # bf_build.py:735
    's79df311fcf': "Print at Actual size / 100%, double-sided, FLIP ON SHORT EDGE (or tick 'Rotate back sides' if your printer only offers the other flip). Print one test sheet first.",  # bf_build.py:740
    's9ebaecede3': "Print at Actual size / 100%, double-sided, FLIP ON LONG EDGE (or tick 'Rotate back sides' if your printer only offers the other flip). Print one test sheet first.",  # bf_build.py:743
    'sdbec559b26': 'Fold lines are printed on the inside of each fold (the side facing you as you fold).',  # bf_build.py:747
    's19c6e6d32a': 'Drawing cover template...',  # bf_build.py:758
    'sf9d5a01eb4': 'Dashed lines mark the spine folds.',  # bf_build.py:787
    'sc3a43bf74a': 'Short dashed marks at the top and bottom edges show the spine folds.',  # bf_build.py:787
    's6e9aff2029': 'Print on cardstock large enough to hold it (e.g. legal or 11x17) and trim.',  # bf_build.py:789
    's27c40c464f': 'Word document: when Word asks to update fields on opening, click Yes to fill in the contents page numbers.',  # bf_build.py:815
    's0b46f84aff': 'Print kit: a printed guide to folding and binding this book, and a test sheet for your printer.',  # bf_build.py:829
    's8a00685995': 'Made with BookForge by ChunksBabyRuth',  # bf_build.py:839
    's7b40ca44e9': 'Files:',  # bf_build.py:842
    'se2bcda84fa': 'Done.',  # bf_build.py:844
    's464adf6e13': 'App background',  # bf_colors.py:26
    's078af51e8a': 'Backgrounds',  # bf_colors.py:26
    'sa88d534503': 'The window behind everything else',  # bf_colors.py:27
    'sd49d4c105a': 'Main surface',  # bf_colors.py:28
    'scbfa7dbbe8': 'Panels, cards, the top bar and the sidebar',  # bf_colors.py:29
    's671c8900f7': 'Raised surface',  # bf_colors.py:30
    's650c4076fa': 'Buttons, raised panels and boxes inside cards',  # bf_colors.py:31
    'sb75071fb41': 'Selected panel',  # bf_colors.py:32
    's8522d546cb': 'The current step and the selected item in lists',  # bf_colors.py:33
    's3ab87d1b50': 'Primary text',  # bf_colors.py:34
    's9c1a3e41ff': 'Headings and the text you read',  # bf_colors.py:35
    's688e96410d': 'Secondary text',  # bf_colors.py:36
    's85d220b54f': 'Hints, descriptions and the names of the other steps',  # bf_colors.py:37
    's299114423e': 'Primary action',  # bf_colors.py:38
    's10dc862da3': 'Accents',  # bf_colors.py:38
    'sa2b3ec078e': 'Main buttons, ticks, switches, links and the focus ring',  # bf_colors.py:39
    's7397ddca65': 'Occasional gold',  # bf_colors.py:40
    'sbbd6315a6b': 'Bookbinding tips, highlights and gentle warnings',  # bf_colors.py:41
    's5d10d3f421': 'Border',  # bf_colors.py:42
    'sc6fd3870c8': 'Lines',  # bf_colors.py:42
    's5c1b6678d3': 'Outlines of cards, fields and buttons, and separator lines',  # bf_colors.py:43
    's22d507f2ba': 'Paper',  # bf_colors.py:44
    's00c0a9319b': 'The paper of the book pages drawn in the window',  # bf_colors.py:45
    's7231845e3b': 'Primary text on the app background',  # bf_colors.py:202
    's797745ff61': 'Primary text on the main surface',  # bf_colors.py:203
    'se6fb8feab1': 'Primary text on a raised surface',  # bf_colors.py:204
    's723f3a73f9': 'Primary text on the selected panel',  # bf_colors.py:205
    's87d8722a8d': 'Secondary text on the main surface',  # bf_colors.py:206
    's645ab8f9b7': 'Secondary text on the app background',  # bf_colors.py:207
    'sdc0658135d': 'Links and teal text on the main surface',  # bf_colors.py:208
    'sd8138a8b28': 'Text on the primary action buttons',  # bf_colors.py:209
    's617a6ba61c': 'Ticks and switches on the main surface',  # bf_colors.py:210
    's8daf0cf369': 'Gold text on the main surface',  # bf_colors.py:211
    'sf9e4314c83': 'Card borders against the app background',  # bf_colors.py:212
    's9579bdd551': "The book's ink on the page preview",  # bf_colors.py:213
    's434fb0c1e8': 'Same as title page',  # bf_core.py:COVER_ALIGNS
    's6d00bb1913': 'Centered',  # bf_core.py:COVER_ALIGNS
    'sa15f97438c': 'A4 (8.27 x 11.69 in)',  # bf_core.py:PAGE_SIZES
    's508c49af3d': 'A6 (105 x 148 mm)',  # bf_core.py:PAGE_SIZES
    'sf77a2e5713': 'B4 (250 x 353 mm)',  # bf_core.py:PAGE_SIZES
    's8d76cc2904': 'B5 (176 x 250 mm)',  # bf_core.py:PAGE_SIZES
    's1a10e27a23': 'B6 (125 x 176 mm)',  # bf_core.py:PAGE_SIZES
    's85cfe69182': 'JIS B5 (182 x 257 mm)',  # bf_core.py:PAGE_SIZES
    's819d91fc7b': 'JIS B6 (128 x 182 mm)',  # bf_core.py:PAGE_SIZES
    'sc1fa76fadb': '20 lb / 75 gsm (0.0040 in)',  # bf_core.py:PAPER_CHOICES
    's52eeb5c075': '21 lb / 80 gsm (0.0042 in)',  # bf_core.py:PAPER_CHOICES
    's3b9bec09fe': '24 lb / 90 gsm (0.0045 in)',  # bf_core.py:PAPER_CHOICES
    's00a1475ff7': '28 lb / 105 gsm (0.0050 in)',  # bf_core.py:PAPER_CHOICES
    'sdc350343a9': '32 lb / 120 gsm (0.0055 in)',  # bf_core.py:PAPER_CHOICES
    's2f1a4d5029': 'Custom thickness (type it below)',  # bf_core.py:PAPER_CHOICES
    's870f2b0355': 'Keep the pages as they are',  # bf_core.py:PDF_MODES
    'se20268f93f': 'Rebuild as an editable book',  # bf_core.py:PDF_MODES
    's557ff11716': "This e-book can't be read: the file is damaged, only partly downloaded, or not really an EPUB. If it opens in an e-book program, save it again from there as EPUB and choose that file.",  # bf_core.py:2433
    'se378e4e0cd': "This Word document can't be read: the file is damaged, password-protected, or not really a .docx file. If it opens in Word, save it again as a Word document (.docx) without a password and choose that file.",  # bf_core.py:2435
    's35d8ff3683': "BookForge can't read this kind of file. Open it in the program it was made with, save it as a Word document (.docx), EPUB or plain text, and choose that file.",  # bf_core.py:2437
    's6861713797': "This EPUB is DRM-protected and can't be opened.",  # bf_core.py:2485
    's382029804b': 'a picture without a source',  # bf_core.py:2873
    's1740dd8a3a': "an embedded picture that can't be read",  # bf_core.py:2877
    's599504942a': 'on the internet (BookForge never downloads pictures by itself)',  # bf_core.py:2885
    'sb500e3d3e1': 'missing (not next to the page)',  # bf_core.py:2899
    'se580fc3530': "AO3 work page: only the work was read (the site's menus, kudos, comments and footer were left out).",  # bf_core.py:2915
    's2e968d9b15': 'The paste box is empty.',  # bf_core.py:4940
    's575a0624e9': 'Choose a source file first.',  # bf_core.py:4949
    'sa28a9dce2e': "it isn't a BookForge design file",  # bf_design.py:1480
    's31c2b3a988': 'it has no page designs',  # bf_design.py:1491
    's789dbecb07': 'Chapter subtitle',  # bf_edit.py:STYLES
    's5a232fc660': 'Quotation',  # bf_edit.py:STYLES
    's8709df24bd': 'List item',  # bf_edit.py:STYLES
    'sfae9fa9a12': 'Poetry line',  # bf_edit.py:STYLES
    's8e51974a13': "Author's note",  # bf_edit.py:STYLES
    's8af5f68d74': 'Book title',  # bf_edit.py:MATTER_STYLES
    'sa706a1ecf9': 'Book subtitle',  # bf_edit.py:MATTER_STYLES
    'sdffa3112c6': 'Bookplate line',  # bf_edit.py:MATTER_STYLES
    's27ccfc43d3': 'Work info line',  # bf_edit.py:MATTER_STYLES
    'sbca333c82e': 'Text, no indent',  # bf_edit.py:MATTER_STYLES
    'sbb106546ad': 'Closing line',  # bf_edit.py:MATTER_STYLES
    's0e66b49d04': 'picture',  # bf_edit.py:166
    's7d3169ff95': 'on its own page',  # bf_edit.py:171
    's301fa741e1': 'full page, edge to edge',  # bf_edit.py:171
    's2776403275': '[picture: {0}]',  # bf_edit.py:176
    's94c554a530': "it isn't a BookForge project file",  # bf_edit.py:316
    'sb7b94e6c23': 'it was saved by a newer BookForge - please update BookForge to open it',  # bf_edit.py:318
    's62541b4fd4': 'Colour pictures',  # bf_emoji.py:EMOJI_MODES
    'se106814102': 'One colour (from a font)',  # bf_emoji.py:EMOJI_MODES
    's7d16e06364': 'not a colour font',  # bf_emoji.py:88
    's1970c7f07c': 'no size of this font can be drawn',  # bf_emoji.py:192
    's98b995b94d': 'Sheet fill',  # bf_flow.py:16
    'se5aaf36935': 'Short last page',  # bf_flow.py:17
    's8c6b212203': 'lines or fewer',  # bf_flow.py:17
    's0f38f6a79e': 'Uneven spread',  # bf_flow.py:18
    's0645d7d3dc': 'lines apart, more than',  # bf_flow.py:18
    'sa7eef39b41': 'Nearly empty page',  # bf_flow.py:19
    's65c6e548a2': '% full, less than',  # bf_flow.py:19
    'sb3be2770be': 'Empty page',  # bf_flow.py:20
    'se58629ff7f': 'Blank pages from chapter starts',  # bf_flow.py:21
    'sae367a1c90': 'Number on a picture or table',  # bf_flow.py:22
    'sb53fb618ed': 'Design item on the text',  # bf_flow.py:23
    's8bbc93204b': 'Number left out',  # bf_flow.py:24
    's04e36efc6c': 'Title made smaller',  # bf_flow.py:25
    's51137ca009': 'Header cut',  # bf_flow.py:26
    's0a8661859d': 'Field empty',  # bf_flow.py:27
    's7d9ff7e742': 'Hyphen ladder',  # bf_flow.py:28
    's618db2ee82': 'lines in a row, at least',  # bf_flow.py:28
    's75f38eb669': 'no blank pages to finish the last sheet',  # bf_flow.py:109
    'sdadb9c3bb7': 'Change a setting and preview: this line shows the new count. A flow fix can take off a page or two.',  # bf_flow.py:152
    'sdbe7f1c3ef': 'Run the facing page one line long, or let it be.',  # bf_flow.py:157
    's9958752cc8': 'Run the shorter page one line long.',  # bf_flow.py:168
    'se6d79980cd': "Usually a picture or table that didn't fit below: make it smaller in the Book Editor, or let it move.",  # bf_flow.py:180
    's6498a5c562': 'See the printing notes: usually a picture or a page break before it.',  # bf_flow.py:185
    's81a6d6554d': 'Chapters starting on a new page instead save them.',  # bf_flow.py:190
    's263712af47': 'Choose that the text flows around the number, or move it into a margin.',  # bf_flow.py:197
    's1077479ddb': 'Move it into a margin, or set it behind the text (Layer).',  # bf_flow.py:200
    'sdaeff703a8': 'Make the picture smaller, or put the number in a margin.',  # bf_flow.py:203
    's2e577e7800': 'Make the box bigger in the page designer (Chapter title page).',  # bf_flow.py:206
    'sec4b545c8f': 'A shorter title in Edit contents.',  # bf_flow.py:209
    'sdb57de4eab': 'Change the hyphenation settings, or add the word to your hyphenation dictionary.',  # bf_flow.py:217
    's7c76f72b24': 'Arabic numerals (1, 2, 3)',  # bf_folio.py:NUMERALS
    's916a2524be': 'Lowercase Roman (i, ii, iii)',  # bf_folio.py:NUMERALS
    's5c4379c76f': 'Uppercase Roman (I, II, III)',  # bf_folio.py:NUMERALS
    's13dfc9e71f': 'Custom digit images (0-9)',  # bf_folio.py:NUMERALS
    's91776d5e1d': 'Custom whole-number images',  # bf_folio.py:NUMERALS
    's1a7ce96fd0': 'Bottom left',  # bf_folio.py:POSITIONS
    'sc2fc57681a': 'Bottom right',  # bf_folio.py:POSITIONS
    's04b38cf935': 'Top left',  # bf_folio.py:POSITIONS
    'sc1cc898f94': 'Top right',  # bf_folio.py:POSITIONS
    's2d99aad761': 'Top outside',  # bf_folio.py:POSITIONS
    's9740140908': 'Middle outside edge',  # bf_folio.py:POSITIONS
    's3b992ca6cd': 'Custom position',  # bf_folio.py:POSITIONS
    's1078f70a4a': "Type the pictures' file names as a pattern, e.g. {number}.png.",  # bf_folio.py:92
    'sdbe1ed3917': 'The file-name pattern needs {number} exactly once (e.g. {number}.png or cistercian_{number}.png).',  # bf_folio.py:95
    's540e80a1d7': 'Zero-padding in the pattern goes from {number:1} to {number:6} (e.g. {number:4}.png = 0001.png).',  # bf_folio.py:97
    's4e9492b46a': 'Only {number} or {number:4} can go in braces in the file-name pattern.',  # bf_folio.py:100
    'sfbda54d108': 'The pattern is just a file name (no folders), e.g. {number}.png.',  # bf_folio.py:102
    'sb91dd5b333': 'no pictures with that file-name pattern',  # bf_folio.py:167
    'sa031656c31': 'there is no picture for 1',  # bf_folio.py:173
    's8965da0790': 'Choose the folder with the digit pictures (0.png to 9.png).',  # bf_folio.py:214
    's1af3575da3': 'There are no digit pictures in that folder (name them 0.png, 1.png ... 9.png).',  # bf_folio.py:228
    's13e1c24e08': 'Choose the folder with a picture for each page number.',  # bf_folio.py:270
    's6362676ef9': 'No folder of number pictures was chosen.',  # bf_folio.py:458
    'sbe9db8d6fb': 'Page numbers: some number pictures were drawn smaller than set so they stay in the page margin (choose a smaller picture height or a bigger margin).',  # bf_folio.py:558
    's53318b5f99': "its page numbers are Arabic numerals (Word can't print pictures as page numbers)",  # bf_folio.py:709
    'sf86c0a0aad': 'they are centred at the top of the page (Word puts page numbers in the header or footer, so not at a custom position)',  # bf_folio.py:711
    's306ed6c82a': 'they are centred at the bottom of the page (Word puts page numbers in the header or footer, so not at a custom position)',  # bf_folio.py:711
    'sa93d1cacc7': 'they are centred at the bottom of the page (Word puts page numbers in the header or footer, so not halfway down the outside edge)',  # bf_folio.py:716
    'sf3dc372a1a': 'they are centred at the top of the page (not on the outside edge)',  # bf_folio.py:719
    'sfbb4826529': 'they are centred at the bottom of the page (not on the outside edge)',  # bf_folio.py:719
    's6367a1ed4f': "the file doesn't exist",  # bf_fonts.py:290
    'sd20da68a99': "it isn't a font file (.ttf, .otf, .ttc or .woff)",  # bf_fonts.py:292
    'sc7f9c16e10': "it isn't a font file BookForge can read (it may be damaged)",  # bf_fonts.py:298
    's41c683d7c9': "the font's licence doesn't allow it to be embedded in PDFs",  # bf_fonts.py:301
    'sa9db577c91': 'First errors:',  # bf_fonts.py:386
    'sef5901b3fb': "variable OpenType (CFF2) fonts aren't supported; use a static font file",  # bf_fonts.py:499
    's2ca53ad15f': 'so Times was used',  # bf_fonts.py:557
    'sa7257e212d': "so it isn't used for missing characters",  # bf_fonts.py:557
    'sb11fe3ba92': "its license doesn't allow it to be embedded in PDFs",  # bf_fonts.py:619
    's36cd15852e': 'it is a colour emoji font with no plain shapes - it is used for emoji pictures instead',  # bf_fonts.py:621
    's316b0765f8': 'Must fix',  # bf_forge.py:27
    's63f0279bb1': 'Should fix',  # bf_forge.py:27
    'sb09ae3568d': 'Could improve',  # bf_forge.py:27
    's251ec234a8': 'It would print wrong, or not at all.',  # bf_forge.py:28
    's3889cf50cd': 'It looks wrong in print.',  # bf_forge.py:28
    's4dca98050a': 'Polish: the book is fine without it.',  # bf_forge.py:29
    's7bf09df934': 'Just so you know.',  # bf_forge.py:29
    's412627d84a': "BookForge can't read the book without it.",  # bf_forge.py:286
    's3dedebc58f': 'Import Book → Choose a source',  # bf_forge.py:287
    's8dd5dbb7a1': 'Choose the file again (it may have been moved or renamed).',  # bf_forge.py:288
    'sb2e274e248': "Project Gutenberg's header or licence text is in the book's chapters.",  # bf_forge.py:310
    's4106841144': 'It would print as part of the story.',  # bf_forge.py:311
    's5dd2358450': 'Import Book → Text cleanup & section breaks',  # bf_forge.py:312
    'sf6454c2535': 'Turn on Remove Project Gutenberg text and read the source again (BookForge asks first if you changed the book).',  # bf_forge.py:314
    's2d2bdb755a': 'Each prints as a page with only a heading.',  # bf_forge.py:327
    'sb69fc8767b': 'Turn on Leave out empty chapters and read the source again.',  # bf_forge.py:330
    'sdb80c05177': 'The book has no title.',  # bf_forge.py:351
    's5773b12782': 'The title page, the cover and the running headers print it.',  # bf_forge.py:352
    's61be817b4d': 'Book Details → Book information',  # bf_forge.py:353
    'sb0dae81116': "Type the book's title in Book Details.",  # bf_forge.py:354
    's5363d11368': 'It prints on the title page and the cover as it is.',  # bf_forge.py:361
    's8cf0f5b946': 'The book has no author.',  # bf_forge.py:372
    'sfcb1d56eaa': 'The title page and the cover have a line for it.',  # bf_forge.py:373
    'sd6d601eb67': "Type the author's name in Book Details (or leave it empty on purpose).",  # bf_forge.py:375
    's791c8748c0': 'It runs onto a second page, or prints small.',  # bf_forge.py:385
    's6575cf9766': 'Book Details → Dedication',  # bf_forge.py:386
    's040f573c39': 'Shorten it, or move the longer text to the Additional front page.',  # bf_forge.py:387
    'sfb9ccf35ad': 'The additional front page has text and no heading.',  # bf_forge.py:394
    's32520da5f3': 'It prints as a page of text with nothing to say what it is.',  # bf_forge.py:394
    's3338981530': 'Book Details → Additional front page',  # bf_forge.py:394
    'sff95b7d7c0': "Give it a heading, such as “Author's note” or “Foreword”.",  # bf_forge.py:394
    's384e66e815': 'A contents page with one entry is an empty-looking page.',  # bf_forge.py:409
    's1a9cc7ddde': 'Book Structure → Contents page',  # bf_forge.py:410
    'sdbc22eadb6': 'Leave out the contents page.',  # bf_forge.py:411
    'sfcabba0708': "A reader can't find a chapter without one.",  # bf_forge.py:415
    's1ce7c8306b': 'Add the contents page.',  # bf_forge.py:417
    's491e6a6101': 'The contents page would send readers to the wrong pages.',  # bf_forge.py:432
    'sc7c6c5bb22': 'Chapters & Contents → Table of contents',  # bf_forge.py:433
    's34fb5d4308': 'Edit contents: empty the Page number box of those entries (automatic), or type the right numbers.',  # bf_forge.py:434
    's2a73f8ce5a': 'They are printed and bound anyway: lined notes pages make them useful.',  # bf_forge.py:448
    'seba18849af': 'Book Structure → End of the book',  # bf_forge.py:449
    'se569fbf263': "The chapters probably weren't found, so there is no contents and no chapter pages.",  # bf_forge.py:463
    'sb36b780040': 'Chapters & Contents → Chapter detection',  # bf_forge.py:464
    's0167a267ea': 'Try another way of finding chapters (Chapter detection), or your own chapter words; Detected chapters shows what each finds.',  # bf_forge.py:465
    's89997ca61e': "The contents page lists them twice and readers can't tell them apart.",  # bf_forge.py:472
    'sa6565d4c28': 'Chapters & Contents → Detected chapters',  # bf_forge.py:473
    's918bebb286': "Rename them in Detected chapters, if they aren't meant to be the same.",  # bf_forge.py:474
    's9fc1b4d2f1': 'The headers print them cut with “...”.',  # bf_forge.py:480
    'sc2cb8c9637': 'Shorten those titles, or turn off Running headers.',  # bf_forge.py:482
    's89869524a3': 'Page Design → Book size & pages',  # bf_forge.py:514
    'se5f426f93b': 'The type prints smaller than you chose, with wide white borders on the sheets.',  # bf_forge.py:517
    's2c065fb544': 'The type and margins print bigger than you chose.',  # bf_forge.py:520
    'sbe49c2e0f3': 'Choose a book page size that is half (Folio) or a quarter (Quarto) of the printer paper, or another layout.',  # bf_forge.py:525
    'se9c5f7e14f': 'Most of the page stays empty, and with one margin much wider the text sits off to one side.',  # bf_forge.py:580
    's08aafb0d68': 'Page Design → Margins & spacing',  # bf_forge.py:581
    'sc0b7760537': 'The type prints much smaller than you chose.',  # bf_forge.py:607
    's16a6c5f3b2': 'Print & Export → Advanced output settings',  # bf_forge.py:608
    's9c61b334e0': "Set the sheets' margins to 0. The book's own margins stay as they are.",  # bf_forge.py:610
    's890425add7': 'Text near the spine disappears into the binding when the book is opened.',  # bf_forge.py:631
    's41c32ca29c': 'Trimming and thumbs reach that close to the edge; the text looks crowded.',  # bf_forge.py:643
    's392d6dcb0d': 'The printing sheets shrink the pages a lot, so wider margins would leave only a narrow block of text. Choose a smaller book page size, larger paper or another layout instead.',  # bf_forge.py:653
    's1cdc4def58': 'Most readers find text under 8 pt hard to read on paper.',  # bf_forge.py:677
    'sf5e4b589b0': 'Page Design → Fonts & typography',  # bf_forge.py:678
    's7fda38123c': 'Text this big is large print: more pages and fewer words a line.',  # bf_forge.py:684
    'sd1c758446c': 'Lines that long are hard to follow from one to the next.',  # bf_forge.py:701
    'secf6b4c392': 'Lines that short break words and phrases too often.',  # bf_forge.py:702
    's3fe4908504': 'Change the page size or the margins so a line holds 45 to 85 characters.',  # bf_forge.py:712
    'sc5e326c5c0': 'The lines nearly touch: hard to read.',  # bf_forge.py:716
    's7c064c933f': 'The lines are far apart: the page looks empty and the book gets long.',  # bf_forge.py:721
    's39901db44e': 'Words break in the wrong places.',  # bf_forge.py:754
    's4649dd7a08': 'Page Design → Hyphenation & line breaks',  # bf_forge.py:754
    's5059cc4bc8': 'Turn hyphenation off (BookForge has no rules for this language).',  # bf_forge.py:760
    'sfc1feb7256': 'The title page prints a page number.',  # bf_forge.py:770
    'sa4b4449fd1': 'Books leave the title page without a number.',  # bf_forge.py:771
    'sbf954f11df': 'Page Design → Page numbers & headers',  # bf_forge.py:772
    's3671f60830': 'Turn on Hide number on the title page.',  # bf_forge.py:773
    's1c536da3b9': 'Blank pages print page numbers.',  # bf_forge.py:775
    'scd0ce2df97': 'A blank page with only a number looks like a printing mistake.',  # bf_forge.py:776
    's02ac2740a6': 'Turn on Hide number on blank pages.',  # bf_forge.py:778
    's1bc93269c7': 'Roman numerals go up to 3999; the book is longer.',  # bf_forge.py:780
    's27be079d6e': 'The pages after 3999 print 1, 2, 3 instead.',  # bf_forge.py:781
    's803c4cd9eb': 'Use Arabic numerals.',  # bf_forge.py:782
    's3bce48ac0d': 'odd page design',  # bf_forge.py:792
    's5595d4d2d9': 'even page design',  # bf_forge.py:792
    's7391eaf538': 'chapter title page design',  # bf_forge.py:793
    'sf46cd3459d': "They don't print.",  # bf_forge.py:810
    's48a98cd1ab': 'Page Design → Page designs',  # bf_forge.py:810
    's61d897431f': 'Open the page designer and drag them onto the page, or delete them.',  # bf_forge.py:811
    's4c3d47feb2': 'Page Design → Page designs → Book flow',  # bf_forge.py:848
    'sfa572685e6': "A chapter's last page with a line or two looks like an accident.",  # bf_forge.py:857
    'sc437d441b4': 'Too many lines to take back on the page before: change a setting a little, or let it be.',  # bf_forge.py:861
    's234f1b82be': 'Update the preview, then check again.',  # bf_forge.py:863
    's973133fb93': "An open book shows two pages whose text doesn't end level.",  # bf_forge.py:872
    'sbe575154df': 'More paper, and a thicker book; New page starts them on the next page.',  # bf_forge.py:880
    'sf44a8b69f8': 'Page Design → Chapter styling',  # bf_forge.py:881
    's487e96763a': 'Start chapters on a new page (left or right).',  # bf_forge.py:883
    'scd9baa441a': 'A stack of hyphens at the right edge catches the eye.',  # bf_forge.py:889
    's54bf8c80c9': 'Unplanned empty pages in a bound book look like a mistake.',  # bf_forge.py:895
    'sb680dd1fbc': 'Go to the pages in the Preview window: usually a picture or a page break before it.',  # bf_forge.py:896
    's103ced1ecc': "Mostly a picture or a table that didn't fit below the text.",  # bf_forge.py:899
    's628db4b491': 'Move the number into a margin, or make the picture smaller.',  # bf_forge.py:900
    'sa2fdae49a1': 'Move the item into a margin, or put it behind the text (Layer).',  # bf_forge.py:901
    's5b3a9766b0': "A picture or something that can't be split needed the whole text area.",  # bf_forge.py:902
    's8b3551cb85': 'Make the title boxes bigger in the page designer.',  # bf_forge.py:903
    'saa61428947': 'Shorten the chapter titles.',  # bf_forge.py:904
    'sfdb4e28544': 'A field such as {part} has nothing to print on those pages.',  # bf_forge.py:905
    'sb14c64cf19': 'Book flow found it on the pages of the last preview.',  # bf_forge.py:907
    's0c98edd547': 'Those pages print with their design only.',  # bf_forge.py:945
    'sb3b34ede63': 'Page Design → Page designs → Single pages',  # bf_forge.py:945
    'saccf733a80': 'Remove the flow fixes Forgemaster made there; the next preview suggests new ones where they are needed.',  # bf_forge.py:947
    's9da1295e98': 'Single pages lists them: Apply mirrored, Apply as it is, Attach to page or Remove.',  # bf_forge.py:949
    's05d8263a71': 'They look soft or blocky on paper.',  # bf_forge.py:997
    's475121a11e': 'Book Editor → the pictures',  # bf_forge.py:997
    's907fb60df6': 'Double-click those pictures in the Book Editor and make them smaller, or use pictures with more pixels.',  # bf_forge.py:998
    'sb26271c404': "Paper can't move; the e-book and web page keep the animation.",  # bf_forge.py:1003
    'se579108784': 'No file is chosen to be made.',  # bf_forge.py:1016
    's9183673b06': 'Generate printing files would make nothing.',  # bf_forge.py:1017
    'sd9c8903cac': 'Print & Export → Output formats',  # bf_forge.py:1017
    's7486a9664a': 'Make the print PDF.',  # bf_forge.py:1018
    's1944c42458': 'Thick signatures spring open and make a wavy fore-edge; the inner sheets stick out.',  # bf_forge.py:1048
    's5da838bf7c': 'Print & Export → Binding & imposition',  # bf_forge.py:1049
    's9d98e2722b': "It won't close, and its middle pages stick out at the fore-edge.",  # bf_forge.py:1056
    'sb2333cbb65': "The save folder can't be written to (or isn't there).",  # bf_forge.py:1072
    's54625e41ca': 'Generate printing files would stop.',  # bf_forge.py:1073
    's102b23bc26': 'Print & Export → Save location',  # bf_forge.py:1073
    'sa2cec94527': "Save in BookForge's own folder (Documents → BookForge Books).",  # bf_forge.py:1074
    's1b78eb3be0': 'front',  # bf_forge.py:1082
    's61bb8d29b5': 'back',  # bf_forge.py:1083
    's95aaa82e67': "The front cover picture isn't there any more.",  # bf_forge.py:1087
    'sd0f35e347b': "The back cover picture isn't there any more.",  # bf_forge.py:1088
    'sdc77862592': 'The cover prints without it.',  # bf_forge.py:1089
    'sfac361fff0': 'Print & Export → Book cover',  # bf_forge.py:1089
    's24a09162ed': 'Choose the picture again.',  # bf_forge.py:1090
    's4bd4f048da': 'The cover is made for the measured spine: check it, or the paper chosen.',  # bf_forge.py:1102
    's7e6553d823': 'Measure the bound book block again, or check Paper weight.',  # bf_forge.py:1104
    'sb6b730266f': 'The rest of the checks ran.',  # bf_forge.py:1119
    'sb6ca3ddcf2': "The source's own contents list is read as a chapter.",  # bf_forge.py:1242
    'sc3747d4da6': "It prints as a chapter, with no page numbers, besides BookForge's contents page.",  # bf_forge.py:1243
    's8b7df76bb5': "Turn on Leave out the source's own contents and read the source again.",  # bf_forge.py:1246
    's2e3b61fdda': "The source's cover is read as the first chapter.",  # bf_forge.py:1255
    'sc08589154d': 'It prints as chapter 1 and is listed in the contents.',  # bf_forge.py:1256
    'sdc81178388': "Turn on Leave out the source's cover page and read the source again.",  # bf_forge.py:1259
    's3d63efe7e6': 'Include pictures from the source is off, so the book prints text only.',  # bf_forge.py:1281
    'sc7502baa11': 'Import Book → Source options',  # bf_forge.py:1282
    's752a4deb4f': 'Turn on Include pictures from the source and read the source again.',  # bf_forge.py:1284
    'saff0254ff1': 'Chapters are found by your own pattern, and the pattern is empty or not a valid pattern.',  # bf_forge.py:1301
    'sf2803d1741': 'No chapters can be found that way.',  # bf_forge.py:1302
    'sb652c67cad': 'Type a pattern such as ^Part \\d+ in My own pattern, or choose another way.',  # bf_forge.py:1304
    's2266888a2f': 'A chapter may be missing, left out, or read as part of the one before it.',  # bf_forge.py:1321
    'sd4c8345d0e': 'Look at Detected chapters around that chapter (and its Include tick).',  # bf_forge.py:1323
    's5eb9c6429d': 'The chapter titles already start with their number, and the contents add another.',  # bf_forge.py:1336
    's5ccd065f0f': 'The contents read like “1. Chapter 1”.',  # bf_forge.py:1337
    'sc1971557d6': 'Set Numbers in front of titles to None.',  # bf_forge.py:1339
    's2844d2c6b1': 'The contents page runs onto a second page by a few lines.',  # bf_forge.py:1357
    's1b7ae5ccc7': 'A second contents page with a line or two on it looks like a mistake.',  # bf_forge.py:1358
    'saa11f0d173': 'Turn on Fit contents on one page (less space between entries; the type stays the same).',  # bf_forge.py:1361
    'sd49bf6305f': 'The book has a title and no title page (and no cover).',  # bf_forge.py:1370
    'sd364ae3a5f': 'The book opens straight into the first page of text.',  # bf_forge.py:1371
    's98969faad1': 'Book Structure → Beginning of the book',  # bf_forge.py:1372
    'sd12e3c4537': 'Add the title page.',  # bf_forge.py:1373
    's9f81edcf76': 'The book prints in a built-in font instead.',  # bf_forge.py:1383
    'sced973d502': 'Choose the font file again, or another font.',  # bf_forge.py:1385
    's888699b152': 'Paragraphs have no indent and no space between them.',  # bf_forge.py:1395
    's91dd67f693': "Readers can't tell where one paragraph ends and the next begins.",  # bf_forge.py:1396
    'sf4080fb898': 'Indent paragraphs 0.25 in.',  # bf_forge.py:1398
    'se15fa77c22': "The titles don't stand out from the text.",  # bf_forge.py:1404
    'se3de5ab0ca': 'Off',  # bf_forge.py:1419
    'sc9a1eb30e3': 'Set the text to Left (ragged right).',  # bf_forge.py:1424
    's839fd77589': 'Short justified lines without hyphens get big gaps between words.',  # bf_forge.py:1428
    'sbc0c9c1621': 'The printing sheets are off, and this binding needs folded sheets.',  # bf_forge.py:1455
    's335bb754b7': "Only the book's pages would be made, one page per sheet, in reading order.",  # bf_forge.py:1456
    's570383a81d': 'Make the printing sheets (Imposed PDF).',  # bf_forge.py:1458
    's8f1deffc85': 'Sewing marks are off for a sewn binding.',  # bf_forge.py:1461
    's1c405555d7': 'You would measure and mark every sewing station by hand.',  # bf_forge.py:1462
    's1ff1107e50': 'Print sewing marks.',  # bf_forge.py:1464
    's9ebe76e5d3': 'A case-bound book with no flyleaves.',  # bf_forge.py:1467
    's0b5881e75d': 'The endpapers are glued to the first and last printed pages.',  # bf_forge.py:1468
    'sdf73109924': 'Add one blank flyleaf at each end.',  # bf_forge.py:1470
    's0d36defda7': 'Fold lines are printed on the outside of the folds.',  # bf_forge.py:1483
    's8eacfce1f5': "They show on the finished book's pages.",  # bf_forge.py:1484
    'sd95e999fc3': 'Print them on the inside.',  # bf_forge.py:1486
    'sb94136f4cb': 'Signatures are easy to stack in the wrong order without them.',  # bf_forge.py:1491
    's6caac7e82a': 'Print signature marks.',  # bf_forge.py:1493
    's77e7ac7bee': 'Too few leave the signatures loose; too many weaken the fold.',  # bf_forge.py:1502
    's4c32c65374': "A cover picture or back-cover text is set, and the cover isn't made.",  # bf_forge.py:1519
    's23222d0f8b': 'They are only printed on the cover.',  # bf_forge.py:1520
    's6fd9ef98b2': 'Make the cover.',  # bf_forge.py:1521
    's8e9e2fd9ac': 'It looks soft or blocky printed that big.',  # bf_forge.py:1535
    's8675a22928': 'Use a bigger picture (at least 300 pixels per inch of the cover).',  # bf_forge.py:1537
    's7ef915640f': 'Rotate back sides is on for a one-sided printer.',  # bf_forge.py:1549
    's54d16f6c0f': "It turns the backs file; use it only if a test sheet's backs come out upside down.",  # bf_forge.py:1550
    's8f266196dd': 'Print & Export → Printer & paper',  # bf_forge.py:1551
    's1a9fdb91ed': 'Novel',  # bf_forge.py:1555
    'sc6decc2813': 'Fan fiction (AO3)',  # bf_forge.py:1555
    's99a92d179b': 'Short stories / anthology',  # bf_forge.py:1555
    's4674e99add': 'Poetry',  # bf_forge.py:1556
    'sfae129d2e3': 'Non-fiction or illustrated',  # bf_forge.py:1556
    'sd4976ba74a': 'Chat / text-message story',  # bf_forge.py:1557
    's98e8a002ec': 'Zine or booklet',  # bf_forge.py:1557
    'sd825481f5f': 'Journal with lined pages',  # bf_forge.py:1558
    's2cc17380cb': 'Glued (perfect bound)',  # bf_forge.py:1559
    's9644e139fe': 'Sewn signatures (case bound)',  # bf_forge.py:1559
    'sc966224036': 'Saddle-stitched booklet',  # bf_forge.py:1560
    's456ec71367': 'One folded sheet (zine)',  # bf_forge.py:1560
    's09a296ad05': 'Exposed-spine sewn (Coptic, long-stitch)',  # bf_forge.py:1561
    'see3b3f37c2': 'Home printer, two-sided',  # bf_forge.py:1562
    's02a5e182c2': 'Home printer, one side at a time',  # bf_forge.py:1562
    's460e066acb': 'A print shop',  # bf_forge.py:1563
    's2b38a4e8f7': '{n} pages or fewer',  # bf_forge.py:1676
    'sf2b4e16c9c': 'No blank pages on the last sheet',  # bf_forge.py:1676
    'sb351d82095': 'At most {n} signatures',  # bf_forge.py:1677
    'seb54e995eb': 'Spine at least {n} in',  # bf_forge.py:1677
    'sa287cff286': 'Locked: you set this.',  # bf_forge.py:1817
    'scf3565369c': 'Only you can decide this.',  # bf_forge.py:1817
    's5b6d6f028a': 'You chose to leave it as it is.',  # bf_forge.py:1818
    's59aded95d6': 'No fix worked (two fixes pulled in different directions, or it came back).',  # bf_forge.py:1819
    'sac2038fa6f': 'Forgemaster read the source again.',  # bf_forge.py:1835
    's8a840bf17a': 'Print at Actual size / 100 % (never Fit or Shrink to page).',  # bf_forge.py:1848
    'sbeb9fa8e94': 'Print one test page first and check the margins.',  # bf_forge.py:1851
    'sfef9fcc5e8': 'One-sided printer: print the fronts file, put the stack back turned over, then print the backs file.',  # bf_forge.py:1866
    'sc2d4e4f55c': 'Two-sided: flip on the short edge (or tick Rotate back sides if your printer only offers the other flip).',  # bf_forge.py:1869
    's162afe5240': 'Two-sided: flip on the long edge (or tick Rotate back sides if your printer only offers the other flip).',  # bf_forge.py:1872
    's1e014c3ee6': 'Print one test sheet first, fold it, and check that the page numbers run in order.',  # bf_forge.py:1874
    's33588c1aeb': 'Trim at the printed cut marks.',  # bf_forge.py:1888
    's07143f02d3': 'Cover: print it on cardstock large enough, measure the bound book block, and check the spine width before trimming.',  # bf_forge.py:1890
    'se5b6ffd000': 'Some may be typos; others are rare, old or made-up words. Forgemaster never changes them.',  # bf_forge.py:1911
    'sf78a726d68': 'Spelling... lists each word with where it is: correct the typos in the Book Editor, and mark the words that are right.',  # bf_forge.py:1913
    's5dc58b8c7d': 'Generate printing files stops on it.',  # bf_forge.py:1950
    'sa1c6e56a72': 'Type a value BookForge can use (the message says what it needs).',  # bf_forge.py:1951
    'sb901fbda25': "The printing sheets can't be made this way.",  # bf_forge.py:1962
    's3f3f9bb4ad': 'Change the layout or the pages to print.',  # bf_forge.py:1964
    'sb46466170e': "One chapter was found in a book that isn't in English, and the chapter words of its language aren't used.",  # bf_forge.py:1985
    'sbefb307136': "Chapter lines such as “Capítulo 1” aren't found without them.",  # bf_forge.py:1987
    'sbc338a61f6': "Chapters & Contents → Chapter words and the book's language",  # bf_forge.py:1988
    'sf0705fa8e8': "Use the chapter words of the book's language and read the source again.",  # bf_forge.py:1990
    's7b7989ccc0': 'The text file breaks its lines every 60-80 characters, and each line is read as a paragraph.',  # bf_forge.py:2017
    's90f9826aa0': 'Every line of the source would print as a paragraph of its own.',  # bf_forge.py:2019
    'sec36a8d552': 'The file has no blank lines between its paragraphs: add them (or save it from the program it came from without line breaks), then import it again.',  # bf_forge.py:2021
    's76fb5e8d32': 'Start a paragraph at each blank line and read the source again.',  # bf_forge.py:2029
    'sfabf2529e3': "Reading scanned pages (OCR) is on, and Tesseract isn't found on this computer.",  # bf_forge.py:2043
    's9945654ea2': "The scanned pages can't be read.",  # bf_forge.py:2044
    'sb7bf0bc46b': 'Install Tesseract, or choose where it is (Tesseract location).',  # bf_forge.py:2045
    'sbcc7d4ad8c': 'It runs over several lines on the title page and the cover.',  # bf_forge.py:2054
    's4fe63c17e6': 'Shorten it, or move the longer text to the back-cover text.',  # bf_forge.py:2056
    'seab5a23345': 'Text in those fonts prints in a built-in font instead.',  # bf_forge.py:2074
    'sa27124a8ea': 'Add the font files again (Fonts... in Page Design).',  # bf_forge.py:2076
    's182710ce12': "Your fonts folder isn't there any more.",  # bf_forge.py:2080
    'sae46b17c29': "Fonts from it can't be used.",  # bf_forge.py:2081
    'sc4ced36729': 'Choose the folder again.',  # bf_forge.py:2082
    's6c174a6773': 'A heading inside a chapter looks like a new chapter.',  # bf_forge.py:2096
    's42879c2fd4': 'A drop capital that tall crowds the first paragraph.',  # bf_forge.py:2102
    's6fd4312596': 'Make them 3 lines tall.',  # bf_forge.py:2104
    'sc614204299': 'Chapter pages hold only a few lines, and short chapters take more pages.',  # bf_forge.py:2113
    's05d987d876': 'Page Design → Title alignment & position',  # bf_forge.py:2114
    's8b6ea6cd8d': "Short last lines of paragraphs (one short word alone) aren't avoided.",  # bf_forge.py:2118
    's2b397fb414': 'A paragraph ending with one short word on its own line looks unfinished.',  # bf_forge.py:2119
    'sfd82bcd667': "Turn on Avoid a single short word alone on a paragraph's last line.",  # bf_forge.py:2121
    's07c8df290d': "Page numbers are pictures of digits, and their folder isn't there.",  # bf_forge.py:2134
    's45b2ed3d08': 'The numbers print as plain digits instead.',  # bf_forge.py:2135
    's11c6cef352': 'Choose the folder with the pictures 0 to 9.',  # bf_forge.py:2137
    's72db8afab2': "Page numbers are pictures of whole numbers, and their folder or file-name pattern can't be used.",  # bf_forge.py:2143
    's2bafc2256b': 'Choose the folder, and a file-name pattern with {number} where the number goes.',  # bf_forge.py:2147
    'sfe58a9a0ee': 'The words nearly touch the number.',  # bf_forge.py:2152
    's64f513ef70': 'Keep the text 6 pt away.',  # bf_forge.py:2153
    's5564ce0f09': 'The bookplate is set to print on the title page, and there is no title page.',  # bf_forge.py:2164
    'sb67116020d': "The bookplate isn't printed.",  # bf_forge.py:2165
    's0a0e371f46': 'Print the bookplate on a page of its own.',  # bf_forge.py:2167
    's44a19316f2': 'The bookplate has no text.',  # bf_forge.py:2169
    'se5db984ada': 'Nothing is printed for it.',  # bf_forge.py:2170
    's3ecc77e797': 'Type its text (such as “This book belongs to”).',  # bf_forge.py:2171
    's7d69e91fd9': 'The contents page has no heading.',  # bf_forge.py:2174
    'sb7d652f553': 'It starts with the list alone.',  # bf_forge.py:2175
    's6486757384': 'Use the heading “CONTENTS”.',  # bf_forge.py:2177
    'sdd821d2071': 'Leaders are your own character, and no character is typed.',  # bf_forge.py:2180
    's3481befe8e': 'The contents print without leaders.',  # bf_forge.py:2181
    's395b9756c4': 'Use dots.',  # bf_forge.py:2183
    'sd161caeec0': 'The book is a fan fiction download with work info and a summary; neither is printed.',  # bf_forge.py:2187
    'sf82e3f0c07': 'They say who wrote it, the fandom and the tags.',  # bf_forge.py:2188
    'sb8b0c69049': 'Book Structure → Special source options',  # bf_forge.py:2188
    's458cfeb9cc': 'Add the work info page and the summary page.',  # bf_forge.py:2192
    'sd8883787e6': 'Parts of the picture (or its title) may be cut off.',  # bf_forge.py:2213
    'sfd91a140bc': 'Fit the whole picture inside the panel.',  # bf_forge.py:2217
    's23df5740a4': 'They leave too little of the spine for the other stations.',  # bf_forge.py:2225
    'se0b8d07367': 'Set them about 0.5 to 1 in from the edge.',  # bf_forge.py:2227
    'sfd3e37ac0b': 'A matter of taste: Forgemaster leaves it as you set it.',  # bf_forge.py:2245
    's383fdcc3db': 'Your own words, lists or sizes: Forgemaster leaves them as you set them.',  # bf_forge.py:2246
    's232a2fda7a': 'How you print and finish the sheets: Forgemaster leaves it as you set it.',  # bf_forge.py:2247
    's2130406e3b': 'Source (file / pasted text)',  # bf_forge.py:2280
    'sf0504d680e': 'Source file',  # bf_forge.py:2281
    's3d53aca363': 'Find chapters',  # bf_forge.py:2282
    'scd449330a7': 'Remove Project Gutenberg text',  # bf_forge.py:2284
    's0a994cc218': "Leave out the source's own contents",  # bf_forge.py:2285
    's0ef569a0f2': "Use the language's chapter words",  # bf_forge.py:2289
    's812aa8f30c': "Leave out the source's cover page",  # bf_forge.py:2290
    's11b1971352': "Keep the source's front text",  # bf_forge.py:2292
    's6fcfc61745': 'Leave out empty chapters',  # bf_forge.py:2293
    'sa3b1cfb0c9': 'Keep line breaks',  # bf_forge.py:2295
    's210a863a98': 'PDF: keep the pages / rebuild',  # bf_forge.py:2296
    's6568604f5a': 'OCR language',  # bf_forge.py:2299
    'sd174e3b7e8': 'Tesseract location',  # bf_forge.py:2300
    's94b4b1288c': 'Credit line',  # bf_forge.py:2305
    's60c185313d': 'Font file',  # bf_forge.py:2316
    's194ab60062': 'Fonts folder',  # bf_forge.py:2329
    's541f627441': 'Hyphenation dictionary',  # bf_forge.py:2333
    'sb7b0773f0b': 'Picture file names',  # bf_forge.py:2367
    's09179ebdcd': 'The text goes through it',  # bf_forge.py:2373
    's8d4b145df5': 'Additional front page text',  # bf_forge.py:2401
    's9513a6635b': 'Lined notes pages',  # bf_forge.py:2404
    's0fba55f008': 'Output folder',  # bf_forge.py:2407
    'sf6a7521507': 'Imposed PDF (printing sheets)',  # bf_forge.py:2409
    's45c711bd26': 'E-book',  # bf_forge.py:2411
    's79424dbdf9': 'Word file',  # bf_forge.py:2412
    'see3d21a880': 'Text file',  # bf_forge.py:2414
    's096583899e': 'Custom thickness',  # bf_forge.py:2426
    'sc545281922': 'Thickness unit',  # bf_forge.py:2427
    'sa98761a773': 'Custom paper width',  # bf_forge.py:2440
    's7dc687d501': 'Custom paper height',  # bf_forge.py:2441
    's6b2fc994cb': 'Paper unit',  # bf_forge.py:2442
    'se0049a6651': 'On',  # bf_forge.py:2475
    's4095c8b9de': 'Imposition',  # bf_help.py:20
    's22ecd425b2': "Arranging the book's pages on the printer sheets so that, once both sides are printed and the sheets are folded and put together, the pages read in order.",  # bf_help.py:21
    's005f23b34e': 'BookForge does this in the “Imposed for binding” PDF: choose the page layout (how many pages go on each side of a sheet) and how the folded sheets are grouped into signatures. The other PDFs keep the pages in reading order, one book page per PDF page.',  # bf_help.py:23
    's2f32be1dc7': 'Signature',  # bf_help.py:28
    's6434fc1cea': 'A group of printed sheets folded together and nested one inside another, sewn or glued as one unit. A book is a stack of signatures.',  # bf_help.py:29
    'sa0f769f865': '“Signature format” sets how BookForge groups the sheets: Standard signatures (no more sheets than “Sheets per signature”, shared out as evenly as possible), Perfect bound (every sheet on its own), Booklet (all the sheets in one signature) or Custom signature sizes.',  # bf_help.py:31
    'sb89798329c': 'Print & Export → Binding & imposition → Signature format',  # bf_help.py:34
    'sf9433e2441': 'Each printer sheet is folded once, in half. Each side of the sheet carries 2 book pages, so one sheet makes 4 pages.',  # bf_help.py:37
    'sec697637ff': 'BookForge uses the sheet in landscape, and each book page gets half of it. The folded sheets are nested into signatures.',  # bf_help.py:39
    's1f9a2b6268': 'Print & Export → Binding & imposition → Page layout',  # bf_help.py:41
    'sdfea7e9df1': 'Each sheet is folded twice: in half, then in half again. Each side carries 4 pages, so one sheet makes 8 pages, each a quarter of the sheet.',  # bf_help.py:44
    'se88deccdd6': 'BookForge uses the sheet in portrait. After binding, the folded edges at the top and outside are cut open.',  # bf_help.py:46
    's1471f9190a': 'Each sheet is folded three times. Each side carries 8 pages, so one sheet makes 16 small pages, each an eighth of the sheet.',  # bf_help.py:51
    'se391172b99': 'BookForge uses the sheet in landscape. After binding, the folded edges at the top and outside are cut open.',  # bf_help.py:53
    's9509c1a615': 'Each sheet is folded four times. Each side carries 16 pages, so one sheet makes 32 very small pages.',  # bf_help.py:58
    's9503cdac76': 'Flyleaf',  # bf_help.py:64
    's6e24aa37c9': 'A blank leaf at the very front or back of a book, next to the cover.',  # bf_help.py:65
    's9581e2a311': "“Flyleafs” adds that many blank leaves at each end of the imposed book (each leaf is 2 blank pages). They are printed as part of the sheets, so they count in the number of sheets and in the cover's spine width. The other PDFs don't get them.",  # bf_help.py:66
    'sbc5bbe95e7': 'Print & Export → Binding & imposition → Flyleafs',  # bf_help.py:69
    's8dbeeb80b9': "A label at the front of a book for the owner's name.",  # bf_help.py:72
    's9bc43a1079': "BookForge prints the Bookplate wording (standard: “This Book Belongs To”, printed in the book's language) on the title page or on a page of its own, or leaves it out.",  # bf_help.py:73
    'sfc66448b67': 'Book Structure → Beginning of the book → Bookplate',  # bf_help.py:75
    'sad83753558': 'The margin on the edge of the page nearest the binding, also called the gutter.',  # bf_help.py:77
    's5e1e6a7147': "It is on the left of right-hand pages and on the right of left-hand pages, so it is always at the spine. Make it wider than the outside margin when the binding hides part of the page: glued and sewn books don't open flat.",  # bf_help.py:78
    's7dbbe2586b': 'Bleed and trim',  # bf_help.py:82
    'sc771b2d301': 'Trim size is the finished size of a page after cutting; in BookForge it is the book page size. Bleed is extra picture area printed past the trim edge, so that cutting leaves no white line.',  # bf_help.py:83
    'sd5bff0eba8': 'BookForge does not add bleed, to the pages or to the cover. Keep pictures and colour a little inside the edge, or expect a thin white line where the cut wanders. Cut lines and guillotine marks (Print & Export → Advanced output settings) show where to cut.',  # bf_help.py:85
    's68127b2901': 'Duplex printing',  # bf_help.py:89
    'sa5365cc4d6': 'Printing on both sides of the sheet.',  # bf_help.py:90
    'sc1acd4b99b': 'With a two-sided (duplex) printer BookForge makes one file, and the printing notes say whether to flip on the long or the short edge. With a single-sided printer it makes a fronts file and a backs file: print the fronts, put the stack back in the tray, then print the backs. If the backs come out upside down, tick “Rotate back sides 180°” and make the files again.',  # bf_help.py:91
    'saef40dc079': 'Print & Export → Printer & paper → Printer',  # bf_help.py:95
    's15108e1637': 'Page numbering',  # bf_help.py:96
    'sbfbece9023': 'How the pages are counted and where the numbers print.',  # bf_help.py:97
    's7fe46da8a7': '“Numbering” counts every page from the title page as 1, starts at 1 on the first chapter, or numbers the pages before chapter 1 with Roman numerals (i, ii, iii). You can hide the number on chapter openings, blank pages and the title page, and choose the position and the numerals (Arabic, Roman or your own pictures).',  # bf_help.py:98
    's1e5cd3b2d9': 'Hyphenation',  # bf_help.py:103
    'seb7be055dd': 'Breaking a long word at the end of a line with a hyphen, so justified lines have smaller gaps between words.',  # bf_help.py:104
    'sc846b828c0': "BookForge splits words by the rules of the language chosen in “Hyphenate words”, for the whole book (Off: words are never split). Words shorter than “Shortest word to hyphenate” are never split, and your hyphenation dictionary says where your own words may break. The book's language on Chapters & Contents doesn't change it, so choose the language of your book.",  # bf_help.py:106
    's6b0c80c9ee': 'Recto and verso',  # bf_help.py:111
    'sbdfcac0503': 'A recto is a right-hand page; a verso is a left-hand page, the back of the recto before it.',  # bf_help.py:112
    's942363170d': 'Counting from the first page of the book, odd pages are rectos and even pages are versos (the printed page numbers can start later). The inside margin, “outside edge” page numbers and running headers follow this: the spine is on the left of a recto and on the right of a verso.',  # bf_help.py:113
    's34e407a272': 'Page Design → Page numbers & headers → Position',  # bf_help.py:116
    's3584a3e68e': 'Chapter starts',  # bf_help.py:118
    's8e142d4f12': 'Where each chapter begins: on a new page, on the next right-hand page, or straight after the chapter before.',  # bf_help.py:119
    's1e97563e7b': '“New page”: every chapter starts on a fresh page. “Right-hand page”: every chapter starts on a recto; when the chapter before ends on a recto, BookForge leaves the next page blank (the printing notes list these pages). “Continuous”: a chapter follows the one before on the same page, after a gap (on a new page when little room is left); parts still start on a new page.',  # bf_help.py:121
    's2add3a2c3d': 'Page Design → Chapter styling → Each chapter starts on',  # bf_help.py:125
    'sbac7135f0f': 'Signatures of the sizes you type, in order: 4, 4, 6, 6 makes signatures of 4, 4, 6 and 6 sheets.',  # bf_help.py:128
    's509f8eee80': 'BookForge uses only as many as the book needs, and when the list runs out it uses the last size again. Type whole numbers from 1 to 200, separated by commas. Each signature keeps its size, so only the last one is completed with blank pages. Choose “Custom signature sizes” as the Signature format to use them.',  # bf_help.py:129
    'se7c92c3cb8': 'Print & Export → Binding & imposition → More binding options',  # bf_help.py:133
    'sfb8ce6adda': 'Explain:',  # bf_help.py:170
    's13ecc7185e': 'In BookForge:',  # bf_help.py:295
    's5881278e27': 'More about this…',  # bf_help.py:301
    'sc696d6c753': 'With 1 flyleaf: 2 blank pages before the first page and 2 after the last (you have none now).',  # bf_help.py:408
    'sb728250709': 'verso',  # bf_help.py:433
    's1e07b9ee7f': 'recto',  # bf_help.py:433
    'sc202eff87e': 'An open book: the left-hand page is a verso (even), the right-hand page a recto (odd). The line is the spine.',  # bf_help.py:439
    's495f338029': 'Single-sided: print the fronts file, put the printed stack back in the tray, then print the backs file.',  # bf_help.py:479
    's63e539ac3c': 'Two-sided: flip on the long edge (marked in gold; the printing notes say so too).',  # bf_help.py:481
    's741f7e01ca': 'Two-sided: flip on the short edge (marked in gold; the printing notes say so too).',  # bf_help.py:483
    's00570dde91': 'A chapter ends on page 3 and the next one starts: the three choices. Yours is outlined.',  # bf_help.py:513
    's305e8b69fa': 'Anywhere in BookForge',  # bf_help.py:522
    'sf81ee9ddde': 'Ctrl+1 … Ctrl+7',  # bf_help.py:522
    's8f8ab3b53d': 'Ctrl+0',  # bf_help.py:522
    's0f757404be': 'Ctrl+Tab',  # bf_help.py:522
    's88bfad9cff': 'F1',  # bf_help.py:522
    's6410089694': 'Tab / Shift+Tab',  # bf_help.py:522
    's6d8c9b124d': 'Space',  # bf_help.py:522
    's77e51c742f': 'Enter / Space',  # bf_help.py:522
    's1f7a4f9e2f': 'Esc',  # bf_help.py:522
    's106ff58a7e': 'Save the project',  # bf_help.py:523
    's129c67ca46': 'Go to step 1 to 7',  # bf_help.py:524
    's9209a0fb87': 'Go to Home: your book at a glance',  # bf_help.py:525
    'se12d23848b': 'Go to the next step',  # bf_help.py:526
    's678e415b40': 'Explain the setting that has the keyboard focus (or open Help)',  # bf_help.py:526
    's126f625b8f': 'Move to the next / previous control',  # bf_help.py:528
    'scf6c544e27': 'Press the focused button, or tick or untick the focused box',  # bf_help.py:529
    'se82b87d074': 'Open the explanation of the focused “?”',  # bf_help.py:530
    'sd15459fe52': 'Close an explanation, the walkthrough or the Help window',  # bf_help.py:531
    's573f53d2d8': 'Preview window',  # bf_help.py:532
    's5567951562': '← → / Page Up, Page Down',  # bf_help.py:532
    's9ae05641bc': 'Home / End',  # bf_help.py:532
    'sf29c5e5705': 'The page before / after (two pages side by side: the two before / after)',  # bf_help.py:532
    'sce726a0a84': 'The first / the last page',  # bf_help.py:534
    'sae7ab6946b': 'Ctrl + mouse wheel',  # bf_help.py:535
    's894d49afa3': 'Zoom: Fit page, Fit width, Actual size',  # bf_help.py:535
    's0d09644b68': 'Close the preview',  # bf_help.py:536
    's24ece7032c': 'Ctrl+Z / Ctrl+Y',  # bf_help.py:537
    's2b5caf86df': 'Ctrl+D',  # bf_help.py:537
    's03e64f6057': 'Move the chosen item by 1 pt (with Shift: 10 pt)',  # bf_help.py:537
    's41e647e508': 'Undo / redo',  # bf_help.py:538
    's1183c2af86': 'Duplicate the chosen item',  # bf_help.py:538
    'sa6b7033bae': 'Delete the chosen item',  # bf_help.py:539
    'sb5f5d1cbec': 'Dragging',  # bf_help.py:540
    'sbcebe0d547': "Items snap to the page's middle, margins and edges and to each other; a coloured line shows which",  # bf_help.py:540
    's04f7e4213a': 'Help window',  # bf_help.py:542
    's6ffd5a83c5': 'Ctrl+F',  # bf_help.py:542
    's2b9eceb7a8': 'Enter',  # bf_help.py:542
    'sb3b61d96d1': 'Go to the search box',  # bf_help.py:542
    'sb089a3c4d1': 'In the search box: the next match',  # bf_help.py:542
    'sa8e5ebd7e1': 'Ctrl+B / Ctrl+I / Ctrl+U',  # bf_help.py:543
    's12cc987591': 'Ctrl+F / Ctrl+H',  # bf_help.py:543
    's343625ed8c': 'Bold / italic / underline',  # bf_help.py:544
    's110c1d41a3': 'F2 / Enter',  # bf_help.py:546
    's7603c50f0a': 'Rename the selected chapter',  # bf_help.py:546
    'sb9c4641d27': 'F2 / F3',  # bf_help.py:547
    's2092816038': 'Alt+↑ / Alt+↓',  # bf_help.py:547
    's1b2e17316a': 'Alt+→ / Alt+←',  # bf_help.py:547
    's3202aeab56': 'Insert / Delete',  # bf_help.py:547
    'sb5293e607f': 'Rename the entry / type its page number',  # bf_help.py:548
    'sa5c37baab0': 'Show or hide the entry',  # bf_help.py:548
    's2979430306': 'Move the entry up / down',  # bf_help.py:549
    's4a8f558803': 'Add / remove an entry',  # bf_help.py:550
    's84ddc24d8e': 'Adjust page placement',  # bf_help.py:551
    'sbb1f0bca20': 'Move the selected page by 1 pt (with Shift: 10 pt)',  # bf_help.py:551
    's76e7a3a3f9': 'Getting started',  # bf_help.py:571
    's9add68c501': 'Reading scanned PDFs (OCR)',  # bf_help.py:573
    's815a428ef8': 'Cover paper and spine width',  # bf_help.py:580
    'se709e76ff5': 'Presets',  # bf_help.py:581
    's067ec17abb': 'Guided or Advanced',  # bf_help.py:583
    's1faf749a82': 'Preview and progress',  # bf_help.py:584
    's0a86ff9a34': 'Text kept word for word',  # bf_help.py:585
    's31c2b9e9d8': 'Perfect binding',  # bf_help.py:587
    'sf0d8985fac': 'The Experimental layout',  # bf_help.py:589
    's0a259d4dd2': 'Page designs, Single pages and Book flow',  # bf_help.py:590
    's4cf1b54b00': 'Tips',  # bf_help.py:592
    's18379289df': 'How to use BookForge, bookbinding terms explained, and keyboard shortcuts. Press F1 on a setting to see what it means.',  # bf_help.py:646
    'sd192d8a260': 'Search help',  # bf_help.py:665
    'sc0b54ee58b': 'No help found.',  # bf_help.py:670
    'sdd3a04203c': 'How to use BookForge',  # bf_help.py:716
    's5e3effe273': 'Bookbinding terms',  # bf_help.py:719
    's4bab2d8fe1': 'More',  # bf_help.py:722
    's9a4930f107': 'Try another word, or clear the search box to see every topic.',  # bf_help.py:815
    'sf1c12b472f': 'Go to this step',  # bf_help.py:833
    'sec0d8eecc3': 'Related terms:',  # bf_help.py:864
    'se9046a2ed1': 'Start again from the beginning',  # bf_help.py:883
    'sf9223d7851': "A short, optional tour of the eight things you do to make your first book: import a file, check the book's details, choose the front and back pages, check the chapters, choose the page size and typography, preview, choose how to print, and generate the files. It explains each step and shows you where things are; it never changes a setting by itself. You can leave it at any time and carry on later from where you stopped.",  # bf_help.py:946
    's09e65ea3b8': 'Inside (recommended)',  # bf_impose.py:FOLD_SIDES
    'sd7031f3a11': 'Both sides',  # bf_impose.py:FOLD_SIDES
    'sb85c9c7ac2': 'Small book: 6 per side (3-folio signature)',  # bf_impose.py:LAYOUT_NAMES
    's0583142a62': 'Petite: 16 per side (4-folio signatures x 2)',  # bf_impose.py:LAYOUT_NAMES
    's67703b8fc1': 'Single-sheet zine: 8 pages, one side',  # bf_impose.py:LAYOUT_NAMES
    's162e030894': 'Small: 18 per side (3-folio strips x 3)',  # bf_impose.py:LAYOUT_NAMES
    'se81511aef2': 'Little: 20 per side (3/3/4-folio signatures)',  # bf_impose.py:LAYOUT_NAMES
    'secff6f294d': 'Tiny: 32 per side (4-folio strips x 4)',  # bf_impose.py:LAYOUT_NAMES
    's19925bb08d': 'Mini: 60 per side (folio strips x 6)',  # bf_impose.py:LAYOUT_NAMES
    's569dc4660d': 'Snug against binding edge',  # bf_impose.py:POSITIONS
    's52e0f7f6c6': 'Keep proportional',  # bf_impose.py:SCALINGS
    's5f452b7b28': 'Stretch to fit',  # bf_impose.py:SCALINGS
    's983bb44096': 'Original size',  # bf_impose.py:SCALINGS
    's86304cad4f': 'Center of every folio',  # bf_impose.py:SEWING_WHERE
    's81201019a5': 'Only on the spine (outside)',  # bf_impose.py:SEWING_WHERE
    's95c178f2ea': 'Only in the center of each signature',  # bf_impose.py:SEWING_WHERE
    's4c9bc2d7a4': 'Spine and center of each signature',  # bf_impose.py:SEWING_WHERE
    's9f9da8e7c7': 'Tabloid / 11x17',  # bf_impose.py:SHEETS
    's03b95c649a': 'Half Letter',  # bf_impose.py:SHEETS
    's75988eafbc': 'Executive',  # bf_impose.py:SHEETS
    's842f4ac15c': 'A3',  # bf_impose.py:SHEETS
    's65487dce04': 'A6',  # bf_impose.py:SHEETS
    'sc6400eaec1': 'B4',  # bf_impose.py:SHEETS
    's6952d23be8': 'B5',  # bf_impose.py:SHEETS
    's50f978bd96': 'JIS B4',  # bf_impose.py:SHEETS
    's6b4dea7f29': 'JIS B5',  # bf_impose.py:SHEETS
    's06a6587ac7': 'Postcard',  # bf_impose.py:SHEETS
    'sc824331877': 'Ledger (17 x 11)',  # bf_impose.py:SHEETS
    'sd22adc31c0': 'US Foolscap (8.5 x 13)',  # bf_impose.py:SHEETS
    'scfa6b28740': 'Foolscap (9 x 13)',  # bf_impose.py:SHEETS
    's72d3fa9a90': 'ANSI C (17 x 22)',  # bf_impose.py:SHEETS
    's55c0fee8e1': 'ANSI D (22 x 34)',  # bf_impose.py:SHEETS
    'sbfaf20b76d': 'ANSI E (34 x 44)',  # bf_impose.py:SHEETS
    'sae9d487679': 'Super B / A3+ (13 x 19)',  # bf_impose.py:SHEETS
    's407e809d75': 'SRA3',  # bf_impose.py:SHEETS
    's6576b79a7c': 'SRA4',  # bf_impose.py:SHEETS
    'sb8c4ed3203': 'A0',  # bf_impose.py:SHEETS
    's1ffd4ba3eb': 'A1',  # bf_impose.py:SHEETS
    'sb62a4d0e1f': 'A2',  # bf_impose.py:SHEETS
    'sb33edd8ff2': 'A7',  # bf_impose.py:SHEETS
    's099e1f1eb4': 'A8',  # bf_impose.py:SHEETS
    'sb598e0c328': 'A9',  # bf_impose.py:SHEETS
    's6e39d6b2c0': 'A10',  # bf_impose.py:SHEETS
    'sca874deaab': 'B0',  # bf_impose.py:SHEETS
    'sef48c8d0df': 'B1',  # bf_impose.py:SHEETS
    'sd7d321cd8f': 'B2',  # bf_impose.py:SHEETS
    's2a728b64dd': 'B3',  # bf_impose.py:SHEETS
    's47c92ee1c4': 'B6',  # bf_impose.py:SHEETS
    's20cf11aa74': 'B7',  # bf_impose.py:SHEETS
    's32526d1d6e': 'B8',  # bf_impose.py:SHEETS
    's74a7976468': 'B9',  # bf_impose.py:SHEETS
    'sadd4127aa3': 'B10',  # bf_impose.py:SHEETS
    'sa6f70efaf2': 'JIS B0',  # bf_impose.py:SHEETS
    'sb839a4709d': 'JIS B1',  # bf_impose.py:SHEETS
    'sa299653a6d': 'JIS B2',  # bf_impose.py:SHEETS
    'se4341024fa': 'JIS B3',  # bf_impose.py:SHEETS
    's525df4e70d': 'JIS B6',  # bf_impose.py:SHEETS
    's34d73409c5': 'JIS B7',  # bf_impose.py:SHEETS
    'sc9cc97a2f4': 'JIS B8',  # bf_impose.py:SHEETS
    'sfe3c938825': 'JIS B9',  # bf_impose.py:SHEETS
    's5a4e46fc4a': 'JIS B10',  # bf_impose.py:SHEETS
    'sde337476d6': 'Arch A',  # bf_impose.py:SHEETS
    'sda974ed899': 'Arch B',  # bf_impose.py:SHEETS
    's5aa52fdac3': 'Arch C',  # bf_impose.py:SHEETS
    's4f75117b78': 'Arch D',  # bf_impose.py:SHEETS
    's437b3bd756': 'Arch E',  # bf_impose.py:SHEETS
    's9cfee0b01e': 'Arch E1 (30 x 42)',  # bf_impose.py:SHEETS
    'se14aaae1ae': 'ID-1',  # bf_impose.py:SHEETS
    's274167e17d': 'ID-2',  # bf_impose.py:SHEETS
    's1fb7b2df9e': 'ID-3',  # bf_impose.py:SHEETS
    's1e91c7da35': 'Crown Quarto',  # bf_impose.py:SHEETS
    's31a6d4ed72': 'Large Crown Quarto',  # bf_impose.py:SHEETS
    's3f5aaff0ab': 'Demy Quarto',  # bf_impose.py:SHEETS
    's054c9e3854': 'Royal Quarto',  # bf_impose.py:SHEETS
    'sd905eadf42': 'Crown Octavo',  # bf_impose.py:SHEETS
    's729dfd6887': 'Large Crown Octavo / Penguin Large Paperback',  # bf_impose.py:SHEETS
    'sf91bce441f': 'Demy Octavo',  # bf_impose.py:SHEETS
    'sf736db3154': 'Royal Octavo',  # bf_impose.py:SHEETS
    'sdce0504256': 'Small Paperback',  # bf_impose.py:SHEETS
    'sf014873329': 'Penguin Small Paperback',  # bf_impose.py:SHEETS
    's2fb62d225d': 'No rotation',  # bf_impose.py:SOURCE_ROT
    's36a35ce1b9': 'Rotate 90° clockwise',  # bf_impose.py:SOURCE_ROT
    'scaec8460a9': 'Rotate 90° counter-clockwise',  # bf_impose.py:SOURCE_ROT
    'sbf8c75e734': 'Odd 90° clockwise, even counter-clockwise (bound at bottom)',  # bf_impose.py:SOURCE_ROT
    's85cf64b7e0': 'Odd 90° counter-clockwise, even clockwise (bound at top)',  # bf_impose.py:SOURCE_ROT
    's79a0469d56': 'Inches',  # bf_impose.py:UNIT_CHOICES
    's72e8317d35': 'Millimeters',  # bf_impose.py:UNIT_CHOICES
    'sd54cd01fe6': 'Centimeters',  # bf_impose.py:UNIT_CHOICES
    's4b2a6a3149': 'Points',  # bf_impose.py:UNIT_CHOICES
    's45766b4856': 'inches',  # bf_impose.py:UNIT_WORDS
    's819f41f058': 'points',  # bf_impose.py:UNIT_WORDS
    's183e6c7a89': 'type a number',  # bf_impose.py:185
    's8b8e92ced3': 'the size must be an ordinary number',  # bf_impose.py:191
    's1e992f6dcb': 'Type the number of sheets in each signature, in order, separated by commas (for example 4, 4, 6, 6).',  # bf_impose.py:245
    's77287acde3': 'Fold every sheet on its own: lay it with the side that printed FIRST facing UP (page numbers the right way up), then fold 1: bring the LEFT edge over to the RIGHT edge.',  # bf_impose.py:435
    's6bd55f65bd': 'Fold every sheet on its own: lay it with the side that printed FIRST facing UP (page numbers the right way up), then fold 1: bring the TOP edge down to the BOTTOM edge; fold 2: bring the LEFT edge over to the RIGHT edge.',  # bf_impose.py:438
    'se93e766eae': 'Fold every sheet on its own: lay it with the side that printed FIRST facing UP (page numbers the right way up), then fold 1: bring the RIGHT edge over to the LEFT edge; fold 2: bring the TOP edge down to the BOTTOM edge; fold 3: bring the LEFT edge over to the RIGHT edge.',  # bf_impose.py:442
    'sffee15f698': 'Fold every sheet on its own: lay it with the side that printed FIRST facing UP (page numbers the right way up), then fold 1: bring the TOP edge down to the BOTTOM edge; fold 2: bring the LEFT edge over to the RIGHT edge; fold 3: bring the TOP edge down to the BOTTOM edge; fold 4: bring the LEFT edge over to the RIGHT edge.',  # bf_impose.py:446
    's73e426cad8': "Then nest the folded sheets of each signature. Each signature's innermost sheet prints first: put sheet 1 into the centre of sheet 2, those two into the centre of sheet 3, and so on, so the signature's last sheet is on the outside.",  # bf_impose.py:451
    's92e5063b31': "Each folded sheet is its own signature: stack them in printed order (don't nest them).",  # bf_impose.py:455
    's39d988fbc9': 'Crease each fold firmly; the folded edges at the top and outside are cut open after binding.',  # bf_impose.py:457
    'se431b2edb9': 'One sheet, printed on one side only: the classic no-cut 8-page zine. Fold in half both ways, cut the centre slit, and fold up. Pages after 8 are left out.',  # bf_impose.py:494
    'se324276640': 'Cut along the cut line (or just trim the top), then fold up along the dotted lines.',  # bf_impose.py:494
    's2cba5cfac4': 'Cut the vertical centre line (and the horizontal lines if you like), then fold up each folio signature.',  # bf_impose.py:494
    's1f282eba1b': 'Cut along the cut lines. Fold up the two 3-folio signatures, then the 4-folio one.',  # bf_impose.py:494
    'scbe0efd240': "Landscape layout: print flipped on the SHORT edge. Cut out the rows, fold each row's folios in a zig-zag (two pages per face), then fold the centre so matching page numbers meet.",  # bf_impose.py:494
    's24e7859daf': "Landscape layout: print flipped on the SHORT edge. Cut out the rows, fold each row's folios in a zig-zag, then fold the centre so matching page numbers meet.",  # bf_impose.py:494
    's68855d48d7': 'Landscape layout: print flipped on the SHORT edge. Cut out the rows, zig-zag fold the folios, then make the first 2 folios one signature and the last 3 another.',  # bf_impose.py:494
    's655c902e2f': 'Guillotine marks: clearance from the ink',  # bf_impose.py:666
    's08e44f713d': 'Guillotine marks: no page has any ink, so there is nothing to measure; no guillotine marks were drawn.',  # bf_impose.py:846
    's94a30de004': 'Fore-edge margin',  # bf_impose.py:914
    's07d85f78de': 'Binding margin',  # bf_impose.py:914
    'sdeaf7a2b89': 'Offset toward the fore-edge',  # bf_impose.py:916
    'sf4f655121d': 'Offset toward the top',  # bf_impose.py:916
    's4a53ab4670': ' To fix it, choose Keep proportional or Stretch to fit (Original size never shrinks pages) or make the offsets smaller.',  # bf_impose.py:1146
    's8af0aa60c1': ' To fix it, choose Keep proportional or Stretch to fit (Original size never shrinks pages).',  # bf_impose.py:1149
    's65b66e26cd': ' To fix it, make the offsets smaller.',  # bf_impose.py:1151
    's4c224ecee6': ' Use a larger paper size.',  # bf_impose.py:1155
    'sf47d34e616': 'There are no pages to arrange.',  # bf_impose.py:1172
    'sc91c3416fa': "The page range doesn't include any pages.",  # bf_impose.py:1176
    'sb3f77c5b79': 'Guillotine marks and the fore-edge cut marks are for the folded layouts (folio, quarto, octavo, sextodecimo); the small layouts have their own cut lines (Cut lines / crop marks).',  # bf_impose.py:1327
    's48decd8d0e': 'Measuring the ink of the pages for the guillotine marks...',  # bf_impose.py:1332
    'sa587249c76': "Fore-edge cut marks: where a page's head or tail reaches a fold or the paper edge there is nothing to cut, so no mark was drawn there (it would lie on the fold line or the paper edge).",  # bf_impose.py:1431
    's3117aa3171': 'Folded sheets in a stack, glued along the spine',  # bf_kit.py:15
    's64ceaaff27': 'Small bundles of sheets, folded and sewn through the fold',  # bf_kit.py:16
    's42475be34d': 'Stapled booklet',  # bf_kit.py:17
    'sc33b38fcf2': 'All the sheets in one bundle, stapled in the middle',  # bf_kit.py:17
    's92236d98bc': 'Print shop',  # bf_kit.py:18
    'sa413402386': 'Pages in order and a cover: they bind it for you',  # bf_kit.py:18
    's9661f76083': 'Send it to the print shop',  # bf_kit.py:180
    's53fa221108': 'Give them the print PDF and the cover PDF. Ask them to print at actual size (100%), without “fit to page”.',  # bf_kit.py:181
    's10ca7c24c5': "Ask for one printed copy first, and look at the inside margin, the page numbers and the cover's spine.",  # bf_kit.py:182
    'se4af251314': 'Print the fronts file, put the stack back in the printer, then print the backs file.',  # bf_kit.py:184
    'sb378e2c778': 'Print on both sides of the paper.',  # bf_kit.py:185
    's80704c19e5': '1. Print the sheets',  # bf_kit.py:186
    'sa77f3955df': 'This book is {0} sheets of paper.',  # bf_kit.py:187
    's44b141fc53': 'Choose actual size (100%), not “fit to page”.',  # bf_kit.py:188
    'sef1b8c8f13': 'Print the first two sheets, fold them and check that the pages follow each other before you print the rest.',  # bf_kit.py:189
    'sf3aa0e66fb': '2. Fold every sheet',  # bf_kit.py:193
    'sae96cce6a2': 'Fold each sheet in half, one at a time.',  # bf_kit.py:193
    's022a4e653e': 'Press the fold flat with a ruler or a bone folder.',  # bf_kit.py:194
    's0cc5edaf50': '3. Stack them in order',  # bf_kit.py:195
    's113b57e7fe': 'Put the folded sheets on top of each other, first pages on top, all the folds on the same side.',  # bf_kit.py:196
    'sd09518f7c0': 'Tap the folds on the table until they are level.',  # bf_kit.py:197
    's5a34f03bde': '4. Clamp the stack',  # bf_kit.py:198
    's4561ac17ac': 'Hold the stack between two boards or heavy books, with the folds just showing.',  # bf_kit.py:199
    'sfe081f2685': 'Rough up the folds with sandpaper so the glue can grip.',  # bf_kit.py:200
    's6dd6521c48': '5. Glue the spine',  # bf_kit.py:201
    's7a21ae6ad3': 'Brush on a thin coat of flexible PVA glue, let it dry, then do it twice more.',  # bf_kit.py:202
    's50bb830a03': 'Leave it clamped until it is dry: overnight is best.',  # bf_kit.py:203
    'se0d7821e6c': '2. Put the sheets together',  # bf_kit.py:206
    's968962f381': 'Stack the sheets flat and in order, the first sheet on the outside.',  # bf_kit.py:207
    's902587d129': '3. Fold the stack in half',  # bf_kit.py:208
    'sba31698d2e': 'Fold the whole stack once.',  # bf_kit.py:208
    'saeff2d629f': '4. Staple the fold',  # bf_kit.py:210
    'sdd06a51e85': 'Open the booklet flat, face down, and staple twice through the fold from the outside (a long stapler), or sew it through three holes.',  # bf_kit.py:211
    'sbbfc576cea': '2. Fold the signatures',  # bf_kit.py:216
    's079dba86eb': 'This book has {0} signatures (bundles) of {1} sheets each.',  # bf_kit.py:217
    's063556f6b1': 'This book has {0} signatures (bundles) of these sizes: {1} sheets.',  # bf_kit.py:218
    's6b5d3ce37a': 'Fold each signature in half.',  # bf_kit.py:219
    's7004f9fda9': '3. Punch and sew',  # bf_kit.py:220
    's17f86da41f': 'Open a signature in the middle and punch the holes through the fold, at the same places in each one.',  # bf_kit.py:221
    's2bc6a4646a': 'Sew the signatures to each other through the holes, in order, pulling the thread snug.',  # bf_kit.py:222
    'scf182098ee': 'Tie off with a kettle stitch at the top and the bottom.',  # bf_kit.py:223
    's9f1ed53051': '4. Glue the spine',  # bf_kit.py:224
    'sbbb08132f5': 'Press the sewn book, brush a thin coat of PVA glue on the spine, and let it dry overnight.',  # bf_kit.py:225
    's37370a1ecc': 'Print the cover PDF at actual size (100%) on thicker paper and fold it at the two spine lines.',  # bf_kit.py:228
    'scdc5daf1d7': 'Its spine is {0} inches wide ({1} mm). Measure your finished book first: if it is thicker or thinner, type the real width in Print & Export, Book cover, and make the cover again.',  # bf_kit.py:230
    'sdad75670ca': 'Glue the spine of the book into the cover and press it until it is dry.',  # bf_kit.py:233
    's9fe42dd69d': '{0}. Put on the cover',  # bf_kit.py:234
    's335af9121c': '{0}. Trim the edges',  # bf_kit.py:237
    'se9e565d56f': 'Cut the open edges straight with a sharp knife and a steel ruler, or ask a print shop to do it: many cut a book for a small price.',  # bf_kit.py:238
    'sfe24fb85ff': 'Never cut the spine side.',  # bf_kit.py:239
    's68b0ee2ea4': 'How to fold and bind it',  # bf_kit.py:253
    's49cd50249e': 'Collect at the end of the book',  # bf_matter.py:AN_COLLECT
    'sf8f52a994b': 'Extra front page',  # bf_matter.py:SECTIONS
    's1ece8a7187': 'Work Info',  # bf_matter.py:SECTIONS
    'sf8225ed718': "Author's notes (whole work)",  # bf_matter.py:SECTIONS
    's70440046a3': 'Notes',  # bf_matter.py:SECTIONS
    's3d3cd2ed25': 'End pages (afterword, notes...)',  # bf_matter.py:SECTIONS
    'sd6edf9de5e': 'Back-cover blurb',  # bf_matter.py:SECTIONS
    's04aac4c041': 'Collect',  # bf_matter.py:63
    'sad18d8571f': 'Windows: install Tesseract with the installer from the UB Mannheim page (github.com/UB-Mannheim/tesseract/wiki), keeping the suggested folder (C:\\Program Files\\Tesseract-OCR); under "Additional language data" tick the languages of your books.',  # bf_ocr.py:42
    'sd6618e4642': 'Mac: with Homebrew (brew.sh), type in Terminal: brew install tesseract tesseract-lang',  # bf_ocr.py:45
    's3c6f7edc19': 'Linux: install the tesseract-ocr package and the data for your languages, e.g. sudo apt install tesseract-ocr tesseract-ocr-spa (Debian, Ubuntu) or sudo dnf install tesseract tesseract-langpack-spa (Fedora).',  # bf_ocr.py:46
    's7290b472b1': 'After their paragraph',  # bf_pdf.py:FN_PLACES
    'sd32cdaadf9': 'English (UK)',  # bf_pdf.py:HYPH_LANGS
    's44389f6a46': 'French',  # bf_pdf.py:HYPH_LANGS
    'sda91388c72': 'German',  # bf_pdf.py:HYPH_LANGS
    's8df7f1b361': 'Spanish',  # bf_pdf.py:HYPH_LANGS
    's485b57adcc': 'Italian',  # bf_pdf.py:HYPH_LANGS
    'sf3f91e1ec3': 'Portuguese (Brazil)',  # bf_pdf.py:HYPH_LANGS
    's0210d3ef06': 'Portuguese (Portugal)',  # bf_pdf.py:HYPH_LANGS
    's334a85f1b1': 'Dutch',  # bf_pdf.py:HYPH_LANGS
    's04a422d38c': 'Swedish',  # bf_pdf.py:HYPH_LANGS
    's9f9f264815': 'Danish',  # bf_pdf.py:HYPH_LANGS
    's79b723002f': 'Norwegian',  # bf_pdf.py:HYPH_LANGS
    's57eef27b16': 'Finnish',  # bf_pdf.py:HYPH_LANGS
    'sd011986407': 'Polish',  # bf_pdf.py:HYPH_LANGS
    'seea467c6cf': 'Czech',  # bf_pdf.py:HYPH_LANGS
    's80cb96f852': 'Hungarian',  # bf_pdf.py:HYPH_LANGS
    's74ad93cbeb': 'Russian',  # bf_pdf.py:HYPH_LANGS
    's5154510587': 'Ukrainian',  # bf_pdf.py:HYPH_LANGS
    's59d5f5b13f': 'Greek',  # bf_pdf.py:HYPH_LANGS
    's9bde795b72': 'Latin',  # bf_pdf.py:HYPH_LANGS
    'sdbdcb0fe98': 'After the title',  # bf_pdf.py:TOC_NUM_POS
    's47236a5059': 'Same as the entries',  # bf_pdf.py:TOC_SAME_ENTRIES
    'sbb1f0e483c': 'Automatic (avoid a nearly empty last page)',  # bf_pdf.py:TOC_SPACING
    's45e118d056': 'Normal',  # bf_pdf.py:TOC_SPACING
    's1df39aa58a': 'Compact',  # bf_pdf.py:TOC_SPACING
    'scf39a82853': 'Emoji: no colour emoji font was found on this computer, so emoji are drawn from fonts in one colour (joined emoji as their parts).',  # bf_pdf.py:328
    's646d319860': 'a picture or a table',  # bf_pdf.py:2143
    's39703d4b27': 'less space between entries',  # bf_pdf.py:3021
    'sd229498756': 'less space under the heading',  # bf_pdf.py:3027
    's9b83516032': 'it fits as it is',  # bf_pdf.py:3028
    's47ac7d2577': 'so it will keep its normal look over more than one page',  # bf_pdf.py:3035
    's701b1c508f': 'so it keeps its normal look over more than one page',  # bf_pdf.py:3039
    'se8600ce644': "The front cover picture couldn't be used inside the book.",  # bf_pdf.py:3579
    's2a06b450a1': "Title page: designed - the bookplate (“On title page”) isn't printed on it. Put its words in the design, or choose “Separate page” for the bookplate.",  # bf_pdf.py:3594
    'sd0c2c33dce': "Contents: spacing tightened so the last entry doesn't sit alone on a page.",  # bf_pdf.py:3778
    'sb82b76ae79': 'The custom page-number position is inside the text area, so the numbers would print over the text. Move it into a margin, or choose how the text meets it under “When the number is inside the text area” (Page Design step, Page numbers & headers): it goes through the number, or flows around it.',  # bf_pdf.py:4231
    's541a980ac0': 'Page numbers: the custom position is inside the text area, so the numbers print over the text there (you allowed it; the text is not moved out of their way).',  # bf_pdf.py:4236
    's48b57cfbf0': 'Page numbers: some numbers are wider than the outside margin, so they reach into the text or the page edge (make the outside margin bigger or choose another position).',  # bf_pdf.py:4472
    's73b6fc3170': 'Typesetting pages (this can take a while for long books)...',  # bf_pdf.py:4719
    's3d3e60395f': 'Chapter title pages: chapters run on in Continuous mode, so they have no title page of their own - their headings are automatic.',  # bf_pdf.py:4729
    'sed06c834fd': "Page numbers: pictures, tables, drop capitals and other parts that aren't running text never go beside a number; where one came next to it, it went below the number and the space beside it stayed empty.",  # bf_pdf.py:4747
    'se6f2b9e86c': 'Page numbers: the pages without a number (chapter openings, the title page) kept changing while the text was flowed around the numbers, so every page that can have a number keeps room for it.',  # bf_pdf.py:4758
    'sf4acb9e81e': "Links longer than a line are broken at the end of each line (their paragraphs aren't hyphenated), so they stay on the page.",  # bf_pdf.py:4785
    'se8c2dc0bc5': ' + your word list',  # bf_pdf.py:4792
    's5bbb840954': 'This PDF is password-protected. Open it in a PDF reader, save a copy without the password, and use that copy.',  # bf_pdfin.py:85
    's8dbd905af8': "This PDF is encrypted in a way BookForge can't open. Save a copy without protection from a PDF reader and use that.",  # bf_pdfin.py:133
    's94c65d3012': 'This PDF has no pages.',  # bf_pdfin.py:141
    's9e1b680487': 'This PDF looks like scanned pictures of pages, and OCR found no words on them. Choose “Keep the pages as they are” to print it as it is.',  # bf_pdfin.py:1038
    's571ecc9ca2': 'This PDF looks like scanned pictures of pages, so there is no text in it to edit. Choose “Keep the pages as they are” to print it as it is, or tick “Recognize text in scanned pages (OCR)” on the Import Book step: Tesseract is installed on this computer and can read the words of the pages.',  # bf_pdfin.py:1041
    's0d64f25acb': "Pictures: a glued spine hides a strip in the middle of a picture across two pages. If yours does, open the picture's settings and leave room at the fold.",  # bf_picflow.py:669
    'sfb75fc8e2e': "WARNING: a picture couldn't be placed on its page and was left out. Give it another place in its settings (Book Editor).",  # bf_picflow.py:677
    's1c68475b93': 'Fill the panel (edges may be trimmed)',  # bf_pictures.py:COVER_FITS
    'sd22d4d39bc': 'Fit inside the panel (whole picture shows)',  # bf_pictures.py:COVER_FITS
    's2cd0abe2db': 'In the text',  # bf_pictures.py:PLACES
    'sd0f458fa01': 'On a page of its own',  # bf_pictures.py:PLACES
    's4707a5b719': 'Full page, edge to edge',  # bf_pictures.py:PLACES
    's2b9bf82923': 'Text beside it',  # bf_pictures.py:TYPES
    's590d90cebd': 'Text round its shape',  # bf_pictures.py:TYPES
    's11cf2963ea': 'Half page',  # bf_pictures.py:TYPES
    's073dd5ba91': 'Across two pages',  # bf_pictures.py:TYPES
    's86038d9f0e': 'Top of the chapter',  # bf_pictures.py:TYPES
    's978e357321': 'Full page before the chapter',  # bf_pictures.py:TYPES
    's0b6c53c682': 'End of the chapter',  # bf_pictures.py:TYPES
    'sbb72fd1bc3': 'Small decoration',  # bf_pictures.py:TYPES
    's0d7d6e3e8d': 'Frame round every page',  # bf_pictures.py:TYPES
    'sc6b7bf0377': 'Top and bottom',  # bf_pictures.py:FADES
    's6a99a778ab': 'This picture',  # bf_pictures.py:FRAMES
    's6da105e700': 'Two lines',  # bf_pictures.py:FRAMES
    'sf1fb1395d1': 'Corners',  # bf_pictures.py:FRAMES
    'sc5aa340f7e': 'Rounded',  # bf_pictures.py:FRAMES
    's792f2764ae': 'Stepped corners',  # bf_pictures.py:FRAMES
    's889534accd': 'not a picture that can be read',  # bf_pictures.py:181
    'sa5d4ff72e7': 'PAPER AND LAYOUT',  # bf_placement.py:94
    's4115c1d34e': 'Sheet as printed',  # bf_placement.py:94
    's6f9ad2b062': 'Click a page to see its numbers.',  # bf_placement.py:108
    'sd979713d31': "Page's space (cell)",  # bf_placement.py:112
    's86f24e82f1': 'Usable after margins',  # bf_placement.py:112
    'sdaa244f7c9': 'A BLANK PAGE',  # bf_placement.py:114
    'sbac4b415b2': 'Source page',  # bf_placement.py:116
    's5b1ef4cc08': 'On the sheet',  # bf_placement.py:116
    's0b4193c5fc': 'Scaling',  # bf_placement.py:116
    'sc47fa6f876': 'Rotated',  # bf_placement.py:116
    's0df59f4b21': 'Yes (180°, upside down)',  # bf_placement.py:119
    's816c52fd2b': 'No',  # bf_placement.py:119
    's25b9e396e5': "Page scaling, position, margins and offsets don't apply to small layouts.",  # bf_placement.py:121
    'sa631fd8456': 'Yes, 90° counter-clockwise',  # bf_placement.py:123
    's3301000dd5': 'Yes, 180° (upside down)',  # bf_placement.py:123
    'se40d99c720': 'Yes, 90° clockwise',  # bf_placement.py:123
    's8a31762c19': 'Spine side',  # bf_placement.py:125
    's695d21677e': 'Head (top) of the space',  # bf_placement.py:125
    's2a7fc8330b': 'Scaling mode',  # bf_placement.py:125
    's421a87848a': 'Scale (across × down)',  # bf_placement.py:125
    'sd01f8dc1fa': 'Margins',  # bf_placement.py:125
    's20daff2f32': 'Offsets',  # bf_placement.py:125
    'sc368323ff0': 'White space: spine',  # bf_placement.py:125
    's3f2c939f3a': 'White space: top',  # bf_placement.py:125
    'sa0333ce526': 'White space: fore-edge',  # bf_placement.py:125
    's13f0a1d738': 'White space: bottom',  # bf_placement.py:125
    'sa8cf1b772c': 'left of the page',  # bf_placement.py:125
    's1ed43e9bc5': 'right of the page',  # bf_placement.py:125
    's7c0a25c06e': 'up',  # bf_placement.py:126
    'sa00f0ede8e': 'down (the page is upside down on the sheet)',  # bf_placement.py:126
    'sed5e7bb625': 'The page fits inside its margins.',  # bf_placement.py:150
    'sb2fa051c3b': '◀  Previous side',  # bf_placement.py:183
    'sffff8488fd': 'Next side  ▶',  # bf_placement.py:185
    'sea1cd9ec27': 'Reset offsets',  # bf_placement.py:238
    's705e381c31': 'Refresh pages',  # bf_placement.py:239
    'sc78dba9b70': 'Offsets move every page: positive = toward the fore-edge / toward the top, negative = toward the spine / toward the bottom. Drag a page, or click it and use the arrow keys (Shift = 10 pt).',  # bf_placement.py:242
    's3a3ad554fa': 'All sizes and positions are in points (72 pt = 1 inch). The sheet is drawn to scale; shaded strips are the margins, the red line is the spine (the fold).',  # bf_placement.py:262
    's3d3519f2b4': 'No source yet: the pages are shown as plain pages of the chosen size.',  # bf_placement.py:440
    'sec4bb3ffd5': 'Setting the pages…',  # bf_placement.py:444
    's540ea7ae71': 'BookForge placement ',  # bf_placement.py:456
    'sdfd6503c55': 'Nothing to show yet.',  # bf_placement.py:541
    'saf2c7b4ca0': 'top',  # bf_placement.py:582
    's33a52607e3': "“Imposed PDF for binding” isn't ticked on the Print & Export step, so no printing sheets are made. Tick it to print the pages like this.",  # bf_placement.py:628
    's3546d0bed0': 'The pages are being set with your current settings; until then they are shown as plain pages of the finished size.',  # bf_placement.py:631
    's88e2eccd9a': 'Showing plain pages of the finished size (numbered).',  # bf_placement.py:633
    'sb11d66097b': 'Import Book',  # bf_theme.py:41
    's2d48a64544': 'Customize colours',  # bf_ui_colors.py:33
    's2eb7ff01de': 'Choose your own colour for each part of BookForge. Every change shows at once in the whole window; the picture on the right shows which parts the colour you are changing affects.',  # bf_ui_colors.py:128
    's2e586f3439': 'Colours based on:',  # bf_ui_colors.py:134
    'sae1ef01432': 'Dark',  # bf_ui_colors.py:137
    'sa36ef8aba2': 'Light',  # bf_ui_colors.py:137
    'sed5439990b': 'In use now: Custom colours, based on Dark',  # bf_ui_colors.py:140
    's4697765f19': 'In use now: Custom colours, based on Light',  # bf_ui_colors.py:141
    's39ed87fa3f': "In use now: BookForge's own colours. A change here switches the appearance to Custom colours.",  # bf_ui_colors.py:142
    's37864163af': 'Reset to Default Colors',  # bf_ui_colors.py:159
    'sbc912adea7': 'Choose a colour',  # bf_ui_colors.py:236
    'scaeb4d7586': 'Custom colour',  # bf_ui_colors.py:255
    's887bb1c741': 'HEX',  # bf_ui_colors.py:259
    's45811d94cc': 'More colours...',  # bf_ui_colors.py:270
    'sd6a6a982a5': 'What this colour changes',  # bf_ui_colors.py:283
    'se57ee3dd9c': "(BookForge's colour)",  # bf_ui_colors.py:323
    's9ca2235430': 'Some text may be hard to read with this colour:',  # bf_ui_colors.py:333
    'sedb0489b23': 'needs',  # bf_ui_colors.py:335
    'saad3d26987': "Point at a colour (or move to it with the arrow keys) to see its HEX value. The first (★) is BookForge's own colour.",  # bf_ui_colors.py:390
    'see1c08c9ad': 'This is the colour in use.',  # bf_ui_colors.py:426
    's93b6c4b920': 'A valid colour: it is used in a moment (or press Enter).',  # bf_ui_colors.py:428
    's52161120a5': 'Type 6 characters from 0-9 and A-F, with or without #, for example #40D3BA. Nothing changes until the value is valid.',  # bf_ui_colors.py:434
    's3a0220eddd': 'The colours are used when the current job finishes.',  # bf_ui_colors.py:490
    's8be4b13a20': "Put all ten colours of the Custom set based on Dark back to BookForge's own colours?",  # bf_ui_colors.py:502
    's30e0f172e2': "Put all ten colours of the Custom set based on Light back to BookForge's own colours?",  # bf_ui_colors.py:502
    's61852524b8': 'Picture',  # bf_ui_design.py:34
    'sea96760037': 'Line',  # bf_ui_design.py:34
    's239ca5767a': 'Box',  # bf_ui_design.py:34
    's2869b8cce6': 'Contents list',  # bf_ui_design.py:35
    'sa00d30c7c7': 'Contents entry',  # bf_ui_design.py:35
    'scae0435c41': 'Top',  # bf_ui_design.py:37
    'sced02810fc': 'Middle',  # bf_ui_design.py:37
    'scce7f2f2f0': 'Bottom',  # bf_ui_design.py:37
    's7037717152': 'Fit inside the box',  # bf_ui_design.py:38
    's5ed3325ec8': 'Fill the box (cropped)',  # bf_ui_design.py:38
    'sa1c6a43891': 'Stretch to the box',  # bf_ui_design.py:39
    's4b4475f26b': 'Dots',  # bf_ui_design.py:40
    's9b4e1a4530': 'My own character',  # bf_ui_design.py:40
    's933d0ed554': 'At the right edge',  # bf_ui_design.py:41
    's78ea05dae9': 'After the words',  # bf_ui_design.py:41
    's7a5d5ab2aa': 'No numbers',  # bf_ui_design.py:41
    'se3e5b9cb54': 'Words and page number',  # bf_ui_design.py:42
    'sb0a4167fe8': 'Words only',  # bf_ui_design.py:42
    'seb53a4e31d': 'Page number only',  # bf_ui_design.py:42
    'sd9b321ea64': 'Continue on another page with this design',  # bf_ui_design.py:43
    'sac089b8516': 'Make the type smaller to fit',  # bf_ui_design.py:44
    'sfbd6c2e53d': 'Design the title page',  # bf_ui_design.py:45
    's3a1db92481': 'Lay out the title page as you like: text, pictures, lines and boxes anywhere on the page. Drag to move, drag the handles to resize, or type exact values on the right. The page shown is drawn exactly as it prints.',  # bf_ui_design.py:46
    's11f1c140dd': 'Design the contents page',  # bf_ui_design.py:49
    'sdaf82ae8b4': 'Lay out the contents page as you like: its list of entries (with their page numbers), single entries, text, pictures, lines and boxes anywhere on the page. The page numbers come from the last preview; the book always prints the right ones.',  # bf_ui_design.py:50
    'sc1c663888a': "Design the book's pages",  # bf_ui_design.py:53
    's2ae6e6cfab': "Lay out the page each chapter starts on, every odd (right-hand) page and every even (left-hand) page once: the page number anywhere, the chapter's title, words, pictures, lines and boxes. Every page of the book uses its design. The dashed box is the text area: drag its edges to change the margins. Single pages: go through the book's real pages and change any one.",  # bf_ui_design.py:54
    's0e185bbf5e': 'The text goes through it, the number on top',  # bf_ui_design.py:64
    'sb029b1948f': 'The text goes through it, the number behind the text',  # bf_ui_design.py:65
    'sa424865662': 'In front of the text',  # bf_ui_design.py:66
    's24dc765423': 'Behind the text',  # bf_ui_design.py:66
    's573653d4af': 'The title page',  # bf_ui_design.py:67
    's1b283f4ac5': 'Pages before the first chapter',  # bf_ui_design.py:67
    's329f003894': 'Pages with a placed picture',  # bf_ui_design.py:68
    's588250f2a1': 'Chapter opening pages',  # bf_ui_design.py:69
    's9e47d6e0ec': 'Inside (spine)',  # bf_ui_design.py:70
    'sb7efb76a74': 'Outside',  # bf_ui_design.py:71
    's9f264478fc': 'This page only',  # bf_ui_design.py:74
    'sc10b9cb765': 'Every page of its kind',  # bf_ui_design.py:74
    'sb2b8e102ed': 'The pages of this chapter on this side',  # bf_ui_design.py:75
    's921a7ea35a': 'All pages',  # bf_ui_design.py:76
    's76270f128c': 'Pages with their own changes',  # bf_ui_design.py:76
    's03d3fec81a': 'Pages whose change needs checking',  # bf_ui_design.py:77
    'sfefb154650': 'Pages with a flow check',  # bf_ui_design.py:77
    'sf2b44db780': 'Pages without a page number',  # bf_ui_design.py:78
    's25d9aceda5': 'Pages where a design item is on the text or a picture',  # bf_ui_design.py:78
    'se8e9ee6adb': "Your book's text goes here.",  # bf_ui_design.py:241
    'sb639ebfb69': 'Use this design for the page each chapter starts on',  # bf_ui_design.py:386
    'sc1e2e6daf4': "Use these designs for the book's odd and even pages",  # bf_ui_design.py:387
    's4f8e66b34d': 'Print this design instead of the automatic title page',  # bf_ui_design.py:388
    's52432d8dfc': 'Print this design instead of the automatic contents page',  # bf_ui_design.py:389
    'sd580a6b459': 'Add text',  # bf_ui_design.py:403
    'sb80aad8369': 'Add picture...',  # bf_ui_design.py:403
    'sa147e4e01e': 'Add line',  # bf_ui_design.py:403
    'scdcbd419dc': 'Add box',  # bf_ui_design.py:403
    's33fb05d57e': 'Add page number',  # bf_ui_design.py:406
    'seb0c23d27e': 'Single pages',  # bf_ui_design.py:410
    's0df564f2a5': 'Add contents list',  # bf_ui_design.py:415
    's943cdee4c7': 'Add one entry...',  # bf_ui_design.py:415
    's80e7e57a54': 'Save design...',  # bf_ui_design.py:440
    's0816eea681': 'Use a saved design...',  # bf_ui_design.py:441
    'se9b450d14b': 'Done',  # bf_ui_design.py:444
    'sbc177cdbf4': "The page couldn't be drawn ({0}).",  # bf_ui_design.py:695
    'sb98d07ae21': 'The box is smaller than its words, so they print smaller to fit it: make the box taller to print them at their size.',  # bf_ui_design.py:716
    's38299f045e': "This entry isn't in the contents any more (left out or removed), so it isn't printed.",  # bf_ui_design.py:719
    's66f48b59b4': "The list's type is made {0} % smaller so it fits its box.",  # bf_ui_design.py:723
    's79e953472e': 'The list continues on {0} pages with this design.',  # bf_ui_design.py:726
    'sa2ea1b6e07': 'Page numbers show after the first preview (Preview book); the book always prints the right ones.',  # bf_ui_design.py:728
    's7077a18981': "Preview the book first (Preview book): Single pages shows the book's real pages.",  # bf_ui_design.py:732
    'se09247def6': 'These pages are from the last preview: settings or the text were changed since. Update the pages to see them as they print now.',  # bf_ui_design.py:734
    's2f731a2c14': 'Nothing on this page: no page number, headers or decorations (untick it in the panel to change the page).',  # bf_ui_design.py:737
    's0d39ade5a7': 'This page has nothing of the page designs, so nothing on it can be changed here.',  # bf_ui_design.py:740
    's4cbf36a925': 'The number is inside the text area: {0}.',  # bf_ui_design.py:743
    'sba88ab2bd3': '{0} item(s) in front of the text area print over the text: choose Behind the text for them (Layer), or move them into a margin.',  # bf_ui_design.py:748
    's43436e86d7': 'Not used now: the automatic pages are printed. Tick the box below to use these designs.',  # bf_ui_design.py:751
    'sf10163ef75': 'Not used now: the automatic page is printed. Tick the box below to print this design.',  # bf_ui_design.py:751
    'sf785018939': 'Text starts here',  # bf_ui_design.py:805
    's7e55f629a4': 'Page edge',  # bf_ui_design.py:1101
    's792fe4aaaf': 'Margin',  # bf_ui_design.py:1101
    's9ea59dc48a': 'Lined up with another item',  # bf_ui_design.py:1109
    'sc9349a23b4': 'This page has nothing of the page designs, so nothing can be added to it here.',  # bf_ui_design.py:1198
    'sc8a65d3941': 'Your text',  # bf_ui_design.py:1206
    'sa7854ff2e1': 'Add picture',  # bf_ui_design.py:1210
    's6ba15becae': 'This page has its page number already (chosen now).',  # bf_ui_design.py:1278
    'sc47c98cfb2': 'Copy the odd page',  # bf_ui_design.py:1292
    's26be561531': 'Replace everything on the even page with a copy of the odd page?',  # bf_ui_design.py:1292
    'sc523928b0b': 'The page has its contents list already (chosen now).',  # bf_ui_design.py:1316
    's14ee0e3fa4': 'Add one entry',  # bf_ui_design.py:1325
    'sb83add3ea4': 'The contents has no entries.',  # bf_ui_design.py:1325
    's0cf161a38a': '(no title)',  # bf_ui_design.py:1331
    's7fb731274c': 'Start from the automatic page',  # bf_ui_design.py:1379
    'saa986bc471': "Replace everything on this page with the automatic page's lines, to change from there?",  # bf_ui_design.py:1379
    's8cfa24e8d2': 'Clear the page',  # bf_ui_design.py:1404
    's8ed267c75e': 'Take everything off this page? (Undo brings it back.)',  # bf_ui_design.py:1404
    'sda01807ca6': 'The page',  # bf_ui_design.py:1446
    's04cab7cfda': "Click something on the page to change it, or add text, a picture, a line or a box with the buttons above. The dotted line shows the book's margins. Escape (or a click beside the page) comes back here.",  # bf_ui_design.py:1447
    's1876e37786': 'Background colour',  # bf_ui_design.py:1450
    's0c563e4c31': "Page size: {0} × {1} in (the book's page size, Page Design).",  # bf_ui_design.py:1451
    'scb98783ec3': 'Size (pt)',  # bf_ui_design.py:1467
    's16dd508e7e': 'Up and down in its box',  # bf_ui_design.py:1471
    's164f237544': 'Choose another picture...',  # bf_ui_design.py:1475
    's32a8a61737': 'How it fits',  # bf_ui_design.py:1478
    's447933c012': 'Fill the whole page',  # bf_ui_design.py:1480
    's0599b79bda': 'The whole page, edge to edge: the picture fills it and its edges are trimmed with the page.',  # bf_ui_design.py:1482
    's5c9bf15970': 'Width (pt)',  # bf_ui_design.py:1486
    'sf158a87571': 'A diamond in its middle (a flat line)',  # bf_ui_design.py:1488
    's981f473aa7': 'Outline colour',  # bf_ui_design.py:1490
    'se918095326': 'Outline width (pt)',  # bf_ui_design.py:1491
    's9c307613d9': 'Fill colour',  # bf_ui_design.py:1492
    's0e769eb45d': '(not in the contents now)',  # bf_ui_design.py:1497
    's19172e9e47': 'Entry',  # bf_ui_design.py:1498
    'se7f76b77a7': 'Shows',  # bf_ui_design.py:1499
    'sab7884a950': 'Parts in bold',  # bf_ui_design.py:1503
    's93cf32466f': 'Page numbers',  # bf_ui_design.py:1509
    's6819f622ef': 'Page number size (pt, 0 = the same)',  # bf_ui_design.py:1512
    's782dd68b4f': 'Page numbers in bold',  # bf_ui_design.py:1513
    's611573a7e1': 'When the list is longer than its box',  # bf_ui_design.py:1515
    's6dcbcd97b4': "The entries are the contents' own: Edit contents renames, hides, adds and numbers them, for this list too.",  # bf_ui_design.py:1516
    's4343635cf2': 'Layer',  # bf_ui_design.py:1521
    's055ce4d165': 'Only on the first page',  # bf_ui_design.py:1526
    's972d57379d': 'Duplicate',  # bf_ui_design.py:1531
    'sf6fdbe48dc': 'Delete',  # bf_ui_design.py:1531
    's1d75774c0f': 'Order',  # bf_ui_design.py:1534
    's9628df9c6a': 'To front',  # bf_ui_design.py:1536
    'sba4e722612': 'Forward',  # bf_ui_design.py:1536
    's1f5bafe101': 'Backward',  # bf_ui_design.py:1536
    's593db95261': 'To back',  # bf_ui_design.py:1537
    'sb1cd97c258': 'Every odd (right-hand) page of the book is printed with this design.',  # bf_ui_design.py:1551
    's22ea0908f6': 'Every even (left-hand) page of the book is printed with this design.',  # bf_ui_design.py:1551
    's7616c29ca0': 'Click something on the page to change it, or add a page number, text, a picture, a line or a box with the buttons above.',  # bf_ui_design.py:1553
    's18147f0799': "Text area: the book's margins (in)",  # bf_ui_design.py:1556
    's55f26ac66d': "The same margins on every page, mirrored on even pages so the inside margin is always at the spine. Drag the dashed box's edges, or type them here (Page Design → Margins & spacing changes with them when you press Done).",  # bf_ui_design.py:1582
    's58b23e1d84': 'Mirrored',  # bf_ui_design.py:1588
    'sfd7a736ff0': 'As it is',  # bf_ui_design.py:1589
    's670130be2d': 'Start from my current settings',  # bf_ui_design.py:1592
    's734c284785': 'Start from my current settings: the page number and running headers as Page numbers & headers prints them now, to change from there.',  # bf_ui_design.py:1595
    'sa6cee2a7a1': "Every chapter's first page is printed with this design: its number line, title and sub-heading go in the boxes with {chapter_label}, {chapter_title} and {chapter_subtitle}. Click something on the page to change it, or add a page number, text, a picture, a line or a box with the buttons above.",  # bf_ui_design.py:1601
    'sc59fbace7c': 'Chapters run on in Continuous mode, so they have no title page of their own: their headings are automatic (Chapter styling → Each chapter starts on).',  # bf_ui_design.py:1606
    's6134c58fb1': 'Text starts here (in, from the top of the page)',  # bf_ui_design.py:1609
    'sc647f1a4cf': "Drag the dashed line on the page, or type it here. The text's sides and bottom are the book's margins.",  # bf_ui_design.py:1626
    's3ac3bed378': 'Mirror it on even pages',  # bf_ui_design.py:1629
    's5d0db7ddaa': 'With chapters starting on a new page, a chapter that starts on an even (left-hand) page gets this design flipped left to right, so a number in the outer corner stays there.',  # bf_ui_design.py:1633
    's928dec2477': 'Start from my current settings: the chapter heading as Chapter styling and Title alignment & position print it now, to change from there.',  # bf_ui_design.py:1640
    'sd426637b70': 'Words before it',  # bf_ui_design.py:1659
    's751b329bc7': 'Words after it',  # bf_ui_design.py:1660
    's243596e427': 'For example “— ” and “ —”, or “Page ”. The numerals and the numbering come from Page numbers & headers (pictures too).',  # bf_ui_design.py:1661
    'see9629cf1d': 'Line above it (pt long, 0 = none)',  # bf_ui_design.py:1663
    'sf9265b0c1f': 'When the number is inside the text area',  # bf_ui_design.py:1664
    'sc58886a870': "The number is in the margin: the text isn't near it.",  # bf_ui_design.py:1666
    'seb1e095b19': 'Space around it (pt)',  # bf_ui_design.py:1668
    's1fa2ef9b3e': 'Flows around: the text runs beside the number on its wider side, with this much space around it; where the text beside it would be narrower than this, it goes below the number instead.',  # bf_ui_design.py:1670
    's0c0a961903': 'Shows on these pages too',  # bf_ui_design.py:1690
    's330694dd6e': "Every item shows on the book's ordinary text pages; these are the other kinds of page.",  # bf_ui_design.py:1702
    's4d1860c505': 'What it says',  # bf_ui_design.py:1779
    's73b9be7500': 'Put in:',  # bf_ui_design.py:1795
    'sb8f158e299': '{title}, {subtitle}, {author} and {credit} print the words from Book Details, so the page follows them when they change.',  # bf_ui_design.py:1803
    's423cc9b959': "{chapter} prints the chapter's title (as the running header does: “Notes” on notes pages), {part} the part's title, {page} the page's number.",  # bf_ui_design.py:1806
    's523a7b5040': "{chapter_label} prints the chapter's number line, {chapter_title} its title, {chapter_subtitle} its sub-heading lines, {chapter_number} its number (1, 2, 3...).",  # bf_ui_design.py:1809
    's29a7b2564e': 'The same as the entries',  # bf_ui_design.py:1871
    'sb62b541bf3': "The book's text font",  # bf_ui_design.py:1871
    'scab735bbe0': "The book's heading font",  # bf_ui_design.py:1873
    's1b85c93bbe': 'Between the words and the number',  # bf_ui_design.py:1892
    's8696f01556': "One entry's own look",  # bf_ui_design.py:1975
    'sb5a88f6195': "Size (pt, 0 = the list's)",  # bf_ui_design.py:1997
    's0939c9fef8': "Colour (None = the list's)",  # bf_ui_design.py:2005
    's5c22a39b6f': 'Space above it (pt)',  # bf_ui_design.py:2006
    's83a07bde81': 'Extra indent (in)',  # bf_ui_design.py:2007
    's3e026836fe': 'No page number for this entry',  # bf_ui_design.py:2008
    'sbb7992bcec': "Back to the list's look",  # bf_ui_design.py:2010
    's60311b07a7': "Place and size (in, from the page's top left corner)",  # bf_ui_design.py:2029
    'scfd46a36af': 'Across',  # bf_ui_design.py:2032
    'sbf93e5ce8b': 'Down',  # bf_ui_design.py:2032
    'sa58ddf50c5': 'Width',  # bf_ui_design.py:2032
    's3f608b4935': 'Height',  # bf_ui_design.py:2032
    's9d1819e14a': 'Choose another picture',  # bf_ui_design.py:2072
    'sa5f4858fb0': 'Update the pages',  # bf_ui_design.py:2118
    's3b6377c2b3': 'Two facing pages',  # bf_ui_design.py:2120
    's24b13b98ae': "No pages to show: none of the book's pages is one of these.",  # bf_ui_design.py:2395
    'sf142362487': 'of {0}',  # bf_ui_design.py:2438
    's949124361c': "Copy this page's changes",  # bf_ui_design.py:2518
    's17eb816f22': "Copy this page's changes to page:",  # bf_ui_design.py:2518
    's28de953e51': 'This page has no changes of its own to copy.',  # bf_ui_design.py:2529
    's9da791f6f4': "Page {0} has nothing of the page designs, so the changes can't go there.",  # bf_ui_design.py:2533
    's34fda83990': "This page's changes are on page {0} too.",  # bf_ui_design.py:2545
    'scb7d934036': 'No paragraph starts on this page (in the last preview).',  # bf_ui_design.py:2626
    's8be7213df6': 'Start a new page before a paragraph',  # bf_ui_design.py:2630
    's46dc21bf74': 'The paragraphs that start on page {0}. Choose one: the print PDF starts a new page before it (the Book Editor shows it too). Choose it again to undo.',  # bf_ui_design.py:2633
    'sc3fdc39120': 'Done: update the pages to see where they break now.',  # bf_ui_design.py:2652
    's2ead32cb60': 'That paragraph no longer starts a new page: update the pages to see it.',  # bf_ui_design.py:2652
    's974f07c039': 'Start a new page here',  # bf_ui_design.py:2657
    's60f7a51208': 'odd',  # bf_ui_design.py:2671
    's04b8c80bb7': 'even',  # bf_ui_design.py:2671
    's2ff01d5733': 'The {0} pages of “{1}”',  # bf_ui_design.py:2672
    's9c1f63a1b9': 'new (preview the book to check it)',  # bf_ui_design.py:2674
    's4077d076b0': "its chapter isn't in the book now",  # bf_ui_design.py:2676
    's9b5cc6f4cb': 'on {0} page(s)',  # bf_ui_design.py:2677
    's02431c5464': 'Page {0}',  # bf_ui_design.py:2679
    's2bb7903e4a': '✓ on its page',  # bf_ui_design.py:2681
    's33a0006021': 'Made on page {0}',  # bf_ui_design.py:2683
    's74603c8411': '→ moved to page {0}',  # bf_ui_design.py:2683
    's62c55f15c6': '⚠ its words now start page {0}, on the other side: not used',  # bf_ui_design.py:2685
    'sc2750a73e6': '⚠ no page starts with its words now (they are on page {0}): not used',  # bf_ui_design.py:2688
    'sd4ef5cebfe': "⚠ its words aren't in the book now: not used",  # bf_ui_design.py:2689
    's18f546a211': '✎ {0} line(s) long',  # bf_ui_design.py:2696
    'sa6edb40b60': '✎ {0} line(s) short',  # bf_ui_design.py:2696
    's3afde32969': '✎ its spread {0} line(s) long',  # bf_ui_design.py:2699
    'sb6d02dbbe4': '✎ its spread {0} line(s) short',  # bf_ui_design.py:2700
    's161e647052': 'Preview the book first: Single pages shows its real pages, so you can go through the book and change any one of them.',  # bf_ui_design.py:2749
    's79b6af891c': "The book's pages from the last preview. Click something on the page to change it on this page, or add text, a picture, a line or a box with the buttons above. A changed page is found again by its words when the book reflows.",  # bf_ui_design.py:2754
    'sde876cfaf3': "The odd and even pages are automatic: tick “Use these designs for the book's odd and even pages” below to change single pages (they start as your current look).",  # bf_ui_design.py:2761
    's4dd3fa294d': 'This page has nothing of the page designs (a picture on a page of its own, or a blank page you added).',  # bf_ui_design.py:2764
    's83c7c0b937': 'Every chapter title page',  # bf_ui_design.py:2771
    's40a3b612b4': 'Every odd page',  # bf_ui_design.py:2772
    'sf018bbf8a1': 'Every even page',  # bf_ui_design.py:2772
    's1ee8285286': 'The odd pages of this chapter',  # bf_ui_design.py:2774
    's38e7d24c49': 'The even pages of this chapter',  # bf_ui_design.py:2775
    's7a181f6a16': 'This change applies to',  # bf_ui_design.py:2776
    's060ee5785b': "Every page of its kind changes the design itself (the Odd, Even or Chapter title page tab). The pages of this chapter: this chapter's pages on this side.",  # bf_ui_design.py:2786
    'sda05037a43': 'This page',  # bf_ui_design.py:2788
    's1c14658b74': 'Hide the number on this page',  # bf_ui_design.py:2790
    's2ba6cf30b9': 'Nothing on this page',  # bf_ui_design.py:2791
    'sa5be5a8ec5': 'Reset this page',  # bf_ui_design.py:2793
    's29ff3a5b39': "Copy this page's changes to",  # bf_ui_design.py:2796
    'sa10893d3af': 'The facing page (mirrored)',  # bf_ui_design.py:2797
    'sc83a3171bd': 'A page...',  # bf_ui_design.py:2798
    's73e332daa2': 'Flow fixes',  # bf_ui_design.py:2801
    's0f3036733a': "This page's text: {0} line(s) longer than the others.",  # bf_ui_design.py:2803
    'sffbe2ecae8': "This page's text: {0} line(s) shorter than the others.",  # bf_ui_design.py:2804
    's45a5f49989': "This page's text is as long as the others.",  # bf_ui_design.py:2805
    's1bf6f80e80': 'One line long',  # bf_ui_design.py:2807
    's1da535d73d': 'One line short',  # bf_ui_design.py:2808
    's83b28fb3ba': 'This spread (pages {0} and {1})',  # bf_ui_design.py:2812
    's2f901eadcb': 'Start a new page before a paragraph...',  # bf_ui_design.py:2817
    'sa204e3717a': "A flow fix moves where the next pages break, by a line at most: the typesetter's way to take a short last page away or to level two facing pages. The next preview finds every changed page again by its words.",  # bf_ui_design.py:2821
    's1cd8b04a66': 'Changed pages',  # bf_ui_design.py:2824
    's9cd465e4e7': 'No page has changes of its own yet.',  # bf_ui_design.py:2826
    's2e0b45f2a4': 'Go',  # bf_ui_design.py:2835
    'seaf192179b': 'Apply mirrored',  # bf_ui_design.py:2837
    'se19b66a064': 'Apply as it is',  # bf_ui_design.py:2839
    's88c901a788': 'Attach to page {0}',  # bf_ui_design.py:2842
    'se963907dac': 'Remove',  # bf_ui_design.py:2844
    's9721d4cc84': 'Save design',  # bf_ui_design.py:2854
    'se66bd49e93': 'BookForge design',  # bf_ui_design.py:2855
    'sf19a5b5dea': "Saved: {0}. Use a saved design... in another book's page designer puts it there.",  # bf_ui_design.py:2867
    'sf4a75c7117': 'Use a saved design',  # bf_ui_design.py:2875
    's9133a06474': "Use the margins saved with the design too? (No: the designs keep this book's margins.)",  # bf_ui_design.py:2897
    's1f8eb2dcf1': 'The saved design is in use here: press Done to give it to the book (Undo takes it back).',  # bf_ui_design.py:2912
    's4e5612b06e': 'Experimental layout (new)',  # bf_ui_exp.py:24
    's4ad7d91b0c': 'Legacy layout (as in 2.5)',  # bf_ui_exp.py:24
    'sb333cca694': 'BookForge is still working. The layout can be changed when it has finished.',  # bf_ui_exp.py:45
    'sb8db515e7a': 'Look',  # bf_ui_exp.py:61
    's2449e33a7e': 'Show before and after when a style or a fix is chosen',  # bf_ui_exp.py:86
    's925e0c9e21': 'Check the book',  # bf_ui_exp.py:110
    's57f5f5efbc': 'Menu',  # bf_ui_exp.py:113
    's8f7e94d1cf': 'STEPS',  # bf_ui_exp.py:147
    'sb3000f309b': 'Type what you want to change',  # bf_ui_exp.py:252
    's41dfc0a6c9': 'Window',  # bf_ui_exp.py:315
    's86b0c27716': 'Nothing found. Try another word.',  # bf_ui_exp.py:396
    's1eb8eb8bca': 'Your bookshelf',  # bf_ui_exp.py:553
    's2828613962': 'Drop a book file here, or click to choose one',  # bf_ui_exp.py:639
    'sb2b138bd89': 'Click to choose a book file',  # bf_ui_exp.py:639
    's3397ff9326': 'Books you save stand here by their covers. Save one with Save and it appears.',  # bf_ui_exp.py:668
    'se9d3aea427': 'A new layout to try',  # bf_ui_exp.py:713
    's7212af9d68': 'BookForge 3.0 has a new Experimental layout, made to be easier: fewer buttons, your real page in the middle, and a search box that finds any setting.',  # bf_ui_exp.py:719
    'secb1ea8f0b': 'It is an experiment. Please try it, and tell us about anything that is broken, confusing or missing on the GitHub Issues page.',  # bf_ui_exp.py:719
    's1197f2bb80': 'Your books, settings and projects are the same in both layouts. Change your mind whenever you like: Settings, Layout.',  # bf_ui_exp.py:719
    'sd3ff8410a3': 'Open the Issues page',  # bf_ui_exp.py:727
    's40136f3984': 'Try the New Experimental Layout',  # bf_ui_exp.py:731
    's3ca5c15bb3': 'Continue Using Legacy Mode',  # bf_ui_exp.py:733
    's0f830bc25e': 'Cards',  # bf_ui_exp_chap.py:31
    'sa1fffaaafb': 'List',  # bf_ui_exp_chap.py:31
    'safb8631c1f': '{0} words',  # bf_ui_exp_chap.py:165
    'sf809fc620a': '1 thing to look at',  # bf_ui_exp_check.py:108
    's7b0f250388': '{0} things to look at',  # bf_ui_exp_check.py:108
    'sf3842962c4': 'Nothing needs fixing.',  # bf_ui_exp_check.py:110
    's070925deac': 'Read a book first (Import Book): then BookForge can check it.',  # bf_ui_exp_check.py:139
    's1ad46a9919': 'BookForge is busy: try again when it has finished.',  # bf_ui_exp_check.py:166
    'sc341e94c1b': 'Fix:',  # bf_ui_exp_check.py:179
    'sb3e5757d4e': 'Keep the fix',  # bf_ui_exp_check.py:181
    'sf1517c7e50': "Don't change it",  # bf_ui_exp_check.py:181
    'sc697a8ec74': 'Fixed: {0}',  # bf_ui_exp_check.py:232
    'sc60d5d2a70': 'Nothing was changed.',  # bf_ui_exp_check.py:232
    's7ae94ecdda': "Found by Forgemaster's checks. Nothing is changed until you say so.",  # bf_ui_exp_check.py:248
    's37712894ed': 'Open Forgemaster...',  # bf_ui_exp_check.py:254
    's356c9f7814': 'The pages themselves are checked once the preview is up to date: press Update preview.',  # bf_ui_exp_check.py:285
    's0424baefe0': 'You set this yourself, so it is left as it is.',  # bf_ui_exp_check.py:308
    's21511c6078': 'See the fix',  # bf_ui_exp_check.py:315
    'scf4d8a2515': 'Go there',  # bf_ui_exp_check.py:317
    'sfd89ca5438': 'Leave as it is',  # bf_ui_exp_check.py:318
    's3e9b87b9b1': 'Before you print',  # bf_ui_exp_check.py:345
    's7022f7c03c': 'BookForge found this. You can print anyway.',  # bf_ui_exp_check.py:348
    's8519b014ff': 'Make them anyway',  # bf_ui_exp_check.py:354
    'se84712fbf4': 'Go back',  # bf_ui_exp_check.py:357
    'sf20315fe68': 'English (US)',  # bf_ui_exp_design.py:26
    's209e5f6539': 'Same as headings',  # bf_ui_exp_design.py:27
    'sfd3b2bda91': 'Classic novel',  # bf_ui_exp_design.py:30
    'saad166ccfb': 'Same as body text',  # bf_ui_exp_design.py:30
    's3a4e447e89': 'Modern',  # bf_ui_exp_design.py:33
    'sc79f9236aa': 'Bottom outside',  # bf_ui_exp_design.py:34
    'sa87fda6970': 'Old fairy tale',  # bf_ui_exp_design.py:35
    's4d459dfb9a': 'Elegant',  # bf_ui_exp_design.py:38
    'sd12bd9645e': 'Easy to read',  # bf_ui_exp_design.py:40
    'seadc53ce5e': 'Fewer pages',  # bf_ui_exp_design.py:43
    's0f803e6f6b': 'All settings',  # bf_ui_exp_design.py:125
    's7e38d5673b': 'The title, the words, the page number, a margin or a picture: its settings open here. Or choose a style.',  # bf_ui_exp_design.py:129
    's7accae2db4': 'Click a part of the page to change it',  # bf_ui_exp_design.py:129
    's112a3471c7': 'Changed most often',  # bf_ui_exp_design.py:133
    'scdf3613cba': 'Fewer settings',  # bf_ui_exp_design.py:165
    'sbd657ce819': 'More settings',  # bf_ui_exp_design.py:165
    'sfcf8de739e': 'Double-click the picture for its settings.',  # bf_ui_exp_design.py:260
    's8ae912d006': 'Settings for this part',  # bf_ui_exp_design.py:304
    's17b35e5c8c': 'Picture settings...',  # bf_ui_exp_design.py:306
    's0e33925d4a': 'Edit the words here',  # bf_ui_exp_design.py:307
    'sf0b038ebb3': 'Change only this page...',  # bf_ui_exp_design.py:309
    's96442670d4': 'Put the style back as it was',  # bf_ui_exp_design.py:372
    's01da7b545e': 'Use this style',  # bf_ui_exp_design.py:509
    's213e407584': 'Keep mine',  # bf_ui_exp_design.py:509
    'sacdaa6fa83': 'Style: {0}. Every setting it changed can still be changed.',  # bf_ui_exp_design.py:519
    'sd9f3692497': 'Keep it',  # bf_ui_exp_design.py:558
    's840d8774dd': 'Before and after',  # bf_ui_exp_design.py:562
    'se3b8204056': 'Now',  # bf_ui_exp_design.py:574
    's79ba5e1b3f': 'After',  # bf_ui_exp_design.py:574
    's165487217c': 'Making the page...',  # bf_ui_exp_design.py:579
    'sda5a4863aa': "Don't show this again",  # bf_ui_exp_design.py:584
    's0644f74131': 'There is no picture of this change.',  # bf_ui_exp_design.py:624
    's5b64d36478': 'This page stays the same. The change is somewhere else in the book or its files.',  # bf_ui_exp_design.py:628
    'scc73f971c1': 'Drag it to move it. Double-click or right-click it for its settings.',  # bf_ui_exp_edit.py:198
    's8e4630442f': "A frame goes round the pages, so it can't be moved. Double-click it for its settings.",  # bf_ui_exp_edit.py:254
    's69f73d3596': 'It is there already. The line shows where it goes: between two paragraphs.',  # bf_ui_exp_edit.py:258
    'sf99ce34c54': 'Moved. Undo puts it back.',  # bf_ui_exp_edit.py:266
    's5e5b2477fc': 'The picture is here too now. Undo takes it out again.',  # bf_ui_exp_edit.py:289
    's2ce55060b4': 'It prints in the text now, where you let it go. Undo puts it back.',  # bf_ui_exp_edit.py:291
    'sa30fd676b4': 'Moved in the text. This type takes the next page it fits on, so it may look the same.',  # bf_ui_exp_edit.py:293
    's5599aaf8ab': 'Pictures in this book',  # bf_ui_exp_edit.py:427
    's69bd4ef9fb': 'View',  # bf_ui_exp_edit.py:428
    'sd9c421b226': 'Type on the page',  # bf_ui_exp_edit.py:496
    's58dae460e0': 'Text on the left, page on the right',  # bf_ui_exp_edit.py:497
    's2cceefe2bc': 'Add...',  # bf_ui_exp_edit.py:535
    's8357bdf1a2': 'No pictures yet. Add one, or drop a picture file on the page.',  # bf_ui_exp_edit.py:622
    's3fe730e415': 'Let it go on a page to move it.',  # bf_ui_exp_edit.py:657
    's108c824856': 'Dark, Light or your own colours',  # bf_ui_exp_looks.py:9
    's92c2efee5c': 'Paper and ink',  # bf_ui_exp_looks.py:10
    's5804f1a677': 'Midnight Grimoire',  # bf_ui_exp_looks.py:12
    'sed090fb43a': 'Big and clear',  # bf_ui_exp_looks.py:14
    'sde69a629f9': 'A4',  # bf_ui_exp_print.py:18
    's902c91d94e': 'Legal',  # bf_ui_exp_print.py:18
    's0fa8e33d71': 'Both sides by itself',  # bf_ui_exp_print.py:19
    's620562127d': 'One side at a time',  # bf_ui_exp_print.py:20
    'sb2167153c1': 'Answer what you know and skip the rest. Everything they set is below, and you can still change it.',  # bf_ui_exp_print.py:39
    's982bbe0f7a': 'Three questions, and the rest is set for you',  # bf_ui_exp_print.py:39
    'sd0fbd46d87': '1. How does your printer print?',  # bf_ui_exp_print.py:60
    'sfc9b21fa8b': 'Not sure?',  # bf_ui_exp_print.py:63
    's0eb8536e4e': 'Check my printer',  # bf_ui_exp_print.py:63
    'sf96645d2ba': '2. What paper is in it?',  # bf_ui_exp_print.py:64
    'sbc91b14da6': 'Another size',  # bf_ui_exp_print.py:67
    'sc8610b28cb': 'Choose it below',  # bf_ui_exp_print.py:67
    's3d8279dbd5': '3. How will you bind it?',  # bf_ui_exp_print.py:69
    'sa0677bb28b': 'Make it a print kit: add a printed folding and binding guide and a printer test sheet to the folder',  # bf_ui_exp_print.py:81
    's2938b1b117': 'Your printer was checked.',  # bf_ui_exp_print.py:178
    's15a778cb99': 'The backs are moved {0} mm sideways and {1} mm up or down so they fall behind the fronts.',  # bf_ui_exp_print.py:180
    's5de0d9ef95': 'One sheet of paper shows which way your printer turns the page, and how far off the back is.',  # bf_ui_exp_print.py:207
    's31146d88ad': '1. Print the test sheet on both sides, at actual size (100%), with the settings you will use for the book.',  # bf_ui_exp_print.py:222
    'sdf9218f2d1': 'Open the test sheet',  # bf_ui_exp_print.py:225
    'sb7840b833c': '2. Turn the sheet over like a page in a book. Which way does the arrow on the back (side 2) point?',  # bf_ui_exp_print.py:228
    's2038bdec92': 'Up',  # bf_ui_exp_print.py:232
    's72eb5afca7': 'Down (upside down)',  # bf_ui_exp_print.py:232
    's9508e82ba9': '3. Hold side 1 up to a light. Where does the cross from the back fall on the scale? (Millimetres. Leave 0 if it is in the middle.)',  # bf_ui_exp_print.py:235
    's7f5203f28e': 'to the right',  # bf_ui_exp_print.py:242
    'sc54eb730d7': 'to the left',  # bf_ui_exp_print.py:242
    'sb80ded59db': 'Use this',  # bf_ui_exp_print.py:257
    's22c243f5ff': 'Forget what was measured',  # bf_ui_exp_print.py:261
    'sbab1e6fe93': 'Made: {0}',  # bf_ui_exp_print.py:278
    's82348aa1e0': 'Choose which way the arrow points first.',  # bf_ui_exp_print.py:285
    'se364f42f40': 'Type the distances as numbers from 0 to 25 (millimetres).',  # bf_ui_exp_print.py:292
    's7bb93f8970': 'Your printer is set up. The test sheet can be printed again to check it.',  # bf_ui_exp_print.py:302
    'scc58f3ffca': "How the book's pages flow, from the last preview: the pages in spreads with the signatures, chapter starts and blank pages, and the checks that point at pages worth a look. Nothing here changes the book.",  # bf_ui_flow.py:22
    's30d71ebc25': '▮ chapter starts   ░ blank page   ▒ padding the printing sheets add   ▲ a flow check   │ a signature ends',  # bf_ui_flow.py:24
    'sf5834b9726': 'Checks and their numbers...',  # bf_ui_flow.py:155
    'sa186c012c7': 'Preview the book first: Book flow shows what the last preview found.',  # bf_ui_flow.py:170
    's408268472c': 'Since the last preview: {0}.',  # bf_ui_flow.py:179
    'se4d04c3c09': 'Preview again after changing a setting: this line says what it did to the pages.',  # bf_ui_flow.py:179
    's2ba5a55d99': 'No flow checks: nothing on the pages needs a look.',  # bf_ui_flow.py:185
    's64b19611fd': 'Go to page {0}',  # bf_ui_flow.py:207
    'sf6b7c66a9c': 'Fix it in Single pages...',  # bf_ui_flow.py:212
    's61b95f6a29': 'Body size',  # bf_ui_flow.py:222
    'sf754ecf461': 'Inside margin',  # bf_ui_flow.py:224
    'sa11442afab': 'Checks and their numbers',  # bf_ui_flow.py:269
    's81136d88c6': "Checks the whole book with BookForge's own rules and fixes what it finds. It changes settings only; the words of your book are never changed.",  # bf_ui_forge.py:29
    's11ccdf85ea': 'Before you use Forgemaster',  # bf_ui_forge.py:32
    'sce0e6c8f6f': "Forgemaster checks your whole book against BookForge's own rules: the source, the book's details and structure, the chapters, the page design, the pictures, and the printing and binding setup. It lists what it finds, from things that would print wrong to small polish, and says why each matters.",  # bf_ui_forge.py:33
    's43e84e14b8': 'It can fix them one at a time, or all at once (Run Forgemaster). A fix changes BookForge settings, such as the margins, the type size, the contents page or the signatures; it can also run a page a line or two long (a flow fix). When a fix needs it, the source is read again (BookForge asks first if you changed the book).',  # bf_ui_forge.py:36
    'sa371540ab6': 'It never changes the words of your book, or anything you made yourself: your page designs and single-page changes, Edit contents, and the changes made in the Book Editor.',  # bf_ui_forge.py:39
    's07852cad6e': 'Settings you change yourself are locked: Forgemaster leaves them as you set them and only gives advice about them. You can unlock them (Your settings).',  # bf_ui_forge.py:41
    's1bd8b7eaf8': "Its fixes follow general rules, so they can change your book in ways you didn't expect, and one fix can change how other parts of the book come out, overriding settings made earlier. Try it on a new book, or a copy of this one, before using it on a book you care about, and look at the preview before you print. Every change is listed in its report, and Undo the last run puts the settings back as they were.",  # bf_ui_forge.py:43
    's01e8025bbf': 'Run Forgemaster',  # bf_ui_forge.py:141
    's3e224744f7': 'Finish my book...',  # bf_ui_forge.py:144
    's617362803a': 'Make it fit...',  # bf_ui_forge.py:146
    's48baf225e9': 'Print checklist...',  # bf_ui_forge.py:148
    's1aaf1612ef': 'Spelling...',  # bf_ui_forge.py:150
    's3d121128a3': 'Your settings...',  # bf_ui_forge.py:152
    'scf6164f38b': 'Undo the last run',  # bf_ui_forge.py:154
    'se185048ce3': 'Check again',  # bf_ui_forge.py:173
    's7c1de23fff': 'Show what you left as it is',  # bf_ui_forge.py:178
    's2eea04a110': 'Read a book first (Import Book): Forgemaster checks the book and its settings.',  # bf_ui_forge.py:224
    's030f832f66': 'Nothing to fix: Forgemaster found nothing that needs a look.',  # bf_ui_forge.py:229
    's013f052c77': 'The page checks use the last preview, which shows the book as it is now.',  # bf_ui_forge.py:234
    'sda99493937': "Update the preview for the page checks too (the flow of the pages, blank pages, the contents page): the last preview isn't the book as it is now.",  # bf_ui_forge.py:234
    's2bdbe3b12f': 'From the last preview',  # bf_ui_forge.py:251
    's6293794095': 'The preview was made before your last changes: these may be fixed now, or changed. Update the preview to check them again.',  # bf_ui_forge.py:253
    'se90368b33b': 'Left as it is',  # bf_ui_forge.py:262
    's14f2ec4d9a': "(Set together, so the fix doesn't cause another problem.)",  # bf_ui_forge.py:290
    's4ca248ccb3': 'This fix may also make something else need a look: {0}',  # bf_ui_forge.py:297
    's3523ced5d8': 'Locked: you set {0}.',  # bf_ui_forge.py:308
    's695f15fdc8': 'Check it again',  # bf_ui_forge.py:319
    's99a4231648': 'Fix',  # bf_ui_forge.py:322
    's9095638d60': 'Unlock and fix',  # bf_ui_forge.py:325
    's24edc03884': 'You set {0} yourself. Unlock it and let Forgemaster change it?',  # bf_ui_forge.py:354
    's7902ed0abc': '{0} change(s) made.',  # bf_ui_forge.py:372
    'sdb326e9bfc': "The preview wasn't made (see the message).",  # bf_ui_forge.py:385
    'saf3437ca99': 'Put back the settings as they were before Forgemaster changed them ({0} change(s))? Settings you changed since then are put back too.',  # bf_ui_forge.py:401
    'se620d94278': 'The settings are as they were before Forgemaster changed them.',  # bf_ui_forge.py:408
    'sc48a3baae1': 'Reading the source again...',  # bf_ui_forge.py:426
    's22b5fdf640': "The source wasn't read again (see the message).",  # bf_ui_forge.py:428
    's94b8a6a09d': 'The source was read again.',  # bf_ui_forge.py:433
    'sdeccc0abc3': "The source wasn't read again.",  # bf_ui_forge.py:433
    'sb9fe8a3436': 'Fix everything Forgemaster can fix, preview the book and check it again (up to three times)? Settings you set yourself are left as they are, and so is anything you chose to leave as it is. Undo the last run puts the settings back.',  # bf_ui_forge.py:464
    's1fc4bd8a50': 'Round {0}: fixing {1} thing(s)...',  # bf_ui_forge.py:511
    'sf590c1da1b': "Forgemaster's report",  # bf_ui_forge.py:553
    's41beed3601': '{0} round(s): {1} found, {2} change(s) made, {3} left.',  # bf_ui_forge.py:556
    's4aacf5b9fe': "The run stopped: the preview couldn't be made (see the message).",  # bf_ui_forge.py:561
    'seda3bdc4bc': 'Changed:',  # bf_ui_forge.py:574
    's29b554db1e': 'Page {0}: runs {1} line(s) long (a flow fix).',  # bf_ui_forge.py:577
    'se4203c5490': 'Removed {0} flow fix(es) whose page moved.',  # bf_ui_forge.py:580
    's1b3f141ab8': 'Nothing.',  # bf_ui_forge.py:588
    'sd6f8caeb8f': 'Left:',  # bf_ui_forge.py:590
    'scee310672c': 'Finish my book',  # bf_ui_forge.py:608
    's428c26a135': 'Four questions: Forgemaster sets the recommended settings for the answers (not the ones you set yourself), then runs.',  # bf_ui_forge.py:611
    's7b96bb5525': 'What kind of book is it?',  # bf_ui_forge.py:624
    's158abc0b37': 'How will you bind it?',  # bf_ui_forge.py:625
    'sf55468744c': 'How will you print it?',  # bf_ui_forge.py:626
    'sca38c705ed': 'What paper will you print on?',  # bf_ui_forge.py:627
    's81034c5cea': 'Forgemaster will change:',  # bf_ui_forge.py:655
    's6c000667ab': 'Nothing: the settings are already the recommended ones.',  # bf_ui_forge.py:657
    'sfca7533495': 'Kept as you set them:',  # bf_ui_forge.py:659
    's4f13081b03': 'Then it runs: it fixes what it finds, previews the book and checks it again.',  # bf_ui_forge.py:660
    's603270479a': 'Make it fit',  # bf_ui_forge.py:707
    's6e812de73c': "Forgemaster tries small changes (at most 8, each a real preview of a copy of the book) and keeps the least change that reaches the goal. The book isn't changed until you click Use these settings.",  # bf_ui_forge.py:710
    's9eb3449799': 'Find the settings',  # bf_ui_forge.py:714
    's9a5f921ecc': 'Use these settings',  # bf_ui_forge.py:714
    's76b713ff8d': 'N =',  # bf_ui_forge.py:725
    's8f85df6582': 'Making a preview of the book as it is now...',  # bf_ui_forge.py:760
    's6c23c7e2a8': 'Choose a goal and click Find the settings.',  # bf_ui_forge.py:796
    's0647937fb2': 'Print checklist',  # bf_ui_forge.py:807
    's97e418c1be': 'How to print, fold and bind this book, from its own settings.',  # bf_ui_forge.py:810
    'sa86c0d5a77': 'Print checklist.txt',  # bf_ui_forge.py:818
    'saf74f7c536': 'Copy',  # bf_ui_forge.py:823
    'sc021398f1d': 'Save as text...',  # bf_ui_forge.py:823
    's8a21b1eedb': 'Spelling',  # bf_ui_forge.py:844
    's40f7130d59': "BookForge has a word list for English books only: the spelling of this book isn't checked.",  # bf_ui_forge.py:844
    'sfd8abaa653': "The words in small letters that aren't in BookForge's word list. Some may be typos; others are rare, old or made-up words. Nothing here changes the book: correct a typo in the Book Editor (Go there).",  # bf_ui_forge.py:851
    's656bb2d83d': 'Right in this book',  # bf_ui_forge.py:857
    's401ab3628e': 'Right in all my books',  # bf_ui_forge.py:857
    's448ff59dd1': 'Unknown word',  # bf_ui_forge.py:871
    'sfb071e536a': 'First found in',  # bf_ui_forge.py:872
    'sa409c7b99d': '{0} word(s).',  # bf_ui_forge.py:889
    'sbc3bc7d586': 'Every word in small letters is in the word list (or marked right).',  # bf_ui_forge.py:889
    's6de3ff7813': 'Your settings',  # bf_ui_forge.py:922
    'sb84e3bbe01': 'Settings you changed yourself are locked: Forgemaster leaves them as you set them. Tick the ones it may change, then click Unlock.',  # bf_ui_forge.py:925
    'sf38ed08dd7': 'Unlock all',  # bf_ui_forge.py:934
    's1526a17ee7': 'Unlock',  # bf_ui_forge.py:934
    'sa78f75f2c8': 'None yet: Forgemaster may change any setting.',  # bf_ui_forge.py:940
    'scb4ee2f867': 'Try {0} of {1}...',  # bf_ui_forge.py:982
    's25fc4c7a64': 'No try could be made (see the log).',  # bf_ui_forge.py:1007
    'sf0bf36bb1d': 'Now: {0} pages, {1} blank page(s) on the last sheet, {2} signature(s), spine {3:.2f} in.',  # bf_ui_forge.py:1009
    's88f2f2fee7': 'The goal is already reached: nothing needs to change.',  # bf_ui_forge.py:1012
    's29e9a08e10': 'Reached with:',  # bf_ui_forge.py:1014
    's70203e371b': 'Not reached. The closest try:',  # bf_ui_forge.py:1014
    's2313f164da': 'Then: {0} pages, {1} blank page(s) on the last sheet, {2} signature(s), spine {3:.2f} in.',  # bf_ui_forge.py:1017
    'scd66697a57': 'Save a copy first...',  # bf_ui_forge.py:1035
    's8a0e97c788': "Don't show this again for this book",  # bf_ui_forge.py:1049
    's1f34843166': 'Top of the page',  # bf_ui_live.py:20
    's630daff4c4': 'Heading in the text',  # bf_ui_live.py:20
    's62d95e6153': "Your book's real pages show here once a book is imported.",  # bf_ui_live.py:165
    'sd74b1555fc': 'Where it stands in the text, on lines of its own.',  # bf_ui_pictures.py:31
    'sa392d591c7': 'The text goes on beside it. On a page without room for it, the text runs on and the picture waits for the next page.',  # bf_ui_pictures.py:32
    's9c1a22256d': "As beside it, but the words follow the picture's own outline. For a picture with a see-through or white background, or with an oval edge (Edges and looks).",  # bf_ui_pictures.py:34
    's5461d8b31c': 'The top or the bottom half of a page, with the text on the other half.',  # bf_ui_pictures.py:36
    's8e608c5be3': 'Alone on a page, inside the margins.',  # bf_ui_pictures.py:37
    's665b0c8860': 'Alone on a page, to the edges. The edges may be trimmed; home printers leave a thin white border.',  # bf_ui_pictures.py:38
    's6422e176fd': 'Half on a left-hand page, half on the right-hand page facing it. The text runs on until the next left-hand page.',  # bf_ui_pictures.py:39
    's9286b0bcaa': "Across the top of the chapter's first page, to the edges, with the chapter's title below it.",  # bf_ui_pictures.py:41
    's31fc13f417': "On the left-hand page facing the chapter's first page.",  # bf_ui_pictures.py:42
    's5be08697b1': "Below the chapter's last line. It gets a little smaller when that keeps it on the page.",  # bf_ui_pictures.py:43
    's9ae9b15395': 'Small, on a line of its own, like a section break.',  # bf_ui_pictures.py:44
    'sb8e54aec33': "Round the text of every page, behind it. Use a picture that is empty in the middle, or one of BookForge's own frames below.",  # bf_ui_pictures.py:45
    's9528fe45cf': "On the page this place in the text is printed on, under its words. The text doesn't move.",  # bf_ui_pictures.py:47
    's50805bd771': "On the page this place in the text is printed on, over its words. The text doesn't move, so make sure the picture covers nothing.",  # bf_ui_pictures.py:48
    's76801f770f': 'Outside edge',  # bf_ui_pictures.py:51
    's848b66d80f': 'At the fold',  # bf_ui_pictures.py:51
    's96d27860a3': 'Bottom of the page',  # bf_ui_pictures.py:52
    'sdef500d395': 'The whole book',  # bf_ui_pictures.py:53
    's6f53c0e6a6': 'This chapter',  # bf_ui_pictures.py:53
    's0740abec5f': 'No line',  # bf_ui_pictures.py:54
    's92f6270914': 'Thin line',  # bf_ui_pictures.py:54
    's8b15a90ae4': 'Medium line',  # bf_ui_pictures.py:54
    's0e72ad6e79': 'Thick line',  # bf_ui_pictures.py:54
    's4481948392': 'Nothing',  # bf_ui_pictures.py:56
    's427fbbc533': 'A dark band',  # bf_ui_pictures.py:56
    'sf3a57cc30e': 'A light band',  # bf_ui_pictures.py:56
    'sa1247aa90a': 'Picture type',  # bf_ui_pictures.py:173
    's732fe4e2ad': 'Replace picture...',  # bf_ui_pictures.py:174
    's2ebb22b3bc': 'Remove picture',  # bf_ui_pictures.py:176
    's527b77501f': 'Replace picture',  # bf_ui_pictures.py:216
    's1afc10426f': 'Your chapters run on (Continuous), so it prints in the text.',  # bf_ui_pictures.py:487
    'sb7152342a2': 'Size',  # bf_ui_pictures.py:499
    's255bb0702a': '% of the text width (the shape is always kept)',  # bf_ui_pictures.py:509
    's26528381ea': 'Side',  # bf_ui_pictures.py:523
    's53e1d8ba07': 'Room between it and the text',  # bf_ui_pictures.py:524
    's525f61b672': 'Where',  # bf_ui_pictures.py:526
    'sd5ce755327': 'To the edges of the page (its own edges may be trimmed)',  # bf_ui_pictures.py:527
    's2e807f736d': 'Room at the fold',  # bf_ui_pictures.py:531
    's6e34ca1cdf': 'in on each page',  # bf_ui_pictures.py:531
    's4397043ff1': "Glued pages (perfect binding) don't open flat, so the fold hides a strip of each page. Type how wide it is (try 0.2) and the picture goes on into it on both pages, so none of it is lost.",  # bf_ui_pictures.py:532
    's043f863b36': '% of the page',  # bf_ui_pictures.py:537
    'secfdfe76fb': 'Use it for every section break in the book',  # bf_ui_pictures.py:539
    's91b0658329': 'Frame',  # bf_ui_pictures.py:541
    's16b000f58e': "Distance from the page's edges",  # bf_ui_pictures.py:542
    's4a78f88a3c': 'On the pages of',  # bf_ui_pictures.py:543
    's8c94003da9': "Colour of BookForge's own frames",  # bf_ui_pictures.py:544
    's58efd9f941': 'From the left',  # bf_ui_pictures.py:546
    'sdb22155a88': 'From the top',  # bf_ui_pictures.py:547
    'sb827b8e7ea': 'Or drag it on the sample.',  # bf_ui_pictures.py:549
    'sa459afe5d3': 'Edges and looks',  # bf_ui_pictures.py:551
    's360dadd976': 'Words on the picture',  # bf_ui_pictures.py:553
    's71ea8fae70': 'Fades into the page',  # bf_ui_pictures.py:588
    's1c0dea6953': 'Length of the fade',  # bf_ui_pictures.py:589
    'sb65cebc99d': '% of its height',  # bf_ui_pictures.py:589
    's9fac0374f5': 'Soft edges',  # bf_ui_pictures.py:590
    's53b1745c3c': 'Rounded corners',  # bf_ui_pictures.py:591
    'sa4db0b504a': 'Oval',  # bf_ui_pictures.py:592
    's3b8f33df16': 'Line round it',  # bf_ui_pictures.py:593
    'sb31edffdf5': 'Colour of the line',  # bf_ui_pictures.py:594
    's1e7a0aea6f': 'Paler',  # bf_ui_pictures.py:595
    'sc53e4987af': 'Black and white',  # bf_ui_pictures.py:596
    'sa18b0db70d': 'White becomes paper (for drawings)',  # bf_ui_pictures.py:597
    'sacaef82d56': 'Behind the words',  # bf_ui_pictures.py:613
    's2c72c2d591': ' It may look soft in print; a larger picture would be sharper.',  # bf_ui_pictures.py:675
    's25863f89ed': "No sample: that picture isn't in the text any more.",  # bf_ui_pictures.py:697
    's67ee41ef8a': "The sample couldn't be made:",  # bf_ui_pictures.py:722
    's6e05d20ce7': 'Making the sample...',  # bf_ui_pictures.py:736
    's2d14b2867e': "That picture isn't in the text any more, so nothing was changed.",  # bf_ui_pictures.py:807
    'se5265816c2': 'No BookForge releases have been published yet.',  # bf_update.py:80
    's6b8f5a5f47': 'GitHub is limiting how often it can be asked right now. Please try again in an hour, or look at the releases page.',  # bf_update.py:82
    's84e81fbe62': "A secure connection to GitHub couldn't be made (the computer's security certificates may be out of date).",  # bf_update.py:88
    's95b7255f70': "GitHub couldn't be reached. Check your internet connection and try again.",  # bf_update.py:90
    's8a2401aa7a': "GitHub's answer couldn't be read. Please try again later.",  # bf_update.py:97
    'sa0ac58ffb7': 'The newest release has no version number BookForge understands.',  # bf_update.py:99
}

TEMPLATES = {
    'sccbd14fe49': "Make “{0}” automatically again, as BookForge makes it from your settings and the source?\n\nThe text and formatting you changed here are lost (Undo can't bring them back).",  # BookForge.py:1415
    's122c5adb3c': "Make “{0}” automatically again, as BookForge makes it from your settings?\n\nThe text and formatting you changed here are lost (Undo can't bring them back).",  # BookForge.py:1418
    's841e58dbad': '“{0}” is automatic again.',  # BookForge.py:1435
    's36833d85ec': 'Delete “{0}” and all its text from this book?\n\n(Your source file is not changed.)',  # BookForge.py:1451
    'sbfe1747c37': "Your edits to this chapter couldn't be applied ({0}).\n\nThey are still in the editor - nothing has been lost.",  # BookForge.py:1675
    's11d152c959': "Your edits to this page couldn't be applied ({0}).\n\nThey are still in the editor - nothing has been lost.",  # BookForge.py:1707
    'se2482fe568': 'p. {0} (typed)',  # BookForge.py:1760
    's0da8f2bfca': '{0} entries were taken off the contents page. Chapters stay in the book; Edit contents... (Book Structure) can show them again.',  # BookForge.py:1858
    'se4ea3e2516': '{0}  ·  {1} words  ·  {2}{3}',  # BookForge.py:1981
    'se44ac948e4': '  ·  not printed now: {0}',  # BookForge.py:1981
    's5eb9f84325': 'Chapter {0} of {1}  ·  {2} words  ·  Fonts show in their printed shape in the preview',  # BookForge.py:1987
    's51b5c1d4c4': '{0}.end+1c',  # BookForge.py:2225
    's4d08e627f3': "That picture can't be used: {0}.",  # BookForge.py:2695
    'sf606d18c4a': 'Replaced {0} time(s) in this chapter.',  # BookForge.py:2867
    'sb85edd9913': 'sheet {0}, first side',  # BookForge.py:3044
    's3a9bb47c66': 'sheet {0}, second side',  # BookForge.py:3044
    'sbb530f7878': 'sheet {0}, front (print first)',  # BookForge.py:3046
    'sa1bf78cf40': 'sheet {0}, back (print second)',  # BookForge.py:3046
    's358bf997ad': '“{0}” typeset with your current settings at {1} — exactly as the printing files will be. Nothing has been saved yet.',  # BookForge.py:3054
    'sf820b909bf': 'WARNING: {0}',  # BookForge.py:3059
    's7b5635ffd6': 'Preview — {0}',  # BookForge.py:3066
    's7ef17a5854': 'Book pages ({0})',  # BookForge.py:3077
    's6df7220764': 'Printing sheets ({0} sides)',  # BookForge.py:3079
    's5d6aa26f31': "This page couldn't be drawn in the preview ({0}: {1}).\n\nThe printing files are not affected. Details were saved to last_error.txt in {2}",  # BookForge.py:3213
    's6f0197763b': "This page couldn't be drawn in the preview ({0}: {1}).\n\nThe printing files are not affected. Details were saved to last_error.txt in ",  # BookForge.py:3215
    'sb75dc33f59': 'of {0}   —   {1}',  # BookForge.py:3229
    's666aecf53f': '{0}   (typed)',  # BookForge.py:3586
    's7f4165b9b0': 'Remove “{0}” from the contents?',  # BookForge.py:3830
    's6a21ddde01': 'Sheet {0} of {1}',  # BookForge.py:5221
    'saf1adc1969': 'signature {0} of {1}',  # BookForge.py:5223
    'saec3a21cab': 'Your {0} pages on the printer sheets, in printing order.',  # BookForge.py:5229
    's0a5c7ff7cb': 'Sheet {0} of {1} in its signature, counted from the middle.',  # BookForge.py:5241
    's8612ea5a4c': '{0} {1} (build {2}) — one-click book maker by {3}',  # BookForge.py:5269
    's81e22268b5': "“{0}” isn't a number",  # BookForge.py:5490
    's82cda3d855': 'The contents take about {0} pages.',  # BookForge.py:5621
    's7d89dca7c7': 'The contents fit on one page ({0}).',  # BookForge.py:5625
    'sa2bcacd3cc': "(Couldn't work out whether the contents fit: {0})",  # BookForge.py:5630
    's94845aba7e': '{0} after this preview was made, so these pages no longer show the book as it will print. Click “Update preview” (or Preview book) to see your changes.',  # BookForge.py:5650
    's9f7565a4f9': '{0}\n\n(On the Book Structure step.)',  # BookForge.py:5681
    's687304e748': '{0}\n\n(Page Design → Book size & pages)',  # BookForge.py:5687
    's282d15cc83': '{0}\n\n(Print & Export → Advanced output settings → Page placement)',  # BookForge.py:5692
    'se73749a71d': '{0}\n\n(Print & Export → Binding & imposition)',  # BookForge.py:5697
    'sa2ae3214d3': '{0}\n\n(Print & Export → Advanced output settings → Folding and cutting marks)',  # BookForge.py:5702
    's4726bae503': '{0}\n\n(Print & Export → Book cover)',  # BookForge.py:5707
    's80ab0d0ba9': '{0}\n\n(Page Design → Page numbers & headers)',  # BookForge.py:5712
    'sa449055aeb': "The custom printer paper size can't be used yet: {0}\n\n(Print & Export → Printer & paper)",  # BookForge.py:5720
    'sea49a74eef': '{0}\n\n(Print & Export → Printer & paper)',  # BookForge.py:5724
    's6be37ddc88': '{0} closed section(s) hold settings you changed: they are marked “changed”.',  # BookForge.py:6226
    's93780ba882': 'Step {0} of {1}',  # BookForge.py:6265
    's42b5f84c3e': '{0} chapters found.',  # BookForge.py:6408
    'sd5f4cc68f1': 'Last preview: {0} pages.',  # BookForge.py:6413
    's5d5064d955': 'First book walkthrough · {0} of {1}',  # BookForge.py:6448
    's1cc36c31ff': '{0} changed',  # BookForge.py:6595
    's7f26078b21': 'by {0}',  # BookForge.py:6628
    's80c0a433ef': 'PDF, {0} pages',  # BookForge.py:7577
    's39f461f8e0': '{0} chapters',  # BookForge.py:7580
    's132e1fde40': 'Project: {0}',  # BookForge.py:7605
    's4cad995575': '{0} words typed or pasted',  # BookForge.py:8022
    'sf0598cceab': 'A PDF of {0} pages, printed as they are.',  # BookForge.py:8079
    's34a38540a6': '{0} more notes in the Log.',  # BookForge.py:8099
    'sa1d6823482': 'Chapters 2–{0}',  # BookForge.py:8699
    's32317d78ec': 'Merge “{0}” into “{1}”?\n\nIts heading becomes a line of the text, where it was. Undo all changes brings the chapters back as they were read.',  # BookForge.py:9020
    'sdce397ae4f': '{0} chapters detected',  # BookForge.py:9066
    's491e97cd9e': 'Chapter {0} of {1}',  # BookForge.py:9090
    's84a0980e13': "The project couldn't be saved ({0}).\n\nYour edits are still open in BookForge - try saving somewhere else.",  # BookForge.py:9334
    'seea4dbc937': 'Project saved: {0}',  # BookForge.py:9339
    's8776e51a00': "That project can't be opened: {0}.",  # BookForge.py:9509
    'sf8cdfae871': 'Another project was opened ({0}). The preview is being made again for it…',  # BookForge.py:9527
    's491db4d228': 'Opened project {0} - {1} chapters.',  # BookForge.py:9529
    'secd50bd6dd': 'Roman numerals go up to {0}; a bigger page number prints as 1, 2, 3.',  # BookForge.py:9822
    'sd53a50a495': '⚠ {0} Until then the numbers print as 1, 2, 3.',  # BookForge.py:9858
    'sd2e50d321f': 'Pictures for page numbers {0}. Pages without a picture print their number as 1, 2, 3 (and BookForge says which). Sample: page {1} (“{2}”).',  # BookForge.py:9860
    's95df1b8698': "(Couldn't check the pictures: {0})",  # BookForge.py:9865
    'sebbecf551e': "That folder can't be used for page numbers:\n\n{0}\n\nThe folder needs one picture per digit, named 0.png, 1.png ... 9.png (PNG, JPEG, GIF, BMP or WebP; a transparent background works best).",  # BookForge.py:9894
    'sda6918c431': "That folder can't be used for page numbers:\n\n{0}\n\nIt needs one picture per page number, named the same way, e.g. 1.png, 2.png ... or cistercian_1.png, cistercian_2.png ...",  # BookForge.py:9913
    's23f7fd6851': 'Blank = {0}  (a folder per book is made inside)',  # BookForge.py:10749
    'sdf684a03b1': 'The first sheet that prints for a 16-page example with your settings ({0}), worked out by the imposition engine.',  # BookForge.py:10972
    's3aa224618c': 'Custom sizes 4, 4, 6 for a 40-page folio book: signatures of {0} sheets; the last one is completed with {1} blank pages.',  # BookForge.py:10986
    'sd8a9f51398': 'A 32-page folio book with 4 sheets per signature: {0} signatures of 4 folded sheets, seen from the top edge (the folds are at the bottom).',  # BookForge.py:10994
    'sd5113f4eb9': '{0} in your last preview (settings changed since)',  # BookForge.py:11171
    's58cf0cfce7': '{0} sheets each',  # BookForge.py:11187
    's9766f14ad2': '{0} sheet(s)',  # BookForge.py:11194
    's0659ca7838': '{0} signature(s)',  # BookForge.py:11196
    's1e7901df37': '{0} blank page(s) added',  # BookForge.py:11198
    's6ccf5d9e7b': '{0} in, measured',  # BookForge.py:11213
    'sce86d63373': '{0} in, estimated',  # BookForge.py:11213
    'sedcc522c84': '{0} file(s) with the same names are already in the folder; generating replaces them (see Save location).',  # BookForge.py:11223
    's2b5aa99b89': '{0} signature(s) of {1} sheet(s) each',  # BookForge.py:11243
    'sac51b89616': '{0} signature(s) of {1} sheets',  # BookForge.py:11244
    's41dbd5bc75': '{0}: {1} book pages on each side of a sheet',  # BookForge.py:11254
    's1e932338ed': 'Each printed sheet is folded {0} times, then holds {1} pages.',  # BookForge.py:11256
    's56b632fd3a': 'Standard signatures: up to {0} folded sheets nested together ({1} pages), as even as the page count allows.',  # BookForge.py:11263
    'se226080e43': 'Your {0} pages: {1} sheet(s)',  # BookForge.py:11287
    's29f1405a6d': 'Spine {0} in, as you measured it.',  # BookForge.py:11341
    's5068286360': 'Spine {0} in, estimated',  # BookForge.py:11342
    's4c3cba6c57': 'Estimated from your {0} pages and the paper.',  # BookForge.py:11343
    'sf02362b09c': 'The spine counts the {0} blank pages the imposition adds (padding and flyleafs): they are bound in too.',  # BookForge.py:11348
    's2d924d5ab2': 'Cover sheet: {0} x {1} in (back + spine + front).',  # BookForge.py:11351
    's75a33ea0dd': ' and {0} more',  # BookForge.py:11366
    's2f38aef1ac': 'Generating again asks before it replaces {0} file(s) with the same names:',  # BookForge.py:11368
    's6dc321d111': 'A 32-page example: {0} sheet(s), {1}.',  # BookForge.py:11512
    's08b16f8b93': 'The first sheet that prints, worked out by the imposition engine for your {0} pages.',  # BookForge.py:11535
    's3470468c44': 'Setup “{0}” used: {1} setting(s) changed on the Print & Export step.',  # BookForge.py:11559
    's6d7ea191cf': 'Saved {0}',  # BookForge.py:11893
    's6eb85665d7': 'Typography preset saved: {0}',  # BookForge.py:12276
    'sb331540606': "That file can't be read ({0}).",  # BookForge.py:12290
    's14862bb0e8': 'Typography preset applied: {0} settings from {1}. Nothing else was changed.',  # BookForge.py:12310
    'saa3455a1b4': '{0} - before Forgemaster.bookforge',  # BookForge.py:12647
    's1f766e6763': "The copy couldn't be saved ({0}).",  # BookForge.py:12657
    's2856b8a658': '★  Update: {0}',  # BookForge.py:13237
    's3585bb5a26': 'You have BookForge {0}.',  # BookForge.py:13270
    's50e9a2acf0': "The check didn't work ({0}).",  # BookForge.py:13297
    's253731ba22': 'You have BookForge {0}. {1}',  # BookForge.py:13316
    'sb40b6f9e61': 'You have BookForge {0}. ',  # BookForge.py:13316
    'sa05ac18c62': 'BookForge {0} is available',  # BookForge.py:13325
    'sb00fec234e': "You have {0}. The new version{1} can be downloaded from its release page. BookForge doesn't download or install anything itself.",  # BookForge.py:13326
    'sa61865d288': 'You have {0}; the newest published release is {1}{2}.',  # BookForge.py:13331
    's3475cd4f81': "What's new in {0}:",  # BookForge.py:13333
    'sf425440d33': "Delete BookForge's {0}?",  # BookForge.py:13516
    'sa755af8214': 'Done. The {0} were deleted.',  # BookForge.py:13531
    'sfc35e553d6': 'Included with BookForge (SIL Open Font License 1.1, licences ship with the program): {0} families.   Installed on this PC or in your fonts folder: {1}',  # BookForge.py:13566
    's1e4cd9ec46': '{0} families.',  # BookForge.py:13566
    'sec132149ea': 'Included with BookForge (SIL Open Font License 1.1, licences ship with the program): {0} families.   Installed on this PC or in your fonts folder: ',  # BookForge.py:13566
    'scf10fdacb0': '{0} {1} (build {2})\n{3}',  # BookForge.py:13586
    's42a17b0602': 'About {0}',  # BookForge.py:13649
    's6bfb875863': '{0} {1}  (build {2})',  # BookForge.py:13654
    'sb6c6bb73bf': "Made by {0}.  Free and open source (MIT License).\n\nTurns EPUBs, text and Word files into print-ready books with page numbers, contents, imposition and covers.\n\nIncludes {1} font families licensed under the SIL Open Font License 1.1 (original files from Google Fonts). Each font's licence ships with the program.\n\nBookForge's own files are kept in:\n{2}",  # BookForge.py:13656
    'sec52b8cc17': "Made by {0}.  Free and open source (MIT License).\n\nTurns EPUBs, text and Word files into print-ready books with page numbers, contents, imposition and covers.\n\nIncludes {1} font families licensed under the SIL Open Font License 1.1 (original files from Google Fonts). Each font's licence ships with the program.\n\nBookForge's own files are kept in:\n",  # BookForge.py:13656
    'sadcbf6158e': '{0} fonts included with BookForge + {1}',  # BookForge.py:13757
    's8ed6927c80': '{0} installed on this PC',  # BookForge.py:13757
    's93449c201f': '{0} fonts included with BookForge + ',  # BookForge.py:13758
    's7bc94a61d7': "The {0} file can't be used: {1}.",  # BookForge.py:13792
    'sf55a9d021a': "That font can't be used ({0}: {1}).",  # BookForge.py:13796
    'sde7bb1d3b8': "Make a font family from any font files (.ttf, .otf, .ttc, .woff). Choose one file and BookForge fills in the family's other styles from the same folder. Only Regular is required.\nTip: to use Medium weights, pick Medium as Regular and Medium Italic as Italic.\n\nIncluded with BookForge (free licence): {0}.\nCommercial fonts can't be included: {1} appear in the font lists automatically once installed on this PC (several come with Windows or Microsoft Office).",  # BookForge.py:13811
    's99fb5ef1ad': '{0}   (1 style)',  # BookForge.py:13829
    's90621b50ac': '{0}   ({1} styles)',  # BookForge.py:13829
    'sa1b9d54f40': "That file can't be used: {0}.",  # BookForge.py:13838
    's511ffe88fd': 'This file is the {0} style of "{1}", but you chose it for {2}. Use it for {3} anyway?',  # BookForge.py:13841
    'sb4783edbc1': 'Several files were dropped. BookForge makes one book at a time, so it used {0}.',  # BookForge.py:13971
    's4778ef6369': 'Printer paper size: {0} – {1}',  # BookForge.py:14040
    's96cd6d1e5b': ' The last valid custom size ({0}) is kept.',  # BookForge.py:14106
    'sd896dc1311': 'Finding the chapters again reads the source again and replaces the book, so these changes will be lost:\n\n{0}\n\nThe source itself is never changed. Continue?',  # BookForge.py:14291
    'sdd14f412c8': '• your changes to these pages read from the source: {0}',  # BookForge.py:14445
    'sba3b415d48': "The file can't be found any more:\n{0}\n\nClick Browse... to pick it again.",  # BookForge.py:14460
    's5ce771121e': 'Reading the source again replaces the book with what the source holds now, so these changes will be lost:\n\n{0}\n\nThe source itself is never changed. To keep this version, click No and use Save project... first.\n\nRead the source again?',  # BookForge.py:14476
    's0e6ef7b372': 'Read: a PDF of {0} pages, printed as they are.{1}',  # BookForge.py:14505
    's73b5bf2a60': 'Read: a PDF of {0} pages, printed as they are.',  # BookForge.py:14505
    's22a0331798': 'Read: {0} chapters. After changing the text or the file, press Re-read source.',  # BookForge.py:14517
    's2c382ab4ec': "This PDF's {0} pages will be printed as they are, so there are no chapters to check. To change its text or fonts, choose “Rebuild as an editable book” next to “PDF files” on the Import Book step.",  # BookForge.py:14531
    'se18d632cf6': '1 chapter will be printed, {0} left out.',  # BookForge.py:14569
    's654195c106': '{0} chapters will be printed, {1} left out.',  # BookForge.py:14570
    's165e520ace': '{0} chapters will be printed.',  # BookForge.py:14572
    's5f070ad271': "Both chapters have a page number typed for their contents entry:\n\n   “{0}”: {1}\n   “{2}”: {3}\n\nAfter merging, “{4}” has the only entry, so only one number can stay. (A typed number is only what the contents page prints; the chapter starts where the layout puts it.)\n\nYes = keep {5}\nNo = keep {6}\nCancel = don't merge",  # BookForge.py:14865
    's983c765ad7': "The page number typed for its contents entry ({0}) is kept: the contents page now prints it beside “{1}” (a typed number doesn't move the chapter).",  # BookForge.py:14898
    's10566c047c': 'Its contents entry keeps the page number you chose ({0}).',  # BookForge.py:14901
    's046edee52f': 'Its own contents changes ({0}) no longer apply.',  # BookForge.py:14905
    's1744629446': '“{0}” is now part of “{1}”. {2}',  # BookForge.py:14907
    's65c7018f83': '“{0}” is now part of “{1}”. ',  # BookForge.py:14907
    's6e1ebd82c7': 'Find the chapters again from the source? These changes will be lost:\n\n{0}',  # BookForge.py:14910
    's14e773029b': 'The source or the source settings changed after you edited the book.\n\nYes = keep your edited book (the changed source is not used)\nNo = read the source again; these changes will be lost:\n\n{0}',  # BookForge.py:14921
    's8fc1be1dd1': 'Generating the printing files stopped at this step: {0}.',  # BookForge.py:15070
    's0040b89e49': '{0} file(s) would be replaced and {1} removed.',  # BookForge.py:15115
    'saac8e281a9': '{0} file(s) would be replaced.',  # BookForge.py:15116
    's0f86218eb2': "The preview couldn't be made: {0}",  # BookForge.py:15179
    'sdce72a98d1': 'PDF ready: {0} pages, kept as they are. Click Preview book.',  # BookForge.py:15346
    's59b8af5c57': 'Found {0} chapters. Check the list, then click Preview book.',  # BookForge.py:15348
    'sb6498b25b4': 'The source was read, but {0}',  # BookForge.py:15353
    'sc5d1980d7d': 'Preview ready: {0} pages. Nothing has been saved yet.',  # BookForge.py:15374
    's86347db866': 'Finished! {0} file(s) saved in {1}',  # BookForge.py:15405
    'sb283439a8d': "Saved to:\n{0}\n\n{1}\n\nPrinting tips are in 'READ ME - printing notes.txt'.",  # BookForge.py:15418
    'sf7e5e070b1': "The preview couldn't be made (see the message), so the pages that were here are not shown: they were made before the latest changes.\n\n{0}",  # BookForge.py:15449
    's7f8317968f': '{0}\n\n(Details saved to last_error.txt in {1})',  # BookForge.py:15464
    'sc4b0eb4713': "A setting can't be used: {0}",  # BookForge.py:15581
    's3b612a0474': "Generating the printing files stopped at this step: {0}. Nothing was made: the files in the folder weren't changed.",  # BookForge.py:15589
    's44ebea92ce': "the PDF it was made from can't be found any more ({0}).",  # bf_build.py:43
    'sb5fd0b4c77': 'its chapters have no text or pictures{0}',  # bf_build.py:55
    's490c7c7d63': "There's nothing to print: {0}\n\nTo fix it, press Re-read source on the Import Book step to make the book again from the source, bring left-out chapters back with Skip / include on the Chapters & Contents step, or use Undo in Book Editor.",  # bf_build.py:61
    's424b1bab4e': 'Note: {0} chapter(s) have no text, so only their title is printed: {1}.',  # bf_build.py:75
    's1e22244a37': "WARNING: the front cover picture wasn't found ({0}), so it was left out.",  # bf_build.py:102
    's1b78cc4893': "WARNING: the back cover picture wasn't found ({0}), so it was left out.",  # bf_build.py:102
    'sf56235588b': 'WARNING: front cover picture: {0}. It was left out.',  # bf_build.py:106
    'scbb0e58ac1': 'WARNING: back cover picture: {0}. It was left out.',  # bf_build.py:106
    's2951b1ce30': "The PDF wasn't found: {0}",  # bf_build.py:118
    's4ca567c2d1': "Blank pages you added: {0} at the beginning and {1} at the end (part of the book's pages, with no page number; signature padding is separate).",  # bf_build.py:154
    'sf06ab442fa': "Blank pages you added: {0} at the beginning (part of the book's pages, with no page number; signature padding is separate).",  # bf_build.py:157
    'sf119f6dda0': "Blank pages you added: {0} at the end (part of the book's pages, with no page number; signature padding is separate).",  # bf_build.py:159
    's81d713b1d2': 'page {0} (the back of the front cover picture)',  # bf_build.py:177
    'sf62b08e291': 'page {0} (left-hand page left blank so the next chapter starts on a right-hand page)',  # bf_build.py:179
    'sb1b43f73fb': 'pages {0} (left-hand pages left blank so the next chapter starts on a right-hand page)',  # bf_build.py:182
    'sa3c266bfc5': "Blank pages in the book on purpose (counting every page of the print PDF): {0}. They are part of the book's pages, not signature padding.",  # bf_build.py:184
    'sb1e23525ba': 'Not in these files: {0}. The bookplate page you edited is a print page: it is in the print PDF and the Word document.',  # bf_build.py:202
    'sc243a7dee7': 'Not in these files: {0}. The bookplate page you edited is a print page: it is in the print PDF.',  # bf_build.py:202
    'saf0f1d8c3d': 'Not in these files: {0}. The Notes pages you edited are lined pages for writing on, for print only.',  # bf_build.py:207
    's5e5f28f263': 'These files have no page numbers because their text reflows: {0}. The page numbers typed in Edit contents are only in the print PDF and the Word document.',  # bf_build.py:212
    's64326f2b2c': 'These files have no page numbers because their text reflows: {0}. The page numbers typed in Edit contents are only in the print PDF.',  # bf_build.py:212
    's3401b42d3a': 'These files list only the words of the contents entries: {0}. Their fonts, bold, colours and space above are in the print PDF and the Word document.',  # bf_build.py:217
    's27f7dd7b38': 'These files list only the words of the contents entries: {0}. Their fonts, bold, colours and space above are in the print PDF.',  # bf_build.py:217
    's9195f92835': "{0} blank page(s) added after the book's last page to complete the last sheet",  # bf_build.py:271
    'sde003d4545': "{0} blank page(s) added after the book's last page to complete the last signature",  # bf_build.py:273
    's6643ac236f': 'the book needs {0} of the {1} custom signature sizes, so only those are made',  # bf_build.py:276
    'sb1b14dd6ff': 'the custom sizes are used in order, the last one ({0} sheets) again for the rest',  # bf_build.py:279
    's39980451b4': "{0} page space(s) on the sheets left empty after the book's last page",  # bf_build.py:282
    's12a7cb63b8': 'flyleafs: {0} blank page(s) at the beginning and {1} at the end',  # bf_build.py:284
    'scb030753b0': 'signature {0} has no book pages, only flyleaf or padding pages (blank on purpose)',  # bf_build.py:288
    's0459b6f023': 'signature {0} has no book pages, only flyleaf pages (blank on purpose)',  # bf_build.py:288
    's850cee45cd': 'signatures {0} have no book pages, only flyleaf or padding pages (blank on purpose)',  # bf_build.py:292
    'sb4800234c6': 'signatures {0} have no book pages, only flyleaf pages (blank on purpose)',  # bf_build.py:292
    's22db51abe1': "“{0}” wasn't made completely: the file is missing, empty or unreadable.",  # bf_build.py:448
    's553afd6974': "Removed {0} signature file(s) of an earlier build that this build doesn't make.",  # bf_build.py:610
    's21aafc79be': 'Book: {0}  {1}',  # bf_build.py:630
    'sfed5e26a5c': '(a PDF of {0} pages, kept as they are)',  # bf_build.py:630
    'sfaa359428c': '({0} chapters)',  # bf_build.py:630
    's4f63e6b66b': "“{0}” is the book's source file, so this file was saved as “{1}” instead: making the book never overwrites its source.",  # bf_build.py:643
    'scedb87117f': '{0} {1} pages at {2} x {3} in.',  # bf_build.py:661
    's281adac0b8': 'Print PDF: {0} pages, book page size {1} x {2} in, {3}',  # bf_build.py:665
    's6629b2403c': 'Contents fitted on one page: {0}.',  # bf_build.py:690
    's0df680bc2f': 'Imposed for binding ({0}): {1} sheet(s) of {2} printer paper, printed {3} x {4} in; {5} signature(s) of {6} sheet(s) each.',  # bf_build.py:723
    's4f6f451e30': 'Imposed for binding ({0}): {1} sheet(s) of {2} printer paper, printed {3} x {4} in; {5} signature(s) of {6} sheets.',  # bf_build.py:727
    's6892cc1823': 'Imposed for binding ({0}): {1} sheet(s) of {2} printer paper, printed {3} x {4} in; small-format layout.',  # bf_build.py:731
    'sa9a8b9d5ef': 'Folding: {0}',  # bf_build.py:745
    's2d5b58f4dd': 'Cover: {0} x {1} in total (back + spine + front). Trim size {2} x {3} in.',  # bf_build.py:769
    's2b99dc7ae3': 'Spine {0} in, estimated from your paper thickness ({1} mm a sheet): measure your printed pages and type the real width on the Print & Export step.',  # bf_build.py:775
    's4b3829fb91': 'Spine {0} in, estimated from your paper thickness ({1} in a sheet): measure your printed pages and type the real width on the Print & Export step.',  # bf_build.py:775
    'se73039c6fc': 'Spine {0} in, estimated from {1}: measure your printed pages and type the real width on the Print & Export step.',  # bf_build.py:781
    'se02840044e': '{0}: skipped - a PDF kept as it is has no editable text. Choose “Rebuild as an editable book” for PDFs on the Import Book step to make one.',  # bf_build.py:803
    's6865f020b5': "{0}: not made, because the PDF's pages were kept as they are.",  # bf_build.py:805
    's220735ccd9': 'Writing {0}...',  # bf_build.py:808
    's0d61a12c22': "Note: the folding guide and the test sheet couldn't be made ({0}). The book's own files are not affected.",  # bf_build.py:831
    'se5901f8f98': '{0}: type a whole number from 0 to {1}.',  # bf_core.py:157
    'sd2299d216b': '{0}: use a whole number of pages (0 to {1}), not {2}.',  # bf_core.py:162
    's9c9922e44a': "{0}: “{1}” isn't a whole number of pages (0 to {2}).",  # bf_core.py:167
    's0857cecda3': "{0}: the number of pages can't be negative.",  # bf_core.py:170
    'sa319a3a5df': '{0}: at most {1} pages.',  # bf_core.py:172
    's130649d67c': 'Paper thickness: type the thickness of one sheet in {0} (for example {1}).',  # bf_core.py:252
    's582e4d929b': "Paper thickness: {0} {1} a sheet can't be right - paper is between 0.001 and 0.05 in (0.025 and 1.27 mm) a sheet. Measure ten sheets together and divide by ten.",  # bf_core.py:255
    's5b93973e4c': '{0}: type a number from {1} to {2}.',  # bf_core.py:279
    's4fe37cbaf7': "Custom book page {0}: “{1}” isn't a number of inches.",  # bf_core.py:297
    's3abde46f84': 'Custom book page {0} must be between {1} and {2} inches (it is {3}).',  # bf_core.py:299
    's3fa8f385cc': "Book language: looks like {0} ({1}) - its chapter and part words are used too. If that's wrong, choose the book's language on the Chapters & Contents step.",  # bf_core.py:1607
    's56b37e3a1d': "“{0}” isn't a pattern BookForge can use ({1}{2}). Check its brackets, or use Chapter words instead - they need no pattern.",  # bf_core.py:1683
    's4d0b95be6f': ' at character {0}',  # bf_core.py:1683
    'sa97acf074e': 'Headings with no text under them were left out: {0}. Untick “Drop empty chapters” on the Import Book step to keep them.',  # bf_core.py:2380
    's6381743c06': "About {0} words before the first chapter aren't in the book: tick “Keep text before the first chapter” on the Import Book step to keep them.",  # bf_core.py:2384
    'sa1f7309006': "{0} part(s) of this e-book aren't in its reading order (often notes or extras), so they were left out.",  # bf_core.py:2735
    'saf6f00f2d1': "WARNING: {0} part(s) of this e-book are missing from its file, so they couldn't be read.",  # bf_core.py:2737
    'sb2a4e40a52': 'WARNING: {0} picture(s) of this e-book are missing from its file.',  # bf_core.py:2739
    's245859c30a': "can't be read ({0})",  # bf_core.py:2905
    's42235b3edc': "This page has {0} picture(s). They aren't printed: tick “Include pictures from the source” on the Import Book step to print them.",  # bf_core.py:2952
    'sa4e4189dd1': 'A picture ({0}) is damaged: only the part of it that can be read is printed.',  # bf_core.py:2963
    'sea76539e7f': 'picture {0}.png',  # bf_core.py:2963
    'sc6bee3723c': "WARNING: {0} picture(s) couldn't be included: {1}{2}",  # bf_core.py:2975
    's2d736ae06f': 'WARNING: {0} have no Unicode letter BookForge knows and were left out - check the text where Word showed them.',  # bf_core.py:3786
    'sd502f1c7c2': "Word: about {0} word(s) of hidden text were left out (Word doesn't print them either).",  # bf_core.py:3789
    's13f1ba2f4f': 'Word: {0} footnote(s) follow the paragraph with their number{1}.',  # bf_core.py:3792
    's35ccf42433': '; {0} endnote(s) are at the end of the book',  # bf_core.py:3792
    's60c42a8500': "This file has {0} picture(s). They aren't printed: tick “Include pictures from the source” on the Import Book step to print them.",  # bf_core.py:4894
    's560b8e9dcf': "This text file isn't saved as UTF-8: it was read as {0}. If letters look wrong, save it as UTF-8 (“Save As” > Encoding: UTF-8 in most editors) and read it again.",  # bf_core.py:4973
    'sb0976c4b1e': "Page design: the font {0} couldn't be used; the book's font is used instead.",  # bf_design.py:530
    's60de03080f': "Page design: the picture {0} can't be read, so it isn't printed.",  # bf_design.py:621
    's652f6948f5': "Page design: a {0} item couldn't be drawn ({1}).",  # bf_design.py:1007
    's525578a63b': '{0}% wide',  # bf_edit.py:170
    'sa68a2e8bd0': "the file can't be read ({0})",  # bf_edit.py:314
    's7ece57c0d7': 'the book inside it is damaged ({0})',  # bf_edit.py:323
    's88615872da': '{0}: {1} sheet(s) of paper',  # bf_flow.py:103
    'se803d17575': '{0} signature(s) ({1} sheets)',  # bf_flow.py:106
    's7ff7b55514': '{0} blank page(s) finish the last sheet',  # bf_flow.py:109
    's6e3bd95e2c': 'spine about {0} in',  # bf_flow.py:112
    's9db3ef5acd': '{0} blank page(s) finish the last sheet. {1} page(s) fewer, or {2} more, would need none ({3}: {4} pages to a sheet).',  # bf_flow.py:150
    's0e96da7f54': "A chapter's last page has {0} line(s) or fewer (pages: {1}).",  # bf_flow.py:156
    'saa25988e76': 'Facing pages whose text ends more than {0} line(s) apart (pages: {1}).',  # bf_flow.py:167
    's4fc8db298b': "Pages less than {0} % full that don't end a chapter (pages: {1}).",  # bf_flow.py:179
    's27d28811f8': "Pages with nothing printed that the layout didn't plan (pages: {0}).",  # bf_flow.py:184
    's1da493923f': 'Right-hand page starts add {0} blank page(s).',  # bf_flow.py:189
    's119d66705b': 'A page number over a picture, a table or a drop cap (pages: {0}).',  # bf_flow.py:196
    'sf115ae44f2': "A design item in front of the book's text (pages: {0}).",  # bf_flow.py:199
    's05b2542f71': 'Pages that needed their whole text area, so they have no number (pages: {0}).',  # bf_flow.py:202
    'sf55ee074c0': 'Chapter titles made smaller to fit their box (pages: {0}).',  # bf_flow.py:205
    'sfb113355be': 'Running headers cut at 70 characters (pages: {0}).',  # bf_flow.py:208
    'sbaab0c13e4': 'A field with nothing to print there, such as {{part}} before the first part (pages: {0}).',  # bf_flow.py:211
    'se5e1229672': '{0} or more lines in a row ending with a hyphen (pages: {1}).',  # bf_flow.py:216
    's1b9f28ff47': 'Book flow: {0}{1}',  # bf_flow.py:228
    's2c42a3d49b': 'the same number of pages as the last preview{0}',  # bf_flow.py:242
    's0e56412b18': '{0} page(s) since the last preview{1}',  # bf_flow.py:243
    's5119a3bb81': "The pattern should end with the pictures' file type, e.g. .png (or {0}).",  # bf_folio.py:104
    'sa6fa4d1c7d': '{0}–{1} (1 picture)',  # bf_folio.py:171
    's0e457086ed': '{0}–{1} ({2} pictures)',  # bf_folio.py:171
    's42d3e8f5b0': 'the first missing number is {0}',  # bf_folio.py:179
    's64c241d6c2': "“{0}” isn't there",  # bf_folio.py:196
    's752c5d3039': "“{0}” isn't a picture BookForge can read ({1})",  # bf_folio.py:198
    's75f1023336': '“{0}” is an empty picture',  # bf_folio.py:201
    's7a8419da52': '“{0}” is too big for a page number ({1} x {2} pixels; at most {3} on a side)',  # bf_folio.py:203
    'saea62ecc61': "The digit pictures' folder isn't there: {0}",  # bf_folio.py:216
    'sba88f36611': "The digit pictures' folder can't be read ({0}).",  # bf_folio.py:220
    's0b61dddc7a': 'Missing digit picture: {0} (the folder needs a picture for each digit, 0.png to 9.png).',  # bf_folio.py:233
    's056b6eed20': 'Missing digit pictures: {0} (the folder needs a picture for each digit, 0.png to 9.png).',  # bf_folio.py:235
    'sbf398946ae': "The number pictures' folder isn't there: {0}",  # bf_folio.py:272
    's8baba8c40f': 'No pictures in that folder are named like “{0}” (pattern {1}). Check the file-name pattern.',  # bf_folio.py:278
    's691e0d36de': '{0}: type a number from 0 to 100.',  # bf_folio.py:310
    'sb7afb0197c': "{0}: “{1}” isn't a number. Type a number from 0 to 100.",  # bf_folio.py:314
    'sb6071234ed': '{0}: {1} is outside the page. Type a number from 0 to 100.',  # bf_folio.py:316
    'sa27e765696': 'The middle of the number sits {0} in ({1} % of the page width) from the spine on every page - left and right pages mirror each other - and {2} in ({3} % of the page height) from the top.',  # bf_folio.py:393
    'sf4f44bea68': 'The middle of the number sits {0} in ({1} % of the page width) from the left edge of every page - not mirrored - and {2} in ({3} % of the page height) from the top.',  # bf_folio.py:395
    's896b9eed15': '{0} (saved in the project)',  # bf_folio.py:440
    's335c23a806': "Page numbers: the digit pictures' folder can't be used ({0}) - the copies saved in the project were used.",  # bf_folio.py:441
    'secc6921ae6': 'Page numbers: {0} The page numbers were printed in Arabic numerals (1, 2, 3) instead.',  # bf_folio.py:445
    's8e0b84edc8': "The number pictures' folder isn't there ({0}).",  # bf_folio.py:460
    'sfb17a2175f': 'Page numbers: {0}. The page numbers were printed in Arabic numerals (1, 2, 3) instead.',  # bf_folio.py:462
    's97cfbeb581': 'Page numbers: Roman numerals go up to {0} (MMMCMXCIX), so page numbers {1} were printed in Arabic numerals.',  # bf_folio.py:577
    's1ba8184c90': 'Page numbers: Roman numerals go up to {0} (MMMCMXCIX), so page number {1} was printed in Arabic numerals.',  # bf_folio.py:577
    's2f8f6585d6': 'Page numbers: no usable picture for page numbers {0} (file name like “{1}” in {2}; pictures go up to {3}) - they were printed in Arabic numerals.',  # bf_folio.py:582
    'sb4c5d7a694': 'Page numbers: no usable picture for page number {0} (file name like “{1}” in {2}; pictures go up to {3}) - it was printed in Arabic numerals.',  # bf_folio.py:582
    'sbc784c7ec3': 'Page numbers: no usable picture for page numbers {0} (file name like “{1}” in {2}) - they were printed in Arabic numerals.',  # bf_folio.py:588
    'sa2f9fcfbbf': 'Page numbers: no usable picture for page number {0} (file name like “{1}” in {2}) - it was printed in Arabic numerals.',  # bf_folio.py:588
    's0a4e7de256': 'Word document: {0}. The print PDF and the printing sheets have them as chosen.',  # bf_folio.py:723
    's39413fa299': 'Prepared the included font "{0}" (first use only - it is saved for next time).',  # bf_fonts.py:568
    'sf4cb32a331': 'WARNING: couldn\'t prepare the included font "{0}" ({1}).',  # bf_fonts.py:571
    's02cb42ee69': 'WARNING: the included font "{0}" is missing from this copy of BookForge, {1}.',  # bf_fonts.py:573
    's049e9b5705': 'Note: "{0}" has no {1} style; the nearest real style is used (nothing is faked).',  # bf_fonts.py:577
    's2c26fa684e': 'WARNING: couldn\'t use the font "{0}" ({1}), {2}.',  # bf_fonts.py:582
    's58a1fc59a2': 'WARNING: the regular file for your font "{0}" is missing, {1}.',  # bf_fonts.py:588
    'sdd2239ec1c': 'WARNING: the {0} file(s) of your font "{1}" can\'t be found any more.',  # bf_fonts.py:592
    'se608f240ef': 'Note: your font "{0}" has no {1} style; the nearest real style is used.',  # bf_fonts.py:595
    'sb2da70d703': 'WARNING: font "{0}" isn\'t installed on this PC, {1}.',  # bf_fonts.py:599
    's645e44552f': 'Preparing the font "{0}" for PDFs: it has very many characters, so this takes some minutes (first use only)...',  # bf_fonts.py:610
    's71ecaa13a3': 'Prepared the font "{0}" for PDFs in {1} s (first use only - it is saved for next time).',  # bf_fonts.py:613
    'sf9612bfd38': "The source file isn't there any more: {0}.",  # bf_forge.py:285
    's5710d5c35a': '{0} chapter(s) have a title and no text.',  # bf_forge.py:326
    's5b97d5ba5d': 'The title looks like a file name: “{0}”.',  # bf_forge.py:360
    's0669f674de': 'Use “{0}” as the title.',  # bf_forge.py:364
    'se559e08268': 'The dedication is long ({0} characters) for a dedication page.',  # bf_forge.py:384
    's0e1194b61e': 'The contents page lists {0} chapter(s).',  # bf_forge.py:408
    's51416e580c': 'The book has {0} chapters and no contents page.',  # bf_forge.py:414
    'sfce6e56bac': "{0} page number(s) typed in Edit contents aren't the pages the chapters start on.",  # bf_forge.py:431
    'sb345d4e11a': '{0} blank pages finish the last sheet of paper.',  # bf_forge.py:447
    's2e3b97e95d': 'Make them {0} lined notes pages.',  # bf_forge.py:450
    's5685e6aefa': 'BookForge found one chapter in {0} words.',  # bf_forge.py:462
    'sdfb84636b3': '{0} chapter title(s) are used more than once (“{1}”).',  # bf_forge.py:471
    's32c7881ff9': '{0} chapter title(s) are longer than a running header holds.',  # bf_forge.py:479
    's7901a4e900': "The printing sheets shrink the book's pages to {0} % of their size.",  # bf_forge.py:516
    'sf67038c6e3': "The printing sheets enlarge the book's pages to {0} % of their size.",  # bf_forge.py:519
    's902722e004': 'Use the book page size {0}: the sheets print it at its own size.',  # bf_forge.py:530
    'sf945b31316': 'The margins leave a block of text only {0} × {1} in big on a {2} × {3} in page.',  # bf_forge.py:579
    's3190ed8bf8': 'Set the margins to {0} in inside, {1} in outside, {2} in at the top and {3} in at the bottom.',  # bf_forge.py:582
    'sce1312a4c9': "The printing sheets' own margins shrink the pages to {0} % of their size (without them: {1} %).",  # bf_forge.py:605
    's043df058cb': 'The inside margin is {0} in on the printed page; a glued book of {1} pages needs about {2} in.',  # bf_forge.py:627
    'sa2af1cdd9f': 'The inside margin is {0} in on the printed page; a sewn book of {1} pages needs about {2} in.',  # bf_forge.py:629
    's2c6fdf8c61': 'Set the inside margin to {0} in.',  # bf_forge.py:633
    's4a1062226c': 'The top margin is {0} in on the printed page.',  # bf_forge.py:639
    'sef6fc544f6': 'The bottom margin is {0} in on the printed page.',  # bf_forge.py:640
    's0cf44cec4e': 'The outside margin is {0} in on the printed page.',  # bf_forge.py:641
    's024c255a61': 'Set it to {0} in.',  # bf_forge.py:645
    's00af041b8d': 'The body text is {0} pt.',  # bf_forge.py:676
    's3744ab12ce': 'Set Body size to {0} pt.',  # bf_forge.py:680
    's3c8dfbfeef': 'Set Body size to {0} pt (or keep it for large print).',  # bf_forge.py:687
    's5ff79c73a5': 'Lines hold about {0} characters.',  # bf_forge.py:700
    's6f6e5ca65d': 'Set Body size to {0} pt (about {1} characters a line).',  # bf_forge.py:707
    'sf0a866cb7a': 'The line spacing is {0}.',  # bf_forge.py:715
    's86ca6d475f': 'Set Line spacing to {0}.',  # bf_forge.py:718
    'sbacadc61c6': "Words are hyphenated by {0} rules in a book that isn't in that language.",  # bf_forge.py:753
    's7d082286a6': 'Hyphenate by {0} rules.',  # bf_forge.py:755
    's62e97b4b31': '{0} item(s) of the odd page design are off the page.',  # bf_forge.py:806
    's46a2903847': '{0} item(s) of the even page design are off the page.',  # bf_forge.py:807
    's88a3560cdd': '{0} item(s) of the chapter title page design are off the page.',  # bf_forge.py:808
    's2d5120d239': 'Page {0} ends a chapter with only a line or two.',  # bf_forge.py:857
    'sd04ba25498': 'Run page {0} {1} line(s) long (a flow fix) to take them back.',  # bf_forge.py:859
    's6f8e2b96d2': 'The text of facing pages {0} and {1} ends at different heights.',  # bf_forge.py:871
    'sf99959dd23': 'Run page {0} one line long (a flow fix).',  # bf_forge.py:873
    's059dfb926b': 'Starting chapters on right-hand pages adds {0} blank pages.',  # bf_forge.py:879
    'sb7dda6b947': '{0} page(s) have three or more lines in a row ending with a hyphen.',  # bf_forge.py:888
    's4387a35589': 'Hyphenate only words of {0} letters or more.',  # bf_forge.py:892
    'sf82c077c7b': '{0} page(s) have nothing on them.',  # bf_forge.py:894
    'sd48104d6c7': "{0} single-page change(s) aren't used: their page moved.",  # bf_forge.py:944
    'seddabe2cc1': '{0} picture(s) print at fewer than {1} pixels per inch (as low as {2}).',  # bf_forge.py:995
    's0951a81d03': '{0} animated picture(s) print as one still frame.',  # bf_forge.py:1002
    'se68e988430': 'Signatures of {0} sheets are too thick to fold flat in this paper ({1} in).',  # bf_forge.py:1047
    'sa1d901bc5c': 'Use {0} sheets per signature.',  # bf_forge.py:1050
    'se5a78c788c': 'One booklet of {0} sheets is too thick to fold and staple.',  # bf_forge.py:1055
    's8d542c5600': 'Use signatures of {0} sheets (bound together).',  # bf_forge.py:1060
    'sf022c9bdfd': 'The measured spine ({0} in) is far from the estimate for this paper and page count ({1} in).',  # bf_forge.py:1100
    's4717141cd8': "A check couldn't run ({0}).",  # bf_forge.py:1118
    'se8a2616c1b': 'The source has {0} picture(s) besides its cover; they are left out.',  # bf_forge.py:1280
    's78d93132f6': 'Chapter numbers skip or go back {0} time(s) (first at Chapter {1}).',  # bf_forge.py:1320
    'sbf9e74ea84': "Your font file isn't there any more: {0}.",  # bf_forge.py:1382
    's020241da03': 'Chapter titles ({0} pt) are smaller than the text ({1} pt).',  # bf_forge.py:1403
    'sa9b48f73e4': 'Set Chapter title size to {0} pt.',  # bf_forge.py:1406
    'sa5e2d30d06': 'Hyphenate by {0} rules (the lines fill without big gaps).',  # bf_forge.py:1420
    's0eefd78376': 'Justified lines of about {0} characters with hyphenation off.',  # bf_forge.py:1427
    's2f8c71299d': '{0} signatures and no signature marks.',  # bf_forge.py:1490
    's02fd6e311a': '{0} sewing stations on a {1} in spine.',  # bf_forge.py:1501
    'sd2d3185f26': 'Use {0} sewing stations.',  # bf_forge.py:1504
    's4351ade6f2': 'The front cover picture has {0} × {1} pixels: about {2} pixels per inch on the cover.',  # bf_forge.py:1533
    'se2dbac4559': 'Forgemaster: {0} change(s), {1} thing(s) left.',  # bf_forge.py:1827
    's23267d6d10': 'Forgemaster changed: page {0} (a flow fix).',  # bf_forge.py:1830
    'seb3557c3c9': 'Forgemaster removed {0} flow fix(es) whose page moved.',  # bf_forge.py:1832
    'saaba8868b3': 'Forgemaster changed: {0}: {1} → {2}.',  # bf_forge.py:1838
    'sd78a9f1ed5': 'Forgemaster left: {0}',  # bf_forge.py:1840
    's0b9f23286f': 'Print the book PDF ({0} pages) double-sided, or the odd and then the even pages.',  # bf_forge.py:1850
    'saab0c36b1e': 'Paper: {0} sheet(s) of {1} paper ({2}), and a few spare.',  # bf_forge.py:1876
    'sb8fb4682f7': '{0} signature(s): keep them in order (the signature marks on their spines make a diagonal line).',  # bf_forge.py:1880
    'saeb8cbd2a7': '{0} signature(s): keep them in order.',  # bf_forge.py:1882
    'seb47698e05': 'Sewing: {0} stations, at the sewing marks.',  # bf_forge.py:1886
    'sd783681f67': "{0} word(s) in small letters aren't in BookForge's word list ({1}).",  # bf_forge.py:1910
    's54867633db': 'The subtitle is long ({0} characters).',  # bf_forge.py:2053
    's987c1308b0': "The files of {0} of your fonts aren't there any more ({1}).",  # bf_forge.py:2073
    'sca2f7ae8b0': 'Headings inside chapters ({0} pt) are bigger than chapter titles ({1} pt).',  # bf_forge.py:2095
    'scebde051d1': 'Set Sub-heading size to {0} pt.',  # bf_forge.py:2098
    's74643743d9': 'Drop capitals are {0} lines tall.',  # bf_forge.py:2101
    's8c7d5184b4': 'Chapters start {0} in down the page, more than half its text area.',  # bf_forge.py:2112
    's7b89f73626': 'Start them {0} in down.',  # bf_forge.py:2115
    's46df1d0283': 'Text flows {0} pt from the page number.',  # bf_forge.py:2151
    's8657b07386': 'The front cover picture is a different shape from the cover: filling it trims about {0} % of the picture.',  # bf_forge.py:2211
    's6ee821d627': 'The outer sewing stations are {0} in from the head and tail.',  # bf_forge.py:2224
    's34cadb7109': '{0} flyleaf(s) at each end: {1} blank pages before the first page and {2} after the last.',  # bf_help.py:406
    's9817d46c6c': 'Your margins on a spread (inside {0} in, outside {1} in): the inside margins, shaded, meet at the spine.',  # bf_help.py:437
    'se766a5c18a': "Solid edge: the trim (your book page size, {0} × {1} in). Dashed line: where bleed would go - BookForge doesn't add it.",  # bf_help.py:453
    'sa5831f62e9': '{0} ({1} × {2} inches)',  # bf_impose.py:173
    'see63853a1e': '{0} ({1} × {2} points)',  # bf_impose.py:175
    'sd86d361882': '{0} ({1} × {2} cm)',  # bf_impose.py:177
    'sb237fd711b': '{0} ({1} × {2} mm)',  # bf_impose.py:178
    's424a3264fe': 'Custom printer paper size: unknown unit “{0}”.',  # bf_impose.py:198
    's13db077c1a': 'Custom printer paper {0}: {1}.',  # bf_impose.py:204
    's7183f3b30f': 'Custom printer paper {0} must be more than 0 (it is {1}).',  # bf_impose.py:208
    'sc3fdd2447d': 'Custom printer paper {0} is too small: at least 1 point ({1} {2}).',  # bf_impose.py:210
    's40a44166f9': 'Custom printer paper {0} must be at most {1} {2} (it is {3}).',  # bf_impose.py:213
    's71f43fe14e': 'Custom signature sizes: no sizes typed. {0}',  # bf_impose.py:258
    's0ffafce916': "Custom signature sizes: “{0}” isn't a whole number of sheets from 1 to {1}. {2}",  # bf_impose.py:262
    's69f5e589e3': "Guillotine marks ({0} pt clear of the ink of every page): cut at most {1} pt from the fold at the fore-edge, {2} pt from the head edge and {3} pt from the tail edge of each page's space - one cut for the whole sewn book. The marks are on the outside of each signature's outer sheet; the spine is never cut.",  # bf_impose.py:851
    'sbdfb6928b1': 'Guillotine marks ({0} pt clear of the ink of every page): cut the fore-edge at most {1} pt from the fold.',  # bf_impose.py:857
    's8c86bfe0a9': "Guillotine marks ({0} pt clear of the ink of every page): cut the head at most {1} pt from the head edge of each page's space.",  # bf_impose.py:860
    's84ee78aea0': "Guillotine marks ({0} pt clear of the ink of every page): cut the tail at most {1} pt from the tail edge of each page's space.",  # bf_impose.py:863
    's7524dfc1c2': 'Guillotine marks: no fore-edge mark - the ink comes to {0} pt from the paper edge at the fore-edge (pages: {1}), less than the {2} pt clearance. Cutting the fore-edge would cut into those pages.',  # bf_impose.py:870
    's3fb3c22a5f': 'Guillotine marks: no head mark - the ink comes to {0} pt from the paper edge at the head (pages: {1}), less than the {2} pt clearance. Cutting the head would cut into those pages.',  # bf_impose.py:874
    's152b8bde6b': 'Guillotine marks: no tail mark - the ink comes to {0} pt from the paper edge at the tail (pages: {1}), less than the {2} pt clearance. Cutting the tail would cut into those pages.',  # bf_impose.py:878
    's243c713c11': "WARNING: Guillotine marks: the head cut line is {0} pt from the head edge, but the kettle stitch is {1} pt from it, so cutting at the line would cut the sewing thread. Make the clearance bigger, or the sewing marks' “Distance from ends” bigger.",  # bf_impose.py:887
    'sccd9a9fde2': "WARNING: Guillotine marks: the tail cut line is {0} pt from the tail edge, but the kettle stitch is {1} pt from it, so cutting at the line would cut the sewing thread. Make the clearance bigger, or the sewing marks' “Distance from ends” bigger.",  # bf_impose.py:894
    's803cbb3b5d': '{0}: type a number of points.',  # bf_impose.py:922
    's7cab47b0f0': '{0}: type a number of points (0 for none).',  # bf_impose.py:929
    's590b6d3e40': "{0}: “{1}” isn't a number of points.",  # bf_impose.py:933
    's45319c82de': "{0}: “{1}” isn't an ordinary number of points.",  # bf_impose.py:935
    's6232f1161c': '{0} must be between {1} and {2} points (it is {3}).',  # bf_impose.py:937
    'sd330a6613e': 'The margins leave no room for the pages: each page has {0} × {1} pt on the sheet, and the margins take {2} pt across and {3} pt down. Make the margins smaller.',  # bf_impose.py:1035
    'sd16f53564d': "Page placement: small layout, every page {0} × {1} pt (scale {2}); page scaling, position, margins and offsets don't apply to small layouts.",  # bf_impose.py:1115
    's687052a335': 'Page placement: {0}, snug against the binding edge; source page {1} × {2} pt, on the sheet {3} × {4} pt (scale {5} × {6}) in a {7} × {8} pt space; margins fore-edge {9}, binding {10}, top {11}, bottom {12} pt; offsets {13} pt toward the fore-edge, {14} pt toward the top.',  # bf_impose.py:1119
    's11185e13d1': 'Page placement: {0}, centered; source page {1} × {2} pt, on the sheet {3} × {4} pt (scale {5} × {6}) in a {7} × {8} pt space; margins fore-edge {9}, binding {10}, top {11}, bottom {12} pt; offsets {13} pt toward the fore-edge, {14} pt toward the top.',  # bf_impose.py:1124
    's7fea638e80': "Pages don't fit their space on the sheet: they stick out by up to {0} pt, so that part is cut off (nothing is printed over the neighbouring pages).{1}",  # bf_impose.py:1155
    's28f5f16492': 'Pages run into the margins by up to {0} pt (they still fit their space on the sheet).{1}',  # bf_impose.py:1158
    'sb145f2432e': 'The one-sheet zine holds 8 pages (flyleafs included), so {0} of the {1} pages are left out: it ends at page {2}. Use another layout, or a page range, for a longer book.',  # bf_impose.py:1241
    's33f6e6f622': 'Note: {0}',  # bf_impose.py:1244
    'sc3667c8064': 'Guillotine marks: {0} mark(s) had no room in the strip that the cut removes (the cut line is right at the paper edge there), so they were left out.',  # bf_impose.py:1428
    'sa6a954c9ee': 'The back sides are moved {0} mm sideways and {1} mm up or down, as you measured with Check my printer.',  # bf_impose.py:1445
    'sdfee64f4af': "“{0}” is the book's source file, so this file was saved as “{1}” instead.",  # bf_impose.py:1475
    's00b5b61e63': "Tesseract couldn't be started ({0}). {1}",  # bf_ocr.py:162
    's115562a010': "Tesseract (the free OCR program BookForge uses to read scanned pages) isn't installed on this computer. {0} Then read the PDF again.",  # bf_ocr.py:185
    'sbcb1cb019a': "Tesseract has no data for the language “{0}”, so it can't read these pages. Installed: {1}. Add that language to Tesseract, or choose another OCR language on the Import Book step. {2}",  # bf_ocr.py:191
    's3507baf344': 'OCR: {0} scanned page(s) were read before with the same language ({1}) - that text is used again.',  # bf_ocr.py:229
    'scdaa73248e': 'OCR: reading the words of {0} scanned page(s) with Tesseract ({1}). This takes a few seconds a page.',  # bf_ocr.py:232
    's92d05997ac': 'Recognizing text (OCR): page {0} of {1}',  # bf_ocr.py:265
    'sb39414cebe': "Tesseract couldn't read the scanned pages ({0}). The PDF wasn't changed.",  # bf_ocr.py:282
    's34d58f09e0': "WARNING: OCR: Tesseract couldn't read page(s) {0} ({1}); they stay scanned pictures.",  # bf_ocr.py:283
    'sc9901fdb02': 'OCR: {0} page(s) read. OCR can misread letters - check the text.',  # bf_ocr.py:293
    's4a1a715437': "Some characters aren't in the chosen font, so they were drawn with: {0}",  # bf_pdf.py:390
    's4170563b7c': "Emoji: {0} different emoji drawn as colour pictures from {1} (all of this book's emoji).",  # bf_pdf.py:398
    's9d7056c185': 'Emoji: {0} different emoji drawn as colour pictures from {1} (some).',  # bf_pdf.py:401
    's773858ef2e': 'Note: {0} joined emoji (e.g. {1}) are drawn as their separate parts.',  # bf_pdf.py:405
    's95c6389e7d': 'Note: {0} joined emoji (e.g. {1}) are drawn as their separate parts - the colour emoji font has no picture for them.',  # bf_pdf.py:407
    's8cbfc3fed2': "WARNING: {0} character(s) aren't in any installed font and may show as boxes: {1}",  # bf_pdf.py:410
    'sbe9c93717c': 'page {0} of {1} (pass {2}: putting the page numbers in the contents)',  # bf_pdf.py:1583
    'sb4f803eaa7': 'Page {0}: something is too big for the page, even on a page of its own. Try smaller text, titles or numbers, smaller margins or a bigger page.{1}',  # bf_pdf.py:1825
    's9a67ab5b79': ' It comes before: {0}',  # bf_pdf.py:1825
    's13fd8003a7': "Page {0} can't be laid out with these settings (it never got finished). Try smaller text or titles, or a bigger page. It stopped at: {1}",  # bf_pdf.py:2143
    'sb14d6146fc': 'pages {0} of the book (counting every page of the print PDF) have nothing printed on them, and no setting asked for a blank page there. Check the print PDF and the imposed files before printing; an empty chapter, or a chapter or page with only space in it, can cause this.',  # bf_pdf.py:2307
    's8fb473c691': 'page {0} of the book (counting every page of the print PDF) has nothing printed on it, and no setting asked for a blank page there. Check the print PDF and the imposed files before printing; an empty chapter, or a chapter or page with only space in it, can cause this.',  # bf_pdf.py:2310
    'sdc1037d976': 'line spacing {0} pt',  # bf_pdf.py:3023
    's1e6f53b236': 'type {0} pt',  # bf_pdf.py:3025
    'se1ea09de09': 'so it will keep its normal look over {0} pages',  # bf_pdf.py:3033
    's3f075bc2f8': 'so it keeps its normal look over {0} pages',  # bf_pdf.py:3037
    's5423ebdb9f': "Fit contents on one page: the contents list is too long for one page. Even at its most compact readable look (tighter spacing, type down to {0} pt) it would need about {1} pages, {2}, as without this option (nothing is left out). To get it onto one page: shorten long chapter titles, hide entries you don't need there (Edit contents), or choose a bigger book page or smaller margins. Or untick “Fit contents on one page” if more contents pages are fine.",  # bf_pdf.py:3040
    'sdd53cde2d8': 'Margins are too large for this book page size: they leave {0} × {1} inches for the text, and at least 1.5 × 2 inches is needed. Make the margins smaller (Page Design step).',  # bf_pdf.py:3255
    's8005ca717d': "A picture ({0}) couldn't be used and was left out.",  # bf_pdf.py:3493
    's02d59eac8d': 'Front cover picture: {0}.',  # bf_pdf.py:3572
    's59dbe5d439': "Contents: designed - the list's type is made smaller ({0} %) so it fits its box.",  # bf_pdf.py:3754
    's7b84f5ee27': 'Contents: designed - the list continues on {0} pages with the same design.',  # bf_pdf.py:3756
    's863dff5b97': "Contents: spacing tightened so the last {0} entries don't sit alone on a page.",  # bf_pdf.py:3778
    's7b42983dd2': 'Contents: fitted on one page ({0}).',  # bf_pdf.py:3804
    'scb947eb860': "{0} more pictures couldn't be used and were left out.",  # bf_pdf.py:4717
    's11576ecc1f': 'Chapter title pages: {0} chapter title(s) were printed smaller to fit their boxes ({1}). Make the boxes bigger in the page designer to print them at their size.',  # bf_pdf.py:4732
    'sca2443a383': 'Page numbers: the text flows around the numbers inside the text area on {0} page(s), {1} pt clear of them. The Word file, e-book, web page and text file have no fixed pages, so this is in the print PDF and the printing sheets only.',  # bf_pdf.py:4737
    's2fb35c86b2': 'Page numbers: on {0} page(s) there was less than {1} in of room beside the number, so the text continues below it there (no text beside the number).',  # bf_pdf.py:4743
    's28e10a6659': "Page numbers: these pages have no number (pages: {0}): a picture on a page of its own, or something that can't be split or moved (a tall picture or table row), needed the whole text area there.",  # bf_pdf.py:4754
    'sc0eb1ee36c': 'Footnotes: {0} at the foot of the page their paragraph ends on, {1} at the foot of the next page (there was no room left). The e-book, Word file and web page keep them after their paragraph.',  # bf_pdf.py:4763
    'sc1f7e3f074': 'Footnotes: {0} at the foot of the page their paragraph ends on. The e-book, Word file and web page keep them after their paragraph.',  # bf_pdf.py:4767
    'sa08d8239a4': 'Footnotes: {0} note(s) longer than two fifths of a page follow their paragraph instead.',  # bf_pdf.py:4770
    'sa2c2f95e6f': 'Footnotes: the text flows around the page numbers inside the text area, so the {0} footnote(s) follow their paragraph.',  # bf_pdf.py:4772
    's4931a42f13': '{0} animated picture(s) (GIF) are printed as one still frame - the first one that shows something. The e-book and the web page keep the animation.',  # bf_pdf.py:4779
    'saef5693f93': "Some paragraphs' indents were wider than the page leaves room for, so they were made smaller: the text keeps at least {0} in of width.",  # bf_pdf.py:4782
    's0daab74538': 'Contents: {0} very long title(s) are shortened on the contents page (“{1}...”); the chapter itself keeps the whole title.',  # bf_pdf.py:4788
    's28e44772ba': 'Hyphenation: {0}{1}',  # bf_pdf.py:4792
    'sf39e4b61a3': "Flow fixes: {0} flow fix(es) aren't used, because no page starts with their words now (made on pages: {1}). Forgemaster can make them again.",  # bf_pdf.py:4811
    'sdfa2315937': "Single pages: {0} page change(s) aren't used, because their words now start a page on the other side (made on pages: {1}). Page designs → Single pages: Apply mirrored, Apply as it is, or Remove.",  # bf_pdf.py:4815
    'sac8831ab1b': "Single pages: {0} page change(s) aren't used, because no page starts with their words now (made on pages: {1}). Page designs → Single pages shows the page that holds them.",  # bf_pdf.py:4819
    's61997406ea': 'Contents: you typed page {0} for “{1}” - it starts on page {2}. (Edit contents > Page number, empty = automatic.)',  # bf_pdf.py:4851
    'sec0cc079ff': "This PDF can't be read - it may be damaged or not really a PDF ({0}).",  # bf_pdfin.py:87
    's4fc465ab03': "This PDF can't be read - it may be damaged ({0}).",  # bf_pdfin.py:139
    's125a243020': 'Note: {0} page(s) were a different size or shape from the rest and were scaled to fit {1} x {2} in (nothing was stretched).',  # bf_pdfin.py:184
    'sb5ae420ad2': 'This PDF looks like scanned pictures of pages, so there is no text in it to edit. Choose “Keep the pages as they are” to print it as it is, or let BookForge read its words with Tesseract, a free OCR program. {0} Then tick “Recognize text in scanned pages (OCR)” on the Import Book step.',  # bf_pdfin.py:1047
    'sb39840efb9': 'PDF: left out {0} running head / page number line(s).',  # bf_pdfin.py:1077
    'saab61fe436': 'PDF: left out {0} running head(s) repeating a chapter title.',  # bf_pdfin.py:1123
    'sa72d028e02': 'PDF: page {0} looks like a contents page and was left out.',  # bf_pdfin.py:1239
    's3e1367c0d8': 'PDF: {0} footnote(s) placed after the paragraph with their marker.',  # bf_pdfin.py:1467
    'sf49b9029fa': "PDF: {0} footnote(s) placed after the paragraph with their marker. WARNING: {1} note(s) whose marker wasn't found in the text (page(s) {2}) stay after that page's text - check them.",  # bf_pdfin.py:1471
    's4be0e5c6be': "PDF: the text of {0} page(s) comes from OCR (a hidden text layer over scanned pages). BookForge used that text{1}. OCR can misread letters - check the text. Pictures that are part of a scanned page can't be taken out of it: choose “Keep the pages as they are” to print such pages exactly as they look.",  # bf_pdfin.py:1476
    'sa4ca88157c': " and left the {0} page scan(s) out, so the words aren't printed twice",  # bf_pdfin.py:1476
    'sdce98d5f5f': 'PDF: {0} page background(s) (an even paper colour or texture under the text) left out.',  # bf_pdfin.py:1482
    's892e905cad': 'PDF: {0} picture(s) have words printed on them in the PDF; those words follow the picture as text - check them.',  # bf_pdfin.py:1484
    's2a5a335a5e': 'PDF: {0} page(s) had no text (scans or drawings) and were kept as pictures: page(s) {1}.',  # bf_pdfin.py:1489
    'sd8b28aa3de': 'WARNING: {0} page(s) of this PDF have no text - scans or drawings - and are left out of the book: page(s) {1}. Tick “Include pictures from the source” to keep them as pictures, run the PDF through an OCR program to get their words, or choose “Keep the pages as they are”.',  # bf_pdfin.py:1492
    'sdf2e02046d': "PDF: drawings made of lines and shapes (charts, diagrams, table borders) on page(s) {0} aren't brought into the book - only their words are. Choose “Keep the pages as they are” to print such pages exactly.",  # bf_pdfin.py:1498
    's9ea2dcf95f': "PDF: read {0} pages{1}. Check the chapters and text - PDFs don't store paragraphs, so BookForge rebuilt them from the line positions.",  # bf_pdfin.py:1501
    's3e5ab956aa': ', {0} picture(s)',  # bf_pdfin.py:1501
    'sec00deb4b3': 'Pictures: {0} across two pages (pages: {1}).',  # bf_picflow.py:667
    'see4c0ee826': 'WARNING: a picture in front of the text may cover words (pages: {0}). Check these pages in the preview.',  # bf_picflow.py:674
    'sae283baf7b': "the picture couldn't be opened ({0})",  # bf_pictures.py:295
    'sd83d0625b5': "the PDF's own pages, {0} × {1} pt",  # bf_placement.py:78
    'sa101dce37d': '{0} × {1} pt',  # bf_placement.py:80
    's333690566f': '{0} – {1} × {2} pt',  # bf_placement.py:86
    's9c115d95b9': '{0} × {1} pt (landscape)',  # bf_placement.py:96
    's04bb79423c': '{0} × {1} pt (portrait)',  # bf_placement.py:96
    's64e2a96143': '{0} (1 row × {1} columns)',  # bf_placement.py:103
    's2e3cef3edd': '{0} ({1} rows × {2} columns)',  # bf_placement.py:103
    's8eb7ef664e': 'PAGE {0}',  # bf_placement.py:114
    'sbf9afc8d02': '{0} × {1} (small layouts keep the proportions)',  # bf_placement.py:118
    'sf9a60a6504': 'x {0}, y {1} pt (bottom left corner)',  # bf_placement.py:120
    's628204e4e8': 'Yes, {0}°',  # bf_placement.py:123
    's9bd4bfc714': '{0}, snug against the binding edge',  # bf_placement.py:130
    'saec6af1786': '{0}, centered',  # bf_placement.py:130
    'sb8cf6dbbaa': 'x {0}, y {1} pt (bottom left corner of the page)',  # bf_placement.py:134
    's2ec9a117d5': 'fore-edge {0}, binding {1}, top {2}, bottom {3} pt',  # bf_placement.py:135
    'se5d50b7a59': '{0} pt toward the fore-edge, {1} pt toward the top',  # bf_placement.py:137
    's7dc532c4d4': 'The page sticks out of its space by up to {0} pt: that part is cut off in the PDF.',  # bf_placement.py:144
    'sf2d37c65a2': 'The page runs into the margins by up to {0} pt.',  # bf_placement.py:148
    's3207f7fefe': "The pages couldn't be set: {0}",  # bf_placement.py:483
    's81651c96ed': "Showing the book's {0} pages as they will print.",  # bf_placement.py:490
    'sc1bd2c0b9d': 'sheet {0} of signature {1}',  # bf_placement.py:554
    'sdaf04695e9': 'Side {0} of {1} — {2}, first side — {3} × {4} pt — shown at {5} pixels per inch',  # bf_placement.py:558
    's30c0b9d8f0': 'Side {0} of {1} — {2}, second side — {3} × {4} pt — shown at {5} pixels per inch',  # bf_placement.py:561
    's2ed04da404': "The design couldn't be saved: {0}.",  # bf_ui_design.py:2865
    's1909a3e784': '{0} x {1} pixels.',  # bf_ui_pictures.py:661
    'sac21fa6dae': ' Printed about {0} in wide ({1} dpi).',  # bf_ui_pictures.py:673
    'sf36cc10244': 'GitHub answered with an error ({0}). Please try again later.',  # bf_update.py:84
}
