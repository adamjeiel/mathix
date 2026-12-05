# Changelog

All notable changes to Mathix are recorded here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- Create, rename and delete notes and folders from the app (delete goes to the system trash).
- Shortcuts Ctrl+N, Ctrl+S, Ctrl+B, Ctrl+I and Ctrl+\ ; Markdown highlighting; line numbers.
- Automatic periodic backups to `~/.mathix/backups/`.
- Compact auto-hide sidebar that shows the real folders and notes on disk.
- Settings window (startup library, fonts, autosave delay, grid, line numbers, sidebar, backups).
- Warning when a note is changed outside Mathix while it is open; the user's text is never lost
  (overwrite, or keep it as a separate "conflito" copy).
- Continuous integration (Ruff, mypy, pytest), pre-commit configuration, CONTRIBUTING.md and this changelog.

### Changed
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
- Unused legacy code: folder, note and tag services and JSON repositories, and their models.
