# 0002 - LaTeX rendering engine

Status: ACCEPTED (2026-12-05, project owner). Implemented 2026-12-06.

## Decision
Formulas are drawn with **matplotlib's mathtext** (Computer Modern look), plus a small
**own layout step for grid-like environments** (matrices, `cases`, `align`), because
mathtext cannot draw those. The result is a PNG shown in a **popup next to the cursor**.
Everything sits behind one interface, so the engine can be replaced later without
touching the rest of the app.

Why: it is offline, pure Python, has no Chromium/Qt WebEngine, is GPL-3 compatible,
needs no build step or bridge, and is fast enough to render while the user writes.

## Evidence (measured 2026-12-05)
- 23 typical engineering formulas were tested. 19 rendered: fractions, roots (also n-th),
  integrals, sums, limits, partial derivatives, vectors (`\vec`, `\nabla`), `\left( \right)`,
  `\binom`, `\overline`, `\hat`/`\bar`/`\dot`, Greek letters, `\mathbf`, `\mathbb`,
  `\text{...}`, `\operatorname`.
- 4 failed: `matrix`, `pmatrix`, `cases`, `align`. All four are the same kind of thing
  (a grid of cells), so one own layout step covers them (see below).
- Speed: about 26 ms per formula once warm (first one about 137 ms). Importing matplotlib
  takes about 0.4 s, so it is imported on first use, not at startup. About 74 MB of RAM
  in the test process.

## Interface (the only thing the rest of the app may use)
```
render(latex: str, *, font_size: float, color: str, dpi: int) -> RenderedFormula
RenderedFormula: PNG bytes, width, height
raises FormulaRenderError   (the caller then shows the raw text)
```
- Lives in `math/rendering/` (no Qt: it returns bytes). The Qt widget that shows the image
  lives in `ui/widgets/`. `math/` still must not depend on `core/` or `ui/`.
- Results are cached by (latex, size, color, dpi).

## Grid environments (own layout step)
Read `\begin{pmatrix} ... \end{pmatrix}` ourselves: split rows on `\\` and cells on `&`,
draw each cell with mathtext, place the cells in a grid and draw the brackets, braces or
alignment ourselves.
- First version: `matrix`, `pmatrix`, `bmatrix`, `vmatrix`, `cases`, `align` / `aligned`.
- Nested grids and rare environments are not required for the MVP.

## Fallback
If a formula cannot be drawn (unknown command, unbalanced braces), show the raw text in
the popup, never an error dialog. Explained errors are planned for v0.2.

## Detection
Standard Markdown delimiters `$...$` and `$$...$$` (also over several lines). A lone `$5`
is not math (the highlighter already follows the same rule). Finding "the formula under the
cursor" is a pure function (`math/latex/cursor.py`), tested without Qt. The first version was
written by the assistant so the popup could work; the owner may rewrite it, and its tests
define what it must do.

## Display (MVP): popup at the cursor
- Appears when the text cursor rests inside a formula (about 300 ms), on a shortcut
  (Ctrl+Enter), or when the mouse pointer rests over a formula (about 400 ms); disappears
  when typing continues, the cursor leaves the formula, or the mouse moves away.
  These details are a starting point and may change after real use.
- Shown just below the cursor line (or the pointer), and below the last line of a
  multi-line formula, so it never hides what is being typed; same surface style as menus
  (see `docs/development/design.md`).
- How it is built, step by step: `docs/development/formula-rendering.md`.
- A read mode / side panel with every formula of the note rendered is planned for v0.2 and
  reuses the same renderer and cache.

## Dependencies
Adds `matplotlib` (which brings numpy, pillow, fonttools, kiwisolver and others). It is much
lighter than any web engine. It is added to `pyproject.toml` together with the implementation.

## Alternatives considered
- MicroTeX (C++), RaTeX, ziamath: not rejected for quality, only not chosen now (bridge or
  build cost, or maturity unknown). Because of the interface above, any of them can replace
  matplotlib later.
- KaTeX / MathJax: need a web engine. Forbidden by the project rules.
- Qt-only drawing of every LaTeX construct: too much work for the MVP.

## Consequences
- The MVP promise is "formulas, matrices, systems (`cases`) and alignments are drawn";
  unusual commands fall back to text.
- mathtext is not full LaTeX: packages, macros (`\newcommand`) and some commands are
  unsupported. The Markdown reference in Settings says what is shown.
- A future solver ("show answers", ADR 0003) only has to produce LaTeX text; it is not tied
  to this renderer.
