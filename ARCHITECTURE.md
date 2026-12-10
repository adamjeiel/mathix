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

## Complete Directory Structure

```text
mathix/
├── README.md
├── ARCHITECTURE.md
├── AI-GUIDE.md
├── pyproject.toml
├── .gitignore
├── LICENSE
├── docs/
│   ├── decisions/
│   └── development/
├── src/
│   └── mathix/
│       ├── __init__.py
│       ├── __main__.py
│       ├── app.py
│       ├── i18n/
│       │   ├── catalog.py
│       │   └── locales/     (en.json, pt_BR.json, es.json, de.json)
│       ├── core/
│       │   ├── models/
│       │   ├── services/
│       │   ├── repositories/
│       │   └── errors.py
│       ├── editor/
│       │   ├── markdown/
│       │   ├── widgets/
│       │   └── autosave.py
│       ├── math/
│       │   ├── latex/
│       │   ├── rendering/   (formula to PNG with matplotlib, ADR 0002)
│       │   ├── symbols/
│       │   └── insertion.py
│       ├── ui/
│       │   ├── windows/
│       │   ├── panels/
│       │   ├── dialogs/
│       │   ├── widgets/
│       │   ├── themes/
│       │   └── resources/
│       └── platform/
│           ├── filesystem.py
│           ├── paths.py
│           ├── atomic_write.py
│           ├── backup.py
│           ├── desktop_entry.py
│           └── logging.py
├── tests/
│   ├── unit/
│   ├── integration/
│   └── ui/
├── scripts/
└── packaging/
    └── flatpak/
```

## Responsibilities of Every Module

- **`core/`**: Contains domain models, business logic services, and data repositories. Independent of the UI and of Qt. It reaches the filesystem only through `platform/`.
- **`editor/`**: Implements the native Markdown text editor, parsing utilities, rendering widgets, and autosave management.
- **`math/`**: Manages LaTeX handling, mathematical symbol definitions, cursor insertion logic, finding the formula under the cursor and turning a formula into an image. Independent of core domain services and of Qt.
- **`ui/`**: Qt-based windows, panels, dialogs, custom widgets, and theme definitions.
- **`i18n/`**: Every text the user reads, in the chosen language (English, Português, Español, Deutsch). Standard library only, so every other module may use it. See `docs/development/translations.md`.
- **`platform/`**: OS-specific filesystem interactions, path resolution, atomic writes, backup scheduling, the application-menu launcher, and logging.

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
5. **No circular dependencies.** Ideally this is checked automatically with a tool such as `import-linter`.

> Note: this table was derived from the architecture diagram. If the code needs a dependency that is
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

- **Unit Tests (`tests/unit/`):** Test core domain logic, markdown parsing, and math utilities in isolation.
- **Integration Tests (`tests/integration/`):** Verify interaction between repositories, filesystem operations, and backup services.
- **UI Tests (`tests/ui/`):** Use `pytest-qt` to test widget interactions, dialogs, and window states.

## Error Handling & Security

- Graceful error recovery with user-friendly dialogs.
- Comprehensive logging in `platform/logging.py`.
- Strict path sanitization preventing directory traversal vulnerabilities.

## Future Flatpak Distribution

Packaged as a Flatpak application to ensure dependency isolation and easy installation across Linux distributions (Zorin OS, Ubuntu, Fedora, etc.).

## Recommended Implementation Roadmap

1. **Phase 1 (Foundation & Platform):** Filesystem, atomic writes, paths, logging, and configuration. (COMPLETE)
2. **Phase 2 (Core Domain):** Libraries and safe disk operations on folders and notes. (COMPLETE)
3. **Phase 3 (Editor & Markdown):** Native Qt text editor, autosave, and Markdown persistence. (COMPLETE)
4. **Phase 4 (Math Subsystem):** LaTeX handling, symbol toolbar, and insertion logic. (COMPLETE)
5. **Phase 5 (UI & Integration):** Sidebar, windows, themes, and end-to-end integration tests. (COMPLETE)
6. **Phase 6 (Formula rendering):** Find the formula at the cursor, renderer with grid environments, popup. (COMPLETE; the timing values may be tuned after real use)
7. **Phase 7 (Release):** Language selector, `.desktop` launcher, version 0.1.0 and GitHub release. (COMPLETE in 0.1.0)

## Features Not Yet Implemented

The list of postponed and planned features lives in `docs/development/scope.md` (single source of
truth). Two status notes that matter for the architecture:

- **Backup engine:** implemented, with fixed defaults editable in Settings.
- **Reading mode with every formula drawn:** v0.2, reuses the same renderer and cache (`docs/decisions/0002-latex-rendering-engine.md`).
- **Step-by-step solving:** future project of the owner (see `docs/decisions/0003-solving-engine.md`).
