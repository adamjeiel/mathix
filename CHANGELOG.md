# Changelog

All notable changes to Mathix are recorded here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.1.0] - 2026-12-06

First release: the MVP described in `docs/development/scope.md`.

### Added
- Application-menu launcher: `mathix --install-desktop` (and `--uninstall-desktop`), plus `--version` and `--help`.
- Language selector with English, Português (Brasil), Español and Deutsch; every text lives in translation files
  (`src/mathix/i18n/locales/`). The choice applies the next time Mathix starts.
- Formulas drawn in a popup under the cursor (matplotlib mathtext, with own layout for matrices, `cases`
  and `align`); shows when the text cursor rests inside `$...$` / `$$...$$` (or with Ctrl+Enter) or when the mouse rests over a formula, and can be turned off in Settings.
- Create, rename and delete notes and folders from the app (delete goes to the system trash).
- Shortcuts Ctrl+N, Ctrl+S, Ctrl+B, Ctrl+I and Ctrl+\ ; Markdown highlighting; line numbers.
- Automatic periodic backups to `~/.mathix/backups/`.
- Compact auto-hide sidebar that shows the real folders and notes on disk.
- Settings window (startup library, fonts, autosave delay, grid, line numbers, sidebar, backups).
- Warning when a note is changed outside Mathix while it is open; the user's text is never lost
  (overwrite, or keep it as a separate "conflito" copy).
- Continuous integration (Ruff, mypy, pytest), pre-commit configuration, CONTRIBUTING.md and this changelog.

### Changed
- The formula popup now opens below the last line of a multi-line formula, so it no longer covers the formula.
- Documentation brought up to date with the current strategy: formula rendering decided (matplotlib mathtext
  plus an own layout for matrices, `cases` and `align`, shown in a popup at the cursor; ADR 0002 accepted),
  the step-by-step solving engine recorded as a separate future project (ADR 0003), scope, architecture,
  README, AI guide and UI specification updated.
- Settings has a "Markdown" page: a reference of every syntax the editor understands (checked by tests
  against the real highlighter).
- New look ("Gruvbox refined"): layered surfaces with an amber accent, a status bar
  (note, save state, words, cursor), a titled file tree with its own icons, a card-style symbol panel,
  thin scroll bars, a roomier Settings window, and an app icon. See `docs/development/design.md`.
- The folder tree now reads the real filesystem: the disk is the source of truth.
- Documentation: single source of truth for scope (`docs/development/scope.md`), explicit module dependency table,
  and architecture decision records in `docs/decisions/`.
- Stricter Ruff rules (bug-finding, modern syntax, pathlib) and stricter mypy settings.
- Tests no longer write to the real home directory.

### Removed
- The unused topbar module and its test (its buttons now live in the sidebar footer).
- Unused legacy code: folder, note and tag services and JSON repositories, and their models.

[Unreleased]: https://github.com/adamjeiel/mathix/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/adamjeiel/mathix/releases/tag/v0.1.0
