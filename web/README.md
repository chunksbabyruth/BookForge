# BookForge Web

The part of BookForge that runs in a browser: https://chunksbabyruth.github.io/BookForge/

It has the app's seven steps with their settings, the Book Editor, the page designer, Forgemaster, projects (the same `.bookforge` files), every kind of file the app makes, and the app's eleven interface languages. What stays in the app: reading scanned pages (OCR), and the fonts installed on a computer (a web page can't see them; your own font files can be added, and fonts for other alphabets are loaded when a book needs them).

- `src/` is the page. `index.html` and `style.css`; `steps.js` (the seven steps: every setting, its words and choices); `app.js` (the frame, the settings, the preview, files and projects); `editor.js` (Book Editor and pictures); `designer.js` (page designer and Book flow); `extras.js` (chapters, contents, Forgemaster, languages, what the browser keeps); `worker.js` (runs Python beside the page); `web_engine.py` (the bridge to BookForge's engine); `web_design.py` (runs the app's own page designer without its window); `licences.html` and the sample book.
- The engine isn't copied here. `build_site.py` packs the app's own `bf_*.py` files, fonts, word list and translations from `BookForge-github-repo/BookForge`, so a fix in the app is a fix here too.
- `lang/` has the few texts that only the page uses, one per line, in the order of `en.txt`. Like the app's translations they are machine-drafted: corrections by native speakers are welcome. `words.py` lists the page's texts that have no translation yet.
- `parts.json` lists the other parts (Python for the browser, the libraries, the fonts for other alphabets), each with its address and checksum.
- `test_site.mjs` uses the finished site in Chrome like a visitor: every step, the editor, the designer, Forgemaster, files, projects, languages, a phone's screen. `test_browsers.mjs` does the main steps in Firefox and Safari.

Build and test it yourself:

```
pip install pillow fonttools
python web/build_site.py site
CHROME=/path/to/chrome node web/test_site.mjs site
```

GitHub does the same on every change to `main` (`.github/workflows/web.yml`) and publishes the site only when the test passes.
