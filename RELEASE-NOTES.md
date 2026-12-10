# Mathix 0.1.1 — fixes and a light theme

Mathix is a native Linux, offline notebook for studying math and engineering.
Your notes are plain Markdown files on disk; Mathix is the editor on top.

**If you use 0.1.0, please update.** This version fixes problems found by an external review,
some of which could lose text you had just typed (see "Fixed" below).

## New
- **Notebook paper and serif titles.** The margin line shows in both paper modes; with the grid
  off you get ruled lines, one under each line of text. Titles are set in a serif font.
- **Light theme.** Settings > Appearance > Theme: follow the system (it changes by itself when
  your desktop does), dark or light. It switches while the app runs.
- Mathix **reopens the note** you had open when you closed it.
- `mathix note.md` opens that note, and "Open with Mathix" works in the file manager.
- **Zoom** the text with Ctrl + mouse wheel (or Ctrl + `+` / `-`); Ctrl + `0` resets it.
- **Find in the note** with Ctrl+F.
- Debian/Ubuntu package (`.deb`) with menu entry, icons and AppStream description.

## Fixed
- A failed save (disk full, no permission) could lose text when you opened, renamed or deleted
  another note, or closed the window. Now the action is cancelled and the text stays.
- Saving a note no longer changes its Windows line endings (CRLF) or removes its BOM.
- Backups: old file dates no longer break them, new and deleted notes trigger a backup, they
  run in the background (no freezing) and a warning shows when they keep failing.
- A damaged `config.json` or `libraries.json` no longer stops Mathix from starting.
- A huge formula such as `\hspace{100000}x` is refused instead of drawing an enormous image.
- Names with invisible or reserved characters are refused when creating notes and folders.

## Install
**Ubuntu / Debian / Zorin:** download `mathix_0.1.1_amd64.deb` and run
`sudo apt install ./mathix_0.1.1_amd64.deb`. To check the download, compare
`sha256sum mathix_0.1.1_amd64.deb` with the `.sha256` file on this page.

**Any Linux with Python 3.11+:**
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install mathix-0.1.1-py3-none-any.whl
mathix --install-desktop   # optional: adds Mathix to your app menu
mathix
```

## Known limits
- Nested grids, `array` and `\left\{ \begin{aligned}…\right.` fall back to raw text in the popup.
- The editor highlighter still italicizes `\*escaped\*` text.
- The window title bar and system dialogs follow your desktop theme, not Mathix's.
- Opening a note from the command line while Mathix is already running shows the
  "already running" message; close the other window first.

Full details in CHANGELOG.md.
