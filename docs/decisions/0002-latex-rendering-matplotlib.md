# 0002 - LaTeX rendering with matplotlib mathtext

Status: accepted (2026-12-03, decided by the project owner)

## Decision
Math is rendered offline with matplotlib's mathtext. Mathix is a virtual
notebook with conveniences for equations, not a full LaTeX engine.

## Consequences
- matplotlib becomes a dependency (added when rendering is implemented).
- Commands mathtext does not support are shown as raw text, not as an error.
- Full-LaTeX needs are left to future plugins (plugin system is postponed).
