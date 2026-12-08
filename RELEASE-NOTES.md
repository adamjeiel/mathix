# Mathix 0.1.0 — first public release

Mathix is a native Linux, offline notebook for studying math and engineering.
Your notes are plain Markdown files on disk; Mathix is the editor on top.

## Highlights
- Markdown notebook with a folder tree, safe autosave and system-trash deletion.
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

## Known problems in 0.1.0 (fixed in 0.2)
An external review found problems that you should know about before trusting 0.1.0 with
important notes. Keep your own copy of anything valuable until you update to 0.2.
- If a save fails (disk full, no permission), opening, renaming or deleting another note, or
  closing the window, could lose the text you had just typed.
- Notes saved with Windows line endings (CRLF) or a BOM were silently converted when saved.
- A note with a date before 1980, or a new note with an old date, could stop or skip a backup;
  the automatic backup also ran on the window thread and could freeze it on big libraries.
- A damaged `config.json` or `libraries.json` could stop Mathix from starting.
- A formula such as `\hspace{100000}x` could make the popup try to draw an enormous image.
- Names with invisible or reserved characters were accepted when creating notes and folders.

## Known limits
- Nested grids, `array` and `\left\{ \begin{aligned}…\right.` fall back to raw text in the popup.
- Light theme arrives in 0.2.
- The editor highlighter still italicizes `\*escaped\*` text.

Full details in CHANGELOG.md.
