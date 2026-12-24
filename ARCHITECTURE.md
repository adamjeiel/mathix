# Mathix Architecture Document

## Architectural Goals

1. **Robustness & Data Integrity:** Ensure zero data loss through atomic file writes, robust error handling, and automated local backups.
2. **Modularity & Separation of Concerns:** Strict decoupling between core domain logic, UI, platform specifics, and the math subsystem.
3. **Local-First & Offline-First:** Markdown files as the sole source of truth; zero cloud dependencies.
4. **Native Performance:** PySide6 and Qt Widgets providing responsive desktop performance without web engine overhead.
5. **AI Maintainability:** Clear boundaries, strict dependency directions, and comprehensive code commenting standards.

## Technology Decisions and Rationale

- **Python 3.11+:** Provides modern language features, typing support, and robust standard libraries.
- **PySide6 / Qt Widgets:** Native C++ Qt performance wrapped in Python, avoiding heavy Electron/Chromium runtime footprints.
- **Markdown (`.md`) Files:** Human-readable, future-proof, easily indexed, and fully portable text format.
- **setuptools & pyproject.toml:** Standard Python packaging conforming to modern PEP standards.
- **pytest & pytest-qt:** Industry-standard testing framework with Qt signal/widget test support.
- **Ruff:** Lightning-fast linter and code formatter ensuring consistent code style.

## High-Level System Architecture

```mermaid
graph TD
    UI["UI Layer (Qt Widgets)"] --> Editor["Editor Module"]
    UI --> Math["Math Subsystem"]
    UI --> Core["Core Domain Services"]
    UI --> Platform["Platform Services"]
    Editor --> Platform
    Core --> Platform
    Core --> Repositories["Repositories"]
    Repositories --> Platform
    Platform --> Filesystem[("Local Filesystem")]
```

## Directory Structure

```text
mathix/
├── README.md, README.pt-BR.md      what Mathix is and how to install it
├── ARCHITECTURE.md                 this file
├── AGENTS.md, CONTRIBUTING.md    rules for people and AI agents who write code
├── CHANGELOG.md, RELEASE-NOTES.md  what changed; the text of the current release
├── pyproject.toml                  packaging, dependencies, Ruff, mypy and pytest settings
├── docs/
│   ├── user-guide.md, user-guide.pt-BR.md   shortcuts, writing code and formulas, where files live
│   ├── decisions/                  architecture decision records (why things are as they are)
│   └── development/                scope, design system, UI spec, translations, release steps
├── packaging/
│   ├── deb/                        build-deb.sh (Debian/Ubuntu package)
│   ├── windows/                    build.ps1, PyInstaller spec, Inno Setup script (installer and zip)
│   ├── appstream/                  metadata for software centers
│   └── flatpak/                    (planned)
├── scripts/                        bench_typing.py (typing speed in a big note)
├── src/mathix/
│   ├── app.py, __main__.py         start-up and command-line options
│   ├── i18n/                       tr(): every text the user reads, one JSON file per language
│   ├── core/                       libraries, safe disk operations, attachments, search
│   │   ├── models/ services/ repositories/    the library registry (name, path)
│   │   ├── disk_ops.py             create, rename, trash notes and folders
│   │   ├── attachments.py         save pasted images in the attachments folder, links to them
│   │   ├── search.py               text search in every note (no index)
│   │   └── errors.py
│   ├── editor/                     the Markdown editor (Qt), with no knowledge of libraries
│   │   ├── markdown/               what Markdown means: styles per line, emphasis, images, cheat sheet
│   │   ├── widgets/                MarkdownEditor, highlighter, line numbers, find bar
│   │   ├── autosave.py, find.py, zoom.py, paper.py, palette.py, typography.py
│   ├── math/
│   │   ├── latex/                  find the formula under the cursor
│   │   ├── rendering/              formula to PNG with matplotlib (ADR 0002)
│   │   ├── symbols/                the symbol catalog
│   │   └── insertion.py
│   ├── ui/
│   │   ├── windows/                the main window (wires everything together) and its file actions
│   │   ├── panels/                 sidebar (file tree) and symbol toolbar
│   │   ├── dialogs/                Settings, Search in all notes
│   │   ├── widgets/                formula and image popups, image viewer, compact sidebar
│   │   ├── themes/                 design tokens, style sheet, appearance file, color schemes, fonts
│   │   └── resources/              icons (drawn in code and PNG), color scheme files (themes/*.toml), optional fonts
│   └── platform/                   paths, atomic writes, backups, settings, desktop launcher,
│                                   instance lock, session (last note), text files
└── tests/
    ├── unit/                       one folder per package; Qt tests skip without PySide6
    ├── integration/                notes lifecycle on a real disk
    └── ui/                         tests that open real windows (need PySide6)
```

## Responsibilities of Every Module

- **`core/`**: Contains domain models, business logic services, and data repositories. Independent of the UI and of Qt. It reaches the filesystem only through `platform/`.
- **`editor/`**: The native Markdown text editor: what each line of Markdown looks like (`markdown/`, pure functions), the Qt widgets that draw it, paper and zoom, find in the note, and autosave. It knows nothing about libraries: the window gives it a note and a place to save images.
- **`math/`**: Manages LaTeX handling, mathematical symbol definitions, cursor insertion logic, finding the formula under the cursor and turning a formula into an image. Independent of core domain services and of Qt.
- **`ui/`**: Qt-based windows, panels, dialogs, custom widgets, and theme definitions. The main window connects the other packages; the rules of the application live elsewhere (`core/`, `editor/`, `platform/`).
- **`i18n/`**: Every text the user reads, in the chosen language (English, Português, Español, Deutsch). Standard library only, so every other module may use it. See `docs/development/translations.md`.
- **`platform/`**: OS-specific filesystem interactions, path resolution (XDG folders on Linux, `%APPDATA%` / `%LOCALAPPDATA%` on Windows), atomic writes, backup scheduling, the application-menu launcher, and logging.

## Dependency Direction Rules

The arrows in the diagram above are the **only allowed dependencies**. Anything not listed is forbidden.

| Module      | May depend on                          | Must not depend on          |
| ----------- | -------------------------------------- | --------------------------- |
| `ui/`       | `core/`, `editor/`, `math/`, `platform/` | (nothing else)          |
| `editor/`   | `platform/`                            | `ui/`, `core/`              |
| `math/`     | standard library, matplotlib (rendering only) | `ui/`, `core/`, Qt   |
| `core/`     | `platform/`                            | `ui/`, `editor/`, Qt        |
| `platform/` | standard library, `i18n/`              | every other Mathix module   |
| `i18n/`     | standard library only                  | every other Mathix module   |

`i18n/` is a leaf that every module above may import: it only turns a key into a text.

Rules:

1. **Core must not depend on UI or on Qt.** (`core` ⊥ `ui`)
2. **UI must not contain business logic.** UI calls core services.
3. **Platform-specific operations must be isolated** inside `platform/`. `ui/` (settings, backups, trash), `core/` and `editor/` call it; it never calls back.
4. **Math must be independent from Core.** (`math` ⊥ `core`)
5. **No circular dependencies.**

The table above is checked on the real imports by `tests/unit/test_architecture.py`; it also checks that `core/`, `math/`, `platform/` and `i18n/` never import Qt. A change that breaks a rule fails the tests.

> Note: this table was derived from the architecture diagram and is the one the test uses. If the code needs a dependency that is
> not listed, update this table through an architecture decision (`docs/decisions/`) instead of
> silently breaking the rule.

## Domain Entities

- **Library:** The only domain class today: a root directory registered in Mathix (name, path). Registered libraries are kept in a small JSON registry.
- **Folder and Note:** not classes. They are real directories and `.md` files on disk, handled by `core/disk_ops.py` (create, rename, move to the system trash).
- **Tag (planned, v0.2):** a label with a color for folders, kept as an extra in `.mathix/` metadata.

## Markdown Persistence Strategy

Notes are saved directly as `.md` files in the user's library directory. Internal links follow the `[[Note Name]]` convention. Missing internal links present a warning message rather than creating stub files automatically.

## Metadata Persistence Strategy

The folder/file structure is never stored in metadata: the disk is the source of truth (see `docs/decisions/0001-disk-is-source-of-truth.md`). Only extras that cannot live in a `.md` file (tag colors, favorites, optional custom ordering) go in lightweight, versioned JSON files inside the hidden `.mathix/` directory of each library, with no relational database (like SQLite) unless explicitly authorized by architecture review. If metadata disagrees with the disk, the disk wins and the metadata is repaired.

## Autosave Architecture

Changes in the editor trigger a debounced timer (default: configurable interval, e.g., 1000ms). When idle, the autosave service serializes note contents to disk via atomic write operations. Before each write it compares the file's modification time and size with what it saw when the note was loaded or last saved; if another program changed the file, nothing is overwritten and the user chooses (overwrite, or keep their text as a separate "conflito" copy).

## Atomic File Writing

To prevent file corruption during power loss or application crashes:
1. Write content to a temporary file in the same directory.
2. Flush and sync file descriptors to disk.
3. Atomically replace the target file using OS rename operations.

## Backup Architecture

**Status: implemented** (`platform/backup.py`): a zip of the library is written to `~/.mathix/backups/<library>/` on a timer, only when a note changed, keeping the newest copies (see Settings for the interval and how many to keep).

The backup service periodically copies library files to a designated local backup directory. Backup frequency and retention policies are user-configurable. Compatible with third-party sync software (e.g., Google Drive sync client) operating on local directories.

## Images and Attachments

Pasting an image (Ctrl+V with image data, or image files copied from a file manager) saves it in the **attachments folder** of the library (default `Anexos`, changeable in Settings; always a relative folder inside the library) and writes a normal Markdown link: `![](Anexos/img-20261210-042100.png)`. The link is relative to the note, so the files still work in any other Markdown program.

- `core/attachments.py` saves the bytes (atomic write, unique names, size limit) and builds the link. `resolve_image_target` is the only place that turns a link back into a file: it refuses web addresses, absolute paths and anything outside the library, so a note cannot make Mathix read arbitrary files.
- `editor/markdown/images.py` finds an image link under a position (ignoring code). `MarkdownEditor` only asks its window to save (`set_attachment_saver`); it never learns where the file goes.
- `ui/widgets/image_popup.py` shows the picture in the same card as formulas; `image_viewer.py` opens an image at full size when it is clicked in the file tree.
- Backups still copy only `.md` files: images are not part of them yet.

## Search

`core/search.py` reads every note of the library (skipping hidden folders) and returns the lines that contain all the words of the query, ignoring case and accents; a note whose name matches is listed first. There is no index: for a few thousand notes reading the disk is fast enough, and the result is always current. `ui/dialogs/search_dialog.py` runs it in a background thread and shows results in batches; a new query cancels the old one. If a library gets too big, an index can be added behind `search_notes` without touching the window.

## Appearance File

Every color, the fonts and the title sizes are in one commented file, `appearance.toml` in the config folder, that the user edits (Settings opens it). `ui/themes/appearance.py` (no Qt) reads it with `tomllib`, checks every value (wrong ones are ignored and reported) and installs the result into `tokens.py` (interface colors) and `editor/palette.py` (editor colors) before any window exists. `ThemeManager` watches the file and repaints the open window when it is saved. The defaults stay in the code; the file only overrides them.

**Color schemes.** `ui/themes/presets.py` (no Qt) lists the ready-made looks: Gruvbox is the generated default, the others are complete `appearance.toml` files in `ui/resources/themes/`. Applying one writes it over the user's file (the old one is kept as `appearance.toml.bak`), so the file stays the single place where the look is defined. To add a scheme: add its `.toml` (every key of the generated file), list it in `PRESETS`; the tests check that it is complete, valid and readable.

## Native Qt Editor Strategy

Using standard Qt Widgets (`QPlainTextEdit` or customized text widgets) with syntax highlighting and direct rendering, avoiding WebEngine or embedded web views.

## Offline LaTeX Rendering Strategy

LaTeX expressions are rendered entirely offline, with no web engine (decision record: `docs/decisions/0002-latex-rendering-engine.md`).

**Chosen design:** matplotlib's mathtext draws the formula, and a small layout step of our own draws matrices, `cases` and `align`, which mathtext cannot. The renderer returns PNG bytes behind a single interface (`math/rendering/`, no Qt) and results are cached. A widget in `ui/` shows the image in a **popup next to the cursor**. If a formula cannot be drawn, the raw text is shown. Finding the formula under the cursor is a pure function, so it can be tested without Qt.

**Status:** implemented. `math/latex/cursor.py` finds the formula under the cursor, `math/rendering/` draws it (`renderer.py` for the flow, `grid.py` to read matrices/`cases`/`align`, `fences.py` for the brackets), `ui/widgets/formula_popup.py` is the card and `formula_popup_controller.py` decides when it shows (text cursor at rest, Ctrl+Enter, or mouse pointer at rest). Formulas stay plain text in the Markdown files; the picture is never saved. It can be turned off in Settings.

A step-by-step solver is a separate future project (`docs/decisions/0003-solving-engine.md`); it only needs to produce LaTeX text for this renderer.

## UI Composition & Theme Architecture

- **Left Sidebar:** Folder tree navigation (implemented).
- **Central Area:** Writing area (implemented).
- **Sidebar footer:** Open Library, Open Note and Settings buttons at the bottom of the sidebar (implemented). There is no topbar.
- **Right Toolbar:** Compact math symbol insertion toolbar with proximity auto-hide (implemented).
- **Themes:** Palettes are managed centrally via `ui/themes/`. Implemented: Gruvbox dark and light, chosen in Settings (system, dark or light) and switched live by `ui/themes/manager.py`; the editor colors are in `editor/palette.py`.

## Testing Strategy

- **Unit Tests (`tests/unit/`):** Test core logic, Markdown handling, math and platform code in isolation, plus the translations (every language has every key) and the dependency rules between packages (`test_architecture.py`).
- **Integration Tests (`tests/integration/`):** A note's life on a real disk: create, edit, rename, trash.
- **UI Tests (`tests/ui/`, and the Qt parts of `tests/unit/`):** Open real widgets with `pytest-qt`. They are skipped where PySide6 is not installed, so a green run without PySide6 does not cover them: run the full suite on a machine with it (`QT_QPA_PLATFORM=offscreen` works on a server).

## Error Handling & Security

- Graceful error recovery with user-friendly dialogs.
- Comprehensive logging in `platform/logging.py`.
- Strict path sanitization preventing directory traversal vulnerabilities.

## Future Flatpak Distribution

Planned: packaged as a Flatpak application to ensure dependency isolation and easy installation across Linux distributions (Zorin OS, Ubuntu, Fedora, etc.).

## Recommended Implementation Roadmap

1. **Phase 1 (Foundation & Platform):** Filesystem, atomic writes, paths, logging, and configuration. (COMPLETE)
2. **Phase 2 (Core Domain):** Libraries and safe disk operations on folders and notes. (COMPLETE)
3. **Phase 3 (Editor & Markdown):** Native Qt text editor, autosave, and Markdown persistence. (COMPLETE)
4. **Phase 4 (Math Subsystem):** LaTeX handling, symbol toolbar, and insertion logic. (COMPLETE)
5. **Phase 5 (UI & Integration):** Sidebar, windows, themes, and end-to-end integration tests. (COMPLETE)
6. **Phase 6 (Formula rendering):** Find the formula at the cursor, renderer with grid environments, popup. (COMPLETE; the timing values may be tuned after real use)
7. **Phase 7 (Release):** Language selector, `.desktop` launcher, version 0.1.0 and GitHub release. (COMPLETE in 0.1.0)
8. **Phase 8 (0.1.1):** Audit fixes, light theme, `.deb` package. (COMPLETE)
9. **Phase 9 (0.1.2):** Images, search in all notes, appearance file. (COMPLETE in 0.1.2, including the Windows installer.)
10. **Phase 10 (1.0.0):** Drag and drop, tables, code colors, color schemes, new Settings, first-run consent, image backups. (COMPLETE in 1.0.0)

## Features Not Yet Implemented

The list of postponed and planned features lives in `docs/development/scope.md` (single source of truth). Two notes that matter for the architecture:

- **Reading mode with every formula drawn:** v0.2, reuses the same renderer and cache (`docs/decisions/0002-latex-rendering-engine.md`).
- **Step-by-step solving:** future project of the owner (see `docs/decisions/0003-solving-engine.md`).
