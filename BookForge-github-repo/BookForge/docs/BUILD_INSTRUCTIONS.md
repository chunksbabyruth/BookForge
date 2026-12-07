# Building, testing and releasing BookForge

## What you need

- Python 3.12 (the version the GitHub builds use; 3.10 or newer runs BookForge). On Windows use the python.org
  installer with "tcl/tk" ticked; on Linux also the `python3-tk` package and, for the window tests, `xvfb`.
- The packages in `requirements.txt` (reportlab, pypdf, beautifulsoup4, pillow, python-docx, pyphen, fonttools,
  pypdfium2, certifi, pyinstaller, uharfbuzz, python-bidi, tkinterdnd2). The tests also use `pdfplumber` and
  `pytest`:

  ```
  python -m pip install -r requirements.txt pdfplumber pytest
  ```

- Optional: Tesseract OCR (only for reading scanned PDFs) and LibreOffice (a few Word checks use it to open the
  .docx files; without it those checks are skipped).

All commands below are run from the app folder (`BookForge-github-repo/BookForge` in the repository).

## Run from source

```
python BookForge.py                                   # the window
python BookForge.py --cli "book.epub" "output folder" [preset.json]   # no window
```

Set `BOOKFORGE_NO_UPDATE_CHECK=1` to stop the quiet update check at start (useful while testing) and
`BOOKFORGE_NO_DND=1` to start without drag and drop.

## Tests

Every file in `tests/` is a script: run each on its own, as the GitHub workflows do. It prints PASS / FAIL / SKIP
lines and exits with 1 if anything failed.

```
# Windows (PowerShell)
Get-ChildItem tests -Filter "test_*.py" | Sort-Object Name | ForEach-Object { python $_.FullName }

# Linux (the window tests need a display)
for t in tests/test_*.py; do xvfb-run -a python "$t"; done

# macOS
for t in tests/test_*.py; do python "$t"; done
```

- 66 test files; the whole run takes about an hour and a quarter on a 2-core machine (the longest:
  test_typesetting_reliability, test_ui_layout, test_ui_print_export, test_page_numbers_181).
- Tests that need real books look for your own copies in `tests/inputs/` (never committed; see the README) and
  skip without them.
- Checks that print Chinese, Japanese, Hindi, Bengali or Shahmukhi skip when no installed font has those letters
  (BookForge's log says so). The Linux workflow installs `fonts-freefont-ttf` and `fonts-wqy-zenhei` for them.
- The workflows run every test file even after one fails, then list the failed ones at the end and stop there.
  Before the tests they set the Windows and Mac screens to 1920 × 1080 (`Set-DisplayResolution`; `displayplacer`
  from Homebrew), because the window tests open BookForge that wide.
- The window tests compare with records made on Linux: paths are compared with `/`, text files without their line
  endings, and printed pages only where the fonts for missing characters are the record computer's
  (`tests/fixtures_ui/*_pdf_fonts_2.0.0.json`); the pictures the records were made with are kept in
  `tests/fixtures_ui/editor_pictures` and `import_pictures`.
- `tests/test_ui_freeze.py` fails if an engine module's logic changes. A deliberate engine change has to be
  recorded in `tests/ui_engine_hashes.json` with the reason.
- `tests/test_ui_*.py` open the real window and compare what it does with records made from BookForge 2.0.0
  (`tests/fixtures_ui/`), including the 40 projects saved by versions 1.5 to 1.8.1 in
  `tests/fixtures_ui/old_projects.zip`.

Extra checks in `tools/`:

| Tool | What it does |
|---|---|
| `tools/ui_smoke.py` | opens every step and window in both themes at two window sizes and saves screenshots |
| `tools/ui_golden.py make DIR` / `check DIR NEW` | makes 24 books with the command line and compares a new run with them, file by file |
| `tools/i18n_extract.py` | lists every interface text in `locales/en.py` (run it after changing any shown text) |
| `tools/check_packaged_modules.py APP` | checks that a packaged app holds every BookForge module, the translations and the drag-and-drop library |
| `tools/smoke_test_packaged_preview.py APP` | checks that a packaged app can make and draw a preview |
| `tools/ui_gallery.py` | shows every interface component in both themes |

## Build the Windows program on your own PC

`build_exe.bat` installs the requirements and builds the folder version into `dist\BookForge`:

```
build_exe.bat
```

The GitHub build uses the same PyInstaller options (see `.github/workflows/main.yml` at the top of the
repository) and also makes the single-file `BookForge.exe`.

## Build on macOS or Linux

The options are in `.github/workflows/build-cross-platform.yml`. In short (Linux, folder version):

```
docx_parts="$(python -c 'import os, docx.parts; print(os.path.dirname(docx.parts.__file__))')"
python -m PyInstaller --noconfirm --clean --onedir --windowed --name BookForge \
  --add-data "bookforge.ico:." --add-data "fonts:fonts" --add-data "$docx_parts/__init__.py:docx/parts" \
  --collect-data docx --collect-data pyphen --collect-all pypdfium2 --collect-all pypdfium2_raw \
  --collect-submodules reportlab.pdfbase --collect-submodules fontTools.ttLib.tables \
  --collect-submodules fontTools.varLib --hidden-import PIL._tkinter_finder BookForge.py
python tools/check_packaged_modules.py dist/BookForge/BookForge
python tools/smoke_test_packaged_preview.py dist/BookForge/BookForge
```

Add `--onefile --distpath dist_onefile --workpath build_onefile` (without `--onedir`) for the single file. On
macOS add `--icon bookforge.ico --osx-bundle-identifier io.github.chunksbabyruth.bookforge`, then
`bash tools/macos_sign_and_package.sh dist/BookForge.app BookForge-macOS-$(uname -m)` makes the signed app, the
DMG and the ZIP. Drag and drop needs no extra option: PyInstaller's own hook for tkinterdnd2 copies the tkdnd
library for the computer doing the build.

## The GitHub builds

Both workflows are in `.github/workflows/` at the top of the repository (the copies inside
`BookForge-github-repo/BookForge/.github/` are older copies and don't run).

| Workflow | Runs when | What it does |
|---|---|---|
| `main.yml` (Windows) | a tag starting with `v` is pushed, or **Run workflow** | checks the files and fonts, runs every test, builds the folder and single-file versions, checks the fonts and the preview engine are inside, keeps them as downloads of the run; publishes them to the release when started by a tag or when a release tag is typed in **Run workflow** |
| `build-cross-platform.yml` (macOS Apple Silicon, macOS Intel, Linux) | pushes to `main`, pull requests, a `v` tag, or **Run workflow** | the same checks and tests, the builds, the packaged-module check, the packaged preview, the packaged preview window, a whole book made by the packaged app; macOS signing and DMG; publishes the packages and **replaces the release's text with the notes written in this workflow** (step "Write release notes") when started by a tag or a typed release tag |

## Making a release

1. Set the version: `APP_VERSION` and `BUILD_DATE` in `bf_core.py`, and the four numbers in `version_info.txt`.
   Record the `BUILD_DATE` change in `tests/ui_engine_hashes.json` (run `tests/test_ui_freeze.py` to see the
   new hash), or that test fails.
2. Put the release notes in `build-cross-platform.yml` (step "Write release notes"): that text becomes the
   release's description. Inside that block a `` ` `` and a `$` must be written `` \` `` and `\$`.
3. Upload the files to GitHub (or commit and push), then check both workflows go green with **Run workflow** and
   the release tag left empty: that builds everything without publishing.
4. Publish: create the release on GitHub with its tag (for example `v2.1.0`), then run both workflows with that
   tag typed in **release tag**; or push the tag (`git tag v2.1.0`, `git push origin v2.1.0`), which starts both.
5. Check the release has `BookForge-Windows.zip`, `BookForge.exe`, the two macOS DMGs and ZIPs and the two Linux
   packages, and try the Windows download on a PC.
