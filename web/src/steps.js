// The seven steps of BookForge and the settings on them, with the words of the desktop app (so its translations fit).
// A field: [setting, label, kind, {o: its choices, h: a hint, if: shown when, min, max, step, u: the unit, cb: a tick box's own line}]
"use strict";
const AT3 = ["Centered", "Left", "Right"], is = (k, ...v) => (s) => v.includes(s[k]), on = (k) => (s) => !!s[k];
const CUSTOM_NO = is("pn_position", "Custom position"), PICNO = (s) => /images/.test(s.pn_numerals);
const STEPS = [
  { id: "src", name: "Import Book", head: "Import your book", lead: "Choose your source file and let BookForge prepare the text, images and chapters.", cards: [
    { t: "Choose a source", s: "Pick your book's file, or paste its text.", own: "source" },
    { t: "Import summary", s: "What BookForge found in your source", own: "found" },
    { t: "Source options", s: "How BookForge uses a PDF, and what it brings over from the source besides the words.", f: [
      ["pdf_mode", "PDF files:", "sel", { h: "Keep the pages as they are: the PDF's own pages are printed exactly as they look. Rebuild as an editable book: the text is read out of the PDF, so you can edit it and change its fonts, sizes and page size." }],
      ["include_images", "Include pictures from the source", "check", { h: "Prints the source's pictures where they are in the text (EPUB, Word, web pages, Markdown and rebuilt PDFs). Off: the words only." }],
      ["keep_format", "Keep the source's own fonts, sizes, colours and alignment", "check", { h: "Keeping the source's look: words the source set in another font, size or colour, and centred, right-aligned or indented paragraphs, look that way in the book too. Normal text follows your Page Design settings. Works for Word, EPUB/HTML and rebuilt PDF files." }]] },
    { t: "Text cleanup & section breaks", s: "What BookForge leaves out or keeps while it reads the source. The file itself is never changed. A change is used the next time the source is read.", shut: true, f: [
      ["strip_gutenberg", "Remove Gutenberg / Standard Ebooks / AO3 boilerplate", "check", { h: "Leaves out the licence and notes that Project Gutenberg and Standard Ebooks add, and the AO3 site around a saved work page." }],
      ["skip_contents", "Skip the source's own contents list", "check", { h: "Leaves out the book's own contents page. BookForge makes its own (Book Structure step)." }],
      ["skip_cover", "Skip cover-image page", "check", { h: "EPUB: leaves out the first page when it holds only a picture (usually the cover)." }],
      ["keep_front_text", "Keep text before the first chapter", "check", { h: "Keeps text that comes before chapter 1, such as a note with no chapter heading. Off: it is left out." }],
      ["drop_empty", "Drop empty chapters", "check", { h: "Leaves out chapters that have a heading but no text." }],
      ["preserve_breaks", "Keep line breaks inside paragraphs (poetry)", "check", { h: "Text files and pasted text: keeps each line of a poem or song on its own line instead of joining them into one paragraph." }],
      ["scene_markers", "Markers this text uses", "text", { h: "Comma-separated. Any paragraph that is just one of these becomes a centred section break." }],
      ["scene_symbols", "Also treat lines made only of symbols (~~~, ***, •••) as section breaks", "check"]] }] },

  { id: "info", name: "Book Details", head: "Book Details", lead: "Set the title, author, credits and optional introductory pages.", cards: [
    { t: "Book information", s: "Used on the title page and in the e-book, Word and web page files. Leave a box blank to use the source's own.", f: [
      ["title", "Title", "text", { ph: "title" }], ["subtitle", "Subtitle", "text", { ph: "subtitle" }], ["author", "Author line", "text", { ph: "author" }],
      ["credit", "Extra credit line", "text", { ph: "credit", h: "e.g. \"Translated by Edgar Taylor\"  or  \"Illustrated by ...\"" }]], own: "edit:title", own_t: "Edit the title page with formatting..." },
    { t: "Dedication", s: "Optional. A short personal message, on a page of its own after the title page.", f: [
      ["dedication", "", "area", { h: "Type it here. A blank line starts a new paragraph. Leave the box empty and there is no dedication page." }]], own: "edit:dedication", own_t: "Edit with formatting..." },
    { t: "Additional front page", s: "Optional. An introduction, a note about the author or this edition... with its own heading.", f: [
      ["note_title", "Heading", "text"], ["note_place", "Place it", "sel", { o: ["After contents", "Before contents"] }], ["note_text", "", "area"]], own: "edit:note", own_t: "Edit with formatting..." }] },

  { id: "front", name: "Book Structure", head: "Book Structure", lead: "Choose which pages come before and after the chapters, and how the contents page looks.", cards: [
    { t: "Beginning of the book", f: [
      ["title_page", "Title page", "check"],
      ["bookplate", "Bookplate (“This book belongs to”)", "sel", { o: ["On title page", "Separate page", "None"], h: "A line for the owner's name, with a rule under it." }],
      ["bookplate_text", "Bookplate wording", "text", { if: (s) => s.bookplate !== "None" }],
      ["toc", "Contents page", "check"],
      ["blank_pages_start", "Blank pages at the beginning", "num", { min: 0, max: 500, step: 1, h: "Before everything else. No page numbers or running heads." }]], own: "design:title,contents" },
    { t: "Contents page", s: "How the contents page looks. Its entries come from the chapters; Edit contents changes them one by one.", if: on("toc"), f: [
      ["toc_title", "Contents heading", "text"], ["toc_numbers", "Numbers in front of titles", "sel", { o: ["None", "Number (1.)", "Chapter N:"] }],
      ["toc_case", "Contents title case", "sel", { o: ["As written", "Title Case", "UPPERCASE"] }], ["toc_spacing", "Contents spacing", "sel"],
      ["toc_entry_size", "Entry text size (pt)", "num", { min: 0, max: 36, step: .5, h: "0 = automatic" }], ["toc_num_size", "Page number size (pt)", "num", { min: 0, max: 72, step: 1, h: "0 = automatic" }],
      ["toc_dots", "Dot leaders ( ........ 12 )", "check"], ["toc_one_page", "Fit contents on one page", "check"],
      ["-", "Your own look (the PDF and its preview). 0 and “Same as...” keep the automatic look."],
      ["toc_font", "Entry font", "font", { o: ["Same as body text"] }], ["toc_num_font", "Page number font", "font", { o: ["Same as the entries"] }],
      ["toc_entry_gap", "Space between entries (pt)", "num", { min: 0, max: 72, step: .5, h: "0 = from Contents spacing" }], ["toc_indent", "Indent for each level (in)", "num", { min: 0, max: 3, step: .05, h: "0 = 0.3 in" }],
      ["toc_title_font", "Heading font", "font", { o: ["Same as headings", "Same as body text"] }], ["toc_title_size", "Heading size (pt)", "num", { min: 0, max: 120, step: .5, h: "0 = chapter title size" }],
      ["toc_title_gap", "Space under the heading (pt)", "num", { min: 0, max: 144, step: 1, h: "0 = 20 pt" }], ["toc_num_pos", "Page number place", "sel"],
      ["toc_leader", "Leader (with Dot leaders on)", "sel", { if: on("toc_dots") }], ["toc_leader_char", "My own leader character", "text", { if: (s) => s.toc_dots && s.toc_leader === "My own character" }]], own: "contents", own_t: "Edit contents..." },
    { t: "End of the book", f: [
      ["the_end", "“THE END”", "check"],
      ["notes_pages", "Lined “Notes” pages", "num", { min: 0, max: 20, step: 1, h: "Pages with a “Notes” heading and lines to write on, after the last chapter." }],
      ["blank_pages_end", "Blank pages at the end", "num", { min: 0, max: 500, step: 1, h: "After everything else. No page numbers or running heads." }]] },
    { t: "Special source options", s: "For AO3 and FanFicFare downloads: their work info, summary and author's notes. Ordinary books aren't affected.", shut: true, f: [
      ["fic_info", "Work info (rating, fandom, tags...)", "sel", { o: ["Leave out", "Add a work info page"] }], ["fic_summary", "Story summary", "sel", { o: ["Add a summary page", "Leave out"] }],
      ["an_mode", "Author's notes", "sel", { o: ["Set apart (smaller, indented)", "Keep as written", "Leave out", "Collect at the end of the book"], h: "Also removes AO3's \"Please drop by the Archive and comment\" line. Ordinary books aren't affected." }]] },
    { t: "Text & formatting of these pages", s: "Opens the page in Book Editor, to change its words, fonts, sizes, bold, italics, colours and alignment.", own: "sections" }] },

  { id: "chap", name: "Chapters & Contents", head: "Chapters & Contents", lead: "Review chapter detection, organize your text and customize the table of contents.", cards: [
    { t: "Detected chapters", own: "chapters" },
    { t: "Chapter detection", f: [
      ["split_mode", "How chapters are marked in your text", "sel", { o: "split" }],
      ["custom_regex", "My own pattern", "text", { h: "(e.g. ^Part \\d+)", if: is("split_mode", "Custom pattern") }],
      ["line_paragraphs", "In text files, a new paragraph starts at", "sel", { o: ["Auto", "Blank line between paragraphs", "Each line is a paragraph"] }]], own: "again" },
    { t: "Chapter words and the book's language", s: "For books in other languages, or with their own words for chapters and parts.", shut: true, f: [
      ["book_language", "Book language", "sel", { h: "Auto: the book's own language (an EPUB says it) or a guess from its letters; that language's chapter words are used too. English books are read as before." }],
      ["lang_words", "use its chapter words", "check"], ["chapter_words", "My chapter words", "text"],
      ["part_words", "My part words", "text", { h: "Any language, separated by commas (e.g. Глава, Capítulo, Chapitre). A line of its own that starts with one - and then a number, a word or a title - starts a chapter or a part; # stands for the number (第#章, #. Kapitel), * for a word in front (* Bölüm). Then click Find chapters again." }]], own: "langwords" },
    { t: "Table of contents", s: "Its entries come from these chapters. Edit contents renames, hides, reorders and adds entries and takes your own page numbers, without changing the chapters.", own: "contents", own_t: "Edit contents..." }] },

  { id: "lay", name: "Page Design", head: "Page Design", lead: "Set your trim size, margins, typefaces, chapter headings and page numbering.", cards: [
    { t: "Page designs", s: "Lay out the page each chapter starts on and the book's odd and even pages once each - the page number anywhere, the chapter's title, words, pictures and lines - and every page uses its design.", own: "design:chapter,page_odd,page_even" },
    { t: "Book size & pages", f: [["page_size", "Book page size", "sel"], ["custom_w", "Custom width", "num", { min: 2, max: 17, step: .25, if: is("page_size", "Custom") }], ["custom_h", "Custom height", "num", { min: 2, max: 17, step: .25, if: is("page_size", "Custom") }]], own: "pagesize" },
    { t: "Margins & spacing", s: "Inches. The inside margin leaves extra room for the spine and glue.", two: true, f: [
      ["margin_top", "Top margin", "num", { min: .2, max: 3, step: .05 }], ["margin_bottom", "Bottom margin", "num", { min: .2, max: 3, step: .05 }],
      ["margin_inner", "Inside (spine) margin", "num", { min: .2, max: 3, step: .05 }], ["margin_outer", "Outside margin", "num", { min: .2, max: 3, step: .05 }],
      ["indent", "Paragraph indent (in)", "num", { min: 0, max: 1.5, step: .05 }], ["para_space", "Space between paragraphs (pt)", "num", { min: 0, max: 24, step: 1 }]] },
    { t: "Fonts & typography", f: [
      ["font_family", "Body text font", "font"], ["body_size", "Body size (pt)", "num", { min: 6, max: 30, step: .5 }], ["line_spacing", "Line spacing", "num", { min: 1, max: 2.5, step: .05, h: "x font size" }],
      ["heading_font", "Titles & headings font", "font", { o: ["Same as body text"] }], ["dropcap_font", "Drop cap font", "font", { o: ["Same as headings", "Same as body text"] }],
      ["align", "Alignment", "sel", { o: ["Justified", "Left"] }], ["verse_style", "Poems / verse", "sel", { o: ["Centered italic", "Indented"] }],
      ["heading_bold", "Bold titles and headings", "check"], ["first_para_indent", "Indent the first paragraph of each chapter", "check"]], own: "fonts" },
    { t: "Chapter styling", f: [
      ["chapter_start", "Each chapter starts on", "sel", { o: ["New page", "Right-hand page", "Continuous"] }], ["chapter_label", "Chapter number line", "sel", { o: ["None", "Chapter 1", "Chapter One", "CHAPTER I", "1", "I"] }],
      ["title_case", "Chapter title case", "sel", { o: ["As written", "Title Case", "UPPERCASE"] }], ["title_size", "Chapter title size (pt)", "num", { min: 10, max: 60, step: 1 }],
      ["sub_size", "Sub-heading size (pt)", "num", { min: 8, max: 40, step: .5 }], ["ornament", "Ornament under chapter titles", "check"], ["drop_cap", "Drop cap (large first letter) in each chapter", "check"],
      ["drop_cap_lines", "Drop cap height (lines)", "num", { min: 2, max: 5, step: 1, if: on("drop_cap") }],
      ["drop_cap_quote", "Chapter opens with a quote", "sel", { o: ["Hang the quote in the margin", "Quote at text size before the letter", "Make the quote big too", "No drop cap when a chapter opens with a quote"], if: on("drop_cap") }],
      ["scene_break", "Section breaks print as", "sel", { o: ["Keep the source's own", "* * *", "*", "~ ~ ~", "# # #", "Blank space"] }]] },
    { t: "Page numbers & headers", f: [
      ["pn_position", "Position", "sel", { o: ["Bottom center", "Bottom left", "Bottom right", "Bottom outside", "Top center", "Top left", "Top right", "Top outside", "Middle outside edge", "Custom position", "None"] }],
      ["pn_custom_x", "Across (% from the spine)", "num", { min: 0, max: 100, step: 1, h: "0 = spine, 100 = outside", if: CUSTOM_NO }], ["pn_custom_y", "Down (% from the top)", "num", { min: 0, max: 100, step: 1, h: "0 = top, 100 = bottom", if: CUSTOM_NO }],
      ["pn_custom_mirror", "Mirror on facing pages", "check", { if: CUSTOM_NO }],
      ["pn_inside", "When the number is inside the text area:", "radio", { if: CUSTOM_NO, o: [["margin", "Not allowed: keep it in a margin"], ["over", "The text goes through it (the number prints over the text)"], ["around", "The text flows around it"]] }],
      ["pn_wrap_clear", "Clearance around the number (pt)", "num", { min: 0, max: 72, step: 1, if: (s) => CUSTOM_NO(s) && s.pn_custom_wrap }], ["pn_wrap_min", "Narrowest text beside it (in)", "num", { min: .5, max: 6, step: .1, h: "less: the text goes below it", if: (s) => CUSTOM_NO(s) && s.pn_custom_wrap }],
      ["pn_style", "Style", "sel", { o: ["Rule above", "Plain", "Dashes"] }], ["pn_numerals", "Numerals", "sel"],
      ["pn_digits_dir", "Digit pictures (0.png to 9.png)", "pics", { kind: "digits", if: is("pn_numerals", "Custom digit images (0-9)") }], ["pn_glyphs_dir", "Number pictures", "pics", { kind: "glyphs", if: is("pn_numerals", "Custom whole-number images") }],
      ["pn_glyph_pattern", "File names", "sel", { o: ["{number}.png", "{number:3}.png", "{number:4}.png", "cistercian_{number}.png"], if: is("pn_numerals", "Custom whole-number images") }],
      ["pn_img_height", "Picture height (pt)", "num", { min: 0, max: 72, step: .5, h: "0 = automatic", if: PICNO }], ["pn_img_gap", "Space between digits (pt)", "num", { min: 0, max: 24, step: .25, if: is("pn_numerals", "Custom digit images (0-9)") }],
      ["pn_mode", "Numbering", "sel", { o: ["Every page (title page = 1)", "Start at 1 on first chapter", "Roman front matter, 1 on first chapter"] }],
      ["pn_hide_openers", "Hide number on chapter opening pages", "check"], ["pn_hide_blank", "Hide number on blank pages", "check"], ["pn_hide_title", "Hide number on the title page", "check"],
      ["running_heads", "Running headers (book title / chapter title)", "check", { h: "Running headers: a small line at the top of the pages - the book's title on left-hand pages, the chapter's title on right-hand pages (not on chapter openings or blank pages)." }]] },
    { t: "Hyphenation & line breaks", shut: true, f: [
      ["hyph_lang", "Hyphenate words", "sel", { h: "Hyphenation splits long words at the end of a line (by the rules of the language chosen), so justified lines have smaller gaps between words. Off: words are never split." }],
      ["hyph_min", "Shortest word to hyphenate", "num", { min: 3, max: 15, step: 1, u: "letters", if: (s) => s.hyph_lang !== "Off" }], ["avoid_runts", "Avoid a single short word alone on a paragraph's last line", "check"],
      ["hyph_words", "Your hyphenation dictionary  (one word per line; hyphens show where it may break, e.g. Ka-la-din.  A word with no hyphens is never split.)", "area"]] },
    { t: "Title alignment & position", shut: true, s: "Position % = how far down the text area the title starts (standard: title page 20, parts 30).", f: [
      ["tp_align", "Title page alignment", "sel", { o: AT3 }], ["tp_pos", "Title page position", "num", { min: 0, max: 90, step: 5, u: "%" }], ["tp_title_size", "Book title size (pt)", "num", { min: 0, max: 144, step: 1, h: "0 = auto" }],
      ["ch_align", "Chapter title alignment", "sel", { o: AT3 }], ["chapter_sink", "Drop chapter start down (in)", "num", { min: 0, max: 4, step: .25, h: "0 = top" }],
      ["part_align", "Part title alignment", "sel", { o: AT3 }], ["part_pos", "Part title position", "num", { min: 0, max: 90, step: 5, u: "%" }], ["part_size", "Part title size (pt)", "num", { min: 0, max: 144, step: 1, h: "0 = auto" }]] },
    { t: "Additional settings", shut: true, f: [
      ["fallback_fonts", "Fonts for missing characters", "text", { h: "Fonts tried in this order for characters your fonts don't have (other alphabets, symbols, Chinese...). Add the font files with “Add my own fonts” first, then type their names here." }],
      ["emoji_mode", "Emoji in the PDF", "sel", { o: ["Automatic", "Colour pictures", "One colour (from a font)"] }], ["fn_place", "Footnotes (Word and PDF sources)", "sel", { o: ["Bottom of the page", "After their paragraph"] }]] },
    { t: "Typography presets", shut: true, s: "Keep your fonts, sizes, spacing, drop caps and headings in a file, and use them again in another book. Applying one changes only those settings - nothing else.", own: "presets" }] },

  { id: "edit", name: "Book Editor", head: "Book Editor", lead: "Edit individual chapters and special pages without losing the original book structure.", wide: true, cards: [{ own: "editor" }] },

  { id: "out", name: "Print & Export", head: "Print & Export", lead: "Create reading-order PDFs, imposed sheets for binding, covers or digital files.", cards: [
    { t: "Output formats", s: "Tick every file you want BookForge to make.", f: [
      ["-", "For printing"],
      ["fmt_pdf", "Print-ready PDF (pages in reading order)", "check", { h: "Your pages one after another, at the book's page size: to print as they are or send to a print shop." }],
      ["fmt_impose", "Imposed PDF for binding (pages arranged on sheets to fold)", "check", { h: "Several pages on each sheet of printer paper, in the order that comes out right when the sheets are folded." }],
      ["fmt_cover", "Wraparound cover template PDF (front, spine, back)", "check", { h: "Back, spine and front on one sheet, with the spine sized for your page count." }],
      ["-", "Digital files"],
      ["fmt_epub", "EPUB e-book", "check", { h: "For e-readers and reading apps." }], ["fmt_docx", "Word document (.docx, editable)", "check", { h: "To keep editing in a word processor." }],
      ["fmt_html", "Web page (.html)", "check", { h: "One page to read in a web browser." }], ["fmt_txt", "Plain text (.txt)", "check", { h: "The words only, without formatting." }]], own: "make" },
    { t: "Binding & imposition", s: "How your pages are arranged on the printer paper, so the printed sheets can be folded and bound in order.", f: [
      ["imp_layout", "Page layout", "sel"], ["sig_format", "Signature format", "sel"], ["sig_sheets", "Sheets per signature", "num", { min: 1, max: 40, step: 1, if: is("sig_format", "Standard signatures") }],
      ["sig_custom", "Custom signature sizes", "text", { h: "sheets per signature, in order, e.g. 4, 4, 6, 6 (only as many as the book needs)", if: is("sig_format", "Custom signature sizes") }],
      ["flyleafs", "Flyleafs (blank leaves each end)", "num", { min: 0, max: 10, step: 1 }], ["imp_range", "Page range", "text", { h: "blank = all pages; e.g. 1-8, 10, 12-" }],
      ["imp_source_rot", "Rotate source pages", "sel"], ["imp_files", "Files to make", "sel", { o: ["Aggregated file only", "Both aggregated & per-signature files", "Signature files only"] }]], own: "layouthelp" },
    { t: "Printer & paper", s: "The paper in your printer and how it prints the second side.", f: [
      ["sheet_size", "Printer paper size", "sel"], ["sheet_w", "Width (in)", "num", { min: 1, max: 120, step: .1, if: is("sheet_size", "Custom") }], ["sheet_h", "Height (in)", "num", { min: 1, max: 120, step: .1, if: is("sheet_size", "Custom") }],
      ["printer_type", "Printer", "sel", { o: ["Duplex (two-sided printer)", "Single-sided (fronts and backs files)", "Single-sided, backs in reverse order"] }],
      ["rotate_back", "Rotate back sides 180° (flip on the other edge)", "check"], ["rotate_paper", "Rotate paper 90°", "check"]], own: "flip" },
    { t: "Book cover", f: [
      ["paper", "Paper weight (sets spine width)", "sel", { more: ["Custom thickness (type it below)"] }], ["paper_thickness", "Paper thickness (one sheet)", "num", { min: 0, max: 2, step: .0005, h: "ten sheets measured together ÷ 10", if: (s) => /^Custom/.test(s.paper) }],
      ["paper_thickness_unit", "Unit", "sel", { o: ["in", "mm"], if: (s) => /^Custom/.test(s.paper) }],
      ["spine_width", "Spine width (inches)", "num", { min: 0, max: 4, step: .01, h: "0 = estimate it. For the best fit, measure the thickness of your printed pages and type it here." }],
      ["cover_front_image", "Front cover picture", "art", { kind: "front" }], ["cover_back_image", "Back cover picture", "art", { kind: "back" }],
      ["cover_image_fit", "Pictures", "sel", { o: ["Fill the panel (edges may be trimmed)", "Fit inside the panel (whole picture shows)"], if: (s) => s.cover_front_image || s.cover_back_image }],
      ["cover_text_over_art", "Print the title and author over the front picture", "check", { if: on("cover_front_image") }], ["cover_align", "Cover title alignment", "sel", { o: ["Same as title page", ...AT3] }],
      ["cover_pos", "Cover title position", "num", { min: 5, max: 85, step: 1, u: "% down" }], ["cover_art_in_book", "Also print the front picture as the first page of the book", "check", { if: on("cover_front_image") }],
      ["blurb", "Back cover text (optional):", "area"]], own: "edit:blurb", own_t: "Edit with formatting..." },
    { t: "Page placement", s: "Only for the imposed PDF: the space each page gets on the sheet.", shut: true, f: [
      ["imp_scaling", "Page scaling", "sel"], ["imp_position", "Page position", "sel"], ["imp_fore", "Fore-edge margin (pt)", "num", { min: 0, max: 10000, step: 1, h: "72 pt = 1 inch" }], ["imp_binding", "Binding margin (pt)", "num", { min: 0, max: 10000, step: 1, h: "at the spine" }],
      ["imp_top", "Top margin (pt)", "num", { min: 0, max: 10000, step: 1 }], ["imp_bottom", "Bottom margin (pt)", "num", { min: 0, max: 10000, step: 1 }],
      ["imp_offset_x", "Offset toward fore-edge (pt)", "num", { min: -10000, max: 10000, step: 1, h: "negative = toward the spine" }], ["imp_offset_y", "Offset toward top (pt)", "num", { min: -10000, max: 10000, step: 1, h: "negative = toward the bottom" }],
      ["wacky_spacing", "Small layouts: spacing", "sel", { o: ["Packed", "Distributed space"] }], ["wacky_fore", "Small layouts: fore-edge padding (pt)", "num", { min: 0, max: 72, step: 1 }]] },
    { t: "Folding and cutting marks", s: "Lines and ticks printed on the imposed sheets to fold and trim by.", shut: true, f: [
      ["fold_marks", "Fold lines", "check"], ["fold_side", "Fold lines printed on", "sel", { h: "Inside = the side you see while folding", if: on("fold_marks") }], ["cut_marks", "Cut lines / crop marks", "check"], ["edge_marks", "Page edge marks at the spine", "check"],
      ["guillotine_marks", "Guillotine marks (furthest safe cut)", "check"], ["guillotine_clear", "Clearance from the ink (pt)", "num", { min: 0, max: 144, step: 1, h: "of every page", if: on("guillotine_marks") }],
      ["fore_edge_ticks", "Page edge marks at the fore-edge", "check"], ["fore_edge_lines", "Head and tail cut lines across the sheet", "check"]] },
    { t: "Signature and sewing marks", s: "Marks that keep the signatures in order and show where to sew.", shut: true, f: [
      ["sig_marks", "Signature order marks on the spine", "check"], ["sewing_marks", "Sewing marks", "check"], ["sewing_where", "Sewing marks on", "sel", { if: on("sewing_marks") }],
      ["sewing_margin", "Distance from ends (pt)", "num", { min: 0, max: 300, step: 1, h: "kettle stitch", if: on("sewing_marks") }], ["sewing_count", "Sewing stations", "num", { min: 0, max: 12, step: 1, if: on("sewing_marks") }],
      ["sewing_tape", "Tape width (pt)", "num", { min: 0, max: 144, step: 1, h: "0 = single holes", if: on("sewing_marks") }]] }] }];
// (as SPLIT_LABELS in the app; tests/check_steps.py compares them)
const SPLITS = [["Auto", "Find them automatically (recommended)"], ["Chapter / Part lines", "Lines that start with Chapter, Part, Prologue..."], ["Markdown # headings", "Lines that start with # (Markdown)"],
  ["ALL-CAPS lines", "Short lines written in CAPITAL LETTERS"], ["Heading level 1", "Headings in the file - biggest size (level 1)"], ["Heading level 2", "Headings in the file - level 2"], ["Heading level 3", "Headings in the file - level 3"],
  ["Custom pattern", "My own pattern (advanced)"], ["No chapters", "Don't split - the whole text is one chapter"]];
