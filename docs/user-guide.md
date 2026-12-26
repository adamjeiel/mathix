# Mathix user guide

Everything about *using* Mathix that does not fit on the front page. [Português (Brasil)](user-guide.pt-BR.md) · [Back to the README](../README.md)

## Edits Mathix makes to your notes
On the first run Mathix asks two Yes / No questions (or you can skip, which means No). They decide
whether Mathix may (1) align table columns when you leave a table and (2) fix image links when you
move a note. With No, your text is never changed by itself. The status bar shows **Auto-edit: on / off**;
click it to review. Change the answers any time in Settings > Behavior > Edits to my notes. Your notes
stay plain `.md` files: Mathix adds no hidden data or special syntax. Things you start yourself, like
Ctrl+Shift+T, always work.

## Shortcuts

| Keys | What it does |
| --- | --- |
| Ctrl+N | New note (in the selected folder) |
| Ctrl+S | Save now |
| Ctrl+B / Ctrl+I | Bold / italic for the selected text |
| Ctrl+\ | Show or hide the sidebar |
| Ctrl+Enter | Draw the formula under the cursor right away |
| Ctrl+E | Switch between the editor and a read-only preview (formulas and images drawn). Clicking the preview goes back to the editor at that spot (can be turned off in Settings) |
| Ctrl+F | Find in the open note |
| Ctrl+Shift+F | Search in all notes |
| Ctrl+Shift+T | Make the columns of the Markdown table under the cursor the same width |
| Ctrl + wheel, Ctrl+`+` / `-` / `0` | Zoom the text, reset the zoom |
| F2 / Del | Rename / move to trash (in the sidebar) |
| Drag and drop | Move a note, image or folder into another folder (in the sidebar) |

## Writing code and images

- Code: `` `inline` `` and fenced blocks with three backticks, or, on keyboards where the backtick is a dead key (like the Brazilian ABNT2), `'inline'` and blocks fenced with three apostrophes. An apostrophe only starts code after a space or punctuation, so `it's` and `d'água` stay plain text.
- Colored code: write the language after the opening fence, for example ` ```python ` or ` ```c ` (also `py`; any letter case). Keywords, strings, numbers, comments and well-known names get colors, and the text of the note is never changed. Other languages are shown as plain code. In a block fenced with apostrophes, a Python `'''` string would close the block, so use backticks for Python.
- Tables: write them with `|` bars. Table lines use a fixed-width font so the bars line up. **Ctrl+Shift+T** with the cursor in a table makes every column as wide as its widest cell (one undo step; bars inside `code` or `$formulas$` and `\|` are never treated as column borders). If you allow it (Settings > Behavior), when the cursor leaves a table Mathix lines up its columns by itself (Ctrl+Z undoes just that; and the right-click menu has "Format table"). Read-only text and tables inside code blocks are never touched.
- Images: paste with Ctrl+V. The link is relative to the note, so the files keep working in any other Markdown program. Backups include the images too.

## The sidebar

- **Move things:** drag a note, image or folder onto a folder to move it there (drop on empty space to move it to the library's top level). Nothing is ever overwritten: if the folder already has an item with that name, you get a message and nothing moves. Moving a note also adjusts its image links (`![](Anexos/a.png)` becomes `![](../Anexos/a.png)`, and so on) so the pictures still show.
- **Resize:** drag the right edge of the sidebar (the pointer becomes a double arrow). The width is remembered.

## Formulas

- `$...$` is a formula inside a line. The opening `$` is not followed by a space and the closing one does not follow a space, so `it costs $5 and $6` is not math. `\$` is a plain dollar sign.
- `$$...$$` is a formula on its own and may span several lines.
- Supported: fractions, roots, powers and subscripts, sums, products, integrals, limits, Greek letters, vectors, `\text{...}`, `\mathbb`, `\mathbf`, and the grids `matrix`, `pmatrix`, `bmatrix`, `Bmatrix`, `vmatrix`, `Vmatrix`, `cases`, `align` and `aligned`.
- If a formula cannot be drawn, the popup shows its raw text. Nothing is lost and no error window appears.
- Not yet: grids inside grids, `array`, `\left\{ ... \right.` around an `aligned` block. More in [`docs/development/formula-rendering.md`](development/formula-rendering.md).

## Color schemes

Settings > Appearance > **Color scheme** lists five ready-made looks, each with a dark and a light version: Gruvbox (the default), Catppuccin, E-Ink, Ecology Green and Gran Turismo. Pick one and Mathix repaints at once, before you press OK (Cancel undoes it). Under it, colors are grouped as primary (surfaces and text), secondary (buttons, lines, titles) and accent (highlights and status): click a swatch to change it, use its **Reset** button to go back, or **Restore scheme colors** for all. The window's search box finds any option, every option has a tooltip, and **Reset this page** puts one page back to its defaults. Options are grouped as General, Appearance, Editor, Behavior and Backup. The dark / light / system choice just above it still decides which version you see.

A scheme is just a complete `appearance.toml`, so applying one **replaces your appearance file**. If the file holds your own edits, Mathix asks first and keeps your old file next to it as `appearance.toml.bak`. After applying, you can keep editing the file by hand ("Edit appearance file"). To go back to the default, apply Gruvbox.

You can make your own scheme: copy any file from `src/mathix/ui/resources/themes/` (or the file Mathix generates), change the colors and use it as your `appearance.toml`.

## Smooth animations
Fades, slides and button feedback are short and calm. If you prefer an instant interface, turn off
Settings > Appearance > **Smooth animations**.

## Where things are stored

| What | Where |
| --- | --- |
| Your notes | The library folder you chose |
| Backups | `~/.mathix/backups/<library>/` (outside the library; changeable in Settings) |
| Settings | `~/.config/mathix/config.json` (Windows: `%APPDATA%\mathix\config.json`) |
| Colors, fonts, title sizes | `appearance.toml` in the same folder as the settings (created by the button in Settings) |
| Pasted images | The attachments folder inside your library (`Anexos` by default) |

## Restoring a backup

Backups are ordinary `.zip` files with your notes and images, in `~/.mathix/backups/<library>-<code>/` unless you chose another folder (Settings > Backup opens it).

1. Close Mathix.
2. Pick the zip by the date and time in its name.
3. Extract it into a **new, empty folder**, not over your library.
4. Open Mathix, use **Open Library** and choose that folder. Compare before deleting anything.

## Installing from source

You need **Linux** and **Python 3.11 or newer** (built and tested on Zorin OS / Ubuntu 24.04).

```bash
sudo apt install python3-venv          # only if the next command complains about venv
git clone https://github.com/adamjeiel/mathix.git
cd mathix
python3 -m venv .venv
source .venv/bin/activate
pip install .
mathix
```

Each time you open a new terminal, run `source .venv/bin/activate` inside the `mathix` folder before using `mathix`.

If Qt says it cannot load the platform plugin `xcb`, install one missing system library and try again:

```bash
sudo apt install libxcb-cursor0
```

**Add Mathix to the application menu** (only for your user, no administrator rights):

```bash
mathix --install-desktop      # undo with: mathix --uninstall-desktop
```

Other options: `mathix --version`, `mathix --help`.
