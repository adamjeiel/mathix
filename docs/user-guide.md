# Mathix user guide

Everything about *using* Mathix that does not fit on the front page. [Português (Brasil)](user-guide.pt-BR.md) · [Back to the README](../README.md)

## Shortcuts

| Keys | What it does |
| --- | --- |
| Ctrl+N | New note (in the selected folder) |
| Ctrl+S | Save now |
| Ctrl+B / Ctrl+I | Bold / italic for the selected text |
| Ctrl+\ | Show or hide the sidebar |
| Ctrl+Enter | Draw the formula under the cursor right away |
| Ctrl+F | Find in the open note |
| Ctrl+Shift+F | Search in all notes |
| Ctrl + wheel, Ctrl+`+` / `-` / `0` | Zoom the text, reset the zoom |
| F2 / Del | Rename / move to trash (in the sidebar) |

## Writing code and images

- Code: `` `inline` `` and fenced blocks with three backticks, or, on keyboards where the backtick is a dead key (like the Brazilian ABNT2), `'inline'` and blocks fenced with three apostrophes. An apostrophe only starts code after a space or punctuation, so `it's` and `d'água` stay plain text.
- Images: paste with Ctrl+V. The link is relative to the note, so the files keep working in any other Markdown program. Backups do not include images yet.

## Formulas

- `$...$` is a formula inside a line. The opening `$` is not followed by a space and the closing one does not follow a space, so `it costs $5 and $6` is not math. `\$` is a plain dollar sign.
- `$$...$$` is a formula on its own and may span several lines.
- Supported: fractions, roots, powers and subscripts, sums, products, integrals, limits, Greek letters, vectors, `\text{...}`, `\mathbb`, `\mathbf`, and the grids `matrix`, `pmatrix`, `bmatrix`, `Bmatrix`, `vmatrix`, `Vmatrix`, `cases`, `align` and `aligned`.
- If a formula cannot be drawn, the popup shows its raw text. Nothing is lost and no error window appears.
- Not yet: grids inside grids, `array`, `\left\{ ... \right.` around an `aligned` block. More in [`docs/development/formula-rendering.md`](development/formula-rendering.md).

## Color schemes

Settings > Appearance > **Color scheme** lists five ready-made looks, each with a dark and a light version: Gruvbox (the default), Catppuccin, E-Ink, Ecology Green and Gran Turismo. Pick one and press **Apply**: Mathix repaints at once. The dark / light / system choice just above it still decides which version you see.

A scheme is just a complete `appearance.toml`, so applying one **replaces your appearance file**. If the file holds your own edits, Mathix asks first and keeps your old file next to it as `appearance.toml.bak`. After applying, you can keep editing the file by hand ("Edit appearance file"). To go back to the default, apply Gruvbox.

You can make your own scheme: copy any file from `src/mathix/ui/resources/themes/` (or the file Mathix generates), change the colors and use it as your `appearance.toml`.

## Where things are stored

| What | Where |
| --- | --- |
| Your notes | The library folder you chose |
| Backups | `~/.mathix/backups/<library>/` (outside the library; changeable in Settings) |
| Settings | `~/.config/mathix/config.json` (Windows: `%APPDATA%\mathix\config.json`) |
| Colors, fonts, title sizes | `appearance.toml` in the same folder as the settings (created by the button in Settings) |
| Pasted images | The attachments folder inside your library (`Anexos` by default) |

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
