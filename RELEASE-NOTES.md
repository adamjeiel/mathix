# Mathix 0.1.0 — first public release

Mathix is a native Linux, offline notebook for studying math and engineering.
Your notes are plain Markdown files on disk; Mathix is the editor on top.

## Highlights
- Markdown notebook with a folder tree, tabs, search and system-trash deletion.
- LaTeX support with a formula popup rendered next to the text cursor or the mouse pointer
  (matplotlib mathtext, no browser engine, fully offline).
- Interface in English, Português, Español and Deutsch.
- Dark Gruvbox-inspired theme, compact sidebar, Settings window, automatic backups.
- Application launcher: `mathix --install-desktop` / `mathix --uninstall-desktop`.

## Install
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install mathix-0.1.0-py3-none-any.whl
mathix --install-desktop   # optional: adds Mathix to your app menu
mathix
```
Requires Python 3.11+ on Linux.

## Known limits
- Nested grids, `array` and `\left\{ \begin{aligned}…\right.` fall back to raw text in the popup.
- Light theme arrives in 0.2.
- The editor highlighter still italicizes `\*escaped\*` text.

Full details in CHANGELOG.md.
