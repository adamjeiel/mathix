# Mathix 0.1.2 — images, search, your own colors, and Windows

Mathix is an offline notebook for studying math and engineering, for Linux and now Windows.
Your notes are plain Markdown files on disk; Mathix is the editor on top.

**0.1.2 is the first stable release.** 0.1.0 and 0.1.1 were early versions; this is the one to
install. Mathix now does what it set out to do, so don't expect a new release soon: from here on
it will be updated only when something important needs fixing.

## New
- **Windows 10 / 11.** `Mathix-0.1.2-setup.exe` installs for your user only (no administrator
  rights) and adds a Start menu entry. There is also a portable `.zip` for computers where you
  cannot install programs. The installer is not code-signed, so Windows asks once: choose
  **More info**, then **Run anyway**.
- **Images in notes.** Paste an image (Ctrl+V) and Mathix saves it in an attachments folder of
  your library (`Anexos` by default; change it in Settings > Editor) and writes the Markdown
  link. A card shows the image when the cursor rests on the link, the file tree lists your
  images, and a click opens them at full size inside Mathix.
- **Search in all notes (Ctrl+Shift+F).** Finds lines in every note as you type, ignoring case
  and accents; Enter opens the note at that line.
- **Your own colors and fonts.** Every color, the fonts and the title sizes live in one text
  file, `appearance.toml` (Settings > Appearance > "Edit appearance file"). Saving it updates
  the open window; a wrong value is ignored and reported.
- **Code with apostrophes.** `'code'` and `'''` blocks work next to backticks, for keyboards
  where the backtick is a dead key.
- **More Markdown styling.** Quote marks, task boxes (`[ ]` / `[x]`), horizontal rules, table
  bars and code backgrounds are colored.

## Fixed
- `pyproject.toml` was missing from the repository, which broke installing from source.

## Install
**Windows:** download `Mathix-0.1.2-setup.exe` (or the portable `.zip`) from this page and run it.

**Ubuntu / Debian / Zorin:** download `mathix_0.1.2_amd64.deb` and run
`sudo apt install ./mathix_0.1.2_amd64.deb`. To check the download, compare
`sha256sum mathix_0.1.2_amd64.deb` with the `.sha256` file on this page.

**Any Linux with Python 3.11+:**
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install mathix-0.1.2-py3-none-any.whl
mathix --install-desktop   # optional: adds Mathix to your app menu
mathix
```

## Known limits
- **Backups copy only `.md` files**, so pasted images are not in them. Copy your `Anexos`
  folder yourself until this is fixed.
- The Windows version is newer than the Linux one and has had less testing.
- Nested grids, `array` and `\left\{ \begin{aligned}…\right.` fall back to raw text in the popup.
- The editor highlighter still italicizes `\*escaped\*` text.
- The window title bar and system dialogs follow your system theme, not Mathix's.
- Opening a note from the command line while Mathix is already running shows the
  "already running" message; close the other window first.

Full details in CHANGELOG.md.
