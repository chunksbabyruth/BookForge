# Languages in BookForge 2.0

BookForge 2.0 handles two different language settings:

- **Book language** (the Chapters & Contents step). This is the language of the book you are making. It decides which chapter and part words are looked for, and it is written into the e-book. If you choose it yourself (not Auto), the chapter number lines are written in that language too.
- **Interface language** (Settings & storage, or File > Interface language). This changes only BookForge's own menus and windows. It is remembered for next time, and projects and presets never change it.

The two are independent. You can use the English interface to make a Japanese, Hindi, Russian or Shahmukhi Punjabi book.

## The 11 languages

| Language | Tag | Interface | Chapter words (editable) |
|---|---|---|---|
| English | en | BookForge's own language | Chapter / Part (BookForge's own finding, unchanged) |
| Chinese (Simplified) | zh-Hans | machine translation, needs review | 第#章, 第#回 / 第#部, 第#卷, 第#篇 |
| Spanish | es | machine translation, needs review | Capítulo / Parte, Libro |
| Hindi | hi | machine translation, needs review | अध्याय, * अध्याय / भाग, खंड |
| Portuguese (Brazil) | pt | machine translation, needs review | Capítulo / Parte, Livro |
| Bengali | bn | machine translation, needs review | অধ্যায়, * অধ্যায়, পরিচ্ছেদ / পর্ব, খণ্ড |
| Russian | ru | machine translation, needs review | Глава / Часть, Книга |
| Japanese | ja | machine translation, needs review | 第#章, 第#話 / 第#部, 第#巻 |
| Western Punjabi (Shahmukhi) | pa-Arab-PK | machine translation, needs review | باب / حصہ (to be checked by a Punjabi speaker) |
| Turkish | tr | machine translation, needs review | Bölüm, #. Bölüm, * Bölüm / Kısım ... |
| Vietnamese | vi | machine translation, needs review | Chương / Phần, Quyển |

In the chapter words:
- `#` is the number. It can be written 1, ١, ۱, १, ১, １２, IV, or in Chinese numerals (十二).
- `*` is a word in front of the chapter word (Birinci Bölüm, প্রথম অধ্যায়).

Matching:
- Letter case doesn't matter, including Turkish İ and ı.
- Words typed in one Unicode form match text stored in the other (NFC and NFD).
- The book's own text is never changed.

## What works where

| Script | Reading, chapters, editing, projects | e-book, Word, web page, text file | Print PDF and imposed PDF |
|---|---|---|---|
| Latin (incl. Turkish, Vietnamese) | yes | yes | yes. Letters your font lacks come from a fallback font. Hyphenation only for the languages in its list. |
| Cyrillic, Greek | yes | yes | yes, with a fallback font if needed |
| Chinese, Japanese | yes | yes | yes (2.0): a TrueType CJK font is needed (fonts for missing characters, or Microsoft YaHei / Yu Gothic / SimSun / MS Mincho on Windows, WenQuanYi or Droid Sans Fallback on Linux; OpenType fonts with CFF outlines such as Noto CJK are converted once, which takes some minutes). Lines never start with a closing mark or end with an opening one, Latin words and numbers aren't cut, and justified lines reach the margin (by character spacing). Vertical text is not supported. |
| Devanagari (Hindi), Bengali | yes. The editor's display depends on the system. | yes | yes (2.0): shaped with HarfBuzz (uharfbuzz) - conjuncts and vowel signs as the font draws them. Needs a font with the letters (Nirmala UI, Mangal, Vrinda on Windows; Noto or Lohit on Linux). |
| Arabic script (Shahmukhi, Urdu) | yes | yes (the reader shapes the text; the e-book and web page are marked right to left) | yes (2.0): letters joined (HarfBuzz) and lines ordered right to left by the Unicode bidi algorithm (python-bidi), numbers and Latin words in their right order; a right-to-left paragraph set as Left is aligned on the right, its first line and lists are set in from the right. The contents page is mirrored for right-to-left titles (page numbers on the left), and the Word file's paragraphs are marked right to left. The printing sheets can't be made for binding on the right yet. |
| Hebrew | yes | yes | yes (2.0): full bidirectional ordering, as for Arabic. |
| Emoji | kept (joined emoji, skin tones, flags, keycaps) | kept as text | Colour pictures from the computer's colour emoji font, or one-colour shapes ("Emoji in the PDF"), also in the contents and running heads (2.0). The cover shows plain characters only. |

The interface in Tk:
- **Linux:** Hindi and Bengali looked shaped. Shahmukhi showed the right word order and mostly joined letters, but some letter forms depend on the font, and labels stay left-aligned.
- **Windows:** this still has to be checked by eye.

The interface is not mirrored for right-to-left languages.

Book words (2.0): with a book language chosen (Chapters & Contents step), BookForge's own words in the book - CONTENTS, THE END, Notes, Summary, Author's Notes, the bookplate line, the e-book's "About this work" and the Word contents field - are written in that language in every format; with Auto they stay English, and words you typed are kept. Lists in messages use the interface language's separators (、 in Chinese and Japanese, ، in Shahmukhi).

## Translations

- **Status:** every interface text has been translated into the 10 other languages: fixed texts, texts made while BookForge runs, dropdown choices, dialogs, warnings, status and log lines, printing notes and the help. All of them are machine translations, and each language needs review by a native speaker before it can be called finished.
- **Kept in English on purpose:**
  - the font licence texts (legal documents)
  - font and product names
  - paper-size codes (A4, B6, SRA3)
  - file names and extensions
  - your own book content
- **For developers:** `tools/i18n_extract.py` lists the texts in `locales/en.py`. `tests/test_i18n_200.py` fails when a new text isn't listed and translated, or when English shows up in another language's window.
