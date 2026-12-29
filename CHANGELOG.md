**BookForge change log**

What changed in 3.2, in full. Earlier versions: see the [releases](https://github.com/chunksbabyruth/BookForge/releases).

**BookForge Web, update (2026-12-28)**

The web version has caught up with the app (the app itself is unchanged; it stays version 3.2.0):

- All seven steps with all their settings: book details, dedication, front and back pages, the contents page and its entries, chapters, page numbers and headers, your own font files, cover pictures.
- The Book Editor with formatting, pictures (all 14 ways to place them), find and replace, and Undo.
- The page designer: title page, contents page, chapter title pages, odd and even pages, single pages, saved designs, and Book flow.
- Forgemaster with its Fix buttons, Finish my book, Make it fit, the print checklist and the spelling check.
- Projects: the same `.bookforge` files as the app. The book you worked on last is kept in your browser.
- E-book, Word, web page and text files, a folding guide and a printer test sheet.
- The app's 11 interface languages, and fonts for other alphabets and emoji, loaded when a book needs them.
- Light for everyone, with a Dark mode button at the top (in the colours of GitHub's dark mode); your browser remembers which one you like.
- What only the app has: text recognition (OCR), the fonts installed on your computer, and the Experimental layout.

**Version 3.2.0 (2026-12-28)**

**New: BookForge Web**

**[https://chunksbabyruth.github.io/BookForge/](https://chunksbabyruth.github.io/BookForge/)**

Make a book without downloading anything. Open an EPUB, Word document, PDF, web page or text, choose the page size, font and how the sheets are folded, look through the real pages, and download the print PDF, the printing sheets and a cover. It runs the same engine as the app inside your browser, so **your book is never uploaded**. The app stays the full BookForge: Book Editor, pictures, page designer, Forgemaster, projects, e-book and Word files.

**And a nine-hour bug hunt**

BookForge was tested with more than a hundred real books and well over a thousand random ones: read, printed, saved in every format and read back. Most of what turned up had been there for a long time. Please update. The ones you are most likely to have met:

- Short **AO3 works** with one chapter came in without their text.
- **Text pasted from Word** became one giant paragraph.
- **Project Gutenberg texts** lost most of their chapters: Les Misérables has 420 now, not 50.
- **PDFs rebuilt as a book** come back much closer to the original: for novels 97 to 100 % of the paragraphs, up from 70 to 78 %.
- **One damaged picture** stopped the whole book.
- **Dark / light, colours, language or layout:** changing one could leave the window with 2 of its 7 steps.
- **Designed contents pages** printed black boxes in Russian, Polish, Greek, Chinese and other languages.
- **Arabic and Hebrew** lines, lists and contents pages run properly from right to left.
- A book with 450 pictures needs **540 MB of memory instead of 1,850**.

**Every fix in 3.2**

Some lines say what went wrong, others what BookForge does now. All of it is fixed.

**Bringing in a book: any kind of file**

1. **Damaged pictures** no longer stop the whole book. What can be read of the picture is printed, the rest is white, and the log names it. This goes for all 14 ways to place a picture.
2. **Half an emoji** (some programs cut one in two) stopped the PDF, the cover, the text file and saving the project.
3. **Poems** keep their lines and stanzas: poems made with `<br>`, with a line in each span, set in with spaces, or as `<pre>`.
4. A poem's title and its author, standing outside the stanzas, stay with the poem, and a heading over a poem stays a heading.
5. Boxes that only sound like poems (`flex-row-reverse`, `universe`, `conversation`) are no longer read as verse.
6. A chapter's **number line** and its title are one heading, whether the number is a small heading, a plain line, a picture or a word in any language (“Chapter 2”, “Capítulo 2”).
7. The number, picture or narrator's name above a title went to the **end of the chapter before**.
8. **Titles above a motto** were read as ordinary text, so the contents only said “XC” (Moby Dick from Standard Ebooks).
9. A chapter title on two lines stays one title, and a first chapter called “By the River” or “I am ...” is read rightly.
10. “Translated by ...” or “By ...” on the title page is no longer taken for the first chapter.
11. The book's title, its author and “Contents” printed as big headings no longer make the whole book **one single chapter**.
12. Parts in the same heading size as the chapters are parts, and a first part in a bigger size than the others too.
13. Chapters with sections under them are no longer turned into parts.
14. Headings **inside** a chapter stay inside it.
15. Short books with parts keep their chapters.
16. “python-docx”, “Unknown”, “anonymous”, “Admin” and the like are no longer printed as the author.
17. A preface and an afterword are no longer counted as chapters on the title page of a fanfiction work.
18. Headings that are left out because nothing stands under them are now named in the log.
19. A long list of missing pictures is told in one line.
20. Languages BookForge has no chapter words for no longer count as another language: French isn't Spanish, and an Arabic book isn't Punjabi.
21. The joiners inside Persian, Urdu, Hindi and Bengali words were removed, which spelled the words wrongly.
22. No-break spaces before French punctuation and inside numbers are kept.
23. Books with a great many pages of HTML are read faster.

**E-books (EPUB)**

24. E-books with **scrambled fonts** were refused as “DRM-protected”. They open now; books with real DRM are still refused.
25. E-books **without headings**: the book's own list of contents now says where the chapters are, also when they are all in one file.
26. The contents page stays a chapter when you untick “Skip the source's own contents list”.
27. E-book pages that are nothing but a picture were read as pages of garbage. They are pictures now (with “Include pictures from the source” ticked).
28. E-books with something before the first tag, a bare `&` in the title, no namespace or no container file open.
29. A damaged or half-downloaded e-book gets a message in plain words.
30. An e-book that also has a PDF of the book inside no longer prints the book twice.
31. Italics and bold that come only from the book's stylesheet are kept; “capital” and “digital” are no longer taken for “italic”.
32. List numbers are as the page shows them (letters, Roman numbers, a list that starts at 5 or counts down).
33. The quotation marks of `<q>` are printed.
34. A story that has the same name as the book keeps its heading and its text.

**Web pages and fanfiction (AO3, FanFicFare, FicHub)**

35. **Short AO3 works** with one chapter lost their whole text: it was taken for the title page.
36. The title and author of AO3 works saved as a web page or a PDF are found.
37. Web pages without `</head>` were read as **nothing at all**.
38. Text after `</body>`, and several pages pasted into one file, are read whole.
39. Pictures a website loads only when you scroll to them, and pictures inserted as objects, are printed.
40. Paragraphs written with empty lines inside one `<p>` are paragraphs.
41. The cells of a table's row stand apart, in print and after editing.
42. A space that was in italics or bold on its own is kept (words ran together).
43. Project Gutenberg's web pages: poems keep their lines, and the “enlarge” buttons of pictures are left out.
44. A paragraph that is set in is no longer taken for a poem.

**Plain text files and pasted text**

45. **Text pasted or saved from Word** (every paragraph one long line) became one giant paragraph.
46. Text cut at a width with **no empty lines**: a new paragraph begins where a line ended early, or where a line is set in.
47. Long paragraphs with cut lines are no longer split at every line.
48. **Project Gutenberg texts:** title and author come from their header, and the chapters from their list of contents. Les Misérables had 50 chapters and now has 420; Ulysses had 2 and now has 21.
49. The old Gutenberg texts of the 1990s are read too, and their `_italics_` are italics.
50. A title right under “Chapter 1”, or the text right under it, is told apart without an empty line between.
51. Headings of two lines, and titles of two lines under the number, are one title.
52. Lists of contents with parts, numbers, page numbers or a title under every number are no longer the book's first chapters.
53. Lists of contents without the word “Contents”, and one before every volume.
54. Letters before chapter 1, letters as chapters, plays (acts, scenes, speakers and verse) and stories with numbered parts are divided as they should be.
55. Chapter numbers in brackets are found; page numbers in brackets and a lone “I.” or “M.” are not chapters.
56. Numbered titles (“1. The Storm”) are found in texts without a list of contents.
57. Sentences that begin with “Part” or “Chapter” are not headings.
58. Titles set apart by wider gaps are found when there is nothing else to go by.
59. Text files in Chinese, Japanese, Korean, Russian, Greek and Western European encodings are read rightly, and one damaged letter no longer spoils the rest.
60. Control characters are left out.

**Markdown**

61. A **Gutenberg header in a code block** turned the whole book into code.
62. HTML inside a Markdown file was printed as tags.
63. Bold, italics and links that go over two lines work, and comments and page tags aren't printed.
64. Headings no longer show their marks (`{#id}`, closing `##`).
65. Headings, lists, code and line breaks inside a quotation are kept.
66. The book's title comes from its first heading, not from the file's name.

**Word documents**

67. **Automatic chapter numbers** are kept. A chapter whose heading had nothing but such a number was lost.
68. List and heading numbers are the ones Word shows, also when they come from a style.
69. Files saved as **Strict Open XML** open.
70. **Cropped, turned and mirrored pictures** print as Word shows them.
71. Pictures in text boxes were printed twice.
72. Chapters in heading styles of your own are found; very deep outline levels no longer make chapters.
73. Word's Emphasis and Strong styles, and whole paragraphs in an italic style, stay italic and bold.
74. Hidden text isn't printed, and BookForge says so.
75. The text of equations and the small readings over Japanese characters are no longer lost.
76. Paragraphs no longer get a bullet Word doesn't show.
77. Long documents open about **ten times faster**.
78. `.doc`, `.rtf`, `.odt` and `.mobi` files, and a `.docx` that isn't one, get a message in plain words instead of pages of garbage.

**PDFs rebuilt as an editable book**

79. **Much closer to the original.** Of 20 real books printed to PDF and rebuilt, 39 % of the paragraphs came back exactly in 3.1 and 70 % now; for novels it was 70 to 78 % and is now 97 to 100 %.
80. Pages of short paragraphs and dialogue keep them apart, and a new speaker at the top of a page starts a paragraph.
81. PDFs of **two columns** are read column by column.
82. Pages turned by 90, 180 or 270 degrees are read the right way up, and unusual page corners and letter sizes no longer confuse the reading.
83. Chapter headings only a little bigger than the text are found, with their number lines.
84. A title that goes on at the top of the next page is one title.
85. Page numbers of any size, running heads of two or three lines, and the printer's file name beside the page are left out.
86. Words cut at the end of a line are joined; words with a hyphen of their own keep it.
87. A quotation is one paragraph, and the text after a list isn't part of the list.
88. Poems become poems again, and small text in the middle of a page is no longer a footnote.
89. AO3 PDFs: the title page, summary and notes are known.

**Making the pages**

90. **Page numbers at the top centre were printed over the running heads.** They go to the outer edge now.
91. **Memory:** a book with 450 pictures needed 1,850 MB and now needs about 540 MB.
92. A centred paragraph was half the first-line indent off centre.
93. Lines that overlapped: a bigger word in a paragraph, and the lines after a squeezed first line.
94. An author's note beside a picture stopped the book.
95. Bigger words beside a drop cap or picture are laid out rightly when the paragraph goes on to the next page.
96. Long web addresses ran out of narrow columns.
97. The quotation mark before a drop cap was cut off in a narrow margin.
98. No blank last page after a part at the end of the book.
99. A heading over a poem that doesn't fit stays with the poem's first lines.
100. The contents page's chapter numbers are in the book's language.
101. **Designed contents pages**, the page designer and the title page's picture in the e-book printed **black boxes** for letters the chosen font doesn't have (Russian, Polish, Greek, Chinese...).
102. Impossible settings (a text size of 0, a million notes pages, a billion flyleaves, negative margins) get a message in plain words.
103. The front cover printed titles of about sixty letters in tiny type.

**Arabic, Hebrew, Persian and Urdu**

104. **Words changed places** in a line with some fonts, and the last two words of a paragraph were swapped.
105. Commas, brackets and numbers stood on the wrong side.
106. First-line indents, lists and set-in paragraphs start from the right.
107. The contents page is mirrored: titles on the right, page numbers on the left. Designed contents pages too.
108. An Arabic title in the running head stopped the book.
109. Word files say which paragraphs run from right to left, and e-books turn their pages the right way round.

**Word files, e-books and other files BookForge makes**

110. Chapter titles in the **Word file** were in Word's own font instead of your heading font.
111. The Word file follows Microsoft's rules for the order of its settings.
112. Centred poems and paragraphs keep their place in the Word file.
113. **E-books pass the official checker:** no empty titles or contents entries, and no style rules it refuses.
114. Poems, scene breaks, list items and centred paragraphs keep their settings in the e-book.
115. Titles Windows can't use as a file name (“What If . . .”, “CON”, very long ones) get one it can.
116. Titles and texts with control characters no longer break the e-book and the Word file.

**The window, settings and projects**

117. **Changing dark / light, the colours, the language or the layout could leave the window with 2 of its 7 steps** when the back-cover text had been formatted in Book Editor.
118. Numbers with a comma (“2,5”) work in every number box; something that isn't a number is told, not replaced.
119. A style can be chosen while a number is half typed.
120. **Reset** puts the settings back and leaves the book alone.
121. An older project no longer takes settings from the book that was open before it.
122. Stanzas, table cells and the second paragraph of a list item survive editing in Book Editor.
123. A key pressed right after changing chapters can be undone.
124. Merging a chapter without a title no longer leaves an empty heading.
125. A damaged settings file no longer stops BookForge: what can't be read keeps its last value.
126. Settings and projects are saved whole or not at all, and a file that OneDrive or a virus scanner is just reading is **waited for**.
127. The window no longer stands still for minutes while a big Chinese, Japanese or Korean font is prepared, and the log says what is going on.
128. Help said that Arabic and Hindi can't be printed properly. They can, since 2.0; the text is right now, in all languages.

**Good to know**
- Your projects open as before, and ordinary books print as in 3.1: of 220 comparison books, 218 are exactly the same and the other 2 changed because of a fix in this list.
- A project keeps the text it was read with. If a book had one of these problems, use **Find chapters again**. It reads the source again and replaces your edits, so save a copy of the project first.
- Some books now show more chapters, or their poems as poems. A Markdown book is named after its first heading instead of the file.
- Still open: Arabic and Hebrew books can't be bound on the right yet, and SVG drawings aren't printed (the log says so). The full list is in [KNOWN_ISSUES.md](https://github.com/chunksbabyruth/BookForge/blob/main/BookForge-github-repo/BookForge/docs/KNOWN_ISSUES.md).

**Checked**
- The full test suite (96 test files) on Windows, macOS (Apple Silicon and Intel) and Linux, with more than 250 new checks for the fixes above.
- 1,300 random books in five formats, 400 books with random settings with every word followed, 107 real books saved in every format and read back, and robots clicking through both layouts for 66,000 steps.
- BookForge Web: the full test in Chrome before every publication, and the main steps in Firefox and Safari. Phones and tablets haven't been tested.
- The six new messages and one Help text are translated into the 10 other languages (machine-drafted).
