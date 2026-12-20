# Mathix 1.0.0 — drag-and-drop, tables, colored code, and a polished UI

Mathix is an offline notebook for studying math and engineering, for Linux and Windows.
Your notes are plain Markdown files on disk; Mathix is the editor on top.

**1.0.0 is the stable release.** This version brings the features that were planned for the
first stable version: drag-and-drop in the sidebar, table formatting, syntax highlighting for
code blocks, and a completely reorganized Settings window with live previews.

## New
- **Backups include images.** The backup zip now holds the library's images next to the notes,
  so a restore keeps every image link working; adding or changing an image also triggers a new
  backup.
- **Move notes by dragging.** Drag a note, image or folder onto another folder in the sidebar.
  It never overwrites, a folder can not go into itself, and the open note stays attached to
  autosave. The image links of a moved note are adjusted so its pictures still show.
- **Resizable sidebar.** Drag the right edge of the sidebar; the width is remembered.
- **Tables.** Table lines use a fixed-width font so the bars line up, and Ctrl+Shift+T makes
  the columns of the table under the cursor the same width. Tables also line up by themselves
  when the cursor leaves them (one undo step; can be turned off in Settings; also in the
  right-click menu).
- **Colored code.** Blocks fenced with ````python or ````c color keywords, strings, numbers,
  comments and well-known names, in every color scheme.
- **Justified text** is now on by default; Settings > Editor > Justify text turns it off.
- **Visual polish.** Themed buttons with smooth hover and a small press effect and a clear
  focus ring, soft fades when pages in Settings change, when dialogs open and when the symbol
  panel is shown or hidden, subtle shadows on floating cards, friendly empty states, a spinner
  while searching and a "Backing up..." mark in the status bar. Settings > Appearance > Smooth
  animations turns every animation off.
- **First-run welcome.** A short window asks, with a mandatory Yes / No for each, whether
  Mathix may align table columns and fix image links when a note is moved. "Skip" answers
  No to both. It is shown once; the choices live in Settings > Behavior > Edits to my notes.
- **Consent for edits.** Mathix changes the text of a note by itself only if allowed. Both
  permissions are off until you say Yes. The status bar shows "Auto-edit: on / off" (click
  to review). Notes always stay plain Markdown, and actions you start yourself always work.

## Changed
- **Settings window reorganized:** pages General, Appearance, Editor, Behavior, Backup; a
  search box; a tooltip on every option; "Reset this page"; colors grouped as primary /
  secondary / accent with a swatch and Reset button each. Themes, color schemes and fonts
  are previewed live on the real window (Cancel undoes it). The color scheme **Apply**
  button is gone: OK saves the choice.

## Install
**Windows:** download `Mathix-1.0.0-setup.exe` (or the portable `.zip`) from this page and
run it.

**Ubuntu / Debian / Zorin:** download `mathix_1.0.0_amd64.deb` and run
`sudo apt install ./mathix_1.0.0_amd64.deb`. To check the download, compare
`sha256sum mathix_1.0.0_amd64.deb` with the `.sha256` file on this page.

**Any Linux with Python 3.11+:**
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install mathix-1.0.0-py3-none-any.whl
mathix --install-desktop   # optional: adds Mathix to your app menu
mathix
```
