# How formulas are drawn

This page describes what the code does, in the order things happen. The decision behind
it is `docs/decisions/0002-latex-rendering-engine.md`.

The note on disk never changes: a formula is plain text such as `$x^2$`. The picture
exists only while the popup is open and is never saved.

## 1. Finding the formula (`math/latex/cursor.py`)

`find_formula_at(text, position)` answers "is this position inside a formula?" and
returns a `FormulaSpan(start, end, latex, display)` or `None`. It has no Qt in it.

- Only the paragraph around the position is read (the text between blank lines), so it
  stays fast in a long note.
- Code is hidden first (fenced blocks and `` `inline code` ``), so a `$` in code is ignored.
- One regular expression finds `$$...$$` (may span lines) and `$...$` (one line). The inline
  rules are the ones the editor's highlighter uses: the opening `$` is not followed by a
  space, the closing one does not follow a space and is not followed by a digit, and `\$`
  is an escaped dollar sign. So `$5 and $6` is not math.
- The position counts as inside from just before the opening `$` to just after the closing
  one. Qt counts positions in UTF-16 units and Python in characters (they differ after an
  emoji), so `utf16_to_index` and `index_to_utf16` convert between them.

## 2. Deciding when to show it (`ui/widgets/formula_popup_controller.py`)

One controller per editor. It listens to the editor and owns two single-shot timers:

- **Text cursor:** every cursor move hides the card and restarts a 300 ms timer. When it
  fires, and the editor has focus, the controller reads the text and the cursor position
  and asks step 1 for the formula. `Ctrl+Enter` skips the wait.
- **Mouse:** the editor's viewport has mouse tracking on. Every mouse move restarts a
  400 ms timer (and hides a card the mouse opened). When it fires, the controller asks Qt
  which character is under the pointer (`cursorForPosition`), ignores the empty space after
  the end of a line, and asks step 1 for the formula there.
- Typing, scrolling, losing focus and `Esc` hide the card. The Settings option turns both
  triggers off.
- The card is placed under the cursor line or under the pointer. For a formula that spans
  several lines it is moved to the line where the formula ends.

## 3. Drawing the picture (`math/rendering/renderer.py`)

`render(latex, font_size, color, dpi)` returns a transparent PNG (`RenderedFormula`: bytes,
width, height) or raises `FormulaRenderError`. It has no Qt in it and imports matplotlib
only when the first formula is drawn (about 0.4 s), so start-up is not slower.

1. **Clean up.** Commands mathtext does not know are rewritten or dropped: `\displaystyle`
   and friends are removed, `\le` becomes `\leq`, `\frac13` becomes `\frac{1}{3}`, and so
   on. Empty or very long (over 2000 characters) formulas are refused.
2. **Cut into pieces** (`grid.py`). The formula is split into plain math and grids:
   `A = \begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}` becomes the text `A =` and one grid.
   A grid is read by splitting rows on `\\` and cells on `&`. Supported: `matrix`, `pmatrix`,
   `bmatrix`, `Bmatrix`, `vmatrix`, `Vmatrix`, `cases`, `align`, `align*`, `aligned`.
   Unknown or nested environments raise `FormulaRenderError`.
3. **Measure.** Every piece of plain math and every cell is measured by matplotlib's own text
   machinery (width, height above the baseline, depth below it). Mathtext uses the
   Computer Modern font set, so the result looks like a LaTeX document.
4. **Lay out the grids** (`renderer.py`). Column width is the widest cell; row height is the
   tallest cell (with a minimum, so an empty cell does not collapse the row). Cells are
   centered (matrices), left-aligned (`cases`) or right/left alternating (`align`). The grid
   is centered on the math axis, a quarter of the font size above the baseline, which is
   where LaTeX puts the middle of a matrix.
5. **Draw the brackets** (`fences.py`). Parentheses are a parabola, square brackets three
   lines, bars straight lines and curly braces two quarter circles joined by a stem and a
   point. They are plain polylines stroked with round ends. The right-hand fence is the left
   one mirrored.
6. **Compose.** All pieces are placed side by side on one baseline in a figure whose size is
   exactly the content plus a small margin. Text is drawn with `Figure.text` and the brackets
   with `Line2D`, then the figure is saved as a transparent PNG at the requested dpi. The
   pixel size is read from the PNG header, so no image library is needed.
7. **Cache.** Results are kept by (latex, size, color, dpi) in an LRU cache of 128 entries,
   so resting on the same formula again is instant.

If anything fails, matplotlib's parse errors (`ValueError`) and our own checks all become a
single `FormulaRenderError`.

## 4. Showing it (`ui/widgets/formula_popup.py`)

`FormulaPopup` is a child widget of the editor's viewport, not a separate window. That way
it never steals focus, cannot be hidden behind another window and is positioned the same
way on X11 and Wayland. It ignores mouse events.

- The dpi given to `render` is `96 x devicePixelRatio`, and the pixmap is marked with the
  same ratio, so it is sharp on HiDPI screens.
- The formula is drawn 25% larger than the editor text, in the editor's text color.
- If the picture is wider than the editor it is scaled down to fit.
- It sits below the anchor; if there is no room below, above it; it is kept inside the
  editor horizontally.
- If `render` raises `FormulaRenderError`, the card shows the raw LaTeX in a monospace
  font instead. There is no error dialog.

## What is tested

- `tests/unit/math/test_formula_cursor.py`: which text is a formula, edges, code, escapes.
- `tests/unit/math/test_rendering_grid.py`: reading matrices and rejecting bad input.
- `tests/unit/math/test_rendering_fences.py`: bracket geometry.
- `tests/unit/math/test_rendering.py`: real drawing (skipped without matplotlib).
- `tests/unit/ui/test_formula_popup.py`: the card and the show/hide rules (skipped without Qt).

## Known limits

- Grids inside grids, and environments such as `array` or `split`, fall back to raw text.
- `\left\{ \begin{aligned} ... \end{aligned} \right.` falls back to raw text (an unbalanced
  `\left` is not valid mathtext).
- Fractions and sums are drawn in text style (smaller), because mathtext has no display style.
- mathtext supports most, not all, of LaTeX math. Anything it rejects shows as raw text.
