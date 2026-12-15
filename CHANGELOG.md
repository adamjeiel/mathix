# Changelog

All notable changes to Mathix are recorded here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- **Color schemes.** Settings > Appearance > Color scheme: Gruvbox (default), Catppuccin, E-Ink,
  Ecology Green and Gran Turismo, each with a dark and a light version. Applying one writes it as
  your `appearance.toml` (asking first if the file holds your own edits, and keeping the old file
  as `appearance.toml.bak`); you can keep editing it by hand afterwards.

### Changed
- The README and the user guide mention the color schemes.

## [0.1.2] - 2026-12-15

Images in notes, search in all notes, an editable appearance file, code with apostrophes and
a Windows installer.

### Added
- **Windows installer.** `Mathix-<version>-setup.exe` installs for the current user only (no
  administrator rights) with a Start menu entry and an optional desktop icon, plus a portable
  `.zip`. GitHub Actions builds both on every release (`.github/workflows/windows.yml`,
  `packaging/windows/`), installs the result, starts it and uninstalls it as a check. The
  installer is not code-signed, so Windows SmartScreen asks for confirmation once.
- **Windows support in the code.** Settings are kept in `%APPDATA%\mathix` and logs and cache
  in `%LOCALAPPDATA%\mathix` (an explicit `XDG_*` variable still wins); the one-copy-at-a-time
  lock works on Windows too (it was Linux-only); `--install-desktop` says it is a Linux feature.
- **Images in notes.** Pasting an image (Ctrl+V), or image files copied from a file manager, saves
  them in an attachments folder of the library and writes a normal Markdown link such as
  `![](Anexos/img-20261210-042100.png)`, relative to the note. The folder name is set in
  Settings > Editor (default `Anexos`; a relative folder inside the library, anything else is
  refused with a message). The link has its own color in the editor, and a card shows the image
  when the cursor or the mouse pointer rests on it. Only images inside the library are shown:
  web addresses and paths that leave the library are refused.
- **Image viewer.** The file tree lists the library's images; clicking one opens it at full size
  inside Mathix (fit to the window; `+` / `-` or Ctrl + wheel zoom, `0` fits, `1` real size,
  Esc closes).
- **Search in all notes (Ctrl+Shift+F).** A window that reads every note in the background and
  lists the matching lines as you type; double-click or Enter opens the note at that line. Case
  and accents are ignored (`calculo` finds `Cálculo`), several words must be on the same line,
  and note names match too. Up to 300 results.
- **Appearance file.** Every color (interface and editor, dark and light), the fonts and the
  title sizes are in `~/.config/mathix/appearance.toml`, with every default and a comment on
  each line. Settings > Appearance > "Edit appearance file" creates and opens it. Saving the
  file updates the open window by itself; a wrong value is ignored and reported, never a crash.
- **Code with apostrophes.** `'code'` inline and `'''` blocks work next to backticks, for
  keyboards where the backtick is a dead key. An apostrophe only opens code after a space or
  punctuation, so `it's` and `d'água` stay text.
- **More Markdown styling.** Quote marks, task boxes (`[ ]` / `[x]`), horizontal rules and table
  bars are colored; quotes and code have a clearer background; code uses the system's
  fixed-width font.
- A test (`tests/unit/test_architecture.py`) that fails when an import breaks the dependency
  rules of `ARCHITECTURE.md`.

### Changed
- The README is now a short front page (what it is, install, first steps). Shortcuts, writing
  code and formulas, where files are stored and installing from source moved to
  `docs/user-guide.md` (and `docs/user-guide.pt-BR.md`).
- Documentation brought up to date: `ARCHITECTURE.md` (real directory tree, new sections),
  `docs/development/ui-spec.md` rewritten by topic, scope, release checklist grouped by area,
  both READMEs.

### Removed
- Unused code: the sidebar's typing-hide timer and its methods, `MarkdownHighlighter`'s
  `set_base_font_size`, the `LibraryError` and `BackupError` classes, `markdown_image` and the
  unused backup interval constant. The one-off `diag_code.py` script.

### Fixed
- `pyproject.toml` was missing from the repository (a commit had deleted it), which broke
  installing, the lint settings and the test settings. It is back.

## [0.1.1] - 2026-12-09

General fixes from an external audit (the most serious ones, also described in the 0.1.0 release
text, affected data safety), a light theme and a few small conveniences.

### Added
- Notebook paper: the margin line on the left now shows in both paper modes, and with the grid
  off the editor draws only horizontal rules, one under every line of text (like ruled paper).
- Ruled paper keeps its rhythm: every line is one row tall (headings of level 3 and below and
  inline code are drawn at the size where their font has the text's line height), and `#` and
  `##` titles are exactly two rows tall, with a rule through the middle, sitting on the lower one.
- Titles in a serif font (Source Serif 4 if it is shipped in `ui/resources/fonts`, otherwise a
  serif the system has): Markdown headings in the editor, library name, panel titles, the note
  path in the status bar, Settings pages and categories, and the Markdown reference.
- Mathix reopens the note that was open when it was closed (if it is still inside the library).
- `mathix note.md` opens that note at start; the application-menu launcher now accepts Markdown
  files (`MimeType` and `%f`), so "Open with Mathix" works in the file manager.
- Zoom the editor text with Ctrl + mouse wheel, Ctrl + `+` and Ctrl + `-`; Ctrl + `0` goes back to
  the size chosen in Settings.
- Find inside the open note with Ctrl+F (Enter / Shift+Enter for next / previous, Esc to close).
- AppStream metadata (`packaging/appstream`), installed with the `.deb` so software centers can
  describe Mathix.
- The release workflow also attaches a `.sha256` file next to the `.deb`.
- Debian/Ubuntu package (`.deb`): `packaging/deb/build-deb.sh` builds it, and a GitHub
  Actions workflow attaches it to every published release.
- Light theme (a darker, more colorful sidebar and panels, red Markdown titles). Settings > Appearance > Theme: follow the system (changes by itself when the desktop
  does), dark, or light. It switches while the app runs: colors, icons, the editor and the
  Markdown reference all follow.

### Removed
- Unused code: Markdown extraction helpers, the LaTeX text parser, `EditorState` and the unused
  editor signal. `[[note]]` links are still only highlighted; real links come in 0.2 (ADR 0001).

### Fixed
- Unsaved text could be lost when opening, renaming or deleting a note, or closing the window,
  if the save failed. Now the operation is cancelled and the text stays (closing asks what to do).
- Opening and saving a note no longer changes its line endings (CRLF) or removes its BOM.
- Backups: a note with a date before 1980 no longer breaks the backup; a new note with an old
  date, or a deleted note, now triggers a backup (it compares a list of notes, not only dates);
  symlinks pointing outside the library are not copied; restoring a backup with folder entries works.
- The automatic backup runs in the background, so the window does not freeze, and a small warning
  appears in the status bar when backups keep failing.
- One default backup folder, `~/.mathix/backups` (the internal helper pointed to another place).
- A damaged `config.json` (valid JSON that is not an object) or an out-of-range autosave delay no longer
  causes errors; the unused `theme` setting was removed.
- A damaged `libraries.json` is kept as `libraries.json.corrupt-<time>` and Mathix starts with an empty
  list instead of failing; unreadable entries and a bad active-library id are skipped.
- Startup problems are now visible: an error dialog (or stderr and the log), a non-zero exit code when
  the GUI cannot be imported, and the "development status" line is printed only with `--headless`.
- Formulas: `text.usetex` is forced off (a user's matplotlibrc could make Mathix run an external `latex`),
  and absurdly large formulas such as `\hspace{100000}x` are refused instead of building a huge image.
- Symbols from the toolbar now place the cursor in the first `{}` slot, put selected text inside it,
  and return the focus to the editor.
- Pressing Enter on a note in the sidebar opens it (a click still opens it only once).
- A note that is a symbolic link opens read-only, with a warning shown once per note.
- Names for notes and folders reject control and invisible characters (such as the right-to-left override),
  `< > : " | ? *`, Windows device names (`CON`, `NUL`...) and a trailing dot.
- The "conflict" word in the name of a saved conflict copy is translated.
- A one-line ```code``` no longer makes the rest of the note look like code; the highlighting of
  `$...$` now follows the same rules as the formula popup.
- Typing in big notes is lighter: the text is no longer copied on every keystroke, the word count
  waits for a pause, and the highlighter formats stretches instead of single characters.
- The editor grid no longer paints on the viewport while a second painter is active.
- `safe_copy_tree` reported the wrong error text (a typo hid the real cause).
- The version is now written only in `src/mathix/__init__.py`; `pyproject.toml` reads it from there.
- Continuous integration: mypy now blocks, Python 3.13 is tested, and a job builds the wheel, installs
  it in a clean environment and runs `mathix --version` and `--headless`. Added `SECURITY.md` and Dependabot.
- Only one Mathix can run per user (a lock file in the config folder); a second start shows a message.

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

[Unreleased]: https://github.com/adamjeiel/mathix/compare/v0.1.2...HEAD
[0.1.2]: https://github.com/adamjeiel/mathix/releases/tag/v0.1.2
[0.1.1]: https://github.com/adamjeiel/mathix/releases/tag/v0.1.1
[0.1.0]: https://github.com/adamjeiel/mathix/releases/tag/v0.1.0
