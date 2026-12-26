# Mathix

**A notebook for studying math and engineering, for Linux and Windows.** Plain Markdown notes on your own disk, formulas drawn as you write them, and nothing that needs the internet.

<p>
  <img src="assets/mathix-print-gruvbox-light.png" alt="Mathix with Gruvbox, light theme" width="49%">
  <img src="assets/mathix-print-catppuccin.png" alt="Mathix with Catppuccin, dark theme" width="49%">
</p>
<p>
  <img src="assets/mathix-print-e-ink.png" alt="Mathix with E-Ink, light theme" width="49%">
  <img src="assets/mathix-print-ecology-green.png" alt="Mathix with Ecology Green, dark theme" width="49%">
</p>

[Website](https://adamjeiel.github.io/mathix/) · [Português (Brasil)](README.pt-BR.md) · [User guide](docs/user-guide.md) · [Changelog](CHANGELOG.md)

## What you get

- **Plain files.** Your notes are ordinary `.md` files in ordinary folders; edit them with any other program.
- **Formulas where you write them.** Type `$x^2$` or `$$\frac{a}{b}$$` and rest the cursor on it: a popup shows it typeset like LaTeX. The file keeps the plain text.
- **Images.** Paste a screenshot: it is saved next to your notes and linked as normal Markdown.
- **Search in all notes**, a symbol panel, dark and light themes, and four languages (English, Português, Español, Deutsch).
- **Your look.** Five ready-made color schemes (Gruvbox, Catppuccin, E-Ink, Ecology Green, Gran Turismo), each with a dark and a light version, and every color, font and title size in one text file, `appearance.toml`.
- **Safe and offline.** Autosave with atomic writes, deletes go to the trash, automatic backups, no account, no network.

## Install

**Windows 10 / 11:** download `Mathix-<version>-setup.exe` from the [latest release](https://github.com/adamjeiel/mathix/releases/latest) and run it (no administrator rights needed). Windows may warn "Windows protected your PC" because the installer is not code-signed: choose **More info**, then **Run anyway**. A portable `.zip` is there too.

**Ubuntu / Debian / Zorin:** download `mathix_<version>_amd64.deb` from the same page, then:

```bash
sudo apt install ./mathix_1.1.0_amd64.deb
```

Other systems, or to run from source: see [Installing from source](docs/user-guide.md#installing-from-source).

## Quick start

1. Click **Open Library** (bottom of the sidebar) and choose a folder with your notes, or an empty one.
2. Press **Ctrl+N** to create a note and type. It is saved by itself.
3. Write a formula between dollar signs and rest the cursor on it.

Shortcuts, how to write code and formulas, and where Mathix keeps its files are in the [user guide](docs/user-guide.md).

## For developers

Setup, checks and conventions: [CONTRIBUTING.md](CONTRIBUTING.md). How the code is organized: [ARCHITECTURE.md](ARCHITECTURE.md). Scope and roadmap: [`docs/development/scope.md`](docs/development/scope.md).

## License

Free software under the **GNU General Public License v3.0**. See [LICENSE](LICENSE).
