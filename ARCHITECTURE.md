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
    UI[UI Layer (Qt Widgets)] --> Editor[Editor Module]
    UI --> Math[Math Subsystem]
    UI --> Core[Core Domain Services]
    Editor --> Platform[Platform Services]
    Core --> Repositories[Repositories]
    Repositories --> Platform
    Platform --> Filesystem[(Local Filesystem)]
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
│       ├── core/
│       │   ├── models/
│       │   ├── services/
│       │   ├── repositories/
│       │   └── errors.py
│       ├── editor/
│       │   ├── markdown/
│       │   ├── widgets/
│       │   ├── rendering/
│       │   └── autosave.py
│       ├── math/
│       │   ├── latex/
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

- **`core/`**: Contains domain models, business logic services, and data repositories. Completely independent of UI and platform specifics.
- **`editor/`**: Implements the native Markdown text editor, parsing utilities, rendering widgets, and autosave management.
- **`math/`**: Manages LaTeX handling, mathematical symbol definitions, and cursor insertion logic. Independent of core domain services.
- **`ui/`**: Qt-based windows, panels, dialogs, custom widgets, and theme definitions.
- **`platform/`**: OS-specific filesystem interactions, path resolution, atomic writes, backup scheduling, and logging.

## Dependency Direction Rules

1. **Core must not depend on UI.** (`core` ⊥ `ui`)
2. **UI must not contain business logic.** UI calls core services.
3. **Platform-specific operations must be isolated** inside `platform/`.
4. **Math must be independent from Core.** (`math` ⊥ `core`)
5. **Avoid circular dependencies** across all modules.

## Domain Entities

- **Library:** Root directory representing a collection of notes and folders.
- **Folder:** Directory within a library supporting subfolders, custom ordering, and multi-tag color attributes.
- **Note:** Ordinary UTF-8 Markdown file (`.md`) storing user content and metadata.
- **Tag:** Label associated with folders, determining folder background/border color characteristics.

## Markdown Persistence Strategy

Notes are saved directly as `.md` files in the user's library directory. Internal links follow the `[[Note Name]]` convention. Missing internal links present a warning message rather than creating stub files automatically.

## Metadata Persistence Strategy

The folder/file structure is never stored in metadata: the disk is the source of truth (see `docs/decisions/0001-disk-is-source-of-truth.md`). Only extras that cannot live in a `.md` file (tag colors, favorites, optional custom ordering) go in lightweight, versioned JSON files inside the hidden `.mathix/` directory of each library, with no relational database (like SQLite) unless explicitly authorized by architecture review. If metadata disagrees with the disk, the disk wins and the metadata is repaired.

## Autosave Architecture

Changes in the editor trigger a debounced timer (default: configurable interval, e.g., 1000ms). When idle, the autosave service serializes note contents to disk via atomic write operations.

## Atomic File Writing

To prevent file corruption during power loss or application crashes:
1. Write content to a temporary file in the same directory.
2. Flush and sync file descriptors to disk.
3. Atomically replace the target file using OS rename operations.

## Backup Architecture

The backup service periodically copies library files to a designated local backup directory. Backup frequency and retention policies are user-configurable. Compatible with third-party sync software (e.g., Google Drive sync client) operating on local directories.

## Native Qt Editor Strategy

Using standard Qt Widgets (`QPlainTextEdit` or customized text widgets) with syntax highlighting and direct rendering, avoiding WebEngine or embedded web views.

## Offline LaTeX Rendering Strategy

LaTeX expressions are rendered entirely offline using local rendering engines or Qt-based drawing primitives, ensuring zero internet dependency.

**Note:** Direct LaTeX rendering (visual formulas) is **not implemented** in the current phase. LaTeX expressions are stored as plain text in Markdown files and can be inserted via the math toolbar. Visual rendering is postponed to a future phase.

## UI Composition & Theme Architecture

- **Left Sidebar:** Folder tree navigation (implemented).
- **Central Area:** Writing area (implemented).
- **Topbar:** General options and note favorites (implemented).
- **Right Toolbar:** Compact math symbol insertion toolbar with proximity auto-hide (implemented).
- **Themes:** Light and dark palettes managed centrally via `ui/themes/` (implemented - Gruvbox).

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
2. **Phase 2 (Core Domain):** Libraries, folders, and note repository management. (COMPLETE)
3. **Phase 3 (Editor & Markdown):** Native Qt text editor, autosave, and Markdown persistence. (COMPLETE)
4. **Phase 4 (Math Subsystem):** LaTeX handling, symbol toolbar, and insertion logic. (COMPLETE)
5. **Phase 5 (UI & Integration):** Sidebar, windows, themes, and end-to-end integration tests. (IN PROGRESS)

## Features Not Yet Implemented

- Visual formula editor (postponed)
- Interactive graphs and calculations (postponed)
- Plugin system (postponed)
- AI features (postponed)
- Graph view (postponed)
- Calendar and daily notes (postponed)
- Task aggregation (postponed)
- Advanced global search (postponed)
- Direct Google Drive API integration (postponed)
- Tabs and command palette (`Ctrl+P`) (postponed)
- Backup engine (postponed - atomic writes implemented but scheduled backup not yet built)
