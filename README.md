# Mathix

**A native Linux notebook for studying math and engineering.** Plain Markdown notes on your own disk, formulas drawn as you write them, and nothing that needs the internet.

![Mathix App Screenshot](assets/mathix-print.png)

![Mathix App Screenshot](assets/mathix-print-claro.png)

[Português (Brasil)](README.pt-BR.md) · [Changelog](CHANGELOG.md) · [Architecture](ARCHITECTURE.md)

## What you get

- **Your notes are ordinary `.md` files** in ordinary folders. Mathix reads the disk as it is: move or edit files with any other program and Mathix simply shows them.
- **Formulas drawn where you write them.** Type `$x^2$` or `$$\frac{a}{b}$$` and rest the text cursor or the mouse on it: a popup shows the formula typeset like a LaTeX document, including matrices, `cases` and aligned equations. The file keeps the plain text.
- **A symbol panel** (Greek letters, integrals, sums, limits, sets, arrows...) that inserts LaTeX at the cursor.
- **Your look in one file.** Colors, fonts and title sizes live in a commented `appearance.toml` (Settings > Appearance > "Edit appearance file"); saving it updates the open window.
- **Search everywhere.** Ctrl+Shift+F searches the text of every note, ignoring case and accents, and opens the match at its line.
- **Images.** Paste a screenshot: it is saved in an attachments folder (configurable) and linked as normal Markdown, with a preview card.
- **Safe by design.** Autosave with atomic writes, a warning (never a lost text) when a note changes on disk behind your back, deletes go to the system trash, and automatic `.zip` backups of your notes.
- **Native and offline.** Qt Widgets (PySide6): no Electron, no web view, no account, no network.
- **Four languages:** English, Português (Brasil), Español and Deutsch.
- **A calm Gruvbox look**, dark or light (or following your desktop), with a compact sidebar that slides in from the left edge.

## Install

### Ubuntu / Debian / Zorin (recommended)

Download `mathix_<version>_amd64.deb` from the [latest release](https://github.com/adamjeiel/mathix/releases/latest) and install it. Apt also fetches the system libraries Qt needs:

```bash
sudo apt install ./mathix_0.1.1_amd64.deb
```

Mathix then appears in your app menu, or start it with `mathix`. Remove it with `sudo apt remove mathix`. The package is built for Ubuntu 24.04 (Python 3.12); for another Python version, build it yourself with `./packaging/deb/build-deb.sh`.

### From source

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

## Quick start

1. Click **Open Library** (bottom of the sidebar) and choose a folder that holds your notes, or an empty one. Mathix remembers it.
2. Press **Ctrl+N** to create a note. Type. It is saved by itself a moment after you stop typing.
3. Write a formula between dollar signs and rest the cursor or the mouse on it.
4. Open **Settings** (bottom of the sidebar) to change fonts, autosave, the grid, the sidebar, backups and the language. The **Markdown** page there is a quick reference of everything the editor understands.

### Shortcuts

| Keys | What it does |
| --- | --- |
| Ctrl+N | New note (in the selected folder) |
| Ctrl+S | Save now |
| Ctrl+B / Ctrl+I | Bold / italic for the selected text |
| Ctrl+\ | Show or hide the sidebar |
| Ctrl+Enter | Draw the formula under the cursor right away |
| F2 / Del | Rename / move to trash (in the sidebar) |

### Formulas

- `$...$` is a formula inside a line. The opening `$` is not followed by a space and the closing one does not follow a space, so `it costs $5 and $6` is not math. `\$` is a plain dollar sign.
- `$$...$$` is a formula on its own and may span several lines.
- Supported: fractions, roots, powers and subscripts, sums, products, integrals, limits, Greek letters, vectors, `\text{...}`, `\mathbb`, `\mathbf`, and the grids `matrix`, `pmatrix`, `bmatrix`, `Bmatrix`, `vmatrix`, `Vmatrix`, `cases`, `align` and `aligned`.
- If a formula cannot be drawn, the popup shows its raw text. Nothing is lost and no error window appears.
- Not yet: grids inside grids, `array`, `\left\{ ... \right.` around an `aligned` block. More in [`docs/development/formula-rendering.md`](docs/development/formula-rendering.md).

### Where things are stored

| What | Where |
| --- | --- |
| Your notes | The library folder you chose |
| Backups | `~/.mathix/backups/<library>/` (outside the library; changeable in Settings) |
| Settings | `~/.config/mathix/config.json` |

## For developers

```bash
git clone https://github.com/adamjeiel/mathix.git && cd mathix
python3 -m venv .venv && source .venv/bin/activate
pip install -e .[dev]
pre-commit install

ruff check src tests          # lint
ruff format --check src tests # formatting
mypy src                      # types
pytest                        # tests (QT_QPA_PLATFORM=offscreen on a server)
```

- Python 3.11+, PySide6 (Qt Widgets), matplotlib (formula drawing only), pytest, Ruff, mypy.
- The layers are `ui → core / editor / math / platform`, with strict dependency rules: see [ARCHITECTURE.md](ARCHITECTURE.md).
- Every text the user reads goes through `tr("key")`: see [`docs/development/translations.md`](docs/development/translations.md).
- Rules for people and AI agents who write code: [AI-GUIDE.md](AI-GUIDE.md) and [CONTRIBUTING.md](CONTRIBUTING.md).
- What is in scope, what comes next: [`docs/development/scope.md`](docs/development/scope.md). Why things were decided as they were: [`docs/decisions/`](docs/decisions/).
- Publishing a version: [`docs/development/release-checklist.md`](docs/development/release-checklist.md).

```text
mathix/
├── src/mathix/
│   ├── app.py, __main__.py   start-up and command-line options
│   ├── i18n/                 translations (English, Português, Español, Deutsch)
│   ├── core/                 libraries and safe operations on notes and folders
│   ├── editor/               Markdown editor, highlighting, autosave
│   ├── math/                 LaTeX, symbols, formula under the cursor, formula drawing
│   ├── ui/                   windows, panels, dialogs, themes
│   └── platform/             paths, atomic writes, backups, settings, desktop launcher
├── tests/unit/               unit and interface tests
├── docs/                     decisions and development notes
└── packaging/flatpak/        (planned)
```

## Principles

1. **Reliability first:** atomic writes, backups, nothing is deleted for good.
2. **Fully offline:** no feature needs the network.
3. **Your files, your disk:** Markdown is the source of truth; Mathix has no database of your notes.
4. **Native interface:** Qt Widgets, no web technology.
5. **Small, clear modules:** easy for people and for AI agents to maintain.

## Roadmap

The list of what is in, what is next and what is postponed lives in [`docs/development/scope.md`](docs/development/scope.md). The step-by-step solving of math problems is planned as a separate project ([ADR 0003](docs/decisions/0003-solving-engine.md)).

## License

Mathix is free software under the **GNU General Public License v3.0**. See [LICENSE](LICENSE).
