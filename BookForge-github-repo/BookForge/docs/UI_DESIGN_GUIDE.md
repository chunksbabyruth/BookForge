# BookForge UI design guide (3.0.0)

How BookForge's window is built, so new screens and controls look and behave like the rest. The interface was
redesigned for 2.0.0 from the "Secret Garden" reference pictures (16 screens, dark and light). The engine
(reading, typesetting, imposition, exports, projects) is separate and is not touched by interface work.

Since 3.0.0 the window has two layouts of the same steps and settings: **Legacy** (the window of 2.5, `BookForge.py`)
and **Experimental** (`bf_ui_exp*.py`, which rearranges and adds to the same screens). See "Two layouts" below.

## Where things live

| File | What it holds |
|---|---|
| `bf_ui_tokens.py` | Every colour, size and font of the interface, for dark and light, plus the contrast audit (`audit()`). Change a colour here, never in a screen. |
| `bf_theme.py` | Turns the tokens into Tk / ttk styles (`apply(root)`), picks the interface fonts, draws check boxes, radio buttons and switches. `MODE` is "dark" or "light"; `KEY` names the images made for the exact colours (a Custom set gets its own). |
| `bf_colors.py` | (2.1.0) Custom colours: ten user colours per theme; every other token follows one of them (the same Lab difference as in BookForge's theme), so a Custom set with BookForge's colours is exactly the theme. New tokens: add them to `_FOLLOW` too. |
| `bf_ui_design.py` | (2.2.0) The page designer for a designed title page or contents page: the page drawn by `bf_design.page_image` (the PDF's own drawing, through pdfium) with Tk outlines and handles on top; a working copy of the design with undo / redo; the properties panel for the chosen item. `bf_design.py` (engine) holds the items and draws them. |
| `bf_ui_kit.py` | Basic controls with the right styles: primary / secondary buttons, form labels, hints, text, number and dropdown fields, check boxes, radio buttons, toggles, `Card`, `InfoPanel`, `ValidationMessage`, `Section`, `HelpTip`, `EmptyState`, `Dialog`, `Stepper`. |
| `bf_ui_shell.py` | The window's drawn pieces: line icons, rounded cards (`Panel`, `Card`), `Tag`, `Switch`, `Pill`, the steps bar (`Stepper`), tool tips (`Tip`), the sidebar list (`NavList`), the Book Editor's page list (`PageList`), segmented buttons, `ScrollColumn`, `StagePage` (a scrolling step page), `ChoiceTile`; also `text_search` (a Tk text search that is safe with emoji), `has_focus`, and (2.2.0) `measured_font` (a font made once that keeps the widths it measured - use it for text measured on every redraw), and (2.3.1) `flow` (buttons side by side that go on to another row when there's no room, instead of being cut off; a tuple stays together). In BookForge.py, `App.wrap_to_width` wraps a label at its column's width and (2.3.1) `App.wrap_button` does the same for a tick box, choice or button (line breaks put in its words when they don't fit, once the layout has settled and when its step or card is shown - bf_ui_shell.refit_wrapped_soon; never a ttk style per widget: configuring a style redraws the whole window, which made changing the colours or the language twice as slow): every text a translation can make longer should wrap or flow - test it in all 11 languages (tests/test_fixes_231.py). |
| `bf_help.py` | The bookbinding terms (`TERMS`), the **?** pop-ups, F1, the drawings made from the engine's own rules, keyboard shortcuts and the Help window. |
| `bf_i18n.py`, `locales/` | Interface languages. Every shown text goes through `T()`; `tools/i18n_extract.py` lists them in `locales/en.py`. |
| `bf_live.py`, `bf_ui_live.py` | (3.0) The open chapter's real pages while you work: `bf_live` typesets them on a thread of its own (the newest request wins) and says where each part is on the page; `LivePage` shows them, picks what is clicked and lets pictures be dragged; `OnPage` puts the editor's own text box over a paragraph, so typing on the page is typing in Book Editor. |
| `bf_ui_pictures.py` | (3.0) The Picture window (a picture's type, size, words, edges and looks, with its page) and the right-click menu, in both layouts. |
| `bf_ui_exp.py` and `bf_ui_exp_*.py` | (3.0) The Experimental layout: the frame, search (Ctrl+K), bookshelf and first-launch message (`bf_ui_exp`), Book Editor's page and tray (`_edit`), Page Design's click-a-part page, styles and before / after (`_design`), chapter cards (`_chap`), the three questions and Check my printer (`_print`), Check the book (`_check`) and the looks (`_looks`). |
| `BookForge.py` (`App`) | The screens themselves. Every control is bound to a setting with `App.var(key)`, the same setting key as in projects, presets and `settings.json`. |

## Colours

The window uses the tokens below (full list: `bf_ui_tokens.py`). Values marked * were adjusted from the reference
pictures so that text reaches WCAG AA (4.5:1) and control outlines 3:1; `tests/test_ui_tokens.py` checks all 39
pairs in both themes.

| Token | Dark | Light | Used for |
|---|---|---|---|
| `bg.app` | #0B141F | #F1F3F0 | window background |
| `bg.head` / `bg.sidebar` | #0F1B28 | #FFFEFB | top bar, steps bar, sidebar, footer |
| `bg.surface` | #142332 | #FFFEFB | cards, dialogs |
| `bg.surface_alt` | #1B2D3C | #F6F8F5 | raised panels inside cards, secondary buttons |
| `bg.input` | #101E2B | #F9FBF8 | text and number fields |
| `bg.selected` | #173F47 | #E0F2EA | selected list rows, the open step |
| `text.primary` | #EDF5F4 | #18313D | body text |
| `text.muted` | #A6BAC3 | #5A6E79* | hints, descriptions |
| `text.faint` | #78939F | #66787F* | small labels |
| `text.accent` | #40D3BA | #06736A* | teal text and links |
| `text.warm` | #E6BC79 | #8E6223* | gold accents |
| `accent.primary` / `accent.button` | #40D3BA | #087F75 | primary buttons, ticks, focus |
| `text.on_button` | #073038 | #FFFFFF | text on primary buttons |
| `border.card` | #344B58 | #CBD8D5 | card outlines, separators |
| `border.strong` | #57707E* | #788C93* | control outlines (3:1) |
| `border.focus` | #40D3BA | #087F75 | keyboard focus ring |
| `state.error` / `_bg` | #F08A84 / #3A2229 | #B3261E / #FBE9E7 | errors and error panels |
| `state.warning` / `_bg` | #DDA86B / #352C22 | #8A5A12 / #FBF1DF | warnings |
| `state.success` / `_bg` | #80DFC2 / #123A36 | #146E54 / #E0F2EA | done, success |
| `state.info` / `_bg` | #7FB6E6 / #1B3047 | #1F5F9E / #E6EFF8 | information |
| `bg.page` / `text.page_ink` | #FFF8E8 / #27312E | #FFF9ED / #27312E | the book page: warm paper and dark ink in both themes |

Paper and pictures (`page.*`, `art.*`) are the same in both themes, because paper is paper: page previews,
printing-sheet drawings and the book on Home. A few drawings of paper in `BookForge.py` use literal paper colours
for the same reason (white sheet, grey text area); everything else takes its colour from the tokens.

## Type

- Interface font: Segoe UI on Windows; SF Pro Text / Helvetica Neue / Helvetica on macOS; Inter, Cantarell, Noto
  Sans, DejaVu Sans or Liberation Sans on Linux (the first one installed). BookForge doesn't install fonts for its
  own interface.
- Display font (titles, the BookForge name): Georgia, Gelasio, EB Garamond, DejaVu Serif, Liberation Serif, Times.
- Monospace (log): Consolas, Menlo, DejaVu Sans Mono, Liberation Mono, Courier.
- Sizes in points: caption and small 9, body, label and button 10, card title 12, heading 14, page title 18,
  display 24. Nothing is smaller than 9 pt.

## Sizes and spacing

Pixels at 96 dpi; multiply by the window's scaling (`bf_ui_shell.scaling`), so 150 % and 200 % displays get the
same proportions.

- Spacing steps: 2, 4, 8, 12, 16, 24, 32.
- Corner radius: fields 7, buttons 9, cards 13, pills fully round.
- Heights: small button 29, field 36, button 38. Top bar 72, steps bar 64, footer 58.
- Sidebar 220 wide (the user can drag it from 190 to 380, or collapse it to a rail of icons).
- Window minimum 900 × 560; every screen is checked at 1024 × 640, 1366 × 768 (125 %) and 1600 × 1000, and at 150 %
  and 200 % scaling.

## The window

From top to bottom: the top bar (BookForge, the project card, New, Open, Save, Settings, Help, Light/Dark, Check
for updates), the steps bar (the seven steps; a tick only where it is really true: the source was read, or the
printing files were made from the current settings), then the sidebar on the left and the open step on the
right, and the footer (Back, the status line with its mark, the project line, Log, Preview book, Continue).

Each step is a `StagePage`:
- the heading (the step's name, what it is for, its actions on the right);
- in Guided mode only, the guidance panel: Step N of 7, Required / Recommended / Optional, what to do, a
  recommended start and Next;
- the main column of cards, made with `App.group(...)`; every card with a title is a section in the sidebar;
- a side column (previews, summaries, Ready to generate) that scrolls on its own.

Previews say what they are: *Sample* is drawn from the settings; after Preview book the side column shows the
exact printed page, and *Out of date* when a setting changed since.

## Two layouts

- `bf_ui_exp.layout(app)` is "experimental" or "legacy" (kept in `ui.json`); `set_layout` redraws the window with the
  book, its changes and the open step kept. Nothing about a layout is saved in a project.
- Every setting is made once, in `BookForge.py`, and is reachable in both layouts: the Experimental layout moves the
  same controls and never has a second copy with a rule of its own. `tests/test_ui_experimental_300.py` checks that
  every control of 2.5 is there and that the files a book makes are the same, byte for byte, in both.
- In `BookForge.py` the layout is only asked about with `self._exp`; what is new lives in the `bf_ui_exp*` files.

## Guided and Advanced

Both modes show the same settings on the same steps and change the same book; switching never changes a setting.
A card made with `group(..., advanced=True)` is closed in Guided mode and open in Advanced mode, and its heading
opens or closes it in either mode. A closed card that holds settings different from the defaults shows a
"N changed" badge. The guidance texts are `App.GUIDE`; the choice is kept in `ui.json` (not in projects).

## Components to reuse

- A setting: a label above or beside the control, the control bound to `App.var(key)`, and a hint under it in
  plain words that says what the setting does now (not just its name).
- A card: `App.group(parent, "Title", icon=..., desc=..., advanced=...)`.
- Help for a bookbinding word: `bf_help.attach(widget, "term")` or a `HelpTip` (the **?**); add new terms to
  `bf_help.TERMS` with a `where` path written as "Step → Section".
- Messages: `ValidationMessage` under the control it is about (error red, warning amber); the status line
  (`App._say(text, kind)`) for what just happened; `InfoPanel` for longer notes.
- Empty states: `EmptyState` with what is missing and the one action that fixes it.
- Dialogs: `bf_ui_kit.Dialog` (themed; Escape cancels, Enter presses the default button - make the safe
  choice the default when something could be lost).
- Pointing to another place in the app: "Print & Export → Book cover" (step → section), the names exactly as shown.

## Keyboard and accessibility

- Tab and Shift+Tab reach only the open step: top bar → steps bar → sidebar → the step → footer. The focused
  control is scrolled into view and has a 2 px focus ring in `border.focus`.
- Ctrl+1 … Ctrl+7 open the steps, Ctrl+P previews, Ctrl+G generates, F1 explains the focused setting; the sidebar
  takes Up/Down and Enter. Help never needs hovering: every **?** opens with Enter or Space and closes with Escape.
- Every text and outline meets the contrast above in both themes.
- Long labels wrap rather than being cut; check new texts in the longest languages (Russian, Bengali, Vietnamese).

## Rules for changes

- Colours from the tokens only. A new token needs both themes and, for text or outlines, an entry in
  `AUDIT_PAIRS`.
- Every shown text in English through `T()` / `N_()`; run `python tools/i18n_extract.py` and add the
  translations to `locales/`.
- A control that changes the book must use an existing setting key (or a new key with a default that prints
  exactly as before), so projects, presets and `settings.json` keep working.
- Don't change engine files for interface work; `tests/test_ui_freeze.py` checks they keep their logic.
- Run the interface tests (`tests/test_ui_*.py`), `python tools/ui_smoke.py` (every step, both themes, two window
  sizes; see its first lines for the command) and `python tools/ui_golden.py check BASE_DIR NEW_DIR` (books made
  through the command line, compared with a baseline made with `make`) before calling a change done.
