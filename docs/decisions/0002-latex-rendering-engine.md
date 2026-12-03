# 0002 - LaTeX rendering engine

Status: OPEN (decision postponed until the rest of the MVP works)

## Fixed requirements (decided by the project owner, 2026-12-03)
- Offline, native, no Chromium / Qt WebEngine (also forbidden by AI-GUIDE).
- The engine sits behind one interface: `render(latex, size, color) -> image/SVG`.
  Swapping engines must not touch the rest of the app.
- If a formula cannot be rendered, show the raw text, never an error dialog.
- Must cover engineering math: matrices, align, cases, vectors, integrals.
  (Future "show answers" via SymPy produces such LaTeX.)
- License compatible with GPL-3.

## Candidates to evaluate (not yet verified)
- MicroTeX (C++, needs a bridge; check backend, build, Flatpak impact).
- ziamath (pure Python, MIT, SVG output; check matrix/align/cases support).
- RaTeX (check bindings and maturity).
- matplotlib mathtext: fallback only; lacks matrix/align/cases.

## Display (MVP)
Fixed preview strip below the editor showing the formula at the cursor, or the
last closed formula. Read/side-by-side mode is for v0.2.

## Detection
Standard Markdown delimiters `$...$` and `$$...$$`; render when the closing
delimiter is typed or the cursor leaves the formula. A lone `$5` is not math.
