# BookForge Web

The part of BookForge that runs in a browser: https://chunksbabyruth.github.io/BookForge/

- `src/` is the page: `index.html`, `app.js` (what you click), `worker.js` (runs Python beside the page), `web_engine.py` (the bridge to BookForge's engine), `licences.html` and the sample book.
- The engine isn't copied here. `build_site.py` packs the app's own `bf_*.py` files and fonts from `BookForge-github-repo/BookForge`, so a fix in the app is a fix here too.
- `parts.json` lists the other parts (Python for the browser and the libraries), each with its address and checksum.
- `test_site.mjs` opens the finished site in Chrome and makes books with it; `test_browsers.mjs` does the main steps in Firefox and Safari.

Build and test it yourself:

```
python web/build_site.py site
CHROME=/path/to/chrome node web/test_site.mjs site
```

GitHub does the same on every change to `main` (`.github/workflows/web.yml`) and publishes the site only when the test passes.
