# Mathix 1.1.0 — read-only preview and ruled paper like a notebook

Mathix is an offline notebook for studying math and engineering, for Linux and Windows.
Your notes are plain Markdown files on disk; Mathix is the editor on top.

## New
- **Read-only preview (Ctrl+E).** See the open note as a finished page: formulas drawn,
  images, tables and colored code in place. It never changes the `.md` file, and Ctrl+E
  returns to the editor near the same place. A pasted screenshot shows too.
- **Click to edit.** Click the text in the preview and you go back to the editor at that spot.
  Settings > Behavior turns this off.
- **Backup instructions.** How to restore a backup, in English and Portuguese.

## Changed
- **Ruled paper like a real notebook.** The lines are equally spaced all down the page, in the
  editor and in the preview. In the editor every line is exactly one row tall (a title two
  rows); in the preview the text sits on the rows, with one blank row between paragraphs.
- **New website screenshots**, one per color scheme, showing the preview.

## Fixed
- Renaming or moving the open note no longer turns its CRLF line endings and BOM into LF
  without BOM on the next save, also when a move or delete fails or image links are adjusted.

## Install
**Windows:** download `Mathix-1.1.0-setup.exe` (or the portable `.zip`) from this page and
run it.

**Ubuntu / Debian / Zorin:** download `mathix_1.1.0_amd64.deb` and run
`sudo apt install ./mathix_1.1.0_amd64.deb`. To check the download, compare
`sha256sum mathix_1.1.0_amd64.deb` with the `.sha256` file on this page.

**Any Linux with Python 3.11+:**
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install mathix-1.1.0-py3-none-any.whl
mathix --install-desktop   # optional: adds Mathix to your app menu
mathix
```
